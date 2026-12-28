"""Gate local: modo mais leve nao pode reduzir o risco declarado nem trocar teste por relato."""
from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def rota(*args: str) -> dict:
    proc = subprocess.run(
        [sys.executable, str(ROOT / "engstack.py"), "route", "--intencao", "construir", *args, "--json"],
        capture_output=True, text=True, timeout=10, check=True,
    )
    return json.loads(proc.stdout)


class RoteamentoProporcional(unittest.TestCase):
    def test_rapido_baixo_preserva_resultado_sem_delegacao(self):
        data = rota("--modo", "rapido", "--risco", "baixo")
        self.assertEqual(data["modo"], "rapido")
        self.assertEqual(data["skills"], ["construir"])
        self.assertFalse(data["memoria_ativa"])
        self.assertFalse(data["orquestracao_ativa"])
        self.assertEqual(data["nivel_pesquisa"], 0)
        self.assertNotIn("escalonamentos", data)  # caminho comum sem campos extras
        self.assertIn("check de seguranca sem falhas", data["provas_minimas"])
        self.assertIn("prova funcional positiva e negativa", data["provas_minimas"])

    def test_rapido_risco_medio_alto_nao_desativa_prova(self):
        for risco in ["medio", "alto"]:
            with self.subTest(risco=risco):
                data = rota("--modo", "rapido", "--risco", risco)
                self.assertEqual(data["modo"], "casa")
                self.assertEqual(data["modo_solicitado"], "rapido")
                self.assertEqual(data["risco"], risco)
                self.assertTrue(data["escalonamentos"])
                self.assertIn("prova funcional positiva e negativa", data["provas_minimas"])
                self.assertTrue(any("revisao " in p for p in data["provas_minimas"]))

    def test_pisos_explicitos_e_maximo_monotonico(self):
        for efeito, risco in [
            ("incerteza", "medio"), ("dados-duraveis", "alto"),
            ("contrato-publico", "alto"), ("permissoes", "alto"),
            ("efeito-externo", "alto"), ("irreversivel", "alto"),
        ]:
            with self.subTest(efeito=efeito):
                data = rota("--modo", "rapido", "--risco", "baixo", "--impacto", efeito)
                self.assertEqual(data["risco_informado"], "baixo")
                self.assertEqual(data["risco"], risco)
                self.assertEqual(data["modo"], "casa")
                self.assertEqual(data["impactos"], [efeito])
                self.assertTrue(data["escalonamentos"])
        data = rota("--modo", "casa", "--risco", "alto", "--impacto", "incerteza")
        self.assertEqual(data["risco"], "alto")
        data = rota("--modo", "rapido", "--risco", "baixo", "--impacto", "incerteza",
                    "--impacto", "efeito-externo", "--impacto", "incerteza")
        self.assertEqual(data["risco"], "alto")
        self.assertEqual(data["impactos"], ["incerteza", "efeito-externo"])

    def test_livre_explicitamente_escolhido_nao_ativa_metodo(self):
        data = rota("--modo", "livre", "--risco", "alto", "--impacto", "irreversivel")
        self.assertEqual(data["modo"], "livre")
        self.assertFalse(data["metodo_ativo"])
        self.assertEqual(data["skills"], [])
        self.assertEqual(data["provas_minimas"], [])
        self.assertFalse(data["orquestracao_ativa"])

    def test_risco_padrao_e_saidas_textuais_escalam_explicito(self):
        data = rota("--modo", "rapido")
        self.assertEqual(data["risco"], "medio")
        self.assertEqual(data["modo"], "casa")
        texto = subprocess.check_output(
            [sys.executable, str(ROOT / "engstack.py"), "route", "--intencao", "entregar",
             "--risco", "baixo", "--modo", "rapido", "--impacto", "efeito-externo"],
            text=True, timeout=5,
        )
        self.assertIn("modo: casa", texto)
        self.assertIn("risco: alto", texto)
        self.assertIn("escalonamento:", texto)
        self.assertIn("efeito-externo", texto)

    def test_impacto_desconhecido_recusado(self):
        proc = subprocess.run(
            [sys.executable, str(ROOT / "engstack.py"), "route", "--intencao", "construir",
             "--impacto", "inventado"], capture_output=True, text=True, timeout=10,
        )
        self.assertEqual(proc.returncode, 2)

    def test_ajuste_simples_usa_fonte_e_prova_ja_existentes(self):
        # Helper de diagnostico interno, sem consumidores/estado persistente.
        # A tarefa muda um rotulo, nao um contrato publico.
        with tempfile.TemporaryDirectory() as d:
            pasta = Path(d)
            subprocess.run(["git", "init", "-q", d], check=True, capture_output=True, timeout=5)
            app = pasta / "diagnostico.py"
            prova = pasta / "test_rotulo.py"
            prova.write_text(
                "import subprocess, sys\n"
                "p=subprocess.run([sys.executable, 'diagnostico.py'], capture_output=True, text=True)\n"
                "sys.exit(0 if p.returncode == 0 and p.stdout.strip() == 'estado: rascunho' else 1)\n",
                encoding="utf-8",
            )
            for rotulo, esperado_rc in [("rascunh", 1), ("rascunho", 0)]:
                app.write_text(f"print('estado: {rotulo}')\n", encoding="utf-8")
                p = subprocess.run([sys.executable, str(prova)], cwd=pasta,
                                   capture_output=True, timeout=5)
                self.assertEqual(p.returncode, esperado_rc)
            subprocess.run(["git", "-C", d, "add", "diagnostico.py", "test_rotulo.py"],
                           check=True, capture_output=True, timeout=5)
            check = subprocess.run(
                [sys.executable, str(ROOT / "engstack.py"), "check", "--repo", d, "--staged", "--json"],
                capture_output=True, text=True, timeout=10,
            )
            self.assertEqual(check.returncode, 0)
            # O mesmo teste executavel reprova antes e passa depois.
            # Nao exige novo contrato, ADR, ficha ou recibo duplicado.
            self.assertEqual(sorted(x.name for x in pasta.iterdir() if x.is_file()),
                             ["diagnostico.py", "test_rotulo.py"])
        data = rota("--modo", "rapido", "--risco", "baixo")
        self.assertEqual(data["skills"], ["construir"])
        self.assertIn("prova funcional positiva e negativa", data["provas_minimas"])

    def test_mudanca_local_pequena_com_consequencia_em_dados(self):
        # Dois programas sintéticos diferem por uma linha, mas um perde
        # o estado anterior. Nao escrevemos em quaisquer dados reais.
        base = "import json, pathlib, sys\np=pathlib.Path(sys.argv[1])\nitems=json.loads(p.read_text())\nitems.append(sys.argv[2])\np.write_text(json.dumps(items))\n"
        mutante = base.replace("items=json.loads(p.read_text())", "items=[]")
        with tempfile.TemporaryDirectory() as d:
            subprocess.run(["git", "init", "-q", d], check=True, capture_output=True, timeout=5)
            for script, oracle_rc in [(base, 0), (mutante, 1)]:
                arq = Path(d) / "app.py"
                arq.write_text(script, encoding="utf-8")
                subprocess.run(["git", "-C", d, "add", "app.py"], check=True,
                               capture_output=True, timeout=5)
                check = subprocess.run(
                    [sys.executable, str(ROOT / "engstack.py"), "check", "--repo", d, "--staged", "--json"],
                    capture_output=True, text=True, timeout=10,
                )
                self.assertEqual(check.returncode, 0)
                self.assertEqual(json.loads(check.stdout)["veredito"], "LIMPO")
                dados = Path(d) / "estado.json"
                dados.write_text('["anterior"]', encoding="utf-8")
                proc = subprocess.run([sys.executable, str(arq), str(dados), "nova"],
                                      capture_output=True, timeout=5)
                self.assertEqual(proc.returncode, 0)
                # check LIMPO e processo rc0 nos dois; a prova do requisito
                # de preservacao, feita sobre o estado real, derruba o mutante.
                oracle = subprocess.run(
                    [sys.executable, "-c", "import json,sys; "
                     "sys.exit(0 if json.load(open(sys.argv[1], encoding='utf-8')) "
                     "== ['anterior','nova'] else 1)", str(dados)],
                    capture_output=True, timeout=5,
                )
                self.assertEqual(oracle.returncode, oracle_rc)
        data = rota("--modo", "rapido", "--risco", "baixo", "--impacto", "dados-duraveis")
        self.assertEqual(data["risco"], "alto")
        self.assertIn("prova funcional positiva e negativa", data["provas_minimas"])
        self.assertIn("revisao adversarial em contexto limpo", data["provas_minimas"])

    def test_todas_intencoes_no_rapido_preservam_provas_da_casa_baixa(self):
        # Comparacao dos dois modos reais, sem copiar tabela de strings.
        for intencao in ("pesquisar", "planejar", "construir", "criar", "revisar",
                         "auditar", "entregar", "otimizar-ia"):
            with self.subTest(intencao=intencao):
                partes = [sys.executable, str(ROOT / "engstack.py"), "route",
                          "--intencao", intencao, "--risco", "baixo", "--json"]
                rapido = json.loads(subprocess.check_output([*partes, "--modo", "rapido"], timeout=5))
                casa = json.loads(subprocess.check_output([*partes, "--modo", "casa"], timeout=5))
                self.assertEqual(rapido["modo"], "rapido")
                self.assertEqual(rapido["nivel_pesquisa"], casa["nivel_pesquisa"])
                self.assertTrue(set(casa["provas_minimas"]) <= set(rapido["provas_minimas"]))
                self.assertTrue(set(rapido["skills"]) <= set(casa["skills"]))
