"""Contraprovas da caca controlada 2027-01-02.

Todo valor e sintetico e montado em tempo de execucao: o proprio `check` varre este arquivo.
"""
from __future__ import annotations

import contextlib
import hashlib
import io
import os
import subprocess
import sys
import tempfile
import unittest
import zipfile
from datetime import datetime, timezone
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from ferramentas.memoria import ErroMemoria, ErroSegredo, ErroValidacao, FichaTarefa, MotorMemoria, cli_memoria
from ferramentas.memoria import ficha_tarefa as impl_ficha
from ferramentas.memoria import motor as impl_motor
from ferramentas.qualidade import auditoria as aud
from ferramentas.seguranca import historico, pii, safety, staged_audit

V = "Zx9Qw7Lk2Vb5Nm8R"
SEGREDO = "gh" + "p_" + ("Ab12" * 7)
CPF = "529.982." + "247-25"


def _git(pasta: Path, *args: str, entrada: bytes | None = None) -> str:
    proc = subprocess.run(
        ["git", "-c", "user.name=T", "-c", "user.email=t@example.invalid", "-c", "core.autocrlf=false",
         "-c", "core.safecrlf=false", "-c", "commit.gpgsign=false", "-c", "core.protectNTFS=false",
         "-C", str(pasta), *args],
        input=entrada, capture_output=True, check=True,
    )
    return proc.stdout.decode("utf-8", errors="replace")


def _repo(raiz: Path, arquivos: dict[str, bytes | str], commit: bool = True) -> Path:
    raiz.mkdir(parents=True, exist_ok=True)
    _git(raiz, "init", "-q")
    for nome, dado in arquivos.items():
        alvo = raiz / nome
        alvo.parent.mkdir(parents=True, exist_ok=True)
        alvo.write_bytes(dado.encode() if isinstance(dado, str) else dado)
    _git(raiz, "add", "-A", "-f")
    if commit:
        _git(raiz, "commit", "-qm", "c")
    return raiz


def _zip(entradas: dict[str, bytes | str]) -> bytes:
    pacote = io.BytesIO()
    with zipfile.ZipFile(pacote, "w", zipfile.ZIP_DEFLATED) as z:
        for nome, dado in entradas.items():
            z.writestr(nome, dado)
    return pacote.getvalue()


class _PastaTmp(unittest.TestCase):
    def pasta(self) -> Path:
        tmp = tempfile.TemporaryDirectory(prefix="caca-fix-", ignore_cleanup_errors=True)
        self.addCleanup(tmp.cleanup)
        return Path(tmp.name).resolve()


class TestGitReplaceEGrafts(_PastaTmp):
    def _exigir_segredo_recusado(self, raiz: Path) -> None:
        for res in (staged_audit.auditar_staged(raiz), historico.varrer_historico(raiz)):
            self.assertEqual(res["veredito"], "RECUSADO", res)
            self.assertIn("segredo", {a["tipo"] for a in res["achados"]})

    def test_git_replace_nao_esconde_blob_sujo(self) -> None:
        raiz = self.pasta() / "replace"
        raiz.mkdir()
        _git(raiz, "init", "-q")
        (raiz / "seg.txt").write_text(f"k={SEGREDO}\n", encoding="utf-8")
        _git(raiz, "add", "seg.txt")
        _git(raiz, "commit", "-qm", "c")
        sujo = _git(raiz, "rev-parse", ":seg.txt").strip()
        limpo = _git(raiz, "hash-object", "-w", "--stdin", entrada=b"limpo\n").strip()
        _git(raiz, "replace", sujo, limpo)
        self._exigir_segredo_recusado(raiz)

    def test_grafts_nao_esconde_commit_com_segredo(self) -> None:
        raiz = self.pasta() / "grafts"
        raiz.mkdir()
        _git(raiz, "init", "-q")
        (raiz / "seg.txt").write_text(f"k={SEGREDO}\n", encoding="utf-8")
        _git(raiz, "add", "seg.txt")
        _git(raiz, "commit", "-qm", "c1")
        (raiz / "seg.txt").write_text("limpo\n", encoding="utf-8")
        _git(raiz, "add", "seg.txt")
        _git(raiz, "commit", "-qm", "c2")
        segundo = _git(raiz, "rev-parse", "HEAD").strip()
        (raiz / ".git" / "info").mkdir(exist_ok=True)
        (raiz / ".git" / "info" / "grafts").write_text(segundo + "\n", encoding="utf-8")
        (raiz / "seg.txt").write_text(f"k={SEGREDO}\n", encoding="utf-8")
        _git(raiz, "add", "seg.txt")
        self._exigir_segredo_recusado(raiz)


class TestAtribuicoesSemAspas(unittest.TestCase):
    def test_positivos(self) -> None:
        for linha in (
            f"const API_KEY={V}",
            f"const TOKEN={V}",
            f"const SECRET={V}",
            f"const client_secret={V}",
            f"FOO=bar SECRET={V}",
        ):
            with self.subTest(linha=linha):
                self.assertTrue(safety.contem_segredo(linha))

    def test_negativos_placeholders_e_variaveis(self) -> None:
        for linha in (
            "const API_KEY = process.env.API_KEY",
            'const TOKEN = os.getenv("TOKEN")',
            "const SECRET = None",
            "const client_secret = placeholder",
            "FOO=bar SECRET=example",
            "const TOKEN=SEU_TOKEN_AQUI",
            "const API_KEY=sua-chave-aqui",
            "const SECRET=valor_normal",
            "const SECRET=12345678",
            'token="SEU_TOKEN_AQUI"',
            "let nextToken = response.pageTokenV2;",
            "const pageToken = pagination.v2.nextToken;",
            "function parse(token: OAuth2AccessToken) {}",
        ):
            with self.subTest(linha=linha):
                self.assertFalse(safety.contem_segredo(linha))


class TestTypeScriptSemFalsoPositivo(_PastaTmp):
    def test_expressoes_legitimas_ficam_limpas_no_auditar_staged(self) -> None:
        for i, linha in enumerate((
            "let nextToken = response.pageTokenV2;\n",
            "const pageToken = pagination.v2.nextToken;\n",
            "function parse(token: OAuth2AccessToken) {}\n",
        )):
            with self.subTest(linha=linha.strip()):
                raiz = _repo(self.pasta() / f"ts-{i}", {"src/app.ts": linha}, commit=False)
                res = staged_audit.auditar_staged(raiz)
                self.assertEqual(res["veredito"], "LIMPO", res)
                self.assertFalse(safety.contem_segredo(linha))

    def test_atribuicoes_sem_aspas_continuam_recusadas_no_auditar_staged(self) -> None:
        for i, linha in enumerate((
            f"const API_KEY={V}\n",
            f"const TOKEN={V}\n",
            f"const SECRET={V}\n",
            f"const client_secret={V}\n",
            f"FOO=bar SECRET={V}\n",
        )):
            with self.subTest(linha=linha.replace(V, "<valor>").strip()):
                raiz = _repo(self.pasta() / f"seg-{i}", {"src/config.ts": linha}, commit=False)
                res = staged_audit.auditar_staged(raiz)
                self.assertEqual(res["veredito"], "RECUSADO", res)
                self.assertIn("segredo", {a["tipo"] for a in res["achados"]})


class TestCaminhoComInvisivel(_PastaTmp):
    def test_cf_e_bom_recusados_por_auditar_staged(self) -> None:
        raiz = _repo(self.pasta() / "r", {"x.txt": "limpo\n"}, commit=False)
        limpo_blob = _git(raiz, "hash-object", "-w", "--stdin", entrada=b"x=1\n").strip()
        for nome in (".npmrc" + chr(0x202E), ".npmrc" + chr(0x200B), ".npmrc" + chr(0xFEFF),
                     ".env" + chr(0x202E), ".env" + chr(0x200B), ".env" + chr(0xFEFF)):
            with self.subTest(nome=repr(nome)):
                _git(raiz, "update-index", "--add", "--cacheinfo", f"100644,{limpo_blob},{nome}")
                res = staged_audit.auditar_staged(raiz)
                self.assertEqual(res["veredito"], "RECUSADO", res)
                self.assertIn("caminho_nao_portavel", {a["tipo"] for a in res["achados"]})
                self.assertTrue(staged_audit.verificar_arquivo_proibido(nome))

    def test_caminho_normal_passa(self) -> None:
        self.assertEqual(staged_audit.verificar_caminho_portavel("src/app.py"), [])
        self.assertIsNone(staged_audit.verificar_arquivo_proibido("src/app.py"))


class TestPacoteEmOutroCaminho(_PastaTmp):
    def test_mesmo_blob_txt_e_docx_abre_pacote(self) -> None:
        partido = f"<w:p><w:t>{CPF[:5]}</w:t><w:t>{CPF[5:]}</w:t></w:p>"
        blob = _zip({"word/document.xml": partido})
        raiz = _repo(self.pasta() / "r", {"a.txt": blob, "b.docx": blob}, commit=True)
        res = historico.varrer_historico(raiz)
        self.assertEqual(res["veredito"], "RECUSADO", res)
        self.assertIn("CPF", {a["tipo"] for a in res["achados"]})


class TestVariantesNome(_PastaTmp):
    def test_nome_sem_virgula_gera_forma_invertida(self) -> None:
        self.assertTrue(pii.tem_nome("Souza, Ana", pii.compilar_nomes(["Ana Souza"])))
        self.assertIn("Souza, Ana", pii.variantes_nome(["Ana Souza"]))
        self.assertFalse(pii.tem_nome("Outra Pessoa", pii.compilar_nomes(["Ana Souza"])))


class TestAuditoriaLinkAncestral(_PastaTmp):
    def _criar_pasta_link(self, link: Path, alvo: Path) -> bool:
        if os.name == "nt":
            proc = subprocess.run(["cmd", "/c", "mklink", "/J", str(link), str(alvo)], capture_output=True)
            if proc.returncode == 0:
                return True
        try:
            os.symlink(str(alvo), str(link), target_is_directory=True)
            return True
        except OSError:
            return False

    def test_junction_ou_symlink_ancestral_nao_entra_nem_e_lido(self) -> None:
        base = self.pasta()
        alvo, externo = base / "projeto", base / "externo"
        alvo.mkdir()
        externo.mkdir()
        (alvo / "app.py").write_text("x = 1\n", encoding="utf-8")
        (externo / "segredo.txt").write_text("MARCADOR_EXTERNO\n", encoding="utf-8")
        link = alvo / "pasta-link"
        criou = self._criar_pasta_link(link, externo)
        self.assertTrue(criou, "nao foi possivel criar junction/symlink real")
        try:
            abertos: list[str] = []
            orig_open = Path.open

            def espiar(inst, *args, **kwargs):
                abertos.append(os.path.realpath(str(inst)))
                return orig_open(inst, *args, **kwargs)

            with mock.patch.object(Path, "open", espiar):
                dentro, fora = aud.listar(alvo)
            self.assertNotIn("pasta-link/segredo.txt", dentro)
            self.assertNotIn("pasta-link/segredo.txt", fora)
            externo_real = os.path.normcase(os.path.realpath(str(externo)))
            self.assertFalse(
                any(os.path.normcase(os.path.realpath(p)).startswith(externo_real) for p in abertos),
                abertos,
            )
            saida = base / "saida"
            aud.preparar(alvo, saida)
            conteudo = "".join(p.read_text(encoding="utf-8") for p in saida.rglob("*") if p.is_file())
            self.assertNotIn("MARCADOR_EXTERNO", conteudo)
        finally:
            try:
                if os.name == "nt":
                    os.rmdir(str(link))
                else:
                    os.unlink(str(link))
            except OSError:
                pass

    def test_caminho_git_atraves_de_link_nao_e_lido(self) -> None:
        base = self.pasta()
        alvo, externo = base / "projeto", base / "externo"
        alvo.mkdir()
        externo.mkdir()
        _git(alvo, "init", "-q")
        (alvo / "app.py").write_text("x = 1\n", encoding="utf-8")
        (externo / "segredo.txt").write_text("MARCADOR_EXTERNO\n", encoding="utf-8")
        _git(alvo, "add", "app.py")
        blob = _git(alvo, "hash-object", "-w", "--stdin", entrada=b"MARCADOR_EXTERNO\n").strip()
        link = alvo / "pasta-link"
        criou = self._criar_pasta_link(link, externo)
        self.assertTrue(criou, "nao foi possivel criar junction/symlink real")
        try:
            _git(alvo, "update-index", "--add", "--cacheinfo", f"100644,{blob},pasta-link/segredo.txt")
            abertos: list[str] = []
            orig_open = Path.open

            def espiar(inst, *args, **kwargs):
                abertos.append(os.path.realpath(str(inst)))
                return orig_open(inst, *args, **kwargs)

            with mock.patch.object(Path, "open", espiar):
                dentro, fora = aud.listar(alvo)
            self.assertNotIn("pasta-link/segredo.txt", dentro)
            self.assertTrue(any("pasta-link/segredo.txt" in item for item in fora), fora)
            externo_real = os.path.normcase(os.path.realpath(str(externo)))
            self.assertFalse(
                any(os.path.normcase(os.path.realpath(p)).startswith(externo_real) for p in abertos),
                abertos,
            )
        finally:
            try:
                if os.name == "nt":
                    os.rmdir(str(link))
                else:
                    os.unlink(str(link))
            except OSError:
                pass


class TestAuditoriaBaseInjection(_PastaTmp):
    def test_base_com_hifen_recusada_sem_criar_nem_truncar_vitima(self) -> None:
        base = self.pasta()
        alvo, saida = base / "projeto", base / "saida"
        alvo.mkdir()
        (alvo / "app.py").write_text("x = 1\n", encoding="utf-8")
        vitima = base / "vitima.txt"
        with self.assertRaisesRegex(ValueError, "base"):
            aud.preparar(alvo, saida, base=f"--output={vitima}")
        self.assertFalse(vitima.exists())
        vitima.write_text("INTACTO\n", encoding="utf-8")
        proc = subprocess.run(
            [sys.executable, "-B", str(ROOT / "engstack.py"), "auditoria", "preparar",
             "--alvo", str(alvo), "--saida", str(saida), f"--base=--output={vitima}"],
            capture_output=True, text=True, encoding="utf-8",
        )
        self.assertNotEqual(proc.returncode, 0, proc.stdout)
        self.assertEqual(vitima.read_text(encoding="utf-8"), "INTACTO\n")


class TestAprovarAtomico(_PastaTmp):
    def setUp(self) -> None:
        self.raiz = self.pasta() / "projeto"
        self.raiz.mkdir()
        self.motor = MotorMemoria(self.raiz)
        self.motor.guardar("v1", "projeto", "preferencia", "s", "Azul.")
        self.motor.propor(
            "v2", "projeto", "preferencia", "s", "Verde.",
            substitui="v1", revisar_em="2099-01-01T00:00:00Z",
        )
        self.alvo_antiga = self.raiz / "fichas" / "v1.md"
        self.alvo_nova = self.raiz / "fichas" / "v2.md"

    def _ativas(self) -> list[str]:
        return [
            f.id
            for f in (self.motor.obter("v1", "projeto"), self.motor.obter("v2", "projeto"))
            if f.estado == "ativa"
        ]

    def test_falha_io_persistente_ao_gravar_nova_mantem_antiga_ativa(self) -> None:
        original = impl_motor.escrever_atomico
        texto_antiga_antes = self.alvo_antiga.read_text(encoding="utf-8")

        def falha_nova(destino, texto):
            if Path(destino) == self.alvo_nova:
                raise OSError("falha simulada persistente na nova")
            return original(destino, texto)

        t0 = datetime(2027, 1, 1, tzinfo=timezone.utc)
        t_depois = datetime(2100, 1, 1, tzinfo=timezone.utc)
        with mock.patch.object(impl_motor, "escrever_atomico", side_effect=falha_nova):
            with self.assertRaises(ErroMemoria) as ctx:
                self.motor.aprovar("v2", "projeto", agora=t0)
        self.assertIn("nao foi gravada", str(ctx.exception))
        self.assertEqual(self.alvo_antiga.read_text(encoding="utf-8"), texto_antiga_antes)
        self.assertEqual(self.motor.obter("v1", "projeto").estado, "ativa")
        self.assertEqual(self.motor.obter("v2", "projeto").estado, "proposta")
        # Mesmo depois de vencida a nova, a antiga segue ativa e nunca ha 0 ativas.
        res = self.motor.buscar("Azul", "projeto", agora=t_depois)
        self.assertEqual([r["id"] for r in res["resultados"]], ["v1"])
        self.assertEqual([r["id"] for r in self.motor.listar("projeto", agora=t_depois)], ["v1"])
        self.assertEqual(self._ativas(), ["v1"])

    def test_falha_io_ao_aposentar_antiga_mantem_nova_ativa_e_retry_conclui(self) -> None:
        original = impl_motor.escrever_atomico

        def falha_antiga(destino, texto):
            if Path(destino) == self.alvo_antiga:
                raise OSError("falha simulada persistente na antiga")
            return original(destino, texto)

        with mock.patch.object(impl_motor, "escrever_atomico", side_effect=falha_antiga):
            with self.assertRaises(ErroMemoria) as ctx:
                self.motor.aprovar("v2", "projeto")
            msg = str(ctx.exception)
            self.assertIn("v2", msg)
            self.assertIn("aposentar", msg)
            self.assertIn("aprovar", msg)
            # A nova ja e ativa; a antiga fica pendente mas nunca ha 0 ativas.
            self.assertEqual(self.motor.obter("v2", "projeto").estado, "ativa")
            self.assertEqual(self.motor.obter("v1", "projeto").estado, "ativa")
            self.assertEqual(self._ativas(), ["v1", "v2"])
            self.assertIn("v2", [r["id"] for r in self.motor.buscar("Verde", "projeto")["resultados"]])
            self.assertIn("v2", [r["id"] for r in self.motor.listar("projeto")])
        # Liberado o disco, repetir aprovar(nova) conclui a aposentadoria.
        self.motor.aprovar("v2", "projeto", revisao_esperada=1)
        antiga = self.motor.obter("v1", "projeto")
        self.assertEqual((antiga.estado, antiga.extras.get("substituida_por")), ("substituida", "v2"))
        self.assertEqual(self.motor.obter("v2", "projeto").estado, "ativa")
        self.assertEqual(self._ativas(), ["v2"])
        self.assertEqual([r["id"] for r in self.motor.listar("projeto")], ["v2"])
        self.assertTrue(self.motor.verificar("projeto")["ok"])

    def test_falha_reindexacao_depois_de_gravar_informa_aprovacao_ja_gravada(self) -> None:
        with mock.patch.object(self.motor, "_reindexar_sem_lock", side_effect=OSError("falha no indice")):
            with self.assertRaises(ErroMemoria) as ctx:
                self.motor.aprovar("v2", "projeto")
        msg = str(ctx.exception)
        self.assertIn("ja foi gravada", msg)
        self.assertIn("reindexar", msg)
        self.assertNotIn("aprovar", msg)
        self.assertEqual(self.motor.obter("v1", "projeto").estado, "substituida")
        self.assertEqual(self.motor.obter("v2", "projeto").estado, "ativa")
        self.motor.reindexar("projeto")
        res = self.motor.buscar("Verde", "projeto")
        self.assertEqual([r["id"] for r in res["resultados"]], ["v2"])

    def test_cli_normaliza_oserror_em_falha(self) -> None:
        original = impl_motor.escrever_atomico

        def falha(destino, texto):
            if Path(destino) == self.alvo_nova:
                raise OSError("falha simulada")
            return original(destino, texto)

        saida, erro = io.StringIO(), io.StringIO()
        with mock.patch.object(impl_motor, "escrever_atomico", side_effect=falha):
            with contextlib.redirect_stdout(saida), contextlib.redirect_stderr(erro):
                rc = cli_memoria(["--raiz", str(self.raiz), "aprovar", "--id", "v2", "--por", "Tester"])
        self.assertEqual(rc, 1)
        self.assertEqual(saida.getvalue(), "")
        self.assertIn("FALHA", erro.getvalue())
        ativas = [f.id for f in (self.motor.obter("v1", "projeto"), self.motor.obter("v2", "projeto"))
                  if f.estado == "ativa"]
        self.assertEqual(ativas, ["v1"])


class TestFichaTarefaSegredoEmChave(_PastaTmp):
    def _ficha(self) -> FichaTarefa:
        return FichaTarefa(tarefa="lab", objetivo="Preservar efeitos",
                           restricao="Dados sinteticos", base_git="abc1234",
                           estado="em_andamento", proxima_acao="Registrar")

    def test_validar_recusa_segredo_em_idempotencia_e_efeito(self) -> None:
        ficha = self._ficha()
        ficha.idempotencia = {SEGREDO: "ok"}
        with self.assertRaises(ErroValidacao):
            ficha.validar()
        ficha = self._ficha()
        ficha.idempotencia = {"ok": SEGREDO}
        with self.assertRaises(ErroValidacao):
            ficha.validar()
        ficha = self._ficha()
        with self.assertRaises(ErroSegredo):
            ficha.registrar_efeito(SEGREDO, "descricao normal")
        self.assertEqual((ficha.efeitos_realizados, ficha.idempotencia, ficha.revisao), ([], {}, 1))

    def test_cli_recusa_chave_secreta_sem_gravar_nem_ecoar(self) -> None:
        caminho = self.pasta() / "tarefa.json"
        impl_ficha.salvar_ficha_tarefa(caminho, self._ficha())
        antes = caminho.read_bytes()
        proc = subprocess.run(
            [sys.executable, "-B", str(ROOT / "engstack.py"), "memoria", "tarefa", "efeito",
             "--arquivo", str(caminho), "--chave", SEGREDO, "--descricao", "efeito normal"],
            capture_output=True, text=True, encoding="utf-8", timeout=20,
        )
        self.assertNotEqual(proc.returncode, 0)
        self.assertEqual(caminho.read_bytes(), antes)
        self.assertNotIn(SEGREDO, proc.stdout + proc.stderr)
        self.assertEqual(impl_ficha.carregar_ficha_tarefa(caminho).revisao, 1)


class TestAuditoriaLeituraParcial(_PastaTmp):
    def test_sha_em_blocos_e_amostra_8k_sem_carregar_arquivo_inteiro(self) -> None:
        base = self.pasta()
        dados = (b"linha de texto normal\n" * 6000)[:200_000]
        arquivo = base / "grande.txt"
        arquivo.write_bytes(dados)
        lidas: list[int] = []
        orig_open = Path.open

        class _Fluxo:
            def __init__(self, real):
                self._real = real

            def read(self, n=-1):
                lidas.append(n)
                return self._real.read(n)

            def __enter__(self):
                self._real.__enter__()
                return self

            def __exit__(self, *args):
                return self._real.__exit__(*args)

        def abrir(inst, *args, **kwargs):
            return _Fluxo(orig_open(inst, *args, **kwargs))

        with mock.patch.object(Path, "open", abrir):
            digest = aud._sha(arquivo)
            self.assertEqual(digest, hashlib.sha256(dados).hexdigest())
            self.assertTrue(lidas and all(0 < n <= 65536 for n in lidas))
            lidas.clear()
            dentro, fora = aud.listar(base)
        self.assertIn("grande.txt", dentro)
        self.assertNotIn("grande.txt", [x.split(": ")[0] for x in fora])
        self.assertEqual(lidas, [8192])


if __name__ == "__main__":
    unittest.main()
