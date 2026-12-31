"""Modelo canonico de ficha Markdown com frontmatter YAML simples (stdlib).

Sem PyYAML, sem dependencias externas, 100% portavel Windows e Linux.
Inclui deteccao basica de segredos obvios sem ecoar o valor encontrado.
"""
from __future__ import annotations

import hashlib
import os
import re
import sys
import tempfile
import threading
import time
from contextlib import contextmanager
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterator

ESCOPOS = ("projeto", "privado")
TIPOS = ("decisao", "restricao", "preferencia", "armadilha", "procedimento", "handoff")
ESTADOS = ("proposta", "ativa", "substituida", "arquivada", "expirada", "esquecida")
CAMPOS_OBRIGATORIOS = ("id", "escopo", "tipo", "estado", "origem", "criado_em", "revisao")
ORDEM_CAMPOS = (
    "id",
    "escopo",
    "tipo",
    "estado",
    "origem",
    "criado_em",
    "revisao",
    "revisar_em",
    "substitui",
    "titulo",
    "tags",
)

_ID_RE = re.compile(r"^[a-z0-9][a-z0-9._-]{0,119}$")
_WIN_RESERVADOS = frozenset({
    "CON", "PRN", "AUX", "NUL",
    "COM1", "COM2", "COM3", "COM4", "COM5", "COM6", "COM7", "COM8", "COM9",
    "LPT1", "LPT2", "LPT3", "LPT4", "LPT5", "LPT6", "LPT7", "LPT8", "LPT9",
})

# Regras de deteccao de segredos obvios: reporta apenas o nome da regra, nunca o trecho.
_REGRAS_SEGREDO: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("chave_privada_pem", re.compile(r"-----BEGIN (?:[A-Z0-9 ]+ )?PRIVATE KEY-----")),
    ("chave_age", re.compile(r"\bAGE-SECRET-KEY-1[0-9A-Z]{20,}\b")),
    ("aws_access_key", re.compile(r"\b(?:AKIA|ASIA)[0-9A-Z]{16}\b")),
    ("github_token", re.compile(r"\b(?:gh[pousr]_[A-Za-z0-9_]{20,}|github_pat_[A-Za-z0-9_]{20,})\b")),
    ("openai_anthropic_key", re.compile(r"\bsk-(?:proj-|ant-)?[A-Za-z0-9_-]{20,}\b")),
    ("google_api_key", re.compile(r"\bAIza[0-9A-Za-z_-]{30,}\b")),
    ("slack_token", re.compile(r"\bxox[baprs]-[0-9A-Za-z-]{16,}\b")),
    ("jwt", re.compile(r"\beyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\b")),
    ("credencial_em_url", re.compile(r"[a-zA-Z][a-zA-Z0-9+.-]*://[^\s:/@]+:[^\s/@]+@[^\s/]+")),
    (
        # Senha dita em prosa: "senha do banco: Casa2024!", "a senha e BananaVerde2024".
        # Exige letra e digito juntos, para nao recusar "senha: minimo de 12 caracteres".
        "senha_em_prosa",
        re.compile(
            r"(?i)\b(?:senha|password|passwd|pwd)\b[^\n:=]{0,30}?(?:[:=]|\b(?:e|é|eh|era|is)\b)\s*['\"`]?"
            r"(?=[^\s'\"`]*[a-z])(?=[^\s'\"`]*\d)[^\s'\"`]{6,}"
        ),
    ),
    (
        # "a senha: Casa 2024!": duas partes que fecham a frase ou as aspas.
        "senha_com_espaco",
        re.compile(
            r"(?im)\b(?:senha|password|passwd|pwd)\b[^\n:=]{0,30}?[:=][^\S\n]*['\"`]?"
            r"[a-z]{3,}[^\S\n]+(?=[^\s'\"`]*\d{3})[^\s'\"`]+['\"`]?[^\S\n]*[.;]?$"
        ),
    ),
    (
        "senha_numerica",
        re.compile(
            r"(?i)\b(?:senha|pin)\b(?:[^\n:=\d]{0,30}?(?:[:=]|\b(?:e|é|eh|era|is)\b))?\s*['\"`]?\d{6,}\b"
        ),
    ),
    (
        # "api key X" sem separador: exige letra e digito, para nao recusar "API key authentication".
        "api_key_em_prosa",
        re.compile(
            r"(?i)\bapi[ _-]?key\b[^\S\n]+['\"`]?(?=[a-z0-9/+=._-]*[a-z])(?=[a-z0-9/+=._-]*\d)[a-z0-9/+=._-]{8,}"
        ),
    ),
    (
        "atribuicao_segredo",
        re.compile(
            r"(?i)\b(?:password|passwd|senha|api[ _-]?key|secret|client[_-]?secret|access[_-]?token|auth[_-]?token)\b"
            r"\s*[:=]\s*['\"]?[A-Za-z0-9/+=._-]{12,}['\"]?"
        ),
    ),
)

_LOCKS_INTERNOS_GUARD = threading.Lock()
_LOCKS_INTERNOS: dict[str, threading.RLock] = {}


class ErroMemoria(Exception):
    """Erro base do motor de memoria."""


class ErroValidacao(ErroMemoria):
    """Dados ou transicao de estado invalidos."""


class ErroSegredo(ErroValidacao):
    """Segredo obvio detectado em conteudo ou metadados (sem eco)."""


class ErroConflitoCAS(ErroMemoria):
    """Revisao esperada divergiu da revisao atual apos lock."""


class ErroNaoEncontrada(ErroMemoria):
    """Ficha nao encontrada no escopo informado."""


class ErroQuarentena(ErroMemoria):
    """Memoria privada em quarentena: ativacao e leitura ativa recusadas."""


class ErroLock(ErroMemoria):
    """Nao foi possivel adquirir o lock de arquivo dentro do tempo limite."""


def agora_utc() -> datetime:
    return datetime.now(timezone.utc).replace(microsecond=0)


def formatar_iso_utc(dt: datetime) -> str:
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    else:
        dt = dt.astimezone(timezone.utc)
    return dt.replace(microsecond=0).isoformat().replace("+00:00", "Z")


def parse_iso_utc(valor: str) -> datetime:
    if not isinstance(valor, str) or not valor.strip():
        raise ErroValidacao("data ISO UTC ausente ou vazia")
    texto = valor.strip()
    if texto.endswith("Z"):
        texto = texto[:-1] + "+00:00"
    try:
        dt = datetime.fromisoformat(texto)
    except ValueError as exc:
        raise ErroValidacao(f"data ISO UTC invalida: '{valor}'") from exc
    if dt.tzinfo is None:
        if re.fullmatch(r"\d{4}-\d{2}-\d{2}", texto):
            # Data simples vale ate o fim do dia em UTC, para nao vencer na vespera.
            return dt.replace(hour=23, minute=59, second=59, tzinfo=timezone.utc)
        raise ErroValidacao("data ISO deve incluir fuso horario explicito (ex.: Z ou +00:00)")
    return dt.astimezone(timezone.utc)


def hash_id(ficha_id: str) -> str:
    """Hash opaco deterministico do id para tombstones."""
    return hashlib.sha256(ficha_id.encode("utf-8")).hexdigest()


def validar_id(ficha_id: str) -> str:
    if (
        not isinstance(ficha_id, str)
        or not _ID_RE.fullmatch(ficha_id)
        or ".." in ficha_id
        or ficha_id.endswith(".")
    ):
        raise ErroValidacao(
            "id invalido: use apenas letras minusculas, numeros, '.', '_' ou '-' "
            "(1-120 chars, sem '..' nem '.' final)"
        )
    base = ficha_id.split(".", 1)[0].upper()
    if base in _WIN_RESERVADOS:
        raise ErroValidacao(f"id invalido: '{ficha_id}' e nome reservado no Windows")
    return ficha_id


def verificar_sem_segredo(texto: str, campo: str = "conteudo") -> None:
    """Recusa segredos obvios sem jamais ecoar o trecho encontrado."""
    if not texto:
        return
    for nome_regra, padrao in _REGRAS_SEGREDO:
        if padrao.search(texto):
            raise ErroSegredo(f"possivel segredo detectado em '{campo}' (regra: {nome_regra}); valor omitido")


def dado_pessoal_em(ficha: "Ficha") -> str | None:
    """Nome do dado pessoal que iria para o Git no escopo projeto, sem o valor."""
    from ferramentas.seguranca.pii import email_pessoal, tem_cpf

    if ficha.escopo != "projeto":
        return None
    for linha in "\n".join((ficha.origem, ficha.titulo, " ".join(ficha.tags), ficha.corpo)).splitlines():
        if tem_cpf(linha):
            return "CPF"
        if email_pessoal(linha):
            return "e-mail pessoal"
    return None


def _parse_escalar_yaml(bruto: str) -> Any:
    s = bruto.strip()
    if s == "" or s in ("null", "Null", "NULL", "~"):
        return None
    if s == "true" or s == "True":
        return True
    if s == "false" or s == "False":
        return False
    if len(s) >= 2 and s[0] == '"' and s[-1] == '"':
        inner = s[1:-1]
        out: list[str] = []
        i = 0
        while i < len(inner):
            ch = inner[i]
            if ch == "\\" and i + 1 < len(inner):
                nxt = inner[i + 1]
                mapa = {"n": "\n", "r": "\r", "t": "\t", '"': '"', "\\": "\\"}
                out.append(mapa.get(nxt, nxt))
                i += 2
            else:
                out.append(ch)
                i += 1
        return "".join(out)
    if len(s) >= 2 and s[0] == "'" and s[-1] == "'":
        return s[1:-1].replace("''", "'")
    if s.startswith("[") and s.endswith("]"):
        miolo = s[1:-1].strip()
        if not miolo:
            return []
        itens: list[Any] = []
        buf: list[str] = []
        aspas: str | None = None
        escape = False
        for ch in miolo:
            if escape:
                buf.append(ch)
                escape = False
            elif ch == "\\" and aspas == '"':
                buf.append(ch)
                escape = True
            elif ch in ('"', "'"):
                if aspas is None:
                    aspas = ch
                elif aspas == ch:
                    aspas = None
                buf.append(ch)
            elif ch == "," and aspas is None:
                itens.append(_parse_escalar_yaml("".join(buf)))
                buf = []
            else:
                buf.append(ch)
        if buf:
            itens.append(_parse_escalar_yaml("".join(buf)))
        return itens
    if re.fullmatch(r"-?\d+", s):
        return int(s)
    return s


def _serializar_escalar_yaml(valor: Any) -> str:
    if valor is None:
        return "null"
    if isinstance(valor, bool):
        return "true" if valor else "false"
    if isinstance(valor, int):
        return str(valor)
    if isinstance(valor, (list, tuple)):
        if not valor:
            return "[]"
        return "[" + ", ".join(_serializar_escalar_yaml(v) for v in valor) + "]"
    s = str(valor)
    precisa_aspas = (
        s == ""
        or s != s.strip()
        or s.lower() in ("null", "true", "false", "~")
        or bool(re.fullmatch(r"-?\d+", s))
        or any(c in s for c in (":", "#", "[", "]", "{", "}", ",", "\n", "\r", '"', "'"))
        or s.startswith(("-", "?", "*", "&", "!", "|", ">", "%", "@", "`"))
    )
    if precisa_aspas:
        escapado = (
            s.replace("\\", "\\\\")
            .replace('"', '\\"')
            .replace("\n", "\\n")
            .replace("\r", "\\r")
            .replace("\t", "\\t")
        )
        return f'"{escapado}"'
    return s


def parse_frontmatter(texto: str) -> tuple[dict[str, Any], str]:
    """Separa frontmatter YAML simples e corpo Markdown (aceita BOM e CRLF)."""
    normalizado = texto.lstrip("\ufeff").replace("\r\n", "\n").replace("\r", "\n")
    if not normalizado.startswith("---\n"):
        raise ErroValidacao("ficha sem frontmatter YAML inicial ('---')")
    linhas = normalizado.split("\n")
    fim_idx = None
    for i in range(1, len(linhas)):
        if linhas[i].strip() == "---":
            fim_idx = i
            break
    if fim_idx is None:
        raise ErroValidacao("frontmatter YAML nao fechado (falta '---')")

    dados: dict[str, Any] = {}
    chave_lista: str | None = None
    for num, linha in enumerate(linhas[1:fim_idx], start=2):
        if not linha.strip() or linha.lstrip().startswith("#"):
            continue
        if linha.startswith((" ", "\t")) and linha.lstrip().startswith("- "):
            if chave_lista is None or not isinstance(dados.get(chave_lista), list):
                raise ErroValidacao(f"item de lista sem chave no frontmatter (linha {num})")
            dados[chave_lista].append(_parse_escalar_yaml(linha.lstrip()[2:]))
            continue
        if ":" not in linha:
            raise ErroValidacao(f"linha invalida no frontmatter (linha {num})")
        chave, resto = linha.split(":", 1)
        chave = chave.strip()
        if not chave:
            raise ErroValidacao(f"chave vazia no frontmatter (linha {num})")
        if chave in dados:
            raise ErroValidacao(f"chave duplicada no frontmatter: '{chave}'")
        if resto.strip() == "":
            # Pode ser lista na linha seguinte ou null
            dados[chave] = []
            chave_lista = chave
        else:
            dados[chave] = _parse_escalar_yaml(resto)
            chave_lista = None

    # Normaliza chaves que ficaram como lista vazia sem itens (mantem como None se nao for tags)
    for k, v in list(dados.items()):
        if isinstance(v, list) and not v and k != "tags":
            dados[k] = None

    corpo = "\n".join(linhas[fim_idx + 1 :])
    if corpo.startswith("\n"):
        corpo = corpo[1:]
    return dados, corpo.rstrip("\n")


def serializar_frontmatter(dados: dict[str, Any], corpo: str) -> str:
    linhas = ["---"]
    vistas: set[str] = set()
    for chave in ORDEM_CAMPOS:
        if chave in dados:
            valor = dados[chave]
            if valor is None and chave not in CAMPOS_OBRIGATORIOS:
                continue
            if chave == "tags" and not valor:
                continue
            linhas.append(f"{chave}: {_serializar_escalar_yaml(valor)}")
            vistas.add(chave)
    for chave in sorted(dados):
        if chave not in vistas and dados[chave] is not None:
            linhas.append(f"{chave}: {_serializar_escalar_yaml(dados[chave])}")
    linhas.append("---")
    corpo_limpo = corpo.replace("\r\n", "\n").replace("\r", "\n").rstrip("\n")
    if corpo_limpo:
        return "\n".join(linhas) + "\n\n" + corpo_limpo + "\n"
    return "\n".join(linhas) + "\n"


@dataclass(frozen=True)
class Ficha:
    id: str
    escopo: str
    tipo: str
    estado: str
    origem: str
    criado_em: str
    revisao: int
    revisar_em: str | None = None
    substitui: str | None = None
    titulo: str = ""
    tags: tuple[str, ...] = ()
    corpo: str = ""
    extras: dict[str, Any] = field(default_factory=dict)

    def validar(self, verificar_segredos: bool = True) -> None:
        validar_id(self.id)
        if self.escopo not in ESCOPOS:
            raise ErroValidacao(f"escopo invalido: '{self.escopo}' (use {', '.join(ESCOPOS)})")
        if self.tipo not in TIPOS:
            raise ErroValidacao(f"tipo invalido: '{self.tipo}' (use {', '.join(TIPOS)})")
        if self.estado not in ESTADOS:
            raise ErroValidacao(f"estado invalido: '{self.estado}' (use {', '.join(ESTADOS)})")
        if not isinstance(self.origem, str) or not self.origem.strip():
            raise ErroValidacao("campo obrigatorio 'origem' vazio")
        formatar_iso_utc(parse_iso_utc(self.criado_em))
        if isinstance(self.revisao, bool) or not isinstance(self.revisao, int) or self.revisao < 1:
            raise ErroValidacao("campo obrigatorio 'revisao' deve ser inteiro >= 1")
        if self.revisar_em is not None:
            parse_iso_utc(self.revisar_em)
        if self.substitui is not None:
            validar_id(self.substitui)
            if self.substitui == self.id:
                raise ErroValidacao("'substitui' nao pode apontar para o proprio id")
        if verificar_segredos:
            try:
                verificar_sem_segredo(self.origem, "origem")
                verificar_sem_segredo(self.titulo, "titulo")
                for tag in self.tags:
                    verificar_sem_segredo(tag, "tags")
                verificar_sem_segredo(self.corpo, "corpo")
                for k, v in self.extras.items():
                    if v is not None:
                        verificar_sem_segredo(str(v), f"extra.{k}")
            except ErroSegredo as exc:
                raise ErroSegredo(f"ficha '{self.id}' (arquivo fichas/{self.id}.md): {exc}") from None

    def expirada_em(self, agora: datetime) -> bool:
        if self.revisar_em is None:
            return False
        return parse_iso_utc(self.revisar_em) <= agora.astimezone(timezone.utc)

    def resumo(self, max_chars: int = 240) -> str:
        partes: list[str] = []
        if self.titulo.strip():
            partes.append(self.titulo.strip())
        linhas_corpo = [l.strip() for l in self.corpo.splitlines() if l.strip()]
        if linhas_corpo:
            texto_corpo = " ".join(linhas_corpo)
            if partes:
                partes.append("— " + texto_corpo)
            else:
                partes.append(texto_corpo)
        texto = " ".join(partes)
        if len(texto) <= max_chars:
            return texto
        return texto[: max(1, max_chars - 1)].rstrip() + "…"

    def para_dict_frontmatter(self) -> dict[str, Any]:
        dados: dict[str, Any] = {
            "id": self.id,
            "escopo": self.escopo,
            "tipo": self.tipo,
            "estado": self.estado,
            "origem": self.origem,
            "criado_em": formatar_iso_utc(parse_iso_utc(self.criado_em)),
            "revisao": self.revisao,
        }
        if self.revisar_em is not None:
            dados["revisar_em"] = formatar_iso_utc(parse_iso_utc(self.revisar_em))
        if self.substitui is not None:
            dados["substitui"] = self.substitui
        if self.titulo:
            dados["titulo"] = self.titulo
        if self.tags:
            dados["tags"] = list(self.tags)
        for k, v in self.extras.items():
            if k not in dados and v is not None:
                dados[k] = v
        return dados

    def para_markdown(self) -> str:
        self.validar()
        return serializar_frontmatter(self.para_dict_frontmatter(), self.corpo)

    @classmethod
    def de_markdown(cls, texto: str, *, verificar_segredos: bool = False) -> "Ficha":
        dados, corpo = parse_frontmatter(texto)
        faltando = [c for c in CAMPOS_OBRIGATORIOS if c not in dados or dados[c] is None]
        if faltando:
            raise ErroValidacao(f"campos obrigatorios ausentes: {', '.join(faltando)}")
        tags_raw = dados.get("tags")
        if tags_raw is None:
            tags: tuple[str, ...] = ()
        elif isinstance(tags_raw, list):
            tags = tuple(str(t).strip() for t in tags_raw if str(t).strip())
        else:
            tags = (str(tags_raw).strip(),) if str(tags_raw).strip() else ()
        revisar_em_raw = dados.get("revisar_em")
        substitui_raw = dados.get("substitui")
        conhecidos = set(ORDEM_CAMPOS)
        extras = {k: v for k, v in dados.items() if k not in conhecidos}
        ficha = cls(
            id=str(dados["id"]),
            escopo=str(dados["escopo"]),
            tipo=str(dados["tipo"]),
            estado=str(dados["estado"]),
            origem=str(dados["origem"]),
            criado_em=str(dados["criado_em"]),
            revisao=dados["revisao"],
            revisar_em=str(revisar_em_raw) if revisar_em_raw is not None else None,
            substitui=str(substitui_raw) if substitui_raw is not None else None,
            titulo=str(dados.get("titulo") or ""),
            tags=tags,
            corpo=corpo,
            extras=extras,
        )
        ficha.validar(verificar_segredos=verificar_segredos)
        return ficha


def trocar_arquivo(origem: Path | str, destino: Path | str, *, prazo_s: float = 2.0) -> None:
    """``os.replace`` que espera antivirus ou indexador soltar o arquivo no Windows.

    Fora do Windows, ou passado o prazo, o erro original sobe: nada e escondido.
    """
    fim = time.monotonic() + prazo_s
    while True:
        try:
            os.replace(origem, destino)
            return
        except PermissionError:
            if sys.platform != "win32" or time.monotonic() >= fim:
                raise
            time.sleep(0.02)


def escrever_atomico(caminho: Path, conteudo: str) -> None:
    """Grava UTF-8 LF sem BOM em arquivo temporario no mesmo volume e troca atomicamente."""
    caminho.parent.mkdir(parents=True, exist_ok=True)
    dados = conteudo.replace("\r\n", "\n").replace("\r", "\n").encode("utf-8")
    fd, tmp_nome = tempfile.mkstemp(prefix=f".{caminho.name}.", suffix=".tmp", dir=str(caminho.parent))
    tmp = Path(tmp_nome)
    try:
        with os.fdopen(fd, "wb") as f:
            f.write(dados)
            f.flush()
            os.fsync(f.fileno())
        trocar_arquivo(tmp, caminho)
    except Exception:
        try:
            tmp.unlink(missing_ok=True)
        except OSError:
            pass
        raise


def _rlock_para(caminho: Path) -> threading.RLock:
    chave = os.path.normcase(str(caminho.resolve()))
    with _LOCKS_INTERNOS_GUARD:
        lock = _LOCKS_INTERNOS.get(chave)
        if lock is None:
            lock = threading.RLock()
            _LOCKS_INTERNOS[chave] = lock
        return lock


@contextmanager
def trava_arquivo(caminho: Path, timeout_s: float = 10.0, *, criar: bool = True) -> Iterator[None]:
    """Lock exclusivo cross-platform; criar=False nao inicia nem modifica o arquivo."""
    if criar:
        caminho.parent.mkdir(parents=True, exist_ok=True)
    rlock = _rlock_para(caminho)
    prazo = time.monotonic() + timeout_s
    if not rlock.acquire(timeout=timeout_s):
        raise ErroLock(f"timeout ao aguardar lock interno: {caminho.name}")
    fd: int | None = None
    travado = False
    try:
        fd = os.open(str(caminho), os.O_RDWR | (os.O_CREAT if criar else 0), 0o600)
        if os.fstat(fd).st_size == 0:
            if not criar:
                raise ErroLock(f"lock nao inicializado: {caminho.name}")
            os.write(fd, b"\0")
            os.fsync(fd)
        while True:
            try:
                if sys.platform == "win32":
                    import msvcrt

                    os.lseek(fd, 0, os.SEEK_SET)
                    msvcrt.locking(fd, msvcrt.LK_NBLCK, 1)
                else:
                    import fcntl

                    fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
                travado = True
                break
            except OSError:
                if time.monotonic() >= prazo:
                    raise ErroLock(f"timeout ao adquirir lock de arquivo: {caminho.name}")
                time.sleep(0.02)
        yield
    finally:
        if fd is not None:
            if travado:
                try:
                    if sys.platform == "win32":
                        import msvcrt

                        os.lseek(fd, 0, os.SEEK_SET)
                        msvcrt.locking(fd, msvcrt.LK_UNLCK, 1)
                    else:
                        import fcntl

                        fcntl.flock(fd, fcntl.LOCK_UN)
                except OSError:
                    pass
            try:
                os.close(fd)
            except OSError:
                pass
        rlock.release()
