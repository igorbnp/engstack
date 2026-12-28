"""Testes do ledger, fixtures sinteticas locais e entrada real de CLI."""
from copy import deepcopy
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

from ferramentas.qualidade import ciclo

ROOT = Path(__file__).resolve().parent.parent


def config(trilha="descoberta", rodadas=10, unidades=20):
    cfg = {"id": "amostra", "trilha": trilha, "meta": "contrato-1", "baseline": "base-1",
           "lentes": ["fluxo", "limites"], "efeitos_proibidos": ["perda"],
           "orcamento": {"rodadas": rodadas, "unidades": unidades, "unidade": "ensaios"}}
    if trilha == "carga":
        cfg["carga"] = {"modo": "stress", "unidade_carga": "itens", "niveis": [1, 10, 100],
                        "metrica": "latencia", "unidade_metrica": "ms", "direcao": "menor",
                        "limite": 50, "protocolo": "ensaio-1"}
    if trilha == "melhoria":
        cfg["melhoria"] = {"metrica": "latencia", "unidade": "ms", "direcao": "menor",
                           "delta_minimo": 2, "protocolo": "ensaio-1"}
    return cfg


def medida(ref, status="PASSOU", valor=None):
    m = {"status": status, "motivo" if status == "NAO_MEDIDO" else "evidencia": ref}
    if valor is not None:
        m["valor"] = valor
    return m


def rodada(n, trilha="descoberta"):
    r = {"tipo": "rodada", "id": f"r-{n}", "baseline": "base-1", "experimento": f"exp-{n}", "custo": 1,
         "lentes": {"fluxo": medida(f"f-{n}"), "limites": medida(f"l-{n}")},
         "efeitos": {"perda": medida(f"p-{n}")}, "achados": []}
    if trilha == "carga":
        r["carga"] = {"protocolo": "ensaio-1", "medidas": [
            {"nivel": nivel, "medida": medida(f"c-{n}-{nivel}", valor=valor)}
            for nivel, valor in [(1, 1), (10, 10), (100, 30)]]}
    if trilha == "melhoria":
        r["melhoria"] = {"protocolo": "ensaio-1", "baseline": "base-1", "candidato": f"cand-{n}",
                         "hipotese": f"hip-{n}", "controle": medida(f"a-{n}", valor=10),
                         "medida": medida(f"b-{n}", valor=5)}
    return r


def defeito(n, situacao="confirmado"):
    return {"identidade": {"componente": "lista", "invariante": "ordem", "gatilho": "retorno"},
            "lente": "fluxo", "situacao": situacao,
            "papeis": {p: {"ator": p, "evidencia": f"rev-{p}-{n}"}
                       for p in (ciclo.PAPEIS if situacao in ("confirmado", "refutado") else ("cacador",))}}


def estado(cfg, *eventos):
    return {"versao": 1, "config": cfg, "config_sha256": ciclo._config_sha(cfg), "eventos": list(eventos)}


class TestCicloLedger(unittest.TestCase):
    def test_dedup_lentes_conhecidas_e_duas_secas_nao_certificam_produto(self):
        a, b, c = (rodada(n) for n in range(1, 4))
        for n, r in enumerate((a, b, c)):
            r["lentes"]["fluxo"]["status"] = "FALHOU"
            r["achados"] = [defeito(n)]
        b["achados"][0]["identidade"]["componente"] = "LISTA"
        res = ciclo.resumir(estado(config(), a, b, c))
        self.assertEqual(res["parada"], "DUAS_SECAS")
        self.assertEqual([r["seca"] for r in res["rodadas"]], [False, True, True])
        self.assertEqual(len(res["achados"]), 1)
        self.assertEqual(res["achados"]["lista|ordem|retorno"]["ocorrencias"], 3)
        self.assertEqual(res["veredito_produto"], "NAO_MEDIDO")
        self.assertEqual(res["evidencia"], "DECLARADA_NAO_VERIFICADA")

    def test_ausencia_falha_e_nao_medido_resetam_sequencia(self):
        a, b, c, d, e = (rodada(n) for n in range(1, 6))
        b["lentes"] = {}
        c["lentes"]["fluxo"] = medida("ferramenta-ausente", "NAO_MEDIDO")
        d["lentes"]["limites"]["status"] = "FALHOU"
        res = ciclo.resumir(estado(config(), a, b, c, d, e))
        self.assertEqual([r["seca"] for r in res["rodadas"]], [True, False, False, False, True])
        self.assertIsNone(res["parada"])
        self.assertEqual(res["rodadas"][1]["lentes"]["fluxo"], "NAO_MEDIDO")

    def test_pendente_nao_medido_e_reavaliacao(self):
        a, b, c, d = (rodada(n) for n in range(1, 5))
        a["achados"] = [defeito(1, "pendente")]
        b["achados"] = [defeito(2, "NAO_MEDIDO")]
        c["achados"] = [defeito(3, "refutado")]
        res = ciclo.resumir(estado(config(), a, b, c, d))
        self.assertEqual([r["seca"] for r in res["rodadas"]], [False, False, False, True])
        self.assertEqual(res["achados"]["lista|ordem|retorno"]["ultimo_veredito"], "refutado")

    def test_achados_contraditorios_e_papeis_falsos(self):
        for variante in ("papeis", "mesmo-ator", "mesma-prova", "lente", "dup"):
            with self.subTest(variante=variante):
                r = rodada(1)
                r["achados"] = [defeito(1)]
                r["lentes"]["fluxo"]["status"] = "FALHOU"
                a = r["achados"][0]
                if variante == "papeis":
                    del a["papeis"]["arbitro"]
                elif variante == "mesmo-ator":
                    a["papeis"]["arbitro"]["ator"] = "CETICO"
                elif variante == "mesma-prova":
                    a["papeis"]["arbitro"]["evidencia"] = a["papeis"]["cetico"]["evidencia"]
                elif variante == "lente":
                    r["lentes"] = {}
                else:
                    r["achados"].append(deepcopy(a))
                with self.assertRaises(ciclo.CicloError):
                    ciclo.resumir(estado(config(), r))

    def test_orcamento_sem_aceitar_evento_pos_parada(self):
        r = rodada(1)
        r["custo"] = 3
        self.assertEqual(ciclo.resumir(estado(config(unidades=3), r))["parada"], "ORCAMENTO")
        for cfg, eventos in ((config(unidades=2), [r]),
                             (config(rodadas=1), [r, rodada(2)]),
                             (config(), [rodada(1), rodada(2), rodada(3)])):
            with self.assertRaises(ciclo.CicloError):
                ciclo.resumir(estado(cfg, *eventos))

    def test_nao_reutiliza_observacao_experimento_ou_rodada(self):
        a, b = rodada(1), rodada(2)
        for campo in ("id", "experimento", "lentes"):
            alterada = deepcopy(b)
            alterada[campo] = a[campo]
            with self.subTest(campo=campo), self.assertRaises(ciclo.CicloError):
                ciclo.resumir(estado(config(), a, alterada))

    def test_melhoria_keep_discard_inconclusivo_sem_drift(self):
        a, b, c, d = (rodada(n, "melhoria") for n in range(1, 5))
        b["melhoria"]["medida"]["valor"] = 9
        c["melhoria"]["medida"]["valor"] = 10
        d["efeitos"] = {}
        cfg = config("melhoria")
        res = ciclo.resumir(estado(cfg, a, b, c, d))
        self.assertEqual([r["detalhe"]["decisao"] for r in res["rodadas"]],
                         ["KEEP", "DISCARD", "INCONCLUSIVO", "INCONCLUSIVO"])
        self.assertEqual([r["seca"] for r in res["rodadas"]], [False, True, False, False])
        for k, v in (("protocolo", "outro"), ("baseline", "outro"), ("candidato", "base-1")):
            r = deepcopy(a)
            r["melhoria"][k] = v
            with self.assertRaises(ciclo.CicloError):
                ciclo.resumir(estado(cfg, r))
        a["efeitos"]["perda"]["status"] = "FALHOU"
        res = ciclo.resumir(estado(cfg, a))
        self.assertEqual(res["rodadas"][0]["detalhe"]["decisao"], "DISCARD")
        self.assertFalse(res["rodadas"][0]["seca"])

    def test_melhoria_keep_reseta_secas_e_sem_falsa_comparacao(self):
        a, b, c, d = (rodada(n, "melhoria") for n in range(1, 5))
        for r in (a, c, d):
            r["melhoria"]["medida"]["valor"] = 9
        res = ciclo.resumir(estado(config("melhoria"), a, b, c, d))
        self.assertEqual(res["parada"], "DUAS_SECAS")
        self.assertEqual([r["seca"] for r in res["rodadas"]], [True, False, True, True])
        r = rodada(1, "melhoria")
        r["melhoria"]["medida"]["evidencia"] = r["melhoria"]["controle"]["evidencia"]
        with self.assertRaises(ciclo.CicloError):
            ciclo.resumir(estado(config("melhoria"), r))

    def test_limiar_decimal_e_pendente_na_melhoria(self):
        cfg = config("melhoria")
        cfg["melhoria"]["delta_minimo"] = 0.2
        r = rodada(1, "melhoria")
        r["melhoria"]["controle"]["valor"] = 0.3
        r["melhoria"]["medida"]["valor"] = 0.1
        res = ciclo.resumir(estado(cfg, r))
        self.assertEqual(res["rodadas"][0]["detalhe"]["decisao"], "KEEP")
        r["achados"] = [defeito(1, "pendente")]
        res = ciclo.resumir(estado(cfg, r))
        self.assertEqual(res["rodadas"][0]["detalhe"]["decisao"], "INCONCLUSIVO")

    def test_carga_volume_limite_baseline_e_parcial(self):
        cfg = config("carga")
        res = ciclo.resumir(estado(cfg, rodada(1, "carga")))
        self.assertEqual(res["parada"], "VOLUME_PLANEJADO")
        self.assertEqual(res["secas_consecutivas"], 0)
        r = rodada(1, "carga")
        r["carga"]["medidas"][-1]["medida"]["valor"] = 70
        self.assertEqual(ciclo.resumir(estado(cfg, r))["parada"], "LIMITE_OPERACIONAL")
        r = rodada(1, "carga")
        r["carga"]["medidas"] = r["carga"]["medidas"][:1]
        self.assertIsNone(ciclo.resumir(estado(cfg, r))["parada"])
        r["carga"]["medidas"][0]["nivel"] = 10
        with self.assertRaises(ciclo.CicloError):
            ciclo.resumir(estado(cfg, r))
        r = rodada(1, "carga")
        r["carga"]["medidas"][0]["medida"] = medida("ausente", "NAO_MEDIDO")
        res = ciclo.resumir(estado(cfg, r))
        self.assertEqual(res["parada"], "LIMITE_OPERACIONAL")
        self.assertTrue(res["rodadas"][0]["detalhe"]["escalada_irregular"])

    def test_contrato_congelado_e_baseline_da_rodada(self):
        s = estado(config("melhoria"), rodada(1, "melhoria"))
        s["config"]["melhoria"]["delta_minimo"] = 1
        with self.assertRaises(ciclo.CicloError):
            ciclo.resumir(s)
        r = rodada(1)
        r["baseline"] = "outro"
        with self.assertRaises(ciclo.CicloError):
            ciclo.resumir(estado(config(), r))

    def test_rejeita_mistura_de_trilhas_e_campos_executaveis(self):
        r = rodada(1)
        r["comando"] = ["python", "fixture.py"]
        with self.assertRaises(ciclo.CicloError):
            ciclo.resumir(estado(config(), r))
        with self.assertRaises(ciclo.CicloError):
            ciclo.resumir(estado(config("carga"), rodada(1)))


class TestCicloCLI(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix="ciclo á ")
        self.addCleanup(self.tmp.cleanup)
        self.base = Path(self.tmp.name)
        self.config = self.base / "config.json"
        self.state = self.base / "estado.json"
        self.event = self.base / "rodada.json"
        self.write(self.config, config())

    def write(self, path, obj):
        path.write_text(json.dumps(obj), encoding="utf-8")

    def cli(self, *args, rc=0):
        proc = subprocess.run([sys.executable, "-B", "-X", "utf8", str(ROOT / "engstack.py"),
                               "ciclo", *map(str, args), "--json"],
                              cwd=self.base, capture_output=True, encoding="utf-8", timeout=10)
        self.assertEqual(proc.returncode, rc, proc.stderr)
        if rc:
            self.assertNotIn("Traceback", proc.stderr)
            return proc
        return json.loads(proc.stdout)

    def test_retomada_portatil_idempotencia_cancelamento_e_recusa(self):
        self.cli("iniciar", self.config, self.state)
        initial = self.state.read_bytes()
        self.cli("iniciar", self.config, self.state, rc=2)
        self.assertEqual(self.state.read_bytes(), initial)
        self.write(self.event, rodada(1))
        self.cli("registrar", self.state, self.event)
        saved = self.state.read_bytes()
        self.cli("registrar", self.state, self.event)
        self.assertEqual(self.state.read_bytes(), saved)
        outra = self.base / "outra" / "estado.json"
        outra.parent.mkdir()
        shutil.copyfile(self.state, outra)
        self.assertEqual(self.cli("resumo", outra), self.cli("resumo", self.state))
        for custo in (2, True, 1.0):
            self.write(self.event, {**rodada(1), "custo": custo})
            self.cli("registrar", outra, self.event, rc=2)
        self.assertEqual(outra.read_bytes(), saved)
        res = self.cli("cancelar", outra)
        self.assertEqual(res["parada"], "CANCELADO")
        self.assertEqual(res["rodadas_consumidas"], 1)
        self.assertEqual(self.cli("cancelar", outra), res)
        self.write(self.event, rodada(2))
        self.cli("registrar", outra, self.event, rc=2)
        self.assertEqual(self.cli("resumo", outra), res)
        self.assertEqual(self.state.read_bytes(), saved)

    def test_lock_cobre_read_modify_write_e_criacao(self):
        lock = self.state.with_name(self.state.name + ".lock")
        with ciclo._lock(self.state):
            self.cli("iniciar", self.config, self.state, rc=2)
            self.assertFalse(self.state.exists())
        self.assertFalse(lock.exists())
        self.cli("iniciar", self.config, self.state)
        antes = self.state.read_bytes()
        self.write(self.event, rodada(1))
        with ciclo._lock(self.state):
            self.cli("registrar", self.state, self.event, rc=2)
            self.cli("cancelar", self.state, rc=2)
            self.assertEqual(self.state.read_bytes(), antes)
        self.cli("registrar", self.state, self.event)
        self.assertEqual(self.cli("resumo", self.state)["rodadas_consumidas"], 1)
        self.assertFalse(lock.exists())

    def test_dois_processos_concorrentes_sem_perder_registro_aceito(self):
        def simultaneos(comandos):
            processos = [subprocess.Popen(
                [sys.executable, "-B", str(ROOT / "engstack.py"), "ciclo", *map(str, args)],
                cwd=self.base, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
                for args in comandos]
            try:
                for p in processos:
                    p.communicate(timeout=10)
                return [p.returncode for p in processos]
            finally:
                for p in processos:
                    if p.poll() is None:
                        p.kill()
                        p.communicate()

        inicial = ["iniciar", self.config, self.state]
        self.assertEqual(sorted(simultaneos([inicial, inicial])), [0, 2])
        eventos = [self.base / f"r-{n}.json" for n in (1, 2)]
        for n, path in enumerate(eventos, start=1):
            r = rodada(n)
            r["lentes"] = {}
            self.write(path, r)
        codigos = simultaneos([["registrar", self.state, p] for p in eventos])
        self.assertTrue(all(rc in (0, 2) for rc in codigos))
        self.assertGreaterEqual(codigos.count(0), 1)
        self.assertEqual(self.cli("resumo", self.state)["rodadas_consumidas"], codigos.count(0))
        for path in eventos:
            self.cli("registrar", self.state, path)
        self.assertEqual(self.cli("resumo", self.state)["rodadas_consumidas"], 2)

    def test_falha_gravacao_atomica_preserva_revisao(self):
        self.cli("iniciar", self.config, self.state)
        antes = self.state.read_bytes()
        self.write(self.event, rodada(1))
        with mock.patch.object(ciclo.os, "replace", side_effect=OSError("fixture")):
            with mock.patch("sys.stderr"):
                self.assertEqual(ciclo.cli_ciclo(["registrar", str(self.state), str(self.event)]), 2)
        self.assertEqual(self.state.read_bytes(), antes)
        self.assertFalse(self.state.with_name("estado.json.lock").exists())
        self.assertEqual(set(p.name for p in self.base.iterdir()), {"config.json", "estado.json", "rodada.json"})

    def test_recusa_estado_adulterado_e_entrada_indevida_sem_sobrescrever(self):
        self.cli("iniciar", self.config, self.state)
        antes = self.state.read_bytes()
        self.write(self.event, {**rodada(1), "comando": ["fixture"]})
        self.cli("registrar", self.state, self.event, rc=2)
        self.assertEqual(self.state.read_bytes(), antes)
        self.write(self.state, estado(config(), rodada(1), rodada(2), rodada(3)))
        self.cli("resumo", self.state, rc=2)
