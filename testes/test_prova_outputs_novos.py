"""Prova de frescor: asserções antes, durante e depois do comando."""
import json
import pathlib
import sys
import tempfile
import unittest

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
