"""Testes das ferramentas de criacao e integridade dos perfis multiplataforma."""
from __future__ import annotations

import contextlib
import io
import json
import subprocess
import os
import shutil
import struct
import sys
import tempfile
import unittest
import zlib
from datetime import date
from pathlib import Path
from unittest import mock

RAIZ_ENGSTACK = Path(__file__).resolve().parent.parent
if str(RAIZ_ENGSTACK) not in sys.path:
    sys.path.insert(0, str(RAIZ_ENGSTACK))

from ferramentas.criacao import plataforma, prosa, som, tokens, valor

ROOT = Path(__file__).resolve().parents[1]

TOKENS_CSS_VALIDO = """
:root {
  --cor-fundo: #ffffff;
  --cor-superficie: #f3f4f6;
  --cor-texto: #111827;
  --cor-texto-suave: #4b5563;
  --cor-destaque: #1d4ed8;
  --cor-destaque-texto: #ffffff;
  --cor-borda: #6b7280;
  --espaco-base: 8px;
}

:root[data-tema="escuro"] {
  --cor-fundo: #0f172a;
  --cor-superficie: #1e293b;
  --cor-texto: #f8fafc;
  --cor-texto-suave: #cbd5e1;
  --cor-destaque: #93c5fd;
  --cor-destaque-texto: #0f172a;
  --cor-borda: #94a3b8;
}

:root:not([data-tema="claro"]) {
  --cor-fundo: #0f172a;
  --cor-superficie: #1e293b;
  --cor-texto: #f8fafc;
  --cor-texto-suave: #cbd5e1;
  --cor-destaque: #93c5fd;
  --cor-destaque-texto: #0f172a;
  --cor-borda: #94a3b8;
}
"""


def _chunk_png(tipo: bytes, corpo: bytes) -> bytes:
    return struct.pack(">I", len(corpo)) + tipo + corpo + struct.pack(">I", zlib.crc32(tipo + corpo) & 0xFFFFFFFF)


def _png_sintetico(larg: int, alt: int, cor_tipo: int, pixels: bytes, *, entrelaca: int = 0, prof: int = 8) -> bytes:
    canais = {0: 1, 2: 3, 3: 1, 6: 4}[cor_tipo]
    linha = larg * canais
    cru = b"".join(b"\x00" + pixels[y * linha : (y + 1) * linha] for y in range(alt))
    return (
        b"\x89PNG\r\n\x1a\n"
        + _chunk_png(b"IHDR", struct.pack(">IIBBBBB", larg, alt, prof, cor_tipo, 0, 0, entrelaca))
        + _chunk_png(b"IDAT", zlib.compress(cru, 6))
        + _chunk_png(b"IEND", b"")
    )


class TestTokens(unittest.TestCase):
    def test_contraste_wcag_e_exportacao_css_json_qml(self) -> None:
        self.assertAlmostEqual(tokens.contraste("#000000", "#ffffff"), 21.0, places=1)
        artefatos = tokens.gerar_de_css(TOKENS_CSS_VALIDO)
        self.assertEqual(set(artefatos.keys()), {"tokens.css", "tokens.json", "ThemeTokens.qml"})
        self.assertIn(':root[data-tema="escuro"]', artefatos["tokens.css"])
        dados = json.loads(artefatos["tokens.json"])
        self.assertGreaterEqual(dados["contraste"]["claro"]["--cor-texto/--cor-fundo"], 4.5)
        self.assertIn("pragma Singleton", artefatos["ThemeTokens.qml"])
        self.assertIn('readonly property color corTextoClaro: "#111827"', artefatos["ThemeTokens.qml"])
        self.assertNotIn("\r", artefatos["tokens.css"])

        # Determinismo byte a byte
        self.assertEqual(artefatos, tokens.gerar_de_css(TOKENS_CSS_VALIDO))

    def test_tokens_tema_escuro_em_media_nao_troca_o_claro(self) -> None:
        claro, escuro = tokens.parse_temas_css(TOKENS_CSS_VALIDO)
        corpo = "".join(f"{k}:{v};" for k, v in escuro.items() if claro.get(k) != v)
        base = ":root{" + "".join(f"{k}:{v};" for k, v in claro.items()) + "}"
        for seletor in (":root", ':root:not([data-tema="claro"])', ":root:not([data-tema='claro'])"):
            css = f"{base}@media (prefers-color-scheme: dark) {{ {seletor} {{ {corpo} }} }}"
            with self.subTest(seletor=seletor):
                self.assertEqual(tokens.parse_temas_css(css), (claro, escuro))
        estreita = base + "@media (max-width: 400px) { :root { --cor-fundo: #000000; } }" + f':root[data-tema="escuro"]{{{corpo}}}'
        self.assertEqual(tokens.parse_temas_css(estreita), (claro, escuro))
        for ruim in (base, base + "@media (prefers-color-scheme: dark) { :root { --cor-fundo: #000000;"):
            with self.assertRaises(ValueError):
                tokens.parse_temas_css(ruim)

    def test_tokens_css_gerado_segue_o_sistema_e_volta_a_ser_lido(self) -> None:
        css = tokens.gerar_de_css(TOKENS_CSS_VALIDO)["tokens.css"]
        self.assertIn("@media (prefers-color-scheme: dark)", css)
        self.assertEqual((css.count("color-scheme: light;"), css.count("color-scheme: dark;")), (1, 2))
        self.assertEqual(tokens.parse_temas_css(css), tokens.parse_temas_css(TOKENS_CSS_VALIDO))

    def test_ferramentas_rodam_pelo_comando_do_readme_sem_aviso(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            pasta = Path(tmp)
            (pasta / "base.css").write_text(TOKENS_CSS_VALIDO, encoding="utf-8")
            (pasta / "t.md").write_text("O app organiza as fotos.", encoding="utf-8")
            for args, rc, trecho in (
                (["tokens", "--css", str(pasta / "base.css"), "--saida", str(pasta / "d")], 0, "gerado em"),
                (["tokens", "--raiz", str(pasta)], 1, "--css"),
                (["prosa", "lint", str(pasta / "t.md")], 0, ""),
            ):
                proc = subprocess.run([sys.executable, "-B", "-m", f"ferramentas.criacao.{args[0]}", *args[1:]],
                                      cwd=ROOT, capture_output=True, text=True, encoding="utf-8")
                self.assertEqual(proc.returncode, rc, proc.stderr)
                self.assertIn(trecho, proc.stdout + proc.stderr)
                self.assertNotIn("Warning", proc.stderr)

    def test_chromium_nas_pastas_novas_e_antigas_do_playwright(self) -> None:
        for rel in ("chromium-1248/chrome-win64/chrome.exe", "chromium-1100/chrome-win/chrome.exe",
                    "chromium-1248/chrome-linux64/chrome", "chromium-1100/chrome-linux/chrome",
                    "chromium_headless_shell-1248/chrome-headless-shell-win64/chrome-headless-shell.exe",
                    "chromium_headless_shell-1248/chrome-headless-shell-linux64/chrome-headless-shell"):
            with self.subTest(rel=rel), tempfile.TemporaryDirectory() as tmp, \
                    mock.patch.dict(os.environ, {"ENGSTACK_CHROMIUM_BIN": "", "PLAYWRIGHT_BROWSERS_PATH": ""}):
                alvo = Path(tmp) / rel
                alvo.parent.mkdir(parents=True)
                alvo.write_bytes(b"x")
                self.assertEqual(Path(plataforma.chromium(browsers_path=tmp)), alvo)

    def test_tokens_comparam_limiar_antes_de_arredondar(self) -> None:
        # Protege o outro calculador de contraste: texto e controles.
        casos = [
            ("#070707", "#777777", 4.5, False),
            ("#020202", "#757575", 4.5, True),
            ("#000000", "#595959", 3.0, False),
            ("#050505", "#5b5b5b", 3.0, True),
        ]
        for frente, fundo, minimo, aprovado in casos:
            with self.subTest(frente=frente, fundo=fundo, minimo=minimo):
                tema = {"--cor-frente": frente, "--cor-fundo": fundo}
                pares = (("--cor-frente", "--cor-fundo", minimo),)
                if aprovado:
                    res = tokens.conferir(tema, tema, pares)
                    self.assertEqual(res["claro"]["--cor-frente/--cor-fundo"], minimo)
                else:
                    with self.assertRaises(ValueError):
                        tokens.conferir(tema, tema, pares)

    def test_rejeita_contraste_insuficiente_e_cli_check(self) -> None:
        baixo = TOKENS_CSS_VALIDO.replace("--cor-texto: #111827;", "--cor-texto: #cccccc;")
        with self.assertRaises(ValueError):
            tokens.gerar_de_css(baixo)

        tmp = Path(tempfile.mkdtemp(prefix="engstack_tok_"))
        try:
            (tmp / "tokens").mkdir()
            (tmp / "tokens" / "base.css").write_text(TOKENS_CSS_VALIDO, encoding="utf-8")
            self.assertEqual(tokens.main(["--raiz", str(tmp), "--saida", str(tmp / "dist")]), 0)
            self.assertEqual(tokens.main(["--raiz", str(tmp), "--saida", str(tmp / "dist"), "--check"]), 0)
        finally:
            shutil.rmtree(tmp, ignore_errors=True)


class TestValorPng(unittest.TestCase):
    def test_png_rgb_com_contraste_aprovado(self) -> None:
        larg, alt = 8, 8
        px = bytearray()
        for y in range(alt):
            for x in range(larg):
                if y < 4 and x < 4:
                    px.extend((10, 10, 10))
                elif y >= 4 and x >= 4:
                    px.extend((240, 240, 240))
                else:
                    px.extend((128, 128, 128))
        dados = _png_sintetico(larg, alt, 2, bytes(px))
        info = valor.analisar_bytes(dados)
        self.assertTrue(info["ok"])
        self.assertEqual(info["largura"], 8)
        self.assertEqual(info["altura"], 8)
        self.assertGreater(info["quadrantes"][3] - info["quadrantes"][0], 200)

    def test_notan_so_com_flag_e_nao_sobrescreve_sem_substituir(self) -> None:
        px = bytes([10]) * 32 + bytes([240]) * 32
        with tempfile.TemporaryDirectory() as tmp:
            png = Path(tmp) / "foto.png"
            notan = Path(tmp) / "foto-notan.png"
            png.write_bytes(_png_sintetico(8, 8, 0, px))
            with contextlib.redirect_stdout(io.StringIO()):
                valor.main([str(png)])
                self.assertFalse(notan.exists())
                valor.main([str(png), "--sem-notan"])
                self.assertFalse(notan.exists())
                valor.main([str(png), "--notan"])
                self.assertTrue(notan.exists())
                antigo = notan.read_bytes()
                erro = io.StringIO()
                with contextlib.redirect_stderr(erro):
                    self.assertEqual(valor.main([str(png), "--notan"]), 2)
                self.assertIn("--substituir", erro.getvalue())
                self.assertEqual(notan.read_bytes(), antigo)
                valor.main([str(png), "--notan", "--substituir"])
                self.assertTrue(notan.exists())

    def test_png_chapado_e_rgba_transparente_e_recusas(self) -> None:
        # Tudo preto -> avisa imagem chapada e sem estrutura
        chapado = _png_sintetico(4, 4, 0, bytes([0] * 16))
        info = valor.analisar_bytes(chapado)
        self.assertFalse(info["ok"])
        self.assertEqual(len(info["avisos"]), 2)

        # RGBA com alfa 0 deve compor sobre branco (lum 255)
        rgba = _png_sintetico(2, 2, 6, bytes([0, 0, 0, 0] * 4))
        larg, alt, lum = valor.ler_png(rgba)
        self.assertEqual((larg, alt), (2, 2))
        self.assertTrue(all(v == 255 for v in lum))

        # Recusas claras
        with self.assertRaises(valor.PngRecusado):
            valor.ler_png(b"nao-e-png")
        with self.assertRaises(valor.PngRecusado):
            valor.ler_png(_png_sintetico(2, 2, 3, bytes([0] * 4)))
        with self.assertRaises(valor.PngRecusado):
            valor.ler_png(_png_sintetico(2, 2, 0, bytes([0] * 4), entrelaca=1))
        with self.assertRaises(valor.PngRecusado):
            valor.ler_png(chapado[:-10])


class TestProsaENota(unittest.TestCase):
    def test_padroes_compilados_uma_vez_e_prioridade_preservada(self) -> None:
        listas = {"nomes": ["Lia"], "fortes": ["tapeçaria", "tapeçaria de"]}
        texto = "Lia LiaX tapeçaria de cobre.\n\nLia tapeçaria."
        with mock.patch.object(prosa, "_padrao", wraps=prosa._padrao) as compilar:
            achados = prosa.lint_prosa(texto, listas=listas)
            self.assertEqual(compilar.call_count, 3)
        self.assertEqual(achados, [
            (1, "forte", "expressao de IA", "tapeçaria de"),
            (1, "forte", "nome generico", "Lia"),
            (3, "forte", "expressao de IA", "tapeçaria"),
            (3, "forte", "nome generico", "Lia"),
        ])
        with mock.patch.object(prosa, "_padrao", wraps=prosa._padrao) as compilar:
            self.assertEqual(prosa.lint_prosa("", listas=listas), [])
            compilar.assert_not_called()

    def test_lint_prosa_pega_expressao_com_ou_sem_acento_e_mostra_o_original(self) -> None:
        for texto, achado in (
            ("O app não apenas organiza.", "não apenas"), ("O app nao apenas organiza.", "nao apenas"),
            ("O app na\u0303o apenas organiza.", "não apenas"), ("Sem dúvida, é bom.", "Sem dúvida"),
            ("Naquela manhã chuvosa, saiu.", "Naquela manha chuvosa"), ("Uma tapeçaria de sons.", "tapeçaria de"),
        ):
            with self.subTest(texto=texto):
                self.assertIn(achado, [a[3] for a in prosa.lint_prosa(texto)])
        self.assertEqual(prosa.lint_prosa("O app organiza as fotos por data."), [])

    def test_lint_prosa_pega_sinais_e_ignora_cercas(self) -> None:
        texto = (
            "\ufeff# Titulo\r\n"
            "Era uma vez uma tapecaria de cores com Elara.\r\n"
            "```md\r\n"
            "Kaelen ecoa no vazio dentro da cerca.\r\n"
            "```\r\n"
        )
        achados = prosa.lint_prosa(texto)
        trechos = [a[3] for a in achados]
        self.assertIn("Elara", trechos)
        self.assertIn("tapecaria de", trechos)
        self.assertIn("Era uma vez", trechos)
        self.assertNotIn("Kaelen", trechos)

        texto_trav = "A casa caiu — sem aviso — durante a tempestade."
        self.assertTrue(any("travessao" in a[2] for a in prosa.lint_prosa(texto_trav)))
        self.assertFalse(any("travessao" in a[2] for a in prosa.lint_prosa(texto_trav, voz_pessoal=True)))

    def test_cli_arquivo_ausente_ou_nao_utf8_sai_com_codigo_2(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            ruim = Path(tmp) / "ruim.md"
            ruim.write_bytes(b"\xff\xfe texto que nao e UTF-8")
            for cmd in ("lint", "nota"):
                for alvo in (Path(tmp) / "naoexiste.md", ruim):
                    with self.subTest(cmd=cmd, alvo=alvo.name):
                        erro = io.StringIO()
                        with contextlib.redirect_stderr(erro):
                            self.assertEqual(prosa.main([cmd, str(alvo)]), 2)
                        self.assertIn("erro", erro.getvalue())
                        self.assertNotIn("Traceback", erro.getvalue())

    def test_modelo_de_critica_passa_em_nota_e_erro_o_cita(self) -> None:
        modelo = (ROOT / "templates" / "critica.md").read_text(encoding="utf-8")
        self.assertEqual(prosa.julgar_critica(modelo)["status"], "PASSOU")
        self.assertIn("templates/critica.md", prosa.julgar_critica("sem secao")["motivos"][0])

    def test_julgar_critica_som_e_indepedencia(self) -> None:
        critica_som = (
            "## Rodada 1\n"
            "Tipo: som\n"
            "Autor-id: agente:a1\n"
            "Crítico-id: agente:a2\n"
            "Notas: forma 4 | timbre 5 | dinamica 4 | tecnica 5\n"
            "```md\n"
            "Ouvida: humano:revisor 2026-01-01\n"
            "```\n"
        )
        # Linha cercada nao vale como audicao humana!
        res = prosa.julgar_critica(critica_som, hoje=date(2026, 5, 1))
        self.assertEqual(res["status"], "PASS_TECNICO")
        self.assertEqual(res["codigo"], 3)

        critica_ouvida = critica_som + "Ouvida: humano:revisor 2026-04-30\n"
        res2 = prosa.julgar_critica(critica_ouvida, hoje=date(2026, 5, 1))
        self.assertEqual(res2["status"], "PASSOU")
        self.assertEqual(res2["codigo"], 0)

        # Mesmo autor e critico deve reprovar
        critica_auto = critica_ouvida.replace("agente:a2", "agente:a1")
        res3 = prosa.julgar_critica(critica_auto, hoje=date(2026, 5, 1))
        self.assertEqual(res3["status"], "FALHOU")
        self.assertEqual(res3["codigo"], 1)


class TestSom(unittest.TestCase):
    def test_sintese_deterministica_e_medicao_wav(self) -> None:
        partitura = {
            "andamento": 120,
            "volume": 0.5,
            "fade_entrada": 0.01,
            "fade_saida": 0.02,
            "faixas": [
                {
                    "nome": "melodia",
                    "timbre": "seno",
                    "adsr": [0.01, 0.05, 0.8, 0.05],
                    "volume": 0.7,
                    "notas": [["A4", 1], ["C5+E5", 1]],
                }
            ],
        }
        canais1, info1 = som.renderizar(partitura, taxa=22050)
        wav1 = som.wav_bytes(canais1, taxa=22050)
        canais2, _ = som.renderizar(partitura, taxa=22050)
        wav2 = som.wav_bytes(canais2, taxa=22050)
        self.assertEqual(wav1, wav2)
        self.assertEqual(info1["canais"], 1)

        lidos, taxa, bits = som.ler_wav_bytes(wav1)
        self.assertEqual((taxa, bits), (22050, 16))
        m = som.medir(lidos, taxa, bits)
        self.assertTrue(m["ok_tecnico"])
        self.assertEqual(m["clipe"], 0)
        self.assertLessEqual(m["pico_db"], -1.0)
        self.assertGreater(m["segundos"], 0.9)

        # Silencio puro falha ok_tecnico
        m_sil = som.medir([[0.0] * 1000], 22050, 16)
        self.assertFalse(m_sil["ok_tecnico"])

        with self.assertRaises(ValueError):
            som.validar_partitura({"andamento": 999, "faixas": []})


class TestPlataforma(unittest.TestCase):
    def test_nao_medido_sem_navegador_e_sem_cache_privado(self) -> None:
        with mock.patch.dict(os.environ, {}, clear=True), mock.patch("shutil.which", return_value=None):
            est = plataforma.estado()
            self.assertEqual(est["status"], "NAO_MEDIDO")
            self.assertIsNone(est["chromium"])
            self.assertIsNone(est["node"])
            self.assertIsNone(est["playwright_python"])

    def test_arquivo_localizado_nunca_e_passou(self) -> None:
        with tempfile.TemporaryDirectory() as tmp, \
                mock.patch.dict(os.environ, {}, clear=True), mock.patch("shutil.which", return_value=None):
            fake = Path(tmp) / "chromium"
            fake.write_bytes(b"texto que nao e navegador")
            est = plataforma.estado(chromium_bin=fake)
            self.assertEqual(est["descoberta_chromium"], "LOCALIZADO")
            self.assertEqual(est["status"], "NAO_MEDIDO")

    def test_maior_versao_numerica_vence_a_ordem_textual(self) -> None:
        with tempfile.TemporaryDirectory() as tmp, \
                mock.patch.dict(os.environ, {}, clear=True), mock.patch("shutil.which", return_value=None):
            base = Path(tmp)
            for versao in ("999", "1100"):
                alvo = base / f"chromium-{versao}" / "chrome-linux" / "chrome"
                alvo.parent.mkdir(parents=True)
                alvo.write_bytes(b"x")
            est = plataforma.estado(browsers_path=base)
            self.assertEqual(Path(est["chromium"]), base / "chromium-1100" / "chrome-linux" / "chrome")


class TestPerfisMultiplataforma(unittest.TestCase):
    def test_entrega_e_oito_perfis_completos_e_desacoplados(self) -> None:
        pasta = RAIZ_ENGSTACK / "perfis"
        entrega = (pasta / "entrega.md").read_text(encoding="utf-8")
        for estado in ("PASSOU", "FALHOU", "NAO_MEDIDO"):
            self.assertIn(estado, entrega)
        for proibido in ("ARCHE_RAIZ_TESTE", "CASA_TEMP_BASE", "D:" + "\\Archives", "ferramentas.area_teste"):
            self.assertNotIn(proibido, entrega)

        esperados = (
            "web.md",
            "android.md",
            "godot.md",
            "desktop-win.md",
            "desktop-linux.md",
            "cli.md",
            "biblioteca.md",
            "servico.md",
        )
        secoes = (
            "## Quando usar",
            "## Pré-requisitos offline",
            "## Build",
            "## Prova mínima",
            "## Casos que reprovam",
            "## Rollback",
        )
        for nome in esperados:
            caminho = pasta / nome
            self.assertTrue(caminho.is_file(), f"perfil ausente: {nome}")
            txt = caminho.read_text(encoding="utf-8")
            for secao in secoes:
                self.assertIn(secao, txt, f"{nome} sem secao {secao}")
            for proibido in ("ARCHE_RAIZ_TESTE", "CASA_TEMP_BASE", "D:" + "\\Archives", "/" + "home/"):
                self.assertNotIn(proibido, txt, f"{nome} contem acoplamento {proibido}")

        web = (pasta / "web.md").read_text(encoding="utf-8")
        self.assertIn("web-3d", web)
        self.assertIn("Three.js", web)
        self.assertIn("Godot", web)
        self.assertIn("ArrowUp", web)
        self.assertIn("tela preta", web.lower())

        android = (pasta / "android.md").read_text(encoding="utf-8")
        self.assertIn("Capacitor", android)
        self.assertIn("APK", android)
        self.assertIn("AAB", android)

        godot = (pasta / "godot.md").read_text(encoding="utf-8")
        self.assertIn("cena real", godot.lower())
        self.assertIn("save/load", godot.lower())

        servico = (pasta / "servico.md").read_text(encoding="utf-8")
        self.assertIn("saúde funcional real", servico.lower())
        self.assertIn("HTTP 200", servico)


if __name__ == "__main__":
    unittest.main()
