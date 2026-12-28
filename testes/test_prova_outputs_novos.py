"""Prova de frescor: asserções antes, durante e depois do comando."""
import json
import os
import pathlib
import sys
import tempfile
import unittest
from unittest import mock

from ferramentas.qualidade import proof_run


class TestOutputsNovos(unittest.TestCase):
    def setUp(self):
        self.espaço = tempfile.TemporaryDirectory()
        self.addCleanup(self.espaço.cleanup)
        self.base = pathlib.Path(self.espaço.name)
        self.spec = self.base / "spec.json"
        self.saida = self.base / "out.txt"
        self.recibo = self.base / "recibo.json"

    def escrever(self, novo=True, criar=True):
        script = self.base / "gerar.py"
        script.write_text(
            "from pathlib import Path\nPath('out.txt').write_text('42')\n"
            if criar else "pass\n", encoding="utf-8")
        self.spec.write_text(json.dumps({
            "id": "prova-nova", "comando": [sys.executable, "gerar.py"],
            "inputs": ["gerar.py"], "outputs": ["out.txt"],
            "exigir_outputs_novos": novo,
        }), encoding="utf-8")

    def executar(self):
        ins = proof_run.inspect_spec(self.spec)
        return proof_run.run_spec(self.spec, ins["token"], self.recibo)

    def test_nova_e_verificavel(self):
        self.escrever()
        self.assertEqual(self.executar()["status"], "PASS")
        self.assertEqual(self.saida.read_text(), "42")
        self.assertEqual(proof_run.verify_receipt(self.spec, self.recibo)["status"], "VALID")

    def test_preexistente_nao_pode_mascarar_comando_sem_efeito(self):
        self.escrever(criar=False)
        self.saida.write_text("anterior")
        with self.assertRaises(proof_run.ProofError):
            proof_run.inspect_spec(self.spec)
        self.assertEqual(self.saida.read_text(), "anterior")
        self.assertFalse(self.recibo.exists())

    def test_arquivo_aparece_apos_inspect(self):
        self.escrever()
        ins = proof_run.inspect_spec(self.spec)
        self.saida.write_text("anterior")
        with self.assertRaises(proof_run.ProofError):
            proof_run.run_spec(self.spec, ins["token"], self.recibo)
        self.assertEqual(self.saida.read_text(), "anterior")

    def test_ausente_apos_comando_e_falha(self):
        self.escrever(criar=False)
        self.assertEqual(self.executar()["status"], "FAIL")
        self.assertEqual(proof_run.verify_receipt(self.spec, self.recibo)["status"], "STALE")

    def test_legado_compatibilidade_explicita(self):
        self.escrever(novo=False, criar=False)
        self.saida.write_text("anterior")
        self.assertEqual(self.executar()["status"], "PASS")
        self.assertEqual(self.saida.read_text(), "anterior")

    def test_tipo_invalido(self):
        self.escrever(novo="true")
        with self.assertRaises(proof_run.ProofError):
            proof_run.inspect_spec(self.spec)

    def test_recibo_sem_precondicao_recusado(self):
        self.escrever()
        self.executar()
        recibo = json.loads(self.recibo.read_text())
        del recibo["outputs_novos_exigidos"]
        self.recibo.write_text(json.dumps(recibo))
        self.assertEqual(proof_run.verify_receipt(self.spec, self.recibo)["status"], "STALE")

    def test_link_novo_nao_e_artefato_novo(self):
        alvo = self.base / "antigo.txt"
        alvo.write_text("anterior")
        try:
            teste = self.base / "capacidade-link"
            teste.symlink_to(alvo)
            teste.unlink()
        except (OSError, NotImplementedError):
            self.skipTest("links simbolicos indisponiveis neste destino")
        self.escrever()
        (self.base / "gerar.py").write_text(
            "from pathlib import Path\nPath('out.txt').symlink_to('antigo.txt')\n")
        self.assertEqual(self.executar()["status"], "FAIL")
        self.assertEqual(alvo.read_text(), "anterior")
        self.assertEqual(proof_run.verify_receipt(self.spec, self.recibo)["status"], "STALE")

    def test_recibo_nao_pode_substituir_input_spec_output(self):
        for novo in (False, True):
            self.escrever(novo=novo)
            ins = proof_run.inspect_spec(self.spec)
            script = self.base / "gerar.py"
            for nome in (self.spec, script, self.saida):
                before = nome.read_bytes() if nome.exists() else None
                with self.assertRaises(proof_run.ProofError):
                    proof_run.run_spec(self.spec, ins["token"], nome)
                self.assertEqual(nome.read_bytes() if nome.exists() else None, before)
            self.assertFalse(self.saida.exists())

    def _exigir_hardlink(self):
        alvo = self.base / "capability.txt"
        alias = self.base / "capability-link.txt"
        alvo.write_bytes(b"fixture")
        try:
            os.link(alvo, alias)
        except (OSError, NotImplementedError):
            self.skipTest("hardlinks indisponiveis neste destino")
        alias.unlink()
        alvo.unlink()

    def test_colisao_criada_pelo_comando_preserva_arquivo_protegido(self):
        self._exigir_hardlink()
        for protegido in ("out.txt", "spec.json", "gerar.py"):
            with self.subTest(protegido=protegido):
                self.escrever()
                script = self.base / "gerar.py"
                script.write_text(
                    "from pathlib import Path\nimport os\n"
                    "Path('out.txt').write_bytes(b'42')\n"
                    f"os.link({protegido!r}, 'recibo.json')\n",
                    encoding="utf-8",
                )
                spec_bytes, script_bytes = self.spec.read_bytes(), script.read_bytes()
                try:
                    with self.assertRaises(proof_run.ProofError):
                        self.executar()
                    self.assertEqual(self.saida.read_bytes(), b"42")
                    self.assertEqual(self.spec.read_bytes(), spec_bytes)
                    self.assertEqual(script.read_bytes(), script_bytes)
                    self.assertTrue(self.recibo.samefile(self.base / protegido))
                finally:
                    self.recibo.unlink(missing_ok=True)
                    self.saida.unlink(missing_ok=True)

    def test_recibo_atomico_nao_escreve_em_inode_compartilhado(self):
        self._exigir_hardlink()
        self.escrever()
        alheio = self.base / "alheio.txt"
        alheio.write_bytes(b"preservar")
        os.link(alheio, self.recibo)
        self.assertEqual(self.executar()["status"], "PASS")
        self.assertEqual(alheio.read_bytes(), b"preservar")
        self.assertFalse(self.recibo.samefile(alheio))
        self.assertEqual(proof_run.verify_receipt(self.spec, self.recibo)["status"], "VALID")

    def test_recibo_atomico_erro_preserva_anterior_e_remove_temporario(self):
        self.escrever()
        self.recibo.write_bytes(b"anterior")
        with mock.patch.object(proof_run.os, "replace", side_effect=OSError("fixture")):
            with self.assertRaises(proof_run.ProofError):
                self.executar()
        self.assertEqual(self.recibo.read_bytes(), b"anterior")
        self.assertEqual(self.saida.read_bytes(), b"42")
        self.assertEqual({p.name for p in self.base.iterdir()},
                         {"spec.json", "gerar.py", "out.txt", "recibo.json"})

    def test_colisao_simbolica_criada_pelo_comando(self):
        capacidade = self.base / "capability-link.txt"
        try:
            capacidade.symlink_to(self.base / "capability.txt")
            capacidade.unlink()
        except (OSError, NotImplementedError):
            self.skipTest("links simbolicos indisponiveis neste destino")
        self.escrever()
        (self.base / "gerar.py").write_text(
            "from pathlib import Path\nPath('out.txt').write_bytes(b'42')\n"
            "Path('recibo.json').symlink_to('out.txt')\n", encoding="utf-8")
        with self.assertRaises(proof_run.ProofError):
            self.executar()
        self.assertEqual(self.saida.read_bytes(), b"42")
        self.assertTrue(self.recibo.is_symlink())
