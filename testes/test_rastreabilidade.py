"""Contraprovas do rastreio estrutural (não é verificador de mérito)."""
from __future__ import annotations

import copy
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from ferramentas.qualidade.rastreabilidade import validar_rastreio

ROOT = Path(__file__).resolve().parent.parent


def manifesto() -> dict:
    return {
        "versao": 1,
        "requisitos": [
            {"id": "R-1", "origem": "CONTRATO.md#R-1", "tipo": "funcional",
             "alvo": "Listar um registro importado", "critico": False},
            {"id": "Q-1", "origem": "CONTRATO.md#Q-1", "tipo": "qualidade",
             "alvo": "Entrada invalida nao modifica arquivo", "critico": True,
             "cenario": {
                 "fonte": "operador", "estimulo": "lote invalido",
                 "ambiente": "arquivo preexistente", "artefato": "catalogo",
                 "resposta": "recusa lote", "medida": "zero alteracoes"
             }}
        ],
        "decisoes": [{"id": "ADR-1", "referencia": "ADR-1.md", "requisitos": ["Q-1"]}],
        "fatias": [
            {"id": "T-1", "desenho": "importar e listar", "requisitos": ["R-1", "Q-1"],
             "decisoes": ["ADR-1"]}
        ],
        "provas": [
            {"id": "P-1", "fatia": "T-1", "requisitos": ["R-1", "Q-1"], "tipo": "positiva",
             "criterio": "lote valido recuperavel", "estado": "PASSOU", "evidencia": "recibo-a"},
            {"id": "P-2", "fatia": "T-1", "requisitos": ["Q-1"], "tipo": "negativa",
             "criterio": "lote invalido sem mutacao", "estado": "NAO_MEDIDO", "evidencia": None}
        ]
    }


class TestRastreabilidade(unittest.TestCase):
    def test_estrutura_nao_atesta_prova(self):
        result = validar_rastreio(manifesto())
        self.assertEqual(result["estrutura"], "PASSOU")
        self.assertEqual(result["evidencia_executada"], "NAO_MEDIDO")
        self.assertEqual(result["pendencias_declaradas"], ["P-2"])
        dados = manifesto()
        dados["provas"][1].update(estado="PASSOU", evidencia="referencia-nao-verificada")
        result = validar_rastreio(dados)
        self.assertEqual(result["estrutura"], "PASSOU")
        self.assertEqual(result["pendencias_declaradas"], [])
        self.assertEqual(result["evidencia_executada"], "NAO_MEDIDO")

    def test_contraprovas(self):
        mutacoes = {
            "sem_positiva": lambda x: x["provas"][0].update(requisitos=["R-1"]),
            "critico_sem_negativa": lambda x: x["provas"].pop(),
            "origem_ausente": lambda x: x["requisitos"][0].pop("origem"),
            "cenario_incompleto": lambda x: x["requisitos"][1]["cenario"].pop("medida"),
            "prova_sem_evidencia_declarada": lambda x: x["provas"][0].update(evidencia=None),
            "decisao_sem_fatia": lambda x: x["fatias"][0].update(decisoes=[]),
            "prova_fatia_inexistente": lambda x: x["provas"][0].update(fatia="T-404"),
            "prova_requisito_inexistente": lambda x: x["provas"][0].update(requisitos=["R-404"]),
            "fatia_sem_prova": lambda x: x["fatias"].append(
                {"id":"T-2","desenho":"outra","requisitos":["R-1"],"decisoes":[]}),
            "id_duplicado": lambda x: x["provas"].append(copy.deepcopy(x["provas"][0])),
            "ref_duplicada": lambda x: x["fatias"][0].update(requisitos=["R-1","R-1"]),
            "versao_futura": lambda x: x.update(versao=2),
            "critico_tipo_errado": lambda x: x["requisitos"][0].update(critico=1),
            "estrutura_invalidada": lambda x: x["provas"][0].update(requisitos=[{}]),
        }
        for caso, mutar in mutacoes.items():
            with self.subTest(caso=caso):
                dados = manifesto()
                mutar(dados)
                r = validar_rastreio(dados)
                self.assertEqual(r["estrutura"], "FALHOU", r)
                self.assertEqual(r["evidencia_executada"], "NAO_MEDIDO")
                self.assertTrue(r["achados"])

    def test_revisao_nao_herda_provas_de_outra_fatia(self):
        # Caso independente: Q-1 tem provas em T-1; T-2 declara Q-1 e R-2,
        # mas comprova apenas R-2. A cobertura global escondia a lacuna T-2/Q-1.
        d = manifesto()
        d["provas"][1].update(estado="PASSOU", evidencia="recibo-b")
        d["requisitos"].append({"id":"R-2","origem":"CONTRATO.md#R-2",
                                "tipo":"funcional","alvo":"Relatorio","critico":False})
        d["fatias"].append({"id":"T-2","desenho":"relatorio integral",
                            "requisitos":["Q-1","R-2"],"decisoes":["ADR-1"]})
        d["provas"].append({"id":"P-3","fatia":"T-2","requisitos":["R-2"],
                            "tipo":"positiva","criterio":"relatorio correto",
                            "estado":"PASSOU","evidencia":"recibo-c"})
        r = validar_rastreio(d)
        self.assertEqual(r["estrutura"], "FALHOU")
        self.assertIn("T-2/Q-1", r["achados"][0])
        d["provas"][-1]["requisitos"].append("Q-1")
        r = validar_rastreio(d)
        self.assertEqual(r["estrutura"], "FALHOU")
        self.assertIn("contraprova negativa", r["achados"][0])
        d["provas"].append({"id":"P-4","fatia":"T-2","requisitos":["Q-1"],
                            "tipo":"negativa","criterio":"relatorio invalido sem perda",
                            "estado":"PASSOU","evidencia":"recibo-d"})
        r = validar_rastreio(d)
        self.assertEqual(r["estrutura"], "PASSOU")
        self.assertEqual(r["evidencia_executada"], "NAO_MEDIDO")
        with tempfile.TemporaryDirectory(prefix="rastreio revisao ") as tmp:
            p = Path(tmp) / "rastreio.json"
            p.write_text(json.dumps(d), encoding="utf-8")
            base = [sys.executable, "-B", "-m", "ferramentas.qualidade.rastreabilidade", str(p), "--entrega"]
            proc = subprocess.run(base, cwd=ROOT, capture_output=True, text=True, timeout=10)
            self.assertEqual(proc.returncode, 0, proc.stderr)
            d["provas"].pop()
            d["provas"][-1]["requisitos"].remove("Q-1")
            p.write_text(json.dumps(d), encoding="utf-8")
            proc = subprocess.run(base, cwd=ROOT, capture_output=True, text=True, timeout=10)
            self.assertEqual(proc.returncode, 1)
            self.assertIn("T-2/Q-1", proc.stdout)

    def test_sem_ADR_nova_legitimo(self):
        d = manifesto()
        d["decisoes"] = []
        d["fatias"][0]["decisoes"] = []
        self.assertEqual(validar_rastreio(d)["estrutura"], "PASSOU")

    def test_cli_fase_e_entrada_invalida(self):
        with tempfile.TemporaryDirectory(prefix="rastreio sintético ") as tmp:
            p = Path(tmp) / "manifesto.json"
            base = [sys.executable, "-B", "-m", "ferramentas.qualidade.rastreabilidade", str(p)]
            d = manifesto()
            p.write_text(json.dumps(d), encoding="utf-8")
            antes = p.read_bytes()
            for args, rc in [(base, 0), (base + ["--entrega"], 1)]:
                proc = subprocess.run(args, cwd=ROOT, capture_output=True, text=True, timeout=10)
                self.assertEqual(proc.returncode, rc, proc.stderr)
                self.assertEqual(json.loads(proc.stdout)["estrutura"], "PASSOU")
                self.assertEqual(p.read_bytes(), antes)
            d["provas"][1].update(estado="PASSOU", evidencia="recibo-b")
            p.write_text(json.dumps(d), encoding="utf-8")
            proc = subprocess.run(base + ["--entrega"], cwd=ROOT, capture_output=True, text=True, timeout=10)
            self.assertEqual(proc.returncode, 0, proc.stderr)
            self.assertEqual(json.loads(proc.stdout)["evidencia_executada"], "NAO_MEDIDO")
            p.write_text('{"versao": 1, "versao": 1}', encoding="utf-8")
            proc = subprocess.run(base, cwd=ROOT, capture_output=True, text=True, timeout=10)
            self.assertEqual(proc.returncode, 1)
            self.assertEqual(json.loads(proc.stdout)["estrutura"], "FALHOU")


if __name__ == "__main__":
    unittest.main()
