"""Auditoria do índice Git realmente staged (independente de .gitattributes e worktree).

Verifica:
- Blobs realmente staged via `git ls-files --stage -z` + `git cat-file --batch`
- Flags ocultas no índice (`assume-unchanged`, `skip-worktree`)
- Caminhos não portáveis Windows/Linux (nomes reservados, colisão case-insensitive, trailing space/dot)
- Arquivos proibidos (`.env`, `.age`, `.sqlite`, `.pem`, `.key`, etc.)
- Symlinks/submódulos, segredos, chaves, PII e caracteres bidi/Cf nos bytes reais staged.
"""
from __future__ import annotations

import functools
import io
import os
import pathlib
import re
import subprocess
import unicodedata
import zipfile
from typing import Iterable

from . import pii, safety

TIMEOUT_GIT = 120
EMPTY_TREE_SHA = "4b825dc642cb6eb9a060e54bf8d69288fbee4904"
# A config do repositório auditado é dado de terceiro: nada nela pode executar programa.
# "--no-replace-objects": um refs/replace/ no repositório auditado não pode esconder o blob real.
GUARDA_GIT = (
    "--no-replace-objects",
    "-c", "core.fsmonitor=false", "-c", f"core.hooksPath={os.devnull}", "-c", "core.pager=cat",
    "-c", "log.showSignature=false",  # senão o log chama o gpg.program do repositório
)

_WIN_RESERVADOS = frozenset({
    "CON", "PRN", "AUX", "NUL",
    "COM1", "COM2", "COM3", "COM4", "COM5", "COM6", "COM7", "COM8", "COM9",
    "LPT1", "LPT2", "LPT3", "LPT4", "LPT5", "LPT6", "LPT7", "LPT8", "LPT9",
})
_WIN_CHARS_INVALIDOS = frozenset('<>:"|?*')

_EXT_PROIBIDAS = frozenset({
    ".age", ".sqlite", ".sqlite3", ".db", ".pem", ".key", ".p12", ".pfx", ".jks", ".keystore",
    ".kdbx", ".ppk", ".ovpn", ".tfstate",
})
_NOMES_PROIBIDOS = frozenset({
    ".env", ".envrc", ".netrc", "_netrc", ".pgpass", ".git-credentials", "credentials.json",
    *(f"id_{alg}" for alg in ("rsa", "dsa", "ecdsa", "ed25519")),
})
_MODELOS_DE_ENV = (".example", ".exemplo", ".modelo", ".sample", ".template", ".dist")
_EXT_BIN_PULAR_TEXTO = frozenset({
    ".png", ".jpg", ".jpeg", ".gif", ".webp", ".ico", ".zip", ".7z", ".rar",
    ".woff", ".woff2", ".ttf", ".otf", ".pdf",
})


class GitNaoMedido(RuntimeError):
    """Levantado quando não é possível auditar o repositório de forma confiável."""


def git_env() -> dict[str, str]:
    """Ambiente sanitizado para leitura Git sem prompts ou interferência de GIT_*."""
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    env["GIT_TERMINAL_PROMPT"] = "0"
    env["GIT_ATTR_NOSYSTEM"] = "1"
    env["GIT_NO_LAZY_FETCH"] = "1"  # clone parcial buscaria objeto rodando o transporte configurado
    # O repositório auditado não pode substituir objetos (git replace) nem podar
    # histórico com .git/info/grafts para esconder segredos/PII.
    env["GIT_NO_REPLACE_OBJECTS"] = "1"
    env["GIT_GRAFT_FILE"] = os.devnull
    return env


@functools.lru_cache(maxsize=1)
def caminho_git() -> str:
    """Caminho absoluto do Git, só pelas pastas absolutas do PATH.

    No Windows, chamar "git" roda antes um ``git.exe`` da pasta atual: auditar um
    repositório de terceiros executaria código dele.
    """
    nomes = ("git.exe",) if os.name == "nt" else ("git",)
    atual = os.path.normcase(os.path.realpath(os.getcwd()))
    for pasta in os.environ.get("PATH", "").split(os.pathsep):
        pasta = pasta.strip('"')
        if not os.path.isabs(pasta) or os.path.normcase(os.path.realpath(pasta)) == atual:
            continue
        for nome in nomes:
            candidato = os.path.join(pasta, nome)
            if os.path.isfile(candidato) and os.access(candidato, os.X_OK):
                return candidato
    raise GitNaoMedido("git não encontrado no PATH")


def _sem_filtros(repo: str | os.PathLike[str]) -> list[str]:
    """Anula os filtros da config do repositório: ``status`` rodaria o clean/process deles."""
    proc = run_git(repo, "config", "--show-scope", "--name-only", "-z", "--get-regexp", r"^filter\.", check=False)
    if proc.returncode not in (0, 1):
        raise GitNaoMedido("não foi possível conferir os filtros do repositório")
    campos = proc.stdout.decode("utf-8", errors="surrogateescape").split("\0")
    nomes = {chave[len("filter."):].rpartition(".")[0]
             for escopo, chave in zip(campos[::2], campos[1::2]) if escopo in ("local", "worktree")}
    if any("=" in nome for nome in nomes):
        raise GitNaoMedido("filtro com nome que não dá para anular")  # o -c corta no primeiro "="
    return [parte for nome in sorted(nomes) if nome
            for valor in ("clean=", "process=", "required=false") for parte in ("-c", f"filter.{nome}.{valor}")]


def run_git(repo: str | os.PathLike[str], *args: str, entrada: bytes | None = None, check: bool = True) -> subprocess.CompletedProcess[bytes]:
    """Executa comando Git somente-leitura com ambiente sanitizado e quotepath desligado."""
    filtros = _sem_filtros(repo) if "status" in args else []
    cmd = [caminho_git(), "-C", str(repo), "-c", "core.quotepath=false", *GUARDA_GIT, *filtros, *args]
    try:
        proc = subprocess.run(
            cmd,
            input=entrada,
            capture_output=True,
            env=git_env(),
            timeout=TIMEOUT_GIT,
        )
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise GitNaoMedido(f"falha ao executar git: {exc.__class__.__name__}") from exc
    if check and proc.returncode != 0:
        raise GitNaoMedido(f"git falhou ({' '.join(args[:2])}): código {proc.returncode}")
    return proc


@functools.lru_cache(maxsize=2)
def decodificar(bruto: bytes) -> str | None:
    """Texto do blob pelos bytes, nunca pela extensão. ``None`` se não for texto.

    Cobre UTF-8, UTF-16 e cp1252, comuns em arquivos do Excel, do Bloco de
    Notas e do PowerShell 5.
    """
    if bruto.startswith((b"\xff\xfe", b"\xfe\xff")):
        try:
            return bruto.decode("utf-16")
        except UnicodeDecodeError:
            return None
    amostra = bruto[:8192]
    if b"\x00" in amostra:
        pares, impares = amostra[::2].count(0), amostra[1::2].count(0)
        metade = max(1, len(amostra) // 2)
        for nulos, outros, forma in ((impares, pares, "utf-16-le"), (pares, impares, "utf-16-be")):
            if nulos / metade > 0.4 and outros / metade < 0.05:
                try:
                    return bruto.decode(forma)
                except UnicodeDecodeError:
                    return None
        return None
    try:
        return bruto.decode("utf-8-sig")
    except UnicodeDecodeError:
        pass
    controles = sum(b < 32 and b not in (9, 10, 12, 13) for b in amostra)
    if controles / max(1, len(amostra)) > 0.01:
        return None
    return bruto.decode("cp1252", errors="replace")


def eh_binario(caminho: str, bruto: bytes) -> bool:
    return decodificar(bruto) is None


_RX_ASCII = re.compile(rb"[\x20-\x7e]{8,}")
_RX_ASCII_16 = re.compile(rb"(?:[\x20-\x7e]\x00){8,}")


def _trechos_legiveis(bruto: bytes) -> str:
    """Só as sequências de texto dentro de um binário, em 8 ou 16 bits."""
    partes = _RX_ASCII.findall(bruto)
    partes += [t.replace(b"\x00", b"") for t in _RX_ASCII_16.findall(bruto)]
    return b"\n".join(partes).decode("ascii")


def nao_lido(caminho: str, bruto: bytes) -> str | None:
    """Que tipo de conteúdo a varredura não abre; ``None`` quando leu tudo."""
    if decodificar(bruto) is not None and not bruto.startswith(b"%PDF"):
        return None
    ext = pathlib.PurePosixPath(caminho).suffix.lower()
    if bruto.startswith(b"%PDF"):
        return "documento"
    if bruto.startswith((b"PK\x03\x04", b"7z\xbc\xaf", b"Rar!", b"\x1f\x8b", b"\xd0\xcf\x11\xe0")):
        return "compactado ou documento"
    if bruto.startswith((b"\x89PNG", b"GIF8", b"\xff\xd8\xff", b"RIFF", b"wOFF", b"wOF2", b"\x00\x01\x00\x00", b"OTTO")):
        return "imagem, fonte ou mídia"
    return f"binário {ext}" if ext else "binário"


_EXT_PACOTE = frozenset({".docx", ".xlsx", ".pptx", ".odt", ".zip", ".jar"})
_EXT_TEXTO_EM_PACOTE = (".xml", ".rels", ".txt", ".csv", ".json", ".md")
PACOTE_MAX_ENTRADAS = 200
PACOTE_MAX_ENTRADA = 5 * 1024 * 1024
PACOTE_MAX_TOTAL = 20 * 1024 * 1024
PACOTE_MAX_RAZAO = 100
_RX_FIM_DE_BLOCO = re.compile(r"</(?:\w+:)?(?:p|tr|row|si)>|<(?:\w+:)?br\s*/>")
_RX_MARCA = re.compile(r"<[^<>]*>")


@functools.lru_cache(maxsize=2)
def abrir_pacote(caminho: str, bruto: bytes) -> tuple[tuple[tuple[str, ...], ...], int, str | None] | None:
    """Lê em memória os textos de um ZIP ou documento de escritório, com teto.

    ``None`` se não for pacote. Senão devolve (textos por entrada, entradas não
    lidas, motivo que impede medir). Nada é extraído para o disco.
    """
    if pathlib.PurePosixPath(caminho).suffix.lower() not in _EXT_PACOTE or not bruto.startswith(b"PK"):
        return None
    textos: list[tuple[str, ...]] = []
    outras = 0
    try:
        with zipfile.ZipFile(io.BytesIO(bruto)) as pacote:
            entradas = pacote.infolist()
            if len(entradas) > PACOTE_MAX_ENTRADAS:
                return (), 0, "teto de entradas"
            if any(e.flag_bits & 1 for e in entradas):
                return (), 0, "arquivo cifrado"
            if (any(e.file_size > PACOTE_MAX_ENTRADA or e.file_size > PACOTE_MAX_RAZAO * max(1, e.compress_size)
                    for e in entradas) or sum(e.file_size for e in entradas) > PACOTE_MAX_TOTAL):
                return (), 0, "teto de tamanho ou de compressão"
            for entrada in entradas:
                if entrada.is_dir():
                    continue
                if not entrada.filename.lower().endswith(_EXT_TEXTO_EM_PACOTE):
                    outras += 1
                    continue
                with pacote.open(entrada) as fluxo:
                    dado = fluxo.read(PACOTE_MAX_ENTRADA + 1)
                texto = decodificar(dado)
                if texto is None:
                    outras += 1
                elif entrada.filename.lower().endswith((".xml", ".rels")):
                    textos.append((texto, _RX_MARCA.sub("", _RX_FIM_DE_BLOCO.sub("\n", texto))))
                else:
                    textos.append((texto,))
    except Exception:  # zipfile levanta muitos tipos em pacote torto; nenhum pode virar "limpo"
        return (), 0, "pacote ilegível"
    return tuple(textos), outras, None


def conteudo_nao_lido(caminho: str, bruto: bytes) -> str | None:
    """Como ``nao_lido``, mas descontando o pacote que foi aberto por inteiro."""
    pacote = abrir_pacote(caminho, bruto)
    if pacote is None:
        return nao_lido(caminho, bruto)
    _textos, outras, impedimento = pacote
    if impedimento:
        return f"compactado: {impedimento}"
    return f"compactado com {outras} entrada(s) sem leitura" if outras else None


def pacote_impedido(caminho: str, bruto: bytes) -> bool:
    pacote = abrir_pacote(caminho, bruto)
    return pacote is not None and pacote[2] is not None


def _eh_so_por_fora(caminho: str, bruto: bytes) -> bool:
    if decodificar(bruto) is not None and not bruto.startswith(b"%PDF"):
        return False
    ext = pathlib.PurePosixPath(caminho).suffix.lower()
    if ext in _EXT_BIN_PULAR_TEXTO:
        return True
    return bruto.startswith((b"\x89PNG", b"PK\x03\x04", b"%PDF", b"GIF8", b"\xff\xd8\xff"))


def _tem_caractere_invisivel(texto: str) -> bool:
    """True se houver caractere de formato Cf (bidi/joiner) ou BOM no texto."""
    return any(c == "\ufeff" or unicodedata.category(c) == "Cf" for c in texto)


def verificar_caminho_portavel(rel_path: str) -> list[dict]:
    """Valida portabilidade Windows/Linux de um caminho relativo no índice Git."""
    achados: list[dict] = []
    if "\\" in rel_path:
        achados.append({"tipo": "caminho_nao_portavel", "motivo": "barra_invertida"})
    normal = rel_path.replace("\\", "/")
    if normal.startswith("/") or (len(normal) >= 2 and normal[1] == ":"):
        achados.append({"tipo": "caminho_nao_portavel", "motivo": "caminho_absoluto"})
    partes = normal.split("/")
    for parte in partes:
        if not parte:
            continue
        if parte == "..":
            achados.append({"tipo": "caminho_nao_portavel", "motivo": "traversal"})
            continue
        if _tem_caractere_invisivel(parte):
            achados.append({"tipo": "caminho_nao_portavel", "motivo": "caractere_invisivel"})
        if parte.endswith(" ") or parte.endswith("."):
            achados.append({"tipo": "caminho_nao_portavel", "motivo": "espaco_ou_ponto_final"})
        if any(c in _WIN_CHARS_INVALIDOS or ord(c) < 0x20 for c in parte):
            achados.append({"tipo": "caminho_nao_portavel", "motivo": "caractere_invalido_windows"})
        base = parte.split(".", 1)[0].upper()
        if base in _WIN_RESERVADOS:
            achados.append({"tipo": "caminho_nao_portavel", "motivo": "nome_reservado_windows"})
    return achados


def verificar_arquivo_proibido(rel_path: str) -> str | None:
    """Retorna motivo se o nome/extensão for proibido no índice Git."""
    # Caractere invisível no nome tentaria esconder a extensão/arquivo real (.env, .pem):
    # barra antes de qualquer checagem de nome ou extensão.
    if _tem_caractere_invisivel(rel_path):
        return "arquivo_proibido"
    nome = pathlib.PurePosixPath(rel_path.replace("\\", "/")).name.lower()
    if nome in _NOMES_PROIBIDOS:
        return "arquivo_proibido"
    if nome.endswith(_MODELOS_DE_ENV):
        return None  # .env.example é o modelo sem valores; o conteúdo ainda é varrido
    if nome.startswith(".env.") or nome.endswith(".env"):
        return "arquivo_env_proibido"
    for ext in _EXT_PROIBIDAS:
        if nome.endswith(ext):
            return "extensao_proibida"
    return None


# .npmrc e .pypirc costumam ser só configuração: proibidos apenas quando guardam credencial.
_NOMES_COM_CREDENCIAL = frozenset({".npmrc", ".pypirc"})
_RX_CREDENCIAL_DE_PACOTE = re.compile(
    r"(?im)^[ \t]*(?![#;])(?:[^=\n]*:)?(?:_authtoken|_auth|_password|password)[ \t]*[=:][ \t]*[\"']?(?![$<%\s\"'])\S"
)


def tem_credencial_de_pacote(caminho: str, conteudo: bytes) -> bool:
    if pathlib.PurePosixPath(caminho.replace("\\", "/")).name.lower() not in _NOMES_COM_CREDENCIAL:
        return False
    texto = decodificar(conteudo) or ""
    return bool(_RX_CREDENCIAL_DE_PACOTE.search(texto)) or safety.contem_segredo(texto)


def _achado(tipo: str, caminho: str, linha: int, conteudo: bytes | str = b"", **extra) -> dict:
    item = {
        "tipo": tipo,
        "caminho": caminho,
        "linha": linha,
        "marca": safety.marca_segura(tipo, caminho, linha, conteudo),
    }
    item.update(extra)
    return item


def _ler_flags_ocultas(repo: pathlib.Path) -> list[dict]:
    """Detecta entradas com `assume-unchanged` (tag minúscula) ou `skip-worktree` (S)."""
    proc = run_git(repo, "ls-files", "-v", "-z")
    flags: list[dict] = []
    for entry in proc.stdout.decode("utf-8", errors="replace").split("\0"):
        if len(entry) < 3 or entry[1] != " ":
            continue
        tag = entry[0]
        caminho = entry[2:]
        if tag == "S":
            flags.append(_achado("flag_oculta", caminho, 1, "skip-worktree", flag="skip-worktree"))
        elif tag.islower():
            flags.append(_achado("flag_oculta", caminho, 1, "assume-unchanged", flag="assume-unchanged"))
    return flags


def _listar_staged_diff(repo: pathlib.Path) -> set[str]:
    """Retorna caminhos realmente alterados/adicionados no índice vs HEAD (ou árvore vazia)."""
    head = run_git(repo, "rev-parse", "--verify", "HEAD", check=False)
    base = "HEAD" if head.returncode == 0 else EMPTY_TREE_SHA
    proc = run_git(
        repo, "diff-index", "--cached", "--no-ext-diff", "--no-textconv", "--raw", "-z", base,
    )
    alterados: set[str] = set()
    tokens = proc.stdout.decode("utf-8", errors="replace").split("\0")
    i = 0
    while i < len(tokens):
        meta = tokens[i]
        if not meta.startswith(":"):
            i += 1
            continue
        partes = meta.split()
        status = partes[4] if len(partes) >= 5 else ""
        if status.startswith(("R", "C")) and i + 2 < len(tokens):
            alterados.add(tokens[i + 2])
            i += 3
        elif i + 1 < len(tokens):
            if not status.startswith("D"):
                alterados.add(tokens[i + 1])
            i += 2
        else:
            break
    return alterados


def _contar_fora_do_indice(repo: pathlib.Path) -> int:
    """Arquivos editados ou novos que esta auditoria não lê, por não estarem no índice."""
    proc = run_git(
        repo, "--no-optional-locks", "status", "--porcelain", "-z", "--no-renames",
        "--untracked-files=all",  # conta arquivos, mesmo se o repositório mandar escondê-los
        "--ignore-submodules=dirty",  # olhar dentro do submódulo rodaria os filtros da config dele
    )
    return sum(1 for e in proc.stdout.split(b"\0") if len(e) > 3 and e[1:2] != b" ")


def _ler_blobs_batch(repo: pathlib.Path, shas: list[str]) -> dict[str, bytes]:
    if not shas:
        return {}
    unicos = sorted(set(shas))
    entrada = ("\n".join(unicos) + "\n").encode("ascii")
    proc = run_git(repo, "cat-file", "--batch", entrada=entrada)
    bruto = proc.stdout
    pos = 0
    resultado: dict[str, bytes] = {}
    for sha in unicos:
        fim = bruto.find(b"\n", pos)
        if fim < 0:
            raise GitNaoMedido("resposta incompleta do cat-file")
        cab_texto = bruto[pos:fim].decode("utf-8", errors="replace").rstrip()
        if cab_texto.endswith(" missing"):
            raise GitNaoMedido("blob ausente no banco de objetos")
        cab = cab_texto.split()
        if len(cab) < 2 or cab[0] != sha:
            raise GitNaoMedido("resposta fora de ordem do cat-file")
        if cab[1] == "missing":
            raise GitNaoMedido("blob ausente no banco de objetos")
        if len(cab) != 3 or cab[1] != "blob":
            pos = fim + 1
            continue
        tamanho = int(cab[2])
        conteudo = bruto[fim + 1 : fim + 1 + tamanho]
        resultado[sha] = conteudo
        pos = fim + 1 + tamanho + 1
    return resultado


def _varrer_conteudo_blob(
    caminho: str,
    conteudo: bytes,
    nomes_list: list[str],
    nomes_rx,
    emails: list[str],
) -> list[dict]:
    achados: list[dict] = []
    pacote = abrir_pacote(caminho, conteudo)
    for numero, formas in enumerate(pacote[0] if pacote else (), start=1):
        tipos = dict.fromkeys(
            tipo
            for forma in formas
            for linha in forma.splitlines()
            for tipo in pii.varrer_linha_pii(linha, nomes_rx=nomes_rx, emails_extra=emails)
        )
        achados.extend(_achado(tipo, caminho, 1, conteudo, entrada=numero) for tipo in tipos)
    texto = decodificar(conteudo)
    if texto is None or conteudo.startswith(b"%PDF"):
        texto = _trechos_legiveis(conteudo)
        for tipo in safety.achar_tipos_segredo(texto):
            achados.append(_achado(tipo, caminho, 1, conteudo, binario=True))
        for tipo in dict.fromkeys(t for linha in texto.splitlines() for t in pii.tipos_documento(linha)):
            achados.append(_achado(tipo, caminho, 1, conteudo, binario=True))
        baixo = conteudo.lower()
        if emails and pii.nos_bytes(baixo, emails):
            achados.append(_achado("e-mail", caminho, 1, conteudo, binario=True))
        if nomes_list and pii.nos_bytes(baixo, pii.variantes_nome(nomes_list)):
            achados.append(_achado("nome", caminho, 1, conteudo, binario=True))
        return achados

    for numero, linha in enumerate(texto.splitlines(), start=1):
        for tipo in pii.varrer_linha_pii(linha, nomes_rx=nomes_rx, emails_extra=emails):
            achados.append(_achado(tipo, caminho, numero, conteudo))
        if safety.tem_unicode_oculto(linha):
            achados.append(_achado("unicode_oculto", caminho, numero, conteudo))
    return achados


def auditar_staged(
    repo: str | os.PathLike[str],
    *,
    nomes: Iterable[str] = (),
    emails: Iterable[str] = (),
    nomes_status: str | None = None,
    apenas_alterados: bool = False,
    max_blob_bytes: int = 5 * 1024 * 1024,
) -> dict:
    """Audita o índice Git realmente staged (blobs reais, independente de worktree/.gitattributes)."""
    repo_path = pathlib.Path(repo)
    nomes_list = [str(n).strip() for n in nomes if str(n).strip()]
    emails_list = [str(e).strip() for e in emails if str(e).strip()]
    status_nomes = nomes_status if nomes_status is not None else ("OK" if nomes_list else "NAO_MEDIDO")

    if repo_path.is_dir() and not (repo_path / ".git").exists():
        try:
            topo = run_git(repo_path, "rev-parse", "--show-toplevel", check=False)
            if topo.returncode == 0:
                repo_path = pathlib.Path(topo.stdout.decode("utf-8", errors="replace").strip())
        except GitNaoMedido:
            pass
    if not repo_path.is_dir() or not (repo_path / ".git").exists():
        return {
            "veredito": "NAO_MEDIDO",
            "motivo": "pasta sem repositório Git",
            "achados": [],
            "flags_ocultas": [],
            "nomes_pessoais_status": status_nomes,
            "arquivos_staged": 0,
            "blobs_lidos": 0,
        }

    try:
        flags_ocultas = _ler_flags_ocultas(repo_path)
        stage_proc = run_git(repo_path, "ls-files", "--stage", "-z")
        alterados = _listar_staged_diff(repo_path) if apenas_alterados else None
        fora_do_indice = _contar_fora_do_indice(repo_path)
    except GitNaoMedido as exc:
        return {
            "veredito": "NAO_MEDIDO",
            "motivo": str(exc),
            "achados": [],
            "flags_ocultas": [],
            "nomes_pessoais_status": status_nomes,
            "arquivos_staged": 0,
            "blobs_lidos": 0,
        }

    entradas: list[tuple[str, str, str, str]] = []
    for raw in stage_proc.stdout.decode("utf-8", errors="replace").split("\0"):
        if not raw or "\t" not in raw:
            continue
        meta, caminho = raw.split("\t", 1)
        partes = meta.split()
        if len(partes) != 3:
            continue
        modo, sha, stage = partes
        if alterados is not None and caminho not in alterados:
            continue
        entradas.append((modo, sha, stage, caminho))

    achados: list[dict] = list(flags_ocultas)
    vistos_lower: dict[str, str] = {}
    pastas_lower: dict[str, str] = {}
    nomes_rx = pii.compilar_nomes(nomes_list)
    blobs_para_ler: list[str] = []
    para_ler: set[str] = set()

    for modo, sha, stage, caminho in entradas:
        chave_ci = caminho.replace("\\", "/").casefold()
        if chave_ci in vistos_lower and vistos_lower[chave_ci] != caminho:
            achados.append(_achado("colisao_case", caminho, 1, caminho, conflito=vistos_lower[chave_ci]))
        else:
            vistos_lower[chave_ci] = caminho
            if chave_ci in pastas_lower:
                achados.append(_achado("colisao_case", caminho, 1, caminho, conflito=pastas_lower[chave_ci]))
        # Docs/a e docs/b viram uma pasta só no Windows e no macOS.
        partes_dir = caminho.split("/")[:-1]
        for i in range(1, len(partes_dir) + 1):
            pasta = "/".join(partes_dir[:i])
            anterior = pastas_lower.setdefault(pasta.casefold(), pasta)
            if anterior != pasta:
                achados.append(_achado("colisao_case", pasta, 1, pasta, conflito=anterior))
                break
            arquivo = vistos_lower.get(pasta.casefold())
            if arquivo is not None:  # arquivo Docs e pasta docs/ nao cabem juntos
                achados.append(_achado("colisao_case", pasta, 1, pasta, conflito=arquivo))
                break
        for tipo in pii.varrer_linha_pii(caminho, nomes_rx=nomes_rx, emails_extra=emails_list):
            achados.append(_achado(tipo, f"(nome de arquivo {len(vistos_lower)})", 1, caminho))

        for problema in verificar_caminho_portavel(caminho):
            achados.append(_achado(problema["tipo"], caminho, 1, caminho, detalhe=problema["motivo"]))

        proibido = verificar_arquivo_proibido(caminho)
        if proibido:
            achados.append(_achado(proibido, caminho, 1, caminho))

        if modo == "120000":
            achados.append(_achado("symlink", caminho, 1, caminho))
            continue
        if modo == "160000":
            achados.append(_achado("submodulo", caminho, 1, caminho))
            continue
        if stage != "0":
            achados.append(_achado("conflito_indice", caminho, 1, caminho, stage=stage))
            continue
        if proibido:
            continue  # o nome ja recusa; o conteudo nem e pedido ao Git
        blobs_para_ler.append(sha)
        para_ler.add(caminho)

    try:
        blobs = _ler_blobs_batch(repo_path, blobs_para_ler)
    except GitNaoMedido as exc:
        return {
            "veredito": "NAO_MEDIDO",
            "motivo": str(exc),
            "achados": achados,
            "flags_ocultas": flags_ocultas,
            "nomes_pessoais_status": status_nomes,
            "arquivos_staged": len(entradas),
            "blobs_lidos": 0,
        }

    lidos = 0
    nao_lidos: list[dict] = []
    impedidos = 0
    for modo, sha, stage, caminho in entradas:
        if modo in ("120000", "160000") or stage != "0":
            continue
        if caminho not in para_ler:
            nao_lidos.append({"caminho": caminho, "motivo": "protegido"})
            continue
        conteudo = blobs.get(sha)
        if conteudo is None:
            continue
        if len(conteudo) > max_blob_bytes:
            achados.append(_achado("blob_grande_nao_lido", caminho, 1, str(len(conteudo))))
            continue
        lidos += 1
        impedidos += pacote_impedido(caminho, conteudo)
        motivo_nao_lido = conteudo_nao_lido(caminho, conteudo)
        if motivo_nao_lido:
            nao_lidos.append({"caminho": caminho, "motivo": motivo_nao_lido})
        if tem_credencial_de_pacote(caminho, conteudo):
            achados.append(_achado("arquivo_proibido", caminho, 1, conteudo))
        achados.extend(_varrer_conteudo_blob(caminho, conteudo, nomes_list, nomes_rx, emails_list))

    veredito = "RECUSADO" if achados else "NAO_MEDIDO" if impedidos else "LIMPO"
    return {
        "veredito": veredito,
        **({"pacote_sem_leitura": True, "motivo": f"{impedidos} pacote(s) sem leitura (teto, cifra ou ilegível)"}
           if veredito == "NAO_MEDIDO" else {}),
        "achados": achados,
        "flags_ocultas": flags_ocultas,
        "nomes_pessoais_status": status_nomes,
        "arquivos_staged": len(entradas),
        "blobs_lidos": lidos,
        "nao_lidos": nao_lidos,
        "fora_do_indice": fora_do_indice,
    }
