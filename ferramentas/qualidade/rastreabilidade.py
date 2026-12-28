"""Valida somente a estrutura de um manifesto requisito -> fatia -> prova.

Nao acessa referencias, nao executa comandos nem verifica o merito/evidencia.
O veredito de entrega e declaratorio, nao uma aprovacao do produto.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

from ferramentas.seguranca import safety

TIPOS_REQUISITO = ("funcional", "qualidade", "restricao")
ESTADOS = ("PASSOU", "FALHOU", "NAO_MEDIDO")
CENARIO = ("fonte", "estimulo", "ambiente", "artefato", "resposta", "medida")


class ErroRastreio(ValueError):
    """Estrutura ausente/inconsistente, sem eco de conteudo nao validado."""


def _texto(item: dict, campo: str, local: str) -> None:
    if not isinstance(item.get(campo), str) or not item[campo].strip():
        raise ErroRastreio(f"{local}: campo '{campo}' exige texto")


def _indice(dados: dict, campo: str, *, vazio: bool = False) -> dict[str, dict]:
    itens = dados.get(campo)
    if not isinstance(itens, list) or (not vazio and not itens):
        raise ErroRastreio(f"{campo}: lista {'(pode ser vazia)' if vazio else 'nao vazia'} obrigatoria")
    indice = {}
    for n, item in enumerate(itens):
        if not isinstance(item, dict):
            raise ErroRastreio(f"{campo}[{n}]: objeto obrigatorio")
        ident = safety.safe_id(item.get("id"), field=f"{campo}[{n}].id")
        if ident in indice:
            raise ErroRastreio(f"{campo}[{n}]: id duplicado")
        indice[ident] = item
    return indice


def _refs(item: dict, campo: str, universo: dict, local: str, *,
          vazio: bool = False) -> set[str]:
    refs = item.get(campo)
    if not isinstance(refs, list) or (not vazio and not refs):
        raise ErroRastreio(f"{local}: lista '{campo}' obrigatoria")
    resultado = set()
    for ref in refs:
        ident = safety.safe_id(ref, field=f"{local}.{campo}")
        if ident not in universo:
            raise ErroRastreio(f"{local}: referencia de '{campo}' inexistente")
        if ident in resultado:
            raise ErroRastreio(f"{local}: referencia de '{campo}' duplicada")
        resultado.add(ident)
    return resultado


def validar_rastreio(dados: Any) -> dict[str, Any]:
    """Atesta forma/cobertura de IDs; evidencia executada segue NAO_MEDIDO."""
    try:
        safety.safe_json(dados, field="rastreio", check_secrets=True)
        if not isinstance(dados, dict) or type(dados.get("versao")) is not int or dados["versao"] != 1:
            raise ErroRastreio("rastreio: versao 1 obrigatoria")
        requisitos = _indice(dados, "requisitos")
        decisoes = _indice(dados, "decisoes", vazio=True)
        fatias = _indice(dados, "fatias")
        provas = _indice(dados, "provas")
        for ident, req in requisitos.items():
            for campo in ("origem", "alvo"):
                _texto(req, campo, ident)
            if req.get("tipo") not in TIPOS_REQUISITO or type(req.get("critico")) is not bool:
                raise ErroRastreio(f"{ident}: tipo de requisito e critico booleano obrigatorios")
            if req["tipo"] == "qualidade":
                cenario = req.get("cenario")
                if not isinstance(cenario, dict):
                    raise ErroRastreio(f"{ident}: cenario de qualidade obrigatorio")
                for campo in CENARIO:
                    _texto(cenario, campo, ident)

        adr_reqs = {}
        for ident, adr in decisoes.items():
            _texto(adr, "referencia", ident)
            adr_reqs[ident] = _refs(adr, "requisitos", requisitos, ident)

        cobertura_fatias = set()
        fatia_reqs = {}
        cobertura_adrs = {ident: set() for ident in decisoes}
        for ident, fatia in fatias.items():
            _texto(fatia, "desenho", ident)
            ligados = _refs(fatia, "requisitos", requisitos, ident)
            fatia_reqs[ident] = ligados
            cobertura_fatias.update(ligados)
            for adr_id in _refs(fatia, "decisoes", decisoes, ident, vazio=True):
                intersecao = adr_reqs[adr_id] & ligados
                if not intersecao:
                    raise ErroRastreio(f"{ident}: decisao nao se relaciona aos requisitos da fatia")
                cobertura_adrs[adr_id].update(intersecao)
        for ident, cobertos in cobertura_adrs.items():
            if cobertos != adr_reqs[ident]:
                raise ErroRastreio(f"{ident}: decisao/requisito sem fatia vinculada")

        cobertura = {(fatia, req): set()
                     for fatia, reqs in fatia_reqs.items() for req in reqs}
        pendentes = []
        for ident, prova in provas.items():
            tipo = prova.get("tipo")
            if tipo not in ("positiva", "negativa") or prova.get("estado") not in ESTADOS:
                raise ErroRastreio(f"{ident}: tipo de prova ou estado invalido")
            _texto(prova, "criterio", ident)
            fatia = safety.safe_id(prova.get("fatia"), field=f"{ident}.fatia")
            if fatia not in fatia_reqs:
                raise ErroRastreio(f"{ident}: fatia da prova inexistente")
            for req in _refs(prova, "requisitos", requisitos, ident):
                if req not in fatia_reqs[fatia]:
                    raise ErroRastreio(f"{ident}: prova aponta para requisito fora da fatia")
                cobertura[(fatia, req)].add(tipo)
            if prova["estado"] != "NAO_MEDIDO":
                _texto(prova, "evidencia", ident)
            if prova["estado"] != "PASSOU":
                pendentes.append(ident)

        for ident in requisitos:
            if ident not in cobertura_fatias:
                raise ErroRastreio(f"{ident}: requisito sem fatia")
        for (fatia, req), tipos in sorted(cobertura.items()):
            if "positiva" not in tipos:
                raise ErroRastreio(f"{fatia}/{req}: par requisito-fatia sem prova positiva")
            if requisitos[req]["critico"] and "negativa" not in tipos:
                raise ErroRastreio(f"{fatia}/{req}: par critico sem contraprova negativa")

        return {"estrutura": "PASSOU", "evidencia_executada": "NAO_MEDIDO",
                "pendencias_declaradas": sorted(pendentes), "achados": [],
                "requisitos": len(requisitos), "fatias": len(fatias), "provas": len(provas)}
    except (ErroRastreio, safety.SafetyError) as exc:
        return {"estrutura": "FALHOU", "evidencia_executada": "NAO_MEDIDO",
                "pendencias_declaradas": [], "achados": [str(exc)]}


def main() -> int:
    parser = argparse.ArgumentParser(description="Verifica rastreio estrutural; nao executa provas.")
    parser.add_argument("manifesto", type=Path)
    parser.add_argument("--entrega", action="store_true", help="recusa pendencias declaradas")
    args = parser.parse_args()
    try:
        dados = safety.loads_json(args.manifesto.read_bytes(), field="rastreio", check_secrets=True)
        res = validar_rastreio(dados)
    except (OSError, safety.SafetyError):
        res = {"estrutura": "FALHOU", "evidencia_executada": "NAO_MEDIDO",
               "pendencias_declaradas": [], "achados": ["manifesto ausente/invalido"]}
    print(json.dumps(res, ensure_ascii=False, indent=2))
    return int(res["estrutura"] != "PASSOU" or bool(args.entrega and res["pendencias_declaradas"]))


if __name__ == "__main__":
    raise SystemExit(main())
