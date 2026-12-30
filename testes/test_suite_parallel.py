import copy
import json
import subprocess
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import mock

from testes import rodar_paralelo as runner


class TestSuiteParallel(unittest.TestCase):
    def test_plano_preserva_ids_dinamicos_e_exige_inventario_auditado(self):
        cases = [type("Case", (), {"__module__": m, "id": lambda t: type(t).__module__ + ".a"})()
                 for m in sorted(runner.CRITICOS | runner.OUTROS)]
        cases.append(type("Extra", (), {"__module__": "test_cli", "id": lambda t: "test_cli.b"})())
        plano = runner.plan(cases)
        self.assertEqual([set(mods) for mods, _ in plano], [runner.CRITICOS, runner.OUTROS])
        self.assertEqual(sorted(i for _, ids in plano for i in ids), sorted(c.id() for c in cases))
        for inv in (cases[:-2], cases + [cases[0]], cases + [type("N", (), {"__module__": "nao_auditado", "id": lambda t: "novo.x"})()]):
            with self.subTest(total=len(inv)), self.assertRaises(ValueError):
                runner.plan(inv)

    def test_recibo_exato_rejeita_cobertura_parcial_codigo_falso_e_ignorado_invalido(self):
        ids = ["test_cli.a", "test_cli.b"]
        base = dict(ids=ids, started=ids, run=2, skips=[[ids[1], "opcional"]],
                    expected=[], fail=0, error=0, unexpected=0)
        def proc(d, rc=0):
            return subprocess.CompletedProcess([], rc, runner.MARK + json.dumps(d), "")
        self.assertEqual(runner.check(ids, proc(base)), base)
        falhou = {**base, "fail": 1, "skips": []}
        self.assertEqual(runner.check(ids, proc(falhou, 1))["fail"], 1)
        for key, value in [("ids", ids[:1]), ("started", [ids[0], ids[0]]), ("run", True),
                           ("skips", [["teste-nao-executado", "opcional"]]), ("expected", None),
                           ("skips", [[ids[1], "a"], [ids[1], "b"]]), ("expected", [ids[1]]), ("expected", [ids[0], ids[0]]),
                           ("fail", -1), ("error", 1), ("unexpected", 1)]:
            with self.subTest(key=key), self.assertRaises(ValueError):
                d = copy.deepcopy(base)
                d[key] = value
                runner.check(ids, proc(d))
        for p in (proc(falhou, 0), proc(base, 1), subprocess.CompletedProcess([], 0, "", ""),
                  subprocess.CompletedProcess([], 0, runner.MARK + "{", ""),
                  subprocess.CompletedProcess([], 0, runner.MARK + json.dumps(base).replace('"run": 2', '"run": 999, "run": 2'), ""),
                  subprocess.CompletedProcess([], 0, proc(base).stdout + "\n" + proc(base).stdout, "")):
            with self.assertRaises(ValueError):
                runner.check(ids, p)

    def test_timeout_preserva_diagnostico_e_nao_aprova(self):
        with mock.patch.object(runner.subprocess, "run", side_effect=subprocess.TimeoutExpired([], 300, output=b"parcial", stderr=b"erro")) as executar:
            p = runner.launch(sorted(runner.CRITICOS))
        self.assertEqual(executar.call_args.kwargs["timeout"], 300)
        self.assertEqual(p.returncode, 2)
        self.assertIn("parcial", p.stdout)
        self.assertIn("erro", p.stderr)
        self.assertIn("300 s", p.stderr)
        with self.assertRaises(ValueError):
            runner.check(["qualquer.id"], p)

    def test_arquivo_novo_vazio_exige_nova_auditoria(self):
        with TemporaryDirectory() as tmp, mock.patch.object(runner, "ROOT", Path(tmp)):
            pasta = Path(tmp) / "testes"
            pasta.mkdir()
            for m in runner.CRITICOS | runner.OUTROS:
                (pasta / (m + ".py")).touch()
            cases = [type("Case", (), {"__module__": m, "id": lambda t: type(t).__module__ + ".a"})()
                     for m in sorted(runner.CRITICOS | runner.OUTROS)]
            self.assertEqual(len(runner.plan(cases)), 2)
            (pasta / "test_novo_vazio.py").touch()
            with self.assertRaises(ValueError):
                runner.plan(cases)
