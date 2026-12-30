"""Equivalencia e falhas da rota em lote pela CLI publica."""

from __future__ import annotations

import json
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CLI = ROOT / "engstack.py"


def _cli(*args: str, raw: bytes = b"") -> subprocess.CompletedProcess[bytes]:
    return subprocess.run(
        [sys.executable, "-B", "-X", "utf8", str(CLI), *args],
        cwd=ROOT, input=raw, capture_output=True, timeout=30, check=False,
    )


def _batch(items: list) -> subprocess.CompletedProcess[bytes]:
    return _cli("route-batch", raw=json.dumps(items).encode("utf-8"))


class TestRouteBatch(unittest.TestCase):
    def test_equivalencia_route_json(self) -> None:
        casos = [
            ({"intencao": "pesquisar"}, ["--intencao", "pesquisar"]),
            ({"intencao": "planejar", "risco": "medio", "perfil": "cli"},
             ["--intencao", "planejar", "--risco", "medio", "--perfil", "cli"]),
            ({"intencao": "construir", "modo": "rapido"},
             ["--intencao", "construir", "--modo", "rapido"]),
            ({"intencao": "criar", "modo": "rapido", "risco": "baixo",
              "impactos": ["dados-duraveis", "dados-duraveis", "incerteza"]},
             ["--intencao", "criar", "--modo", "rapido", "--risco", "baixo",
              "--impacto", "dados-duraveis", "--impacto", "dados-duraveis", "--impacto", "incerteza"]),
            ({"intencao": "auditar", "risco": "alto"},
             ["--intencao", "auditar", "--risco", "alto"]),
            ({"intencao": "entregar", "modo": "livre", "perfil": "web"},
             ["--intencao", "entregar", "--modo", "livre", "--perfil", "web"]),
            ({"intencao": "revisar", "risco": "medio", "perfil": "web"},
             ["--intencao", "revisar", "--risco", "medio", "--perfil", "web"]),
            ({"intencao": "enxugar", "modo": "rapido", "risco": "medio"},
             ["--intencao", "enxugar", "--modo", "rapido", "--risco", "medio"]),
            ({"intencao": "otimizar-ia"}, ["--intencao", "otimizar-ia"]),
        ]
        esperado = []
        for i, (_, args) in enumerate(casos):
            proc = _cli("route", *args, "--json")
            self.assertEqual(proc.returncode, 0, proc.stderr)
            esperado.append({"indice": i, "exit": 0, "rota": json.loads(proc.stdout)})
        lote = _batch([item for item, _ in casos])
        self.assertEqual(lote.returncode, 0, lote.stderr)
        self.assertEqual(lote.stderr, b"")
        self.assertEqual(json.loads(lote.stdout), {"resultados": esperado})
        self.assertTrue(esperado[1]["rota"]["perfil"]["presente"])
        self.assertEqual(esperado[3]["rota"]["risco"], "alto")
        self.assertEqual(esperado[3]["rota"]["modo"], "casa")
        self.assertFalse(esperado[5]["rota"]["metodo_ativo"])

    def test_erros_por_item_e_isolamento(self) -> None:
        valido = {"intencao": "criar", "modo": "rapido"}
        invalidos = [
            {}, None, [], 3, {"intencao": "check"},
            {"intencao": "criar", "comando": ["publicar"]},
            {"intencao": 1}, {"intencao": "criar", "modo": None},
            {"intencao": "criar", "risco": "invalido"},
            {"intencao": "criar", "perfil": ".."},
            {"intencao": "criar", "impactos": "incerteza"},
            {"intencao": "criar", "impactos": [{"invalido": True}]},
            {"intencao": "criar", "impactos": ["invalido"]},
        ]
        lote = _batch([valido, *invalidos, valido])
        self.assertEqual(lote.returncode, 2)
        self.assertEqual(lote.stderr, b"")
        saida = json.loads(lote.stdout)["resultados"]
        self.assertEqual([r["indice"] for r in saida], list(range(len(invalidos) + 2)))
        self.assertEqual([r["exit"] for r in saida], [0] + [2] * len(invalidos) + [0])
        self.assertEqual(saida[0]["rota"], saida[-1]["rota"])
        for r in saida[1:-1]:
            self.assertIn("erro", r)
            self.assertNotIn("rota", r)
        self.assertNotIn(b"publicar", lote.stdout)

    def test_entrada_recusada_sem_resultados_parciais(self) -> None:
        invalidos = [
            b"", b"[", b"\xff", b"{}", b"[]", b"true",
            b'[{"intencao":"criar","intencao":"pesquisar"}]',
            b'[{"intencao":"criar","impactos":[{"x":1,"x":2}]}]',
            b'[{"intencao":"criar","risco":NaN}]',
            b'[{"intencao":"criar","risco":Infinity}]',
            b'[]{}',
            json.dumps([{"intencao":"criar"}] * 129).encode("utf-8"),
            b" " * 65537,
        ]
        for raw in invalidos:
            with self.subTest(raw=raw[:60]):
                lote = _cli("route-batch", raw=raw)
                self.assertEqual(lote.returncode, 2)
                self.assertEqual(lote.stderr, b"")
                saida = json.loads(lote.stdout)
                self.assertEqual(saida["resultados"], [])
                self.assertTrue(saida["erro"])

    def test_limites_e_help(self) -> None:
        profundo = _cli("route-batch", raw=b"[" * 16000 + b"]" * 16000)
        self.assertEqual(profundo.returncode, 2)
        self.assertEqual(profundo.stderr, b"")
        saida = json.loads(profundo.stdout)
        self.assertTrue(saida.get("erro") or saida["resultados"][0]["exit"] == 2)
        raw = b'[{"intencao":"criar"}]'
        lote = _cli("route-batch", raw=raw + b" " * (65536 - len(raw)))
        self.assertEqual(lote.returncode, 0, lote.stderr)
        lote = _cli("route-batch", raw=raw + b" " * (65537 - len(raw)))
        self.assertEqual(lote.returncode, 2)
        self.assertEqual(json.loads(lote.stdout)["resultados"], [])
        lote = _batch([{"intencao":"criar"}] * 128)
        self.assertEqual(lote.returncode, 0, lote.stderr)
        self.assertEqual(len(json.loads(lote.stdout)["resultados"]), 128)
        self.assertEqual(_cli("route-batch", "--help").returncode, 0)


if __name__ == "__main__":
    unittest.main()
