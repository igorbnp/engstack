"""Rota real de Explorar e provas didaticas offline (sem benchmark de agentes)."""
from __future__ import annotations

import csv
import io
import json
import os
from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from contextlib import closing
from decimal import Decimal, InvalidOperation

ROOT = Path(__file__).resolve().parent.parent
CLI = ROOT / "engstack.py"
MODOS = ["olimpiada", "garimpo", "investigacao", "competicao"]


def rota(*args):
    return subprocess.run(
        [sys.executable, "-B", "-X", "utf8", str(CLI), "route", *args, "--json"],
        cwd=ROOT, capture_output=True, encoding="utf-8", text=True, timeout=10,
    )


class TestExplorarRota(unittest.TestCase):
    def test_quatro_modos_e_rota_nao_executa_todos_por_omissao(self):
        p = rota("--intencao", "explorar")
        self.assertEqual(p.returncode, 0, p.stderr)
        r = json.loads(p.stdout)
        self.assertEqual(r["exploracao"], {
            "modos_disponiveis": MODOS, "modos_selecionados": [], "selecao": "pendente",
        })
        self.assertEqual(r["nivel_pesquisa"], 2)
        self.assertTrue(r["orquestracao_ativa"])
        self.assertIn("explorar", r["skills"])
        self.assertIn("provar", r["skills"])
        self.assertIn("revisao independente", " ".join(r["provas_minimas"]))
        for caminho in r["skills_caminhos"]:
            self.assertTrue((ROOT / caminho).is_file())

    def test_selecao_individual_e_campanha_explicita(self):
        for modo in MODOS:
            with self.subTest(modo=modo):
                p = rota("--intencao", "explorar", "--exploracao", modo)
                self.assertEqual(p.returncode, 0, p.stderr)
                self.assertEqual(json.loads(p.stdout)["exploracao"]["modos_selecionados"], [modo])
        args = [arg for modo in MODOS + [MODOS[0]] for arg in ("--exploracao", modo)]
        p = rota("--intencao", "explorar", *args)
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertEqual(json.loads(p.stdout)["exploracao"]["modos_selecionados"], MODOS)

    def test_recusa_app_inexistente_e_argumento_em_outra_intencao(self):
        for args in (("--intencao", "explorar", "--exploracao", "app"),
                     ("--intencao", "explorar", "--exploracao", "inventar"),
                     ("--intencao", "enxugar", "--exploracao", "garimpo")):
            with self.subTest(args=args):
                p = rota(*args)
                self.assertEqual(p.returncode, 2)
                self.assertEqual(p.stdout, "")

    def test_modos_casa_rapido_livre_continuam_distintos(self):
        base = ("--intencao", "explorar", "--exploracao", "garimpo")
        r = json.loads(rota(*base, "--modo", "rapido").stdout)
        self.assertEqual((r["modo"], r["nivel_pesquisa"]), ("rapido", 1))
        self.assertEqual(r["skills"], ["explorar"])
        self.assertFalse(r["memoria_ativa"])
        self.assertFalse(r["orquestracao_ativa"])
        self.assertIn("sem promover sem revisao independente", " ".join(r["provas_minimas"]))
        escalado = json.loads(rota(*base, "--modo", "rapido", "--impacto", "dados-duraveis").stdout)
        self.assertEqual((escalado["modo"], escalado["risco"]), ("casa", "alto"))
        self.assertEqual(escalado["exploracao"]["modos_selecionados"], ["garimpo"])
        livre = json.loads(rota(*base, "--modo", "livre").stdout)
        self.assertEqual(livre["skills"], [])
        self.assertNotIn("exploracao", livre)
        self.assertFalse(livre["orquestracao_ativa"])

    def test_roteamento_preexistente_nao_ganha_uma_campanha(self):
        p = rota("--intencao", "pesquisar", "--risco", "baixo")
        self.assertEqual(p.returncode, 0, p.stderr)
        r = json.loads(p.stdout)
        self.assertEqual(r["skills"], ["pesquisar"])
        self.assertNotIn("exploracao", r)

    def test_referencias_da_skill_estao_presentes(self):
        base = ROOT / "skills" / "explorar"
        texto = (base / "SKILL.md").read_text(encoding="utf-8")
        for nome in MODOS + ["registro", "exemplos"]:
            self.assertIn(f"]({nome}.md)", texto)
            self.assertTrue((base / f"{nome}.md").is_file())


class TestExemplosExplorar(unittest.TestCase):
    def test_olimpiada_oraculo_exato_e_baseline_discriminante(self):
        # Oraculo calculado fora de ambas as implementacoes.
        casos = [(("0.1", "0.2"), Decimal("0.3")),
                 (("9007199254740992", "1"), Decimal("9007199254740993")),
                 (("0.01", "0.02", "0.07"), Decimal("0.10"))]
        def normalizar(numeros):
            return sum((Decimal(x) for x in numeros), Decimal(0))
        notas_base = 0
        for entrada, esperado in casos:
            with self.subTest(entrada=entrada):
                notas_base += Decimal(str(sum(float(x) for x in entrada))) == esperado
                self.assertEqual(normalizar(entrada), esperado)
        self.assertLess(notas_base, len(casos))
        with self.assertRaises(InvalidOperation):
            normalizar(("1", "invalido"))

    def test_garimpo_csv_preserva_cardinalidade_identidade_e_rejeita_aspas_incompletas(self):
        entrada = '001,"alfa,beta",0\n1,gama,\n002,delta,3\n'
        esperado = [["001", "alfa,beta", "0"], ["1", "gama", ""], ["002", "delta", "3"]]
        baseline = [linha.split(",") for linha in entrada.splitlines()]
        self.assertNotEqual(baseline, esperado)
        efetivo = list(csv.reader(io.StringIO(entrada, newline=""), strict=True))
        self.assertEqual(efetivo, esperado)
        self.assertEqual(len({linha[0] for linha in efetivo}), 3)
        self.assertNotEqual(efetivo[0][-1], efetivo[1][-1])  # confirmado zero x desconhecido
        with self.assertRaises(csv.Error):
            list(csv.reader(io.StringIO('001,"incompleto'), strict=True))

    def test_investigacao_commit_rollback_preserva_anterior_apos_excecao(self):
        # Fonte: https://docs.python.org/3.11/library/sqlite3.html
        with tempfile.TemporaryDirectory() as tmp:
            f = Path(tmp) / "exemplo.sqlite"
            with closing(sqlite3.connect(f)) as conn:
                conn.execute("CREATE TABLE nota(valor TEXT)")
                with conn:
                    conn.execute("INSERT INTO nota VALUES (?)", ("preservado",))
                with self.assertRaises(RuntimeError):
                    with conn:
                        conn.execute("INSERT INTO nota VALUES (?)", ("descartar",))
                        raise RuntimeError("falha sintetica")
            with closing(sqlite3.connect(f)) as conn:
                self.assertEqual(conn.execute("SELECT valor FROM nota").fetchall(), [("preservado",)])

    def test_competicao_duas_alternativas_passam_mesmo_contrato_sem_forcar_vencedor(self):
        # Contrato comum: falha ANTES da publicacao preserva valor confirmado;
        # sucesso e reabertura mostram novo valor. Nao prova falha fisica.
        with tempfile.TemporaryDirectory() as tmp:
            pasta = Path(tmp)
            json_path = pasta / "estado.json"
            json_path.write_text('"antigo"', encoding="utf-8")
            db_path = pasta / "estado.sqlite"
            with closing(sqlite3.connect(db_path)) as db, db:
                db.execute("CREATE TABLE estado (valor TEXT)")
                db.execute("INSERT INTO estado VALUES ('antigo')")

            def json_write(valor, falhar):
                temporario = pasta / "estado.tmp"
                try:
                    temporario.write_text(json.dumps(valor), encoding="utf-8")
                    if falhar:
                        raise RuntimeError("falha sintetica")
                    os.replace(temporario, json_path)
                finally:
                    temporario.unlink(missing_ok=True)

            def db_write(valor, falhar):
                with closing(sqlite3.connect(db_path)) as db, db:
                    db.execute("UPDATE estado SET valor=?", (valor,))
                    if falhar:
                        raise RuntimeError("falha sintetica")

            def db_read():
                with closing(sqlite3.connect(db_path)) as db:
                    return db.execute("SELECT valor FROM estado").fetchone()[0]

            for escrever, ler in (
                (json_write, lambda: json.loads(json_path.read_text(encoding="utf-8"))),
                (db_write, db_read),
            ):
                self.assertEqual(ler(), "antigo")
                with self.assertRaises(RuntimeError):
                    escrever("novo", True)
                self.assertEqual(ler(), "antigo")
                escrever("novo", False)
                self.assertEqual(ler(), "novo")
