"""Provas diretas da escolha de modo, pisos e proporcionalidade (sem laboratorio)."""
from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import engstack  # noqa: E402

INTENCOES = ("pesquisar", "planejar", "construir", "criar", "revisar", "auditar", "entregar", "enxugar", "otimizar-ia")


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
        self.assertIn("proof verify aprovado", casa["provas_minimas"])
        self.assertIn("publicacao sem force-push", casa["provas_minimas"])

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
