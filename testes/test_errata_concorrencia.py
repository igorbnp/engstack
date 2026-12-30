"""Contraprovas: registro Errata sintetico, processos e falhas locais limitados."""
from __future__ import annotations

import json
import multiprocessing
import os
from pathlib import Path
import sys
import tempfile
import time
import unittest
from unittest import mock

from ferramentas.memoria.modelo import trava_arquivo
from ferramentas.qualidade import errata


def registrar(registro, identificador, titulo="contraprova sintetica"):
    return errata.registrar_errata(
        registro, id=identificador, titulo=titulo,
        commit_defeituoso="123456789abc", teste_path="repro.py",
        argv=[sys.executable, "-B", "repro.py"],
        base_dir=Path(registro).parent,
    )


def worker(registro, identificador, titulo):
    # Atrasa depois da leitura para reproduzir a janela de read-modify-write
    # sem simular a gravacao: cada worker e um processo independente.
    original = errata._carregar_registro

    def carregar_devagar(path):
        valor = original(path)
        time.sleep(0.015)
        return valor

    try:
        with mock.patch.object(errata, "_carregar_registro", carregar_devagar):
            registro_novo = registrar(registro, identificador, titulo)
        return ("ok", registro_novo["id"])
    except errata.ErrataError:
        return ("recusado", identificador)
    except OSError:
        return ("io", identificador)


def hold_lock(lock, ready, release):
    with trava_arquivo(Path(lock)):
        ready.set()
        release.wait(timeout=10)


def interromper_antes_de_trocar(registro, ready):
    # Processo filho pausa imediatamente antes da publicacao do temp
    # completo. A interrupcao e real, mas apenas nesta fixture.
    def pausar(src, dst):
        ready.set()
        # Sem seguranca de Event/Condition compartilhada durante o kill:
        # um processo morto pode deixar waiters/semáforos da fixture presos.
        time.sleep(10)
        raise TimeoutError("fixture de interrupcao")

    with mock.patch.object(errata.os, "replace", pausar):
        registrar(registro, "antes-kill")


class TestErrataConcorrencia(unittest.TestCase):
    def setUp(self):
        self.fixture = tempfile.TemporaryDirectory(prefix="engstack_errata_")
        self.addCleanup(self.fixture.cleanup)
        self.root = Path(self.fixture.name)
        self.reg = self.root / "registro.json"
        (self.root / "repro.py").write_text("print(1)\n", encoding="utf-8")
        self.primeiros = [registrar(self.reg, "base-1"), registrar(self.reg, "base-2")]

    def ler(self):
        return json.loads(self.reg.read_bytes())["entradas"]

    def _rodar_processos(self, ids):
        ctx = multiprocessing.get_context("spawn")
        with ctx.Pool(processes=8) as pool:
            args = [(str(self.reg), eid, f"fixture {i}") for i, eid in enumerate(ids)]
            return pool.starmap_async(worker, args, chunksize=1).get(timeout=30)

    def test_80_escritas_independentes_preservam_todas_as_entradas(self):
        ids = [f"concurrent-{i:03}" for i in range(80)]
        res = self._rodar_processos(ids)
        dados = self.ler()
        esperados = {"base-1", "base-2", *ids}
        achados = {e["id"] for e in dados}
        aceitos = sum(resultado == "ok" for resultado, _ in res)
        # O resumo da linha de base preserva se a perda foi silenciosa.
        diagnostico = f"aceitos={aceitos}/80 entradas={len(dados)}/82 ausentes={len(esperados-achados)}"
        # "recusado" = trava ocupada alem do prazo; "io" = falha do sistema de arquivos.
        diagnostico += f" motivos={sorted({r for r, _ in res if r != 'ok'})}"
        self.assertEqual(aceitos, 80, diagnostico)
        self.assertEqual(achados, esperados, diagnostico)
        self.assertEqual(len(dados), 82, diagnostico)
        self.assertEqual(dados[:2], self.primeiros)
        self.assertEqual(errata.verificar_integridade_errata(self.reg)["veredito"], "INTEGRO")

    def test_conflitos_mesmo_id_um_vencedor_e_recusa_preserva_bytes(self):
        res = self._rodar_processos(["mesmo-id"] * 16)
        aceitos = sum(resultado == "ok" for resultado, _ in res)
        recusados = sum(resultado == "recusado" for resultado, _ in res)
        self.assertEqual((aceitos, recusados), (1, 15))
        dados = self.ler()
        self.assertEqual(len(dados), 3)
        self.assertEqual(dados[:2], self.primeiros)
        antes = self.reg.read_bytes()
        with self.assertRaises(errata.ErrataError):
            registrar(self.reg, "mesmo-id", "outra contraprova")
        self.assertEqual(self.reg.read_bytes(), antes)
        self.assertEqual(errata.verificar_integridade_errata(self.reg)["veredito"], "INTEGRO")

    def test_lock_ocupado_recusa_em_prazo_sem_alterar_registro(self):
        ctx = multiprocessing.get_context("spawn")
        lock = self.reg.with_name(f".{self.reg.name}.lock")
        ready, release = ctx.Event(), ctx.Event()
        proc = ctx.Process(target=hold_lock, args=(str(lock), ready, release))
        proc.start()
        try:
            self.assertTrue(ready.wait(8), "processo nao adquiriu lock")
            antes = self.reg.read_bytes()
            inicio = time.monotonic()
            with mock.patch.object(errata, "_REGISTRY_LOCK_TIMEOUT_S", 0.15, create=True):
                with self.assertRaises(errata.ErrataError):
                    registrar(self.reg, "ocupado")
            self.assertLess(time.monotonic() - inicio, 3)
            self.assertEqual(self.reg.read_bytes(), antes)
        finally:
            release.set()
            proc.join(5)
            if proc.is_alive():
                proc.terminate()
                proc.join(5)
        self.assertEqual(proc.exitcode, 0)
        registrar(self.reg, "depois-lock")
        self.assertEqual(len(self.ler()), 3)

    def test_falha_pre_commit_e_interrupcao_preservam_bytes_e_retry(self):
        antes = self.reg.read_bytes()
        for falha in (OSError("fixture replace recusado"), KeyboardInterrupt("fixture")):
            with self.subTest(falha=type(falha).__name__):
                with mock.patch("ferramentas.qualidade.errata.os.replace", side_effect=falha):
                    with self.assertRaises(type(falha)):
                        registrar(self.reg, "interrompido-" + type(falha).__name__)
                self.assertEqual(self.reg.read_bytes(), antes)
                self.assertEqual(list(self.root.glob(".registro.json.*.tmp")), [])
        registrar(self.reg, "depois")
        self.assertEqual(len(self.ler()), 3)

    def test_fsync_do_temporario_recusado_nao_publica(self):
        antes = self.reg.read_bytes()
        with mock.patch("ferramentas.qualidade.errata.os.fsync", side_effect=OSError("fixture fsync")):
            with self.assertRaises(OSError):
                registrar(self.reg, "sync-falhou")
        self.assertEqual(self.reg.read_bytes(), antes)
        self.assertEqual(list(self.root.glob(".registro.json.*.tmp")), [])
        registrar(self.reg, "sync-ok")
        self.assertEqual(len(self.ler()), 3)

    def test_processo_interrompido_antes_de_replace_recupera_sem_perda(self):
        ctx = multiprocessing.get_context("spawn")
        ready = ctx.Event()
        antes = self.reg.read_bytes()
        filho = ctx.Process(target=interromper_antes_de_trocar, args=(str(self.reg), ready))
        filho.start()
        try:
            limite = time.monotonic() + 8
            while filho.is_alive() and not ready.is_set() and time.monotonic() < limite:
                ready.wait(0.05)
            self.assertTrue(ready.is_set(), "filho nao chegou ao ponto pre-commit")
            self.assertEqual(self.reg.read_bytes(), antes)
            filho.terminate()
            filho.join(5)
            self.assertFalse(filho.is_alive())
            self.assertNotEqual(filho.exitcode, 0)
            self.assertEqual(self.reg.read_bytes(), antes)
            # Arquivo temporario orfao nao e a versao autoritativa;
            # lock do processo encerrado foi liberado pelo SO.
            registrar(self.reg, "antes-kill")
            self.assertEqual(len(self.ler()), 3)
            self.assertEqual(errata.verificar_integridade_errata(self.reg)["veredito"], "INTEGRO")
        finally:
            if filho.is_alive():
                filho.terminate()
                filho.join(5)

    def test_origem_malformada_e_hardlink_sao_recusados_sem_mutacao(self):
        antes = self.reg.read_bytes()
        alias = self.root / "alias.json"
        try:
            os.link(self.reg, alias)
        except (OSError, NotImplementedError):
            self.skipTest("sistema de arquivos nao suporta hardlinks")
        with self.assertRaises(errata.ErrataError):
            registrar(alias, "hardlink")
        self.assertEqual(self.reg.read_bytes(), antes)
        self.assertEqual(alias.read_bytes(), antes)
        alias.unlink()
        self.reg.write_bytes(b"{fixture malformada")
        with self.assertRaises(errata.ErrataError):
            registrar(self.reg, "corrompido")
        self.assertEqual(self.reg.read_bytes(), b"{fixture malformada")

    def test_limite_exato_do_leitor_recusa_acrescimo_sem_trocar_bytes(self):
        dados = json.loads(self.reg.read_bytes())
        # Metadados benignos já admitidos pelo leitor, com strings individuais
        # menores que seu limite. Acentos tornam a contagem de bytes relevante.
        dados["notas_fixture"] = [""] * 64

        def serializar():
            return (json.dumps(dados, ensure_ascii=False, indent=2) + "\n").encode("utf-8")

        restante = 5 * 1024 * 1024 - len(serializar())
        quota, sobra = divmod(restante, len(dados["notas_fixture"]))
        for index in range(len(dados["notas_fixture"])):
            nbytes = quota + (index < sobra)
            dados["notas_fixture"][index] = "é" * (nbytes // 2) + "x" * (nbytes % 2)
        antes = serializar()
        self.assertEqual(len(antes), 5 * 1024 * 1024)
        self.reg.write_bytes(antes)
        self.assertEqual(errata.verificar_integridade_errata(self.reg)["veredito"], "INTEGRO")
        with mock.patch.object(errata.os, "replace", wraps=errata.os.replace) as replace:
            with self.assertRaisesRegex(errata.ErrataError, "bytes"):
                registrar(self.reg, "excede-teto")
            replace.assert_not_called()
        self.assertEqual(self.reg.read_bytes(), antes)
        self.assertEqual(errata.verificar_integridade_errata(self.reg)["veredito"], "INTEGRO")
        self.assertEqual(list(self.root.glob(".registro.json.*.tmp")), [])

    def test_origem_schema_invalido_nao_recebe_acrescimo(self):
        original = json.loads(self.reg.read_bytes())
        for mutacao in ("entrada-null", "digest", "duplicado", "versao", "id",
                        "status", "hash-teste", "expectativa"):
            with self.subTest(mutacao=mutacao):
                dados = json.loads(json.dumps(original))
                if mutacao == "entrada-null":
                    dados["entradas"].append(None)
                elif mutacao == "digest":
                    dados["entradas"][0]["digest"] = "0" * 64
                elif mutacao == "duplicado":
                    dados["entradas"].append(dados["entradas"][0].copy())
                elif mutacao == "versao":
                    dados["versao"] = True
                else:
                    # Digest recomposto: teste do schema, não só do hash.
                    entrada = dados["entradas"][0]
                    if mutacao == "id":
                        entrada.pop("id")
                    elif mutacao == "status":
                        entrada["status"] = "desconhecida"
                    elif mutacao == "hash-teste":
                        entrada["contraprova"]["teste_sha256"] = "curto"
                    elif mutacao == "expectativa":
                        entrada["contraprova"]["esperado_depois"] = "fail"
                    entrada["digest"] = errata._calcular_digest(entrada)
                antes = (json.dumps(dados, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
                self.reg.write_bytes(antes)
                self.assertEqual(errata.verificar_integridade_errata(self.reg)["veredito"], "RECUSADO")
                with mock.patch.object(errata.os, "replace", wraps=errata.os.replace) as replace:
                    with self.assertRaises(errata.ErrataError):
                        registrar(self.reg, "nao-regravar")
                    replace.assert_not_called()
                self.assertEqual(self.reg.read_bytes(), antes)

    def test_metadados_admitidos_permanecem_em_acrescimo_valido(self):
        dados = json.loads(self.reg.read_bytes())
        dados["notas_fixture"] = ["ação sintética"]
        self.reg.write_text(json.dumps(dados, ensure_ascii=False), encoding="utf-8")
        registrar(self.reg, "acrescimo-valido")
        self.assertEqual(json.loads(self.reg.read_bytes())["notas_fixture"], dados["notas_fixture"])
        self.assertEqual(errata.verificar_integridade_errata(self.reg)["veredito"], "INTEGRO")

    def test_validar_bytes_finais_recusa_argv_incompativel_com_leitor(self):
        antes = self.reg.read_bytes()
        with mock.patch.object(errata.os, "replace", wraps=errata.os.replace) as replace:
            with self.assertRaises(errata.ErrataError):
                errata.registrar_errata(
                    self.reg, id="argv-invalido", titulo="fixture",
                    commit_defeituoso="123456789abc", teste_path="repro.py",
                    argv=["\u200b"], base_dir=self.root,
                )
            replace.assert_not_called()
        self.assertEqual(self.reg.read_bytes(), antes)
        self.assertEqual(errata.verificar_integridade_errata(self.reg)["veredito"], "INTEGRO")

    def test_durabilidade_incerta_apos_replace_informa_commit_e_nao_regrava(self):
        # Falha do sync de diretorio DEPOIS do ponto de publicacao. Nao
        # afirmar que os bytes anteriores permanecem: reconciliar por ID.
        with mock.patch.object(errata, "_sincronizar_diretorio", side_effect=OSError("fixture"), create=True):
            with self.assertRaisesRegex(errata.ErrataError, "durabilidade"):
                registrar(self.reg, "incerto")
        self.assertEqual(self.ler()[-1]["id"], "incerto")
        antes = self.reg.read_bytes()
        with self.assertRaises(errata.ErrataError):
            registrar(self.reg, "incerto")
        self.assertEqual(self.reg.read_bytes(), antes)
        self.assertEqual(errata.verificar_integridade_errata(self.reg)["veredito"], "INTEGRO")


if __name__ == "__main__":
    unittest.main()
