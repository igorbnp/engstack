"""Validação estrita de texto, identificadores, JSON e heurística de segredos sem eco.

Regras:
- Nunca ecoa o valor rejeitado em mensagens de erro.
- Rejeita BOM, chaves duplicadas antes do dict, NaN/Inf, controles Cc, bidi/joiners Cf e surrogates.
- Lança SafetyError com código estável.
"""
from __future__ import annotations

import hashlib
import json
import math
import re
import unicodedata
from typing import Any

# Padrões de chaves e segredos (fonte única compartilhada pelos demais módulos)
RX_CHAVE = re.compile(
    r"(?i)(?:\bid_" r"(?:rsa|dsa|ecdsa|ed25519)\b|\.ssh[/\\]|"
    r"-----BEGIN [A-Z0-9 ]*PRIV" r"ATE KEY-----|"
    r"-----BEGIN PGP PRIV" r"ATE KEY BLOCK-----|"
    r"AGE-SECRET-" r"KEY-1[0-9A-Z]+)"
)

RX_CRED_URL = re.compile(r"\b[a-zA-Z][a-zA-Z0-9+.-]{0,63}://[^/:\s@]*:[^/\s@]+@")

# Compartilhe a fronteira de palavra só entre alternativas consecutivas que a exigem.
RX_SEGREDO = re.compile(
    r"(?:\b(?:gh[oprsu]_[A-Za-z0-9]{20,}"
    r"|github_pat_[A-Za-z0-9_]{20,}"
    r"|(?:AKIA|ASIA)[0-9A-Z]{16}\b"
    r"|xox[baprs]-[A-Za-z0-9-]{10,}"
    r"|\d{8,10}:AA[A-Za-z0-9_-]{30,}"
    r"|sk-ant-[A-Za-z0-9_-]{20,}"
    r"|sk-proj-[A-Za-z0-9_-]{20,}"
    r"|sk-(?:svcacct-)?[A-Za-z0-9_-]{20,}"
    r"|AIza[A-Za-z0-9_-]{20,}"
    r"|[sr]k_live_[A-Za-z0-9]{16,}"
    r"|eyJ[\w-]{10,}\.[\w-]{10,}\.[\w-]{10,}"
    r"|[a-zA-Z][a-zA-Z0-9+.-]{0,63}://[^/:\s@]*:[^/\s@]+@)"
    r"""|(?i:(?:^|[{,\s])['"]?(?:[\w.-]*(?:password|passwd|senha|secret|token|api_key|apikey|_pass)|pwd)['"]?\s*[:=]\s*['"][^'"\s]{4,}['"])"""
    r"""|(?m:^[ \t]*(?:export[ \t]+)?[A-Z0-9_.-]*(?:PASSWORD|PASSWD|SENHA|SECRET|TOKEN|API_KEY|APIKEY|_PASS|PWD)[ \t]*=[ \t]*(?!(?:None|True|False|null|undefined|\$)\b)[^\s'"#;,(){}\[\]]{6,})"""
    r"|\bSG\.[A-Za-z0-9_-]{16,}\.[A-Za-z0-9_-]{20,}"
    r"|https?://(?:ptb\.|canary\.)?discord(?:app)?\.com/api/webhooks/\d{16,}/[A-Za-z0-9_-]{20,}"
    r"|https?://hooks\.slack\.com/services/T[A-Z0-9]{8,}/B[A-Z0-9]{8,}/[A-Za-z0-9]{20,}"
    r"|\b(?:glpat-[A-Za-z0-9_-]{16,}"
    r"|hf_[A-Za-z0-9]{20,}"
    r"|npm_[A-Za-z0-9]{20,}))"
)

# Caracteres invisíveis / bidi / formatadores explícitos (complementam categoria Unicode Cf)
INVISIVEIS_CF = frozenset({
    "\u00ad", "\u061c", "\u180e",
    "\u200b", "\u200c", "\u200d", "\u200e", "\u200f",
    "\u202a", "\u202b", "\u202c", "\u202d", "\u202e",
    "\u2060", "\u2061", "\u2062", "\u2063", "\u2064",
    "\u2066", "\u2067", "\u2068", "\u2069",
    "\ufeff",
})

_BOM_BYTES = (
    b"\xef\xbb\xbf",       # UTF-8
    b"\xff\xfe\x00\x00",   # UTF-32 LE
    b"\x00\x00\xfe\xff",   # UTF-32 BE
    b"\xff\xfe",           # UTF-16 LE
    b"\xfe\xff",           # UTF-16 BE
)

_ID_RX = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]*$")
_WIN_RESERVADOS = frozenset({
    "CON", "PRN", "AUX", "NUL",
    "COM1", "COM2", "COM3", "COM4", "COM5", "COM6", "COM7", "COM8", "COM9",
    "LPT1", "LPT2", "LPT3", "LPT4", "LPT5", "LPT6", "LPT7", "LPT8", "LPT9",
})


class SafetyError(ValueError):
    """Erro de validação com código estável e sem ecoar conteúdo sensível."""

    def __init__(self, code: str, message: str, *, field: str = "") -> None:
        self.code = code
        self.field = field
        prefix = f"[{code}]"
        if field:
            prefix += f" {field}:"
        super().__init__(f"{prefix} {message}")


def marca_segura(tipo: str, caminho: str, linha: int, conteudo: bytes | str = b"") -> str:
    """Hash curto determinístico para identificar achados sem vazar o valor."""
    if isinstance(conteudo, str):
        conteudo = conteudo.encode("utf-8", errors="replace")
    digest_conteudo = hashlib.sha256(conteudo).hexdigest()
    bruto = f"{tipo}|{caminho}|{linha}|{digest_conteudo}".encode("utf-8", errors="replace")
    return hashlib.sha256(bruto).hexdigest()[:12]


def achar_tipos_segredo(texto: str) -> list[str]:
    """Retorna apenas os tipos de segredo detectados, nunca o valor casado."""
    tipos: list[str] = []
    if RX_CHAVE.search(texto):
        tipos.append("chave")
    if RX_CRED_URL.search(texto):
        tipos.append("credencial_url")
    if RX_SEGREDO.search(texto):
        tipos.append("segredo")
    return tipos


def contem_segredo(texto: str) -> bool:
    """True se o texto aparenta conter segredo, chave privada ou credencial em URL."""
    if not texto:
        return False
    return bool(RX_CHAVE.search(texto) or RX_CRED_URL.search(texto) or RX_SEGREDO.search(texto))


def tem_unicode_oculto(texto: str) -> bool:
    """Detecta caracteres de formato/bidi/joiners (categoria Cf) ou controles invisíveis."""
    for ch in texto:
        if ch in INVISIVEIS_CF or unicodedata.category(ch) == "Cf":
            return True
    return False


def safe_text(
    value: Any,
    *,
    field: str = "text",
    max_len: int = 100_000,
    allow_newlines: bool = True,
    allow_tabs: bool = True,
    check_secrets: bool = True,
) -> str:
    """Valida texto estritamente sem ecoar o valor em caso de falha."""
    if not isinstance(value, str):
        raise SafetyError("INVALID_TEXT", "tipo deve ser str", field=field)
    if len(value) > max_len:
        raise SafetyError("TEXT_TOO_LONG", f"excede limite de {max_len} caracteres", field=field)

    # isprintable exclui todas as categorias C (inclusive BOM, Cf, Cs e Cc).
    # Preserve o diagnostico detalhado para controles e subclasses de str.
    if type(value) is not str or not value.isprintable():
        _validar_caracteres(value, field, allow_newlines, allow_tabs)

    if check_secrets and contem_segredo(value):
        raise SafetyError("SECRET_DETECTED", "possível segredo ou credencial detectada (valor omitido)", field=field)

    return value


def _validar_caracteres(value: str, field: str, allow_newlines: bool, allow_tabs: bool) -> None:
    for idx, ch in enumerate(value):
        if ch == "\ufeff":
            raise SafetyError("BOM_FORBIDDEN", f"BOM proibido na posição {idx}", field=field)
        cat = unicodedata.category(ch)
        if cat == "Cs":
            raise SafetyError("SURROGATE_CHAR", f"surrogate inválido na posição {idx}", field=field)
        if ch in INVISIVEIS_CF or cat == "Cf":
            raise SafetyError("BIDI_OR_FORMAT_CHAR", f"caractere Cf/bidi/joiner proibido (U+{ord(ch):04X})", field=field)
        if cat == "Cc":
            if allow_newlines and ch in ("\n", "\r"):
                continue
            if allow_tabs and ch == "\t":
                continue
            raise SafetyError("CONTROL_CHAR", f"caractere de controle Cc proibido (U+{ord(ch):04X})", field=field)


def safe_id(value: Any, *, field: str = "id", max_len: int = 64) -> str:
    """Valida identificador ASCII portátil (Windows + Linux), sem echo em erro."""
    if not isinstance(value, str):
        raise SafetyError("INVALID_ID", "identificador deve ser str", field=field)
    if not value or len(value) > max_len:
        raise SafetyError("INVALID_ID", f"tamanho deve estar entre 1 e {max_len}", field=field)
    if not _ID_RX.fullmatch(value):
        raise SafetyError("INVALID_ID", "apenas [A-Za-z0-9._-] começando por alfanumérico", field=field)
    if ".." in value:
        raise SafetyError("INVALID_ID", "sequência '..' proibida", field=field)
    if value.endswith("."):
        raise SafetyError("INVALID_ID", "não pode terminar com ponto", field=field)
    base = value.split(".", 1)[0].upper()
    if base in _WIN_RESERVADOS:
        raise SafetyError("INVALID_ID", "nome reservado no Windows", field=field)
    return value


def _validar_estrutura(
    obj: Any,
    *,
    field: str,
    max_depth: int,
    depth: int,
    check_secrets: bool,
    seen: set[int],
) -> Any:
    if depth > max_depth:
        raise SafetyError("JSON_TOO_DEEP", f"profundidade máxima {max_depth} excedida", field=field)
    if obj is None or isinstance(obj, bool):
        return obj
    if isinstance(obj, int):
        return obj
    if isinstance(obj, float):
        if not math.isfinite(obj):
            raise SafetyError("NON_FINITE_NUMBER", "NaN/Infinity proibido", field=field)
        return obj
    if isinstance(obj, str):
        return safe_text(obj, field=field, check_secrets=check_secrets)

    obj_id = id(obj)
    if obj_id in seen:
        raise SafetyError("CIRCULAR_REF", "referência circular proibida", field=field)

    if isinstance(obj, list):
        seen.add(obj_id)
        try:
            for i, item in enumerate(obj):
                _validar_estrutura(
                    item,
                    field=f"{field}[{i}]",
                    max_depth=max_depth,
                    depth=depth + 1,
                    check_secrets=check_secrets,
                    seen=seen,
                )
        finally:
            seen.remove(obj_id)
        return obj

    if isinstance(obj, dict):
        seen.add(obj_id)
        try:
            for k, v in obj.items():
                if not isinstance(k, str):
                    raise SafetyError("INVALID_KEY", "chave JSON deve ser str", field=field)
                safe_text(k, field=f"{field}.<key>", allow_newlines=False, allow_tabs=False, check_secrets=check_secrets)
                _validar_estrutura(
                    v,
                    field=f"{field}.{k}" if k.isascii() and k.isidentifier() else f"{field}[key]",
                    max_depth=max_depth,
                    depth=depth + 1,
                    check_secrets=check_secrets,
                    seen=seen,
                )
        finally:
            seen.remove(obj_id)
        return obj

    raise SafetyError("INVALID_JSON", f"tipo não suportado em JSON: {type(obj).__name__}", field=field)


def safe_json(
    value: Any,
    *,
    field: str = "json",
    max_depth: int = 32,
    check_secrets: bool = True,
) -> Any:
    """Valida recursivamente estrutura JSON já parseada sem ecoar valores."""
    return _validar_estrutura(
        value,
        field=field,
        max_depth=max_depth,
        depth=0,
        check_secrets=check_secrets,
        seen=set(),
    )


def loads_json(
    raw: str | bytes,
    *,
    field: str = "json",
    max_depth: int = 32,
    max_bytes: int = 5 * 1024 * 1024,
    check_secrets: bool = True,
) -> Any:
    """Parse JSON estrito: rejeita BOM, chaves duplicadas, NaN/Inf, Cc/Cf/bidi e segredos."""
    if isinstance(raw, bytes):
        if len(raw) > max_bytes:
            raise SafetyError("TEXT_TOO_LONG", f"JSON excede {max_bytes} bytes", field=field)
        for bom in _BOM_BYTES:
            if raw.startswith(bom):
                raise SafetyError("BOM_FORBIDDEN", "BOM proibido em JSON", field=field)
        try:
            texto = raw.decode("utf-8", errors="strict")
        except UnicodeDecodeError as exc:
            raise SafetyError("INVALID_ENCODING", "UTF-8 inválido", field=field) from exc
    elif isinstance(raw, str):
        encoded_len = len(raw.encode("utf-8", errors="replace"))
        if encoded_len > max_bytes:
            raise SafetyError("TEXT_TOO_LONG", f"JSON excede {max_bytes} bytes", field=field)
        if "\ufeff" in raw:
            raise SafetyError("BOM_FORBIDDEN", "BOM proibido em JSON", field=field)
        texto = raw
    else:
        raise SafetyError("INVALID_JSON", "entrada deve ser str ou bytes", field=field)

    def _no_duplicates(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
        resultado: dict[str, Any] = {}
        for k, _v in pairs:
            if k in resultado:
                raise SafetyError("DUPLICATE_KEY", "chave duplicada detectada (nome omitido)", field=field)
            resultado[k] = _v
        return resultado

    def _reject_constant(token: str) -> Any:
        raise SafetyError("NON_FINITE_NUMBER", f"constante não finita proibida: {token}", field=field)

    try:
        parsed = json.loads(
            texto,
            object_pairs_hook=_no_duplicates,
            parse_constant=_reject_constant,
        )
    except SafetyError:
        raise
    except (json.JSONDecodeError, ValueError) as exc:
        raise SafetyError("INVALID_JSON", f"sintaxe JSON inválida ({exc.__class__.__name__})", field=field) from exc

    return safe_json(parsed, field=field, max_depth=max_depth, check_secrets=check_secrets)
