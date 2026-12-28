"""Ledger local de ciclos de qualidade: registra evidencias, nunca executa ensaios."""

from __future__ import annotations

import argparse
from contextlib import contextmanager
from decimal import Decimal
import hashlib
import json
import math
import os
from pathlib import Path
import sys
import tempfile
from typing import Any

from ferramentas.seguranca import safety


class CicloError(ValueError):
    """Contrato, transicao ou orcamento invalido."""


TRILHAS = ("descoberta", "carga", "melhoria")
MEDICOES = ("PASSOU", "FALHOU", "NAO_MEDIDO")
SITUACOES = ("pendente", "confirmado", "refutado", "NAO_MEDIDO")
PAPEIS = ("cacador", "cetico", "arbitro")
MAX_BYTES = 5 * 1024 * 1024


def _obj(value: Any, campos: set[str], campo: str) -> dict:
    if not isinstance(value, dict) or set(value) != campos:
        raise CicloError(f"campos invalidos em {campo}")
    return value


def _lista(value: Any, campo: str) -> list:
    if not isinstance(value, list):
        raise CicloError(f"lista esperada em {campo}")
    return value


def _id(value: Any, campo: str) -> str:
    return safety.safe_id(value, field=campo)


def _ids(value: Any, campo: str) -> list[str]:
    itens = [_id(v, campo) for v in _lista(value, campo)]
    if not itens or len(set(itens)) != len(itens):
        raise CicloError(f"lista vazia ou duplicada em {campo}")
    return itens


def _int(value: Any, campo: str, minimo: int, maximo: int = 10**9) -> int:
    if type(value) is not int or not minimo <= value <= maximo:
        raise CicloError(f"inteiro fora da faixa em {campo}")
    return value


def _num(value: Any, campo: str) -> float:
    if type(value) not in (int, float) or not -10**15 <= value <= 10**15 or not math.isfinite(value):
        raise CicloError(f"numero invalido em {campo}")
    return float(value)


def _escolha(value: Any, opcoes: tuple[str, ...], campo: str) -> str:
    if value not in opcoes:
        raise CicloError(f"valor invalido em {campo}")
    return value


def _config(cfg: Any) -> dict:
    if not isinstance(cfg, dict):
        raise CicloError("config invalida")
    trilha = _escolha(cfg.get("trilha"), TRILHAS, "trilha")
    extras = {"carga"} if trilha == "carga" else {"melhoria"} if trilha == "melhoria" else set()
    _obj(cfg, {"id", "trilha", "baseline", "meta", "lentes", "efeitos_proibidos", "orcamento"} | extras, "config")
    for k in ("id", "baseline", "meta"):
        _id(cfg[k], k)
    _ids(cfg["lentes"], "lentes")
    _ids(cfg["efeitos_proibidos"], "efeitos_proibidos")
    budget = _obj(cfg["orcamento"], {"rodadas", "unidades", "unidade"}, "orcamento")
    _int(budget["rodadas"], "rodadas", 1, 1000)
    _int(budget["unidades"], "unidades", 1)
    _id(budget["unidade"], "unidade")
    if trilha == "carga":
        c = _obj(cfg["carga"], {"modo", "unidade_carga", "niveis", "metrica", "unidade_metrica",
                                 "direcao", "limite", "protocolo"}, "carga")
        _escolha(c["modo"], ("carga", "stress"), "modo")
        niveis = [_num(v, "nivel") for v in _lista(c["niveis"], "niveis")]
        if len(niveis) < 2 or niveis[0] <= 0 or any(a >= b for a, b in zip(niveis, niveis[1:])):
            raise CicloError("niveis devem ser positivos e estritamente crescentes (baseline primeiro)")
        _num(c["limite"], "limite")
        for k in ("unidade_carga", "metrica", "unidade_metrica", "protocolo"):
            _id(c[k], k)
        _escolha(c["direcao"], ("maior", "menor"), "direcao")
    if trilha == "melhoria":
        m = _obj(cfg["melhoria"], {"metrica", "unidade", "direcao", "delta_minimo", "protocolo"}, "melhoria")
        for k in ("metrica", "unidade", "protocolo"):
            _id(m[k], k)
        _escolha(m["direcao"], ("maior", "menor"), "direcao")
        if _num(m["delta_minimo"], "delta_minimo") <= 0:
            raise CicloError("delta_minimo deve ser positivo")
    return cfg


def _medida(value: Any, campo: str, recentes: set[str], antigas: set[str]) -> str:
    """Referencia opaca de uma observacao; ausencia nao e evidencia de sucesso."""
    if not isinstance(value, dict):
        raise CicloError(f"medida invalida em {campo}")
    status = _escolha(value.get("status"), MEDICOES, campo)
    ref = "motivo" if status == "NAO_MEDIDO" else "evidencia"
    _obj(value, {"status", ref}, campo)
    evidencia = _id(value[ref], ref)
    if status != "NAO_MEDIDO":
        if evidencia in antigas:
            raise CicloError("referencia de observacao reutilizada de outra rodada")
        recentes.add(evidencia)
    return status


def _cobertura(value: Any, previstos: list[str], campo: str, recentes: set[str], antigas: set[str]) -> dict:
    if not isinstance(value, dict) or not set(value) <= set(previstos):
        raise CicloError(f"identificador nao planejado em {campo}")
    return {nome: _medida(value[nome], campo, recentes, antigas) if nome in value else "NAO_MEDIDO"
            for nome in previstos}


def _achado(value: Any, lentes: list[str]) -> tuple[str, dict]:
    a = _obj(value, {"identidade", "lente", "situacao", "papeis"}, "achado")
    ident = _obj(a["identidade"], {"componente", "invariante", "gatilho"}, "identidade")
    chave = "|".join(_id(ident[k], k).lower() for k in ("componente", "invariante", "gatilho"))
    if a["lente"] not in lentes:
        raise CicloError("lente nao planejada no achado")
    situacao = _escolha(a["situacao"], SITUACOES, "situacao")
    papeis = a["papeis"]
    exigidos = set(PAPEIS) if situacao in ("confirmado", "refutado") else {"cacador"}
    if not isinstance(papeis, dict) or set(papeis) != exigidos:
        raise CicloError("confirmacao/refutacao exige cacador, cetico e arbitro")
    atores, evidencias = set(), set()
    for papel in papeis.values():
        _obj(papel, {"ator", "evidencia"}, "papel")
        atores.add(_id(papel["ator"], "ator").lower())
        evidencias.add(_id(papel["evidencia"], "evidencia"))
    if len(atores) != len(papeis) or len(evidencias) != len(papeis):
        raise CicloError("papeis e referencias de revisao devem ser distintos")
    return chave, a


def _leitura_metrica(value: Any, recentes: set[str], antigas: set[str]) -> tuple[str, float | None]:
    if not isinstance(value, dict):
        raise CicloError("medida de metrica invalida")
    status = value.get("status")
    if status == "NAO_MEDIDO":
        return _medida(value, "metrica", recentes, antigas), None
    _obj(value, {"status", "evidencia", "valor"}, "metrica")
    med = _medida({"status": status, "evidencia": value["evidencia"]},
                  "metrica", recentes, antigas)
    return med, _num(value["valor"], "valor")


def _carga(cfg: dict, value: Any, recentes: set[str], antigas: set[str]) -> dict:
    c = cfg["carga"]
    carga = _obj(value, {"protocolo", "medidas"}, "carga da rodada")
    if carga["protocolo"] != c["protocolo"]:
        raise CicloError("protocolo de carga alterado")
    resultados = []
    medidas = _lista(carga["medidas"], "medidas")
    if len(medidas) > len(c["niveis"]):
        raise CicloError("nivel nao planejado")
    for i, item in enumerate(medidas):
        item = _obj(item, {"nivel", "medida"}, "nivel")
        nivel = _num(item["nivel"], "nivel")
        if nivel != c["niveis"][i]:
            raise CicloError("carga exige baseline e niveis em ordem crescente")
        st, valor = _leitura_metrica(item["medida"], recentes, antigas)
        limite_ok = None if valor is None else (
            valor <= c["limite"] if c["direcao"] == "menor" else valor >= c["limite"])
        resultados.append({"nivel": nivel, "status": st, "valor": valor, "limite_ok": limite_ok})
    completo = len(resultados) == len(c["niveis"]) and all(r["status"] != "NAO_MEDIDO" for r in resultados)
    baseline_ok = bool(resultados and resultados[0]["status"] == "PASSOU" and resultados[0]["limite_ok"])
    # Registra inclusive uma escalada observada sem baseline/limite anterior
    # valido; o ledger nao controla nem autoriza o ensaio externo.
    irregular = any(b["status"] != "NAO_MEDIDO" and
                    (a["status"] != "PASSOU" or not a["limite_ok"])
                    for a, b in zip(resultados, resultados[1:]))
    dentro = completo and baseline_ok and all(r["status"] == "PASSOU" and r["limite_ok"] for r in resultados)
    return {"modo": c["modo"], "resultados": resultados, "completo": completo,
            "baseline_ok": baseline_ok, "dentro_do_limite": dentro, "escalada_irregular": irregular}


def _melhoria(cfg: dict, value: Any, lentes: dict, efeitos: dict, recentes: set[str], antigas: set[str]) -> dict:
    m = cfg["melhoria"]
    v = _obj(value, {"protocolo", "baseline", "candidato", "hipotese", "controle", "medida"}, "melhoria da rodada")
    if v["protocolo"] != m["protocolo"] or v["baseline"] != cfg["baseline"]:
        raise CicloError("baseline ou protocolo da melhoria alterado")
    candidato = _id(v["candidato"], "candidato")
    _id(v["hipotese"], "hipotese")
    if candidato == cfg["baseline"]:
        raise CicloError("candidato deve ser distinto do baseline")
    a, controle = _leitura_metrica(v["controle"], recentes, antigas)
    b, medida = _leitura_metrica(v["medida"], recentes, antigas)
    if a != "NAO_MEDIDO" and b != "NAO_MEDIDO" and v["controle"]["evidencia"] == v["medida"]["evidencia"]:
        raise CicloError("controle e candidato exigem observacoes distintas")
    delta = None
    if controle is not None and medida is not None:
        # Compara na base decimal declarada na entrada, evitando falso descarte
        # em fronteiras decimais comuns (por exemplo 0.3 - 0.1 >= 0.2).
        delta = Decimal(str(medida)) - Decimal(str(controle))
        if m["direcao"] == "menor":
            delta = -delta
    if "FALHOU" in efeitos.values() or "FALHOU" in lentes.values() or b == "FALHOU":
        decisao = "DISCARD"
    elif a != "PASSOU" or b != "PASSOU" or "NAO_MEDIDO" in efeitos.values() or "NAO_MEDIDO" in lentes.values():
        decisao = "INCONCLUSIVO"
    else:
        decisao = ("INCONCLUSIVO" if delta == 0 else
                   "KEEP" if delta >= Decimal(str(m["delta_minimo"])) else "DISCARD")
    return {"candidato": candidato, "controle": controle, "medida": medida, "delta": None if delta is None else float(delta),
            "decisao": decisao}


def _config_sha(cfg: dict) -> str:
    bruto = json.dumps(cfg, sort_keys=True, separators=(",", ":"), ensure_ascii=False,
                       allow_nan=False).encode("utf-8")
    return hashlib.sha256(bruto).hexdigest()


def resumir(estado: dict) -> dict:
    """Valida e reconstroi o progresso; eventos nao guardam vereditos derivados."""
    safety.safe_json(estado)
    _obj(estado, {"versao", "config", "config_sha256", "eventos"}, "estado")
    if type(estado["versao"]) is not int or estado["versao"] != 1:
        raise CicloError("versao de estado nao suportada")
    cfg = _config(estado["config"])
    if estado["config_sha256"] != _config_sha(cfg):
        raise CicloError("contrato do ciclo alterado; inicie novo estado")
    eventos = _lista(estado["eventos"], "eventos")
    trilha = cfg["trilha"]
    budget = cfg["orcamento"]
    achados: dict[str, dict] = {}
    rodadas = []
    ids, experimentos, observacoes = set(), set(), set()
    custo, secas = 0, 0
    parada = None
    for evento in eventos:
        if parada is not None:
            raise CicloError("evento apos encerramento")
        if evento == {"tipo": "cancelamento"}:
            parada = "CANCELADO"
            continue
        extras = {"carga"} if trilha == "carga" else {"melhoria"} if trilha == "melhoria" else set()
        r = _obj(evento, {"tipo", "id", "baseline", "experimento", "custo", "lentes", "efeitos", "achados"} | extras, "rodada")
        if r["tipo"] != "rodada":
            raise CicloError("tipo de evento invalido")
        if r["baseline"] != cfg["baseline"]:
            raise CicloError("baseline da rodada alterado")
        rid = _id(r["id"], "id")
        experimento = _id(r["experimento"], "experimento")
        if rid in ids or experimento in experimentos:
            raise CicloError("id de rodada ou experimento duplicado")
        ids.add(rid)
        experimentos.add(experimento)
        custo += _int(r["custo"], "custo", 1)
        if custo > budget["unidades"] or len(rodadas) >= budget["rodadas"]:
            raise CicloError("orcamento excedido")
        recentes: set[str] = set()
        lentes = _cobertura(r["lentes"], cfg["lentes"], "lentes", recentes, observacoes)
        efeitos = _cobertura(r["efeitos"], cfg["efeitos_proibidos"], "efeitos", recentes, observacoes)
        novidades, alteracoes, vistos = [], [], set()
        falhas_conhecidas = set()
        for item in _lista(r["achados"], "achados"):
            chave, a = _achado(item, cfg["lentes"])
            if chave in vistos:
                raise CicloError("identidade de defeito duplicada na rodada")
            vistos.add(chave)
            if (a["situacao"] == "confirmado" and lentes[a["lente"]] != "FALHOU") or (
                    a["situacao"] == "refutado" and lentes[a["lente"]] == "NAO_MEDIDO"):
                raise CicloError("veredito de achado incompativel com observacao da lente")
            anterior = achados.get(chave)
            if anterior is None:
                novidades.append(chave)
            elif anterior["situacao"] != a["situacao"]:
                alteracoes.append(chave)
            elif a["situacao"] == "confirmado" and anterior["lente"] == a["lente"]:
                falhas_conhecidas.add(a["lente"])
            ultimo_veredito = (a["situacao"] if a["situacao"] in ("confirmado", "refutado")
                               else anterior["ultimo_veredito"] if anterior else None)
            achados[chave] = {"identidade": a["identidade"], "situacao": a["situacao"],
                              "ultimo_veredito": ultimo_veredito,
                              "lente": a["lente"], "ultima_rodada": rid,
                              "ocorrencias": 1 if anterior is None else anterior["ocorrencias"] + 1}
        incompletas = [k for k, st in lentes.items() if st == "NAO_MEDIDO"]
        efeitos_ok = all(st == "PASSOU" for st in efeitos.values())
        pendentes = any(a["situacao"] in ("pendente", "NAO_MEDIDO") for a in achados.values())
        # Falha ja conhecida, reproduzida e associada a mesma lente, nao e nova descoberta.
        lentes_ok = all(st == "PASSOU" or (st == "FALHOU" and k in falhas_conhecidas)
                         for k, st in lentes.items())
        seca = not incompletas and lentes_ok and efeitos_ok and not novidades and not alteracoes and not pendentes
        detalhe = None
        if trilha == "carga":
            detalhe = _carga(cfg, r["carga"], recentes, observacoes)
            # Carga/stress tem criterios de volume e limites, nao saturacao de achados.
            seca = False
            if detalhe["escalada_irregular"] or "FALHOU" in efeitos.values() or any(
                    m["status"] == "FALHOU" or m["limite_ok"] is False for m in detalhe["resultados"]):
                parada = "LIMITE_OPERACIONAL"
            elif detalhe["dentro_do_limite"] and not incompletas and efeitos_ok:
                parada = "VOLUME_PLANEJADO"
        elif trilha == "melhoria":
            detalhe = _melhoria(cfg, r["melhoria"], lentes, efeitos, recentes, observacoes)
            if detalhe["decisao"] == "KEEP" and pendentes:
                detalhe["decisao"] = "INCONCLUSIVO"
            seca = seca and detalhe["decisao"] == "DISCARD" and all(st == "PASSOU" for st in lentes.values())
            seca = seca and r["melhoria"]["controle"]["status"] == "PASSOU" and r["melhoria"]["medida"]["status"] == "PASSOU"
        observacoes.update(recentes)
        secas = secas + 1 if seca else 0
        rodadas.append({"id": rid, "lentes": lentes, "efeitos": efeitos, "novidades": novidades,
                        "alteracoes": alteracoes, "seca": seca, "detalhe": detalhe})
        if parada is None:
            if custo == budget["unidades"] or len(rodadas) == budget["rodadas"]:
                parada = "ORCAMENTO"
            elif secas >= 2:
                parada = "DUAS_SECAS"
    return {"id": cfg["id"], "trilha": trilha, "evidencia": "DECLARADA_NAO_VERIFICADA",
            "veredito_produto": "NAO_MEDIDO", "estado": "ABERTO" if parada is None else "ENCERRADO",
            "parada": parada, "rodadas_consumidas": len(rodadas), "unidades_consumidas": custo,
            "unidades_restantes": budget["unidades"] - custo, "rodadas_restantes": budget["rodadas"] - len(rodadas),
            "secas_consecutivas": secas, "achados": achados, "rodadas": rodadas}


def _ler(path: Path) -> dict:
    if not path.is_file():
        raise CicloError("arquivo ausente")
    with path.open("rb") as f:
        return safety.loads_json(f.read(MAX_BYTES + 1), max_bytes=MAX_BYTES)


def _gravar(path: Path, estado: dict) -> None:
    data = (json.dumps(estado, ensure_ascii=False, indent=2, allow_nan=False) + "\n").encode("utf-8")
    if len(data) > MAX_BYTES:
        raise CicloError("estado excede limite de 5 MiB")
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as f:
        temp = Path(f.name)
        try:
            f.write(data)
            f.flush()
            os.fsync(f.fileno())
        except BaseException:
            f.close()
            temp.unlink(missing_ok=True)
            raise
    try:
        os.replace(temp, path)
    finally:
        temp.unlink(missing_ok=True)


@contextmanager
def _lock(path: Path):
    lock = path.with_name(path.name + ".lock")
    try:
        fd = os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    except FileExistsError as exc:
        raise CicloError("estado ocupado (lock existente)") from exc
    try:
        os.close(fd)
        yield
    finally:
        lock.unlink(missing_ok=True)


def cli_ciclo(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="engstack ciclo", description="Ledger local; nao executa ensaios.")
    sub = ap.add_subparsers(dest="acao", required=True)
    for acao in ("iniciar", "registrar", "resumo", "cancelar"):
        p = sub.add_parser(acao)
        if acao == "iniciar":
            p.add_argument("config", type=Path)
        p.add_argument("estado", type=Path)
        if acao == "registrar":
            p.add_argument("rodada", type=Path)
        p.add_argument("--json", action="store_true", help="saida JSON (padrao)")
    try:
        args = ap.parse_args(argv)
    except SystemExit as exc:
        return 2 if exc.code else 0
    try:
        path = args.estado
        if args.acao == "resumo":
            if path.is_symlink():
                raise CicloError("estado nao deve ser link simbolico")
            res = resumir(_ler(path))
        else:
            with _lock(path):
                if args.acao == "iniciar":
                    if path.exists() or path.is_symlink():
                        raise CicloError("estado ja existe")
                    cfg = _config(_ler(args.config))
                    estado = {"versao": 1, "config": cfg, "config_sha256": _config_sha(cfg), "eventos": []}
                    res = resumir(estado)
                    _gravar(path, estado)
                else:
                    if path.is_symlink():
                        raise CicloError("estado nao deve ser link simbolico")
                    estado = _ler(path)
                    res = resumir(estado)
                    evento = _ler(args.rodada) if args.acao == "registrar" else {"tipo": "cancelamento"}
                    if args.acao == "registrar" and (not isinstance(evento, dict) or evento.get("tipo") != "rodada"):
                        raise CicloError("registrar exige evento do tipo rodada")
                    # Nao confunde True com 1, nem 1.0 com 1, no retry.
                    canonico = json.dumps(evento, sort_keys=True, allow_nan=False)
                    repetido = any(canonico == json.dumps(e, sort_keys=True, allow_nan=False)
                                   for e in estado["eventos"])
                    if not repetido:
                        if res["parada"]:
                            raise CicloError("ciclo encerrado")
                        estado["eventos"].append(evento)
                        res = resumir(estado)
                        _gravar(path, estado)
        print(json.dumps(res, ensure_ascii=False, indent=2))
        return 0
    except (CicloError, safety.SafetyError, OSError) as exc:
        msg = "falha de arquivo" if isinstance(exc, OSError) else str(exc)
        print(f"erro: {msg}", file=sys.stderr)
        return 2
