"""Contraprovas de busca não vazia e Unicode nos modos FTS5 e textual."""
from __future__ import annotations

import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from ferramentas.memoria.indice import suporta_fts5
from ferramentas.memoria.motor import MotorMemoria

ROOT = Path(__file__).resolve().parents[1]


def preparar_motor(raiz: Path, *, textual: bool) -> MotorMemoria:
    motor = MotorMemoria(raiz, forcar_sem_fts5=textual)
    for id_ficha, corpo in (
        ("idioma", "Lição de mandarim 中文 para estudo."),
        ("agronomia", "Decisão sobre cultivo de solo."),
        ("outro-idioma", "Урок sobre outra língua."),
        ("curso", "Curso de mandarim sem os caracteres chineses."),
    ):
        motor.guardar(id_ficha, "projeto", "decisao", "sessao:fixture", corpo)
    return motor


def ids(resultado: dict) -> set[str]:
    return {item["id"] for item in resultado["resultados"]}


class BuscaUnicode(unittest.TestCase):
    def _verificar_busca(self, textual: bool) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            motor = preparar_motor(Path(tmp) / "projeto", textual=textual)
            modo = "textual" if textual else "fts5"
            for consulta, esperado in (
                ("中文", {"idioma"}),
                ("中文 mandarim", {"idioma"}),
                ("中文字", set()),
                ("Урок", {"outro-idioma"}),
                ("?!", set()),
                ("🌱", set()),
                ("decisao", {"agronomia"}),
                ("decisão", {"agronomia"}),
                ("cult", {"agronomia"}),
                ("", {"idioma", "agronomia", "outro-idioma", "curso"}),
                ("  ", {"idioma", "agronomia", "outro-idioma", "curso"}),
            ):
                with self.subTest(modo=modo, consulta=consulta):
                    resultado = motor.buscar(consulta, "projeto")
                    self.assertEqual(resultado["modo_indice"], modo)
                    self.assertEqual(ids(resultado), esperado)
                    self.assertEqual(resultado["total"], len(esperado))
            for consulta, esperado in (("中文", {"idioma"}), ("?!", set())):
                with self.subTest(modo=modo, contexto=consulta):
                    contexto = motor.contexto(consulta, "projeto")
                    self.assertEqual({item["id"] for item in contexto["itens"]}, esperado)

    def test_textual(self) -> None:
        self._verificar_busca(textual=True)

    @unittest.skipUnless(suporta_fts5(), "FTS5 indisponível")
    def test_fts5(self) -> None:
        self._verificar_busca(textual=False)

    def test_cli_busca_e_contexto_nao_confundem_consulta_com_listagem(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            raiz = Path(tmp) / "projeto"
            preparar_motor(raiz, textual=False)
            env = dict(os.environ)
            env.pop("ENGSTACK_MEMORIA_PRIVADA", None)
            for cmd, consulta, campo, esperado in (
                ("buscar", "中文", "resultados", {"idioma"}),
                ("buscar", "?!", "resultados", set()),
                ("contexto", "中文", "itens", {"idioma"}),
                ("contexto", "?!", "itens", set()),
            ):
                with self.subTest(cmd=cmd, consulta=consulta):
                    proc = subprocess.run(
                        [sys.executable, "-B", str(ROOT / "engstack.py"), "memoria",
                         "--raiz", str(raiz), "--json", cmd, consulta],
                        capture_output=True, encoding="utf-8", env=env, timeout=10, check=True,
                    )
                    self.assertEqual({item["id"] for item in json.loads(proc.stdout)[campo]}, esperado)


if __name__ == "__main__":
    unittest.main()
