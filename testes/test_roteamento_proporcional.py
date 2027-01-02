"""Provas diretas da escolha de modo, pisos e proporcionalidade (sem laboratorio)."""
from __future__ import annotations

import json
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import engstack  # noqa: E402

INTENCOES = engstack.INTENCOES
LIMITE_BYTES_TABELA = 1300
LIMITE_BYTES_AGENTS = 9500
LIMITE_BYTES_SKILLS = 68447

# Caminhos-base da tabela (guia principal + apoios), na ordem em que aparecem.
CAMINHOS_BASE = {
    "pesquisar": ("skills/pesquisar/SKILL.md",),
    "planejar": (
        "skills/planejar/SKILL.md",
        "skills/pesquisar/SKILL.md",
        "skills/orquestrar/SKILL.md",
    ),
    "construir": (
        "skills/construir/SKILL.md",
        "skills/provar/SKILL.md",
        "skills/seguranca/SKILL.md",
    ),
    "criar": (
        "skills/criar/SKILL.md",
        "skills/construir/SKILL.md",
        "skills/provar/SKILL.md",
    ),
    "revisar": (
        "skills/revisar/SKILL.md",
        "skills/seguranca/SKILL.md",
        "skills/provar/SKILL.md",
    ),
    "auditar": (
        "skills/auditar/SKILL.md",
        "skills/revisar/SKILL.md",
        "skills/seguranca/SKILL.md",
        "skills/pesquisar/SKILL.md",
        "skills/provar/SKILL.md",
    ),
    "entregar": (
        "skills/provar/SKILL.md",
        "skills/seguranca/SKILL.md",
        "skills/revisar/SKILL.md",
    ),
    "enxugar": (
        "skills/enxugar/SKILL.md",
        "skills/revisar/SKILL.md",
        "skills/provar/SKILL.md",
    ),
    "otimizar-ia": (
        "skills/otimizar-ia/SKILL.md",
        "skills/pesquisar/SKILL.md",
        "skills/provar/SKILL.md",
    ),
    "memoria": ("skills/memoria/SKILL.md",),
}
EXTRAS_BASE = {
    "construir": ("perfis/",),
    "criar": ("skills/criar/<assunto>.md",),
    "entregar": ("perfis/entrega.md",),
}
PLACEHOLDER_ASSUNTO = "skills/criar/<assunto>.md"

# Dez tarefas reais da Fila 20: todos os fluxos da tabela de 8 linhas,
# incluindo criar/alterar ou apagar dado e memoria.
CASOS_FILA_20 = (
    {"tarefa": "pesquisar como uma API externa se comporta", "intencoes": ("pesquisar",),
     "caminhos": {"pesquisar": CAMINHOS_BASE["pesquisar"]}, "args": ()},
    {"tarefa": "planejar arquitetura e alternativas", "intencoes": ("planejar",),
     "caminhos": {"planejar": CAMINHOS_BASE["planejar"]},
     "guias": ("docs/repertorio/arquitetura/catalogo.md",), "args": ("--assunto", "arquitetura")},
    {"tarefa": "criar bloco de notas novo (dado novo = risco medio)", "intencoes": ("construir",),
     "caminhos": {"construir": CAMINHOS_BASE["construir"]},
     "args": ("--modo", "rapido", "--impacto", "dado-novo"), "modo": "casa", "risco": "medio"},
    {"tarefa": "alterar ou apagar dado existente (risco alto)", "intencoes": ("construir",),
     "caminhos": {"construir": CAMINHOS_BASE["construir"]},
     "dinamicos": ("skills/pesquisar/SKILL.md", "skills/orquestrar/SKILL.md"),
     "contrato": "perfis/entrega.md",
     "args": ("--modo", "rapido", "--impacto", "dado-existente"), "modo": "casa", "risco": "alto"},
    {"tarefa": "criar tela de app", "intencoes": ("criar",),
     "caminhos": {"criar": CAMINHOS_BASE["criar"]},
     "guias": ("skills/criar/tela.md",), "args": ("--assunto", "tela")},
    {"tarefa": "revisar ou auditar antes de integrar", "intencoes": ("revisar", "auditar"),
     "caminhos": {"revisar": CAMINHOS_BASE["revisar"], "auditar": CAMINHOS_BASE["auditar"]},
     "args": ()},
    {"tarefa": "entregar e publicar versao", "intencoes": ("entregar",),
     "caminhos": {"entregar": CAMINHOS_BASE["entregar"]},
     "contrato": "perfis/entrega.md", "args": ()},
    {"tarefa": "enxugar fluxo e codigo", "intencoes": ("enxugar",),
     "caminhos": {"enxugar": CAMINHOS_BASE["enxugar"]}, "args": ()},
    {"tarefa": "otimizar modelo de IA local", "intencoes": ("otimizar-ia",),
     "caminhos": {"otimizar-ia": CAMINHOS_BASE["otimizar-ia"]}, "args": ()},
    {"tarefa": "consultar ou manter memoria", "intencoes": ("memoria",),
     "caminhos": {"memoria": CAMINHOS_BASE["memoria"]}, "args": ()},
)


def _ler_tabela_de_rota(agents_text: str) -> tuple[str, list[tuple[str, str]]]:
    linhas = agents_text.splitlines()
    inicio = next(i for i, linha in enumerate(linhas) if linha.startswith("| Fluxo |"))
    bloco: list[str] = []
    for linha in linhas[inicio:]:
        if not linha.startswith("|"):
            break
        bloco.append(linha)
    if len(bloco) < 2 or not re.fullmatch(r"\|(?:\s*---\s*\|)+", bloco[1]):
        raise AssertionError("tabela de roteamento sem separador valido")
    rotulos: list[tuple[str, str]] = []
    for linha in bloco[2:]:
        celulas = [c.strip() for c in linha.strip("|").split("|")]
        if len(celulas) != 2:
            raise AssertionError(f"linha da tabela fora do formato de 2 colunas: {linha}")
        rotulos.append((celulas[0], celulas[1]))
    return "\n".join(bloco), rotulos


def _validar_caminho_citado(alvo: str) -> None:
    if alvo == PLACEHOLDER_ASSUNTO:
        guias_criar = sorted({
            caminho for caminho in engstack._GUIA_POR_ASSUNTO.values()
            if caminho.startswith("skills/criar/")
        })
        if not guias_criar:
            raise AssertionError("tabela cita placeholder sem guias de assunto")
        for caminho in guias_criar:
            if not (ROOT / caminho).is_file():
                raise AssertionError(f"guia de assunto citado na tabela nao existe: {caminho}")
        return
    if "<" in alvo or ">" in alvo:
        raise AssertionError(f"placeholder de caminho desconhecido na tabela: {alvo}")
    destino = ROOT / alvo
    if alvo.endswith("/"):
        if not destino.is_dir():
            raise AssertionError(f"diretorio citado na tabela nao existe: {alvo}")
    elif not destino.is_file():
        raise AssertionError(f"arquivo citado na tabela nao existe: {alvo}")


def _validar_tabela_roteamento(agents_text: str) -> dict[str, dict[str, tuple[str, ...]]]:
    _tabela, linhas = _ler_tabela_de_rota(agents_text)
    if len(linhas) != 8:
        raise AssertionError("tabela de roteamento deve ter 8 linhas de dados")

    # Todo caminho de skill, doc ou perfil citado na tabela precisa existir.
    for fluxo, celula in linhas:
        for coluna in (fluxo, celula):
            for alvo in re.findall(r"`([^`]+)`", coluna):
                if alvo in INTENCOES:
                    continue
                if alvo.startswith(("skills/", "docs/", "perfis/")) or "/" in alvo:
                    _validar_caminho_citado(alvo)
                else:
                    raise AssertionError(f"token nao reconhecido na tabela: {alvo}")

    grupos: dict[str, dict[str, tuple[str, ...]]] = {}
    ordem: list[str] = []
    for fluxo, celula in linhas:
        tokens_fluxo = re.findall(r"`([^`]+)`", fluxo)
        desconhecidos = [t for t in tokens_fluxo if t not in INTENCOES]
        if desconhecidos:
            raise AssertionError(f"intencao desconhecida na tabela: {desconhecidos}")
        intencoes = [t for t in tokens_fluxo if t in INTENCOES]
        if not intencoes or len(intencoes) != len(set(intencoes)):
            raise AssertionError(f"fluxo sem intencoes unicas: {fluxo}")
        ordem.extend(intencoes)
        partes = [parte.strip() for parte in celula.split(";")]
        if len(intencoes) > 1:
            if len(partes) != len(intencoes):
                raise AssertionError(
                    f"grupos por intencao mal separados em `{fluxo}`: "
                    f"{len(partes)} partes para {len(intencoes)} intencoes"
                )
            pares = [(intencao, partes[i], ()) for i, intencao in enumerate(intencoes)]
        else:
            pares = [(intencoes[0], partes[0], tuple(partes[1:]))]
        for intencao, parte_skills, partes_extras in pares:
            alvos = re.findall(r"`([^`]+)`", parte_skills)
            for alvo in alvos:
                if not re.fullmatch(r"skills/[^/]+/SKILL\.md", alvo):
                    raise AssertionError(f"caminho de skill invalido para `{intencao}`: {alvo}")
            esperado_skills = CAMINHOS_BASE[intencao]
            if tuple(alvos) != esperado_skills:
                raise AssertionError(
                    f"tabela divergente para `{intencao}`: "
                    f"esperado {esperado_skills}, obtido {tuple(alvos)}"
                )
            extras: list[str] = []
            for parte_extra in partes_extras:
                extras.extend(re.findall(r"`([^`]+)`", parte_extra))
            esperado_extras = EXTRAS_BASE.get(intencao, ())
            if tuple(extras) != esperado_extras:
                raise AssertionError(
                    f"extras divergentes para `{intencao}`: "
                    f"esperado {esperado_extras}, obtido {tuple(extras)}"
                )
            grupos[intencao] = {"skills": tuple(alvos), "extras": tuple(extras)}
    if tuple(ordem) != tuple(INTENCOES):
        raise AssertionError(f"ordem/intencoes da tabela divergem: {tuple(ordem)}")
    if set(grupos) != set(INTENCOES):
        raise AssertionError(f"intencoes ausentes da tabela: {set(INTENCOES) - set(grupos)}")
    return grupos


def rota(*args: str, intencao: str = "construir") -> dict:
    parser = engstack.build_parser()
    parsed = parser.parse_args(["route", "--intencao", intencao, *args, "--json"])
    return engstack.build_route(
        parsed.intencao,
        parsed.risco,
        parsed.perfil,
        modo=parsed.modo,
        impactos=parsed.impacto,
        assuntos=parsed.assunto,
    )


def rota_cli(*args: str, intencao: str = "construir") -> dict:
    return json.loads(subprocess.check_output(
        [sys.executable, str(ROOT / "engstack.py"), "route", "--intencao", intencao, *args, "--json"],
        timeout=10,
    ))


class RoteamentoProporcional(unittest.TestCase):
    def test_reuso_e_proposta_acompanham_a_rota_efetiva(self):
        for intencao in INTENCOES:
            with self.subTest(intencao=intencao):
                guia = rota(intencao=intencao)["uso_de_skills"]
                for trecho in ("skill", "melhor", "complexa", "recorrente", "proponha PR"):
                    self.assertIn(trecho, guia)
                for modo in ("rapido", "livre"):
                    self.assertNotIn("uso_de_skills", rota("--modo", modo, intencao=intencao))

        args = ["--modo", "rapido", "--impacto", "dados-duraveis"]
        casa = rota_cli(*args, "--entrada")
        self.assertIn(casa["skills_caminhos"][0], casa["entrada"])
        texto = subprocess.check_output(
            [sys.executable, str(ROOT / "engstack.py"), "route", "--intencao", "construir", *args],
            text=True, encoding="utf-8", timeout=10,
        )
        self.assertIn(casa["uso_de_skills"], texto)

    def test_decisao_antes_de_construir_arquitetura(self):
        for intencao in ("construir", "criar", "planejar"):
            with self.subTest(intencao=intencao):
                args = [] if intencao == "planejar" else ["--assunto", "arquitetura"]
                dados = rota_cli(*args, "--entrada", intencao=intencao)
                self.assertEqual(dados["skills"][0], "planejar")
                self.assertEqual(dados["skills"].count("planejar"), 1)
                self.assertIn("skills/planejar/SKILL.md", dados["entrada"])
                self.assertTrue(any("alternativas" in p and "contraprova" in p
                                    for p in dados["provas_minimas"]))
                self.assertTrue(set(rota(intencao=intencao)["skills"]) <= set(dados["skills"]))

        for modo in ("rapido", "livre"):
            self.assertNotIn("planejar", rota("--modo", modo, "--assunto", "arquitetura")["skills"])
        self.assertNotIn("planejar", rota()["skills"])
        self.assertNotIn("planejar", rota("--assunto", "arquitetura", intencao="revisar")["skills"])
        alto = rota("--assunto", "arquitetura", "--modo", "rapido", "--risco", "alto")
        self.assertEqual(alto["skills"][0], "planejar")
        self.assertIn("orquestrar", alto["skills"])
        self.assertIn("seguranca", alto["skills"])

    def test_enxugar_preserva_prova_local_e_limita_medicao_do_fluxo(self):
        casa = rota_cli("--risco", "medio", intencao="enxugar")
        self.assertIn("skills/enxugar/SKILL.md", casa["skills_caminhos"])
        self.assertIn("revisao independente da mudanca material", casa["provas_minimas"])
        self.assertIn("contraprova de comportamento preservado", casa["provas_minimas"])
        fluxo = "ao otimizar o fluxo, custo por entrega aceita e qualidade por etapa"
        self.assertIn(fluxo, casa["provas_minimas"])
        rapido = rota("--modo", "rapido", intencao="enxugar")
        self.assertEqual(rapido["skills"], ["enxugar"])
        self.assertNotIn(fluxo, rapido["provas_minimas"])
        livre = rota("--modo", "livre", intencao="enxugar")
        self.assertFalse(livre["skills"])
        self.assertFalse(livre["provas_minimas"])

    def test_assunto_leva_direto_a_um_guia_que_existe(self):
        for assunto, guia in engstack._GUIA_POR_ASSUNTO.items():
            with self.subTest(assunto=assunto):
                self.assertTrue((ROOT / guia).is_file(), guia)
                self.assertEqual(rota("--assunto", assunto)["guias"], [guia])
        self.assertNotIn("guias", rota())
        dois = rota("--assunto", "3d", "--assunto", "texto", "--assunto", "3d", intencao="criar")
        self.assertEqual(dois["guias"], ["skills/criar/3d.md", "skills/criar/texto.md"])

    def test_auditar_abre_o_proprio_guia_nos_dois_modos(self):
        for modo in ("casa", "rapido"):
            self.assertEqual(rota("--modo", modo, "--risco", "baixo", intencao="auditar")["skills"][0], "auditar")
        self.assertEqual(rota(intencao="entregar")["contrato_entrega"], "perfis/entrega.md")
        self.assertEqual(rota("--risco", "alto", intencao="construir")["contrato_entrega"], "perfis/entrega.md")
        self.assertNotIn("contrato_entrega", rota("--risco", "medio", intencao="construir"))

    def test_memoria_ativa_diz_como_consultar(self):
        self.assertIn("memoria contexto", rota()["comando_memoria"])
        self.assertNotIn("comando_memoria", rota("--modo", "rapido"))
        texto = subprocess.check_output([sys.executable, str(ROOT / "engstack.py"), "route", "--intencao", "construir"],
                                        text=True, encoding="utf-8", timeout=10)
        self.assertIn("memoria contexto", texto)

    def test_comando_memoria_impresso_roda_de_outra_pasta(self):
        texto = subprocess.check_output([sys.executable, str(ROOT / "engstack.py"), "route", "--intencao", "construir"],
                                        text=True, encoding="utf-8", timeout=10)
        linha = next(l for l in texto.splitlines() if l.startswith("memoria ativa: sim"))
        comando = (linha.removeprefix("memoria ativa: sim (se o historico puder mudar a decisao: ")
                   .removesuffix(")").replace("<a tarefa em uma frase>", "teste"))
        self.assertFalse(comando.startswith("python "), comando)
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as pasta:
            subprocess.run(["git", "init", "-q", pasta], check=True)
            proc = subprocess.run(comando, shell=True, cwd=pasta, capture_output=True, text=True,
                                  encoding="utf-8", timeout=60)
        self.assertEqual(proc.returncode, 0, proc.stderr)

    def test_contrato_entrega_em_todo_alto_casa_e_entregar_em_rapido(self):
        for intencao in INTENCOES:
            with self.subTest(intencao=intencao):
                self.assertEqual(rota("--risco", "alto", intencao=intencao)["contrato_entrega"], "perfis/entrega.md")
        self.assertEqual(rota("--modo", "rapido", intencao="entregar")["contrato_entrega"], "perfis/entrega.md")
        self.assertNotIn("contrato_entrega", rota("--modo", "rapido", intencao="construir"))
        self.assertNotIn("contrato_entrega", rota("--risco", "medio", intencao="revisar"))
        self.assertNotIn("contrato_entrega", rota("--modo", "livre", intencao="entregar"))

    def test_provar_e_seguranca_linkam_o_contrato_de_entrega(self):
        self.assertTrue((ROOT / "perfis" / "entrega.md").is_file())
        for skill in ("provar", "seguranca"):
            with self.subTest(skill=skill):
                texto = (ROOT / "skills" / skill / "SKILL.md").read_text(encoding="utf-8")
                self.assertIn("(../../perfis/entrega.md)", texto)

    def test_entrada_traz_os_textos_e_falta_de_um_e_erro(self):
        import engstack
        cmd = [sys.executable, str(ROOT / "engstack.py"), "route", "--intencao", "criar", "--assunto", "tela", "--perfil", "web", "--entrada"]
        dados = json.loads(subprocess.check_output([*cmd, "--json"], text=True, encoding="utf-8", timeout=20))
        self.assertEqual({*dados["skills_caminhos"], *dados["guias"], "perfis/web.md"}, set(dados["entrada"]))
        for caminho, texto in dados["entrada"].items():
            self.assertEqual((ROOT / caminho).read_text(encoding="utf-8"), texto)
        texto = subprocess.check_output(cmd, text=True, encoding="utf-8", timeout=20)
        self.assertIn("===== perfis/web.md =====", texto)
        self.assertIn(f"textos a seguir: {texto.count(chr(10) + '===== ')}", texto)
        alto = json.loads(subprocess.check_output([*cmd, "--risco", "alto", "--json"], text=True, encoding="utf-8", timeout=20))
        self.assertIn("perfis/entrega.md", alto["entrada"])
        livre = subprocess.check_output([*cmd[:5], "--modo", "livre", "--entrada"], text=True, encoding="utf-8", timeout=20)
        self.assertNotIn("=====", livre)
        with self.assertRaises(OSError):
            engstack._textos_da_rota({"skills_caminhos": ["skills/nao-existe/SKILL.md"]})

    def test_cli_json_equivale_a_build_route(self):
        self.assertEqual(
            rota_cli("--modo", "rapido", "--impacto", "dados-duraveis", intencao="enxugar"),
            rota("--modo", "rapido", "--impacto", "dados-duraveis", intencao="enxugar"),
        )
    def test_risco_omitido_rapido_permanece_rapido_e_casa_preserva_padrao(self):
        rapido = rota("--modo", "rapido")
        self.assertEqual(rapido, rota("--modo", "rapido", "--risco", "baixo"))
        self.assertEqual(rapido["modo"], "rapido")
        self.assertEqual(rapido["risco"], "baixo")
        self.assertEqual(rapido["skills"], ["construir"])
        self.assertFalse(rapido["memoria_ativa"])
        self.assertFalse(rapido["orquestracao_ativa"])
        self.assertEqual(rapido["nivel_pesquisa"], 0)
        self.assertIn("prova funcional positiva e negativa", rapido["provas_minimas"])
        self.assertIn("check de seguranca sem falhas", rapido["provas_minimas"])
        casa = rota()
        self.assertEqual(casa, rota("--modo", "casa", "--risco", "medio"))
        self.assertEqual(casa["risco"], "medio")

    def test_rapido_entregar_baixo_nao_exige_recibo_ou_publicacao(self):
        rapido = rota("--modo", "rapido", "--risco", "baixo", intencao="entregar")
        self.assertEqual(rapido["modo"], "rapido")
        self.assertEqual(rapido["skills"], ["provar"])
        self.assertIn("check limpo (--staged ou repo)", rapido["provas_minimas"])
        self.assertIn("prova do resultado entregue (reusar a existente)", rapido["provas_minimas"])
        self.assertNotIn("proof verify aprovado", rapido["provas_minimas"])
        self.assertNotIn("publicacao sem force-push", rapido["provas_minimas"])
        casa = rota("--risco", "baixo", intencao="entregar")
        self.assertIn("testes reais e revisao independente/sandbox", casa["provas_minimas"])
        self.assertIn("publicacao sem force-push", casa["provas_minimas"])
        self.assertNotIn("proof verify aprovado", casa["provas_minimas"])

    def test_todas_intencoes_rapidas_tem_prova_de_efeito_sem_memoria(self):
        for intencao in INTENCOES:
            with self.subTest(intencao=intencao):
                data = rota("--modo", "rapido", intencao=intencao)
                self.assertEqual(data["modo"], "rapido")
                self.assertEqual(data["risco"], "baixo")
                self.assertFalse(data["memoria_ativa"])
                self.assertFalse(data["orquestracao_ativa"])
                self.assertIn("verdade operacional (PASSOU/FALHOU/NAO_MEDIDO)", data["provas_minimas"])
                self.assertGreaterEqual(len(data["provas_minimas"]), 2)
                self.assertNotIn("proof verify aprovado", data["provas_minimas"])
                self.assertNotIn("publicacao sem force-push", data["provas_minimas"])

    def test_risco_explicitamente_medio_alto_recomenda_casa(self):
        for risco in ("medio", "alto"):
            with self.subTest(risco=risco):
                data = rota("--modo", "rapido", "--risco", risco)
                self.assertEqual(data["modo"], "casa")
                self.assertEqual(data["modo_solicitado"], "rapido")
                self.assertEqual(data["risco_informado"], risco)
                self.assertEqual(data["risco"], risco)
                self.assertTrue(data["escalonamentos"])
                self.assertTrue(data["memoria_ativa"])
                self.assertIn("prova funcional positiva e negativa", data["provas_minimas"])
                self.assertTrue(any("revisao " in p for p in data["provas_minimas"]))

    def test_pisos_materiais_sempre_valem_mesmo_sem_risco(self):
        for impacto, esperado in (("incerteza", "medio"), ("dados-duraveis", "alto"),
                                  ("contrato-publico", "alto"), ("permissoes", "alto"),
                                  ("efeito-externo", "alto"), ("irreversivel", "alto")):
            for risco in (None, "baixo"):
                with self.subTest(impacto=impacto, risco=risco):
                    args = ["--modo", "rapido", "--impacto", impacto]
                    if risco is not None:
                        args.extend(["--risco", risco])
                    data = rota(*args)
                    self.assertEqual(data["modo"], "casa")
                    self.assertEqual(data["risco"], esperado)
                    self.assertEqual(data["risco_informado"], risco)
                    self.assertEqual(data["impactos"], [impacto])
                    self.assertTrue(data["escalonamentos"])

    def test_pisos_monotonicos_e_deduplicacao(self):
        data = rota("--modo", "rapido", "--impacto", "incerteza", "--impacto", "efeito-externo", "--impacto", "incerteza")
        self.assertEqual(data["risco"], "alto")
        self.assertEqual(data["impactos"], ["incerteza", "efeito-externo"])
        data = rota("--risco", "alto", "--impacto", "incerteza")
        self.assertEqual(data["risco"], "alto")
        self.assertEqual(data["escalonamentos"], [])

    def test_modo_livre_permanece_explicito_com_impactos(self):
        livre = rota("--modo", "livre")
        self.assertEqual(livre, rota("--modo", "livre", "--risco", "alto", "--impacto", "irreversivel"))
        self.assertEqual(livre["modo"], "livre")
        for field in ("metodo_ativo", "memoria_ativa", "orquestracao_ativa"):
            self.assertFalse(livre[field])
        self.assertEqual(livre["skills"], [])
        self.assertEqual(livre["provas_minimas"], [])

    def test_saida_textual_informa_escalonamento_e_efeito(self):
        texto = subprocess.check_output(
            [sys.executable, str(ROOT / "engstack.py"), "route", "--intencao", "entregar",
             "--modo", "rapido", "--impacto", "efeito-externo"], text=True, timeout=5,
        )
        for trecho in ("modo: casa", "risco: alto", "escalonamento:", "efeito-externo"):
            self.assertIn(trecho, texto)

    def test_impacto_desconhecido_recusado(self):
        proc = subprocess.run(
            [sys.executable, str(ROOT / "engstack.py"), "route", "--intencao", "construir", "--impacto", "inventado"],
            capture_output=True, text=True, timeout=10,
        )
        self.assertEqual(proc.returncode, 2)
        self.assertFalse(proc.stdout)

    def test_intencao_e_assunto_memoria_sem_guia_errado(self):
        casa = rota(intencao="memoria")
        self.assertEqual(casa["skills"], ["memoria"])
        self.assertEqual(casa["skills_caminhos"], ["skills/memoria/SKILL.md"])
        self.assertNotIn("guias", casa)
        self.assertEqual(rota("--modo", "rapido", intencao="memoria")["skills"], ["memoria"])
        com_assunto = rota("--assunto", "memoria", intencao="memoria")
        self.assertEqual(com_assunto["skills"], ["memoria"])
        self.assertEqual(com_assunto["guias"], ["skills/memoria/SKILL.md"])
        self.assertEqual(rota_cli(intencao="memoria")["skills"], ["memoria"])

    def test_tabela_enxuta_e_orcamento_de_agentes_e_skills(self):
        texto = (ROOT / "AGENTS.md").read_text(encoding="utf-8")
        self.assertLess(len(texto.splitlines()), 60)
        self.assertLessEqual(len(texto.encode("utf-8")), LIMITE_BYTES_AGENTS)
        tabela, linhas = _ler_tabela_de_rota(texto)
        self.assertEqual(len(linhas), 8, "tabela de roteamento deve ter 8 linhas de dados")
        self.assertLessEqual(len(tabela.encode("utf-8")), LIMITE_BYTES_TABELA)
        self.assertIn("dado novo = medio", tabela)
        self.assertIn("alterar/apagar dado existente = alto", tabela)
        grupos = _validar_tabela_roteamento(texto)
        self.assertEqual(tuple(grupos), INTENCOES)
        for intencao, grupo in grupos.items():
            with self.subTest(intencao=intencao):
                self.assertEqual(grupo["skills"], CAMINHOS_BASE[intencao])
                self.assertEqual(grupo["extras"], EXTRAS_BASE.get(intencao, ()))

        skills = sorted((ROOT / "skills").glob("*/SKILL.md"))
        self.assertEqual(len(skills), 12)
        self.assertLessEqual(sum(p.stat().st_size for p in skills), LIMITE_BYTES_SKILLS)
        for nome in INTENCOES:
            if nome == "entregar":
                continue
            self.assertTrue((ROOT / "skills" / nome / "SKILL.md").is_file(), nome)

    def test_dez_casos_fila20_tabela_e_roteador_concordam(self):
        self.assertEqual(len(CASOS_FILA_20), 10)
        grupos = _validar_tabela_roteamento((ROOT / "AGENTS.md").read_text(encoding="utf-8"))
        for caso in CASOS_FILA_20:
            with self.subTest(tarefa=caso["tarefa"]):
                for intencao in caso["intencoes"]:
                    grupo = grupos[intencao]
                    esperado_tabela = tuple(caso["caminhos"][intencao])
                    self.assertEqual(grupo["skills"], esperado_tabela)
                    dados = rota(*caso["args"], intencao=intencao)
                    esperado_rota = (*esperado_tabela, *caso.get("dinamicos", ()))
                    self.assertEqual(tuple(dados["skills_caminhos"]), esperado_rota)
                    self.assertEqual(dados.get("contrato_entrega"), caso.get("contrato"))
                    if "risco" in caso:
                        self.assertEqual(dados["risco"], caso["risco"])
                        self.assertEqual(dados["modo"], caso["modo"])
                    self.assertEqual(dados.get("guias", []), list(caso.get("guias", ())))
                    for guia in dados.get("guias", []):
                        self.assertTrue((ROOT / guia).is_file(), guia)

    def _texto_agents_valido(self) -> str:
        texto = (ROOT / "AGENTS.md").read_text(encoding="utf-8")
        _validar_tabela_roteamento(texto)
        return texto

    def test_validador_recusa_inversao_revisar_auditar(self):
        texto = self._texto_agents_valido()
        original = (
            "`skills/revisar/SKILL.md`, `skills/seguranca/SKILL.md`, `skills/provar/SKILL.md`; "
            "`skills/auditar/SKILL.md`, `skills/revisar/SKILL.md`, `skills/seguranca/SKILL.md`, "
            "`skills/pesquisar/SKILL.md`, `skills/provar/SKILL.md`"
        )
        invertido = (
            "`skills/auditar/SKILL.md`, `skills/revisar/SKILL.md`, `skills/seguranca/SKILL.md`, "
            "`skills/pesquisar/SKILL.md`, `skills/provar/SKILL.md`; "
            "`skills/revisar/SKILL.md`, `skills/seguranca/SKILL.md`, `skills/provar/SKILL.md`"
        )
        self.assertEqual(texto.count(original), 1)
        adulterado = texto.replace(original, invertido)
        with self.assertRaisesRegex(AssertionError, "revisar"):
            _validar_tabela_roteamento(adulterado)

    def test_validador_recusa_troca_de_apoio_seguranca_por_memoria(self):
        texto = self._texto_agents_valido()
        original = "`skills/construir/SKILL.md`, `skills/provar/SKILL.md`, `skills/seguranca/SKILL.md`"
        adulterado_linha = original.replace("`skills/seguranca/SKILL.md`", "`skills/memoria/SKILL.md`")
        self.assertEqual(texto.count(original), 1)
        adulterado = texto.replace(original, adulterado_linha)
        with self.assertRaisesRegex(AssertionError, "construir"):
            _validar_tabela_roteamento(adulterado)

    def test_validador_recusa_perfil_inexistente_na_tabela(self):
        texto = self._texto_agents_valido()
        original = (
            "| `entregar` / publicar | `skills/provar/SKILL.md`, `skills/seguranca/SKILL.md`, "
            "`skills/revisar/SKILL.md`; `perfis/entrega.md` |"
        )
        adulterado_linha = original.replace("`perfis/entrega.md`", "`perfis/entrega-inexistente.md`")
        self.assertEqual(texto.count(original), 1)
        adulterado = texto.replace(original, adulterado_linha)
        with self.assertRaisesRegex(AssertionError, "perfis/entrega-inexistente.md"):
            _validar_tabela_roteamento(adulterado)

    def test_risco_de_dado_separa_novo_de_existente(self):
        novo = rota("--modo", "rapido", "--impacto", "dado-novo")
        self.assertEqual(novo["risco"], "medio")
        self.assertEqual(novo["modo"], "casa")
        self.assertTrue(novo["escalonamentos"])
        self.assertIn("dado-novo", novo["impactos"])
        for nome in ("dado-existente", "alterar-dado", "apagar-dado", "dados-duraveis"):
            with self.subTest(impacto=nome):
                alto = rota("--modo", "rapido", "--impacto", nome)
                self.assertEqual(alto["risco"], "alto")
                self.assertEqual(alto["modo"], "casa")
                self.assertIn(nome, alto["impactos"])
        self.assertEqual(rota("--risco", "baixo", "--impacto", "dado-existente")["risco"], "alto")
