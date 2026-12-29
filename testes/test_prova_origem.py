"""Receitas didáticas de contraprova, não verificadores de produtos gerais."""
import os
from pathlib import Path
import tempfile
import unittest


def _preview(origem, destino, modo):
    """Fixture: gerar prévia textual sem alterar o arquivo matriz."""
    if modo == "nome" and origem == destino:
        return "RECUSADO"
    if modo in {"canonical", "identidade"} and origem.resolve() == destino.resolve():
        return "RECUSADO"
    if modo == "identidade":
        try:
            if origem.samefile(destino):
                return "RECUSADO"
        except FileNotFoundError:
            # Neste cenário isolado, origem verificada e destino novo.
            if not origem.is_file():
                raise
    destino.write_bytes(origem.read_bytes().upper())
    return "ACEITO"


def _verifica_resumo(referencia, registros, resumo, modo):
    """Fixture: registros primários de duração inteira em milissegundos."""
    if set(resumo["requisitos"]) != set(resumo["por_caso"]):
        return "FALHOU"
    if resumo["total_ms"] != sum(resumo["por_caso"].values()):
        return "FALHOU"
    if modo == "agregados":
        # Falso positivo: dois agregados concordam entre si.
        return "PASSOU"
    if tuple(resumo["requisitos"]) != referencia:
        return "FALHOU"
    if registros is None:
        return "NAO_MEDIDO"
    por_caso = dict(registros)
    if len(por_caso) != len(registros):
        return "FALHOU"
    if set(por_caso) - set(referencia):
        return "FALHOU"
    if set(por_caso) != set(referencia):
        return "NAO_MEDIDO"
    if resumo["por_caso"] != por_caso or resumo["total_ms"] != sum(por_caso.values()):
        return "FALHOU"
    return "PASSOU"


class TestProvaOrigem(unittest.TestCase):
    def test_mesma_referencia_e_alias_lexico(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "pasta").mkdir()
            matriz = root / "matriz.txt"
            alias = root / "pasta" / ".." / "matriz.txt"
            self.assertNotEqual(matriz, alias)
            for modo, resultado, bytes_esperados in (
                ("nome", "ACEITO", b"ABC"),
                ("identidade", "RECUSADO", b"abc"),
            ):
                with self.subTest(modo=modo):
                    matriz.write_bytes(b"abc")
                    self.assertTrue(matriz.samefile(alias))
                    self.assertEqual(_preview(matriz, matriz, modo), "RECUSADO")
                    self.assertEqual(matriz.read_bytes(), b"abc")
                    self.assertEqual(_preview(matriz, alias, modo), resultado)
                    self.assertEqual(matriz.read_bytes(), bytes_esperados)
                    self.assertEqual(alias.read_bytes(), bytes_esperados)

    def test_nome_canonico_nao_detecta_hardlink(self):
        with tempfile.TemporaryDirectory() as tmp:
            matriz, link = Path(tmp) / "matriz", Path(tmp) / "vista"
            matriz.write_bytes(b"abc")
            try:
                os.link(matriz, link)
            except OSError as exc:
                self.skipTest(f"hardlink indisponível: {type(exc).__name__}")
            self.assertNotEqual(matriz.resolve(), link.resolve())
            self.assertTrue(matriz.samefile(link))
            self.assertEqual(_preview(matriz, link, "canonical"), "ACEITO")
            self.assertEqual(matriz.read_bytes(), b"ABC")
            matriz.write_bytes(b"abc")
            self.assertEqual(_preview(matriz, link, "identidade"), "RECUSADO")
            self.assertEqual(matriz.read_bytes(), b"abc")
            self.assertEqual(link.read_bytes(), b"abc")
            self.assertTrue(matriz.samefile(link))

    def test_referencias_distintas_mesmos_bytes_e_destino_novo(self):
        with tempfile.TemporaryDirectory() as tmp:
            matriz, destino = Path(tmp) / "matriz", Path(tmp) / "vista"
            matriz.write_bytes(b"abc")
            destino.write_bytes(b"abc")
            self.assertFalse(matriz.samefile(destino))
            # Igualdade de conteúdo não implica identidade.
            for existe in (True, False):
                with self.subTest(existe=existe):
                    if not existe:
                        destino.unlink()
                    self.assertEqual(_preview(matriz, destino, "identidade"), "ACEITO")
                    self.assertEqual(destino.read_bytes(), b"ABC")
                    self.assertEqual(matriz.read_bytes(), b"abc")


class TestProvaMedicao(unittest.TestCase):
    def setUp(self):
        # Referência congelada separadamente do resumo avaliado.
        self.referencia = ("ler", "formatar", "mostrar")
        self.registros = (("ler", 6), ("formatar", 13), ("mostrar", 9))
        self.resumo = {"requisitos": self.referencia,
                       "por_caso": {"ler": 6, "formatar": 13, "mostrar": 9},
                       "total_ms": 28}

    def test_resumo_falso_mas_consistente_e_correto(self):
        falso = {**self.resumo, "por_caso": {"ler": 6, "formatar": 2, "mostrar": 9},
                 "total_ms": 17}
        self.assertEqual(_verifica_resumo(self.referencia, self.registros, falso,
                                         "agregados"), "PASSOU")
        self.assertEqual(_verifica_resumo(self.referencia, self.registros, falso,
                                         "origem"), "FALHOU")
        self.assertEqual(_verifica_resumo(self.referencia, self.registros, self.resumo,
                                         "origem"), "PASSOU")

    def test_requisito_omitido_pelo_resumo_e_medicao_ausente(self):
        omitido = {"requisitos": self.referencia[:2],
                    "por_caso": {"ler": 6, "formatar": 13}, "total_ms": 19}
        self.assertEqual(_verifica_resumo(self.referencia, self.registros[:2], omitido,
                                         "agregados"), "PASSOU")
        self.assertEqual(_verifica_resumo(self.referencia, self.registros[:2], omitido,
                                         "origem"), "FALHOU")
        self.assertEqual(_verifica_resumo(self.referencia, self.registros[:2], self.resumo,
                                         "origem"), "NAO_MEDIDO")
        self.assertEqual(_verifica_resumo(self.referencia, None, self.resumo,
                                         "origem"), "NAO_MEDIDO")


if __name__ == "__main__":
    unittest.main()
