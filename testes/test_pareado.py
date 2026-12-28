import copy
import hashlib
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from ferramentas.qualidade.pareado import comparar, PASSOU, FALHOU, NAO_MEDIDO

FIX = Path(__file__).parent / "fixtures" / "pareado"


class PareadoTests(unittest.TestCase):
    def setUp(self):
        self.raw = (FIX / "plano.json").read_bytes()
        self.sha = hashlib.sha256(self.raw).hexdigest()
        self.plan = json.loads(self.raw)
        self.result = json.loads((FIX / "resultados.json").read_bytes())
        self.p = self.result["execucoes"]["p1"]

    def report(self):
        return comparar(self.raw, self.result)

    def pair(self):
        return self.report()["pares"]["p1"]

    def test_matched_milestones_timing_zero_delta_and_extra_separate(self):
        q = self.pair()
        self.assertEqual(q["tempos"]["smoke"]["delta_ms_B_menos_A"], 15000)
        self.assertEqual(q["tempos"]["handoff"]["delta_ms_B_menos_A"], 0)
        self.assertEqual(q["cauda_extra_ms_desde_handoff"], {"A": None, "B": 19000})
        self.assertEqual(q["qualidade_por_braco"]["B"]["estado"], PASSOU)
        self.assertEqual(q["ganho_causal"], NAO_MEDIDO)
        self.assertEqual(self.report()["eficacia_geral"], NAO_MEDIDO)

    def test_mismatched_endpoint_has_no_delta(self):
        self.result = json.loads((FIX / "resultados-marcos-divergentes.json").read_bytes())
        q = self.pair()
        self.assertEqual(q["tempos"]["smoke"]["ms_desde_inicio"], {"A": 55000, "B": None})
        self.assertEqual(q["tempos"]["handoff"]["ms_desde_inicio"], {"A": None, "B": 119000})
        for name in ("smoke", "handoff"):
            self.assertIsNone(q["tempos"][name]["delta_ms_B_menos_A"])
            self.assertEqual(q["tempos"][name]["estado_comparacao"], NAO_MEDIDO)

    def test_missing_cost_tokens_are_not_zero(self):
        for metric in ("custo", "tokens"):
            r = self.pair()["medidas"][metric]
            self.assertEqual(r["declarados"], {"A": None, "B": None})
            self.assertIsNone(r["delta_B_menos_A"])

    def test_measured_zero_and_same_units_endpoints(self):
        sha = self.sha
        self.p["A"]["tokens"] = {"valor": 0, "unidade": "tokens totais", "janela": "handoff", "evidencia_sha256": sha}
        self.p["B"]["tokens"] = {"valor": 120, "unidade": "tokens totais", "janela": "handoff", "evidencia_sha256": sha}
        self.assertEqual(self.pair()["medidas"]["tokens"]["delta_B_menos_A"], 120)
        self.p["B"]["tokens"]["unidade"] = "caracteres"
        self.assertIsNone(self.pair()["medidas"]["tokens"]["delta_B_menos_A"])
        self.p["B"]["tokens"]["unidade"] = "tokens totais"
        self.p["B"]["tokens"]["janela"] = "extra"
        self.assertIsNone(self.pair()["medidas"]["tokens"]["delta_B_menos_A"])

    def test_missing_pairs_not_excluded(self):
        self.plan["pares"].append({"id": "p2", "ordem": "BA"})
        self.raw = json.dumps(self.plan).encode("utf-8")
        self.result["plano_sha256"] = hashlib.sha256(self.raw).hexdigest()
        self.p["B"] = None
        r = self.report()
        self.assertEqual(r["pares_previstos"], 2)
        self.assertEqual(r["pares"]["p2"]["qualidade_por_braco"]["A"]["contagem"][NAO_MEDIDO], 2)
        self.assertIsNone(r["pares"]["p1"]["tempos"]["handoff"]["delta_ms_B_menos_A"])

    def test_conditions_mismatch_hidden_contamination_and_order(self):
        self.p["B"]["condicoes"]["ferramentas_sha256"] = self.sha
        self.p["B"]["guardas"]["contexto_frio"] = None
        self.p["B"]["guardas"]["oraculo_oculto"] = False
        self.p["ordem"] = "AB"
        q = self.pair()
        self.assertGreaterEqual(len(q["limites"]), 4)
        self.assertEqual(q["condicoes_comparaveis_declaradas"], NAO_MEDIDO)
        self.assertIsNone(q["tempos"]["smoke"]["delta_ms_B_menos_A"])

    def test_unconfirmed_or_missing_oracle_calibration_has_no_delta(self):
        guardas = self.p["B"]["guardas"]
        for value in (False, None):
            with self.subTest(value=value):
                guardas["oraculo_calibrado"] = value
                q = self.pair()
                self.assertIn("B: oraculo_calibrado não confirmado", q["limites"])
                self.assertEqual(q["condicoes_comparaveis_declaradas"], NAO_MEDIDO)
                self.assertIsNone(q["tempos"]["smoke"]["delta_ms_B_menos_A"])
                self.assertIsNone(q["tempos"]["handoff"]["delta_ms_B_menos_A"])
        del guardas["oraculo_calibrado"]
        self.assertEqual(self.pair()["qualidade_por_braco"]["B"]["estado"], PASSOU)
        self.assertIsNone(self.pair()["tempos"]["handoff"]["delta_ms_B_menos_A"])

    def test_budget_exceeded(self):
        self.p["B"]["marcos"]["extra"]["ms"] = 300001
        q = self.pair()
        self.assertIn("B: marco fora do orçamento", q["limites"])
        self.assertIsNone(q["tempos"]["handoff"]["delta_ms_B_menos_A"])

    def test_judge_must_not_be_executor_of_either_arm(self):
        self.p["B"]["julgamento"]["avaliador"] = self.p["A"]["executor"]
        q = self.pair()
        self.assertEqual(q["qualidade_por_braco"]["B"]["estado"], NAO_MEDIDO)
        self.assertIsNone(q["tempos"]["handoff"]["delta_ms_B_menos_A"])

    def test_stale_artifact_and_oracle(self):
        for field in ("artefato_pin", "oraculo_sha256"):
            with self.subTest(field=field):
                j = self.p["A"]["julgamento"]
                old = j[field]
                j[field] = self.sha
                self.assertEqual(self.pair()["qualidade_por_braco"]["A"]["estado"], NAO_MEDIDO)
                j[field] = old

    def test_critical_failed_never_hides_in_mean_or_timing(self):
        self.p["B"]["julgamento"]["casos"]["retornar"]["estado"] = FALHOU
        q = self.pair()
        self.assertEqual(q["qualidade_por_braco"]["B"]["estado"], FALHOU)
        self.assertEqual(q["qualidade_por_braco"]["B"]["falhas_criticas"], ["retornar"])
        self.assertIsNone(q["tempos"]["handoff"]["delta_ms_B_menos_A"])

    def test_missing_cases_or_judgment_do_not_pass(self):
        del self.p["B"]["julgamento"]["casos"]["ordenar"]
        q = self.pair()["qualidade_por_braco"]["B"]
        self.assertEqual(q["estado"], NAO_MEDIDO)
        self.assertEqual(q["contagem"], {PASSOU: 1, FALHOU: 0, NAO_MEDIDO: 1})
        self.p["B"]["julgamento"] = None
        self.assertEqual(self.pair()["qualidade_por_braco"]["B"]["contagem"][NAO_MEDIDO], 2)

    def test_declared_passing_case_needs_reference(self):
        self.p["B"]["julgamento"]["casos"]["retornar"]["evidencia_sha256"] = None
        with self.assertRaisesRegex(ValueError, "evidência"):
            self.pair()

    def test_judged_final_artifact_not_same_as_handoff_no_timing_delta(self):
        self.p["B"]["marcos"]["handoff"]["artefato_pin"] = self.sha
        q = self.pair()
        self.assertEqual(q["qualidade_por_braco"]["B"]["estado"], PASSOU)
        self.assertEqual(q["tempos"]["handoff"]["mesmo_pin_artefato"]["B"], NAO_MEDIDO)
        self.assertIsNone(q["tempos"]["handoff"]["delta_ms_B_menos_A"])

    def test_actual_plan_bytes_not_trusted_supplied_hash(self):
        self.raw += b" "
        with self.assertRaisesRegex(ValueError, "plano divergente"):
            self.pair()

    def test_changed_handoff_contract_not_comparable(self):
        self.p["B"]["marcos"]["handoff"]["contrato_sha256"] = self.sha
        self.assertIsNone(self.pair()["tempos"]["handoff"]["delta_ms_B_menos_A"])

    def test_clock_order_wrong_units_and_negative_number(self):
        for value in (-1, True, 1.5, "99"):
            with self.subTest(value=value):
                self.p["B"]["marcos"]["smoke"]["ms"] = value
                with self.assertRaises(ValueError):
                    self.pair()
        self.p["B"]["marcos"]["smoke"]["ms"] = 100001
        with self.assertRaisesRegex(ValueError, "ordem"):
            self.pair()

    def test_changed_plan_and_unknown_case_rejected(self):
        self.result["plano_sha256"] = "0" * 64
        with self.assertRaisesRegex(ValueError, "plano divergente"):
            self.pair()
        self.result["plano_sha256"] = self.sha
        self.p["B"]["julgamento"]["casos"]["nao-planejado"] = self.p["B"]["julgamento"]["casos"]["retornar"]
        with self.assertRaisesRegex(ValueError, "fora do plano"):
            self.pair()

    def test_h2_h3_archived_records_preserve_evidence_and_unknowns(self):
        for task, count, smoke, handoff, tail in (
            ("h2", 12, {"A": 46000, "B": 73000}, {"A": 191000, "B": 106000}, {"A": None, "B": 80000}),
            ("h3", 10, {"A": 32000, "B": 32000}, {"A": 70000, "B": 79000}, {"A": 16000, "B": None}),
        ):
            with self.subTest(task=task):
                d = FIX / task
                raw = (d / "plano-derivado.json").read_bytes()
                results = json.loads((d / "resultados.json").read_bytes())
                grade = hashlib.sha256((d / "grade.json").read_bytes()).hexdigest()
                tempos = hashlib.sha256((d / "tempos.json").read_bytes()).hexdigest()
                for k in ("A", "B"):
                    b = results["execucoes"][task.upper()][k]
                    self.assertEqual(b["julgamento"]["recibo_sha256"], grade)
                    self.assertTrue(all(c["evidencia_sha256"] == grade for c in b["julgamento"]["casos"].values()))
                    self.assertTrue(all(m is None or m["evidencia_sha256"] == tempos for m in b["marcos"].values()))
                q = comparar(raw, results)["pares"][task.upper()]
                self.assertEqual(q["qualidade_por_braco"]["A"]["contagem"][PASSOU], count)
                self.assertEqual(q["qualidade_por_braco"]["B"]["contagem"][PASSOU], count)
                self.assertEqual(q["tempos"]["smoke"]["ms_desde_inicio"], smoke)
                self.assertEqual(q["tempos"]["handoff"]["ms_desde_inicio"], handoff)
                self.assertEqual(q["cauda_extra_ms_desde_handoff"], tail)
                self.assertIsNone(q["tempos"]["handoff"]["delta_ms_B_menos_A"])
                self.assertEqual(q["condicoes_comparaveis_declaradas"], NAO_MEDIDO)
                self.assertTrue(all(results["execucoes"][task.upper()][k]["guardas"]["oraculo_calibrado"] is None for k in ("A","B")))

    def test_cli_strict_ascii_stdout_and_stderr_preserve_unicode(self):
        env = dict(os.environ, PYTHONIOENCODING="ascii:strict", LC_ALL="C",
                   PYTHONUTF8="0", PYTHONCOERCECLOCALE="0")
        cmd = [sys.executable, "-B", "-m", "ferramentas.qualidade.pareado"]
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "plano.json"
            r = Path(d) / "resultados.json"
            plan = dict(self.plan, tarefa="Revisão de café ☕ 🐍")
            raw = json.dumps(plan, ensure_ascii=False).encode("utf-8")
            p.write_bytes(raw)
            result = dict(self.result, plano_sha256=hashlib.sha256(raw).hexdigest())
            r.write_text(json.dumps(result), encoding="utf-8")
            out = subprocess.run(cmd + [str(p), str(r)], capture_output=True, env=env)
            self.assertEqual(out.returncode, 0, out.stderr)
            self.assertEqual(json.loads(out.stdout.decode("ascii"))["tarefa"], "Revisão de café ☕ 🐍")
            self.assertEqual(out.stderr, b"")
            plan["metodos"] = {"A": "igual", "B": "igual"}
            p.write_text(json.dumps(plan), encoding="utf-8")
            out = subprocess.run(cmd + [str(p), str(r)], capture_output=True, env=env)
            self.assertEqual(out.returncode, 1)
            self.assertEqual(out.stdout, b"")
            self.assertIn("FALHOU", out.stderr.decode("ascii"))
            self.assertNotIn("Traceback", out.stderr.decode("ascii"))

    def test_escaped_isolated_surrogates_are_controlled_errors(self):
        for text in ("\ud800", "válido\udfff"):
            with self.subTest(text=repr(text)):
                plan = dict(self.plan, tarefa=text)
                raw = json.dumps(plan, ensure_ascii=True).encode("ascii")
                result = dict(self.result, plano_sha256=hashlib.sha256(raw).hexdigest())
                with self.assertRaisesRegex(ValueError, "tarefa inválida"):
                    comparar(raw, result)
                with tempfile.TemporaryDirectory() as d:
                    p, r = Path(d) / "plano.json", Path(d) / "resultados.json"
                    p.write_bytes(raw)
                    r.write_text(json.dumps(result), encoding="utf-8")
                    proc = subprocess.run([sys.executable, "-B", "-m", "ferramentas.qualidade.pareado",
                                           str(p), str(r)], capture_output=True)
                    self.assertEqual(proc.returncode, 1)
                    self.assertEqual(proc.stdout, b"")
                    self.assertNotIn(b"Traceback", proc.stderr)
                    self.assertEqual(p.read_bytes(), raw)

    def test_cli_read_only_and_duplicate_keys_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "results.json"
            original = (FIX / "resultados.json").read_bytes()
            p.write_bytes(original)
            cmd = [sys.executable, "-B", "-m", "ferramentas.qualidade.pareado", str(FIX / "plano.json"), str(p)]
            proc = subprocess.run(cmd, capture_output=True, text=True)
            self.assertEqual(proc.returncode, 0, proc.stderr)
            self.assertEqual(json.loads(proc.stdout), self.report())
            self.assertEqual(p.read_bytes(), original)
            p.write_text('{"versao":1,"versao":1}',encoding="utf-8")
            proc = subprocess.run(cmd, capture_output=True, text=True)
            self.assertEqual(proc.returncode, 1)
            self.assertIn("chave duplicada", proc.stderr)
            self.assertEqual(proc.stdout, "")
            p.write_text('{"versao":NaN}',encoding="utf-8")
            self.assertEqual(subprocess.run(cmd, capture_output=True).returncode, 1)


if __name__ == "__main__":
    unittest.main()
