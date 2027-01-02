"""Interface de linha de comando para o motor definitivo de memoria.

Pronta para ser invocada por `engstack.py memoria ...` via `cli_memoria(argv)`.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
from dataclasses import asdict
from pathlib import Path
from typing import Any

from ferramentas.seguranca import staged_audit
from .ficha_tarefa import (
    FichaTarefa, atualizar_ficha_tarefa, carregar_ficha_tarefa, registrar_efeito_ficha_tarefa,
    salvar_ficha_tarefa,
)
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
    verificar_sem_segredo,
)
from .indice import tokenizar
from .motor import MotorMemoria, formatar_texto


def _raiz_projeto(inicio: Path) -> Path | None:
    """Sobe ate o repositorio Git; rodar de uma subpasta nao cria outra memoria."""
    inicio = inicio.resolve()
    for pasta in (inicio, *inicio.parents):
        if (pasta / ".git").exists():
            return pasta
    return None


def _id_automatico(texto: str, existe: Any) -> str:
    base = re.sub(r"[^a-z0-9]+", "-", "-".join(tokenizar(texto)[:6]))[:60].strip("-") or "nota"
    if base.split("-", 1)[0].upper() in {"CON", "PRN", "AUX", "NUL"}:
        base = f"nota-{base}"
    candidato, n = base, 2
    while existe(candidato):
        candidato, n = f"{base}-{n}", n + 1
    return candidato


def _ficha_para_dict(ficha: Ficha) -> dict[str, Any]:
    dados = asdict(ficha)
    dados["tags"] = list(ficha.tags)
    return dados


def _imprimir(dados: Any, como_json: bool) -> None:
    if como_json:
        print(json.dumps(dados, ensure_ascii=False, indent=2))
        return
    print(formatar_texto(dados) if isinstance(dados, dict) else dados)


def _avisar_ignoradas(itens: list[str]) -> None:
    for item in itens:
        print(f"IGNORADA: {item}", file=sys.stderr)


def _nome_git(raiz: Path) -> str:
    """Nome configurado no Git; vazio se nao houver ou se for um e-mail."""
    try:
        res = subprocess.run([staged_audit.caminho_git(), "-C", str(raiz), "config", "user.name"],
                             capture_output=True, text=True, encoding="utf-8", timeout=10,
                             env=staged_audit.git_env())
    except (OSError, UnicodeDecodeError, subprocess.TimeoutExpired, staged_audit.GitNaoMedido):
        return ""
    nome = res.stdout.strip() if res.returncode == 0 else ""
    return "" if "@" in nome else nome


def _construir_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="engstack memoria", description="Motor definitivo de memoria local")
    p.add_argument("--raiz", type=Path, default=None,
                   help="Diretorio raiz do escopo projeto (padrao: raiz do repositorio Git atual)")
    p.add_argument(
        "--privado",
        type=Path,
        default=Path(os.environ["ENGSTACK_MEMORIA_PRIVADA"]) if os.environ.get("ENGSTACK_MEMORIA_PRIVADA") else None,
        help="Diretorio raiz do escopo privado (fora do Git)",
    )
    p.add_argument("--json", action="store_true", help="Saida em JSON")
    sub = p.add_subparsers(dest="cmd", required=True)

    sp = sub.add_parser("lembrar", help="Guarda uma nota ativa so com o texto")
    sp.add_argument("texto")
    sp.add_argument("--id", default=None, help="Padrao: feito das primeiras palavras")
    sp.add_argument("--tipo", choices=TIPOS, default="decisao")
    sp.add_argument("--origem", default="sessao", help="De onde veio: pedido do dono, commit, link")
    sp.add_argument("--escopo", choices=ESCOPOS, default="projeto")
    sp.add_argument("--revisar-em", default=None, help="AAAA-MM-DD ou data ISO com fuso")
    sp.add_argument("--tag", action="append", default=[])

    sp = sub.add_parser("listar", help="Uma linha por ficha")
    sp.add_argument("--escopo", choices=ESCOPOS, default="projeto")
    sp.add_argument("--incluir-inativas", action="store_true")

    ajuda_nova = {"propor": "Registra candidata, fora da busca ate aprovar", "guardar": "Grava ficha ativa com todos os campos"}
    for nome in ("propor", "guardar"):
        sp = sub.add_parser(nome, help=ajuda_nova[nome])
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

    sp = sub.add_parser("aprovar", help="Torna a candidata ativa e aposenta a que ela substitui")
    sp.add_argument("--id", required=True)
    sp.add_argument("--escopo", choices=ESCOPOS, default="projeto")
    sp.add_argument("--revisao-esperada", type=int, default=None)
    sp.add_argument("--por", default=None, help="Quem aprovou (padrao: nome do usuario do Git, sem e-mail)")
    sp.add_argument("--agora", default=None)

    sp = sub.add_parser("buscar", help="Procura e mostra as fichas inteiras")
    sp.add_argument("consulta")
    sp.add_argument("--escopo", choices=ESCOPOS, default=None, help="Padrao: projeto; fora dele, privado")
    sp.add_argument("--tipo", action="append", choices=TIPOS, default=None)
    sp.add_argument("--limite", type=int, default=20)
    sp.add_argument("--incluir-inativas", action="store_true")
    sp.add_argument("--agora", default=None)

    sp = sub.add_parser("contexto", help="Pacote curto para a IA, com teto de fichas e tokens")
    sp.add_argument("consulta")
    sp.add_argument("--escopo", choices=ESCOPOS, default="projeto")
    sp.add_argument("--max-fichas", type=int, default=5)
    sp.add_argument("--max-tokens", type=int, default=1000)
    sp.add_argument("--tipo", action="append", choices=TIPOS, default=None)
    sp.add_argument("--agora", default=None)

    sp = sub.add_parser("substituir", help="Troca uma ficha ativa por outra, com trilha")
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

    sp = sub.add_parser("expirar", help="Marca as vencidas")
    sp.add_argument("--escopo", choices=ESCOPOS, default="projeto")
    sp.add_argument("--simular", action="store_true")
    sp.add_argument("--agora", default=None)

    sp = sub.add_parser("retirar", help="Tira do uso; no Git o historico fica")
    sp.add_argument("--id", required=True)
    sp.add_argument("--escopo", choices=ESCOPOS, default="projeto")
    sp.add_argument("--estado", choices=("arquivada", "substituida"), default="arquivada")
    sp.add_argument("--motivo", default="")
    sp.add_argument("--revisao-esperada", type=int, default=None)
    sp.add_argument("--agora", default=None)

    sp = sub.add_parser("esquecer", help="Apaga ficha privada sem deixar voltar")
    sp.add_argument("--id", required=True)
    sp.add_argument("--escopo", choices=ESCOPOS, default="privado")
    sp.add_argument("--agora", default=None)
    sp.add_argument("--bloquear", action="store_true",
                    help="Registra o esquecimento mesmo sem ficha no disco (id que so existe em copia antiga)")

    sp = sub.add_parser("restaurar-privado")
    sp.add_argument("--de", dest="origem_backup", type=Path, required=True)
    sp.add_argument("--tombstones-guarda", type=Path, default=None)
    sp.add_argument("--permitir-vazio", action="store_true")
    sp.add_argument("--agora", default=None)

    sp = sub.add_parser("reindexar", help="Refaz o indice e diz o que foi ignorado")
    sp.add_argument("--escopo", choices=ESCOPOS, default="projeto")

    sp = sub.add_parser("verificar", help="Audita sem gravar")
    sp.add_argument("--escopo", choices=ESCOPOS, default=None,
                    help="Padrao: projeto, mais o registro de esquecimento privado")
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

    t_atualizar = tsub.add_parser("atualizar", help="Muda estado e proxima acao")
    t_atualizar.add_argument("--arquivo", type=Path, required=True)
    t_atualizar.add_argument("--id", required=True, help="Nome da tarefa gravado na ficha")
    t_atualizar.add_argument("--estado", default=None)
    t_atualizar.add_argument("--proxima-acao", default=None)
    t_atualizar.add_argument("--revisao-esperada", type=int, required=True)

    t_ler = tsub.add_parser("ler")
    t_ler.add_argument("--arquivo", type=Path, required=True)

    return p


def cli_memoria(argv: list[str] | None = None) -> int:
    for fluxo in (sys.stdout, sys.stderr):
        if hasattr(fluxo, "reconfigure"):
            fluxo.reconfigure(encoding="utf-8")
    parser = _construir_parser()
    bruto = list(sys.argv[1:] if argv is None else argv)
    # --json vale em qualquer posicao antes do separador '--', como nos outros comandos da casa.
    # Depois de '--' tudo e argumento literal e nunca pode ser removido.
    separador = bruto.index("--") if "--" in bruto else len(bruto)
    prefixo, resto = bruto[:separador], bruto[separador:]
    como_json = "--json" in prefixo
    bruto = [a for a in prefixo if a != "--json"] + resto
    try:
        args = parser.parse_args(bruto)
        args.json = como_json
    except SystemExit as exc:
        return int(exc.code) if isinstance(exc.code, int) else 2

    try:
        raiz = args.raiz or _raiz_projeto(Path.cwd())
        motor = MotorMemoria(raiz, args.privado)
        escopo_pedido = getattr(args, "escopo", None)
        if args.cmd in ("buscar", "verificar") and escopo_pedido is None:
            args.escopo = "projeto"
        # tarefa usa --arquivo e restaurar-privado so toca o privado: nenhum dos dois tem escopo.
        if raiz is None and getattr(args, "escopo", None) == "projeto":
            if args.cmd == "buscar" and escopo_pedido is None and motor.raiz_privado is not None:
                args.escopo = "privado"
                print("AVISO: nao ha projeto aqui (sem repositorio Git); consultando so o privado. "
                      "Para o projeto use --raiz <pasta>.", file=sys.stderr)
            else:
                print("FALHA: esta pasta nao esta num repositorio Git, entao nao ha projeto. "
                      "Use --raiz <pasta do projeto> antes do subcomando, ou --escopo privado.", file=sys.stderr)
                return 2
        agora_dt = parse_iso_utc(args.agora) if getattr(args, "agora", None) else None
        if args.cmd == "lembrar":
            if not args.id:
                # O id automatico sai do texto: recusar antes para nao ecoar o segredo nele.
                verificar_sem_segredo(args.texto, "texto")
            def existe(ficha_id: str) -> bool:
                try:
                    motor.obter(ficha_id, args.escopo)
                except ErroNaoEncontrada:
                    return False
                return True

            f = motor.guardar(
                args.id or _id_automatico(args.texto, existe),
                args.escopo,
                args.tipo,
                args.origem,
                args.texto,
                revisar_em=args.revisar_em,
                tags=args.tag,
            )
            _imprimir(_ficha_para_dict(f) if args.json else f"guardada: {f.id} ({f.tipo}, {f.escopo})", args.json)
            return 0
        if args.cmd == "listar":
            fichas = motor.listar(args.escopo, incluir_inativas=args.incluir_inativas)
            if args.json:
                _imprimir(fichas, True)
            else:
                print(f"{len(fichas)} ficha(s) em {motor._raiz_escopo(args.escopo)}")
                for f in fichas:
                    print(f"  {f['id']}  r{f['revisao']}  [{f['tipo']}, {f['estado']}]  {f['titulo']}")
            return 0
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
            f = motor.aprovar(
                args.id, args.escopo, revisao_esperada=args.revisao_esperada,
                por=_nome_git(motor.raiz_projeto or Path.cwd()) if args.por is None else args.por, agora=agora_dt,
            )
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
            _avisar_ignoradas(res["ignoradas"])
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
            _avisar_ignoradas(res["ignoradas"])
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
            res = motor.esquecer(args.id, args.escopo, agora=agora_dt, bloquear=args.bloquear)
            _imprimir(res, args.json)
            if not res["registrada"]:
                print(
                    f"ATENCAO: nao havia ficha privada '{args.id}'. Nada foi apagado; confira o id com 'listar --escopo privado'. "
                    "Se ele so existe numa copia antiga, repita com --bloquear.",
                    file=sys.stderr,
                )
                return 1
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
            _avisar_ignoradas(res["ignoradas"])
            return 1 if res["ignoradas"] else 0
        if args.cmd == "verificar":
            res = motor.verificar(args.escopo, agora=agora_dt)
            if escopo_pedido is None and motor.raiz_privado is not None:
                problema = motor.problema_exclusoes()
                if problema:
                    res = {**res, "ok": False, "problemas": [*res["problemas"], problema]}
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
                novo, reg, revisao = registrar_efeito_ficha_tarefa(
                    args.arquivo, args.chave, args.descricao, resultado=args.resultado,
                )
                _imprimir({"novo": novo, "registro": reg, "revisao": revisao}, args.json)
                return 0
            if args.tarefa_cmd == "atualizar":
                if args.estado is None and args.proxima_acao is None:
                    raise ErroValidacao("informe --estado e/ou --proxima-acao")
                ft = atualizar_ficha_tarefa(
                    args.arquivo, args.id, revisao_esperada=args.revisao_esperada,
                    estado=args.estado, proxima_acao=args.proxima_acao,
                )
                _imprimir(ft.para_dict(), args.json)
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
    except OSError as exc:
        print(f"FALHA: falha de I/O na memoria ({exc.__class__.__name__}); tente novamente", file=sys.stderr)
        return 1
    return 2


if __name__ == "__main__":
    sys.exit(cli_memoria())
