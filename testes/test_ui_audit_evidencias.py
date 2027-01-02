"""Evidências locais determinísticas do ui_audit: capturas e HTML/CSS inspecionável."""
from __future__ import annotations

import pathlib
import struct
import sys
import tempfile
import unittest
import zlib

RAIZ = pathlib.Path(__file__).resolve().parent.parent
if str(RAIZ) not in sys.path:
    sys.path.insert(0, str(RAIZ))

from ferramentas.qualidade.ui_audit import auditar_ui


def _chunk(kind: bytes, data: bytes) -> bytes:
    crc = zlib.crc32(kind + data) & 0xFFFFFFFF
    return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", crc)


def _png(width: int, height: int) -> bytes:
    ihdr = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
    linha = bytes([0]) + b"\x10\x20\x30" * width
    raw = linha * height
    return (
        b"\x89PNG\r\n\x1a\n"
        + _chunk(b"IHDR", ihdr)
        + _chunk(b"IDAT", zlib.compress(raw))
        + _chunk(b"IEND", b"")
    )


def _jpeg(width: int, height: int) -> bytes:
    sof_payload = bytes([8]) + struct.pack(">HH", height, width) + bytes([1, 1, 0x11, 0])
    sof = b"\xff\xc0" + struct.pack(">H", 2 + len(sof_payload)) + sof_payload
    sos_payload = bytes([1, 1, 0, 0, 63, 0])
    sos = b"\xff\xda" + struct.pack(">H", 2 + len(sos_payload)) + sos_payload
    return b"\xff\xd8" + sof + sos + b"\x00\x00" + b"\xff\xd9"


def _webp(width: int, height: int) -> bytes:
    vp8x = (
        bytes([0, 0, 0, 0])
        + (width - 1).to_bytes(3, "little")
        + (height - 1).to_bytes(3, "little")
    )
    corpo = b"WEBP" + b"VP8X" + struct.pack("<I", len(vp8x)) + vp8x
    return b"RIFF" + struct.pack("<I", len(corpo)) + corpo


def _relatorio(**vp_extra: object) -> dict:
    viewport = {
        "nome": "desktop",
        "largura": 375,
        "altura": 667,
        "controles_declarados": ["salvar"],
        "controles_acionados": ["salvar"],
        "estados": ["inicial", "salvo"],
        **vp_extra,
    }
    return {
        "viewports": [viewport],
        "pares_contraste": [{"id": "texto", "fg": "#111111", "bg": "#ffffff"}],
        "not_proven": [],
    }


class TestUiAuditCaptura(unittest.TestCase):
    def test_capturas_validas_png_jpeg_webp_passam(self) -> None:
        formatos = (("png", _png(375, 667)), ("jpg", _jpeg(375, 667)), ("webp", _webp(375, 667)))
        with tempfile.TemporaryDirectory() as tmp:
            base = pathlib.Path(tmp)
            for extensao, conteudo in formatos:
                with self.subTest(formato=extensao):
                    (base / f"captura.{extensao}").write_bytes(conteudo)
                    res = auditar_ui(
                        _relatorio(captura=f"captura.{extensao}"),
                        base_dir=base,
                    )
                    self.assertEqual(res["veredito"], "DECLARADO_CONSISTENTE", res["achados"])
                    self.assertEqual(res["achados"], [])

    def test_captura_inexistente_vazia_corrompida_e_dimensao_falsa_recusadas(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            base = pathlib.Path(tmp)
            for nome, arquivo in (("ausente", None), ("vazia", b""), ("corrompida", b"nao-e-imagem")):
                with self.subTest(caso=nome):
                    if arquivo is not None:
                        (base / f"{nome}.png").write_bytes(arquivo)
                    res = auditar_ui(_relatorio(captura=f"{nome}.png"), base_dir=base)
                    self.assertEqual(res["veredito"], "RECUSADO")
                    self.assertIn(
                        {"ausente": "captura_ausente", "vazia": "captura_vazia",
                         "corrompida": "captura_invalida"}[nome],
                        {a["tipo"] for a in res["achados"]},
                    )

            (base / "real.png").write_bytes(_png(375, 667))
            res = auditar_ui(
                _relatorio(largura=1280, altura=720, captura="real.png"),
                base_dir=base,
            )
            self.assertEqual(res["veredito"], "RECUSADO")
            self.assertIn("captura_dimensao_divergente", {a["tipo"] for a in res["achados"]})

            res_ok = auditar_ui(_relatorio(captura="real.png"), base_dir=base)
            self.assertEqual(res_ok["veredito"], "DECLARADO_CONSISTENTE", res_ok["achados"])


class TestUiAuditHtmlLocal(unittest.TestCase):
    def test_template_decisao_passa_sem_falso_positivo(self) -> None:
        template = RAIZ / "templates" / "decisao.html"
        res = auditar_ui(_relatorio(), html_path=template)
        self.assertEqual(res["veredito"], "DECLARADO_CONSISTENTE", res["achados"])
        self.assertEqual(res["achados"], [])

        res_campo = auditar_ui(
            {**_relatorio(), "html": "decisao.html"},
            base_dir=template.parent,
        )
        self.assertEqual(res_campo["veredito"], "DECLARADO_CONSISTENTE", res_campo["achados"])

    def test_html_responsivo_valido_passa_sem_falso_positivo(self) -> None:
        html_ok = """<!doctype html>
<html lang="pt-BR">
<head>
<meta name="viewport" content="width=device-width, initial-scale=1">
<style>
body { width: 100%; max-width: 60rem; }
.cartao { width: 900px; max-width: 100%; }
.botao { transition: opacity 0.2s ease; }
@media (min-width: 1200px) { .largo { width: 100%; } }
@media (prefers-reduced-motion: reduce) { .botao { transition: none; } }
</style>
</head>
<body><img src="foto.png" alt=""></body>
</html>
"""
        with tempfile.TemporaryDirectory() as tmp:
            caminho = pathlib.Path(tmp) / "ok.html"
            caminho.write_text(html_ok, encoding="utf-8")
            res = auditar_ui(_relatorio(), html_path=caminho)
            self.assertEqual(res["veredito"], "DECLARADO_CONSISTENTE", res["achados"])

    def test_pagina_estatica_sem_movimento_nao_exige_reduced_motion(self) -> None:
        html_estatico = (
            '<!doctype html><html lang="en"><head>'
            '<meta name="viewport" content="width=device-width, initial-scale=1">'
            "</head><body><p>olá</p></body></html>"
        )
        with tempfile.TemporaryDirectory() as tmp:
            caminho = pathlib.Path(tmp) / "estatico.html"
            caminho.write_text(html_estatico, encoding="utf-8")
            res = auditar_ui(_relatorio(), html_path=caminho)
            self.assertEqual(res["veredito"], "DECLARADO_CONSISTENTE", res["achados"])

    def test_problemas_deterministicos_de_html_css_sao_detectados(self) -> None:
        html_ruim = """<!doctype html>
<html>
<head>
<meta name="viewport">
<style>
body { width: 1200px; }
.botao { transition: all 0.2s ease; }
@keyframes girar { from { transform: rotate(0); } to { transform: rotate(360deg); } }
.anim { animation: girar 1s linear infinite; }
</style>
</head>
<body>
<img src="foto.png">
<div style="width: 1500px">x</div>
</body>
</html>
"""
        with tempfile.TemporaryDirectory() as tmp:
            caminho = pathlib.Path(tmp) / "ruim.html"
            caminho.write_text(html_ruim, encoding="utf-8")
            res = auditar_ui(_relatorio(largura=375, altura=667), html_path=caminho)
            self.assertEqual(res["veredito"], "RECUSADO")
            tipos = {a["tipo"] for a in res["achados"]}
            for esperado in (
                "html_sem_lang",
                "html_sem_viewport",
                "html_img_sem_alt",
                "css_transition_all",
                "html_sem_prefers_reduced_motion",
                "overflow_horizontal_obvio",
            ):
                self.assertIn(esperado, tipos)

    def test_html_ausente_ou_vazio_e_recusado(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            base = pathlib.Path(tmp)
            res = auditar_ui(_relatorio(), html_path=base / "nao-existe.html")
            self.assertIn("html_ausente", {a["tipo"] for a in res["achados"]})
            vazio = base / "vazio.html"
            vazio.write_bytes(b"")
            res_vazio = auditar_ui(_relatorio(), html_path=vazio)
            self.assertEqual(res_vazio["veredito"], "RECUSADO")
            self.assertIn("html_vazio", {a["tipo"] for a in res_vazio["achados"]})


if __name__ == "__main__":
    unittest.main()
