"""Amostra autocontida: preserve contrato, não só o sucesso da suíte.

Não é ferramenta de produção. Três versões de um cálculo sintético, com
oráculo de resultados e erros fixados antes da comparação.
"""
from __future__ import annotations

import importlib.util
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest


def total_original(linhas):
    total = 0
    for quantidade, centavos in linhas:
        if type(quantidade) is not int or quantidade <= 0:
            raise ValueError("quantidade invalida")
        if type(centavos) is not int or centavos < 0:
            raise ValueError("preco invalido")
        total += quantidade * centavos
    return total


def _subtotal(linha):
    quantidade, centavos = linha
    if type(quantidade) is not int or quantidade <= 0:
        raise ValueError("quantidade invalida")
    if type(centavos) is not int or centavos < 0:
        raise ValueError("preco invalido")
    return quantidade * centavos


def total_refatorado(linhas):
    return sum(_subtotal(linha) for linha in linhas)


def total_mutante(linhas):
    # Mudança funcional deliberada: perde a multiplicidade.
    total = 0
    for linha in linhas:
        _subtotal(linha)
        total += linha[1]
    return total


def observar(funcao, linhas):
    copia = list(linhas)
    try:
        observado = ("OK", funcao(copia))
    except ValueError as erro:
        observado = ("ERRO", str(erro))
    return observado, copia == linhas


CASOS = [
    ("vazio", [], ("OK", 0)),
    ("unitario", [(1, 125)], ("OK", 125)),
    ("multiplicidade", [(2, 125), (1, 40)], ("OK", 290)),
    ("gratuito", [(4, 0)], ("OK", 0)),
    ("quantidade invalida", [(1, 20), (0, 30)], ("ERRO", "quantidade invalida")),
    ("preco invalido", [(1, -1)], ("ERRO", "preco invalido")),
    ("tipo invalido", [(True, 125)], ("ERRO", "quantidade invalida")),
]


class TestParidadeAutocontida(unittest.TestCase):
    def test_mesmo_oraculo_na_versao_original_e_na_refatorada(self):
        for nome, linhas, esperado in CASOS:
            for funcao in (total_original, total_refatorado):
                with self.subTest(caso=nome, versao=funcao.__name__):
                    self.assertEqual(observar(funcao, linhas), (esperado, True))

    def test_contraprova_detecta_mutante_que_passa_no_caso_unitario(self):
        self.assertEqual(observar(total_mutante, [(1, 125)]), (("OK", 125), True))
        divergencias = [nome for nome, linhas, esperado in CASOS
                        if observar(total_mutante, linhas) != (esperado, True)]
        self.assertEqual(divergencias, ["multiplicidade"])
        self.assertEqual(observar(total_mutante, [(2, 125), (1, 40)]),
                         (("OK", 165), True))


class TestEvidenciaNaoSobrescreve(unittest.TestCase):
    ENSAIO = Path(__file__).resolve().parents[1] / "evidencias" / "auditoria-refatoracao" / "ensaio.py"

    def test_criacao_exclusiva_preserva_sentinela(self):
        spec = importlib.util.spec_from_file_location("ensaio_paridade", self.ENSAIO)
        assert spec is not None and spec.loader is not None
        modulo = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(modulo)
        with TemporaryDirectory() as d:
            destino = Path(d) / "resultado.json"
            modulo.gravar_resultado(destino, {"rodada": 1})
            self.assertEqual(json.loads(destino.read_text()), {"rodada": 1})
            sentinela = destino.read_bytes()
            with self.assertRaises(FileExistsError):
                modulo.gravar_resultado(destino, {"rodada": 2})
            self.assertEqual(destino.read_bytes(), sentinela)

    def test_entrada_publica_recusa_saida_existente_antes_da_execucao(self):
        with TemporaryDirectory() as d:
            base = Path(d)
            destino = base / "resultado.json"
            sentinela = b"evidencia sintetica anterior"
            destino.write_bytes(sentinela)
            resultado = subprocess.run(
                [sys.executable, "-B", str(self.ENSAIO), "--caderno", str(base / "ausente"),
                 "--saida", str(destino)],
                capture_output=True, text=True, timeout=6,
            )
            self.assertEqual(resultado.returncode, 2)
            self.assertIn("arquivo de saída já existe", resultado.stderr)
            self.assertEqual(destino.read_bytes(), sentinela)


if __name__ == "__main__":
    unittest.main()
