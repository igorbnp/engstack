"""Compara inventário observado e mapa de receitas, sem dirigir o produto.

Entrada são dois JSON locais; não lê referências, não executa comandos, não
certifica completude da descoberta nem a prova declarada.
"""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path
from typing import Any

from ferramentas.seguranca import safety

ESTADOS = ("PASSOU", "FALHOU", "NAO_MEDIDO")
IDENTIDADE = ("funcionalidade", "cliente", "destino", "fonte", "entrada")
RECEITA = ("preparo", "prontidao", "isolamento", "captura", "limpeza")


class ErroMapa(ValueError):
    pass


def _texto(obj: dict, nome: str, local: str) -> None:
    if not isinstance(obj.get(nome), str) or not obj[nome].strip():
        raise ErroMapa(f"{local}: '{nome}' exige texto nao vazio")


def _rev(valor: Any, local: str) -> str:
    if not isinstance(valor, str) or not re.fullmatch(r"(?:[0-9a-f]{40}|[0-9a-f]{64})", valor):
        raise ErroMapa(f"{local}: revisao Git/SHA-256 invalida")
    return valor


def _base(obj: Any, local: str) -> str:
    safety.safe_json(obj, field=local, check_secrets=True)
    if not isinstance(obj, dict) or type(obj.get("versao")) is not int or obj["versao"] != 1:
        raise ErroMapa(f"{local}: exige versao 1")
    return _rev(obj.get("revisao"), local)


def _entradas(obj: dict, local: str) -> dict[str, dict]:
    dados = obj.get("entradas")
    if not isinstance(dados, list):
        raise ErroMapa(f"{local}: entradas exige lista")
    res = {}
    identidades = set()
    for pos, dado in enumerate(dados):
        if not isinstance(dado, dict):
            raise ErroMapa(f"{local}[{pos}]: objeto obrigatorio")
        ident = safety.safe_id(dado.get("id"), field=f"{local}[{pos}].id")
        if ident in res:
            raise ErroMapa(f"{local}[{pos}]: ID duplicado")
        for campo in IDENTIDADE:
            _texto(dado, campo, ident)
        assinatura = tuple(dado[campo] for campo in IDENTIDADE)
        if assinatura in identidades:
            raise ErroMapa(f"{local}[{pos}]: mesma entrada declarada com outro ID")
        identidades.add(assinatura)
        res[ident] = dado
    return res


def _resultado() -> dict[str, Any]:
    return {"estrutura": "FALHOU", "frescura": "NAO_MEDIDO",
            "produto": "NAO_MEDIDO", "evidencia_executada": "NAO_MEDIDO",
            "inventario_declarado": "NAO_MEDIDO", "faltantes": [], "extras": [],
            "inconsistentes": [], "provas_obsoletas": [],
            "declaracoes": {estado: [] for estado in ESTADOS}, "achados": []}


def validar_superficies(inventario: Any, mapa: Any) -> dict[str, Any]:
    res = _resultado()
    try:
        if inventario is mapa:
            raise ErroMapa("inventario e mapa devem ser objetos distintos")
        revisao = _base(inventario, "inventario")
        revisao_mapa = _base(mapa, "mapa")
        if inventario.get("estado") not in ESTADOS:
            raise ErroMapa("inventario: estado invalido")
        res["inventario_declarado"] = inventario["estado"]
        _texto(inventario, "escopo", "inventario")
        if inventario["estado"] != "PASSOU":
            _texto(inventario, "motivo", "inventario")
        origem = _entradas(inventario, "inventario")
        if inventario["estado"] == "PASSOU" and not origem:
            raise ErroMapa("inventario: sem entradas; nao declarar completude")
        filas = _entradas(mapa, "mapa")
        receita = mapa.get("receita")
        if not isinstance(receita, dict):
            raise ErroMapa("mapa: receita obrigatoria")
        for campo in RECEITA:
            _texto(receita, campo, "receita")
        res["faltantes"] = sorted(set(origem) - set(filas))
        res["extras"] = sorted(set(filas) - set(origem))
        for ident in sorted(set(origem) & set(filas)):
            if any(origem[ident][campo] != filas[ident][campo] for campo in IDENTIDADE):
                res["inconsistentes"].append(ident)

        for ident, linha in filas.items():
            for campo in ("precondicao", "acao", "observavel"):
                _texto(linha, campo, ident)
            estado = linha.get("estado")
            if estado not in ESTADOS:
                raise ErroMapa(f"{ident}: estado invalido")
            if estado == "NAO_MEDIDO":
                _texto(linha, "motivo", ident)
            else:
                _texto(linha, "evidencia", ident)
                if _rev(linha.get("revisao_prova"), ident) != revisao:
                    res["provas_obsoletas"].append(ident)
                    estado = "NAO_MEDIDO"
            if revisao_mapa != revisao or ident in res["extras"] or ident in res["inconsistentes"]:
                estado = "NAO_MEDIDO"
            res["declaracoes"][estado].append(ident)
        res["declaracoes"]["NAO_MEDIDO"].extend(res["faltantes"])
        for estado in ESTADOS:
            res["declaracoes"][estado].sort()
        res["provas_obsoletas"].sort()
        res["frescura"] = "STALE" if revisao_mapa != revisao or res["provas_obsoletas"] else "PASSOU"
        if res["faltantes"] or res["extras"] or res["inconsistentes"]:
            res["achados"].append("inventario e mapa divergem nas entradas/identidades")
        else:
            res["estrutura"] = "PASSOU"
        if res["frescura"] == "STALE":
            res["achados"].append("mapa ou evidencia de revisao diferente; revalidar sem presumir regressao")
        return res
    except (ErroMapa, safety.SafetyError) as exc:
        res["estrutura"] = "FALHOU"
        res["achados"].append(str(exc))
        return res


def codigo_saida(res: dict[str, Any], *, entrega: bool = False) -> int:
    if res["estrutura"] != "PASSOU" or res["frescura"] != "PASSOU":
        return 1
    if entrega and (res["inventario_declarado"] != "PASSOU"
                    or res["declaracoes"]["FALHOU"] or res["declaracoes"]["NAO_MEDIDO"]):
        return 1
    return 0


def main() -> int:
    p = argparse.ArgumentParser(description="Compara mapa de superficies, sem executar o produto.")
    p.add_argument("inventario", type=Path)
    p.add_argument("mapa", type=Path)
    p.add_argument("--entrega", action="store_true", help="recusa pendencias declaradas")
    args = p.parse_args()
    try:
        # Path.resolve cobre aliases textuais/symlinks; samefile cobre
        # hardlinks e outros nomes do mesmo arquivo. Antes de ler JSON.
        if (args.inventario.resolve() == args.mapa.resolve()
                or args.inventario.samefile(args.mapa)):
            res = _resultado()
            res["achados"].append("inventario e mapa devem ser arquivos distintos")
        else:
            inv, mapa = [safety.loads_json(a.read_bytes(), field="manifesto", check_secrets=True)
                         for a in (args.inventario, args.mapa)]
            res = validar_superficies(inv, mapa)
    except (OSError, RuntimeError, safety.SafetyError):
        res = _resultado()
        res["achados"].append("manifesto ausente/invalido")
    print(json.dumps(res, ensure_ascii=False, indent=2))
    return codigo_saida(res, entrega=args.entrega)


if __name__ == "__main__":
    raise SystemExit(main())
