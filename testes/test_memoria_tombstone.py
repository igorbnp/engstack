"""Contraprovas P0 isoladas: nenhuma ficha real e nenhum efeito fora da fixture."""
from __future__ import annotations

import json
import shutil
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest import mock

from ferramentas.memoria.cli import cli_memoria
from ferramentas.memoria.modelo import (
    ErroNaoEncontrada,
    ErroQuarentena,
    ErroValidacao,
)
from ferramentas.memoria.motor import MotorMemoria


class TestTombstoneIntegridade(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix="engstack_tombstone_p0_")
        self.addCleanup(self.tmp.cleanup)
        # Canonicalize only the fixture root before creating paths. Production
        # code uses realpath; short Windows temp aliases must not skip mocks.
        self.root = Path(self.tmp.name).resolve()
        self.proj = self.root / "projeto"
        self.priv = self.root / "privado"
        self.motor = MotorMemoria(self.proj, self.priv)
        self.t0 = datetime(2030, 1, 1, tzinfo=timezone.utc)
        self.tomb = self.priv / "tombstones.json"
        self.origin = self.priv / "fichas" / "manter.md"

    def _guardar(self, ident, escopo="privado", *, proposta=False, expira=False):
        metodo = self.motor.propor if proposta else self.motor.guardar
        return metodo(
            ident, escopo, "decisao", "fixture", "nota de ensaio " + ident,
            agora=self.t0,
            revisar_em="2030-01-01T00:00:01Z" if expira else None,
        )

    def _preparar(self):
        self._guardar("manter")
        self._guardar("proposta", proposta=True)
        self._guardar("expiravel", expira=True)
        self._guardar("eliminar")
        self._guardar("mesmo", "projeto")
        self.backup = self.root / "backup"
        shutil.copytree(self.priv, self.backup)
        self.motor.esquecer("eliminar", agora=self.t0)
        self.tomb_valido = self.tomb.read_bytes()

    def _snapshot(self):
        # Inclui Markdown, ledger, SQLite e quaisquer auxiliares regulares.
        return {
            path.relative_to(self.priv).as_posix(): path.read_bytes()
            for path in self.priv.rglob("*")
            if path.is_file()
        }

    def test_p0_tombstone_invalido_bloqueia_todas_as_vias_sem_efeito(self):
        self._preparar()
        dados = json.loads(self.tomb_valido)
        versao_bool = json.loads(self.tomb_valido)
        versao_bool["versao"] = True
        geracao_impossivel = json.loads(self.tomb_valido)
        geracao_impossivel["entradas"][0]["geracao"] = dados["geracao"] + 1
        duplicado = json.loads(self.tomb_valido)
        duplicado["entradas"].append(duplicado["entradas"][0].copy())
        invalidos = [
            ("json", b"{corrompido"),
            ("versao", b'{"versao": 999}'),
            ("versao-bool", json.dumps(versao_bool).encode()),
            ("geracao-incoerente", json.dumps(geracao_impossivel).encode()),
            ("hash-repetido", json.dumps(duplicado).encode()),
        ]
        operacoes = [
            ("obter", lambda: self.motor.obter("manter", "privado")),
            ("buscar", lambda: self.motor.buscar("ensaio", "privado")),
            ("contexto", lambda: self.motor.contexto("ensaio", "privado")),
            ("propor", lambda: self._guardar("nova-proposta", proposta=True)),
            ("guardar", lambda: self._guardar("nova")),
            ("aprovar", lambda: self.motor.aprovar("proposta", "privado", agora=self.t0)),
            ("substituir", lambda: self.motor.substituir(
                "manter", "substituta", "privado", revisao_esperada=1,
                origem="fixture", corpo="nova nota", agora=self.t0)),
            ("expirar", lambda: self.motor.expirar("privado", agora=self.t0 + timedelta(seconds=2))),
            ("retirar", lambda: self.motor.retirar("manter", "privado")),
            ("esquecer", lambda: self.motor.esquecer("manter")),
            ("reindexar", lambda: self.motor.reindexar("privado")),
            ("restaurar", lambda: self.motor.restaurar_privado(self.backup)),
        ]
        for nome, conteudo in invalidos:
            with self.subTest(ledger=nome):
                self.tomb.write_bytes(conteudo)
                antes = self._snapshot()
                # Isola cada tentativa: ao executar na base antiga, uma falha
                # de um subteste nao pode contaminar os demais subtestes.
                for operacao, call in operacoes:
                    with self.subTest(operacao=operacao):
                        try:
                            with self.assertRaises(ErroQuarentena):
                                call()
                            self.assertEqual(self._snapshot(), antes)
                        finally:
                            # Restaurar apenas arquivos da fixture. Se existiu
                            # escrita indevida, a igualdade acima a detectou.
                            depois = self._snapshot()
                            if depois != antes:
                                for rel in depois.keys() - antes.keys():
                                    (self.priv / rel).unlink()
                                for rel, content in antes.items():
                                    path = self.priv / rel
                                    path.parent.mkdir(parents=True, exist_ok=True)
                                    path.write_bytes(content)
                self.assertEqual(self.motor.obter("mesmo", "projeto").id, "mesmo")
        # Uma guarda invalida nao deve ser corrigida silenciosamente pelo motor.
        # O operador entrega explicitamente o registro autentico recuperado.
        self.tomb.write_bytes(self.tomb_valido)
        self.assertEqual(self.motor.obter("manter", "privado").id, "manter")
        self.motor.reindexar("privado")
        r = self.motor.restaurar_privado(self.backup)
        self.assertTrue(r["ativada"])
        self.assertEqual(r["suprimidas_por_tombstone"], 1)
        with self.assertRaises(ErroNaoEncontrada):
            self.motor.obter("eliminar", "privado")

    def test_p0_esquecimento_valida_antes_de_apagar_e_preserva_em_falha_de_ledger(self):
        self._preparar()
        antes = self._snapshot()
        with mock.patch.object(self.motor, "_salvar_tombstones_privado", side_effect=OSError("fixture")):
            with self.assertRaises(OSError):
                self.motor.esquecer("manter")
        self.assertEqual(self._snapshot(), antes)
        self.assertTrue(self.origin.is_file())
        self.assertEqual(self.motor.obter("manter", "privado").id, "manter")
        # Controle positivo: esquecer valido e restore de backup pre-exclusao.
        self.motor.esquecer("manter", agora=self.t0)
        self.assertFalse(self.origin.exists())
        self.motor.reindexar("privado")
        r = self.motor.restaurar_privado(self.backup)
        self.assertEqual(r["suprimidas_por_tombstone"], 2)
        self.assertEqual(self.motor.buscar("manter", "privado")["total"], 0)

    def test_p0_ledger_valido_impede_leitura_e_reescrita_do_residuo_e_permite_retry(self):
        self._preparar()
        alvo = self.priv / "fichas" / "expiravel.md"
        bytes_antes = alvo.read_bytes()
        unlink_original = Path.unlink

        def falhar_unlink(path, *args, **kwargs):
            if path == alvo:
                raise OSError("fixture: limpeza interrompida")
            return unlink_original(path, *args, **kwargs)

        with mock.patch.object(Path, "unlink", falhar_unlink):
            with self.assertRaises(OSError):
                self.motor.esquecer("expiravel", agora=self.t0)
        self.assertEqual(alvo.read_bytes(), bytes_antes)
        # O tombstone ja deve estar gravado: nao se ressuscita durante limpeza.
        with self.assertRaises(ErroNaoEncontrada):
            self.motor.obter("expiravel", "privado")
        with self.assertRaises((ErroNaoEncontrada, ErroValidacao)):
            self.motor.retirar("expiravel", "privado")
        with self.assertRaises((ErroNaoEncontrada, ErroValidacao)):
            self.motor.substituir(
                "expiravel", "ressurreicao", "privado", revisao_esperada=1,
                origem="fixture", corpo="nova nota", agora=self.t0)
        self.motor.expirar("privado", agora=self.t0 + timedelta(seconds=2))
        self.assertEqual(alvo.read_bytes(), bytes_antes)
        # Cache anterior nao pode fornecer a ficha depois do compromisso
        # logico; reconstruir explicitamente habilita as demais buscas.
        with self.assertRaises(ErroValidacao):
            self.motor.buscar("expiravel", "privado")
        self.motor.reindexar("privado")
        self.assertEqual(self.motor.buscar("expiravel", "privado")["total"], 0)
        # Retry completa a limpeza e uma restauracao posterior tambem respeita a guarda.
        self.motor.esquecer("expiravel")
        self.assertFalse(alvo.exists())
        self.motor.restaurar_privado(self.backup)
        self.assertEqual(self.motor.buscar("expiravel", "privado")["total"], 0)

    def test_p0_diagnostico_quarentena_nao_carrega_fichas(self):
        self._preparar()
        self.tomb.write_bytes(b"{corrompido")
        antes = self._snapshot()
        with mock.patch.object(self.motor, "_listar_fichas_disco", side_effect=AssertionError("abriu fichas")):
            r = self.motor.verificar("privado")
        self.assertFalse(r["ok"])
        self.assertTrue(r["em_quarentena"])
        self.assertEqual(antes, self._snapshot())

    def test_p0_ledger_valido_antigo_nao_restaura_nem_regride(self):
        self._preparar()
        antigo = self.tomb_valido
        self.motor.esquecer("manter", agora=self.t0)
        atual = self.tomb.read_bytes()
        self.assertGreater(json.loads(atual)["geracao"], json.loads(antigo)["geracao"])
        self.tomb.write_bytes(antigo)
        antes = self._snapshot()
        with self.assertRaises(ErroQuarentena):
            self.motor.restaurar_privado(self.backup)
        self.assertEqual(antes, self._snapshot())
        for call in (
            lambda: self.motor.obter("expiravel", "privado"),
            lambda: self.motor.buscar("ensaio", "privado"),
            lambda: self.motor.contexto("ensaio", "privado"),
            lambda: self._guardar("nova"),
            lambda: self.motor.esquecer("expiravel"),
            lambda: self.motor.reindexar("privado"),
        ):
            with self.subTest(operacao=call):
                with self.assertRaises(ErroQuarentena):
                    call()
                self.assertEqual(antes, self._snapshot())
        with mock.patch.object(self.motor, "_listar_fichas_disco", side_effect=AssertionError("abriu fichas")):
            rel = self.motor.verificar("privado")
        self.assertTrue(rel["em_quarentena"])
        self.assertIsNone(rel["total_fichas"])
        self.assertEqual(antes, self._snapshot())
        self.assertEqual(self.motor.obter("mesmo", "projeto").id, "mesmo")
        # Controle positivo: operador recupera exatamente a guarda mais nova.
        self.tomb.write_bytes(atual)
        res = self.motor.restaurar_privado(self.backup)
        self.assertTrue(res["ativada"])
        self.assertEqual(res["suprimidas_por_tombstone"], 2)
        with self.assertRaises(ErroNaoEncontrada):
            self.motor.obter("manter", "privado")

    def test_p0_restauracao_revalida_geracao_apos_adquirir_trava(self):
        from contextlib import contextmanager
        from ferramentas.memoria.modelo import trava_arquivo as trava_original

        self._preparar()
        antigo = self.tomb_valido
        self.motor.esquecer("manter", agora=self.t0)
        atual = self.tomb.read_bytes()
        antes = self._snapshot()
        alvo = self.motor._caminho_lock("privado")

        @contextmanager
        def trava_com_regressao(path, **kwargs):
            with trava_original(path, **kwargs):
                if path == alvo:
                    self.tomb.write_bytes(antigo)
                yield

        with mock.patch("ferramentas.memoria.motor.trava_arquivo", trava_com_regressao):
            with self.assertRaises(ErroQuarentena):
                # Uma guarda externa recente nao autoriza substituir uma guarda
                # local que contradiz o indice; interrompe antes da troca.
                externa = self.root / "guarda-recente.json"
                externa.write_bytes(atual)
                self.motor.restaurar_privado(self.backup, tombstones_guarda=externa)
        antes["tombstones.json"] = antigo
        self.assertEqual(antes, self._snapshot())

    def test_p2_verificar_privado_nao_cria_raiz_nem_trava(self):
        self.assertFalse(self.priv.exists())
        rel = self.motor.verificar("privado")
        self.assertTrue(rel["ok"])
        self.assertEqual(rel["total_fichas"], 0)
        self.assertFalse(self.priv.exists())
        self.priv.mkdir()
        # Uma raiz existente sem lock nao pode ser lida sem coordenacao.
        antes = self._snapshot()
        with mock.patch.object(self.motor, "_listar_fichas_disco", side_effect=AssertionError("leu sem trava")):
            rel = self.motor.verificar("privado")
        self.assertFalse(rel["ok"])
        self.assertIsNone(rel["total_fichas"])
        self.assertEqual(antes, self._snapshot())

    def test_p2_verificar_nao_inicializa_trava_vazia(self):
        self.priv.mkdir()
        lock = self.priv / ".lock"
        lock.write_bytes(b"")
        antes = self._snapshot()
        with mock.patch.object(self.motor, "_listar_fichas_disco", side_effect=AssertionError("leu sem trava")):
            rel = self.motor.verificar("privado")
        self.assertFalse(rel["ok"])
        self.assertIsNone(rel["total_fichas"])
        self.assertEqual(antes, self._snapshot())

    def test_p0_geracao_em_caminho_com_espaco_e_caracteres_uri(self):
        self.priv = self.root / "privado espaço # 50%"
        self.motor = MotorMemoria(self.proj, self.priv)
        self.tomb = self.priv / "tombstones.json"
        self._guardar("um")
        self._guardar("dois")
        self.motor.esquecer("um", agora=self.t0)
        antigo = self.tomb.read_bytes()
        self.motor.esquecer("dois", agora=self.t0)
        self.assertTrue(self.motor.verificar("privado")["ok"])
        self.tomb.write_bytes(antigo)
        antes = self._snapshot()
        with self.assertRaises(ErroQuarentena):
            self.motor.reindexar("privado")
        self.assertEqual(antes, self._snapshot())

    def test_p0_diagnostico_de_cache_antigo_nao_consulta_linhas(self):
        from ferramentas.memoria.indice import IndiceMemoria

        self._preparar()
        alvo = self.origin
        unlink_original = Path.unlink

        def interromper(path, *args, **kwargs):
            if path == alvo:
                raise OSError("fixture: limpeza interrompida")
            return unlink_original(path, *args, **kwargs)

        with mock.patch.object(Path, "unlink", interromper):
            with self.assertRaises(OSError):
                self.motor.esquecer("manter", agora=self.t0)
        antes = self._snapshot()
        with mock.patch.object(IndiceMemoria, "listar_hashes", side_effect=AssertionError("leu cache antigo")), \
             mock.patch.object(IndiceMemoria, "buscar", side_effect=AssertionError("consultou cache antigo")):
            rel = self.motor.verificar("privado")
        self.assertFalse(rel["ok"])  # residuo em disco
        self.assertTrue(any("geracao" in aviso for aviso in rel["avisos"]))
        self.assertEqual(antes, self._snapshot())
        self.motor.esquecer("manter", agora=self.t0)
        self.assertTrue(self.motor.verificar("privado")["ok"])

    def test_p0_cache_ilegivel_nao_substitui_guarda_nem_impede_reconstrucao(self):
        self._preparar()
        db = self.motor._caminho_db("privado")
        guarda = self.tomb.read_bytes()
        db.write_bytes(b"fixture de indice ilegivel")
        # A prova da geracao se perdeu no cache. A guarda autentica ainda
        # protege as exclusoes e o proprio cache continua reconstruivel.
        self.motor.reindexar("privado")
        self.assertEqual(guarda, self.tomb.read_bytes())
        with self.assertRaises(ErroNaoEncontrada):
            self.motor.obter("eliminar", "privado")
        self.assertTrue(self.motor.verificar("privado")["ok"])

    def test_p0_ausencia_ledger_com_geracao_conhecida_nao_vira_zero(self):
        self._preparar()
        self.tomb.unlink()
        antes = self._snapshot()
        with self.assertRaises(ErroQuarentena):
            self.motor.obter("manter", "privado")
        with self.assertRaises(ErroQuarentena):
            self.motor.reindexar("privado")
        with self.assertRaises(ErroQuarentena):
            self.motor.esquecer("manter")
        with self.assertRaises(ErroQuarentena):
            self.motor.restaurar_privado(self.backup)
        self.assertEqual(antes, self._snapshot())

    def test_p0_revalida_tombstone_sob_trava(self):
        from contextlib import contextmanager
        from ferramentas.memoria.modelo import trava_arquivo as trava_original

        self._preparar()
        alvo = self.motor._caminho_lock("privado")

        @contextmanager
        def trava_com_corrupcao(path):
            with trava_original(path):
                if path == alvo:
                    self.tomb.write_bytes(b"{corrompido durante espera")
                yield

        for call in (
            lambda: self.motor.obter("manter", "privado"),
            lambda: self.motor.buscar("manter", "privado"),
            lambda: self.motor.esquecer("manter"),
        ):
            with self.subTest(operacao=call):
                self.tomb.write_bytes(self.tomb_valido)
                antes = self._snapshot()
                with mock.patch("ferramentas.memoria.motor.trava_arquivo", trava_com_corrupcao):
                    with self.assertRaises(ErroQuarentena):
                        call()
                # A unica mudanca e a corrupcao deliberada no ledger.
                antes["tombstones.json"] = b"{corrompido durante espera"
                self.assertEqual(antes, self._snapshot())

    def test_p0_cli_quarentena_e_controle_positivo(self):
        from contextlib import redirect_stdout, redirect_stderr
        from io import StringIO
        self._preparar()
        self.tomb.write_bytes(b"{corrompido")
        antes = self._snapshot()
        base = ["--raiz", str(self.proj), "--privado", str(self.priv), "--json"]
        for args in (["buscar", "ensaio", "--escopo", "privado"],
                     ["esquecer", "--id", "manter", "--escopo", "privado"],
                     ["reindexar", "--escopo", "privado"]):
            with self.subTest(cmd=args[0]):
                buf, err = StringIO(), StringIO()
                with redirect_stdout(buf), redirect_stderr(err):
                    rc = cli_memoria(base + args)
                self.assertEqual(rc, 2)
                self.assertIn("QUARENTENA", err.getvalue())
                self.assertEqual(buf.getvalue(), "")
                self.assertNotIn("nota de ensaio", err.getvalue())
                self.assertEqual(antes, self._snapshot())
        self.tomb.write_bytes(self.tomb_valido)
        buf = StringIO()
        with redirect_stdout(buf):
            rc = cli_memoria(base + ["buscar", "manter", "--escopo", "privado"])
        self.assertEqual(rc, 0)
        self.assertEqual(json.loads(buf.getvalue())["total"], 1)
