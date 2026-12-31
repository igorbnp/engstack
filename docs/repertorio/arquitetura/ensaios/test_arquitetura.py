import json
import sqlite3
import subprocess
import sys
import unittest
from pathlib import Path
from unittest import mock

import arquitetura
from arquitetura import architecture_case, graph, outbox_case, path_to

PASTA = Path(__file__).resolve().parent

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

    # p03-3 / p02-12: import de submodulo e from-import de modulo contam como aresta.
    def test_import_de_submodulo_conta_como_dependencia(self):
        self.assertEqual(graph({"regra": "import adaptador.sub", "adaptador": ""})["regra"], {"adaptador"})
    def test_from_submodulo_conta_como_dependencia(self):
        self.assertEqual(graph({"regra": "from adaptador.sub import f", "adaptador": ""})["regra"], {"adaptador"})
    def test_from_pacote_import_modulo_conta_como_dependencia(self):
        self.assertEqual(graph({"regra": "from pacote import adaptador", "adaptador": ""})["regra"], {"adaptador"})

    # p02-13: a conexao fecha mesmo com excecao que nao seja InterruptedError.
    def test_conexao_fechada_mesmo_com_erro_inesperado(self):
        abertas = []
        real = sqlite3.connect
        def registrar(*a, **k):
            con = real(*a, **k)
            abertas.append(con)
            return con
        with mock.patch.object(arquitetura.sqlite3, "connect", registrar), \
             mock.patch.object(arquitetura, "write_order", side_effect=RuntimeError("falha inesperada")):
            with self.assertRaises(RuntimeError):
                outbox_case(False)
        self.assertEqual(len(abertas), 1)
        with self.assertRaises(sqlite3.ProgrammingError):
            abertas[0].execute("select 1")

    # p02-14: saida impressa em LF e igual a fixture depois de parseada.
    def test_saida_impressa_usa_lf_e_bate_com_fixture(self):
        proc = subprocess.run([sys.executable, "-X", "utf8", "-B", str(PASTA / "arquitetura.py")],
                              capture_output=True, check=True)
        self.assertNotIn(b"\r", proc.stdout)
        self.assertEqual(json.loads(proc.stdout),
                         json.loads((PASTA / "resultado.json").read_text(encoding="utf-8")))
