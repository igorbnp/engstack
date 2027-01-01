"""Uso documentado da Errata: relato humano, registro JSON e CLI em repo sintetico."""
from __future__ import annotations

import json
import os
import pathlib
import re
import subprocess
import sys
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
CLI = ROOT / "engstack.py"
GUIDE = (ROOT / "docs" / "provas" / "errata-concorrente.md").resolve()
LINK = re.compile(r"\]\((?!https?:|mailto:)([^)#\s]+)(?:#[^)\s]*)?\)")
ENV = {**os.environ, "PYTHONUTF8": "1", "PYTHONDONTWRITEBYTECODE": "1", "LC_ALL": "C"}


def _text(rel: str) -> str:
    return (ROOT / rel).read_text(encoding="utf-8")


def _link_targets(doc: pathlib.Path) -> set[pathlib.Path]:
    return {
        (doc.parent / alvo).resolve()
        for alvo in LINK.findall(doc.read_text(encoding="utf-8"))
    }


def _git(repo: pathlib.Path, *args: str) -> str:
    proc = subprocess.run(
        [
            "git", "-C", str(repo),
            "-c", "user.name=Teste", "-c", "user.email=teste@example.invalid",
            "-c", "commit.gpgsign=false", "-c", "core.autocrlf=false",
            *args,
        ],
        capture_output=True, text=True, encoding="utf-8", timeout=30, check=True,
    )
    return proc.stdout


class TestErrataUsoSintetico(unittest.TestCase):
    def test_documentos_ligam_relato_e_registro_json_ao_guia(self) -> None:
        for rel in ("skills/provar/SKILL.md", "templates/errata.md", "README.md"):
            self.assertIn(GUIDE, _link_targets(ROOT / rel), rel)
        provar = _text("skills/provar/SKILL.md")
        self.assertIn("errata.json", provar)
        self.assertIn("--registro errata.json", provar)
        self.assertIn("--antes", provar)
        self.assertIn("--commit-correcao", provar)
        template = _text("templates/errata.md")
        self.assertIn("errata.json", template)
        self.assertIn("relato humano", template.casefold())
        self.assertIn("nao e aceito como `--registro`", template)
        guide = _text("docs/provas/errata-concorrente.md")
        self.assertNotIn("--commit-defeituoso 0123456", guide)
        self.assertIn("--antes", guide)
        self.assertIn("errata corrigir", guide)
        self.assertIn("--commit-correcao", guide)

    def test_template_nao_e_registro_e_fluxo_json_funciona(self) -> None:
        neg = subprocess.run(
            [sys.executable, "-B", str(CLI), "errata", "verificar",
             "--registro", "templates/errata.md", "--json"],
            cwd=ROOT, env=ENV, capture_output=True, text=True, encoding="utf-8", timeout=30,
        )
        self.assertEqual(neg.returncode, 1, neg.stderr)
        recusa = json.loads(neg.stdout)
        self.assertEqual(recusa["veredito"], "RECUSADO")
        self.assertIn("registro_invalido", {a["tipo"] for a in recusa["achados"]})

        with tempfile.TemporaryDirectory(prefix="engstack_errata_uso_") as tmp:
            repo = pathlib.Path(tmp) / "repo"
            repo.mkdir()
            _git(repo, "init", "-q")
            (repo / "codigo.py").write_text("VALOR = 1\n", encoding="utf-8")
            _git(repo, "add", "codigo.py")
            _git(repo, "commit", "-qm", "defeito")
            defeito = _git(repo, "rev-parse", "HEAD").strip()
            (repo / "codigo.py").write_text("VALOR = 2\n", encoding="utf-8")
            _git(repo, "commit", "-qam", "correcao")
            correcao = _git(repo, "rev-parse", "HEAD").strip()
            testes = repo / "testes"
            testes.mkdir()
            (testes / "test_repro.py").write_text(
                "import unittest\n\nimport codigo\n\n"
                "class TestRepro(unittest.TestCase):\n"
                "    def test_valor(self):\n"
                "        self.assertEqual(codigo.VALOR, 2)\n",
                encoding="utf-8",
            )

            def cli(*args: str) -> subprocess.CompletedProcess[str]:
                return subprocess.run(
                    [sys.executable, "-B", str(CLI), "errata", *args],
                    cwd=repo, env=ENV, capture_output=True, text=True,
                    encoding="utf-8", timeout=30,
                )

            reg = cli(
                "registrar", "--registro", "errata.json", "--id", "ERR-001",
                "--titulo", "Resumo da falha", "--commit-defeituoso", defeito,
                "--teste", "testes/test_repro.py", "--",
                sys.executable, "-m", "unittest", "testes.test_repro",
            )
            self.assertEqual(reg.returncode, 0, reg.stderr)
            dados = json.loads((repo / "errata.json").read_text(encoding="utf-8"))
            self.assertEqual((dados["versao"], len(dados["entradas"])), (1, 1))
            self.assertEqual(dados["entradas"][0]["id"], "ERR-001")
            self.assertEqual(
                dados["entradas"][0]["contraprova"]["teste_path"], "testes/test_repro.py"
            )

            ver = cli("verificar", "--registro", "errata.json", "--json")
            self.assertEqual(ver.returncode, 0, ver.stderr)
            self.assertEqual(json.loads(ver.stdout)["veredito"], "INTEGRO")

            executar = cli("executar", "--registro", "errata.json", "--id", "ERR-001", "--json")
            self.assertEqual(executar.returncode, 0, executar.stderr)
            self.assertEqual(json.loads(executar.stdout)["resultado"], "pass")

            antes = cli(
                "executar", "--registro", "errata.json", "--id", "ERR-001",
                "--antes", "--json",
            )
            self.assertEqual(antes.returncode, 0, antes.stderr)
            resultado = json.loads(antes.stdout)
            self.assertEqual((resultado["antes"], resultado["resultado"]), ("fail", "pass"))

            corrigir = cli(
                "corrigir", "--registro", "errata.json", "--id", "ERR-001",
                "--commit-correcao", correcao, "--json",
            )
            self.assertEqual(corrigir.returncode, 0, corrigir.stderr)
            entry = json.loads(corrigir.stdout)
            self.assertEqual((entry["status"], entry["commit_correcao"]), ("corrigida", correcao))

            ver2 = cli("verificar", "--registro", "errata.json", "--json")
            self.assertEqual(ver2.returncode, 0, ver2.stderr)
            self.assertEqual(json.loads(ver2.stdout)["veredito"], "INTEGRO")
            self.assertEqual(_git(repo, "worktree", "list", "--porcelain").count("worktree "), 1)


if __name__ == "__main__":
    unittest.main()
