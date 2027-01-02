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

# Formatos comuns que a expressão acima não cobre. Valor precisa misturar letra e
# dígito, para não acusar prosa ("senha: obrigatória").
_VALOR = r"""['"`]?(?=[^\s'"`,;]{0,199}[A-Za-z])(?=[^\s'"`,;]{0,199}\d)[^\s'"`,;(){}\[\]]{%d,200}"""
# Leitura de propriedade sem aspas (`response.pageTokenV2`, `pagination.v2.nextToken`)
# e codigo, nao segredo. Valores entre aspas continuam sujeitos a deteccao.
_VALOR_SEM_PROPRIEDADE = r"(?![A-Za-z_$][A-Za-z0-9_$]*(?:\.[A-Za-z_$][A-Za-z0-9_$]*)+)" + _VALOR
RX_SEGREDO_COMUM = re.compile(
    r"(?:(?<![A-Za-z0-9_])(?:"
    r"sk_test_[A-Za-z0-9]{16,}"
    r"|GOCSPX-[A-Za-z0-9_-]{20,}"
    r"|ya29\.[A-Za-z0-9_-]{20,}"
    r"|pypi-[A-Za-z0-9_-]{32,}"
    r"|xapp-\d-[A-Za-z0-9-]{20,}"
    r"|AccountKey=[A-Za-z0-9+/]{40,}={0,2}"
    r"|[Bb]earer[ \t]+(?=[A-Za-z0-9._~+/-]{0,199}\d)[A-Za-z0-9._~+/-]{20,200}"
    r")"
    r"|(?i:[\w.-]{0,60}(?:secret|private|access|encryption|signing|account)[_-]?(?:access[_-]?)?key)['\"]?[ \t]*[:=][ \t]*" + _VALOR % 16
    # Inicio de linha e configuracao: aceita ':' ou '='. Fora do inicio (codigo
    # const/let/export), exige '=' e recusa leitura de propriedade com ponto;
    # ':' em assinatura TS `(token: Tipo)` nao vira falso positivo.
    + r"|(?i:^[ \t]*(?:-[ \t]+|export[ \t]+)?[\w.-]{0,60}token)[ \t]*[:=][ \t]*" + _VALOR % 16
    + r"|(?i:^[ \t]*(?:-[ \t]+|export[ \t]+)?[\w.-]{0,60}(?:secret|api_?key))['\"]?[ \t]*[:=][ \t]*" + _VALOR % 16
    + r"|(?i:(?:^|[\s;,(\[])[ \t]*(?:(?:const|let|var)[ \t]+|export[ \t]+|-[ \t]+)?[\w.-]{0,60}token)[ \t]*=[ \t]*" + _VALOR_SEM_PROPRIEDADE % 16
    + r"|(?i:(?:^|[\s;,(\[])[ \t]*(?:(?:const|let|var)[ \t]+|export[ \t]+|-[ \t]+)?[\w.-]{0,60}(?:secret|api_?key))['\"]?[ \t]*=[ \t]*" + _VALOR_SEM_PROPRIEDADE % 16
    + r"|(?i:(?:^|[\s{,(\"'._-])(?:password|passwd|senha|passphrase|credencial))['\"]?[ \t]*[:=][ \t]*" + _VALOR % 8
    + r"|(?i:^[ \t]*(?:export[ \t]+)?[\w.-]{0,60}(?:password|passwd|senha|passphrase))[ \t]*=[ \t]*\"[^\"\n$]*\d[^\"\n$]*\""
    r")",
    re.M,
)
_RX_ATRIBUICAO = re.compile(r"^[^:=]{0,200}[:=][ \t]*['\"`]?(.*?)['\"`]?$", re.S)
_RX_VALOR_INOFENSIVO = re.compile(
    r"(?i)(?:"
    r"\d{1,9}"  # MAX_TOKEN=100000
    r"|[$<{%*.].*|x{3,}|\*+"  # ${VAR}, <token>, {{ x }}, ****
    r"|(?:os\.(?:environ|getenv)|process\.env|import\.meta\.env|getenv|env|config|settings|self|args)\b.*"
    r"|(?:string|str|senha|password|passwd|token|secret|segredo|text|hidden|none|null|undefined|true|false|"
    r"example|exemplo|test|teste|dummy|fake|changeme|todo|required|obrigat[oó]ri[oa])"
    r"|(?:seu|sua|your|my|meu|minha|coloque|insira|insert|replace)[-_ ][^\d]*"
    r"|.*[-_](?:aqui|here)"
    r")"
)


# Valor só de letras (8+) em nome de segredo. Sem aspas, exige linha de configuração
# inteira (NOME=valor ou NOME: valor) e minúsculas: o resto costuma ser código ou tipo.
_NOMES_DE_SEGREDO = r"(?:password|senha|secret|api_key|private_key|access_key|token)"
_RX_SEGREDO_LETRAS = re.compile(
    r"(?im)" + _NOMES_DE_SEGREDO + r"""['"]?[ \t]*[:=][ \t]*(['"`])([A-Za-z]{8,200})\1"""
    r"|^[ \t]*(?:-[ \t]+|export[ \t]+)?[\w.-]{0,60}" + _NOMES_DE_SEGREDO
    + r"(?::[ \t]+|=)([A-Za-z]{8,200})(?=[ \t]*(?:#[^\n]*)?\r?$)"
)
_RX_LETRAS_INOFENSIVAS = re.compile(
    r"(?i)(?:(?:your|seu|sua|my|meu|minha|example|exemplo|sample|fake|dummy|test)[a-z]*"
    r"|[a-z]*(?:password|passwd|senha|token|secret|segredo|placeholder)"
    r"|(.)\1*|required|optional|opcional|obrigatori[oa]|necessari[oa]|undefined|disabled|enabled|redacted"
    r"|changeme|boolean|variable|configured|configurad[oa]|informad[oa]|omitid[oa]|ausente|presente"
    r"|protected|encrypted|response|request|credential|description|documentation)"
)


def _tem_segredo_de_letras(texto: str) -> bool:
    for parte in _janelas(texto):
        for m in _RX_SEGREDO_LETRAS.finditer(parte):
            solto = m[3]
            if solto is not None and not solto.islower():
                continue
            if not _RX_LETRAS_INOFENSIVAS.fullmatch(solto or m[2]):
                return True
    return False


def _trecho_inofensivo(trecho: str, seguinte: str) -> bool:
    """Marcador, leitura de variável ou nome de classe CSS, e não um valor real."""
    if re.fullmatch(r"sk-[a-z-]+", trecho):
        return True
    url = re.fullmatch(r"[a-zA-Z][\w+.-]*://([^/:\s@]*):([^/\s@]+)@", trecho)
    if url:
        return bool(_RX_VALOR_INOFENSIVO.fullmatch(url[2]))
    m = _RX_ATRIBUICAO.match(trecho)
    if not m:
        return False
    # TOKEN = gerar_token() e TOKEN = cofre["x"]: chamada ou leitura, não valor.
    leitura = seguinte[:1] in ("(", "[") and re.fullmatch(r"[A-Za-z_][\w.]*", m[1]) is not None
    return leitura or bool(_RX_VALOR_INOFENSIVO.fullmatch(m[1]))


def _janelas(texto: str, tamanho: int = 4000, sobra: int = 600):
    """Fatia linha enorme: sem isso o custo cresce com o quadrado do tamanho."""
    if len(texto) <= tamanho:
        yield texto
        return
    for ini in range(0, len(texto), tamanho):
        yield texto[ini : ini + tamanho + sobra]


def _tem(rx: re.Pattern[str], texto: str) -> bool:
    if len(texto) <= 4000 and not rx.search(texto):
        return False
    return any(
        not _trecho_inofensivo(m.group(0).strip(" \t,{(\r\n"), parte[m.end() : m.end() + 1])
        for parte in _janelas(texto)
        for m in rx.finditer(parte)
    )


_RX_GATILHO_COMUM = re.compile(
    r"(?i)key|token|passw|passphrase|senha|credencial|secret|bearer|sk_test_|gocspx-|ya29\.|pypi-|xapp-"
)


_RX_GATILHO_LETRAS = re.compile(r"(?i)password|senha|secret|token|_key")


def tem_segredo(texto: str) -> bool:
    # O gatilho barato evita rodar a expressão longa em toda linha.
    return _tem(RX_SEGREDO, texto) or (
        _RX_GATILHO_COMUM.search(texto) is not None and _tem(RX_SEGREDO_COMUM, texto)
    ) or (_RX_GATILHO_LETRAS.search(texto) is not None and _tem_segredo_de_letras(texto))


def tem_credencial_url(texto: str) -> bool:
    return _tem(RX_CRED_URL, texto)


def tem_chave(texto: str) -> bool:
    # ~/.ssh/config em documentação é endereço, não chave.
    return any(not re.match(r"[/\\](?:config|known_hosts)\b", texto[m.end() - 1 :]) if m.group(0).lower().startswith(".ssh")
               else True for m in RX_CHAVE.finditer(texto))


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
    if tem_chave(texto):
        tipos.append("chave")
    if tem_credencial_url(texto):
        tipos.append("credencial_url")
    if tem_segredo(texto):
        tipos.append("segredo")
    return tipos


def contem_segredo(texto: str) -> bool:
    """True se o texto aparenta conter segredo, chave privada ou credencial em URL."""
    if not texto:
        return False
    return tem_chave(texto) or tem_credencial_url(texto) or tem_segredo(texto)


def tem_unicode_oculto(texto: str) -> bool:
    """Detecta caracteres de formato/bidi/joiners (categoria Cf) ou controles invisíveis."""
    if texto.isascii():
        return False
    for i, ch in enumerate(texto):
        if ch in INVISIVEIS_CF or unicodedata.category(ch) == "Cf":
            # A junção U+200D faz parte de emoji composto (família, profissão).
            if ch == "\u200d" and 0 < i < len(texto) - 1 and all(
                unicodedata.category(v) in ("So", "Sk") or v == "\ufe0f" for v in (texto[i - 1], texto[i + 1])
            ):
                continue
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
    except RecursionError as exc:
        raise SafetyError("MAX_DEPTH", "JSON aninhado demais", field=field) from exc
    except (json.JSONDecodeError, ValueError) as exc:
        raise SafetyError("INVALID_JSON", f"sintaxe JSON inválida ({exc.__class__.__name__})", field=field) from exc

    return safe_json(parsed, field=field, max_depth=max_depth, check_secrets=check_secrets)
