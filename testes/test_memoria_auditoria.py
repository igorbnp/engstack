"""Defeitos apontados pela conferencia da memoria (MEM-01 a MEM-10)."""
from __future__ import annotations

import contextlib
import io
import json
import os
import subprocess
import sys
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from ferramentas.memoria import ErroSegredo, ErroValidacao, cli_memoria
from ferramentas.memoria import motor as modulo_motor
from testes.test_memoria_uso import _Base


class _Cli(_Base):
    def cli(self, *args: str) -> tuple[int, str, str]:
        saida, erro = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(saida), contextlib.redirect_stderr(erro):
            rc = cli_memoria(["--raiz", str(self.raiz), "--privado", str(self.raiz.parent / "priv"), *args])
        return rc, saida.getvalue(), erro.getvalue()


class TestVerificar(_Cli):
    def test_mem01_dessincronizado_falha_mesmo_com_tamanho_e_mtime_iguais(self) -> None:
        self.motor.guardar("a1", "projeto", "decisao", "s", "cor verde")
        arq = self.raiz / "fichas" / "a1.md"
        st = arq.stat()
        arq.write_bytes(arq.read_bytes().replace(b"verde", b"cinza"))
        os.utime(arq, ns=(st.st_atime_ns, st.st_mtime_ns))
        res = self.motor.verificar("projeto")
        self.assertFalse(res["ok"])
        self.assertTrue(any("dessincronizado" in p for p in res["problemas"]))
        self.assertEqual(self.cli("verificar")[0], 1)
        self.motor.reindexar("projeto")
        self.assertEqual(self.cli("verificar")[0], 0)


class TestTetoDeTokens(_Cli):
    def conferir(self, teto: int, notas: int) -> None:
        # Sem reindexar a cada gravacao: a primeira consulta refaz o indice uma vez.
        with mock.patch.object(self.motor, "_reindexar_sem_lock"):
            for i in range(notas):
                self.motor.guardar(f"girafa-{i:03}", "projeto", "decisao", "s", f"girafa {i}", titulo="Mesmo titulo")
        rc, saida, _ = self.cli("contexto", "girafa", "--max-tokens", str(teto))
        self.assertEqual(rc, 0)
        self.assertLessEqual((len(saida) + 3) // 4, teto, saida)
        self.assertIn("girafa-", saida)
        self.assertIn("conflitos: [{", saida)

    def test_mem04_60_notas_teto_200(self) -> None:
        self.conferir(200, 60)

    def test_mem04_500_conflitos_teto_1000(self) -> None:
        self.conferir(1000, 500)


class TestRepetirSubstituir(_Base):
    def test_mem05_queda_antes_de_reindexar(self) -> None:
        self.motor.guardar("v1", "projeto", "preferencia", "s", "Azul.", titulo="Cor do tema")

        def trocar(corpo: str = "Verde."):
            return self.motor.substituir("v1", "v2", "projeto", revisao_esperada=1, origem="s", corpo=corpo)

        with mock.patch.object(self.motor, "_reindexar_sem_lock", side_effect=OSError("queda")):
            with self.assertRaises(OSError):
                trocar()
        with self.assertRaises(Exception):
            trocar("Roxo.")
        res = trocar()
        self.assertEqual((res["antiga"].estado, res["antiga"].revisao, res["nova"].id), ("substituida", 2, "v2"))
        self.assertEqual(self.ids("tema"), ["v2"])


class TestAprovar(_Cli):
    def test_mem06_recusa_segunda_proposta_para_a_mesma_ficha(self) -> None:
        self.motor.guardar("a1", "projeto", "decisao", "s", "verde um")
        for nome in ("b2", "b3"):
            self.motor.propor(nome, "projeto", "decisao", "s", f"verde {nome}", substitui="a1")
        self.motor.aprovar("b2", "projeto")
        with self.assertRaisesRegex(ErroValidacao, r"atual e 'b2'.*substituir --antigo b2"):
            self.motor.aprovar("b3", "projeto")
        self.assertEqual(self.motor.obter("b3", "projeto").estado, "proposta")
        self.assertEqual(self.ids("verde"), ["b2"])

    def test_mem10_registra_quem_aprovou_sem_email(self) -> None:
        subprocess.run(["git", "init", "-q", str(self.raiz)], check=True)

        def nome_git(nome: str) -> None:
            subprocess.run(["git", "-C", str(self.raiz), "config", "user.name", nome], check=True)

        for ficha_id in ("p1", "p2", "p3", "p4"):
            self.motor.propor(ficha_id, "projeto", "decisao", "s", ficha_id)
        nome_git("Fulana de Teste")
        self.assertEqual(self.cli("aprovar", "--id", "p1")[0], 0)
        self.assertEqual(self.cli("aprovar", "--id", "p2", "--por", "Beltrano")[0], 0)
        self.assertEqual(self.motor.obter("p1", "projeto").extras["aprovado_por"], "Fulana de Teste")
        self.assertEqual(self.motor.obter("p2", "projeto").extras["aprovado_por"], "Beltrano")
        email = "fulana" + "@" + "example.org"
        nome_git(email)
        self.assertEqual(self.cli("aprovar", "--id", "p3")[0], 0)
        self.assertNotIn("aprovado_por", self.motor.obter("p3", "projeto").extras)
        self.assertEqual(self.cli("aprovar", "--id", "p4", "--por", email)[0], 1)
        self.assertEqual(self.motor.obter("p4", "projeto").estado, "proposta")


class TestSenhas(_Base):
    def test_mem07_variantes_recusadas(self) -> None:
        nome, ano = "Casa", "2024"
        for i, corpo in enumerate((
            f"senha do wifi era {nome}{ano}",
            f"a senha e {nome}{ano}!",
            f"a senha: {nome} {ano}!",
            f"senha: '{nome} {ano}!'",
            "senha: " + "12345678",
            "a senha do cofre e " + "123456",
            "senha " + "654321",
            "o PIN: " + "482913",
            "pin " + "482913",
            "API key: " + "abcdefghijklmnop",
            "api key " + "abc123def456",
        )):
            with self.subTest(corpo=corpo), self.assertRaises(ErroSegredo):
                self.motor.guardar(f"n{i}", "projeto", "decisao", "s", corpo)

    def test_mem07_frases_legitimas_aceitas(self) -> None:
        for i, corpo in enumerate((
            "A politica de senha exige troca a cada 90 dias.",
            "Senha: minimo de 12 caracteres.",
            "senha: minimo 12 caracteres",
            "a senha era pedida no primeiro acesso",
            "o pin 13 do conector fica livre",
            "a api key fica no cofre",
            "API key authentication is required",
        )):
            with self.subTest(corpo=corpo):
                self.motor.guardar(f"ok{i}", "projeto", "decisao", "s", corpo)


class TestEsquecerInexistente(_Cli):
    def test_mem08_id_errado_nao_grava_e_nao_vira_sucesso(self) -> None:
        self.motor.guardar("certo", "privado", "preferencia", "s", "x")
        priv = self.raiz.parent / "priv"

        def foto():
            return {p.relative_to(priv).as_posix(): p.read_bytes() for p in priv.rglob("*") if p.is_file()}

        antes = foto()
        for _ in range(2):
            rc, _saida, erro = self.cli("esquecer", "--id", "errado")
            self.assertEqual(rc, 1)
            self.assertIn("ATENCAO", erro)
            self.assertNotIn("bloqueado", erro)
            self.assertEqual(foto(), antes)
        self.motor.guardar("errado", "privado", "preferencia", "s", "agora existe")


class TestIgnoradas(_Cli):
    def test_mem09_buscar_e_contexto_avisam(self) -> None:
        self.motor.guardar("a1", "projeto", "decisao", "s", "cor verde")
        (self.raiz / "fichas" / "quebrada.md").write_text("---\nid: quebrada\n", encoding="utf-8")
        for cmd in ("buscar", "contexto"):
            for vez in ("reconstruindo", "indice pronto"):
                with self.subTest(cmd=cmd, vez=vez):
                    rc, saida, erro = self.cli(cmd, "verde", "--json")
                    self.assertEqual(rc, 0)
                    self.assertIn("IGNORADA: quebrada.md", erro)
                    self.assertTrue(json.loads(saida)["ignoradas"][0].startswith("quebrada.md"))
                    rc, saida, erro = self.cli(cmd, "verde")
                    self.assertEqual(rc, 0)
                    self.assertIn("IGNORADA: quebrada.md", erro)
                    self.assertNotIn("quebrada", saida)


if __name__ == "__main__":
    unittest.main()
