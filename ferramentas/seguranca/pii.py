"""Detecção de PII e credenciais sem devolver o valor encontrado.

Valida:
- CPF (dígitos verificadores mod-11)
- E-mail (scan linear sem ReDoS)
- Chaves privadas e tokens comuns (via safety)
- Variantes de nome carregadas opcionalmente de arquivo local (se ausente: NAO_MEDIDO).
"""
from __future__ import annotations

import json
import os
import pathlib
import re
import unicodedata
from typing import Iterable, Sequence

from . import safety

_RX_CPF_FMT = re.compile(r"(?<![\d.])\d{3}\.\d{3}\.\d{3}-\d{2}(?![\d-])")
_RX_CPF_CRU = re.compile(
    r"(?i)\b(?:cpf|documento(?:\s+de\s+identidade)?|doc\.?)\b[^0-9]{0,24}?(\d{11})(?!\d)"
)
_LOCAL = frozenset("abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789._%+-")
_ROTULO = frozenset("abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789-")
_EXEMPLO = ("example.com", "example.org", "example.net", "exemplo.invalid")
_TLD_SEGUROS = ("invalid", "example", "local", "test")
_SERVICO = frozenset({"noreply@github.com", "git@github.com"})
_NOREPLY_DOMINIOS = ("users.noreply.github.com",)


def cpf_valido(digitos: str) -> bool:
    """Valida CPF pelos dois dígitos verificadores (módulo 11)."""
    so_dig = re.sub(r"\D", "", str(digitos or ""))
    if len(so_dig) != 11 or not so_dig.isdigit() or len(set(so_dig)) == 1:
        return False
    nums = [int(c) for c in so_dig]
    for pos, peso in ((9, 10), (10, 11)):
        soma = sum(nums[i] * (peso - i) for i in range(pos))
        resto = soma % 11
        esperado = 0 if resto < 2 else 11 - resto
        if nums[pos] != esperado:
            return False
    return True


def tem_cpf(linha: str) -> bool:
    """Retorna True se houver CPF válido formatado ou rotulado na linha."""
    for m in _RX_CPF_FMT.finditer(linha):
        if cpf_valido(m.group(0)):
            return True
    for m in _RX_CPF_CRU.finditer(linha):
        if cpf_valido(m.group(1)):
            return True
    return False


def _dominio_ok(dominio: str) -> bool:
    d = dominio.lower()
    return (
        any(d == x or d.endswith("." + x) for x in _EXEMPLO)
        or any(d.endswith("." + t) for t in _TLD_SEGUROS)
        or d in _NOREPLY_DOMINIOS
    )


def _dominio(linha: str, inicio: int) -> str | None:
    limite = min(len(linha), inicio + 1024)
    pos, rotulos, bom = inicio, 0, None
    while pos < limite:
        ini = pos
        while pos < limite and linha[pos] in _ROTULO:
            pos += 1
        if pos == ini:
            break
        rotulos += 1
        rotulo = linha[ini:pos]
        if rotulos >= 2 and len(rotulo) >= 2 and rotulo.isalpha():
            bom = pos
        if pos < limite and linha[pos] == ".":
            pos += 1
            continue
        break
    return linha[inicio:bom] if bom else None


def emails_na_linha(linha: str) -> list[str]:
    """Extrai endereços de e-mail em tempo linear (sem ReDoS)."""
    if "@" not in linha:
        return []
    achados: list[str] = []
    pos = 0
    while True:
        arroba = linha.find("@", pos)
        if arroba < 0:
            return achados
        ini = arroba
        while ini > 0 and ini > arroba - 64 and linha[ini - 1] in _LOCAL:
            ini -= 1
        local = linha[ini:arroba]
        dominio = _dominio(linha, arroba + 1) if local else None
        if dominio:
            achados.append(f"{local}@{dominio}".lower())
        pos = arroba + 1


def email_pessoal(linha: str, lista_extra: Iterable[str] = ()) -> bool:
    """Retorna True se houver e-mail não-placeholder ou presente na lista extra."""
    lista_n = {e.casefold() for e in lista_extra if e}
    for endereco in emails_na_linha(linha):
        if endereco in lista_n:
            return True
        if endereco not in _SERVICO and not _dominio_ok(endereco.split("@", 1)[-1]):
            return True
    return False


def sem_acento(texto: str) -> str:
    """Remove acentos combinantes preservando caracteres base."""
    return "".join(c for c in unicodedata.normalize("NFD", texto) if not unicodedata.combining(c))


def variantes_nome(nomes: Iterable[str]) -> list[str]:
    """Gera variantes: original, invertida ('Sobrenome, Nome') e primeiro+último (3+ palavras)."""
    saida: list[str] = []
    for nome in nomes:
        base = unicodedata.normalize("NFC", str(nome or "").strip())
        if not base:
            continue
        saida.append(base)
        candidatos = [base]
        m = re.match(r"([^,]+),\s*(.+)$", base)
        if m and m.group(1).strip() and m.group(2).strip():
            sobrenome, primeiro = m.group(1).strip(), m.group(2).strip()
            direto = f"{primeiro} {sobrenome}"
            saida.extend([direto, f"{primeiro}, {sobrenome}"])
            candidatos.append(direto)
        for v in candidatos:
            if "," not in v:
                partes = v.split()
                if len(partes) >= 3:
                    curto = f"{partes[0]} {partes[-1]}"
                    saida.extend([curto, sem_acento(curto)])
    return list({v.casefold(): v for v in reversed(saida)}.values())


def compilar_nomes(nomes: Iterable[str]) -> list[re.Pattern[str]]:
    """Compila regexes word-boundary para variantes de nome sem acento."""
    return [
        re.compile(r"(?i)(?<![\w])" + re.escape(sem_acento(v)) + r"(?![\w])")
        for v in variantes_nome(nomes)
    ]


def tem_nome(linha: str, padroes: Sequence[re.Pattern[str]]) -> bool:
    """True se alguma variante de nome casar na linha."""
    if not padroes:
        return False
    norm = sem_acento(linha)
    return any(rx.search(norm) for rx in padroes)


def nos_bytes(baixo: bytes, procurados: Iterable[str]) -> bool:
    """Procura textos em bytes minúsculos nas codificações comuns (UTF-8, Latin-1, UTF-16)."""
    for p in procurados:
        if not p:
            continue
        for v in (p.lower(), p.upper()):
            for forma in ("utf-8", "latin-1", "utf-16-le", "utf-16-be"):
                cod = v.encode(forma, "ignore").lower()
                if cod and cod in baixo:
                    return True
    return False


def carregar_nomes_locais(
    caminho: str | os.PathLike[str] | None,
) -> tuple[list[str], list[str], str]:
    """Carrega lista opcional de nomes/emails de arquivo local.

    Retorna (nomes, emails, status), onde status é 'OK' ou 'NAO_MEDIDO'.
    Nunca falha o fluxo se o arquivo não existir.
    """
    if caminho is None:
        return [], [], "NAO_MEDIDO"
    p = pathlib.Path(caminho)
    if not p.is_file():
        return [], [], "NAO_MEDIDO"
    try:
        bruto = p.read_text(encoding="utf-8")
        if p.suffix.lower() == ".json":
            dados = json.loads(bruto)
            if not isinstance(dados, dict):
                return [], [], "NAO_MEDIDO"
            nomes_raw = dados.get("nomes", [])
            emails_raw = dados.get("emails", [])
            if not isinstance(nomes_raw, list) or not isinstance(emails_raw, list):
                return [], [], "NAO_MEDIDO"
            if any(not isinstance(x, str) for x in nomes_raw) or any(not isinstance(x, str) for x in emails_raw):
                return [], [], "NAO_MEDIDO"
            nomes = [x.strip() for x in nomes_raw if x.strip()]
            emails = [x.strip() for x in emails_raw if x.strip()]
            if not nomes and not emails:
                return [], [], "NAO_MEDIDO"
            return nomes, emails, "OK"
        linhas = [ln.strip() for ln in bruto.splitlines() if ln.strip() and not ln.strip().startswith("#")]
        if not linhas:
            return [], [], "NAO_MEDIDO"
        return linhas, [], "OK"
    except (OSError, ValueError):
        return [], [], "NAO_MEDIDO"


def varrer_linha_pii(
    linha: str,
    *,
    nomes_rx: Sequence[re.Pattern[str]] = (),
    emails_extra: Iterable[str] = (),
) -> list[str]:
    """Retorna apenas os tipos de PII/segredo encontrados na linha (sem valores)."""
    tipos: list[str] = []
    if safety.RX_CHAVE.search(linha):
        tipos.append("chave")
    if safety.RX_CRED_URL.search(linha):
        tipos.append("credencial_url")
    if safety.RX_SEGREDO.search(linha):
        tipos.append("segredo")
    if tem_cpf(linha):
        tipos.append("CPF")
    if email_pessoal(linha, emails_extra):
        tipos.append("e-mail")
    if nomes_rx and tem_nome(linha, nomes_rx):
        tipos.append("nome")
    return tipos
