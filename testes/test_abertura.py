"""Contadores sintéticos da primeira requisição, sem mensagens nem credenciais."""
from decimal import Decimal
import unittest

from ferramentas.qualidade.abertura import medir


class TestAbertura(unittest.TestCase):
    def test_duas_convencoes_mesma_fatura(self):
        incluso = medir(15000, 12000, 0, "total", ("10", "1", None))
        adicional = medir(3000, 12000, 0, "nova", ("10", "1", None))
        self.assertEqual(incluso, adicional)
        self.assertEqual(incluso, (15000, 3000, Decimal("0.042")))
        menor = medir(8000, 0, 0, "total", ("10", None, None))
        self.assertLess(menor.total, incluso.total)
        self.assertGreater(menor.custo, incluso.custo)

    def test_gravacao_e_falta_de_preco(self):
        self.assertEqual(medir(3000, 9000, 3000, "nova", ("10", "1", "12")).custo,
                         Decimal("0.075"))
        self.assertIsNone(medir(3000, 9000, 3000, "nova", ("10", "1", None)).custo)
        self.assertIsNone(medir(15000, 0, 0, "total").custo)

    def test_nao_inventa_contadores(self):
        for caso in [(3000, 4000, 0, "total"), (0, -1, 0, "nova"),
                     (100, None, 0, "nova"), (3, False, 0, "total"), (0, 0, 0, "?")]:
            with self.subTest(caso=caso), self.assertRaises(ValueError):
                medir(*caso)
        for preco in ("NaN", "Infinity", "-1"):
            with self.assertRaises(ValueError):
                medir(10, 0, 0, "total", (preco, None, None))
