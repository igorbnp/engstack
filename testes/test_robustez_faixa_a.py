"""Contraprovas negativas Faixa A para memoria, ficha de tarefa e proof_run."""
from __future__ import annotations

import json
import sqlite3
import sys
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from ferramentas.memoria.ficha_tarefa import FichaTarefa
from ferramentas.memoria.indice import IndiceMemoria
from ferramentas.memoria.modelo import ErroValidacao
from ferramentas.memoria.motor import MotorMemoria
from ferramentas.qualidade.proof_run import verify_receipt


class TestRobustezFaixaA(unittest.TestCase):
    def test_busca_informa_modo_efetivo_quando_fts5_cai_para_textual(self):
        with tempfile.TemporaryDirectory() as tmp:
            motor = MotorMemoria(Path(tmp))
            motor.guardar(
                id="f-fallback-1",
                escopo="projeto",
                tipo="decisao",
                origem="teste",
                titulo="Fallback textual",
                corpo="conteudo verificavel para fallback",
                tags=["memoria"],
            )
            with mock.patch.object(
                IndiceMemoria,
                "_buscar_fts5",
                side_effect=sqlite3.OperationalError("fts5 indisponivel"),
            ):
                res = motor.buscar("verificavel", escopo="projeto")
            self.assertEqual(res["modo_indice"], "textual")
            self.assertEqual(res["total"], 1)

    def test_cas_revisao_esperada_recusa_booleano_em_aprovar_e_retirar(self):
        with tempfile.TemporaryDirectory() as tmp:
            motor = MotorMemoria(Path(tmp))
            ficha_p = motor.propor(
                id="f-cas-bool-1",
                escopo="projeto",
                tipo="decisao",
                origem="teste",
                titulo="CAS booleano aprovar",
                corpo="corpo inicial",
            )
            with self.assertRaises(ErroValidacao):
                motor.aprovar(ficha_p.id, "projeto", revisao_esperada=True)  # type: ignore[arg-type]

            ficha_a = motor.guardar(
                id="f-cas-bool-2",
                escopo="projeto",
                tipo="decisao",
                origem="teste",
                titulo="CAS booleano retirar",
                corpo="corpo ativo",
            )
            with self.assertRaises(ErroValidacao):
                motor.retirar(ficha_a.id, "projeto", revisao_esperada=True)  # type: ignore[arg-type]

    def test_quarentenas_no_mesmo_segundo_geram_diretorios_distintos(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            motor = MotorMemoria(base / "proj", raiz_privado=base / "privado")
            backup = base / "backup_sem_guarda"
            (backup / "fichas").mkdir(parents=True)
            (backup / "fichas" / "f1.md").write_text("# ficha\n", encoding="utf-8")
            instante = datetime(2026, 12, 29, 20, 0, 0, tzinfo=timezone.utc)
            r1 = motor.restaurar_privado(backup, agora=instante)
            r2 = motor.restaurar_privado(backup, agora=instante)
            self.assertEqual(r1["status"], "QUARENTENA")
            self.assertEqual(r2["status"], "QUARENTENA")
            self.assertNotEqual(r1["quarentena_dir"], r2["quarentena_dir"])
            self.assertTrue(Path(r1["quarentena_dir"]).is_dir())
            self.assertTrue(Path(r2["quarentena_dir"]).is_dir())

    def test_ficha_tarefa_de_dict_recusa_tipos_invalidos(self):
        base = {
            "tarefa": "t1",
            "objetivo": "o1",
            "restricao": "r1",
            "base_git": "abc1234",
            "estado": "em_andamento",
            "proxima_acao": "p1",
            "efeitos_realizados": [],
            "idempotencia": {},
        }
        for campo, valor in (
            ("tarefa", None),
            ("efeitos_realizados", "nao-lista"),
            ("idempotencia", ["nao-dict"]),
            ("atualizado_em", 123),
        ):
            with self.subTest(campo=campo):
                ruim = {**base, campo: valor}
                with self.assertRaises(ErroValidacao):
                    FichaTarefa.de_dict(ruim)

    def test_verify_proof_recibo_estruturalmente_invalido_sem_traceback(self):
        with tempfile.TemporaryDirectory() as tmp:
            raiz = Path(tmp)
            spec = raiz / "prova.json"
            recibo = raiz / "recibo.json"
            spec.write_text(
                json.dumps(
                    {
                        "id": "p-corrompido",
                        "comando": ["python", "-V"],
                        "inputs": [],
                        "outputs": [],
                    }
                ),
                encoding="utf-8",
            )
            for payload in (
                ["lista-em-vez-de-objeto"],
                {"inputs": ["nao-objeto"], "outputs": {}},
                {"inputs": {}, "outputs": ["nao-objeto"]},
            ):
                with self.subTest(payload=payload):
                    recibo.write_text(json.dumps(payload), encoding="utf-8")
                    res = verify_receipt(spec, recibo)
                    self.assertEqual(res["status"], "STALE")
                    self.assertTrue(res["motivos"])


if __name__ == "__main__":
    unittest.main()
