"""Testes completos do motor definitivo de memoria (Etapa 3)."""
from __future__ import annotations

import json
import os
import re
import shutil
import sqlite3
import sys
import tempfile
import threading
import unicodedata
import unittest
from contextlib import redirect_stdout
from datetime import datetime, timedelta, timezone
from io import StringIO
from pathlib import Path
from unittest import mock

RAIZ_ENGSTACK = Path(__file__).resolve().parent.parent
if str(RAIZ_ENGSTACK) not in sys.path:
    sys.path.insert(0, str(RAIZ_ENGSTACK))

from ferramentas.memoria import (
    ErroConflitoCAS,
    ErroNaoEncontrada,
    ErroQuarentena,
    ErroSegredo,
    ErroValidacao,
    Ficha,
    FichaTarefa,
    MotorMemoria,
    carregar_ficha_tarefa,
    cli_memoria,
    formatar_iso_utc,
    hash_id,
    salvar_ficha_tarefa,
    suporta_fts5,
)
from ferramentas.memoria.modelo import ESCOPOS, TIPOS, validar_id


def _ts(base: datetime, *, horas: int = 0, minutos: int = 0) -> str:
    return formatar_iso_utc(base + timedelta(hours=horas, minutes=minutos))


class TestModeloEYaml(unittest.TestCase):
    def test_roundtrip_yaml_bom_crlf_e_listas(self) -> None:
        bruto = (
            "\ufeff---\r\n"
            "id: dec-001\r\n"
            "escopo: projeto\r\n"
            "tipo: decisao\r\n"
            "estado: ativa\r\n"
            "origem: sessao:t1\r\n"
            "criado_em: 2026-01-01T10:00:00Z\r\n"
            "revisao: 2\r\n"
            'titulo: "Decisao: usar stdlib"\r\n'
            "tags:\r\n"
            "  - memoria\r\n"
            "  - offline\r\n"
            "---\r\n\r\n"
            "Corpo da ficha com acento: decisão.\r\n"
        )
        ficha = Ficha.de_markdown(bruto, verificar_segredos=True)
        self.assertEqual(ficha.id, "dec-001")
        self.assertEqual(ficha.revisao, 2)
        self.assertEqual(ficha.titulo, "Decisao: usar stdlib")
        self.assertEqual(ficha.tags, ("memoria", "offline"))
        md = ficha.para_markdown()
        self.assertNotIn("\r", md)
        ficha2 = Ficha.de_markdown(md, verificar_segredos=True)
        self.assertEqual(ficha, ficha2)

    def test_rejeita_campos_invalidos_e_data_sem_fuso(self) -> None:
        base = dict(
            id="ok-1",
            escopo="projeto",
            tipo="decisao",
            estado="ativa",
            origem="sessao:t",
            criado_em="2026-01-01T00:00:00Z",
            revisao=1,
            corpo="texto",
        )
        with self.assertRaises(ErroValidacao):
            Ficha(**{**base, "id": "../escape"}).validar()
        with self.assertRaises(ErroValidacao):
            Ficha(**{**base, "criado_em": "2026-01-01T00:00:00"}).validar()
        with self.assertRaises(ErroValidacao):
            Ficha(**{**base, "revisao": 0}).validar()
        with self.assertRaises(ErroValidacao):
            Ficha(**{**base, "substitui": "ok-1"}).validar()

    def test_rejeita_segredos_sem_ecoar_valor(self) -> None:
        # Montado dinamicamente para nao deixar padroes literais no codigo fonte
        segredo = "ghp_" + "A1b2C3d4E5f6G7h8I9j0K1l2M3n4O5p6"
        ficha = Ficha(
            id="seg-1",
            escopo="projeto",
            tipo="armadilha",
            estado="ativa",
            origem="sessao:t",
            criado_em="2026-01-01T00:00:00Z",
            revisao=1,
            corpo=f"Nao grave token {segredo} aqui",
        )
        with self.assertRaises(ErroSegredo) as ctx:
            ficha.validar(verificar_segredos=True)
        self.assertNotIn(segredo, str(ctx.exception))


class TestCicloDefinitivoMemoria(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = Path(tempfile.mkdtemp(prefix="engstack_mem_")).resolve()
        self.raiz_proj = self.tmp / "projeto"
        self.raiz_priv = self.tmp / "privado"
        self.t0 = datetime(2026, 5, 1, 12, 0, 0, tzinfo=timezone.utc)
        self.motor = MotorMemoria(self.raiz_proj, self.raiz_priv)

    def tearDown(self) -> None:
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_ciclo_completo_projeto_e_privado_sem_ressurreicao(self) -> None:
        # 1) Propor -> ainda nao aparece em buscar ativa
        f_prop = self.motor.propor(
            "dec-arquitetura",
            "projeto",
            "decisao",
            "sessao:a",
            "Usar indices SQLite separados por escopo para evitar vazamento.",
            titulo="Indices separados",
            tags=["sqlite", "seguranca"],
            agora=self.t0,
        )
        self.assertEqual(f_prop.estado, "proposta")
        self.assertEqual(f_prop.revisao, 1)
        self.assertEqual(self.motor.buscar("sqlite", "projeto", agora=self.t0)["total"], 0)

        # 2) Aprovar -> aparece em buscar e contexto
        f_aprov = self.motor.aprovar("dec-arquitetura", "projeto", revisao_esperada=1, agora=self.t0)
        self.assertEqual(f_aprov.estado, "ativa")
        self.assertEqual(f_aprov.revisao, 2)
        busca = self.motor.buscar("sqlite", "projeto", agora=self.t0)
        self.assertEqual(busca["total"], 1)
        self.assertEqual(busca["resultados"][0]["id"], "dec-arquitetura")
        if suporta_fts5():
            self.assertEqual(busca["modo_indice"], "fts5")

        # 3) Contexto respeita orcamento de fichas e tokens
        for i in range(6):
            self.motor.guardar(
                f"proc-{i}",
                "projeto",
                "procedimento",
                "sessao:b",
                f"Procedimento numero {i} sobre cache local deterministico. " * 25,
                titulo=f"Cache local {i}",
                agora=self.t0,
            )
        ctx = self.motor.contexto("cache", "projeto", max_fichas=5, max_tokens=200, agora=self.t0)
        self.assertLessEqual(ctx["fichas"], 5)
        self.assertLessEqual(ctx["tokens_estimados"], 200)
        self.assertTrue(ctx["truncado"])
        for item in ctx["itens"]:
            self.assertEqual(set(item.keys()), {"id", "tipo", "origem", "resumo"})

        # 4) Substituir: conflito CAS com revisao antiga + sucesso com revisao correta
        with self.assertRaises(ErroConflitoCAS):
            self.motor.substituir(
                "dec-arquitetura",
                "dec-arquitetura-v2",
                "projeto",
                revisao_esperada=1,  # antiga! atual e 2
                origem="sessao:c",
                corpo="Versao invalida.",
                agora=self.t0,
            )
        troca = self.motor.substituir(
            "dec-arquitetura",
            "dec-arquitetura-v2",
            "projeto",
            revisao_esperada=2,
            origem="sessao:c",
            corpo="Manter SQLite FTS5 separado com fallback textual puro.",
            titulo="Indices separados v2",
            tags=["sqlite", "fts5"],
            agora=self.t0,
        )
        self.assertEqual(troca["antiga"].estado, "substituida")
        self.assertEqual(troca["antiga"].revisao, 3)
        self.assertEqual(troca["nova"].estado, "ativa")
        self.assertEqual(troca["nova"].substitui, "dec-arquitetura")
        busca_v2 = self.motor.buscar("sqlite", "projeto", agora=self.t0)
        self.assertEqual([r["id"] for r in busca_v2["resultados"]], ["dec-arquitetura-v2"])

        # 5) Expirar: filtro em tempo real na consulta + marcacao explicita
        self.motor.guardar(
            "handoff-temp",
            "projeto",
            "handoff",
            "sessao:d",
            "Handoff valido apenas por duas horas.",
            revisar_em=_ts(self.t0, horas=2),
            agora=self.t0,
        )
        self.assertEqual(self.motor.buscar("handoff", "projeto", agora=self.t0)["total"], 1)
        t_vencido = self.t0 + timedelta(hours=3)
        # Mesmo antes de chamar expirar(), buscar() ja filtra por revisar_em no momento exato!
        self.assertEqual(self.motor.buscar("handoff", "projeto", agora=t_vencido)["total"], 0)
        exp = self.motor.expirar("projeto", agora=t_vencido)
        self.assertEqual(exp["expiradas"], ["handoff-temp"])
        self.assertEqual(self.motor.obter("handoff-temp", "projeto").estado, "expirada")

        # 6) Retirar (projeto no Git) -> aviso honesto de retencao Git
        ret = self.motor.retirar("dec-arquitetura-v2", "projeto", motivo="substituida manualmente", agora=t_vencido)
        self.assertTrue(ret["retencao_git"])
        self.assertIn("historico Git", ret["aviso"])
        self.assertEqual(self.motor.obter("dec-arquitetura-v2", "projeto").estado, "arquivada")
        self.assertEqual(self.motor.buscar("fts5", "projeto", agora=t_vencido)["total"], 0)

        # 7) Separacao fisica de indices: projeto vs privado
        self.motor.guardar(
            "priv-segredo-pessoal",
            "privado",
            "preferencia",
            "usuario:dono",
            "Prefere cafe coado sem acucar e horario silencioso as 08h.",
            titulo="Rotina matinal",
            agora=self.t0,
        )
        self.motor.guardar(
            "priv-manter",
            "privado",
            "preferencia",
            "usuario:dono",
            "Prefere relatorios curtos em listas.",
            titulo="Formato de relatorio",
            agora=self.t0,
        )
        db_proj = self.raiz_proj / "indices" / "projeto.sqlite3"
        db_priv = self.raiz_priv / "indices" / "privado.sqlite3"
        self.assertTrue(db_proj.is_file())
        self.assertTrue(db_priv.is_file())
        self.assertNotEqual(db_proj, db_priv)
        self.assertEqual(self.motor.buscar("cafe", "projeto", agora=self.t0)["total"], 0)
        self.assertEqual(self.motor.buscar("cafe", "privado", agora=self.t0)["total"], 1)

        # 8) Tira copia antiga ANTES do esquecer!
        backup_antigo = self.tmp / "backup_antes_forget"
        shutil.copytree(self.raiz_priv, backup_antigo)

        # Simula WAL/SHM residuais com texto sentinela
        wal_path = Path(str(db_priv) + "-wal")
        shm_path = Path(str(db_priv) + "-shm")
        wal_path.write_bytes(b"cafe coado residuo wal")
        shm_path.write_bytes(b"cafe coado residuo shm")

        # 9) Esquecer (privado) -> apaga arquivo, grava tombstone opaco, remove WAL/SHM e rebuild limpo
        with self.assertRaises(ErroValidacao):
            self.motor.esquecer("dec-arquitetura-v2", "projeto")
        esq = self.motor.esquecer("priv-segredo-pessoal", "privado", agora=t_vencido)
        self.assertTrue(esq["arquivo_removido"])
        self.assertTrue(esq["indice_reconstruido"])
        self.assertEqual(esq["geracao"], 1)
        self.assertFalse((self.raiz_priv / "fichas" / "priv-segredo-pessoal.md").exists())
        self.assertFalse(wal_path.exists())
        self.assertFalse(shm_path.exists())
        self.assertEqual(self.motor.buscar("cafe", "privado", agora=t_vencido)["total"], 0)

        # Tombstone deve ser opaco (sem id em claro nem conteudo)
        tomb_txt = (self.raiz_priv / "tombstones.json").read_text(encoding="utf-8")
        self.assertIn(hash_id("priv-segredo-pessoal"), tomb_txt)
        self.assertNotIn("priv-segredo-pessoal", tomb_txt)
        self.assertNotIn("cafe", tomb_txt)

        # Bytes do banco reconstruido nao devem conter o texto esquecido
        self.assertNotIn(b"cafe coado", db_priv.read_bytes())

        # Nao permite recriar o mesmo id esquecido
        with self.assertRaises(ErroValidacao):
            self.motor.guardar(
                "priv-segredo-pessoal",
                "privado",
                "preferencia",
                "usuario:dono",
                "Tentativa de recriar",
                agora=t_vencido,
            )

        # 10) Restaura copia antiga ANTES do esquecer -> ZERO ressurreicao!
        rest = self.motor.restaurar_privado(backup_antigo, agora=t_vencido)
        self.assertEqual(rest["status"], "RESTAURADA")
        self.assertTrue(rest["ativada"])
        self.assertEqual(rest["suprimidas_por_tombstone"], 1)
        self.assertEqual(rest["restauradas"], 1)
        self.assertFalse((self.raiz_priv / "fichas" / "priv-segredo-pessoal.md").exists())
        self.assertTrue((self.raiz_priv / "fichas" / "priv-manter.md").exists())
        self.assertEqual(self.motor.buscar("cafe", "privado", agora=t_vencido)["total"], 0)
        self.assertEqual(self.motor.buscar("relatorios", "privado", agora=t_vencido)["total"], 1)
        self.assertNotIn(b"cafe coado", db_priv.read_bytes())
        verif = self.motor.verificar("privado", agora=t_vencido)
        self.assertTrue(verif["ok"])

    def test_quarentena_sem_guarda_tombstones(self) -> None:
        # Cria backup sem tombstones
        backup = self.tmp / "backup_sem_guarda"
        (backup / "fichas").mkdir(parents=True)
        ficha = Ficha(
            id="priv-antiga",
            escopo="privado",
            tipo="preferencia",
            estado="ativa",
            origem="usuario:dono",
            criado_em=formatar_iso_utc(self.t0),
            revisao=1,
            corpo="Dado privado antigo.",
        )
        (backup / "fichas" / "priv-antiga.md").write_text(ficha.para_markdown(), encoding="utf-8")

        # Sem tombstones.json atual ou guarda externa -> QUARENTENA!
        destino_priv = self.tmp / "privado_vazio"
        motor2 = MotorMemoria(self.raiz_proj, destino_priv)
        res = motor2.restaurar_privado(backup, agora=self.t0)
        self.assertEqual(res["status"], "QUARENTENA")
        self.assertFalse(res["ativada"])
        self.assertEqual(res["fichas_em_quarentena"], 1)
        self.assertFalse((destino_priv / "fichas" / "priv-antiga.md").exists())
        self.assertFalse((destino_priv / "indices" / "privado.sqlite3").exists())

        with self.assertRaises(ErroQuarentena):
            motor2.buscar("Dado", "privado", agora=self.t0)
        verif = motor2.verificar("privado", agora=self.t0)
        self.assertFalse(verif["ok"])
        self.assertTrue(verif["em_quarentena"])

        # Guarda corrompida tambem mantem em quarentena
        guarda_ruim = self.tmp / "tomb_ruim.json"
        guarda_ruim.write_text("{json invalido", encoding="utf-8")
        res2 = motor2.restaurar_privado(backup, tombstones_guarda=guarda_ruim, agora=self.t0)
        self.assertEqual(res2["status"], "QUARENTENA")
        self.assertFalse(res2["ativada"])

    def test_fallback_sem_fts5_e_conflitos(self) -> None:
        motor_sem = MotorMemoria(self.tmp / "proj_txt", self.tmp / "priv_txt", forcar_sem_fts5=True)
        motor_sem.guardar(
            "a1",
            "projeto",
            "decisao",
            "sessao:1",
            "A decisão de configuração usa verificação local.",
            titulo="Configuracao padrao",
            tags=["config"],
            agora=self.t0,
        )
        motor_sem.guardar(
            "a2",
            "projeto",
            "decisao",
            "sessao:2",
            "Outra proposta com o mesmo titulo para acionar conflito.",
            titulo="Configuração padrão",
            tags=["config"],
            agora=self.t0,
        )
        res = motor_sem.buscar("decisao verificacao", "projeto", agora=self.t0)
        self.assertEqual(res["modo_indice"], "textual")
        self.assertEqual([r["id"] for r in res["resultados"]], ["a1"])
        self.assertTrue(any(c["tipo"] == "titulo_duplicado" for c in res["conflitos"]))

        # Apaga indice e confirma rebuild automatico
        db_path = self.tmp / "proj_txt" / "indices" / "projeto.sqlite3"
        db_path.unlink()
        self.assertFalse(db_path.exists())
        res2 = motor_sem.buscar("config", "projeto", agora=self.t0)
        self.assertEqual(res2["total"], 2)
        self.assertTrue(db_path.exists())

    def test_cas_concorrente_e_expiracao_pos_lock(self) -> None:
        self.motor.guardar(
            "concorrente",
            "projeto",
            "decisao",
            "sessao:0",
            "Valor inicial.",
            revisar_em=_ts(self.t0, horas=1),
            agora=self.t0,
        )
        sucessos = []
        conflitos = []
        barreira = threading.Barrier(4)

        def tentar(idx: int) -> None:
            barreira.wait()
            try:
                self.motor.substituir(
                    "concorrente",
                    f"concorrente-v{idx}",
                    "projeto",
                    revisao_esperada=1,
                    origem=f"sessao:{idx}",
                    corpo=f"Novo valor {idx}",
                    agora=self.t0,
                )
                sucessos.append(idx)
            except ErroConflitoCAS:
                conflitos.append(idx)

        threads = [threading.Thread(target=tentar, args=(i,)) for i in range(4)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()
        self.assertEqual(len(sucessos), 1)
        self.assertEqual(len(conflitos), 3)

        # Ficha expirada no relogio revalidado apos lock e recusada
        self.motor.guardar(
            "vai-expirar",
            "projeto",
            "handoff",
            "sessao:0",
            "Curto prazo.",
            revisar_em=_ts(self.t0, minutos=30),
            agora=self.t0,
        )
        with self.assertRaises(ErroValidacao):
            self.motor.substituir(
                "vai-expirar",
                "vai-expirar-v2",
                "projeto",
                revisao_esperada=1,
                origem="sessao:9",
                corpo="Tarde demais.",
                agora=self.t0 + timedelta(hours=1),
            )

    def test_ficha_duravel_tarefa_idempotente(self) -> None:
        caminho = self.tmp / "tarefa.json"
        ft = FichaTarefa(
            tarefa="migrar-indice",
            objetivo="Atualizar indice local sem perder dados",
            restricao="Zero rede e zero perda de tombstones",
            base_git="abc1234",
            estado="em_andamento",
            proxima_acao="Rebuild do indice privado",
        )
        novo1, reg1 = ft.registrar_efeito("backup-1", "Backup criado antes da migracao", agora=self.t0)
        self.assertTrue(novo1)
        self.assertEqual(reg1["chave"], "backup-1")
        salvar_ficha_tarefa(caminho, ft)

        # Recarrega simulando retomada apos queda ou troca de modelo
        recarregada = carregar_ficha_tarefa(caminho)
        self.assertTrue(recarregada.ja_executado("backup-1"))
        novo2, _ = recarregada.registrar_efeito("backup-1", "Tentativa duplicada", agora=self.t0)
        self.assertFalse(novo2)
        self.assertEqual(len(recarregada.efeitos_realizados), 1)
        self.assertEqual(recarregada.revisao, 2)

    def test_cli_memoria_json(self) -> None:
        buf = StringIO()
        with redirect_stdout(buf):
            rc = cli_memoria(
                [
                    "--raiz",
                    str(self.raiz_proj),
                    "--privado",
                    str(self.raiz_priv),
                    "--json",
                    "guardar",
                    "--id",
                    "cli-1",
                    "--escopo",
                    "projeto",
                    "--tipo",
                    "decisao",
                    "--origem",
                    "cli:test",
                    "--titulo",
                    "Teste CLI",
                    "--corpo",
                    "Comando CLI funcionando offline.",
                ]
            )
        self.assertEqual(rc, 0)
        self.assertEqual(json.loads(buf.getvalue())["id"], "cli-1")

        buf2 = StringIO()
        with redirect_stdout(buf2):
            rc2 = cli_memoria(
                [
                    "--raiz",
                    str(self.raiz_proj),
                    "--privado",
                    str(self.raiz_priv),
                    "--json",
                    "verificar",
                    "--escopo",
                    "projeto",
                ]
            )
        self.assertEqual(rc2, 0)
        self.assertTrue(json.loads(buf2.getvalue())["ok"])


class TestRegressoesAuditoriaMemoria(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = Path(tempfile.mkdtemp(prefix="engstack_mem_reg_")).resolve()
        self.raiz_proj = self.tmp / "projeto"
        self.raiz_priv = self.tmp / "privado"
        self.t0 = datetime(2026, 6, 1, 12, 0, 0, tzinfo=timezone.utc)
        self.motor = MotorMemoria(self.raiz_proj, self.raiz_priv)

    def tearDown(self) -> None:
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_p0_1_restaurar_privado_rele_tombstones_apos_lock_e_geracao_monotona(self) -> None:
        self.motor.guardar("ficar", "privado", "decisao", "u:1", "Manter esta ficha.", agora=self.t0)
        self.motor.guardar("apagar-depois", "privado", "decisao", "u:1", "Segredo efemero.", agora=self.t0)
        # Cria tombstone inicial para entrar no caminho de restauracao (nao quarentena)
        self.motor.guardar("ja-esquecida", "privado", "decisao", "u:1", "Antiga.", agora=self.t0)
        self.motor.esquecer("ja-esquecida", "privado", agora=self.t0)

        backup = self.tmp / "backup_antes_concorrencia"
        shutil.copytree(self.raiz_priv, backup)

        # Guarda o estado atual (geracao 1) em arquivo externo para testar tambem merge com guarda antiga
        guarda_antiga = self.tmp / "guarda_gen1.json"
        shutil.copy2(self.raiz_priv / "tombstones.json", guarda_antiga)

        lock_path = self.raiz_priv / ".lock"
        esquecido = False
        orig_trava = sys.modules["ferramentas.memoria.motor"].trava_arquivo

        def trava_com_corrida(caminho, *args, **kwargs):
            nonlocal esquecido
            if not esquecido and Path(caminho) == lock_path:
                esquecido = True
                # Simula esquecimento concorrente ocorrendo imediatamente ANTES do lock de restaurar_privado
                self.motor.esquecer("apagar-depois", "privado", agora=self.t0)
            return orig_trava(caminho, *args, **kwargs)

        with mock.patch("ferramentas.memoria.motor.trava_arquivo", side_effect=trava_com_corrida):
            resultado_restore = self.motor.restaurar_privado(
                backup, tombstones_guarda=guarda_antiga, agora=self.t0
            )

        self.assertTrue(esquecido)
        self.assertEqual(resultado_restore["status"], "RESTAURADA")
        # Geracao DEVE ser estritamente maior que a geracao 2 produzida antes da restauracao
        self.assertGreater(resultado_restore["geracao"], 2)
        self.assertFalse((self.raiz_priv / "fichas" / "apagar-depois.md").exists())
        self.assertFalse((self.raiz_priv / "fichas" / "ja-esquecida.md").exists())
        self.assertTrue((self.raiz_priv / "fichas" / "ficar.md").exists())
        self.assertEqual(self.motor.buscar("efemero", "privado", agora=self.t0)["total"], 0)

        # Tambem confirma com tombstones_guarda=None (caminho padrao)
        self.motor.guardar("apagar-padrao", "privado", "decisao", "u:1", "Outro segredo.", agora=self.t0)
        backup2 = self.tmp / "backup_antes_corrida_padrao"
        shutil.copytree(self.raiz_priv, backup2)
        esquecido2 = False

        def trava_com_corrida2(caminho, *args, **kwargs):
            nonlocal esquecido2
            if not esquecido2 and Path(caminho) == lock_path:
                esquecido2 = True
                self.motor.esquecer("apagar-padrao", "privado", agora=self.t0)
            return orig_trava(caminho, *args, **kwargs)

        with mock.patch("ferramentas.memoria.motor.trava_arquivo", side_effect=trava_com_corrida2):
            res2 = self.motor.restaurar_privado(backup2, agora=self.t0)
        self.assertTrue(esquecido2)
        self.assertEqual(res2["status"], "RESTAURADA")
        self.assertGreater(res2["geracao"], resultado_restore["geracao"] + 1)
        self.assertFalse((self.raiz_priv / "fichas" / "apagar-padrao.md").exists())
        self.assertEqual(self.motor.buscar("Outro segredo", "privado", agora=self.t0)["total"], 0)

    def test_p0_2_restaurar_privado_recusa_backup_vazio_e_backup_invalido_com_rollback(self) -> None:
        self.motor.guardar("ativa-1", "privado", "decisao", "u:1", "Dado importante.", agora=self.t0)
        # Garante tombstones.json valido (gen 1)
        self.motor.guardar("tmp-del", "privado", "decisao", "u:1", "Tmp.", agora=self.t0)
        self.motor.esquecer("tmp-del", "privado", agora=self.t0)

        # Backup vazio (0 fichas ativas) deve ser recusado
        backup_vazio = self.tmp / "backup_vazio"
        (backup_vazio / "fichas").mkdir(parents=True)
        with self.assertRaises(ErroValidacao):
            self.motor.restaurar_privado(backup_vazio, agora=self.t0)
        self.assertTrue((self.raiz_priv / "fichas" / "ativa-1.md").is_file())

        # Backup com arquivo de escopo 'projeto' deve ser recusado sem tocar no ativo
        backup_escopo = self.tmp / "backup_escopo_errado"
        (backup_escopo / "fichas").mkdir(parents=True)
        f_proj = Ficha(
            id="intrusa",
            escopo="projeto",
            tipo="decisao",
            estado="ativa",
            origem="u:1",
            criado_em=formatar_iso_utc(self.t0),
            revisao=1,
            corpo="Escopo errado.",
        )
        (backup_escopo / "fichas" / "intrusa.md").write_text(f_proj.para_markdown(), encoding="utf-8")
        with self.assertRaises(ErroValidacao):
            self.motor.restaurar_privado(backup_escopo, agora=self.t0)
        self.assertTrue((self.raiz_priv / "fichas" / "ativa-1.md").is_file())

        # Backup corrompido deve ser recusado sem tocar no ativo
        backup_corrupto = self.tmp / "backup_corrupto"
        (backup_corrupto / "fichas").mkdir(parents=True)
        (backup_corrupto / "fichas" / "ruim.md").write_text("sem frontmatter", encoding="utf-8")
        with self.assertRaises(ErroValidacao):
            self.motor.restaurar_privado(backup_corrupto, agora=self.t0)
        self.assertTrue((self.raiz_priv / "fichas" / "ativa-1.md").is_file())

        # Com permitir_vazio=True, backup vazio e aceito explicitamente
        res_ok = self.motor.restaurar_privado(backup_vazio, permitir_vazio=True, agora=self.t0)
        self.assertEqual(res_ok["status"], "RESTAURADA")
        self.assertEqual(res_ok["restauradas"], 0)
        self.assertFalse((self.raiz_priv / "fichas" / "ativa-1.md").exists())

        # Rollback se reindexar falhar apos troca de pasta
        self.motor.guardar("rollback-ok", "privado", "decisao", "u:1", "Preservar no rollback.", agora=self.t0)
        backup_novo = self.tmp / "backup_novo"
        (backup_novo / "fichas").mkdir(parents=True)
        f_novo = Ficha(
            id="nova-ficha",
            escopo="privado",
            tipo="decisao",
            estado="ativa",
            origem="u:1",
            criado_em=formatar_iso_utc(self.t0),
            revisao=1,
            corpo="Nova.",
        )
        (backup_novo / "fichas" / "nova-ficha.md").write_text(f_novo.para_markdown(), encoding="utf-8")
        tomb_antes = (self.raiz_priv / "tombstones.json").read_bytes()
        with mock.patch.object(self.motor, "_reindexar_sem_lock", side_effect=RuntimeError("falha simulada")):
            with self.assertRaises(RuntimeError):
                self.motor.restaurar_privado(backup_novo, agora=self.t0)
        self.assertTrue((self.raiz_priv / "fichas" / "rollback-ok.md").is_file())
        self.assertFalse((self.raiz_priv / "fichas" / "nova-ficha.md").exists())
        self.assertEqual((self.raiz_priv / "tombstones.json").read_bytes(), tomb_antes)

    def test_p1_obter_bloqueado_por_tombstone_mesmo_com_arquivo_em_disco(self) -> None:
        f = self.motor.guardar("priv-fantasma", "privado", "decisao", "u:1", "Conteudo sensivel.", agora=self.t0)
        md = f.para_markdown()
        self.motor.esquecer("priv-fantasma", "privado", agora=self.t0)
        # Simula ressurgimento manual do arquivo .md em disco
        (self.raiz_priv / "fichas" / "priv-fantasma.md").write_text(md, encoding="utf-8")
        with self.assertRaises(ErroNaoEncontrada):
            self.motor.obter("priv-fantasma", "privado")

    def test_p1_indice_recusa_sqlite_de_escopo_trocado_e_substitui_atomicamente(self) -> None:
        self.motor.guardar("proj-1", "projeto", "decisao", "u:1", "Publico projeto.", agora=self.t0)
        self.motor.guardar("priv-1", "privado", "preferencia", "u:1", "Segredo ultra privado.", agora=self.t0)
        db_proj = self.raiz_proj / "indices" / "projeto.sqlite3"
        db_priv = self.raiz_priv / "indices" / "privado.sqlite3"

        # Confere gravacao de geracao_tombstones no meta
        conn = sqlite3.connect(str(db_priv))
        try:
            meta = dict(conn.execute("SELECT chave, valor FROM meta").fetchall())
        finally:
            conn.close()
        self.assertEqual(meta["escopo"], "privado")
        self.assertIn("geracao_tombstones", meta)

        # Troca privado.sqlite3 no lugar de projeto.sqlite3 -> buscar() e verificar() recusam!
        backup_db_proj = db_proj.read_bytes()
        shutil.copy2(db_priv, db_proj)
        with self.assertRaises(ErroValidacao):
            self.motor.buscar("privado", "projeto", agora=self.t0)
        ver = self.motor.verificar("projeto", agora=self.t0)
        self.assertFalse(ver["ok"])
        self.assertTrue(any("escopo divergente" in p for p in ver["problemas"]))

        # Restaura e confirma troca atomica sem janela sem indice
        db_proj.write_bytes(backup_db_proj)
        original_replace = os.replace
        existia_antes = []

        def spy_replace(src, dst):
            if Path(dst) == db_proj:
                existia_antes.append(Path(dst).is_file())
            return original_replace(src, dst)

        with mock.patch("ferramentas.memoria.indice.os.replace", side_effect=spy_replace):
            self.motor.reindexar("projeto")
        self.assertEqual(existia_antes, [True])

    def test_p1_validar_id_rejeita_maiusculas_reservados_windows_e_ponto_final(self) -> None:
        self.assertEqual(validar_id("ok-123_v2.test"), "ok-123_v2.test")
        for ruim in ("Dec-1", "UPPER", "con", "prn", "aux", "nul", "com1", "com9", "lpt1", "lpt9", "con.md", "nul.v1", "abc."):
            with self.assertRaises(ErroValidacao, msg=f"deveria rejeitar id '{ruim}'"):
                validar_id(ruim)

    def test_p1_raiz_privado_externa_obrigatoria(self) -> None:
        with mock.patch.dict(os.environ, {}, clear=False):
            os.environ.pop("ENGSTACK_MEMORIA_PRIVADA", None)
            m_sem_priv = MotorMemoria(self.raiz_proj, None)
            # Projeto continua funcionando sem base_privado
            m_sem_priv.guardar("proj-ok", "projeto", "decisao", "u:1", "Funciona.", agora=self.t0)
            self.assertEqual(m_sem_priv.buscar("Funciona", "projeto", agora=self.t0)["total"], 1)
            # Privado exige raiz_privado explicita
            with self.assertRaises(ErroValidacao):
                m_sem_priv.guardar("priv-no", "privado", "preferencia", "u:1", "Nao pode.", agora=self.t0)
            with self.assertRaises(ErroValidacao):
                m_sem_priv.buscar("x", "privado", agora=self.t0)

            # raiz_privado dentro de raiz_projeto e recusada
            with self.assertRaises(ErroValidacao):
                MotorMemoria(self.raiz_proj, self.raiz_proj / "local" / "memoria-privada")
            with self.assertRaises(ErroValidacao):
                MotorMemoria(self.raiz_proj, self.raiz_proj)

        # Via ENGSTACK_MEMORIA_PRIVADA externa funciona
        env_priv = self.tmp / "priv_via_env"
        with mock.patch.dict(os.environ, {"ENGSTACK_MEMORIA_PRIVADA": str(env_priv)}):
            m_env = MotorMemoria(self.raiz_proj, None)
            m_env.guardar("priv-env", "privado", "preferencia", "u:1", "Externo ok.", agora=self.t0)
            self.assertEqual(m_env.buscar("Externo", "privado", agora=self.t0)["total"], 1)

    def test_r2_p0_1_tombstone_atual_corrompido_e_backup_invalido_falham_fechado(self) -> None:
        self.motor.guardar("ficar-1", "privado", "decisao", "u:1", "Fica ativa.", agora=self.t0)
        self.motor.guardar("esquecer-1", "privado", "decisao", "u:1", "Apagar.", agora=self.t0)
        self.motor.esquecer("esquecer-1", "privado", agora=self.t0)

        backup_valido = self.tmp / "backup_r2_ok"
        shutil.copytree(self.raiz_priv, backup_valido)
        guarda_gen1 = self.tmp / "guarda_r2_gen1.json"
        shutil.copy2(self.raiz_priv / "tombstones.json", guarda_gen1)

        # Corrompe tombstones.json ATUAL: mesmo com guarda externa valida, DEVE falhar fechado!
        tomb_atual = self.raiz_priv / "tombstones.json"
        tomb_orig_bytes = tomb_atual.read_bytes()
        tomb_atual.write_text("{corrompido", encoding="utf-8")
        with self.assertRaises(ErroQuarentena):
            self.motor.restaurar_privado(backup_valido, tombstones_guarda=guarda_gen1, agora=self.t0)
        with self.assertRaises(ErroQuarentena):
            self.motor.restaurar_privado(backup_valido, agora=self.t0)
        # Nao deve ter regredido tombstones.json
        self.assertEqual(tomb_atual.read_text(encoding="utf-8"), "{corrompido")

        # Restaura tombstones atual valido e testa tombstones.json do BACKUP invalido
        tomb_atual.write_bytes(tomb_orig_bytes)
        backup_tomb_ruim = self.tmp / "backup_r2_tomb_ruim"
        shutil.copytree(backup_valido, backup_tomb_ruim)
        (backup_tomb_ruim / "tombstones.json").write_text('{"versao": 999}', encoding="utf-8")
        with self.assertRaises(ErroValidacao):
            self.motor.restaurar_privado(backup_tomb_ruim, agora=self.t0)
        self.assertEqual(tomb_atual.read_bytes(), tomb_orig_bytes)
        self.assertTrue((self.raiz_priv / "fichas" / "ficar-1.md").is_file())

    def test_r2_p0_2_falha_segunda_renomeacao_preserva_pasta_ativa(self) -> None:
        self.motor.guardar("ativa-segura", "privado", "decisao", "u:1", "Nao pode sumir.", agora=self.t0)
        self.motor.guardar("tmp-tomb", "privado", "decisao", "u:1", "Gera tomb.", agora=self.t0)
        self.motor.esquecer("tmp-tomb", "privado", agora=self.t0)

        backup = self.tmp / "backup_r2_swap"
        (backup / "fichas").mkdir(parents=True)
        f_nova = Ficha(
            id="ficha-nova",
            escopo="privado",
            tipo="decisao",
            estado="ativa",
            origem="u:1",
            criado_em=formatar_iso_utc(self.t0),
            revisao=1,
            corpo="Substituta.",
        )
        (backup / "fichas" / "ficha-nova.md").write_text(f_nova.para_markdown(), encoding="utf-8")

        pasta_ativa = self.raiz_priv / "fichas"
        tomb_antes = (self.raiz_priv / "tombstones.json").read_bytes()
        orig_replace = os.replace

        for exc_tipo in (OSError("falha na 2a renomeacao"), KeyboardInterrupt("interrupcao simulada")):
            chamadas = {"n": 0}

            def replace_com_falha(src, dst, _exc=exc_tipo, _c=chamadas):
                src_p, dst_p = Path(src), Path(dst)
                # 1a troca: ativo -> rollback; 2a troca: staging -> ativo (falha!)
                if src_p.name.startswith(".fichas.staging.") and dst_p == pasta_ativa and _c["n"] == 0:
                    _c["n"] += 1
                    raise _exc
                return orig_replace(src, dst)

            with mock.patch("ferramentas.memoria.motor.os.replace", side_effect=replace_com_falha):
                with self.assertRaises(type(exc_tipo)):
                    self.motor.restaurar_privado(backup, agora=self.t0)

            self.assertEqual(chamadas["n"], 1)
            self.assertTrue(pasta_ativa.is_dir(), "pasta ativa nunca pode ficar ausente")
            self.assertTrue((pasta_ativa / "ativa-segura.md").is_file())
            self.assertFalse((pasta_ativa / "ficha-nova.md").exists())
            self.assertEqual((self.raiz_priv / "tombstones.json").read_bytes(), tomb_antes)

    def test_r2_p1_sqlite_geracao_antiga_bloqueado_em_buscar_e_contexto(self) -> None:
        self.motor.guardar("ficar-ctx", "privado", "preferencia", "u:1", "Manter sempre visivel.", agora=self.t0)
        self.motor.guardar("segredo-antigo", "privado", "preferencia", "u:1", "Palavra unica zylophone.", agora=self.t0)
        # Gera tombstones gen 1 primeiro
        self.motor.guardar("dummy-g1", "privado", "preferencia", "u:1", "Dummy.", agora=self.t0)
        self.motor.esquecer("dummy-g1", "privado", agora=self.t0)

        db_priv = self.raiz_priv / "indices" / "privado.sqlite3"
        db_gen1_bytes = db_priv.read_bytes()

        # Esquecimento leva tombstones para geracao 2
        self.motor.esquecer("segredo-antigo", "privado", agora=self.t0)
        self.assertEqual(self.motor.buscar("zylophone", "privado", agora=self.t0)["total"], 0)

        # Recoloca SQLite antigo (geracao 1) por cima do ativo
        db_priv.write_bytes(db_gen1_bytes)
        with self.assertRaises(ErroValidacao):
            self.motor.buscar("zylophone", "privado", agora=self.t0)
        with self.assertRaises(ErroValidacao):
            self.motor.contexto("zylophone", "privado", agora=self.t0)

        # Defesa em profundidade: mesmo se meta.geracao_tombstones for adulterada para 2,
        # o filtro por hashes em tombstones.json impede retorno da ficha esquecida!
        conn = sqlite3.connect(str(db_priv))
        try:
            conn.execute("UPDATE meta SET valor = '2' WHERE chave = 'geracao_tombstones'")
            conn.commit()
        finally:
            conn.close()
        res_busca = self.motor.buscar("zylophone", "privado", agora=self.t0)
        self.assertEqual(res_busca["total"], 0)
        self.assertEqual(res_busca["resultados"], [])
        res_ctx = self.motor.contexto("zylophone", "privado", agora=self.t0)
        self.assertEqual(res_ctx["fichas"], 0)

    def test_r2_p1_junction_ou_symlink_em_quarentena_bloqueada(self) -> None:
        self.raiz_proj.mkdir(parents=True, exist_ok=True)
        self.raiz_priv.mkdir(parents=True, exist_ok=True)
        alvo_proj = self.raiz_proj / "vazamento"
        alvo_proj.mkdir(parents=True, exist_ok=True)

        backup = self.tmp / "backup_r2_junc"
        (backup / "fichas").mkdir(parents=True)
        f_priv = Ficha(
            id="priv-vaz",
            escopo="privado",
            tipo="preferencia",
            estado="ativa",
            origem="u:1",
            criado_em=formatar_iso_utc(self.t0),
            revisao=1,
            corpo="Conteudo que nao pode ir para o projeto.",
        )
        (backup / "fichas" / "priv-vaz.md").write_text(f_priv.para_markdown(), encoding="utf-8")

        pasta_quarentena = self.raiz_priv / "quarentena"
        usou_junction_real = False
        if os.name == "nt":
            import subprocess
            proc = subprocess.run(
                ["cmd", "/c", "mklink", "/J", str(pasta_quarentena), str(alvo_proj)],
                capture_output=True,
            )
            usou_junction_real = proc.returncode == 0
        if not usou_junction_real:
            try:
                os.symlink(str(alvo_proj), str(pasta_quarentena), target_is_directory=True)
                usou_junction_real = True
            except OSError:
                pasta_quarentena.mkdir(parents=True, exist_ok=True)

        if usou_junction_real:
            # A contraprova precisa de um link/reparse real, não só rc do mklink.
            st_link = os.lstat(pasta_quarentena)
            self.assertTrue(pasta_quarentena.is_symlink() or
                            bool(getattr(st_link, "st_file_attributes", 0) & 0x400))
            self.assertEqual(pasta_quarentena.resolve(), alvo_proj.resolve())
            try:
                with self.assertRaises(ErroValidacao):
                    self.motor.restaurar_privado(backup, agora=self.t0)
            finally:
                if os.name == "nt" and pasta_quarentena.exists():
                    try:
                        os.rmdir(str(pasta_quarentena))
                    except OSError:
                        pass
        else:
            # Fallback deterministico simulando st_file_attributes = FILE_ATTRIBUTE_REPARSE_POINT (0x400)
            orig_lstat = os.lstat

            class _FakeStat:
                def __init__(self, real_st, is_reparse: bool) -> None:
                    self._real = real_st
                    self.st_file_attributes = (getattr(real_st, "st_file_attributes", 0) | 0x400) if is_reparse else getattr(real_st, "st_file_attributes", 0)

                def __getattr__(self, name: str):
                    return getattr(self._real, name)

            q_norm = os.path.normcase(str(pasta_quarentena))

            def fake_lstat(path, *args, **kwargs):
                st = orig_lstat(path, *args, **kwargs)
                return _FakeStat(st, os.path.normcase(str(path)) == q_norm)

            with mock.patch("ferramentas.memoria.motor.os.lstat", side_effect=fake_lstat):
                with self.assertRaises(ErroValidacao):
                    self.motor.restaurar_privado(backup, agora=self.t0)

        self.assertEqual(list(alvo_proj.rglob("*")), [])

        # Valida tambem atributo reparse point (0x400) mesmo sem symlink/junction real
        sub_q = self.raiz_priv / "quarentena" / "sub"
        sub_q.mkdir(parents=True, exist_ok=True)
        orig_lstat = os.lstat
        sub_norm = os.path.normcase(str(sub_q))

        class _ReparseStat:
            def __init__(self, real_st, flag: bool) -> None:
                self._real = real_st
                self.st_file_attributes = (getattr(real_st, "st_file_attributes", 0) | 0x400) if flag else getattr(real_st, "st_file_attributes", 0)

            def __getattr__(self, name: str):
                return getattr(self._real, name)

        with mock.patch(
            "ferramentas.memoria.motor.os.lstat",
            side_effect=lambda p, *a, **kw: _ReparseStat(orig_lstat(p, *a, **kw), os.path.normcase(str(p)) == sub_norm),
        ):
            with self.assertRaises(ErroValidacao):
                self.motor.restaurar_privado(backup, agora=self.t0)

    def test_r3_p0_tombstone_hash_maiusculo_ou_sublinhado_falha_fechado(self) -> None:
        self.motor.guardar("manter-r3", "privado", "decisao", "u:1", "Manter.", agora=self.t0)
        self.motor.guardar("sumir-r3", "privado", "decisao", "u:1", "Esquecer.", agora=self.t0)
        backup = self.tmp / "backup_r3"
        shutil.copytree(self.raiz_priv, backup)
        self.motor.esquecer("sumir-r3", "privado", agora=self.t0)

        tomb_path = self.raiz_priv / "tombstones.json"
        dados_orig = json.loads(tomb_path.read_text(encoding="utf-8"))
        h = dados_orig["entradas"][0]["id_hash"]
        for caso, h_ruim in [
            ("maiusculo", h.upper()),
            ("sublinhado", h[:10] + "_" + h[11:]),
        ]:
            with self.subTest(caso=caso):
                mut = json.loads(json.dumps(dados_orig))
                mut["entradas"][0]["id_hash"] = h_ruim
                tomb_path.write_text(json.dumps(mut), encoding="utf-8")
                with self.assertRaises(ErroQuarentena):
                    self.motor.restaurar_privado(backup, agora=self.t0)
                self.assertFalse((self.raiz_priv / "fichas" / "sumir-r3.md").exists())


def _sem_acento(texto: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFKD", texto) if not unicodedata.combining(c)).lower()


def _secao_md(texto: str, inicio: str) -> tuple[str, str]:
    """Devolve (cabecalho, corpo) da secao que comeca com `inicio`, ate o proximo `## `."""
    linhas = texto.splitlines()
    for i, linha in enumerate(linhas):
        if linha.startswith(inicio):
            corpo = []
            for prox in linhas[i + 1:]:
                if prox.startswith("## "):
                    break
                corpo.append(prox)
            return linha, "\n".join(corpo)
    raise AssertionError(f"secao nao encontrada: {inicio}")


class TestDocumentacaoEscoposETipos(unittest.TestCase):
    """README e skills/memoria/SKILL.md devem citar os mesmos escopos e tipos de modelo.py."""

    _EXTENSO = {1: "um", 2: "dois", 3: "tres", 4: "quatro", 5: "cinco", 6: "seis"}
    # Plurais usados em prosa no SKILL.md -> nome do tipo no codigo.
    _PLURAL_TIPO = {
        "decisoes": "decisao",
        "restricoes": "restricao",
        "armadilhas": "armadilha",
        "procedimentos": "procedimento",
    }

    def _doc(self, nome: str) -> str:
        return (RAIZ_ENGSTACK / nome).read_text(encoding="utf-8")

    def test_readme_declara_escopos_e_tipos_do_codigo(self) -> None:
        cabecalho, corpo = _secao_md(self._doc("README.md"), "## Memoria:")
        cab = _sem_acento(cabecalho)
        self.assertIn(f"{self._EXTENSO[len(ESCOPOS)]} lugares", cab)
        self.assertIn(f"{self._EXTENSO[len(TIPOS)]} tipos", cab)

        escopos = re.findall(r"^- \*\*(\w+)\*\*", corpo, re.M)
        self.assertEqual(sorted(escopos), sorted(ESCOPOS))

        linha_tipos = re.search(r"Cada ficha tem um tipo: (.+)\.$", corpo, re.M)
        self.assertIsNotNone(linha_tipos, "linha 'Cada ficha tem um tipo' nao encontrada no README")
        tipos = re.findall(r"`(\w+)`", linha_tipos.group(1))
        self.assertEqual(sorted(tipos), sorted(TIPOS))

    def test_skill_memoria_declara_escopos_e_tipos_do_codigo(self) -> None:
        cabecalho, corpo = _secao_md(self._doc("skills/memoria/SKILL.md"), "## Dois escopos")
        self.assertIn(self._EXTENSO[len(ESCOPOS)], _sem_acento(cabecalho))

        bullets = dict(re.findall(r"^- \*\*(\w+)\*\*: (.+)$", corpo, re.M))
        self.assertEqual(sorted(bullets), sorted(ESCOPOS))

        citados = {}
        for escopo, descricao in bullets.items():
            palavras = re.findall(r"\w+", _sem_acento(descricao))
            citados[escopo] = {self._PLURAL_TIPO.get(p, p) for p in palavras} & set(TIPOS)
        self.assertEqual(citados["projeto"], {"decisao", "restricao", "armadilha", "procedimento"})
        self.assertEqual(citados["privado"], {"preferencia"})


if __name__ == "__main__":
    unittest.main()
