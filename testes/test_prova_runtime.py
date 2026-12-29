"""Contraprovas focais de log Godot; não são um certificador geral de runtime."""
import os
from pathlib import Path
import re
import subprocess
import tempfile
import unittest


def observar(rc, stdout, stderr):
    """Resultado do ensaio de dois casos; None indica captura ausente."""
    if rc is None or stdout is None or stderr is None:
        return "NAO_MEDIDO", ["captura incompleta"]
    motivos = []
    if rc != 0:
        motivos.append("exit")
    # Normalizar apenas cores ANSI e finais de linha, sem descartar stderr.
    linhas = [[re.sub(r"\x1b\[[0-9;:]*m", "", linha).strip()
               for linha in stream.splitlines()] for stream in (stdout, stderr)]
    marcadores = [linha for stream in linhas for linha in stream
                  if linha.startswith("CASOS_CONCLUIDOS=")]
    if marcadores != ["CASOS_CONCLUIDOS=2"] or "CASOS_CONCLUIDOS=2" not in linhas[0]:
        motivos.append("marcador")
    for origem, stream in zip(("stdout", "stderr"), linhas):
        for linha in stream:
            if linha.startswith(("SCRIPT ERROR:", "ERROR:")):
                motivos.append(f"erro:{origem}")
            elif linha.startswith("WARNING:") and "ObjectDB" in linha and "leak" in linha.lower():
                motivos.append(f"encerramento:{origem}")
    return ("FALHOU" if motivos else "PASSOU"), motivos


class TestOraculoRuntime(unittest.TestCase):
    def test_positivo_crlf_e_aviso_de_controle(self):
        self.assertEqual(observar(0, "CASOS_CONCLUIDOS=2\r\n",
                                   "WARNING: aviso sintético conhecido\r\n"), ("PASSOU", []))

    def test_erro_mesmo_com_contador_e_saida_zero(self):
        for erro in ("SCRIPT ERROR: tipo incompatível", "ERROR: recurso ausente",
                     "\x1b[31mSCRIPT ERROR:\x1b[0m tipo incompatível"):
            with self.subTest(erro=erro, stream="stdout"):
                self.assertEqual(observar(0, erro + "\nCASOS_CONCLUIDOS=2\n", ""),
                                 ("FALHOU", ["erro:stdout"]))
            with self.subTest(erro=erro, stream="stderr"):
                self.assertEqual(observar(0, "CASOS_CONCLUIDOS=2\n", erro),
                                 ("FALHOU", ["erro:stderr"]))

    def test_encerramento_apos_marcador(self):
        log = ("CASOS_CONCLUIDOS=2\n"
               "WARNING: 1 ObjectDB instance was leaked at exit\n")
        self.assertEqual(observar(0, log, ""), ("FALHOU", ["encerramento:stdout"]))

    def test_marcador_nao_pode_ser_ausente_repetido_incorreto_ou_so_stderr(self):
        for saida, erro in (("", ""), ("CASOS_CONCLUIDOS=20", ""),
                            ("CASOS_CONCLUIDOS=2\nCASOS_CONCLUIDOS=2", ""),
                            ("CASOS_CONCLUIDOS=2", "CASOS_CONCLUIDOS=1"),
                            ("", "CASOS_CONCLUIDOS=2")):
            with self.subTest(saida=saida, erro=erro):
                self.assertEqual(observar(0, saida, erro), ("FALHOU", ["marcador"]))

    def test_exit_e_captura_incompleta(self):
        self.assertEqual(observar(1, "CASOS_CONCLUIDOS=2", ""), ("FALHOU", ["exit"]))
        for args in ((None, "", ""), (0, None, ""), (0, "", None)):
            self.assertEqual(observar(*args), ("NAO_MEDIDO", ["captura incompleta"]))


PROJETO = """config_version=5
[application]
config/name="Prova neutra"
[debug]
file_logging/enable_file_logging=false
"""

SCRIPT = """extends SceneTree

func _initialize() -> void:
    call_deferred("_provar")

func _falha() -> void:
    var valor = JSON.parse_string('"texto"')
    var soma = valor + 1
    print(soma)

func _provar() -> void:
    var casos = 0
    var dados = JSON.parse_string('{"n": 4}')
    if dados["n"] == 4:
        casos += 1
    var objeto = Node.new()
    if objeto != null:
        casos += 1
    if "--erro" in OS.get_cmdline_user_args():
        _falha()
    if "--vazamento" not in OS.get_cmdline_user_args():
        objeto.free()
    print("CASOS_CONCLUIDOS=", casos)
    quit(0)
"""


@unittest.skipUnless(os.environ.get("ENGSTACK_GODOT"), "Godot local não informado: NAO_MEDIDO")
class TestGodotReal(unittest.TestCase):
    def executar(self, variante):
        binario = Path(os.environ["ENGSTACK_GODOT"]).resolve(strict=True)
        with tempfile.TemporaryDirectory(prefix="engstack-runtime-") as pasta:
            raiz = Path(pasta)
            (raiz / "project.godot").write_text(PROJETO, encoding="utf-8")
            (raiz / "prova.gd").write_text(SCRIPT, encoding="utf-8")
            ambiente = dict(os.environ)
            # Restringir os diretórios padrão apenas no ambiente do filho.
            for nome in ("APPDATA", "LOCALAPPDATA", "XDG_DATA_HOME",
                         "XDG_CONFIG_HOME", "XDG_CACHE_HOME"):
                destino = raiz / nome
                destino.mkdir()
                ambiente[nome] = str(destino)
            processo = subprocess.run(
                [str(binario), "--headless", "--path", str(raiz), "--script", "res://prova.gd",
                 "--log-file", str(raiz / "runtime.log"), "--", variante],
                cwd=raiz, env=ambiente, capture_output=True,
                encoding="utf-8", errors="strict", timeout=20,
            )
            # O oráculo fraco aceita todas as variantes reais.
            self.assertEqual(processo.returncode, 0, processo.stderr)
            self.assertIn("CASOS_CONCLUIDOS=2", processo.stdout.splitlines(), processo.stdout)
            return observar(processo.returncode, processo.stdout, processo.stderr)

    def test_controle_limpo(self):
        self.assertEqual(self.executar("--controle"), ("PASSOU", []))

    def test_erro_gdscript_preserva_exit_e_contador(self):
        self.assertEqual(self.executar("--erro"), ("FALHOU", ["erro:stderr"]))

    def test_objeto_nao_liberado_preserva_exit_e_contador(self):
        self.assertEqual(self.executar("--vazamento"), ("FALHOU", ["encerramento:stderr"]))


if __name__ == "__main__":
    unittest.main()
