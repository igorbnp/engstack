"""Regressões do falso-verde do oráculo. Nunca use sobre banco real."""
import contextlib
import io
import runpy
import shutil
import sqlite3
import unittest
from pathlib import Path
from unittest.mock import patch


class TesteControleRestauracao(unittest.TestCase):
    def _exigir_rejeicao(self, sql):
        original = shutil.copyfile
        alteradas = []
        script = Path(__file__).with_name("provar_dados.py")

        def copiar_mutando(src, dst, *args, **kwargs):
            resultado = original(src, dst, *args, **kwargs)
            if Path(dst).name == "principal.sqlite":
                # Intercepta apenas o controle SQLite recém-copiado pela fixture.
                alteradas.append(Path(dst).name)
                with contextlib.closing(sqlite3.connect(dst, isolation_level=None)) as c:
                    c.execute(sql)
                    self.assertEqual(c.execute("PRAGMA integrity_check").fetchone(), ("ok",))
            return resultado

        saida = io.StringIO()
        with patch.object(shutil, "copyfile", copiar_mutando), contextlib.redirect_stdout(saida):
            with self.assertRaisesRegex(RuntimeError, "^pares no restauro divergentes da testemunha exata$"):
                runpy.run_path(str(script), run_name="__main__")
        self.assertEqual(alteradas, ["principal.sqlite"])
        self.assertEqual(saida.getvalue(), "", "não pode emitir recibo de sucesso")

    def test_perda_do_checkpoint_inteiro(self):
        self._exigir_rejeicao("DELETE FROM obra")

    def test_mesma_contagem_outro_valor(self):
        self._exigir_rejeicao("UPDATE obra SET nome='omega' WHERE id=1")


if __name__ == "__main__":
    unittest.main(verbosity=2)
