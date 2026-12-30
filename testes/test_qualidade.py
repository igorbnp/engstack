"""Testes de qualidade e pesquisa do engstack (proof_run, ui_audit, errata, canais)."""
from __future__ import annotations

import io
import json
import pathlib
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from unittest import mock

RAIZ = pathlib.Path(__file__).resolve().parent.parent
if str(RAIZ) not in sys.path:
    sys.path.insert(0, str(RAIZ))

from ferramentas.pesquisa import canais
from ferramentas.qualidade import errata, proof_run, ui_audit


class TestProofRun(unittest.TestCase):
    def test_fluxo_inspect_run_verify_e_adulteracao_vira_stale(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            base = pathlib.Path(tmp)
            entrada = base / "entrada.txt"
            entrada.write_text("42", encoding="utf-8")
            script = base / "proc.py"
            script.write_text(
                "import pathlib\n"
                "v = pathlib.Path('entrada.txt').read_text(encoding='utf-8').strip()\n"
                "pathlib.Path('saida.txt').write_text(f'ok:{v}', encoding='utf-8')\n",
                encoding="utf-8",
            )
            spec = base / "spec.json"
            spec.write_text(
                json.dumps({
                    "id": "prova-01",
                    "comando": [sys.executable, "proc.py"],
                    "inputs": ["entrada.txt", "proc.py"],
                    "outputs": ["saida.txt"],
                    "timeout_s": 15,
                }),
                encoding="utf-8",
            )
            recibo = base / "recibo.json"

            ins = proof_run.inspect_spec(spec)
            self.assertEqual(ins["status"], "INSPECTED")

            with self.assertRaises(proof_run.ProofError):
                proof_run.run_spec(spec, "token-errado", receipt_path=recibo)

            run_res = proof_run.run_spec(spec, ins["token"], receipt_path=recibo)
            self.assertEqual(run_res["status"], "PASS")
            self.assertEqual((base / "saida.txt").read_text(encoding="utf-8"), "ok:42")

            ver_ok = proof_run.verify_receipt(spec, recibo)
            self.assertEqual(ver_ok["status"], "VALID")

            # Adultera output -> deve virar STALE
            (base / "saida.txt").write_text("adulterado", encoding="utf-8")
            ver_stale_out = proof_run.verify_receipt(spec, recibo)
            self.assertEqual(ver_stale_out["status"], "STALE")

            # Restaura output e adultera input -> tambem STALE
            (base / "saida.txt").write_text("ok:42", encoding="utf-8")
            entrada.write_text("99", encoding="utf-8")
            ver_stale_in = proof_run.verify_receipt(spec, recibo)
            self.assertEqual(ver_stale_in["status"], "STALE")

            # CLI verify sai 1 quando STALE
            buf = io.StringIO()
            with redirect_stdout(buf):
                rc = proof_run.cli_proof(["verify", str(spec), "--receipt", str(recibo), "--json"])
            self.assertEqual(rc, 1)

    def test_python_portavel_vincula_argv_exato_ao_token(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            base = pathlib.Path(tmp)
            spec = base / "spec.json"
            command = ["@python", "-c", "print('ok')", "@python"]
            spec.write_text(json.dumps({"id": "prova-python-port", "comando": command}), encoding="utf-8")
            ins = proof_run.inspect_spec(spec)
            esperado = [str(pathlib.Path(sys.executable)), *command[1:]]
            self.assertEqual(ins["comando"], esperado)

            # Mudança do interpretador resolvido invalida aprovação antes do subprocesso.
            outro = base / "outro-executavel"
            outro.write_bytes(b"fixture")
            with mock.patch.object(proof_run.sys, "executable", str(outro)):
                self.assertNotEqual(proof_run.inspect_spec(spec)["token"], ins["token"])
                with mock.patch.object(proof_run.subprocess, "run") as run:
                    with self.assertRaises(proof_run.ProofError):
                        proof_run.run_spec(spec, ins["token"])
                    run.assert_not_called()

            for ausente in (None, "", "python-inexistente"):
                with self.subTest(ausente=ausente), mock.patch.object(proof_run.sys, "executable", ausente):
                    with self.assertRaises(proof_run.ProofError):
                        proof_run.inspect_spec(spec)

            result = proof_run.run_spec(spec, ins["token"])
            self.assertEqual(result["status"], "PASS")
            self.assertEqual(result["comando"], esperado)

            # Um "python" literal continua literal; não o reinterprete.
            spec.write_text(json.dumps({"id": "prova-python-literal", "comando": ["python", "--version"]}), encoding="utf-8")
            self.assertEqual(proof_run.inspect_spec(spec)["comando"], ["python", "--version"])

    def test_snapshot_unico_sem_releitura_e_mutacao_durante_execucao_vira_stale(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            base = pathlib.Path(tmp)
            entrada = base / "in.txt"
            entrada.write_text("v1", encoding="utf-8")
            script = base / "muta_spec.py"
            script.write_text(
                "import pathlib\n"
                "sp = pathlib.Path('spec.json')\n"
                "sp.write_text(sp.read_text(encoding='utf-8') + ' ', encoding='utf-8')\n"
                "pathlib.Path('out.txt').write_text('done', encoding='utf-8')\n",
                encoding="utf-8",
            )
            spec = base / "spec.json"
            spec.write_text(
                json.dumps({
                    "id": "prova-toctou",
                    "comando": [sys.executable, "muta_spec.py"],
                    "inputs": ["in.txt", "muta_spec.py"],
                    "outputs": ["out.txt"],
                    "timeout_s": 15,
                }),
                encoding="utf-8",
            )
            recibo = base / "recibo.json"

            ins = proof_run.inspect_spec(spec)
            orig_carregar = proof_run._carregar_spec
            chamadas = 0

            def spy_carregar(*args, **kwargs):
                nonlocal chamadas
                chamadas += 1
                return orig_carregar(*args, **kwargs)

            with mock.patch("ferramentas.qualidade.proof_run._carregar_spec", side_effect=spy_carregar):
                res = proof_run.run_spec(spec, ins["token"], receipt_path=recibo)

            self.assertEqual(chamadas, 1)
            self.assertFalse(res["spec_imutavel"])
            self.assertEqual(res["status"], "STALE")
            self.assertEqual(proof_run.verify_receipt(spec, recibo)["status"], "STALE")


class TestUiAudit(unittest.TestCase):
    def test_contraste_wcag_real(self) -> None:
        self.assertAlmostEqual(ui_audit.contraste_wcag("#000000", "#FFFFFF"), 21.0, places=1)
        self.assertLess(ui_audit.contraste_wcag("#777777", "#999999"), 4.5)

    @staticmethod
    def _relatorio_contraste(par: dict) -> dict:
        return {
            "viewports": [{
                "nome": "desktop",
                "largura": 820,
                "altura": 560,
                "controles_declarados": ["salvar"],
                "controles_acionados": ["salvar"],
                "estados": ["inicial", "salvo"],
            }],
            "pares_contraste": [{"id": "texto", **par}],
            "not_proven": [],
        }

    def test_contraste_decide_com_razao_nao_arredondada(self) -> None:
        # WCAG 2.2 1.4.3: razoes abaixo do limiar nao passam por
        # arredondamento. Valores de referencia calculados com sRGB.
        casos = [
            ("#070707", "#777777", False, 4.498348086421433, 4.5, False),
            ("#020202", "#757575", False, 4.503095875365348, 4.5, True),
            ("#000000", "#595959", True, 2.9979745649422775, 3.0, False),
            ("#050505", "#5b5b5b", True, 3.0012341276530474, 3.0, True),
        ]
        for fg, bg, grande, referencia, minimo, aprovado in casos:
            with self.subTest(fg=fg, bg=bg, grande=grande):
                res = ui_audit.auditar_ui(self._relatorio_contraste({
                    "fg": fg, "bg": bg, "texto_grande": grande,
                }))
                medida = res["contrastes"][0]
                self.assertEqual(medida["minimo"], minimo)
                self.assertEqual(medida["aprovado"], aprovado)
                self.assertEqual(res["veredito"], "APROVADO" if aprovado else "RECUSADO")
                self.assertAlmostEqual(medida["razao"], referencia, places=10)
                if not aprovado:
                    achado = res["achados"][0]
                    self.assertEqual(achado["tipo"], "contraste_insuficiente")
                    self.assertLess(achado["razao"], minimo)

    def test_contraste_aceita_igualdade_com_limiar_exato(self) -> None:
        fg, bg = "#020202", "#757575"
        minimo = ui_audit.contraste_wcag(fg, bg)
        res = ui_audit.auditar_ui(
            self._relatorio_contraste({"fg": fg, "bg": bg}),
            contraste_min=minimo,
        )
        self.assertEqual(res["veredito"], "APROVADO")

    def test_texto_grande_aceita_somente_booleano_e_ausencia_e_normal(self) -> None:
        base = {"fg": "#808080", "bg": "#ffffff"}  # 3.95:1
        for campo in ({}, {"texto_grande": False}):
            with self.subTest(campo=campo):
                res = ui_audit.auditar_ui(self._relatorio_contraste({**base, **campo}))
                self.assertEqual(res["veredito"], "RECUSADO")
                self.assertEqual(res["contrastes"][0]["minimo"], 4.5)
        res = ui_audit.auditar_ui(self._relatorio_contraste({**base, "texto_grande": True}))
        self.assertEqual(res["veredito"], "APROVADO")
        self.assertEqual(res["contrastes"][0]["minimo"], 3.0)
        for valor in ("false", "true", "", 0, 1, 3.0, None, [], {}):
            with self.subTest(valor=valor):
                res = ui_audit.auditar_ui(self._relatorio_contraste({
                    **base, "texto_grande": valor,
                }))
                self.assertEqual(res["veredito"], "RECUSADO")
                self.assertIn("texto_grande_invalido", {a["tipo"] for a in res["achados"]})
                self.assertEqual(res["contrastes"], [])

    def test_relatorio_aprovado_vs_recusado_controle_contraste_clone_not_proven(self) -> None:
        bom = {
            "viewports": [
                {
                    "nome": "desktop",
                    "largura": 1280,
                    "altura": 720,
                    "controles_declarados": ["btn-salvar", "input-nome"],
                    "controles_acionados": ["btn-salvar", "input-nome"],
                    "estados": ["inicial", "salvo"],
                }
            ],
            "pares_contraste": [
                {"id": "texto-principal", "fg": "#111111", "bg": "#FFFFFF"},
            ],
            "alternativas": [
                {"id": "clara", "paleta": {"bg": "#FFFFFF", "fg": "#111111"}},
                {"id": "escura", "paleta": {"bg": "#111111", "fg": "#F5F5F5"}},
            ],
            "not_proven": ["animacao em GPU movel nao medida"],
        }
        self.assertEqual(ui_audit.auditar_ui(bom)["veredito"], "APROVADO")

        ruim = {
            "viewports": [
                {
                    "nome": "mobile",
                    "largura": 375,
                    "altura": 667,
                    "controles_declarados": ["btn-salvar", "btn-excluir"],
                    "controles_acionados": ["btn-salvar"],
                    "estados": ["inicial"],
                }
            ],
            "pares_contraste": [
                {"id": "baixo", "fg": "#888888", "bg": "#AAAAAA"},
            ],
            "alternativas": [
                {"id": "a1", "paleta": {"bg": "#102030", "fg": "#FFFFFF"}},
                {"id": "a2", "paleta": {"bg": "#112131", "fg": "#FEFEFE"}},
            ],
            # not_proven omitido propositalmente
        }
        res = ui_audit.auditar_ui(ruim)
        self.assertEqual(res["veredito"], "RECUSADO")
        tipos = {a["tipo"] for a in res["achados"]}
        self.assertIn("controle_nao_acionado", tipos)
        self.assertIn("contraste_insuficiente", tipos)
        self.assertIn("clone_cromatico", tipos)
        self.assertIn("falta_not_proven", tipos)


class TestErrata(unittest.TestCase):
    def test_registro_integridade_execucao_e_adulteracao(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            base = pathlib.Path(tmp)
            teste = base / "repro.py"
            teste.write_text("import sys; sys.exit(0)\n", encoding="utf-8")
            reg = base / "errata.json"

            entry = errata.registrar_errata(
                reg,
                id="ERR-001",
                titulo="Falha sintetica de arredondamento",
                commit_defeituoso="deadbeef1234",
                teste_path="repro.py",
                argv=[sys.executable, "repro.py"],
                base_dir=base,
            )
            self.assertEqual(errata.verificar_integridade_errata(reg, base_dir=base)["veredito"], "INTEGRO")

            exec_res = errata.executar_contraprova(entry, cwd=base)
            self.assertEqual(exec_res["resultado"], "pass")

            # Adulterar o arquivo de teste deve quebrar integridade
            teste.write_text("import sys; sys.exit(1)\n", encoding="utf-8")
            ver_ad = errata.verificar_integridade_errata(reg, base_dir=base)
            self.assertEqual(ver_ad["veredito"], "RECUSADO")
            self.assertIn("teste_adulterado", {a["tipo"] for a in ver_ad["achados"]})

    def test_cli_errata_json_preserva_recusa(self):
        with tempfile.TemporaryDirectory() as pasta:
            reg = pathlib.Path(pasta) / "registro.json"
            for tipo in ("registro_ausente", "registro_invalido"):
                if tipo == "registro_invalido":
                    reg.write_text("{", encoding="utf-8")
                buf = io.StringIO()
                with redirect_stdout(buf), mock.patch.object(errata, "executar_contraprova") as executar:
                    rc = errata.cli_errata(["executar", "--registro", str(reg), "--id", "E1", "--json"])
                executar.assert_not_called()
                self.assertEqual(rc, 2)
                self.assertEqual(json.loads(buf.getvalue())["achados"][0]["tipo"], tipo)

    def test_cli_errata_registrar_verificar_executar_e_fail_closed(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            base = pathlib.Path(tmp)
            reg = base / "errata.json"
            teste_ok = base / "repro_ok.py"
            teste_ok.write_text("import sys; sys.exit(0)\n", encoding="utf-8")
            teste_fail = base / "repro_fail.py"
            teste_fail.write_text("import sys; sys.exit(1)\n", encoding="utf-8")

            buf = io.StringIO()
            with redirect_stdout(buf):
                rc = errata.cli_errata([
                    "registrar",
                    "--registro", str(reg),
                    "--id", "ERR-CLI-01",
                    "--titulo", "Contraprova positiva CLI",
                    "--commit-defeituoso", "deadbeef1234",
                    "--teste", "repro_ok.py",
                    "--base-dir", str(base),
                    "--json",
                    "--", sys.executable, "repro_ok.py",
                ])
            self.assertEqual(rc, 0, buf.getvalue())
            self.assertEqual(json.loads(buf.getvalue())["id"], "ERR-CLI-01")

            buf_f = io.StringIO()
            with redirect_stdout(buf_f):
                rc_f = errata.cli_errata([
                    "registrar",
                    "--registro", str(reg),
                    "--id", "ERR-CLI-02",
                    "--titulo", "Contraprova negativa CLI",
                    "--commit-defeituoso", "deadbeef5678",
                    "--teste", "repro_fail.py",
                    "--base-dir", str(base),
                    "--json",
                    "--", sys.executable, "repro_fail.py",
                ])
            self.assertEqual(rc_f, 0, buf_f.getvalue())

            buf_ver = io.StringIO()
            with redirect_stdout(buf_ver):
                rc_ver = errata.cli_errata(["verificar", "--registro", str(reg), "--base-dir", str(base), "--json"])
            self.assertEqual(rc_ver, 0)
            self.assertEqual(json.loads(buf_ver.getvalue())["veredito"], "INTEGRO")

            buf_exe_ok = io.StringIO()
            with redirect_stdout(buf_exe_ok), mock.patch.object(
                errata, "_carregar_registro", wraps=errata._carregar_registro
            ) as leitura:
                rc_ok = errata.cli_errata([
                    "executar", "--registro", str(reg), "--id", "ERR-CLI-01",
                    "--base-dir", str(base), "--json",
                ])
            leitura.assert_called_once_with(reg)
            self.assertEqual(rc_ok, 0)
            self.assertEqual(json.loads(buf_exe_ok.getvalue())["resultado"], "pass")

            buf_exe_fail = io.StringIO()
            with redirect_stdout(buf_exe_fail):
                rc_fail = errata.cli_errata([
                    "executar", "--registro", str(reg), "--id", "ERR-CLI-02",
                    "--base-dir", str(base), "--json",
                ])
            self.assertEqual(rc_fail, 1)
            self.assertEqual(json.loads(buf_exe_fail.getvalue())["resultado"], "fail")

            # Adulteracao do teste deve bloquear `executar` antes de rodar o subprocesso (fail-closed)
            teste_ok.write_text("raise SystemExit(0)\n", encoding="utf-8")
            with mock.patch("ferramentas.qualidade.errata.executar_contraprova") as spy_exec:
                buf_ad = io.StringIO()
                err_ad = io.StringIO()
                with redirect_stdout(buf_ad), mock.patch("sys.stderr", err_ad):
                    rc_ad = errata.cli_errata([
                        "executar", "--registro", str(reg), "--id", "ERR-CLI-01",
                        "--base-dir", str(base), "--json",
                    ])
                self.assertEqual(rc_ad, 2)
                spy_exec.assert_not_called()

    def test_cli_errata_timeout_invalido_help_e_cwd_padrao(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            sub = pathlib.Path(tmp) / "fixtures"
            sub.mkdir()
            reg = sub / "errata.json"
            repro = sub / "repro_rel.py"
            repro.write_text("import pathlib, sys; sys.exit(0 if pathlib.Path('repro_rel.py').is_file() else 1)\n", encoding="utf-8")

            # Ajuda retorna 0 e comando vazio retorna 2
            with redirect_stdout(io.StringIO()):
                self.assertEqual(errata.cli_errata(["--help"]), 0)
            with mock.patch("sys.stderr", io.StringIO()):
                self.assertEqual(errata.cli_errata(["registrar", "--registro", str(reg), "--id", "E0",
                                                    "--titulo", "Sem argv", "--commit-defeituoso", "deadbeef1234",
                                                    "--teste", "repro_rel.py", "--"]), 2)

            # Registrar sem --base-dir e sem -- (comando relativo ao diretorio do registro)
            with redirect_stdout(io.StringIO()):
                rc_reg = errata.cli_errata([
                    "registrar", "--registro", str(reg), "--id", "ERR-CWD-01",
                    "--titulo", "Fallback cwd do registro",
                    "--commit-defeituoso", "deadbeef1234", "--teste", "repro_rel.py",
                    sys.executable, "repro_rel.py",
                ])
            self.assertEqual(rc_reg, 0)

            # Executar sem --base-dir nem --cwd deve usar a pasta pai do registro
            buf_exe = io.StringIO()
            with redirect_stdout(buf_exe):
                rc_exe = errata.cli_errata(["executar", "--registro", str(reg), "--id", "ERR-CWD-01", "--json"])
            self.assertEqual(rc_exe, 0, buf_exe.getvalue())
            self.assertEqual(json.loads(buf_exe.getvalue())["resultado"], "pass")

            # Timeouts invalidos (0, negativo, nan, inf, acima do limite seguro) retornam 2 antes de executar
            for ruim in ("0", "-1", "nan", "inf", "-inf", "86401", "2147484"):
                with self.subTest(timeout=ruim), mock.patch("ferramentas.qualidade.errata.executar_contraprova") as spy:
                    with mock.patch("sys.stderr", io.StringIO()):
                        rc_bad = errata.cli_errata([
                            "executar", "--registro", str(reg), "--id", "ERR-CWD-01", "--timeout", ruim,
                        ])
                    self.assertEqual(rc_bad, 2)
                    spy.assert_not_called()

            # API direta tambem rejeita timeout nao finito, <= 0 ou acima do limite (inclusive int gigante)
            for val in (0, -1.5, float("nan"), float("inf"), 86401.0, 2147484.0, 10**400, True):
                with self.subTest(api_timeout=val):
                    with self.assertRaises(errata.ErrataError):
                        errata.executar_contraprova({"contraprova": {"argv": [sys.executable, "-c", "pass"]}}, timeout_s=val)


class TestPesquisaCanais(unittest.TestCase):
    def test_4_canais_e_passagem_cega(self) -> None:
        valida = {
            "autor_id": "agente-a",
            "canais": {
                "documentacao_primaria": [{"fonte": "RFC 8259", "resumo": "Especificacao JSON"}],
                "implementacao_codigo": [{"fonte": "cpython/Lib/json", "resumo": "object_pairs_hook"}],
                "medicao_local": [{"fonte": "unittest", "resumo": "100% dos testes locais passaram"}],
                "contraprovas_limitacoes": [{"fonte": "analise", "resumo": "Nao cobre YAML"}],
            },
            "passagem_cega": {
                "avaliador_id": "agente-b",
                "independente": True,
                "conclusao": "Evidencias coerentes com limitacoes explicitas",
                "divergencias": [],
                "evidencias_vistas": ["RFC 8259", "unittest"],
            },
            "regra_parada": {
                "criterio": "Todos os 4 canais convergentes",
                "atendido": True,
                "iteracoes": 2,
                "max_iteracoes": 3,
                "justificativa": "Nenhuma nova divergencia na 2a rodada",
            },
            "not_proven": ["comportamento em Python 3.10"],
        }
        self.assertEqual(canais.validar_pesquisa(valida)["veredito"], "APROVADO")

        invalida = {
            "autor_id": "agente-a",
            "canais": {
                "documentacao_primaria": [{"fonte": "doc", "resumo": "ok"}],
            },
            "passagem_cega": {
                "avaliador_id": "agente-a",  # autoavaliacao!
                "independente": True,
                "conclusao": "ok",
                "divergencias": [],
                "evidencias_vistas": ["doc"],
            },
            "regra_parada": {
                "criterio": "parar",
                "atendido": False,
                "iteracoes": 4,
                "max_iteracoes": 3,
                "justificativa": "incompleto",
            },
        }
        res = canais.validar_pesquisa(invalida)
        self.assertEqual(res["veredito"], "RECUSADO")
        self.assertEqual(len(res["canais_faltando"]), 3)
        self.assertFalse(res["passagem_cega_ok"])
        self.assertFalse(res["regra_parada_ok"])
        tipos = {a["tipo"] for a in res["achados"]}
        self.assertIn("autoavaliacao_proibida", tipos)
        self.assertIn("falta_not_proven", tipos)


if __name__ == "__main__":
    unittest.main()
