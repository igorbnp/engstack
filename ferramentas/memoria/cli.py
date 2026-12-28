"""Interface de linha de comando para o motor definitivo de memoria.

Pronta para ser invocada por `engstack.py memoria ...` via `cli_memoria(argv)`.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from dataclasses import asdict
from pathlib import Path
from typing import Any

from .ficha_tarefa import FichaTarefa, carregar_ficha_tarefa, salvar_ficha_tarefa
from .modelo import (
    ESCOPOS,
    TIPOS,
    ErroConflitoCAS,
    ErroMemoria,
    ErroNaoEncontrada,
    ErroQuarentena,
    ErroValidacao,
    Ficha,
    parse_iso_utc,
)
from .motor import MotorMemoria


def _ficha_para_dict(ficha: Ficha) -> dict[str, Any]:
    dados = asdict(ficha)
    dados["tags"] = list(ficha.tags)
    return dados


def _imprimir(dados: Any, como_json: bool) -> None:
    if como_json:
        print(json.dumps(dados, ensure_ascii=False, indent=2))
        return
    if isinstance(dados, dict):
        for k, v in dados.items():
            if isinstance(v, (list, dict)):
                print(f"{k}: {json.dumps(v, ensure_ascii=False)}")
            else:
                print(f"{k}: {v}")
    else:
        print(dados)


def _construir_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="engstack memoria", description="Motor definitivo de memoria local")
    p.add_argument("--raiz", type=Path, default=Path.cwd(), help="Diretorio raiz do escopo projeto")
    p.add_argument(
        "--privado",
        type=Path,
        default=Path(os.environ["ENGSTACK_MEMORIA_PRIVADA"]) if os.environ.get("ENGSTACK_MEMORIA_PRIVADA") else None,
        help="Diretorio raiz do escopo privado (fora do Git)",
    )
    p.add_argument("--json", action="store_true", help="Saida em JSON")
    sub = p.add_subparsers(dest="cmd", required=True)

    for nome in ("propor", "guardar"):
        sp = sub.add_parser(nome)
        sp.add_argument("--id", required=True)
        sp.add_argument("--escopo", choices=ESCOPOS, default="projeto")
        sp.add_argument("--tipo", choices=TIPOS, required=True)
        sp.add_argument("--origem", required=True)
        sp.add_argument("--titulo", default="")
        sp.add_argument("--corpo", required=True)
        sp.add_argument("--revisar-em", default=None)
        sp.add_argument("--substitui", default=None)
        sp.add_argument("--tag", action="append", default=[])
        sp.add_argument("--agora", default=None)

    sp = sub.add_parser("aprovar")
    sp.add_argument("--id", required=True)
    sp.add_argument("--escopo", choices=ESCOPOS, default="projeto")
    sp.add_argument("--revisao-esperada", type=int, default=None)
    sp.add_argument("--agora", default=None)

    sp = sub.add_parser("buscar")
    sp.add_argument("consulta")
    sp.add_argument("--escopo", choices=ESCOPOS, default="projeto")
    sp.add_argument("--tipo", action="append", choices=TIPOS, default=None)
    sp.add_argument("--limite", type=int, default=20)
    sp.add_argument("--incluir-inativas", action="store_true")
    sp.add_argument("--agora", default=None)

    sp = sub.add_parser("contexto")
    sp.add_argument("consulta")
    sp.add_argument("--escopo", choices=ESCOPOS, default="projeto")
    sp.add_argument("--max-fichas", type=int, default=5)
    sp.add_argument("--max-tokens", type=int, default=1000)
    sp.add_argument("--tipo", action="append", choices=TIPOS, default=None)
    sp.add_argument("--agora", default=None)

    sp = sub.add_parser("substituir")
    sp.add_argument("--antigo", required=True)
    sp.add_argument("--novo", required=True)
    sp.add_argument("--escopo", choices=ESCOPOS, default="projeto")
    sp.add_argument("--revisao-esperada", type=int, required=True)
    sp.add_argument("--origem", required=True)
    sp.add_argument("--corpo", required=True)
    sp.add_argument("--tipo", choices=TIPOS, default=None)
    sp.add_argument("--titulo", default="")
    sp.add_argument("--revisar-em", default=None)
    sp.add_argument("--tag", action="append", default=[])
    sp.add_argument("--agora", default=None)

    sp = sub.add_parser("expirar")
    sp.add_argument("--escopo", choices=ESCOPOS, default="projeto")
    sp.add_argument("--simular", action="store_true")
    sp.add_argument("--agora", default=None)

    sp = sub.add_parser("retirar")
    sp.add_argument("--id", required=True)
    sp.add_argument("--escopo", choices=ESCOPOS, default="projeto")
    sp.add_argument("--estado", choices=("arquivada", "substituida"), default="arquivada")
    sp.add_argument("--motivo", default="")
    sp.add_argument("--revisao-esperada", type=int, default=None)
    sp.add_argument("--agora", default=None)

    sp = sub.add_parser("esquecer")
    sp.add_argument("--id", required=True)
    sp.add_argument("--escopo", choices=ESCOPOS, default="privado")
    sp.add_argument("--agora", default=None)

    sp = sub.add_parser("restaurar-privado")
    sp.add_argument("--de", dest="origem_backup", type=Path, required=True)
    sp.add_argument("--tombstones-guarda", type=Path, default=None)
    sp.add_argument("--permitir-vazio", action="store_true")
    sp.add_argument("--agora", default=None)

    sp = sub.add_parser("reindexar")
    sp.add_argument("--escopo", choices=ESCOPOS, default="projeto")

    sp = sub.add_parser("verificar")
    sp.add_argument("--escopo", choices=ESCOPOS, default="projeto")
    sp.add_argument("--agora", default=None)

    sp = sub.add_parser("tarefa")
    tsub = sp.add_subparsers(dest="tarefa_cmd", required=True)
    t_criar = tsub.add_parser("criar")
    t_criar.add_argument("--arquivo", type=Path, required=True)
    t_criar.add_argument("--tarefa", required=True)
    t_criar.add_argument("--objetivo", required=True)
    t_criar.add_argument("--restricao", required=True)
    t_criar.add_argument("--base-git", required=True)
    t_criar.add_argument("--estado", default="pendente")
    t_criar.add_argument("--proxima-acao", required=True)

    t_efeito = tsub.add_parser("efeito")
    t_efeito.add_argument("--arquivo", type=Path, required=True)
    t_efeito.add_argument("--chave", required=True)
    t_efeito.add_argument("--descricao", required=True)
    t_efeito.add_argument("--resultado", default="ok")

    t_ler = tsub.add_parser("ler")
    t_ler.add_argument("--arquivo", type=Path, required=True)

    return p


def cli_memoria(argv: list[str] | None = None) -> int:
    for fluxo in (sys.stdout, sys.stderr):
        if hasattr(fluxo, "reconfigure"):
            fluxo.reconfigure(encoding="utf-8")
    parser = _construir_parser()
    try:
        args = parser.parse_args(argv)
    except SystemExit as exc:
        return int(exc.code) if isinstance(exc.code, int) else 2

    try:
        motor = MotorMemoria(args.raiz, args.privado)
        agora_dt = parse_iso_utc(args.agora) if getattr(args, "agora", None) else None
        if args.cmd == "propor":
            f = motor.propor(
                args.id,
                args.escopo,
                args.tipo,
                args.origem,
                args.corpo,
                titulo=args.titulo,
                revisar_em=args.revisar_em,
                substitui=args.substitui,
                tags=args.tag,
                agora=agora_dt,
            )
            _imprimir(_ficha_para_dict(f), args.json)
            return 0
        if args.cmd == "guardar":
            f = motor.guardar(
                args.id,
                args.escopo,
                args.tipo,
                args.origem,
                args.corpo,
                titulo=args.titulo,
                revisar_em=args.revisar_em,
                substitui=args.substitui,
                tags=args.tag,
                agora=agora_dt,
            )
            _imprimir(_ficha_para_dict(f), args.json)
            return 0
        if args.cmd == "aprovar":
            f = motor.aprovar(args.id, args.escopo, revisao_esperada=args.revisao_esperada, agora=agora_dt)
            _imprimir(_ficha_para_dict(f), args.json)
            return 0
        if args.cmd == "buscar":
            res = motor.buscar(
                args.consulta,
                args.escopo,
                tipos=args.tipo,
                incluir_inativas=args.incluir_inativas,
                limite=args.limite,
                agora=agora_dt,
            )
            _imprimir(res, args.json)
            return 0
        if args.cmd == "contexto":
            res = motor.contexto(
                args.consulta,
                args.escopo,
                max_fichas=args.max_fichas,
                max_tokens=args.max_tokens,
                tipos=args.tipo,
                agora=agora_dt,
            )
            _imprimir(res, args.json)
            return 0
        if args.cmd == "substituir":
            res = motor.substituir(
                args.antigo,
                args.novo,
                args.escopo,
                revisao_esperada=args.revisao_esperada,
                origem=args.origem,
                corpo=args.corpo,
                tipo=args.tipo,
                titulo=args.titulo,
                revisar_em=args.revisar_em,
                tags=args.tag,
                agora=agora_dt,
            )
            _imprimir(
                {"antiga": _ficha_para_dict(res["antiga"]), "nova": _ficha_para_dict(res["nova"])},
                args.json,
            )
            return 0
        if args.cmd == "expirar":
            res = motor.expirar(args.escopo, agora=agora_dt, aplicar=not args.simular)
            _imprimir(res, args.json)
            return 0
        if args.cmd == "retirar":
            res = motor.retirar(
                args.id,
                args.escopo,
                estado=args.estado,
                motivo=args.motivo,
                revisao_esperada=args.revisao_esperada,
                agora=agora_dt,
            )
            _imprimir(res, args.json)
            return 0
        if args.cmd == "esquecer":
            res = motor.esquecer(args.id, args.escopo, agora=agora_dt)
            _imprimir(res, args.json)
            return 0
        if args.cmd == "restaurar-privado":
            res = motor.restaurar_privado(
                args.origem_backup,
                tombstones_guarda=args.tombstones_guarda,
                permitir_vazio=args.permitir_vazio,
                agora=agora_dt,
            )
            _imprimir(res, args.json)
            return 0 if res.get("ativada") else 2
        if args.cmd == "reindexar":
            res = motor.reindexar(args.escopo)
            _imprimir(res, args.json)
            return 0
        if args.cmd == "verificar":
            res = motor.verificar(args.escopo, agora=agora_dt)
            _imprimir(res, args.json)
            return 0 if res["ok"] else 1
        if args.cmd == "tarefa":
            if args.tarefa_cmd == "criar":
                ft = FichaTarefa(
                    tarefa=args.tarefa,
                    objetivo=args.objetivo,
                    restricao=args.restricao,
                    base_git=args.base_git,
                    estado=args.estado,
                    proxima_acao=args.proxima_acao,
                )
                salvar_ficha_tarefa(args.arquivo, ft)
                _imprimir(ft.para_dict(), args.json)
                return 0
            if args.tarefa_cmd == "efeito":
                ft = carregar_ficha_tarefa(args.arquivo)
                novo, reg = ft.registrar_efeito(args.chave, args.descricao, resultado=args.resultado)
                if novo:
                    salvar_ficha_tarefa(args.arquivo, ft)
                _imprimir({"novo": novo, "registro": reg, "revisao": ft.revisao}, args.json)
                return 0
            if args.tarefa_cmd == "ler":
                ft = carregar_ficha_tarefa(args.arquivo)
                _imprimir(ft.para_dict(), args.json)
                return 0
    except ErroQuarentena as exc:
        print(f"QUARENTENA: {exc}", file=sys.stderr)
        return 2
    except (ErroConflitoCAS, ErroNaoEncontrada, ErroValidacao, ErroMemoria) as exc:
        print(f"FALHA: {exc}", file=sys.stderr)
        return 1
    return 2


if __name__ == "__main__":
    sys.exit(cli_memoria())
