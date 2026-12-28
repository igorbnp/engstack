"""Validador de pesquisa profunda Nível 2.

Exige:
1. 4 canais complementares:
   - `documentacao_primaria`
   - `implementacao_codigo`
   - `medicao_local`
   - `contraprovas_limitacoes`
2. Passagem cega independente por avaliador distinto (`avaliador_id != autor_id`).
3. Regra de parada explícita (critério, estado, iterações <= máximo, justificativa).
4. Lista `not_proven` explícita.
"""
from __future__ import annotations

from typing import Any

from ferramentas.seguranca import safety

CANAIS_OBRIGATORIOS: tuple[str, ...] = (
    "documentacao_primaria",
    "implementacao_codigo",
    "medicao_local",
    "contraprovas_limitacoes",
)


def validar_pesquisa(pesquisa: dict[str, Any]) -> dict[str, Any]:
    """Valida um relatório de pesquisa profunda Nível 2."""
    achados: list[dict[str, Any]] = []
    try:
        safety.safe_json(pesquisa, field="pesquisa", check_secrets=True)
    except safety.SafetyError as exc:
        return {
            "veredito": "RECUSADO",
            "achados": [{"tipo": "pesquisa_invalida", "detalhe": str(exc)}],
            "canais_cobertos": [],
            "canais_faltando": list(CANAIS_OBRIGATORIOS),
            "passagem_cega_ok": False,
            "regra_parada_ok": False,
        }

    if not isinstance(pesquisa, dict):
        return {
            "veredito": "RECUSADO",
            "achados": [{"tipo": "pesquisa_invalida", "detalhe": "deve ser objeto JSON"}],
            "canais_cobertos": [],
            "canais_faltando": list(CANAIS_OBRIGATORIOS),
            "passagem_cega_ok": False,
            "regra_parada_ok": False,
        }

    autor_id = str(pesquisa.get("autor_id") or "").strip()
    if not autor_id:
        achados.append({"tipo": "autor_ausente", "detalhe": "campo 'autor_id' obrigatório"})

    # 1. Os 4 canais complementares
    canais = pesquisa.get("canais")
    canais_cobertos: list[str] = []
    canais_faltando: list[str] = []
    if not isinstance(canais, dict):
        canais_faltando = list(CANAIS_OBRIGATORIOS)
        achados.append({"tipo": "canais_ausentes", "detalhe": "campo 'canais' deve ser objeto"})
    else:
        for nome in CANAIS_OBRIGATORIOS:
            itens = canais.get(nome)
            if not isinstance(itens, list) or not itens:
                canais_faltando.append(nome)
                achados.append({"tipo": "canal_faltando", "canal": nome, "detalhe": f"canal '{nome}' sem evidências"})
                continue
            validos = 0
            for idx, ev in enumerate(itens):
                if (
                    isinstance(ev, dict)
                    and isinstance(ev.get("fonte"), str) and ev["fonte"].strip()
                    and isinstance(ev.get("resumo"), str) and ev["resumo"].strip()
                ):
                    validos += 1
                else:
                    achados.append({
                        "tipo": "evidencia_invalida",
                        "canal": nome,
                        "indice": idx,
                        "detalhe": "evidência exige 'fonte' e 'resumo' não vazios",
                    })
            if validos > 0:
                canais_cobertos.append(nome)
            else:
                canais_faltando.append(nome)

    # 2. Passagem cega independente por avaliador distinto
    pc = pesquisa.get("passagem_cega")
    passagem_cega_ok = True
    if not isinstance(pc, dict):
        passagem_cega_ok = False
        achados.append({"tipo": "passagem_cega_ausente", "detalhe": "campo 'passagem_cega' obrigatório"})
    else:
        avaliador_id = str(pc.get("avaliador_id") or "").strip()
        if not avaliador_id:
            passagem_cega_ok = False
            achados.append({"tipo": "avaliador_ausente", "detalhe": "passagem_cega exige 'avaliador_id'"})
        elif autor_id and avaliador_id.casefold() == autor_id.casefold():
            passagem_cega_ok = False
            achados.append({
                "tipo": "autoavaliacao_proibida",
                "detalhe": "avaliador_id da passagem cega deve ser distinto de autor_id",
            })
        if pc.get("independente") is not True:
            passagem_cega_ok = False
            achados.append({"tipo": "passagem_nao_independente", "detalhe": "campo 'independente' deve ser True"})
        conclusao = pc.get("conclusao")
        if not isinstance(conclusao, str) or not conclusao.strip():
            passagem_cega_ok = False
            achados.append({"tipo": "passagem_sem_conclusao", "detalhe": "campo 'conclusao' obrigatório"})
        if not isinstance(pc.get("divergencias"), list):
            passagem_cega_ok = False
            achados.append({"tipo": "divergencias_invalida", "detalhe": "campo 'divergencias' deve ser lista"})
        ev_vistas = pc.get("evidencias_vistas")
        if not isinstance(ev_vistas, list) or not ev_vistas:
            passagem_cega_ok = False
            achados.append({"tipo": "passagem_sem_evidencias", "detalhe": "passagem cega deve listar 'evidencias_vistas'"})

    # 3. Regra de parada
    rp = pesquisa.get("regra_parada")
    regra_parada_ok = True
    if not isinstance(rp, dict):
        regra_parada_ok = False
        achados.append({"tipo": "regra_parada_ausente", "detalhe": "campo 'regra_parada' obrigatório"})
    else:
        criterio = rp.get("criterio")
        justificativa = rp.get("justificativa")
        iteracoes = rp.get("iteracoes")
        max_iter = rp.get("max_iteracoes")
        if not isinstance(criterio, str) or not criterio.strip():
            regra_parada_ok = False
            achados.append({"tipo": "regra_parada_incompleta", "detalhe": "campo 'criterio' obrigatório"})
        if rp.get("atendido") is not True:
            regra_parada_ok = False
            achados.append({"tipo": "regra_parada_nao_atendida", "detalhe": "pesquisa só fecha com regra_parada.atendido=True"})
        if (
            isinstance(iteracoes, bool) or not isinstance(iteracoes, int) or iteracoes < 1
            or isinstance(max_iter, bool) or not isinstance(max_iter, int) or max_iter < iteracoes
        ):
            regra_parada_ok = False
            achados.append({"tipo": "iteracoes_invalidas", "detalhe": "exige 1 <= iteracoes <= max_iteracoes"})
        if not isinstance(justificativa, str) or not justificativa.strip():
            regra_parada_ok = False
            achados.append({"tipo": "regra_parada_sem_justificativa", "detalhe": "campo 'justificativa' obrigatório"})

    # 4. not_proven explícito
    if "not_proven" not in pesquisa or not isinstance(pesquisa["not_proven"], list):
        achados.append({"tipo": "falta_not_proven", "detalhe": "campo obrigatório 'not_proven' (lista)"})

    veredito = "RECUSADO" if achados else "APROVADO"
    return {
        "veredito": veredito,
        "achados": achados,
        "canais_cobertos": canais_cobertos,
        "canais_faltando": canais_faltando,
        "passagem_cega_ok": passagem_cega_ok,
        "regra_parada_ok": regra_parada_ok,
    }
