"""Contraprovas de integridade da ficha duravel, somente com registros sinteticos."""
from __future__ import annotations

import json
import multiprocessing as mp
import os
import subprocess
import sys
import tempfile
import unittest
from contextlib import contextmanager, redirect_stderr, redirect_stdout
from io import StringIO
from pathlib import Path
from unittest import mock

from ferramentas.memoria import (
    ErroConflitoCAS,
    ErroMemoria,
    ErroValidacao,
    FichaTarefa,
    carregar_ficha_tarefa,
    cli_memoria,
    salvar_ficha_tarefa,
)
from ferramentas.memoria import ficha_tarefa as impl

ROOT = Path(__file__).resolve().parent.parent


def _cli_args(root: Path, *args: str) -> list[str]:
    return ["--raiz", str(root / "projeto"), "--privado", str(root / "privado"),
            "--json", "tarefa", *args]


def _concorrente(root: str, path: str, chave: str, barreira, fila) -> None:
    """Intercala dois processos na entrada do lock REAL, sem falsificar I/O."""
    original = impl.trava_arquivo

    @contextmanager
    def lock_com_barreira(alvo, *args, **kwargs):
        barreira.wait(timeout=15)
        with original(alvo, *args, **kwargs):
            yield

    out, err = StringIO(), StringIO()
    try:
        with mock.patch.object(impl, "trava_arquivo", lock_com_barreira):
            with redirect_stdout(out), redirect_stderr(err):
                rc = cli_memoria(_cli_args(Path(root), "efeito", "--arquivo", path,
                                           "--chave", chave, "--descricao", "efeito " + chave))
        fila.put((chave, rc, out.getvalue(), err.getvalue()))
    except Exception as exc:
        fila.put((chave, -1, "", type(exc).__name__))


def _morre_ao_trocar(root: str, path: str, chave: str, depois: bool) -> None:
    """Termina somente o processo descartavel na fronteira de commit."""
    original = os.replace

    def trocar(origem, destino, *args, **kwargs):
        if Path(destino) != Path(path):
            return original(origem, destino, *args, **kwargs)
        if depois:
            original(origem, destino, *args, **kwargs)
        os._exit(83)

    with mock.patch.object(os, "replace", trocar):
        cli_memoria(_cli_args(Path(root), "efeito", "--arquivo", path,
                              "--chave", chave, "--descricao", "efeito confirmado"))
    raise AssertionError("troca atomica nao executada")


def _ficha() -> FichaTarefa:
    return FichaTarefa(tarefa="lab", objetivo="Preservar efeitos confirmados",
                      restricao="Somente dados sinteticos", base_git="abc1234",
                      estado="em_andamento", proxima_acao="Registrar efeito")


class TestFichaIntegridade(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory(prefix="ficha integridade ")
        self.addCleanup(self.tmp.cleanup)
        # Canonicalize only the fixture root before creating paths. Production
        # code uses realpath; short Windows temp aliases must not skip mocks.
        self.root = Path(self.tmp.name).resolve()
        self.path = self.root / "tarefa.json"
        salvar_ficha_tarefa(self.path, _ficha())

    def cli(self, *args: str) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [sys.executable, "-B", str(ROOT / "engstack.py"), "memoria",
             *_cli_args(self.root, *args)],
            capture_output=True, encoding="utf-8", timeout=20,
        )

    def efeito(self, key: str, desc: str = "efeito confirmado"):
        return self.cli("efeito", "--arquivo", str(self.path),
                        "--chave", key, "--descricao", desc)

    def test_cas_recusa_escritor_obsoleto_e_permite_retentativa(self) -> None:
        a = carregar_ficha_tarefa(self.path)
        b = carregar_ficha_tarefa(self.path)
        a.registrar_efeito("a", "primeiro")
        b.registrar_efeito("b", "segundo")
        salvar_ficha_tarefa(self.path, a)
        before = self.path.read_bytes()
        with self.assertRaisesRegex(ErroConflitoCAS, "releia|revisao"):
            salvar_ficha_tarefa(self.path, b)
        self.assertEqual(self.path.read_bytes(), before)
        b = carregar_ficha_tarefa(self.path)
        b.registrar_efeito("b", "segundo")
        salvar_ficha_tarefa(self.path, b)
        final = carregar_ficha_tarefa(self.path)
        self.assertEqual(final.revisao, 3)
        self.assertEqual([e["chave"] for e in final.efeitos_realizados], ["a", "b"])

    def test_recriar_cli_recusa_sem_apagar_efeito_confirmado(self) -> None:
        self.assertEqual(self.efeito("a").returncode, 0)
        before = self.path.read_bytes()
        result = self.cli("criar", "--arquivo", str(self.path), "--tarefa", "nova",
                          "--objetivo", "Teste", "--restricao", "Somente laboratorio",
                          "--base-git", "abc1234", "--proxima-acao", "Nenhuma")
        self.assertNotEqual(result.returncode, 0, result.stdout)
        self.assertEqual(result.stdout, "")
        self.assertIn("ja existe", result.stderr)
        self.assertEqual(self.path.read_bytes(), before)
        with self.assertRaises(ErroConflitoCAS):
            salvar_ficha_tarefa(self.path, _ficha())
        self.assertEqual(self.path.read_bytes(), before)

    def test_concorrencia_de_dois_processos_cli_preserva_confirmacoes(self) -> None:
        # No pin defeituoso, ambos leem rev1 ANTES da barreira/lock e ambos
        # afirmam sucesso, perdendo um registro. No candidato, leitura sob lock.
        ctx = mp.get_context("spawn")
        fila = ctx.Queue()
        barreira = ctx.Barrier(2)
        processos = [ctx.Process(target=_concorrente,
                       args=(str(self.root), str(self.path), key, barreira, fila))
                     for key in ("a", "b")]
        try:
            for p in processos:
                p.start()
            resultados = [fila.get(timeout=25) for _ in processos]
            for p in processos:
                p.join(timeout=10)
                self.assertEqual(p.exitcode, 0)
            for key, rc, out, err in resultados:
                self.assertEqual(rc, 0, (key, rc, err))
                self.assertTrue(json.loads(out)["novo"])
            final = carregar_ficha_tarefa(self.path)
            self.assertEqual({e["chave"] for e in final.efeitos_realizados}, {"a", "b"})
            self.assertEqual(final.revisao, 3)
        finally:
            for p in processos:
                if p.is_alive():
                    p.terminate()
                    p.join()
            fila.close()
            fila.join_thread()

    def test_revisao_avanca_para_metadados_e_noop_preserva_bytes(self) -> None:
        a = carregar_ficha_tarefa(self.path)
        b = carregar_ficha_tarefa(self.path)
        bytes_originais = self.path.read_bytes()
        salvar_ficha_tarefa(self.path, a)
        self.assertEqual(self.path.read_bytes(), bytes_originais)
        a.proxima_acao = "Outra acao"
        salvar_ficha_tarefa(self.path, a)
        self.assertEqual(a.revisao, 2)
        self.assertEqual(carregar_ficha_tarefa(self.path).proxima_acao, "Outra acao")
        b.proxima_acao = "Acao obsoleta"
        with self.assertRaises(ErroConflitoCAS):
            salvar_ficha_tarefa(self.path, b)
        a.registrar_efeito("a", "primeiro")
        salvar_ficha_tarefa(self.path, a)
        self.assertEqual(carregar_ficha_tarefa(self.path).revisao, 3)

    def test_cas_nao_remove_registros_confirmados(self) -> None:
        self.assertEqual(self.efeito("a").returncode, 0)
        before = self.path.read_bytes()
        a = carregar_ficha_tarefa(self.path)
        a.efeitos_realizados.clear()
        a.idempotencia.clear()
        a.revisao += 1
        with self.assertRaises(ErroConflitoCAS):
            salvar_ficha_tarefa(self.path, a)
        self.assertEqual(self.path.read_bytes(), before)
        a = carregar_ficha_tarefa(self.path)
        a.idempotencia.clear()
        with self.assertRaises(ErroConflitoCAS):
            salvar_ficha_tarefa(self.path, a)
        self.assertEqual(self.path.read_bytes(), before)

    def test_falha_io_nao_confirma_efeito_nem_atualiza_base(self) -> None:
        a = carregar_ficha_tarefa(self.path)
        a.registrar_efeito("a", "primeiro")
        before = self.path.read_bytes()
        with mock.patch.object(impl, "escrever_atomico", side_effect=OSError("falha sintetica")):
            with self.assertRaises(ErroMemoria):
                salvar_ficha_tarefa(self.path, a)
            out, err = StringIO(), StringIO()
            with redirect_stdout(out), redirect_stderr(err):
                rc = cli_memoria(_cli_args(self.root, "efeito", "--arquivo", str(self.path),
                                           "--chave", "b", "--descricao", "segundo"))
            self.assertEqual(rc, 1)
            self.assertEqual(out.getvalue(), "")
            self.assertIn("releia", err.getvalue())
        self.assertEqual(self.path.read_bytes(), before)
        salvar_ficha_tarefa(self.path, a)
        self.assertEqual(carregar_ficha_tarefa(self.path).revisao, 2)

    def test_morte_antes_e_depois_da_troca_preserva_estado_e_deduplica(self) -> None:
        ctx = mp.get_context("spawn")
        before = self.path.read_bytes()
        for depois in (False, True):
            with self.subTest(depois=depois):
                proc = ctx.Process(target=_morre_ao_trocar,
                                   args=(str(self.root), str(self.path), "a", depois))
                proc.start()
                try:
                    proc.join(timeout=15)
                    self.assertEqual(proc.exitcode, 83)
                finally:
                    if proc.is_alive():
                        proc.terminate()
                        proc.join()
                data = carregar_ficha_tarefa(self.path)
                if not depois:
                    self.assertEqual(self.path.read_bytes(), before)
                    self.assertEqual(data.revisao, 1)
                else:
                    self.assertEqual(data.revisao, 2)
                    self.assertEqual([e["chave"] for e in data.efeitos_realizados], ["a"])
        committed = self.path.read_bytes()
        proc = self.efeito("a")
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertFalse(json.loads(proc.stdout)["novo"])
        self.assertEqual(self.path.read_bytes(), committed)
        self.assertEqual(self.efeito("b").returncode, 0)
        self.assertEqual(carregar_ficha_tarefa(self.path).revisao, 3)

    def test_versao_e_revisao_com_tipo_invalido_sao_recusadas(self) -> None:
        for campo, valor in (("versao_esquema", "1"), ("versao_esquema", True),
                             ("revisao", "1"), ("revisao", True)):
            with self.subTest(campo=campo, valor=valor):
                d = _ficha().para_dict()
                d[campo] = valor
                self.path.write_text(json.dumps(d), encoding="utf-8")
                before = self.path.read_bytes()
                self.assertNotEqual(self.efeito("a").returncode, 0)
                self.assertEqual(self.path.read_bytes(), before)

    def test_versao_futura_nao_pode_ser_regravada(self) -> None:
        obj = _ficha().para_dict()
        obj["versao_esquema"] = 2
        obj["campo_futuro"] = "preservar"
        self.path.write_text(json.dumps(obj), encoding="utf-8")
        before = self.path.read_bytes()
        with self.assertRaises(ErroValidacao):
            carregar_ficha_tarefa(self.path)
        rc = self.efeito("a")
        self.assertNotEqual(rc.returncode, 0, rc.stdout)
        self.assertEqual(rc.stdout, "")
        self.assertEqual(self.path.read_bytes(), before)

    def test_v1_sem_metadado_de_versao_permanece_legivel(self) -> None:
        obj = _ficha().para_dict()
        del obj["versao_esquema"]
        self.path.write_text(json.dumps(obj), encoding="utf-8")
        self.assertEqual(carregar_ficha_tarefa(self.path).versao_esquema, 1)
        rc = self.efeito("a")
        self.assertEqual(rc.returncode, 0, rc.stderr)
        self.assertEqual(carregar_ficha_tarefa(self.path).revisao, 2)


if __name__ == "__main__":
    unittest.main()
