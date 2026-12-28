"""Contraprovas didáticas, não certificação de nenhum produto.

Estado: https://docs.python.org/3.11/library/sqlite3.html
ZIP: https://docs.python.org/3.11/library/zipfile.html
Instante canônico: https://reproducible-builds.org/docs/source-date-epoch/
Cada oráculo recusa uma implementação fictícia defeituosa e aceita a
referência corrigida em temporário. Não prova concorrência simultânea real,
outros formatos, toolchains, sistemas ou durabilidade ante queda de energia.
"""
from contextlib import closing
import hashlib
import os
from pathlib import Path
import sqlite3
import struct
import subprocess
import sys
import tempfile
import time
import unittest
import zipfile


def _fixture_estado(path):
    with closing(sqlite3.connect(path)) as db, db:
        db.execute("CREATE TABLE estado (nota TEXT, posicao INTEGER)")
        db.execute("INSERT INTO estado VALUES (?, ?)", ("inicial", 3))
        db.execute("CREATE TABLE cache (conteudo BLOB)")
        db.execute("INSERT INTO cache VALUES (?)", (b"recuperavel",))


def _ler_estado(path):
    with closing(sqlite3.connect(path)) as db:
        return db.execute("SELECT nota, posicao FROM estado").fetchall()


class TestContratoEntrega(unittest.TestCase):
    def test_cache_e_vista_antiga_preservam_estado_autoritativo(self):
        with tempfile.TemporaryDirectory() as temp:
            for modo in ("apaga", "snapshot", "correto"):
                with self.subTest(modo=modo):
                    path = Path(temp) / (modo + ".sqlite3")
                    _fixture_estado(path)
                    vista_antiga = _ler_estado(path)[0]
                    with closing(sqlite3.connect(path)) as db, db:
                        db.execute("UPDATE estado SET nota = ?", ("nova nota",))
                    # Comando de outra sessão, emitido por uma vista anterior.
                    with closing(sqlite3.connect(path)) as db, db:
                        db.execute("DELETE FROM cache")
                        if modo == "apaga":
                            db.execute("DELETE FROM estado")
                        elif modo == "snapshot":
                            db.execute("UPDATE estado SET nota=?, posicao=?", (vista_antiga[0], 9))
                        else:
                            # A ação pede avançar a posição, não editar a nota.
                            db.execute("UPDATE estado SET posicao=?", (9,))

                    def conferir():
                        self.assertEqual(_ler_estado(path), [("nova nota", 9)])
                        with closing(sqlite3.connect(path)) as db:
                            self.assertEqual(db.execute("SELECT COUNT(*) FROM cache").fetchone(), (0,))

                    if modo == "correto":
                        conferir()
                        with closing(sqlite3.connect(path)) as db, db:
                            db.execute("INSERT INTO cache VALUES (?)", (b"recuperavel",))
                        self.assertEqual(_ler_estado(path), [("nova nota", 9)])
                        with closing(sqlite3.connect(path)) as db:
                            self.assertEqual(db.execute("SELECT conteudo FROM cache").fetchall(), [(b"recuperavel",)])
                    else:
                        with self.assertRaises(AssertionError):
                            conferir()

    def test_consulta_nao_confirma_posicao(self):
        with tempfile.TemporaryDirectory() as temp:
            for confirma_sem_acao in (True, False):
                path = Path(temp) / f"consulta-{confirma_sem_acao}.sqlite3"
                _fixture_estado(path)
                antes = _ler_estado(path)
                with closing(sqlite3.connect(path)) as db, db:
                    # A consulta/presença numa seleção não é uma confirmação.
                    db.execute("SELECT nota FROM estado").fetchall()
                    if confirma_sem_acao:
                        db.execute("UPDATE estado SET posicao=9")
                if confirma_sem_acao:
                    with self.assertRaises(AssertionError):
                        self.assertEqual(_ler_estado(path), antes)
                else:
                    self.assertEqual(_ler_estado(path), antes)
                    with closing(sqlite3.connect(path)) as db, db:
                        db.execute("UPDATE estado SET posicao=9")
                    self.assertEqual(_ler_estado(path), [("inicial", 9)])

    @unittest.skipUnless(hasattr(time, "tzset"), "matriz TZ deste exemplo só em POSIX")
    def test_zip_mesma_revisao_em_fusos_e_conteudo_correto(self):
        # Processos independentes, epoch fixo, diretórios limpos.
        writer = """
import sys, time, zipfile
time.tzset()
modo = sys.argv[1]
stamp = (time.localtime if modo == 'local' else time.gmtime)(1704067200)[:6]
with zipfile.ZipFile('saida.zip', 'x') as z:
    z.writestr(zipfile.ZipInfo('item.txt', stamp),
               b'errado' if modo == 'conteudo' else b'fixture')
"""
        with tempfile.TemporaryDirectory() as temp:
            for modo in ("local", "conteudo", "correto"):
                with self.subTest(modo=modo):
                    arquivos = []
                    for i, tz in enumerate(("UTC0", "UTC+3")):
                        pasta = Path(temp) / f"{modo}-{i}"
                        pasta.mkdir()
                        subprocess.run([sys.executable, "-c", writer, modo], cwd=pasta,
                                       env={**os.environ, "TZ": tz}, check=True, timeout=15)
                        arquivos.append(pasta / "saida.zip")

                    def conferir():
                        # Digest não substitui o inventário, CRC ou o conteúdo.
                        digests = [hashlib.sha256(p.read_bytes()).hexdigest() for p in arquivos]
                        self.assertEqual(*digests)
                        for p in arquivos:
                            with zipfile.ZipFile(p) as z:
                                self.assertIsNone(z.testzip())
                                self.assertEqual(z.namelist(), ["item.txt"])
                                self.assertEqual(z.read("item.txt"), b"fixture")
                            header = p.read_bytes()
                            self.assertEqual(header[:4], b"PK\x03\x04")
                            self.assertEqual(struct.unpack_from("<H", header, 8)[0], 0)

                    if modo == "correto":
                        conferir()
                    else:
                        with self.assertRaises(AssertionError):
                            conferir()


if __name__ == "__main__":
    unittest.main()
