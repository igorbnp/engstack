"""Consertos pedidos pela conferencia: restauracao, tarefa, raiz, segredo, exclusoes e bloqueio."""
from __future__ import annotations

import contextlib
import io
import json
import os
import shutil
import sqlite3
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from ferramentas.memoria import ErroValidacao, MotorMemoria, cli_memoria
from ferramentas.memoria.indice import VERSAO_ESQUEMA, IndiceMemoria
from ferramentas.memoria.modelo import agora_utc


class _Base(unittest.TestCase):
    def setUp(self) -> None:
        tmp = tempfile.TemporaryDirectory(prefix="engstack_consertos_")
        self.addCleanup(tmp.cleanup)
        self.tmp = Path(tmp.name).resolve()
        self.raiz = self.tmp / "projeto"
        self.priv = self.tmp / "privado"
        self.raiz.mkdir()
        self.motor = MotorMemoria(self.raiz, self.priv)

    def rodar(self, *args: str) -> tuple[int, str, str]:
        saida, erro = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(saida), contextlib.redirect_stderr(erro):
            rc = cli_memoria(list(args))
        return rc, saida.getvalue(), erro.getvalue()

    def cli(self, *args: str) -> tuple[int, str, str]:
        return self.rodar("--raiz", str(self.raiz), "--privado", str(self.priv), *args)

    def nota(self, ident: str, corpo: str = "nota de ensaio") -> None:
        self.motor.guardar(ident, "privado", "decisao", "s", corpo)


class TestRestauracaoNaoApaga(_Base):
    def test_ficha_criada_ou_alterada_depois_da_copia_continua_recuperavel(self) -> None:
        self.nota("antiga", "versao da copia")
        self.nota("some")
        backup = self.tmp / "backup"
        shutil.copytree(self.priv, backup)
        arq = self.priv / "fichas" / "antiga.md"
        arq.write_text(arq.read_text(encoding="utf-8").replace("versao da copia", "versao nova"), encoding="utf-8")
        self.nota("depois", "criada depois")
        self.motor.esquecer("some")

        res = self.motor.restaurar_privado(backup)

        self.assertEqual(res["fora_da_copia"], ["depois"])
        self.assertEqual(res["guardadas_antes"], 2)
        guardadas = Path(res["antes_da_restauracao"])
        self.assertEqual(guardadas.parent, self.priv)
        self.assertTrue(guardadas.name.startswith("antes-da-restauracao-"))
        self.assertIn("criada depois", (guardadas / "depois.md").read_text(encoding="utf-8"))
        self.assertIn("versao nova", (guardadas / "antiga.md").read_text(encoding="utf-8"))
        self.assertFalse((guardadas / "some.md").exists())

    def test_esquecer_apaga_tambem_a_copia_guardada(self) -> None:
        self.nota("fica")
        self.nota("some")
        backup = self.tmp / "backup"
        shutil.copytree(self.priv, backup)
        self.motor.esquecer("some")  # sem registro de esquecimento a restauracao cai em quarentena
        self.nota("depois")
        guardadas = Path(self.motor.restaurar_privado(backup)["antes_da_restauracao"])
        self.assertEqual(self.cli("esquecer", "--id", "depois")[0], 0)
        self.assertFalse((guardadas / "depois.md").exists())
        self.assertTrue((guardadas / "fica.md").exists())


class TestTarefaAtualizar(_Base):
    def test_muda_estado_com_revisao_e_recusa_revisao_errada(self) -> None:
        arq = self.tmp / "t.json"
        self.assertEqual(self.cli(
            "tarefa", "criar", "--arquivo", str(arq), "--tarefa", "T-1", "--objetivo", "o",
            "--restricao", "r", "--base-git", "abc", "--proxima-acao", "comecar")[0], 0)
        base = ("tarefa", "atualizar", "--arquivo", str(arq), "--id", "T-1")

        rc, _s, erro = self.cli(*base, "--estado", "em_andamento", "--proxima-acao", "testar",
                                "--revisao-esperada", "1")
        self.assertEqual(rc, 0, erro)
        dados = json.loads(arq.read_text(encoding="utf-8"))
        self.assertEqual((dados["estado"], dados["proxima_acao"], dados["revisao"]), ("em_andamento", "testar", 2))

        antes = arq.read_bytes()
        rc, _s, erro = self.cli(*base, "--estado", "concluida", "--revisao-esperada", "1")
        self.assertEqual(rc, 1)
        self.assertIn("revisao", erro)
        self.assertEqual(arq.read_bytes(), antes)

        rc, _s, erro = self.cli("tarefa", "atualizar", "--arquivo", str(arq), "--id", "outra",
                                "--estado", "concluida", "--revisao-esperada", "2")
        self.assertEqual(rc, 1)
        self.assertEqual(arq.read_bytes(), antes)


class TestForaDoGit(_Base):
    def setUp(self) -> None:
        super().setUp()
        anterior = os.getcwd()
        self.addCleanup(os.chdir, anterior)
        os.chdir(self.tmp)  # sem .git, e contendo a pasta privada

    def test_escopo_projeto_sai_com_2_e_ensina_raiz(self) -> None:
        for args in (("contexto", "x"), ("listar",), ("verificar",), ("lembrar", "x"),
                     ("buscar", "x", "--escopo", "projeto")):
            with self.subTest(args=args):
                rc, _s, erro = self.rodar("--privado", str(self.priv), *args)
                self.assertEqual(rc, 2)
                self.assertIn("--raiz", erro)
        self.assertFalse((self.tmp / "fichas").exists())

    def test_privado_funciona_e_buscar_sem_escopo_avisa(self) -> None:
        self.nota("pref", "cor verde")
        rc, saida, erro = self.rodar("--privado", str(self.priv), "listar", "--escopo", "privado")
        self.assertEqual(rc, 0, erro)
        self.assertIn("pref", saida)
        rc, saida, erro = self.rodar("--privado", str(self.priv), "buscar", "verde")
        self.assertEqual(rc, 0, erro)
        self.assertIn("pref", saida)
        self.assertIn("projeto", erro)


class TestSegredoCitaFicha(_Base):
    def test_recusa_cita_id_e_arquivo_sem_o_valor(self) -> None:
        valor = "ghp_" + "A1b2C3d4E5f6G7h8I9j0K1l2M3n4O5p6"
        rc, saida, erro = self.cli("guardar", "--id", "acesso", "--tipo", "decisao", "--origem", "s",
                                   "--corpo", valor)
        self.assertEqual(rc, 1)
        self.assertIn("'acesso'", erro)
        self.assertIn("fichas/acesso.md", erro)
        self.assertNotIn(valor, saida + erro)

    def test_id_automatico_nao_ecoa_o_segredo(self) -> None:
        rc, saida, erro = self.cli("lembrar", "senha do banco: Casa2024abc")
        self.assertEqual(rc, 1)
        self.assertNotIn("casa2024", (saida + erro).lower())


class TestVerificarExclusoes(_Base):
    def test_ausente_ou_corrompido_falha_e_ensina_o_reparo(self) -> None:
        self.nota("fica")
        self.nota("some")
        self.motor.esquecer("some")
        tomb = self.priv / "tombstones.json"
        guarda = tomb.read_bytes()
        for nome, estrago in (("corrompido", lambda: tomb.write_bytes(guarda[:10])), ("ausente", tomb.unlink)):
            for args in (("verificar",), ("verificar", "--escopo", "privado")):
                with self.subTest(caso=nome, args=args):
                    tomb.write_bytes(guarda)
                    estrago()
                    rc, saida, _erro = self.cli(*args)
                    self.assertNotEqual(rc, 0)
                    self.assertIn("guarda externa", saida)
        tomb.write_bytes(guarda)
        self.assertEqual(self.cli("verificar", "--escopo", "privado")[0], 0)
        self.assertEqual(self.cli("verificar")[0], 0)


class TestEsquecerBloquear(_Base):
    def test_bloquear_vale_para_id_que_so_existe_em_copia_antiga(self) -> None:
        self.nota("velha")
        backup = self.tmp / "backup"
        shutil.copytree(self.priv, backup)
        (self.priv / "fichas" / "velha.md").unlink()
        self.motor.reindexar("privado")

        rc, _s, erro = self.cli("esquecer", "--id", "velha")
        self.assertEqual(rc, 1)
        self.assertIn("--bloquear", erro)

        rc, _s, erro = self.cli("esquecer", "--id", "velha", "--bloquear")
        self.assertEqual(rc, 0, erro)
        res = self.motor.restaurar_privado(backup, permitir_vazio=True)
        self.assertEqual((res["restauradas"], res["suprimidas_por_tombstone"]), (0, 1))

    def test_id_so_no_indice_grava_sem_a_opcao(self) -> None:
        self.nota("sumida")
        (self.priv / "fichas" / "sumida.md").unlink()
        rc, _s, erro = self.cli("esquecer", "--id", "sumida")
        self.assertEqual(rc, 0, erro)
        self.assertEqual(json.loads((self.priv / "tombstones.json").read_text(encoding="utf-8"))["geracao"], 1)


class TestIndiceVersaoDivergente(_Base):
    def _db(self) -> Path:
        return self.raiz / "indices" / "projeto.sqlite3"

    def _meta(self) -> dict[str, str]:
        con = sqlite3.connect(str(self._db()))
        try:
            return dict(con.execute("SELECT chave, valor FROM meta").fetchall())
        finally:
            con.close()

    def _gravar_meta(self, chave: str, valor: str | None) -> None:
        con = sqlite3.connect(str(self._db()))
        try:
            con.execute("DELETE FROM meta WHERE chave = ?", (chave,))
            if valor is not None:
                con.execute("INSERT INTO meta(chave, valor) VALUES (?, ?)", (chave, valor))
            con.commit()
        finally:
            con.close()

    def test_versao_divergente_recusada_mesmo_com_dados_iguais(self) -> None:
        self.motor.guardar("a1", "projeto", "decisao", "s", "cor verde")
        self.assertTrue(self.motor._indice_atual("projeto"))
        antes = self._meta()
        versao_antiga = "1" if VERSAO_ESQUEMA != "1" else "0"
        self._gravar_meta("versao_esquema", versao_antiga)
        depois = self._meta()
        self.assertEqual({k: v for k, v in antes.items() if k != "versao_esquema"},
                         {k: v for k, v in depois.items() if k != "versao_esquema"})
        self.assertEqual(depois["impressao_fichas"], self.motor._impressao_fichas("projeto"))

        self.assertFalse(self.motor._indice_atual("projeto"))
        with self.assertRaisesRegex(ErroValidacao, "versao_esquema"):
            IndiceMemoria(self._db(), "projeto").buscar("verde", agora=agora_utc())
        ver = self.motor.verificar("projeto", agora=agora_utc())
        self.assertFalse(ver["ok"])
        self.assertTrue(any("versao de esquema divergente" in p for p in ver["problemas"]))
        self.assertEqual(self.cli("verificar")[0], 1)

        rc, saida, erro = self.cli("buscar", "verde")
        self.assertEqual(rc, 0, erro)
        self.assertIn("a1", saida)
        self.assertEqual(self._meta()["versao_esquema"], VERSAO_ESQUEMA)
        self.assertTrue(self.motor._indice_atual("projeto"))

    def test_casos_historicos_invalidos_e_controle_atual(self) -> None:
        self.motor.guardar("a1", "projeto", "decisao", "s", "cor verde")
        historicos = [v for v in ("1", "0") if v != VERSAO_ESQUEMA][:1]
        invalidos = ["", "2.0", "3", "esquema-desconhecido"]
        for valor in [*historicos, *invalidos]:
            if valor == VERSAO_ESQUEMA:
                continue
            with self.subTest(versao=valor):
                self._gravar_meta("versao_esquema", valor)
                self.assertFalse(self.motor._indice_atual("projeto"))
                self.motor.reindexar("projeto")
                self.assertEqual(self._meta()["versao_esquema"], VERSAO_ESQUEMA)

        with self.subTest(caso="chave_versao_ausente"):
            self._gravar_meta("versao_esquema", None)
            self.assertFalse(self.motor._indice_atual("projeto"))
            self.motor.reindexar("projeto")

        with self.subTest(caso="historico_sem_ignoradas"):
            self._gravar_meta("ignoradas", None)
            self._gravar_meta("versao_esquema", historicos[0])
            self.assertFalse(self.motor._indice_atual("projeto"))
            self.motor.reindexar("projeto")
            self.assertIn("ignoradas", self._meta())

        with mock.patch.object(self.motor, "_reindexar_sem_lock") as spy:
            res = self.motor.buscar("verde", "projeto", agora=agora_utc())
            spy.assert_not_called()
        self.assertEqual(res["total"], 1)
        self.assertTrue(self.motor._indice_atual("projeto"))


class TestJsonLiteral(_Base):
    def test_json_depois_do_separador_preserva_texto_literal(self) -> None:
        rc, saida, erro = self.cli("lembrar", "--", "--json")
        self.assertEqual(rc, 0, erro)
        ficha = self.motor.obter("json", "projeto")
        self.assertEqual((ficha.id, ficha.corpo), ("json", "--json"))
        self.assertTrue(saida.startswith("guardada:"))

        rc, saida, erro = self.cli("buscar", "--", "--json")
        self.assertEqual(rc, 0, erro)
        self.assertIn('"id": "json"', saida)

        rc, saida, erro = self.cli("buscar", "--json", "--", "--json")
        self.assertEqual(rc, 0, erro)
        self.assertEqual([r["id"] for r in json.loads(saida)["resultados"]], ["json"])

    def test_json_em_posicoes_aceitas_e_casos_invalidos(self) -> None:
        for args in (
            ("--json", "listar"),
            ("listar", "--json"),
            ("lembrar", "--json", "texto entre opcoes"),
            ("lembrar", "texto depois", "--json"),
        ):
            with self.subTest(args=args):
                rc, saida, erro = self.cli(*args)
                self.assertEqual(rc, 0, erro)
                self.assertIsInstance(json.loads(saida), (dict, list))

        rc, _saida, erro = self.cli("buscar", "--", "--json", "extra")
        self.assertEqual(rc, 2)
        self.assertNotIn("Traceback", erro)

        rc, saida, erro = self.cli(
            "guardar", "--id", "lit", "--tipo", "decisao", "--origem", "s",
            "--corpo=--json", "--json",
        )
        self.assertEqual(rc, 0, erro)
        self.assertEqual(json.loads(saida)["corpo"], "--json")


if __name__ == "__main__":
    unittest.main()
