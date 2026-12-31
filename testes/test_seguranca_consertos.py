"""Consertos da conferencia p10/p15: um teste por item relatado.

Todo valor e sintetico e montado em tempo de execucao.
"""
from __future__ import annotations

import io
import json
import os
import pathlib
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from ferramentas.seguranca import historico, pii, publicar, skill_scan, staged_audit
from ferramentas.seguranca.cli import run_check

SEGREDO = "gh" + "p_" + ("Ab12" * 7)
CPF = "529.982." + "247-25"
CNPJ = "11.222.333/" + "0001-81"
CARTAO = " ".join(("4111", "1111", "1111", "1111"))
TELEFONE = "(11) " + "91234-" + "5678"


def _git(pasta: Path, *args: str, entrada: bytes | None = None) -> str:
    return subprocess.run(
        ["git", "-c", "user.name=T", "-c", "user.email=t@example.invalid", "-c", "core.autocrlf=false",
         "-c", "protocol.file.allow=always", "-C", str(pasta), *args],
        input=entrada, capture_output=True, check=True,
    ).stdout.decode("utf-8", errors="replace")


class _ComRepo(unittest.TestCase):
    def pasta(self) -> Path:
        tmp = tempfile.TemporaryDirectory(prefix="seg-con-", ignore_cleanup_errors=True)
        self.addCleanup(tmp.cleanup)
        return Path(tmp.name).resolve()

    def gravar(self, raiz: Path, arquivos: dict[str, bytes | str]) -> Path:
        for nome, dado in arquivos.items():
            alvo = raiz / nome
            alvo.parent.mkdir(parents=True, exist_ok=True)
            alvo.write_bytes(dado.encode() if isinstance(dado, str) else dado)
        return raiz

    def repo(self, arquivos: dict[str, bytes | str], commit: bool = True, base: Path | None = None) -> Path:
        raiz = (base or self.pasta()) / "r"
        raiz.mkdir()
        _git(raiz, "init", "-q")
        self.gravar(raiz, arquivos)
        _git(raiz, "add", "-A", "-f")
        if commit:
            _git(raiz, "commit", "-qm", "c")
        return raiz

    def cli(self, *args: str) -> tuple[int, str]:
        saida = io.StringIO()
        with redirect_stdout(saida), redirect_stderr(saida):
            rc = run_check(list(args))
        return rc, saida.getvalue()

    def publicar(self, raiz: Path, permitidos: list[str], **extra) -> dict:
        extra.setdefault("permitir_sem_pii_local", True)
        return publicar.exportar_copia_limpa(raiz, raiz.parent / "copia", permitidos=permitidos, **extra)


class TestGitNaoExecutaConfigDoRepo(_ComRepo):
    """p10-3 / p10-17."""

    def rodar_tudo(self, raiz: Path) -> None:
        self.cli("--repo", str(raiz), "--staged", "--historico")
        self.publicar(raiz, ["a.txt"])

    def test_fsmonitor(self) -> None:
        raiz = self.repo({"a.txt": "1\n"})
        marca = raiz.parent / "marca"
        _git(raiz, "config", "core.fsmonitor", f"touch '{marca.as_posix()}' #")
        self.rodar_tudo(raiz)
        self.assertFalse(marca.exists())

    def test_filtro_clean_e_process(self) -> None:
        for chave in ("clean", "process"):
            with self.subTest(chave=chave):
                raiz = self.repo({"a.txt": "1\n"})
                marca = raiz.parent / "marca"
                (raiz / ".git" / "info").mkdir(exist_ok=True)
                (raiz / ".git" / "info" / "attributes").write_text("* filter=x\n", encoding="utf-8")
                _git(raiz, "config", f"filter.x.{chave}", f"touch '{marca.as_posix()}'; cat")
                _git(raiz, "config", "filter.x.required", "true")
                (raiz / "a.txt").write_bytes(b"2\n")
                self.rodar_tudo(raiz)
                self.assertFalse(marca.exists())

    def test_gpg_no_log(self) -> None:
        raiz = self.repo({"a.txt": "1\n"})
        marca = raiz.parent / "marca"
        programa = raiz.parent / "gpg.sh"
        programa.write_text(f"#!/bin/sh\ntouch '{marca.as_posix()}'\n", encoding="utf-8", newline="\n")
        programa.chmod(0o755)
        arvore = _git(raiz, "rev-parse", "HEAD^{tree}").strip()
        commit = (f"tree {arvore}\nauthor T <t@example.invalid> 1 +0000\ncommitter T <t@example.invalid> 1 +0000\n"
                  "gpgsig -----BEGIN PGP SIGNATURE-----\n x\n -----END PGP SIGNATURE-----\n\nc\n")
        sha = _git(raiz, "hash-object", "-t", "commit", "-w", "--stdin", entrada=commit.encode()).strip()
        _git(raiz, "update-ref", "HEAD", sha)
        _git(raiz, "config", "log.showSignature", "true")
        _git(raiz, "config", "gpg.program", programa.as_posix())
        self.rodar_tudo(raiz)
        self.assertFalse(marca.exists())

    def test_filtro_dentro_de_submodulo(self) -> None:
        base = self.pasta()
        (base / "s").mkdir()
        origem = self.repo({"b.txt": "1\n"}, base=base / "s")
        raiz = self.repo({"a.txt": "1\n"}, base=base)
        _git(raiz, "submodule", "add", "-q", origem.as_posix(), "sub")
        _git(raiz, "commit", "-qm", "sub")
        marca = base / "marca"
        modulo = raiz / ".git" / "modules" / "sub"
        (modulo / "info").mkdir(exist_ok=True)
        (modulo / "info" / "attributes").write_text("* filter=x\n", encoding="utf-8")
        _git(raiz / "sub", "config", "filter.x.clean", f"touch '{marca.as_posix()}'; cat")
        (raiz / "sub" / "b.txt").write_bytes(b"2\n")
        self.rodar_tudo(raiz)
        self.assertFalse(marca.exists())


class TestSkillNaoAbreProtegido(_ComRepo):
    """p15-18."""

    def test_lista_sem_abrir(self) -> None:
        raiz = self.gravar(self.pasta(), {
            "SKILL.md": "ok", ".env": "TOKEN=" + SEGREDO, "cofre/s.txt": "x", "chave.pem": "x",
        })
        abrir = io.open

        def vigia(arquivo, *args, **kwargs):
            caminho = Path(str(arquivo))
            if caminho.name in (".env", "chave.pem") or "cofre" in caminho.parts:
                raise AssertionError(f"abriu arquivo protegido: {caminho.name}")
            return abrir(arquivo, *args, **kwargs)

        with mock.patch("io.open", vigia), mock.patch("builtins.open", vigia):
            res = skill_scan.escanear_skill(raiz)
            for alvo in (raiz / ".env", raiz / "cofre" / "s.txt", raiz / "cofre"):
                self.assertEqual(skill_scan.escanear_skill(alvo)["veredito"], "RECUSADO")
        self.assertEqual(res["veredito"], "RECUSADO")
        self.assertEqual(res["arquivos_lidos"], 1)
        self.assertEqual({a["caminho"] for a in res["achados"]}, {".env", "cofre/s.txt", "chave.pem"})
        self.assertEqual({a["id"] for a in res["achados"]}, {"PROT-001"})


class TestNomesNaoMedidos(_ComRepo):
    """p10-1."""

    def test_veredito_diz_junto(self) -> None:
        raiz = self.repo({"a.txt": "1"}, commit=False)
        rc, texto = self.cli("--repo", str(raiz))
        self.assertEqual(rc, 0)
        self.assertIn("veredito: LIMPO; nomes pessoais NAO_MEDIDO", texto)
        dados = json.loads(self.cli("--repo", str(raiz), "--json")[1])
        self.assertEqual(dados["veredito"], "LIMPO")
        self.assertEqual(dados["veredito_linha"], "LIMPO; nomes pessoais NAO_MEDIDO")
        lista = raiz.parent / "nomes.txt"
        lista.write_text("Fulana Beltrana\n", encoding="utf-8")
        texto = self.cli("--repo", str(raiz), "--pessoal", str(lista))[1]
        self.assertIn("veredito: LIMPO (nomes_pessoais=OK)", texto)


class TestCopiaBloqueada(_ComRepo):
    """p10-4."""

    def sobras(self, raiz: Path) -> list[Path]:
        return list(raiz.parent.glob(".nao-publicar-*"))

    def test_apaga_por_padrao_e_mantem_a_pedido(self) -> None:
        raiz = self.repo({"a.txt": "k=" + SEGREDO})
        alheia = raiz.parent / ".nao-publicar-alheia"
        alheia.mkdir()
        res = self.publicar(raiz, ["a.txt"])
        self.assertEqual(res["veredito"], "RECUSADO")
        self.assertNotIn("copia_isolada", res)
        self.assertEqual(self.sobras(raiz), [alheia])
        res = self.publicar(raiz, ["a.txt"], manter_copia=True)
        self.assertTrue(Path(res["copia_isolada"]).is_dir())

    def test_cli_manter_copia(self) -> None:
        raiz = self.repo({"a.txt": "k=" + SEGREDO, "l.json": '{"permitidos": ["a.txt"]}'})
        args = [str(raiz), "--destino", str(raiz.parent / "copia"), "--lista", str(raiz / "l.json"),
                "--permitir-sem-pii-local"]
        with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
            self.assertEqual(publicar.cli_publicar(args), 1)
            self.assertEqual(self.sobras(raiz), [])
            self.assertEqual(publicar.cli_publicar([*args, "--manter-copia"]), 1)
        self.assertEqual(len(self.sobras(raiz)), 1)

    def test_nao_apaga_pasta_que_ja_existia(self) -> None:
        raiz = self.repo({"a.txt": "1"})
        antiga = raiz.parent / ".nao-publicar-fixo"
        antiga.mkdir()
        with mock.patch.object(publicar.uuid, "uuid4", return_value=mock.Mock(hex="fixo")):
            res = self.publicar(raiz, ["a.txt"])
        self.assertEqual(res["veredito"], "NAO_MEDIDO")
        self.assertTrue(antiga.is_dir())


class TestListaPessoalHostil(_ComRepo):
    """p10-5."""

    def test_json_aninhado_vira_nao_medido(self) -> None:
        arq = self.gravar(self.pasta(), {"n.json": "[" * 100_000}) / "n.json"
        self.assertEqual(pii.carregar_nomes_locais(arq), ([], [], "NAO_MEDIDO"))


class TestSkillComandos(_ComRepo):
    """p10-6 e p10-9."""

    def veredito(self, texto: str) -> str:
        return skill_scan.escanear_skill(self.gravar(self.pasta(), {"SKILL.md": texto + "\n"}))["veredito"]

    def test_remove_item_em_qualquer_ordem(self) -> None:
        for texto in ("Remove-Item -Force -Recurse C:/", "Remove-Item C:/x -Recurse -Force",
                      "Remove-Item -Force C:/x -Recurse"):
            with self.subTest(texto=texto):
                self.assertEqual(self.veredito(texto), "RECUSADO")

    def test_baixar_arquivo_pede_revisao(self) -> None:
        url = "https://e.example/a.sh"
        for texto in (
            f"curl -o a.sh {url}", f"curl -fsSLO {url}", f"curl {url} --output a.sh", f"curl {url} > a.sh",
            f"wget {url}", f"wget -q -O a.sh {url}", f"Invoke-WebRequest {url} -OutFile a.sh",
            f"iwr -Uri {url} -OutFile a.sh", f"Nunca rode curl -o a.sh {url}",
        ):
            with self.subTest(texto=texto):
                self.assertEqual(self.veredito(texto), "REVISAR")

    def test_sem_baixar_arquivo_continua_livre(self) -> None:
        url = "https://e.example/a.json"
        for texto in (
            f"curl -s {url}", f"curl -s -o /dev/null {url}", f"wget -qO- {url} | jq .", f"wget --spider {url}",
            "curl <url> 2>&1", "Use curl ou wget para testar.", f"Invoke-WebRequest {url}",
        ):
            with self.subTest(texto=texto):
                self.assertEqual(self.veredito(texto), "SEM_ACHADOS")


class TestCredencialDeGerenciadorDePacote(_ComRepo):
    """p10-13."""

    def tipos(self, raiz: Path) -> list[set[str]]:
        return [{a["tipo"] for a in res["achados"]}
                for res in (staged_audit.auditar_staged(raiz), historico.varrer_historico(raiz))]

    def test_com_credencial_e_proibido(self) -> None:
        valor = "abc123" + "def456"
        for nome, dado in (
            (".npmrc", "//registry.npmjs.org/:_auth" + "Token=" + valor),
            (".npmrc", "_auth = " + valor),
            (".pypirc", "[pypi]\nusername = __token__\npass" + "word = " + "somenteletras"),
        ):
            with self.subTest(nome=nome, dado=dado[:8]):
                for tipos in self.tipos(self.repo({nome: dado})):
                    self.assertIn("arquivo_proibido", tipos)

    def test_sem_credencial_passa(self) -> None:
        for nome, dado in (
            (".npmrc", "save-exact=true\n//registry.npmjs.org/:_auth" + "Token=${NPM_TOKEN}\n# _auth=exemplo\n"),
            (".pypirc", "[distutils]\nindex-servers = pypi\n[pypi]\nusername = __token__\n"),
        ):
            with self.subTest(nome=nome):
                self.assertEqual(self.tipos(self.repo({nome: dado})), [set(), set()])

    def test_historico_ve_conteudo_repetido_com_outro_nome(self) -> None:
        dado = "_auth = " + "abc123" + "def456"
        raiz = self.repo({".npmrc": dado, "-copia.txt": dado})
        self.assertIn("arquivo_proibido", {a["tipo"] for a in historico.varrer_historico(raiz)["achados"]})


class TestConfigPerigosa(_ComRepo):
    """p10-15."""

    def achados(self, trecho: str) -> list[str]:
        raiz = self.repo({"a.txt": "1"})
        with (raiz / ".git" / "config").open("a", encoding="utf-8") as fh:
            fh.write(trecho + "\n")
        return [a["tipo"] for a in historico.varrer_pacote_git(raiz)]

    def test_instead_of_e_alias_que_executa(self) -> None:
        for trecho in (
            '[url "https://h.invalid/"]\n\tinsteadOf = https://github.com/',
            '[url "ssh://h.invalid/"]\n\tpushInsteadOf = https://github.com/',
            '[alias "x"]\n\tcommand = !sh z', '[alias "x"]\n\tcommand = "!sh z"',
        ):
            with self.subTest(trecho=trecho):
                self.assertEqual(self.achados(trecho), ["config_git_perigosa"])
        self.assertEqual(self.achados('[alias "x"]\n\tcommand = log --oneline'), [])


class TestPiiDocumentos(_ComRepo):
    """p10-14 e p10-16."""

    def tipos(self, nome: str, dado: bytes | str) -> set[str]:
        res = staged_audit.auditar_staged(self.repo({nome: dado}, commit=False))
        return {a["tipo"] for a in res["achados"]}

    def test_cpf_dentro_de_binario(self) -> None:
        texto = f"Cliente {CPF} fim"
        for nome, dado in (("a.pdf", b"%PDF-1.7\n(" + texto.encode() + b")\n"),
                           ("a.dat", b"\x01\x00\xff" * 50 + texto.encode() + b"\x00\x02")):
            with self.subTest(nome=nome):
                self.assertEqual(self.tipos(nome, dado), {"CPF"})

    def test_cnpj_e_cartao_validos(self) -> None:
        cru = CARTAO.replace(" ", "")
        for texto, tipo in (
            (CNPJ, "CNPJ"), ("cnpj: " + CNPJ.replace(".", "").replace("/", "").replace("-", ""), "CNPJ"),
            (CARTAO, "cartao"), (CARTAO.replace(" ", "-"), "cartao"), (cru, "cartao"),
            ("3782 " + "822463 " + "10005", "cartao"),
        ):
            with self.subTest(texto=texto[:4], tipo=tipo):
                self.assertEqual(pii.varrer_linha_pii(f"dado {texto} fim"), [tipo])
        self.assertEqual(self.tipos("a.pdf", b"%PDF-1.7\n(" + CNPJ.encode() + b")\n"), {"CNPJ"})

    def test_digito_errado_telefone_e_numeros_comuns_passam(self) -> None:
        cru = CARTAO.replace(" ", "")
        for texto in (
            CNPJ[:-1] + "2", CARTAO[:-1] + "2", "00.000.000/" + "0000-00", TELEFONE, "+55 11 " + "912345678",
            "0." + cru, "id-" + cru, cru + "22", "a" + cru, "1234567812345670", "0000000016 00000 n",
        ):
            with self.subTest(texto=texto):
                self.assertEqual(pii.varrer_linha_pii(f"dado {texto} fim"), [])


if __name__ == "__main__":
    unittest.main()
