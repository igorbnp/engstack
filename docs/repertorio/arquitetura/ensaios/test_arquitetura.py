import unittest
from arquitetura import architecture_case, outbox_case, path_to

class Arquitetura(unittest.TestCase):
    def test_cliente_nao_revela_direcao_da_dependencia(self):
        self.assertEqual([architecture_case(v)["saida"] for v in ("limpa","direta","transitiva")], [12]*3)
    def test_transitiva_escapa_da_checagem_direta(self):
        self.assertEqual(architecture_case("transitiva"), {"saida":12,"checagem_direta_aprova":True,
                         "caminho_proibido":["regra","auxiliar","adaptador"]})
    def test_somente_invariantes_declarados(self):
        self.assertEqual(architecture_case("limpa")["caminho_proibido"], [])
        self.assertFalse(architecture_case("direta")["checagem_direta_aprova"])
    def test_ciclo_sem_conexao_com_o_alvo(self):
        self.assertEqual(path_to({"a":{"b"},"b":{"a"}}, "a", "c"), [])
    def test_corte_e_reabertura(self):
        self.assertEqual(outbox_case(False)["pedido_caixa_apos_corte"], [1,0])
        self.assertEqual(outbox_case(True)["pedido_caixa_apos_corte"], [0,0])
    def test_reenvio_nao_e_exactly_once(self):
        for together in (False, True):
            r = outbox_case(together)
            self.assertEqual(r["pedido_caixa_apos_retentativa"], [1,1])
            self.assertEqual(r["entregas_recebidas"], [1,1])
            self.assertEqual(r["efeitos_sem_com_dedup"], [2,1])
