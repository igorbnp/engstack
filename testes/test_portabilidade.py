"""Descoberta de caminhos não é execução de navegador."""
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from ferramentas.criacao.plataforma import estado


class Portabilidade(unittest.TestCase):
    def test_launcher_presente_nao_e_execucao(self):
        with tempfile.TemporaryDirectory() as temp:
            f = Path(temp) / "chromium"
            f.write_bytes(b"fixture que nao e um navegador")
            with patch.dict(os.environ, {}, clear=True), patch("shutil.which", return_value=None), \
                    patch("subprocess.Popen", side_effect=AssertionError("nao executar candidato")):
                rel = estado(chromium_bin=f)
            self.assertEqual(rel["descoberta_chromium"], "LOCALIZADO")
            self.assertEqual(rel["status"], "NAO_MEDIDO")
            self.assertEqual(Path(rel["chromium"]), f)

    def test_diretorio_no_glob_nao_e_caminho_de_launcher(self):
        with tempfile.TemporaryDirectory() as temp:
            base = Path(temp)
            falso = base / "chromium-999" / "chrome-linux" / "chrome"
            falso.mkdir(parents=True)
            with patch.dict(os.environ, {}, clear=True), patch("shutil.which", return_value=None):
                rel = estado(browsers_path=base)
            self.assertEqual(rel["descoberta_chromium"], "NAO_MEDIDO")
            self.assertEqual(rel["status"], "NAO_MEDIDO")
            self.assertIsNone(rel["chromium"])

    def test_glob_ignora_diretorio_e_retorna_arquivo_anterior(self):
        with tempfile.TemporaryDirectory() as temp:
            base = Path(temp)
            valido = base / "chromium-111" / "chrome-linux" / "chrome"
            valido.parent.mkdir(parents=True)
            valido.write_bytes(b"arquivo ficticio")
            (base / "chromium-999" / "chrome-linux" / "chrome").mkdir(parents=True)
            with patch.dict(os.environ, {}, clear=True), patch("shutil.which", return_value=None), \
                    patch("subprocess.Popen", side_effect=AssertionError("nao executar candidato")):
                rel = estado(browsers_path=base)
            self.assertEqual(Path(rel["chromium"]), valido)
            self.assertEqual(rel["descoberta_chromium"], "LOCALIZADO")
            self.assertEqual(rel["status"], "NAO_MEDIDO")

    def test_diretorio_explicito_e_path_nao_sao_arquivo(self):
        with tempfile.TemporaryDirectory() as temp:
            base = Path(temp)
            with patch.dict(os.environ, {"ENGSTACK_CHROMIUM_BIN": str(base)}, clear=True), \
                    patch("shutil.which", return_value=str(base)):
                rel = estado(chromium_bin=base)
            self.assertIsNone(rel["chromium"])
            self.assertEqual(rel["descoberta_chromium"], "NAO_MEDIDO")
            self.assertEqual(rel["status"], "NAO_MEDIDO")


if __name__ == "__main__":
    unittest.main()
