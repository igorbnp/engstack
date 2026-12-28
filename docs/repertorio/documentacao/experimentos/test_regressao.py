"""Contraprova da mudança da expectativa documental, em uma cópia descartável."""
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


class ResultadoDocumentadoTest(unittest.TestCase):
    def test_guia_com_expectativa_errada_reprova(self):
        origem = Path(__file__).resolve().parent
        with tempfile.TemporaryDirectory() as tmp:
            copia = Path(tmp)
            for nome in ("provar.py", "leitura.py", "guia-antigo.md", "guia-atual.md",
                         "ref.md", "entrada.json"):
                shutil.copyfile(origem / nome, copia / nome)

            def provar():
                return subprocess.run([sys.executable, "-B", "provar.py"],
                                      cwd=copia, capture_output=True, text=True,
                                      timeout=10, check=False)

            original = provar()
            self.assertEqual(original.returncode, 0, original.stderr)
            self.assertTrue(json.loads(original.stdout)["guias"]["atual"]["efeito_correto"])
            guia = copia / "guia-atual.md"
            texto = guia.read_text(encoding="utf-8")
            frase = "O resultado esperado é `Recife`."
            self.assertEqual(texto.count(frase), 1)
            guia.write_text(texto.replace(frase, "O resultado esperado é `Fortaleza`."),
                            encoding="utf-8")
            mutante = provar()
            self.assertNotEqual(mutante.returncode, 0)
            self.assertIn("'efeito_correto': False", mutante.stderr)
            self.assertEqual(mutante.stdout, "")


if __name__ == "__main__":
    unittest.main()
