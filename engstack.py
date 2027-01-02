#!/usr/bin/env python3
"""CLI unificada do Engstack (Python 3.11+ stdlib + Git).

Funciona de forma independente e offline, sem instalar nada no HOME.
Os subcomandos de seguranca, qualidade e memoria usam lazy import para
permitir uso de `doctor` e `route` mesmo em instalacoes parciais.
"""

from __future__ import annotations

import argparse
import importlib
import json
import sys
from pathlib import Path
from typing import Any, Callable

ROOT = Path(__file__).resolve().parent

INTENCOES = (
    "pesquisar",
    "planejar",
    "construir",
    "criar",
    "revisar",
    "auditar",
    "entregar",
    "enxugar",
    "otimizar-ia",
    "memoria",
)

RISCOS = ("baixo", "medio", "alto")

PERFIS = (
    "web",
    "android",
    "godot",
    "desktop-win",
    "desktop-linux",
    "cli",
    "biblioteca",
    "servico",
)

MODOS = ("casa", "rapido", "livre")

# Pisos conservadores a partir dos efeitos declarados, nao de tamanho do diff.
# Nao detectam efeitos no codigo nem concedem autoridade para a acao.
_PISOS_IMPACTO = {
    "incerteza": "medio",
    "dado-novo": "medio",
    "dado-existente": "alto",
    "alterar-dado": "alto",
    "apagar-dado": "alto",
    "dados-duraveis": "alto",
    "contrato-publico": "alto",
    "permissoes": "alto",
    "efeito-externo": "alto",
    "irreversivel": "alto",
}

# Tabela deterministica de nivel de pesquisa (0 = agir, 1 = curta, 2 = profunda 4 canais + passagem cega)
_NIVEL_PESQUISA: dict[str, dict[str, int]] = {
    "pesquisar": {"baixo": 1, "medio": 1, "alto": 2},
    "planejar": {"baixo": 0, "medio": 1, "alto": 2},
    "construir": {"baixo": 0, "medio": 1, "alto": 2},
    "criar": {"baixo": 0, "medio": 1, "alto": 2},
    "revisar": {"baixo": 0, "medio": 1, "alto": 2},
    "auditar": {"baixo": 1, "medio": 2, "alto": 2},
    "entregar": {"baixo": 0, "medio": 1, "alto": 2},
    "enxugar": {"baixo": 0, "medio": 1, "alto": 2},
    "otimizar-ia": {"baixo": 1, "medio": 2, "alto": 2},
    "memoria": {"baixo": 0, "medio": 1, "alto": 2},
}

_DESCRICAO_PESQUISA: dict[int, str] = {
    0: "agir direto (escopo conhecido e reversivel)",
    1: "pesquisa curta (fontes primarias pontuais e regra de parada)",
    2: "pesquisa profunda (4 canais complementares + passagem cega)",
}

_SKILLS_POR_INTENCAO: dict[str, list[str]] = {
    "pesquisar": ["pesquisar"],
    "planejar": ["planejar", "pesquisar", "orquestrar"],
    "construir": ["construir", "provar", "seguranca"],
    "criar": ["criar", "construir", "provar"],
    "revisar": ["revisar", "seguranca", "provar"],
    "auditar": ["auditar", "revisar", "seguranca", "pesquisar", "provar"],
    "entregar": ["provar", "seguranca", "revisar"],
    "enxugar": ["enxugar", "revisar", "provar"],
    "otimizar-ia": ["otimizar-ia", "pesquisar", "provar"],
    "memoria": ["memoria"],
}

_SKILLS_RAPIDO: dict[str, list[str]] = {
    "pesquisar": ["pesquisar"],
    "planejar": ["planejar"],
    "construir": ["construir"],
    "criar": ["criar"],
    "revisar": ["revisar"],
    "auditar": ["auditar", "revisar", "seguranca"],
    "entregar": ["provar"],
    "enxugar": ["enxugar"],
    "otimizar-ia": ["otimizar-ia"],
    "memoria": ["memoria"],
}

_PROVAS_POR_INTENCAO: dict[str, list[str]] = {
    "pesquisar": ["fontes primarias citadas", "regra de parada registrada"],
    "planejar": ["contrato curto (resultado/autoridade/efeito proibido)", "fatias reversiveis"],
    "construir": ["check de seguranca sem falhas", "prova funcional positiva e negativa"],
    "criar": ["inspecao real (teclado/contraste/pixels quando UI)", "lint de prosa ou ativos locais"],
    "revisar": ["achados reproduziveis", "revisor independente diferente do autor"],
    "auditar": ["lista completa do alvo com evidencia por item", "auditoria em fases com contraprova", "relatorio de risco e severidade"],
    "entregar": ["check limpo (--staged ou repo)", "testes reais e revisao independente/sandbox", "publicacao sem force-push"],
    "enxugar": [
        "comparacao antes/depois", "contraprova de comportamento preservado", "revisao cetica",
        "ao otimizar o fluxo, custo por entrega aceita e qualidade por etapa",
    ],
    "otimizar-ia": ["linha de base medida", "1 variavel por vez com controles intercalados", "teto de memoria"],
    "memoria": [
        "contexto carregado em ~5 fichas / ~1000 tokens",
        "nenhum segredo gravado nem item retirado/esquecido volta em buscar",
        "decisao critica reconferida no codigo real",
    ],
}

# Um arquivo por assunto: leva direto ao guia, sem passar por indice.
_GUIA_POR_ASSUNTO: dict[str, str] = {
    "tela": "skills/criar/tela.md",
    "texto": "skills/criar/texto.md",
    "3d": "skills/criar/3d.md",
    "som": "skills/criar/som.md",
    "arquitetura": "docs/repertorio/arquitetura/catalogo.md",
    "dados": "docs/repertorio/dados/catalogo-dados.md",
    "desempenho": "docs/repertorio/desempenho/catalogo.md",
    "testes": "docs/repertorio/qualidade/catalogo.md",
    "documentacao": "docs/repertorio/documentacao/README.md",
    "entrega": "docs/repertorio/automacao-entrega/README.md",
    "producao": "skills/seguranca/prontidao.md",
    "memoria": "skills/memoria/SKILL.md",
}

# Prova do efeito em Rapido, sem impor artefatos ou publicacao de Casa.
_PROVAS_RAPIDO: dict[str, list[str]] = {
    "pesquisar": ["fonte primaria e limite da evidencia"],
    "planejar": ["resultado, limite e proximo passo verificaveis"],
    "construir": ["check de seguranca sem falhas", "prova funcional positiva e negativa"],
    "criar": ["inspecao real do resultado (teclado/contraste/pixels quando UI)"],
    "revisar": ["achados reproduziveis e limite da revisao"],
    "auditar": ["achado com contraprova e limite de escopo"],
    "entregar": ["check limpo (--staged ou repo)", "prova do resultado entregue (reusar a existente)"],
    "enxugar": ["comparacao antes/depois com contraprova de comportamento preservado"],
    "otimizar-ia": ["comparacao antes/depois com controle"],
    "memoria": ["consulta ou ficha registrada com escopo e fonte"],
}

_PROVAS_RISCO_ALTO = [
    "errata executavel para defeitos corrigidos",
    "revisao adversarial em contexto limpo",
]


def _ensure_root_on_path() -> None:
    root_str = str(ROOT)
    if root_str not in sys.path:
        sys.path.insert(0, root_str)


def _check_python() -> dict[str, str]:
    ver = f"{sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}"
    status = "PASSOU" if sys.version_info >= (3, 11) else "FALHOU"
    detalhe = f"Python {ver}" if status == "PASSOU" else f"Python {ver} (minimo requerido: 3.11)"
    return {"item": "python", "obrigatorio": "sim", "status": status, "detalhe": detalhe}


def _check_cli_tool(nome: str, cmd_args: list[str], obrigatorio: bool) -> dict[str, str]:
    import shutil
    import subprocess

    if nome == "git":
        # Nome nu ou which() no Windows rodariam um git.exe plantado na pasta atual.
        _ensure_root_on_path()
        try:
            from ferramentas.seguranca import staged_audit

            exe = staged_audit.caminho_git()
        except (ImportError, RuntimeError):
            exe = None
    else:
        exe = shutil.which(nome)
    if not exe:
        return {
            "item": nome,
            "obrigatorio": "sim" if obrigatorio else "nao",
            "status": "FALHOU" if obrigatorio else "NAO_MEDIDO",
            "detalhe": "nao encontrado no PATH",
        }
    try:
        proc = subprocess.run(
            [exe, *cmd_args],
            capture_output=True,
            text=True,
            timeout=5,
            check=False,
        )
        saida = (proc.stdout or proc.stderr or "").strip().splitlines()
        resumo = saida[0] if saida else exe
        status = "PASSOU" if proc.returncode == 0 else ("FALHOU" if obrigatorio else "NAO_MEDIDO")
        return {
            "item": nome,
            "obrigatorio": "sim" if obrigatorio else "nao",
            "status": status,
            "detalhe": resumo,
        }
    except (OSError, subprocess.SubprocessError) as exc:
        return {
            "item": nome,
            "obrigatorio": "sim" if obrigatorio else "nao",
            "status": "FALHOU" if obrigatorio else "NAO_MEDIDO",
            "detalhe": str(exc),
        }


def _aviso_wal(versao: tuple[int, ...]) -> str:
    """Defeito raro do SQLite com WAL e duas conexoes: https://sqlite.org/wal.html"""
    corrigida = versao >= (3, 51, 3) or (versao[:2] == (3, 50) and versao >= (3, 50, 7)) or (versao[:2] == (3, 44) and versao >= (3, 44, 6))
    if versao < (3, 7, 0) or corrigida:
        return ""
    return "; atencao: com WAL e mais de uma conexao, esta versao tem defeito raro de corrupcao (corrigido na 3.51.3)"


def _check_sqlite_fts5() -> dict[str, str]:
    import sqlite3

    versao = sqlite3.sqlite_version
    try:
        conn = sqlite3.connect(":memory:")
        try:
            conn.execute("CREATE VIRTUAL TABLE _t USING fts5(conteudo)")
            conn.execute("INSERT INTO _t(conteudo) VALUES (?)", ("engstack ok",))
            achou = conn.execute(
                "SELECT conteudo FROM _t WHERE _t MATCH ?", ("engstack",)
            ).fetchone()
            ok = achou is not None and achou[0] == "engstack ok"
        finally:
            conn.close()
        return {
            "item": "sqlite-fts5",
            "obrigatorio": "sim",
            "status": "PASSOU" if ok else "FALHOU",
            "detalhe": f"SQLite {versao} com FTS5 ativo{_aviso_wal(sqlite3.sqlite_version_info)}" if ok else f"SQLite {versao} sem consulta FTS5 valida",
        }
    except sqlite3.OperationalError as exc:
        return {
            "item": "sqlite-fts5",
            "obrigatorio": "sim",
            "status": "FALHOU",
            "detalhe": f"SQLite {versao} sem FTS5 ({exc})",
        }


def run_doctor(as_json: bool = False) -> int:
    itens = [
        _check_python(),
        _check_cli_tool("git", ["--version"], obrigatorio=True),
        _check_sqlite_fts5(),
        _check_cli_tool("node", ["--version"], obrigatorio=False),
        _check_cli_tool("godot", ["--version"], obrigatorio=False),
        _check_cli_tool("playwright", ["--version"], obrigatorio=False),
    ]
    # A CLI que informa versao nao comprova a operacao do produto: um
    # Playwright instalado pode nao ter browser, um SDK pode nao ter runtime.
    # Preserve o status de cada sonda e explicite o escopo, sem baixar ou
    # iniciar ferramentas opcionais em um doctor deliberadamente barato.
    for item in itens:
        if item["item"] == "python":
            item["escopo"] = "versao_runtime"
        elif item["item"] == "sqlite-fts5":
            item["escopo"] = "consulta_fts5"
        else:
            item["escopo"] = "versao_cli"
            item["uso_funcional"] = "NAO_MEDIDO"
    obrigatorios_falharam = any(
        i["obrigatorio"] == "sim" and i["status"] != "PASSOU" for i in itens
    )
    resumo = "FALHOU" if obrigatorios_falharam else "PASSOU"
    payload = {
        "status": resumo,
        "escopo": "preflight_minimo",
        "raiz": str(ROOT.name),
        "itens": itens,
    }
    if as_json:
        print(json.dumps(payload, ensure_ascii=False, indent=2))
    else:
        print(f"engstack doctor: {resumo} (preflight minimo; nao valida a tarefa)")
        for item in itens:
            req = "obrigatorio" if item["obrigatorio"] == "sim" else "opcional"
            escopo = item["escopo"]
            limite = "; uso funcional: NAO_MEDIDO" if item.get("uso_funcional") == "NAO_MEDIDO" else ""
            print(f"- [{item['status']}] {item['item']} ({req}, {escopo}): {item['detalhe']}{limite}")
    return 1 if obrigatorios_falharam else 0


def _caminho_de_comando(caminho: str | Path) -> str:
    """Caminho absoluto para colar em shell: barras normais e aspas so com espaco."""
    texto = Path(caminho).as_posix()
    return f'"{texto}"' if " " in texto else texto


def build_route(
    intencao: str,
    risco: str | None = None,
    perfil: str | None = None,
    modo: str = "casa",
    impactos: list[str] | None = None,
    assuntos: list[str] | None = None,
) -> dict[str, Any]:
    if modo == "livre":
        return {
            "modo": "livre",
            "metodo_ativo": False,
            "memoria_ativa": False,
            "orquestracao_ativa": False,
            "nivel_pesquisa": None,
            "skills": [],
            "perfil": None,
            "provas_minimas": [],
            "aviso": (
                "Modo Livre ativo: metodo, memoria e orquestracao desativados "
                "nesta tarefa. Restricoes fisicas de ambiente e regras do "
                "servidor Git continuam valendo, e a protecao de segredos tambem."
            ),
        }

    modo_pedido, risco_informado = modo, risco
    # Omissao nao equivale a risco medio explicitamente declarado.
    if risco is None:
        risco = "baixo" if modo == "rapido" else "medio"
    risco_base = risco
    impactos = list(dict.fromkeys(impactos or []))
    for impacto in impactos:
        if impacto not in _PISOS_IMPACTO:
            raise ValueError(f"impacto desconhecido: {impacto}")
        piso = _PISOS_IMPACTO[impacto]
        if RISCOS.index(piso) > RISCOS.index(risco):
            risco = piso
    escalonamentos = []
    if risco != risco_base:
        escalonamentos.append("risco efetivo elevado pelos efeitos declarados")
    if modo == "rapido" and risco != "baixo":
        modo = "casa"
        escalonamentos.append("Modo Rapido exige risco baixo; usar Modo Casa")

    nivel = _NIVEL_PESQUISA[intencao][risco]
    if modo == "rapido":
        skills = list(_SKILLS_RAPIDO[intencao])
        # Reduzir leitura e cerimonia, nao a prova do efeito prometido.
        provas = [
            "verdade operacional (PASSOU/FALHOU/NAO_MEDIDO)",
            *_PROVAS_RAPIDO[intencao],
        ]
    else:
        skills = list(_SKILLS_POR_INTENCAO[intencao])
        if nivel == 2 and "pesquisar" not in skills:
            skills.append("pesquisar")
        if risco == "alto" and "orquestrar" not in skills:
            skills.append("orquestrar")
        provas = list(_PROVAS_POR_INTENCAO[intencao])
        if intencao in {"construir", "criar"} and "arquitetura" in (assuntos or ()):
            skills.insert(0, "planejar")
        if "planejar" in skills:
            provas.append("decisao estrutural: alternativas, criterio de escolha e contraprova")
        if risco == "medio" and intencao in {"construir", "criar", "entregar", "enxugar", "otimizar-ia"}:
            provas.append("revisao independente da mudanca material")
        if risco == "alto":
            for extra in _PROVAS_RISCO_ALTO:
                if extra not in provas:
                    provas.append(extra)

    skills_caminhos = [f"skills/{s}/SKILL.md" for s in skills]
    perfil_info: dict[str, Any] | None = None
    if perfil:
        caminho_perfil = f"perfis/{perfil}.md"
        perfil_info = {
            "nome": perfil,
            "arquivo": caminho_perfil,
            "presente": (ROOT / caminho_perfil).is_file(),
        }

    payload = {
        "modo": modo,
        "metodo_ativo": True,
        "memoria_ativa": modo == "casa",
        "orquestracao_ativa": modo == "casa" and (risco == "alto" or intencao in {"planejar", "auditar"}),
        "intencao": intencao,
        "risco": risco,
        "nivel_pesquisa": nivel,
        "descricao_pesquisa": _DESCRICAO_PESQUISA[nivel],
        "skills": skills,
        "skills_caminhos": skills_caminhos,
        "perfil": perfil_info,
        "provas_minimas": provas,
    }
    if assuntos:
        payload["guias"] = [_GUIA_POR_ASSUNTO[a] for a in dict.fromkeys(assuntos)]
    if intencao == "entregar" or (modo == "casa" and risco == "alto"):
        payload["contrato_entrega"] = "perfis/entrega.md"
    if modo == "casa":
        payload["uso_de_skills"] = (
            "Leia e aplique a skill pertinente. Pesquise antes de inventar. "
            "Se houver alternativa melhor, lacuna complexa ou improviso recorrente, proponha PR com prova."
        )
        interpretador = _caminho_de_comando(sys.executable)
        motor = _caminho_de_comando(ROOT / "engstack.py")
        payload["comando_memoria"] = f'{interpretador} {motor} memoria contexto "<a tarefa em uma frase>"'
    # Mantenha a saida comum concisa e compativel (novos campos so quando
    # explicam efeitos informados ou mudanca da rota pedida).
    if impactos or escalonamentos:
        payload.update(
            modo_solicitado=modo_pedido,
            risco_informado=risco_informado,
            impactos=impactos,
            escalonamentos=escalonamentos,
        )
    return payload


def _textos_da_rota(payload: dict[str, Any]) -> dict[str, str]:
    """Skills, guias e perfil escolhidos, para ler tudo em uma chamada. Falta de um e erro, nunca texto parcial."""
    caminhos = [*payload.get("skills_caminhos", []), *payload.get("guias", [])]
    if payload.get("perfil"):
        caminhos.append(payload["perfil"]["arquivo"])
    if payload.get("contrato_entrega"):
        caminhos.append(payload["contrato_entrega"])
    return {c: (ROOT / c).read_text(encoding="utf-8") for c in dict.fromkeys(caminhos)}


def run_route(args: argparse.Namespace) -> int:
    payload = build_route(
        intencao=args.intencao,
        risco=args.risco,
        perfil=args.perfil,
        modo=args.modo,
        impactos=getattr(args, "impacto", None),
        assuntos=getattr(args, "assunto", None),
    )
    textos: dict[str, str] = {}
    if getattr(args, "entrada", False) and payload["modo"] != "livre":
        try:
            textos = _textos_da_rota(payload)
        except (OSError, UnicodeDecodeError) as exc:
            print(f"NAO_MEDIDO: instrucao ausente ou ilegivel ({type(exc).__name__})", file=sys.stderr)
            return 2
        payload["entrada"] = textos
        if hasattr(sys.stdout, "reconfigure"):
            sys.stdout.reconfigure(encoding="utf-8")
    if args.json:
        print(json.dumps(payload, ensure_ascii=False, indent=2))
        return 0

    if payload["modo"] == "livre":
        print(payload["aviso"])
        return 0

    print(f"modo: {payload['modo']} | intencao: {payload['intencao']} | risco: {payload['risco']}")
    for motivo in payload.get("escalonamentos", []):
        print(f"escalonamento: {motivo}")
    if payload.get("impactos"):
        print(f"efeitos declarados: {', '.join(payload['impactos'])}")
    print(f"nivel de pesquisa: {payload['nivel_pesquisa']} - {payload['descricao_pesquisa']}")
    if payload.get("comando_memoria"):
        print(f"memoria ativa: sim (se o historico puder mudar a decisao: {payload['comando_memoria']})")
    else:
        print("memoria ativa: nao")
    print(f"skills: {', '.join(payload['skills_caminhos'])}")
    if "uso_de_skills" in payload:
        print(payload["uso_de_skills"])
    if payload.get("guias"):
        print(f"guias do assunto: {', '.join(payload['guias'])}")
    if payload.get("contrato_entrega"):
        print(f"contrato de entrega: {payload['contrato_entrega']}")
    if payload["perfil"]:
        p = payload["perfil"]
        estado = "disponivel" if p["presente"] else "ausente"
        print(f"perfil: {p['nome']} ({p['arquivo']} - {estado})")
    print("provas minimas:")
    for prova in payload["provas_minimas"]:
        print(f"- {prova}")
    if textos:
        print(f"textos a seguir: {len(textos)} (se vierem menos, a saida foi cortada)")
    for caminho, texto in textos.items():
        print(f"\n===== {caminho} =====\n{texto.rstrip()}")
    return 0


def _lazy_call(module_name: str, func_name: str, call_arg: Any) -> int:
    _ensure_root_on_path()
    try:
        mod = importlib.import_module(module_name)
    except ModuleNotFoundError as exc:
        print(
            f"[FALHOU] modulo '{module_name}' indisponivel ({exc}). "
            "Verifique se a pasta ferramentas/ esta completa.",
            file=sys.stderr,
        )
        return 2
    func: Callable[[Any], Any] | None = getattr(mod, func_name, None)
    if func is None or not callable(func):
        print(
            f"[FALHOU] funcao '{func_name}' nao encontrada em '{module_name}'.",
            file=sys.stderr,
        )
        return 2
    resultado = func(call_arg)
    if isinstance(resultado, int):
        return resultado
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="engstack.py",
        description="CLI unificada do Engstack (offline, stdlib + Git).",
    )
    sub = parser.add_subparsers(dest="comando", required=True)

    p_doctor = sub.add_parser("doctor", help="Diagnostico local de dependencias.")
    p_doctor.add_argument("--json", action="store_true", help="Saida em JSON.")

    p_route = sub.add_parser("route", help="Roteia intencao, risco, perfil e modo.")
    p_route.add_argument("--intencao", choices=INTENCOES, required=True)
    p_route.add_argument(
        "--risco", choices=RISCOS, default=None,
        help="Risco declarado; omitido: baixo em Rapido, medio em Casa. Impactos elevam o piso.",
    )
    p_route.add_argument(
        "--assunto", choices=tuple(_GUIA_POR_ASSUNTO), action="append", default=[],
        help="Assunto da tarefa (repetivel): acrescenta o guia certo a rota.",
    )
    p_route.add_argument("--perfil", choices=PERFIS, default=None)
    p_route.add_argument("--modo", choices=MODOS, default="casa")
    p_route.add_argument(
        "--impacto", choices=tuple(_PISOS_IMPACTO), action="append", default=[],
        help="Efeito declarado (repetivel), eleva piso de risco. Nao concede autorizacao.",
    )
    p_route.add_argument("--entrada", action="store_true", help="Traz junto o texto das skills, guias e perfil da rota.")
    p_route.add_argument("--json", action="store_true", help="Saida em JSON.")

    # As opcoes vivem em ferramentas/seguranca/cli.py; aqui so aparece na lista.
    sub.add_parser("check", help="Verificacoes de seguranca e higiene. Consulte check --help.", add_help=False)

    p_audit = sub.add_parser(
        "audit-skill",
        aliases=["audit"],
        help="Audita uma skill externa antes da adocao.",
    )
    p_audit.add_argument("pasta", help="Caminho da pasta da skill.")
    p_audit.add_argument("--estrito", action="store_true", help="Recusa tambem achado de severidade media.")
    p_audit.add_argument("--json", action="store_true", help="Saida em JSON.")

    p_pub = sub.add_parser("publicar", help="Exporta versao limpa por allowlist.")
    p_pub.add_argument("--repo", default=".", help="Repositorio de origem.")
    p_pub.add_argument("--destino", required=True, help="Caminho de destino.")
    p_pub.add_argument("--allowlist", required=True, help="Arquivo de allowlist.")
    p_pub.add_argument("--pessoal", "--pii-config", dest="pessoal", default=None, help="Arquivo local com nomes/emails pessoais.")
    p_pub.add_argument(
        "--permitir-sem-pii-local",
        dest="permitir_sem_pii_local",
        action="store_true",
        help="Permite exportar mesmo sem lista local de PII (ex.: CI/testes sinteticos).",
    )

    p_pub.add_argument("--manter-copia", action="store_true", help="Nao apaga a copia isolada quando bloquear.")
    p_pub.add_argument(
        "--aceitar-nao-lido",
        dest="aceitar_nao_lido",
        action="append",
        default=[],
        metavar="CAMINHO",
        help="Arquivo que a varredura nao abre (PDF, DOCX, imagem) e voce ja conferiu por fora (repetivel).",
    )

    p_proof = sub.add_parser(
        "proof",
        help="Utilitario experimental/opcional (inspect|run|verify); nao e portao de entrega.",
        add_help=False,
    )
    p_proof.add_argument("proof_args", nargs=argparse.REMAINDER)

    p_errata = sub.add_parser(
        "errata",
        help="Registra, verifica ou executa contraprovas de Errata (registrar|verificar|executar|corrigir).",
        add_help=False,
    )
    p_errata.add_argument("errata_args", nargs=argparse.REMAINDER)

    p_auditoria = sub.add_parser("auditoria", help="Divide a auditoria em partes e junta o dossie (preparar|conferir|dossie|fechar).", add_help=False)
    p_auditoria.add_argument("auditoria_args", nargs=argparse.REMAINDER)

    p_mem = sub.add_parser(
        "memoria",
        help="Memoria local do Engstack. Consulte memoria --help.",
        add_help=False,
    )
    p_mem.add_argument("memoria_args", nargs=argparse.REMAINDER)

    return parser


def _configurar_saida() -> None:
    """Mantem a saida em UTF-8 em qualquer console (cp1252 no Windows quebrava JSON)."""
    for fluxo in (sys.stdout, sys.stderr):
        if hasattr(fluxo, "reconfigure"):
            try:
                fluxo.reconfigure(encoding="utf-8", errors="backslashreplace")
            except (ValueError, OSError):
                pass


def main(argv: list[str] | None = None) -> int:
    _configurar_saida()
    raw = list(sys.argv[1:] if argv is None else argv)
    if raw and raw[0] in {"proof", "errata", "memoria", "check", "auditoria"}:
        if raw[0] == "auditoria":
            return _lazy_call("ferramentas.qualidade.auditoria", "cli_auditoria", raw[1:])
        if raw[0] == "proof":
            return _lazy_call("ferramentas.qualidade.proof_run", "cli_proof", raw[1:])
        if raw[0] == "errata":
            return _lazy_call("ferramentas.qualidade.errata", "cli_errata", raw[1:])
        if raw[0] == "memoria":
            return _lazy_call("ferramentas.memoria.cli", "cli_memoria", raw[1:])
        return _lazy_call("ferramentas.seguranca.cli", "run_check", raw[1:])

    parser = build_parser()
    args = parser.parse_args(raw)
    cmd = args.comando

    if cmd == "doctor":
        return run_doctor(as_json=args.json)
    if cmd == "route":
        return run_route(args)
    if cmd in {"audit-skill", "audit"}:
        return _lazy_call("ferramentas.seguranca.skill_scan", "cli_scan", args)
    if cmd == "publicar":
        return _lazy_call("ferramentas.seguranca.publicar", "cli_publicar", args)

    parser.error(f"Comando desconhecido: {cmd}")
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
