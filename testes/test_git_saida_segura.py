"""Regressoes de saida UTF-8 e uso seguro do Git nos modulos da casa."""
from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from ferramentas.memoria import cli as memoria_cli
from ferramentas.qualidade import auditoria, errata
from ferramentas.seguranca import staged_audit

ROOT = Path(__file__).resolve().parents[1]


class SaidaUtf8Test(unittest.TestCase):
    def test_audit_skill_json_sai_inteiro_sem_pythonutf8(self):
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / "SKILL.md").write_text("Nunca abra o .env", encoding="utf-8")
            env = {**os.environ, "PYTHONIOENCODING": "cp1252", "PYTHONUTF8": "0"}
            proc = subprocess.run(
                [sys.executable, "-B", str(ROOT / "engstack.py"), "audit-skill", tmp, "--json"],
                capture_output=True, text=True, encoding="utf-8", env=env,
            )
            self.assertEqual(proc.returncode, 2, proc.stderr)
            self.assertNotIn("Traceback", proc.stderr)
            self.assertEqual(len(json.loads(proc.stdout)["achados"]), 1)


class GitSeguroTest(unittest.TestCase):
    def test_modulos_usam_caminho_git_sanitizado(self):
        chamadas: list[str] = []
        original = staged_audit.caminho_git

        def espiao() -> str:
            chamadas.append("git")
            return original()

        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
            raiz = Path(tmp)
            subprocess.run([original(), "-C", str(raiz), "init", "-q"], check=True)
            with mock.patch.object(staged_audit, "caminho_git", espiao):
                auditoria._git(raiz, "rev-parse", "--is-inside-work-tree")
                auditoria._git(raiz, "rev-parse", "--is-inside-work-tree")
                errata._git(raiz, "rev-parse", "--is-inside-work-tree")
                memoria_cli._nome_git(raiz)
        self.assertGreaterEqual(len(chamadas), 3)


if __name__ == "__main__":
    unittest.main()
