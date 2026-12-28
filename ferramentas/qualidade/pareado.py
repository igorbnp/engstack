"""Relatório opcional para ensaios pareados. Valida recibos, não executa oráculos.

Nenhuma decisão de adoção é produzida aqui. Referências e papéis declarados
precisam de conferência independente; hashes não certificam autoria ou execução.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from datetime import datetime, timedelta
from pathlib import Path

PASSOU = "PASSOU"
FALHOU = "FALHOU"
NAO_MEDIDO = "NAO_MEDIDO"
ESTADOS = {PASSOU, FALHOU, NAO_MEDIDO}
_CONTROLES = {
    "brief_sha256", "fixture_pin", "oraculo_sha256", "smoke_sha256",
    "handoff_sha256", "modelo", "esforco", "ambiente",
    "ferramentas_sha256", "orcamento_ms", "relogio",
}
_GUARDAS = ("contexto_frio", "isolado", "oraculo_oculto", "oraculo_calibrado",
            "avaliacao_cega", "atribuicao_predefinida")
_SHA = re.compile(r"[a-f0-9]{64}")


def _exigir(ok, motivo):
    if not ok:
        raise ValueError(motivo)


def _sha(value):
    return isinstance(value, str) and _SHA.fullmatch(value) is not None


def _pin(value):
    return isinstance(value, str) and re.fullmatch(r"(?:[a-f0-9]{40}|[a-f0-9]{64})", value) is not None


def _texto(value):
    if not (isinstance(value, str) and 0 < len(value) <= 200 and value == value.strip()):
        return False
    try:
        value.encode("utf-8")  # Rejeita surrogate isolado, preserva caracteres suplementares.
    except UnicodeEncodeError:
        return False
    return True


def _ms(value):
    return type(value) is int and value >= 0


def _chaves(obj, expected, nome):
    _exigir(isinstance(obj, dict) and set(obj) == set(expected), f"{nome}: campos inválidos")


def _sem_duplicata(items):
    return len(items) == len(set(items))


def _controles_ok(obj, allow_missing=False):
    _chaves(obj, _CONTROLES, "condições")
    for k, v in obj.items():
        if allow_missing and v is None:
            continue
        valid = (_sha(v) if k.endswith("_sha256") else _pin(v) if k == "fixture_pin"
                 else _ms(v) and v > 0 if k == "orcamento_ms" else _texto(v))
        _exigir(valid, f"condições: {k} inválido")


def validar_plano(plano):
    _chaves(plano, ("versao", "tarefa", "condicoes", "metodos", "pares", "casos"), "plano")
    _exigir(type(plano["versao"]) is int and plano["versao"] == 1 and _texto(plano["tarefa"]),
            "plano: versão/tarefa inválida")
    _controles_ok(plano["condicoes"])
    _chaves(plano["metodos"], ("A", "B"), "métodos")
    _exigir(all(_texto(v) for v in plano["metodos"].values())
            and len(set(plano["metodos"].values())) == 2, "métodos devem ser distintos")
    for key in ("pares", "casos"):
        values = plano[key]
        _exigir(isinstance(values, list) and bool(values), f"plano: {key} vazio")
        ids = []
        for row in values:
            _chaves(row, ("id", "ordem") if key == "pares" else ("id", "critico"), key)
            _exigir(_texto(row["id"]), f"plano: id inválido em {key}")
            if key == "pares":
                _exigir(row["ordem"] in ("AB", "BA", "SIMULTANEA"), "ordem inválida")
            else:
                _exigir(type(row["critico"]) is bool, "critico deve ser booleano")
            ids.append(row["id"])
        _exigir(_sem_duplicata(ids), f"plano: ids repetidos em {key}")


def _timestamp_utc(value):
    if not isinstance(value, str):
        return False
    try:
        return datetime.fromisoformat(value).utcoffset() == timedelta(0)
    except ValueError:
        return False


def _validar_marco(value, name):
    if value is None:
        return
    fields = ("ms", "contrato_sha256", "evidencia_sha256", "artefato_pin") if name == "handoff" else ("ms", "contrato_sha256", "evidencia_sha256")
    _chaves(value, fields, "marco")
    if name == "handoff":
        _exigir(value["artefato_pin"] is None or _pin(value["artefato_pin"]), "pin do handoff inválido")
    _exigir(_ms(value["ms"]) and _sha(value["contrato_sha256"])
            and _sha(value["evidencia_sha256"]), "marco inválido")


def _validar_medida(value):
    if value is None:
        return
    _chaves(value, ("valor", "unidade", "janela", "evidencia_sha256"), "medida")
    _exigir(_ms(value["valor"]) and _texto(value["unidade"])
            and value["janela"] in ("smoke", "handoff", "extra")
            and _sha(value["evidencia_sha256"]), "medida inválida")


def _validar_braco(braco, casos):
    labels = ("executor", "metodo", "condicoes", "guardas", "inicio_utc", "marcos",
              "artefato_pin", "julgamento", "tokens", "custo")
    _chaves(braco, labels, "braço")
    _exigir(_texto(braco["executor"]) and _texto(braco["metodo"]), "braço: executor/método")
    _controles_ok(braco["condicoes"], allow_missing=True)
    guardas = braco["guardas"]
    # Registros anteriores ao guard de calibração continuam descritivos:
    # ausência equivale a não confirmada, nunca a True.
    _exigir(isinstance(guardas, dict) and set(_GUARDAS) - {"oraculo_calibrado"} <= set(guardas)
            and set(guardas) <= set(_GUARDAS), "guardas: campos inválidos")
    _exigir(all(v is None or type(v) is bool for v in guardas.values()), "guardas inválidas")
    _exigir(braco["inicio_utc"] is None or _timestamp_utc(braco["inicio_utc"]), "início UTC inválido")
    _chaves(braco["marcos"], ("smoke", "handoff", "extra"), "marcos")
    sm, ha, ex = (braco["marcos"][k] for k in ("smoke", "handoff", "extra"))
    _validar_marco(sm, "smoke")
    _validar_marco(ha, "handoff")
    if ex is not None:
        _chaves(ex, ("ms", "evidencia_sha256"), "cauda extra")
        _exigir(_ms(ex["ms"]) and _sha(ex["evidencia_sha256"]), "cauda extra inválida")
    _exigir(ha is None or sm is None or ha["ms"] >= sm["ms"], "marcos fora de ordem")
    _exigir(ex is None or (ha is not None and ex["ms"] >= ha["ms"]), "cauda extra sem handoff válido")
    _exigir(braco["artefato_pin"] is None or _pin(braco["artefato_pin"]), "artefato_pin inválido")
    j = braco["julgamento"]
    if j is not None:
        _chaves(j, ("avaliador", "artefato_pin", "oraculo_sha256", "recibo_sha256", "casos"), "julgamento")
        _exigir(_texto(j["avaliador"]) and _pin(j["artefato_pin"])
                and _sha(j["oraculo_sha256"]) and _sha(j["recibo_sha256"]), "julgamento inválido")
        _exigir(isinstance(j["casos"], dict) and set(j["casos"]) <= set(casos), "casos fora do plano")
        for row in j["casos"].values():
            _chaves(row, ("estado", "evidencia_sha256"), "caso")
            _exigir(isinstance(row["estado"], str) and row["estado"] in ESTADOS, "estado inválido")
            _exigir((_sha(row["evidencia_sha256"]) if row["estado"] != NAO_MEDIDO
                     else row["evidencia_sha256"] is None or _sha(row["evidencia_sha256"])),
                    "caso observado exige evidência")
    for key in ("tokens", "custo"):
        _validar_medida(braco[key])


def _diferencas(plano, bracos, ordem, ordem_planejada):
    motivos = []
    if ordem != ordem_planejada:
        motivos.append("ordem não corresponde ao plano")
    executores = {b["executor"] for b in bracos.values() if b}
    if len(executores) != 2:
        motivos.append("dois executores independentes não confirmados")
    for k, b in bracos.items():
        if b is None:
            motivos.append(f"{k}: execução ausente")
            continue
        if b["metodo"] != plano["metodos"][k]:
            motivos.append(f"{k}: método divergente")
        for cond in sorted(_CONTROLES):
            if b["condicoes"][cond] != plano["condicoes"][cond]:
                motivos.append(f"{k}: {cond} ausente/divergente")
        for guarda in _GUARDAS:
            if b["guardas"].get(guarda) is not True:
                motivos.append(f"{k}: {guarda} não confirmado")
        if any(m is not None and m["ms"] > plano["condicoes"]["orcamento_ms"]
               for m in b["marcos"].values()):
            motivos.append(f"{k}: marco fora do orçamento")
        j = b["julgamento"]
        if j and j["avaliador"] in executores:
            motivos.append(f"{k}: avaliador é autor de um braço")
    return motivos


def _qualidade(plano, braco, executores):
    ids = [row["id"] for row in plano["casos"]]
    casos = {k: NAO_MEDIDO for k in ids}
    motivos = []
    j = braco["julgamento"] if braco else None
    if j is None:
        motivos.append("julgamento ausente")
    elif (j["avaliador"] in executores or j["artefato_pin"] != braco["artefato_pin"]
          or j["oraculo_sha256"] != plano["condicoes"]["oraculo_sha256"]):
        motivos.append("julgamento sem independência declarada ou revisão/oráculo divergente")
    else:
        casos.update({k: row["estado"] for k, row in j["casos"].items()})
    counts = {k: list(casos.values()).count(k) for k in (PASSOU, FALHOU, NAO_MEDIDO)}
    estado = FALHOU if counts[FALHOU] else NAO_MEDIDO if counts[NAO_MEDIDO] else PASSOU
    criticos = [r["id"] for r in plano["casos"] if r["critico"] and casos[r["id"]] == FALHOU]
    return {"estado": estado, "previstos": len(ids), "contagem": counts,
            "falhas_criticas": criticos, "casos": casos, "limites": motivos}


def _marco(plano, braco, name):
    if braco is None:
        return None
    m = braco["marcos"][name]
    if (m is None or braco["inicio_utc"] is None or
            m["contrato_sha256"] != plano["condicoes"][name + "_sha256"] or
            m["ms"] > plano["condicoes"]["orcamento_ms"]):
        return None
    return m["ms"]


def _relatorio_par(plano, bracos, motivos):
    executores = {b["executor"] for b in bracos.values() if b}
    qualidade = {k: _qualidade(plano, b, executores) for k, b in bracos.items()}
    tempos = {}
    for name in ("smoke", "handoff"):
        raw = {k: _marco(plano, b, name) for k, b in bracos.items()}
        ok = not motivos and all(x is not None for x in raw.values())
        vinculo = None
        if name == "handoff":
            vinculo = {k: PASSOU if b and b["artefato_pin"] is not None
                       and b["marcos"]["handoff"] is not None
                       and b["marcos"]["handoff"]["artefato_pin"] == b["artefato_pin"]
                       else NAO_MEDIDO for k, b in bracos.items()}
            ok = (ok and all(q["estado"] == PASSOU for q in qualidade.values())
                  and all(v == PASSOU for v in vinculo.values()))
        tempos[name] = {"ms_desde_inicio": raw,
                        "delta_ms_B_menos_A": raw["B"] - raw["A"] if ok else None,
                        "estado_comparacao": PASSOU if ok else NAO_MEDIDO}
        if vinculo is not None:
            tempos[name]["mesmo_pin_artefato"] = vinculo
    cauda = {}
    for k, b in bracos.items():
        e = b["marcos"]["extra"] if b else None
        h = tempos["handoff"]["ms_desde_inicio"][k]
        cauda[k] = e["ms"] - h if e and h is not None and e["ms"] <= plano["condicoes"]["orcamento_ms"] else None
    medidas = {}
    for metric in ("tokens", "custo"):
        values = {k: b[metric] if b else None for k, b in bracos.items()}
        a, b = values["A"], values["B"]
        # Uma janela "extra" é específica de cada método e não representa
        # o mesmo produto; registrá-la não autoriza comparar produtividade.
        comparable = (not motivos and a and b and a["janela"] == b["janela"]
                      and a["unidade"] == b["unidade"] and a["janela"] != "extra"
                      and tempos[a["janela"]]["estado_comparacao"] == PASSOU)
        medidas[metric] = {"declarados": values,
                           "delta_B_menos_A": b["valor"] - a["valor"] if comparable else None,
                           "estado_comparacao": PASSOU if comparable else NAO_MEDIDO}
    return {"condicoes_comparaveis_declaradas": PASSOU if not motivos else NAO_MEDIDO,
            "limites": motivos,
            "qualidade_por_braco": qualidade, "tempos": tempos,
            "cauda_extra_ms_desde_handoff": cauda, "medidas": medidas,
            "ganho_causal": NAO_MEDIDO}


def comparar(plano_bytes, resultados):
    """Compara declarações com os bytes do plano, sem certificar autenticidade."""
    _exigir(isinstance(plano_bytes, bytes) and len(plano_bytes) <= 4_000_000, "bytes do plano inválidos")
    plano_sha256 = hashlib.sha256(plano_bytes).hexdigest()
    plano = _parse(plano_bytes)
    validar_plano(plano)
    _chaves(resultados, ("versao", "plano_sha256", "execucoes"), "resultados")
    _exigir(type(resultados["versao"]) is int and resultados["versao"] == 1
            and _sha(plano_sha256) and resultados["plano_sha256"] == plano_sha256,
            "resultados: versão ou hash do plano divergente")
    _exigir(isinstance(resultados["execucoes"], dict), "execuções devem ser objeto")
    expected = {r["id"]: r["ordem"] for r in plano["pares"]}
    _exigir(set(resultados["execucoes"]) <= set(expected), "pares fora do plano")
    rel = {}
    ids = [r["id"] for r in plano["casos"]]
    for pair, order in expected.items():
        record = resultados["execucoes"].get(pair, {"ordem": None, "A": None, "B": None})
        _chaves(record, ("ordem", "A", "B"), "par")
        _exigir(record["ordem"] in (None, "AB", "BA", "SIMULTANEA"), "ordem observada inválida")
        arms = {k: record[k] for k in ("A", "B")}
        for b in arms.values():
            if b is not None:
                _validar_braco(b, ids)
        rel[pair] = _relatorio_par(plano, arms, _diferencas(plano, arms, record["ordem"], order))
    return {"plano_sha256": plano_sha256, "tarefa": plano["tarefa"],
            "pares_previstos": len(expected), "pares": rel,
            "eficacia_geral": NAO_MEDIDO,
            "limite": "Conferência formal de declarações. Não autentica recibos, não executa oráculos nem mede causalidade."}


def _object_hook(items):
    d = dict(items)
    _exigir(len(d) == len(items), "JSON: chave duplicada")
    return d


def _constant(_):
    raise ValueError("JSON: número não finito")


def _parse(data):
    return json.loads(data.decode("utf-8"), object_pairs_hook=_object_hook,
                      parse_constant=_constant)


def _read(path):
    with Path(path).open("rb") as file:
        data = file.read(4_000_001)
    _exigir(len(data) <= 4_000_000, "JSON acima do limite de 4 MB")
    return data


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("plano")
    p.add_argument("resultados")
    args = p.parse_args(argv)
    try:
        rel = comparar(_read(args.plano), _parse(_read(args.resultados)))
    except (OSError, UnicodeError, ValueError, TypeError, RecursionError) as err:
        # Não despejar conteúdo de recibos/pastas no console.
        mensagem = ("FALHOU: registro invalido ou ilegivel"
                    + (f" ({err})" if type(err) is ValueError and not isinstance(err, json.JSONDecodeError) else ""))
        # O diagnóstico não pode cair em traceback se stderr for ASCII estrito.
        print(mensagem.encode("ascii", "backslashreplace").decode("ascii"), file=sys.stderr)
        return 1
    print(json.dumps(rel, indent=2, ensure_ascii=True, allow_nan=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
