"""Prova de backup/restore local: SQLite stdlib e dados exclusivamente sinteticos."""
from contextlib import closing
from pathlib import Path
from tempfile import TemporaryDirectory
import sqlite3
import unittest


def abrir(path: Path, modo: str = "ro") -> sqlite3.Connection:
    return sqlite3.connect(path.as_uri() + "?mode=" + modo, uri=True, timeout=2.0)


def estado(path: Path) -> list[tuple]:
    with closing(abrir(path)) as db:
        if db.execute("PRAGMA quick_check").fetchone()[0] != "ok":
            raise sqlite3.DatabaseError("fixture invalida")
        if db.execute("PRAGMA foreign_key_check").fetchall():
            raise sqlite3.DatabaseError("fixture com referencias invalidas")
        return db.execute("SELECT id, descricao FROM eventos ORDER BY id").fetchall()


def copiar(src: Path, dst: Path) -> None:
    # Somente destinos novos; nunca um banco existente.
    if dst.exists():
        raise ValueError("destino da fixture ja existe")
    with closing(abrir(src)) as leitura, closing(abrir(dst, "rwc")) as gravacao:
        leitura.backup(gravacao)


class TestOperacao(unittest.TestCase):
    def test_backup_online_wal_restore_novo_e_fonte_preservada(self) -> None:
        with TemporaryDirectory(prefix="engstack_ops_") as tmp:
            raiz = Path(tmp)
            origem = raiz / "origem.sqlite3"
            backup = raiz / "backup.sqlite3"
            recuperado = raiz / "recuperado.sqlite3"
            with closing(abrir(origem, "rwc")) as escritor:
                self.assertEqual(escritor.execute("PRAGMA journal_mode=WAL").fetchone()[0], "wal")
                escritor.execute("CREATE TABLE eventos(id INTEGER PRIMARY KEY, descricao TEXT NOT NULL)")
                escritor.execute("INSERT INTO eventos VALUES(1, 'evento inicial')")
                escritor.commit()
                # Uma leitura antiga impede que o WAL confirmado seja descartado.
                with closing(abrir(origem)) as leitor_antigo:
                    leitor_antigo.execute("BEGIN")
                    self.assertEqual(leitor_antigo.execute("SELECT COUNT(*) FROM eventos").fetchone()[0], 1)
                    escritor.execute("INSERT INTO eventos VALUES(2, 'evento confirmado')")
                    escritor.commit()
                    wal = Path(str(origem) + "-wal")
                    self.assertGreater(wal.stat().st_size, 0)
                    copiar(origem, backup)
                    ponto = estado(backup)
                    self.assertEqual(ponto, [(1, "evento inicial"), (2, "evento confirmado")])
                    self.assertEqual(ponto, estado(origem))
                    leitor_antigo.rollback()
                escritor.execute("INSERT INTO eventos VALUES(3, 'evento posterior')")
                escritor.commit()

            antes = origem.read_bytes()
            guarda = backup.read_bytes()
            atual = estado(origem)
            self.assertEqual(len(atual), 3)
            copiar(backup, recuperado)
            self.assertEqual(estado(recuperado), ponto)
            self.assertEqual(len(atual) - len(ponto), 1)  # perda se voltasse ao snapshot antigo
            with self.assertRaises(ValueError):
                copiar(backup, origem)  # contraprova: nao sobrescreve fonte ativa
            truncado = raiz / "truncado.sqlite3"
            truncado.write_bytes(guarda[:80])
            with self.assertRaises(sqlite3.DatabaseError):
                estado(truncado)
            self.assertEqual(estado(origem), atual)
            self.assertEqual(origem.read_bytes(), antes)
            self.assertEqual(backup.read_bytes(), guarda)


if __name__ == "__main__":
    unittest.main()
