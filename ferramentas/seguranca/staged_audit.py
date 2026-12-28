"""Auditoria do índice Git realmente staged (independente de .gitattributes e worktree).

Verifica:
- Blobs realmente staged via `git ls-files --stage -z` + `git cat-file --batch`
- Flags ocultas no índice (`assume-unchanged`, `skip-worktree`)
- Caminhos não portáveis Windows/Linux (nomes reservados, colisão case-insensitive, trailing space/dot)
- Arquivos proibidos (`.env`, `.age`, `.sqlite`, `.pem`, `.key`, etc.)
- Symlinks/submódulos, segredos, chaves, PII e caracteres bidi/Cf nos bytes reais staged.
"""
from __future__ import annotations

import os
import pathlib
import shutil
import subprocess
from typing import Iterable

from . import pii, safety

TIMEOUT_GIT = 120
EMPTY_TREE_SHA = "4b825dc642cb6eb9a060e54bf8d69288fbee4904"

_WIN_RESERVADOS = frozenset({
    "CON", "PRN", "AUX", "NUL",
    "COM1", "COM2", "COM3", "COM4", "COM5", "COM6", "COM7", "COM8", "COM9",
    "LPT1", "LPT2", "LPT3", "LPT4", "LPT5", "LPT6", "LPT7", "LPT8", "LPT9",
})
_WIN_CHARS_INVALIDOS = frozenset('<>:"|?*')

_EXT_PROIBIDAS = frozenset({
    ".age", ".sqlite", ".sqlite3", ".db", ".pem", ".key", ".p12", ".pfx", ".jks", ".keystore",
})
_NOMES_PROIBIDOS = frozenset({
    ".env", "credentials.json",
    *(f"id_{alg}" for alg in ("rsa", "dsa", "ecdsa", "ed25519")),
})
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
    return env


def run_git(repo: str | os.PathLike[str], *args: str, entrada: bytes | None = None, check: bool = True) -> subprocess.CompletedProcess[bytes]:
    """Executa comando Git somente-leitura com ambiente sanitizado e quotepath desligado."""
    if shutil.which("git") is None:
        raise GitNaoMedido("git não encontrado no PATH")
    cmd = ["git", "-C", str(repo), "-c", "core.quotepath=false", *args]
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


def eh_binario(caminho: str, bruto: bytes) -> bool:
    """Heurística simples para diferenciar blobs binários de texto UTF-8."""
    ext = pathlib.PurePosixPath(caminho).suffix.lower()
    if ext in _EXT_BIN_PULAR_TEXTO or ext in {".exe", ".dll", ".so", ".bin", ".pyc"}:
        return True
    if b"\x00" in bruto[:8192]:
        return True
    try:
        bruto.decode("utf-8")
    except UnicodeDecodeError:
        return True
    return False


def _eh_so_por_fora(caminho: str, bruto: bytes) -> bool:
    ext = pathlib.PurePosixPath(caminho).suffix.lower()
    if ext in _EXT_BIN_PULAR_TEXTO:
        return True
    return bruto.startswith((b"\x89PNG", b"PK\x03\x04", b"%PDF", b"GIF8", b"\xff\xd8\xff"))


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
    nome = pathlib.PurePosixPath(rel_path.replace("\\", "/")).name.lower()
    if nome in _NOMES_PROIBIDOS:
        return "arquivo_proibido"
    if nome.startswith(".env."):
        return "arquivo_env_proibido"
    for ext in _EXT_PROIBIDAS:
        if nome.endswith(ext):
            return "extensao_proibida"
    return None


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
    if eh_binario(caminho, conteudo):
        texto = conteudo.decode("latin-1")
        if not _eh_so_por_fora(caminho, conteudo):
            texto += "\n" + conteudo.decode("utf-16-le", "replace") + "\n" + conteudo.decode("utf-16-be", "replace")
        for tipo in safety.achar_tipos_segredo(texto):
            achados.append(_achado(tipo, caminho, 1, conteudo, binario=True))
        baixo = conteudo.lower()
        if emails and pii.nos_bytes(baixo, emails):
            achados.append(_achado("e-mail", caminho, 1, conteudo, binario=True))
        if nomes_list and pii.nos_bytes(baixo, pii.variantes_nome(nomes_list)):
            achados.append(_achado("nome", caminho, 1, conteudo, binario=True))
        return achados

    texto = conteudo.decode("utf-8", errors="replace")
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
    blobs_para_ler: list[str] = []

    for modo, sha, stage, caminho in entradas:
        chave_ci = caminho.replace("\\", "/").casefold()
        if chave_ci in vistos_lower and vistos_lower[chave_ci] != caminho:
            achados.append(_achado("colisao_case", caminho, 1, caminho, conflito=vistos_lower[chave_ci]))
        else:
            vistos_lower[chave_ci] = caminho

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
        blobs_para_ler.append(sha)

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

    nomes_rx = pii.compilar_nomes(nomes_list)
    lidos = 0
    for modo, sha, stage, caminho in entradas:
        if modo in ("120000", "160000") or stage != "0":
            continue
        conteudo = blobs.get(sha)
        if conteudo is None:
            continue
        if len(conteudo) > max_blob_bytes:
            achados.append(_achado("blob_grande_nao_lido", caminho, 1, str(len(conteudo))))
            continue
        lidos += 1
        achados.extend(_varrer_conteudo_blob(caminho, conteudo, nomes_list, nomes_rx, emails_list))

    veredito = "RECUSADO" if achados else "LIMPO"
    return {
        "veredito": veredito,
        "achados": achados,
        "flags_ocultas": flags_ocultas,
        "nomes_pessoais_status": status_nomes,
        "arquivos_staged": len(entradas),
        "blobs_lidos": lidos,
    }
