"""CLI unificada de verificação de segurança chamada por `engstack.py check`."""
from __future__ import annotations

import argparse
import json
import sys

from . import historico, pii, skill_scan, staged_audit


def run_check(argv: list[str] | argparse.Namespace | None = None) -> int:
    """Executa auditoria unificada (staged, histórico/pacote git e/ou skill externa).

    Aceita tanto lista `argv` quanto `argparse.Namespace` (usado por `engstack.py check`).

    Códigos de saída:
    - 0: LIMPO
    - 1: RECUSADO (achados encontrados)
    - 2: NAO_MEDIDO ou erro de argumentos
    """
    if isinstance(argv, argparse.Namespace):
        repo = getattr(argv, "repo", ".")
        staged_flag = bool(getattr(argv, "staged", False))
        historico_flag = bool(getattr(argv, "historico", False))
        skill_path = getattr(argv, "skill", None)
        pessoal_path = getattr(argv, "pessoal", None) or getattr(argv, "pii_config", None)
        estrito_flag = bool(getattr(argv, "estrito", False))
        em_json = bool(getattr(argv, "em_json", False) or getattr(argv, "json", False))
        alterados_flag = bool(getattr(argv, "alterados", False))
    else:
        ap = argparse.ArgumentParser(prog="engstack check")
        ap.add_argument("repo_pos", nargs="?", default=None, help="repositório Git alvo")
        ap.add_argument("--repo", dest="repo_opt", default=None, help="repositório Git alvo")
        ap.add_argument("--staged", action="store_true", help="audita o índice Git realmente staged")
        ap.add_argument(
            "--alterados", action="store_true",
            help="audita no indice so o que mudou em relacao ao HEAD. Arquivo fora do indice (editado sem "
            "git add ou nao rastreado) e contado no veredito, mas sai com codigo 0: o commit so leva o preparado",
        )
        ap.add_argument("--historico", action="store_true", help="audita histórico Git e .git (hooks/config)")
        ap.add_argument("--skill", help="pasta ou arquivo de skill externa para scan estático")
        ap.add_argument("--pessoal", "--pii-config", dest="pessoal", help="arquivo local opcional com nomes/emails pessoais")
        ap.add_argument("--estrito", action="store_true", help="modo estrito no scan de skill")
        ap.add_argument("--json", action="store_true", dest="em_json")
        try:
            args = ap.parse_args(argv)
        except SystemExit as exc:
            return 2 if exc.code else 0
        repo = args.repo_opt or args.repo_pos or "."
        staged_flag = args.staged
        historico_flag = args.historico
        skill_path = args.skill
        pessoal_path = args.pessoal
        estrito_flag = args.estrito
        em_json = args.em_json
        alterados_flag = args.alterados

    nomes, emails, nomes_status = pii.carregar_nomes_locais(pessoal_path)
    relatorio: dict = {
        "nomes_pessoais_status": nomes_status,
        "etapas": {},
    }

    rodar_staged = staged_flag or alterados_flag or (not historico_flag and not skill_path)
    if rodar_staged:
        relatorio["etapas"]["staged"] = staged_audit.auditar_staged(
            repo, nomes=nomes, emails=emails, nomes_status=nomes_status, apenas_alterados=alterados_flag
        )
    if historico_flag:
        relatorio["etapas"]["historico"] = historico.varrer_historico(
            repo, nomes=nomes, emails=emails, nomes_status=nomes_status
        )
    if skill_path:
        relatorio["etapas"]["skill"] = skill_scan.escanear_skill(
            skill_path, estrito=estrito_flag
        )

    vereditos = [etapa["veredito"] for etapa in relatorio["etapas"].values()]
    if "RECUSADO" in vereditos:
        geral = "RECUSADO"
        codigo = 1
    elif "NAO_MEDIDO" in vereditos or "REVISAR" in vereditos:
        geral = "NAO_MEDIDO"
        codigo = 2
    else:
        geral = "LIMPO"
        codigo = 0
    relatorio["veredito"] = geral
    fora = relatorio["etapas"].get("staged", {}).get("fora_do_indice", 0)
    relatorio["fora_do_indice"] = fora
    frase = f"LIMPO NO QUE FOI PREPARADO; {fora} arquivo(s) fora" if geral == "LIMPO" and fora else geral
    if nomes_status != "OK":
        frase += f"; nomes pessoais {nomes_status}"
    relatorio["veredito_linha"] = frase

    # Caminho em japonês num console cp1252 cortava o relatório no meio.
    for fluxo in (sys.stdout, sys.stderr):
        if hasattr(fluxo, "reconfigure"):
            fluxo.reconfigure(errors="backslashreplace")
    if em_json:
        print(json.dumps(relatorio, ensure_ascii=False, indent=2))
    else:
        print(f"veredito: {frase}" + (" (nomes_pessoais=OK)" if nomes_status == "OK" else ""))
        for nome_etapa, etapa in relatorio["etapas"].items():
            print(f"  {nome_etapa}: {etapa['veredito']} (achados={len(etapa.get('achados', []))})")
            for a in etapa.get("achados", []):
                print(
                    f"    - {a.get('caminho', '?')}:{a.get('linha', '?')} "
                    f"{a.get('tipo') or a.get('id', '?')} marca={a.get('marca', '-')}"
                )
            nao_lidos = etapa.get("nao_lidos") or []
            if nao_lidos:
                exemplos = ", ".join(f"{n['caminho']} ({n['motivo']})" for n in nao_lidos[:5])
                resto = f" e mais {len(nao_lidos) - 5}" if len(nao_lidos) > 5 else ""
                print(f"    NAO LIDOS por dentro: {len(nao_lidos)} -> {exemplos}{resto}")
            if etapa.get("fora_do_indice"):
                print(f"    FORA DESTA AUDITORIA: {etapa['fora_do_indice']} arquivo(s) editado(s) ou novo(s) sem git add")
            if etapa.get("motivo"):
                print(f"    motivo: {etapa['motivo']}", file=sys.stderr)
    return codigo
