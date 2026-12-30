"""Ensaio de fidelidade de um único campo JSON que promete int64 exato."""
import json
import re
import sys
import unittest

MINIMO, MAXIMO = -(2 ** 63), 2 ** 63 - 1
# Expectativas fixadas antes da execução, inclusive arredondamentos do mutante binary64.
PERDAS = {
    -(2 ** 63) + 1: -(2 ** 63),
    -(2 ** 53) - 1: -(2 ** 53),
    2 ** 53 + 1: 2 ** 53,
    2 ** 63 - 1: 2 ** 63,
}
VETORES = (MINIMO, MINIMO + 1, -(2 ** 53) - 2, -(2 ** 53) - 1,
           -(2 ** 53), -(2 ** 53) + 1, -1, 0, 1, 2 ** 53 - 1,
           2 ** 53, 2 ** 53 + 1, 2 ** 53 + 2, MAXIMO - 1, MAXIMO)
PERDAS[MAXIMO - 1] = 2 ** 63


def emitir(valor):
    if type(valor) is not int or not MINIMO <= valor <= MAXIMO:
        raise ValueError("int64 obrigatório")
    return json.dumps(str(valor)).encode("ascii")


def ler(dados, **opcoes):
    texto = json.loads(dados, **opcoes)
    # Esta fixture escolheu decimal ASCII canônico; não é validação de JSON genérico.
    if type(texto) is not str or re.fullmatch(r"(?:0|-?[1-9][0-9]{0,18})", texto) is None:
        raise ValueError("decimal obrigatório")
    valor = int(texto)
    if not MINIMO <= valor <= MAXIMO:
        raise ValueError("fora de int64")
    return valor


def mutante(valor):
    # O produtor preserva o número no texto, o consumidor perde precisão no parser.
    dados = json.dumps(valor).encode("ascii")
    # Coerção propositalmente defeituosa: ser float integral não comprova fidelidade.
    return int(json.loads(dados, parse_int=float))


class TestInteirosJson(unittest.TestCase):
    defeituoso = False

    def test_transporte_exato(self):
        for valor in VETORES:
            with self.subTest(valor=valor):
                dados = emitir(valor)
                self.assertEqual(ler(dados), valor)
                lido = mutante(valor) if self.defeituoso else ler(dados, parse_int=float)
                self.assertEqual(lido, valor)

    def test_mutante_binary64_colide_mesmo_com_json_valido(self):
        self.assertEqual({n: mutante(n) for n in VETORES if mutante(n) != n}, PERDAS)
        self.assertEqual(mutante(2 ** 53), mutante(2 ** 53 + 1))

    def test_produtor_rejeita_tipo_e_faixa_incorretos(self):
        for valor in (MINIMO - 1, MAXIMO + 1, 2.0, 2.5, True, "2", None):
            with self.subTest(valor=valor):
                with self.assertRaises(ValueError):
                    emitir(valor)

    def test_consumidor_nao_coage_numero_ou_texto_invalido(self):
        for valor in (0, 1.0, True, None, [], "", "01", "-0", "+1", " 1",
                      "1e3", "1.0", "١", str(MINIMO - 1), str(MAXIMO + 1)):
            with self.subTest(valor=valor):
                with self.assertRaises(ValueError):
                    ler(json.dumps(valor).encode("ascii"), parse_int=float)


if __name__ == "__main__":
    if "--controle-defeituoso" in sys.argv:
        sys.argv.remove("--controle-defeituoso")
        TestInteirosJson.defeituoso = True
    unittest.main()
