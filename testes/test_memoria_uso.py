"""Memoria no uso real: achar por pergunta, perceber mudanca de fora, trocar e nao vazar."""
from __future__ import annotations

import contextlib
import io
import json
import os
import subprocess
import sys
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from ferramentas.memoria import ErroConflitoCAS, ErroSegredo, ErroValidacao, MotorMemoria, cli_memoria
from ferramentas.memoria import motor as modulo_motor
from ferramentas.memoria.indice import radical
from ferramentas.memoria.motor import formatar_texto

# Dados ficticios montados aos pedacos: o proprio `check` varre este arquivo.
MAIL = "ana.souza" + "@" + "gmail.com"
CPF = "529.982." + "247-25"
FRASE = "Casa" + "2024!"
NOTAS = (
    ("deploy-sexta", "restricao", "Sem deploy na sexta", "Publicações em produção só de segunda a quinta."),
    ("api-paginacao", "decisao", "Paginação por cursor", "As listagens usam cursor; offset repete itens."),
    ("cor-botoes", "preferencia", "Paleta dos botões", "Botões verdes escuros e fundo claro."),
    ("import-excel", "armadilha", "Planilhas do Excel", "Arquivos chegam em cp1252 e perdem os acentos."),
    ("licencas", "restricao", "Só licenças permissivas", "Bibliotecas GPL não entram no aplicativo."),
)


class _Base(unittest.TestCase):
    def setUp(self) -> None:
        tmp = tempfile.TemporaryDirectory(prefix="mem-uso-", ignore_cleanup_errors=True)
        self.addCleanup(tmp.cleanup)
        self.raiz = Path(tmp.name).resolve() / "p"
        self.raiz.mkdir()
        self.motor = MotorMemoria(self.raiz, self.raiz.parent / "priv")

    def popular(self, motor: MotorMemoria | None = None) -> None:
        for ficha_id, tipo, titulo, corpo in NOTAS:
            (motor or self.motor).guardar(ficha_id, "projeto", tipo, "s", corpo, titulo=titulo)

    def ids(self, consulta: str, motor: MotorMemoria | None = None) -> list[str]:
        return [r["id"] for r in (motor or self.motor).buscar(consulta, "projeto")["resultados"]]


class TestAchar(_Base):
    def test_pergunta_em_frase_plural_e_flexao(self) -> None:
        textual = MotorMemoria(self.raiz.parent / "t", forcar_sem_fts5=True)
        for motor in (self.motor, textual):
            self.popular(motor)
            for consulta, esperado in (
                ("botão", "cor-botoes"),
                ("qual a cor dos botões?", "cor-botoes"),
                ("posso publicar em produção hoje?", "deploy-sexta"),
                ("como paginar a listagem", "api-paginacao"),
                ("acento errado na planilha", "import-excel"),
                ("posso usar uma biblioteca GPL no app?", "licencas"),
            ):
                with self.subTest(modo=motor._indice("projeto").modo, consulta=consulta):
                    self.assertEqual(self.ids(consulta, motor)[:1], [esperado])

    def test_diz_quando_o_acerto_e_so_parcial_e_nao_inventa(self) -> None:
        self.popular()
        for consulta, esperado in (("GPL", "completa"), ("botão", "flexao"), ("botão do foguete", "parcial"),
                                   ("receita de bolo", "nenhuma")):
            res = self.motor.contexto(consulta, "projeto")
            self.assertEqual((res["correspondencia"], bool(res["itens"])), (esperado, esperado != "nenhuma"), consulta)

    def test_ficha_com_todas_as_palavras_dispensa_as_parciais(self) -> None:
        self.popular()
        self.assertEqual(self.ids("botões verdes"), ["cor-botoes"])

    def test_radicais_que_devem_e_nao_devem_se_juntar(self) -> None:
        for grupo in (("botao", "botoes"), ("publicar", "publicando", "publicacao", "publicacoes"), ("teste", "testes"),
                      ("cor", "cores"), ("sons", "som"), ("fonte", "fontes")):
            self.assertEqual(len({radical(p) for p in grupo}), 1, [radical(p) for p in grupo])
        self.assertEqual(len({radical(p) for p in ("cor", "corda", "correr", "corpo")}), 4)


class TestMudancaDeFora(_Base):
    def test_nota_retirada_por_git_pull_nao_volta(self) -> None:
        self.popular()
        self.assertEqual(self.ids("GPL"), ["licencas"])
        arq = self.raiz / "fichas" / "licencas.md"
        arq.write_text(arq.read_text(encoding="utf-8").replace("estado: ativa", "estado: arquivada"),
                       encoding="utf-8", newline="\n")
        self.assertEqual(self.ids("GPL"), [])
        arq.write_text(arq.read_text(encoding="utf-8").replace("estado: arquivada", "estado: ativa"),
                       encoding="utf-8", newline="\n")
        self.assertEqual(self.ids("GPL"), ["licencas"])
        arq.unlink()
        self.assertEqual(self.ids("GPL"), [])

    def test_nota_ruim_de_fora_nao_derruba_as_outras(self) -> None:
        self.popular()
        pasta = self.raiz / "fichas"
        modelo = (pasta / "licencas.md").read_text(encoding="utf-8")
        falso = "ghp_" + "A1b2C3d4E5f6G7h8I9j0K1l2"
        (pasta / "com-segredo.md").write_text(modelo.replace("id: licencas", "id: com-segredo") + falso, encoding="utf-8")
        (pasta / "sem-cabecalho.md").write_text("so texto", encoding="utf-8")
        self.assertEqual(self.ids("GPL"), ["licencas"])
        erro = io.StringIO()
        with contextlib.redirect_stderr(erro), contextlib.redirect_stdout(io.StringIO()):
            rc = cli_memoria(["--raiz", str(self.raiz), "reindexar"])
        self.assertEqual(rc, 1)
        self.assertIn("com-segredo.md", erro.getvalue())
        self.assertIn("sem-cabecalho.md", erro.getvalue())
        self.assertNotIn(falso, erro.getvalue())


class TestContexto(_Base):
    def test_nota_grande_nao_esconde_as_pequenas(self) -> None:
        for nome in ("grande-a", "grande-b"):
            self.motor.guardar(nome, "projeto", "decisao", "x" * 5000, "zebra " * 50, titulo="zebra zebra")
        for i in range(3):
            self.motor.guardar(f"z{i}", "projeto", "decisao", "s", f"zebra pequena {i}")
        ctx = self.motor.contexto("zebra", "projeto", max_tokens=300)
        ids = {i["id"] for i in ctx["itens"]}
        self.assertEqual((len(ids), ids - {"grande-a", "grande-b"}), (4, {"z0", "z1", "z2"}))
        self.assertTrue(ctx["truncado"])
        ctx = self.motor.contexto("zebra", "projeto")
        self.assertEqual(ctx["fichas"], 5)
        self.assertLessEqual(max(len(i["origem"]) for i in ctx["itens"]), 160)

    def test_saida_inteira_cabe_perto_do_teto_e_lembra_o_limite(self) -> None:
        for i in range(60):
            self.motor.guardar(f"girafa-{i:02}", "projeto", "decisao", "s", f"girafa {i}", titulo="Mesmo titulo")
        ctx = self.motor.contexto("girafa", "projeto", max_fichas=5, max_tokens=300)
        saida = len(formatar_texto(ctx)) / 4
        self.assertEqual(ctx["fichas"], 5)
        self.assertLessEqual(ctx["tokens_estimados"], 300)
        self.assertLess(abs(saida - ctx["tokens_estimados"]), 2)
        self.assertEqual((len(ctx["conflitos"][0]["ids"]), ctx["conflitos"][0]["total_ids"]), (5, 60))
        self.assertIn("nao autoriza", ctx["uso"])


class TestTrocar(_Base):
    def setUp(self) -> None:
        super().setUp()
        self.motor.guardar("v1", "projeto", "preferencia", "s", "Azul.", titulo="Cor do tema", tags=["visual"])

    def trocar(self):
        return self.motor.substituir("v1", "v2", "projeto", revisao_esperada=1, origem="s", corpo="Verde.")

    def test_herda_titulo_e_etiquetas(self) -> None:
        self.trocar()
        achada = self.motor.buscar("tema visual", "projeto")["resultados"]
        self.assertEqual([(a["id"], a["titulo"], a["tags"]) for a in achada], [("v2", "Cor do tema", ["visual"])])

    def test_repetir_depois_da_queda_conclui_a_troca(self) -> None:
        gravar, chamadas = modulo_motor.escrever_atomico, []

        def cai_na_segunda(*args):
            chamadas.append(args)
            if len(chamadas) == 2:
                raise OSError("queda")
            return gravar(*args)

        with mock.patch.object(modulo_motor, "escrever_atomico", cai_na_segunda), self.assertRaises(OSError):
            self.trocar()
        self.assertEqual(self.ids("tema"), ["v1", "v2"])
        self.trocar()
        self.assertEqual(self.ids("tema"), ["v2"])
        self.assertEqual(self.motor.obter("v1", "projeto").estado, "substituida")

    def test_aprovar_candidata_aposenta_a_antiga(self) -> None:
        self.motor.propor("v2", "projeto", "preferencia", "s", "Verde.", titulo="Cor do tema", substitui="v1")
        self.assertEqual(self.ids("tema"), ["v1"])
        self.motor.aprovar("v2", "projeto")
        self.assertEqual(self.ids("tema"), ["v2"])
        with self.assertRaisesRegex(ErroValidacao, "substituir"):
            self.motor.guardar("v3", "projeto", "preferencia", "s", "Roxo.", substitui="v2")


class TestEstados(_Base):
    """Defeitos plantados aqui passavam pela suite inteira ate 30/12/2026."""

    def test_aprovar_nao_ressuscita_e_guardar_nao_sobrescreve(self) -> None:
        self.motor.guardar("n", "projeto", "decisao", "s", "original")
        with self.assertRaises(ErroConflitoCAS):
            self.motor.guardar("n", "projeto", "decisao", "s", "outra")
        self.assertEqual(self.motor.obter("n", "projeto").corpo, "original")
        self.motor.retirar("n", "projeto")
        with self.assertRaisesRegex(ErroValidacao, "arquivada"):
            self.motor.aprovar("n", "projeto")
        self.assertEqual(self.ids("original"), [])

    def test_expirar_simulado_nao_grava(self) -> None:
        self.motor.guardar("n", "projeto", "handoff", "s", "x", revisar_em="2026-01-01")
        antes = (self.raiz / "fichas" / "n.md").read_bytes()
        res = self.motor.expirar("projeto", aplicar=False)
        self.assertEqual((res["expiradas"], res["aplicado"]), (["n"], False))
        self.assertEqual((self.raiz / "fichas" / "n.md").read_bytes(), antes)
        self.motor.expirar("projeto")
        self.assertEqual(self.motor.obter("n", "projeto").estado, "expirada")

    def test_verificar_devolve_erro_quando_ha_problema(self) -> None:
        self.motor.guardar("n", "projeto", "decisao", "s", "x")
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(cli_memoria(["--raiz", str(self.raiz), "verificar"]), 0)
            (self.raiz / "fichas" / "ruim.md").write_text("sem cabecalho", encoding="utf-8")
            self.assertEqual(cli_memoria(["--raiz", str(self.raiz), "verificar"]), 1)


class TestNaoVazar(_Base):
    def test_senha_em_prosa_e_dado_pessoal_nao_vao_para_o_git(self) -> None:
        for i, corpo in enumerate((
            f"senha do banco: {FRASE}", f"senha: {FRASE}", f"a senha é {FRASE}",
            f"CPF {CPF} do cliente", f"falar com {MAIL}",
        )):
            with self.subTest(corpo=corpo), self.assertRaises(ErroSegredo) as ctx:
                self.motor.guardar(f"n{i}", "projeto", "decisao", "s", corpo)
            for pedaco in (FRASE, CPF, MAIL):
                self.assertNotIn(pedaco, str(ctx.exception))
        for i, corpo in enumerate((
            "política de senha: mínimo de 12 caracteres", "a senha é pedida no primeiro acesso",
            "senha: guardada no cofre", "contato em suporte@example.com",
        )):
            self.motor.guardar(f"ok{i}", "projeto", "decisao", "s", corpo)
        self.motor.guardar("contato", "privado", "preferencia", "s", f"falar com {MAIL}")


class TestLinhaDeComando(_Base):
    def rodar(self, *args: str, cwd: Path | None = None) -> subprocess.CompletedProcess[str]:
        env = {**os.environ, "PYTHONUTF8": "1", "ENGSTACK_MEMORIA_PRIVADA": str(self.raiz.parent / "priv")}
        return subprocess.run([sys.executable, "-B", str(ROOT / "engstack.py"), "memoria", *args],
                              cwd=cwd or self.raiz, env=env, capture_output=True, text=True, encoding="utf-8")

    def test_guardar_e_achar_em_dois_comandos_de_qualquer_subpasta(self) -> None:
        subprocess.run(["git", "init", "-q", str(self.raiz)], check=True)
        sub = self.raiz / "a" / "b"
        sub.mkdir(parents=True)
        self.assertEqual(self.rodar("lembrar", "Deploy só de segunda a quinta", cwd=sub).returncode, 0)
        self.assertEqual(self.rodar("lembrar", "Deploy só de segunda a quinta", cwd=sub).returncode, 0)
        res = json.loads(self.rodar("contexto", "quando posso fazer deploys?", "--json").stdout)
        self.assertEqual({i["id"] for i in res["itens"]}, {"deploy-so-de-segunda-a-quinta", "deploy-so-de-segunda-a-quinta-2"})
        self.assertTrue((self.raiz / "fichas").is_dir())
        self.assertFalse((sub / "fichas").exists())
        lista = self.rodar("listar").stdout
        self.assertIn("2 ficha(s)", lista)
        self.assertIn("deploy-so-de-segunda-a-quinta-2  r1", lista)

    def test_consultar_projeto_sem_memoria_nao_deixa_arquivo(self) -> None:
        for args in (("contexto", "x"), ("buscar", "x"), ("listar",)):
            self.assertEqual(self.rodar("--raiz", str(self.raiz), *args).returncode, 0)
        self.assertEqual(list(self.raiz.iterdir()), [])

    def test_esquecer_id_errado_avisa_e_repetir_o_certo_funciona(self) -> None:
        self.motor.guardar("certo", "privado", "preferencia", "s", "x")
        errado = self.rodar("esquecer", "--id", "cert0")
        self.assertEqual(errado.returncode, 1)
        self.assertIn("Nada foi apagado", errado.stderr)
        self.assertEqual([self.rodar("esquecer", "--id", "certo").returncode for _ in range(2)], [0, 0])

    def test_data_simples_vale_ate_o_fim_do_dia(self) -> None:
        self.rodar("--raiz", str(self.raiz), "lembrar", "congelar versao", "--revisar-em", "2027-01-31")
        for hora, total in ((23, 1), (24, 0)):
            dia, h = divmod(hora, 24)
            agora = datetime(2027, 1, 31 if not dia else 28, h, tzinfo=timezone.utc).replace(month=1 if not dia else 2)
            self.assertEqual(self.motor.buscar("congelar", "projeto", agora=agora)["total"], total)


if __name__ == "__main__":
    unittest.main()
