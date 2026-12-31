"""O validador qualifica o relatório, não o produto, o gosto ou o uso."""
import unittest

from ferramentas.qualidade.ui_audit import auditar_ui


def relatorio():
    return {"not_proven": [], "viewports": [{"nome": "estreito", "estados": ["erro"],
            "controles_declarados": ["salvar"], "controles_acionados": ["salvar"]}],
            "pares_contraste": [{"id": "texto", "fg": "#111", "bg": "#fff"}]}


def direcao(i, comp, acao, cor):
    return {"id": i, "composicao": comp, "acao_principal": acao, "paleta": {"cor": cor}}


class DirecoesTest(unittest.TestCase):
    def test_recolorir_nao_constitui_outra_direcao(self):
        r=relatorio()
        r["direcoes"]=[direcao("A","Fila única","Editar em diálogo","#f30"),
                       direcao("B","  FILA ÚNICA ","Editar   em diálogo","#528")]
        self.assertIn("direcao_repetida", [a["tipo"] for a in auditar_ui(r)["achados"]])

    def test_conceitos_distintos_podem_ter_mesma_paleta(self):
        r=relatorio()
        r["direcoes"]=[direcao("A","Fila","Abrir edição","#f30"),
                       direcao("B","Caderno e margem","Marcar na margem","#f30")]
        self.assertEqual(auditar_ui(r)["veredito"],"DECLARADO_CONSISTENTE")

    def test_nao_herda_atestado_do_autor(self):
        r=relatorio()
        r["escopo"]={"execucao_ui":"PASSOU","pixels":"PASSOU","aprovacao_estetica":"PASSOU"}
        saida=auditar_ui(r)
        self.assertEqual(saida["veredito"],"DECLARADO_CONSISTENTE")  # coerência, não a jornada
        self.assertEqual(saida["escopo"],{"objeto":"relatorio_declarado","execucao_ui":"NAO_MEDIDO","pixels":"NAO_MEDIDO","aprovacao_estetica":"NAO_MEDIDO"})
        self.assertEqual(auditar_ui("aprovado")["escopo"],saida["escopo"])

    def test_campos_opcionais_nao_bloqueiam_ajuste_pequeno_mas_comparacao_vazia_sim(self):
        self.assertEqual(auditar_ui(relatorio())["veredito"],"DECLARADO_CONSISTENTE")
        for d in (None, [], [{"id":"A"}], [{"id":"A","composicao":{},"acao_principal":"agir"},3],
                  [direcao("A","lista","abrir","#000"),direcao("a","foco","marcar","#fff")]):
            with self.subTest(d=d):
                self.assertEqual(auditar_ui({**relatorio(),"direcoes":d})["veredito"],"RECUSADO")

    def test_lista_de_controles_nao_e_contagem_de_letras_nem_objetos(self):
        for field in ("controles_declarados","controles_acionados"):
            for val in ("salvar", 123, None, [{}], [["salvar"]], ["  "], ["salvar","salvar"]):
                with self.subTest(field=field,val=val):
                    r=relatorio();r["viewports"][0][field]=val
                    res=auditar_ui(r)
                    self.assertEqual(res["veredito"],"RECUSADO")
                    self.assertTrue(any(a["tipo"]=="inventario_invalido" for a in res["achados"]))
        r=relatorio();r["viewports"][0].update(controles_declarados="SALVAR",controles_acionados="SALVAR")
        self.assertEqual(auditar_ui(r)["veredito"],"RECUSADO")

    def test_viewports_distintos_nao_podem_se_sobrescrever(self):
        for nome in ("", "  ", 7, [], None):
            with self.subTest(nome=nome):
                r=relatorio();r["viewports"][0]["nome"]=nome
                self.assertEqual(auditar_ui(r)["veredito"],"RECUSADO")
        r=relatorio();r["viewports"].append({**r["viewports"][0],"nome":" estreito "})
        res=auditar_ui(r)
        self.assertTrue(any(a["tipo"]=="viewport_duplicado" for a in res["achados"]))
        self.assertEqual(list(res["cobertura"]),["estreito"])
        r=relatorio();r["viewports"].append({**r["viewports"][0],"nome":"largo"})
        self.assertEqual(auditar_ui(r)["veredito"],"DECLARADO_CONSISTENTE")

    def test_lista_de_estados_nao_aceita_objetos_nem_duplicacao(self):
        for val in ("erro",["  "],[{}],["erro","erro"]):
            with self.subTest(val=val):
                r=relatorio();r["viewports"][0]["estados"]=val
                self.assertEqual(auditar_ui(r)["veredito"],"RECUSADO")

    def test_campos_de_paleta_e_direcao_sao_alegacoes_independentes(self):
        r = relatorio()
        r["direcoes"] = [direcao("A", "Fila", "Abrir", "#f30"),
                          direcao("B", "Sessão", "Focar", "#f30")]
        self.assertEqual(auditar_ui(r)["veredito"], "DECLARADO_CONSISTENTE")
        # Repetir os conceitos em "alternativas" afirma também que as paletas
        # são diferentes. Direções distintas não anulam o contrato cromático.
        r["alternativas"] = r["direcoes"]
        self.assertEqual([a["tipo"] for a in auditar_ui(r)["achados"]], ["clone_cromatico"])
        r["alternativas"] = [{"id": "Tema A", "paleta": {"cor": "#000"}},
                               {"id": "Tema B", "paleta": {"cor": "#fff"}}]
        self.assertEqual(auditar_ui(r)["veredito"], "DECLARADO_CONSISTENTE")
        r["direcoes"][1].update(composicao="Fila", acao_principal="Abrir")
        self.assertEqual([a["tipo"] for a in auditar_ui(r)["achados"]], ["direcao_repetida"])

    def test_cor_que_nao_e_texto_e_paletas_sem_nome_comum_nao_passam_caladas(self):
        r = relatorio()
        r["pares_contraste"][0]["fg"] = [0, 0, 0]
        self.assertIn("cor_invalida", [a["tipo"] for a in auditar_ui(r)["achados"]])
        r = relatorio()
        r["alternativas"] = [{"id": "A", "paleta": {"fundo": "#fff"}}, {"id": "B", "paleta": {"background": "#fff"}}]
        self.assertEqual(["paletas_nao_comparaveis"], [a["tipo"] for a in auditar_ui(r)["achados"]])

    def test_rotulos_invisiveis_nao_contam_e_rotulos_unicode_legitimos_passam(self):
        for invisivel in ("\u200b", "\u2060", "\u034f"):
            with self.subTest(invisivel=ascii(invisivel)):
                r = relatorio()
                r["viewports"][0]["nome"] = invisivel
                self.assertEqual(auditar_ui(r)["veredito"], "RECUSADO")
                r = relatorio()
                r["viewports"][0].update(controles_declarados=[invisivel], controles_acionados=[invisivel])
                self.assertEqual(auditar_ui(r)["veredito"], "RECUSADO")
                r = relatorio()
                r["viewports"][0]["estados"] = [invisivel]
                self.assertEqual(auditar_ui(r)["veredito"], "RECUSADO")
                r = relatorio()
                r["not_proven"] = [invisivel]
                self.assertEqual(auditar_ui(r)["veredito"], "RECUSADO")
                r = relatorio()
                r["direcoes"] = [direcao("A", invisivel, "Abrir", "#f30"),
                                  direcao("B", "Sessão", "Focar", "#f30")]
                self.assertEqual(auditar_ui(r)["veredito"], "RECUSADO")
        r = relatorio()
        r["viewports"][0].update(nome="Δ", controles_declarados=["ação", "Ação", "✓"],
                                 controles_acionados=["ação", "Ação", "✓"])
        self.assertEqual(auditar_ui(r)["veredito"], "DECLARADO_CONSISTENTE")
