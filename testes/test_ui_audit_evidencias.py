"""Evidências locais determinísticas do ui_audit: capturas e HTML/CSS inspecionável."""
from __future__ import annotations

import base64
import io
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

try:  # validação opcional de que os fixtures são imagens reais decodificáveis
    from PIL import Image as _PillowImage
except Exception:  # pragma: no cover - ambiente stdlib puro
    _PillowImage = None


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


_ADAM7_PASSES = (
    (0, 0, 8, 8),
    (4, 0, 8, 8),
    (0, 4, 4, 8),
    (2, 0, 4, 4),
    (0, 2, 2, 4),
    (1, 0, 2, 2),
    (0, 1, 1, 2),
)


def _payload_adam7(width: int, height: int) -> bytes:
    raw = bytearray()
    for x0, y0, dx, dy in _ADAM7_PASSES:
        pw = (width - x0 + dx - 1) // dx if width > x0 else 0
        ph = (height - y0 + dy - 1) // dy if height > y0 else 0
        if pw > 0 and ph > 0:
            bytes_linha = (pw * 3 * 8 + 7) // 8
            linha_pixels = bytes((i * 37 + 11) & 0xFF for i in range(bytes_linha))
            raw.extend((b"\x00" + linha_pixels) * ph)
    return bytes(raw)


def _png_adam7(width: int, height: int) -> bytes:
    ihdr = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 1)
    return (
        b"\x89PNG\r\n\x1a\n"
        + _chunk(b"IHDR", ihdr)
        + _chunk(b"IDAT", zlib.compress(_payload_adam7(width, height)))
        + _chunk(b"IEND", b"")
    )


def _png_com_idat(width: int, height: int, idat: bytes, *, entrelace: int = 0) -> bytes:
    ihdr = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, entrelace)
    return (
        b"\x89PNG\r\n\x1a\n"
        + _chunk(b"IHDR", ihdr)
        + _chunk(b"IDAT", idat)
        + _chunk(b"IEND", b"")
    )


# Imagens mínimas reais de 375x667 (geradas por Pillow e incorporadas para não
# exigir Pillow na suíte): JPEG baseline, WebP VP8 lossy, WebP VP8L lossless e
# WebP estendido VP8X+VP8.
_JPEG_REAL = base64.b64decode("/9j/4AAQSkZJRgABAQAAAQABAAD/2wBDACAWGBwYFCAcGhwkIiAmMFA0MCwsMGJGSjpQdGZ6eHJmcG6AkLicgIiuim5woNqirr7EztDOfJri8uDI8LjKzsb/2wBDASIkJDAqMF40NF7GhHCExsbGxsbGxsbGxsbGxsbGxsbGxsbGxsbGxsbGxsbGxsbGxsbGxsbGxsbGxsbGxsbGxsb/wAARCAKbAXcDASIAAhEBAxEB/8QAHwAAAQUBAQEBAQEAAAAAAAAAAAECAwQFBgcICQoL/8QAtRAAAgEDAwIEAwUFBAQAAAF9AQIDAAQRBRIhMUEGE1FhByJxFDKBkaEII0KxwRVS0fAkM2JyggkKFhcYGRolJicoKSo0NTY3ODk6Q0RFRkdISUpTVFVWV1hZWmNkZWZnaGlqc3R1dnd4eXqDhIWGh4iJipKTlJWWl5iZmqKjpKWmp6ipqrKztLW2t7i5usLDxMXGx8jJytLT1NXW19jZ2uHi4+Tl5ufo6erx8vP09fb3+Pn6/8QAHwEAAwEBAQEBAQEBAQAAAAAAAAECAwQFBgcICQoL/8QAtREAAgECBAQDBAcFBAQAAQJ3AAECAxEEBSExBhJBUQdhcRMiMoEIFEKRobHBCSMzUvAVYnLRChYkNOEl8RcYGRomJygpKjU2Nzg5OkNERUZHSElKU1RVVldYWVpjZGVmZ2hpanN0dXZ3eHl6goOEhYaHiImKkpOUlZaXmJmaoqOkpaanqKmqsrO0tba3uLm6wsPExcbHyMnK0tPU1dbX2Nna4uPk5ebn6Onq8vP09fb3+Pn6/9oADAMBAAIRAxEAPwDGoooqyQooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKACiiigAooooAKKKKAP//Z")
_WEBP_VP8_REAL = base64.b64decode("UklGRnoCAABXRUJQVlA4IG4CAABQOgCdASp3AZsCPtFosVMoJaSioAgBABoJaW7hd2ERQ4AArN2vFych77ZOQ99snJT7ZivRdiN95lb6/teLk5D32ych77ZOQ99snIe+2TkRENubXi5OQ99snIe+2TkPfbJyHvtk5D32ych77ZOQ9+AIB77ZOQ99snIfAfpdrxcnIe+2TkPfbJyHvtk5D32zGWntk5D32ych77ZOQ99snIe+2TkPfbJyHvtk5D32ygZeLk5D32ych77ZOQ99snIe+2TkPfbJyHvtk5D32yc4iLk5D32ych77ZOQ99snIe+2TkPfbJyHvtk5D32ycj/nk5D32ych77ZOQ99snIe+2TkPfbJyHvtk5D32yciIHk5D32ych77ZOQ99snIe+2TkPfbJyHvtk5D32ych9C+l2vFych77ZOQ99snIe+2TkPfbJyHvtk5D32ych8B+l2vFych77ZOQ99snIe+2TkPfbJyHvtk5D32ych78AQD32ych77ZOQ99snIe+2TkPfbJyHvtk5D32ych77cy/T2ych77ZOQ99snIe+2TkPfbJyHvtk5D32ych77ZjLT2ych77ZOQ99snIe+2TkPfbJyHvtk5D32ych77ZQMvFych77ZOQ99snIe+2TkPfbJx/AAP7/uB7+eW/M/d5P9zp46eIsks81GaTyWeajNJ5LPNRmk8lnmozSeSzzUVLcXDQACbsMpbhALe1mybEsE/jpxWiXomzDHADWxFKyxCAF4qHP2WCAHviKVliEALxUOfssEAPfEUrLEIAXioc/ZYIAe+IpWWIQAvFQ5+ywQA98RSssQgBeKhz9lggB74ilZYhAAAAA")
_WEBP_VP8L_REAL = base64.b64decode("UklGRi4AAABXRUJQVlA4TCEAAAAvdoGmAAdQkEIUpv8BAUnS//9kRP8z/vOf//znP//5v54A")
_WEBP_VP8X_REAL = base64.b64decode("UklGRowCAABXRUJQVlA4WAoAAAAAAAAAdgEAmgIAVlA4IG4CAABQOgCdASp3AZsCPtFosVMoJaSioAgBABoJaW7hd2ERQ4AArN2vFych77ZOQ99snJT7ZivRdiN95lb6/teLk5D32ych77ZOQ99snIe+2TkRENubXi5OQ99snIe+2TkPfbJyHvtk5D32ych77ZOQ9+AIB77ZOQ99snIfAfpdrxcnIe+2TkPfbJyHvtk5D32zGWntk5D32ych77ZOQ99snIe+2TkPfbJyHvtk5D32ygZeLk5D32ych77ZOQ99snIe+2TkPfbJyHvtk5D32yc4iLk5D32ych77ZOQ99snIe+2TkPfbJyHvtk5D32ycj/nk5D32ych77ZOQ99snIe+2TkPfbJyHvtk5D32yciIHk5D32ych77ZOQ99snIe+2TkPfbJyHvtk5D32ych9C+l2vFych77ZOQ99snIe+2TkPfbJyHvtk5D32ych8B+l2vFych77ZOQ99snIe+2TkPfbJyHvtk5D32ych78AQD32ych77ZOQ99snIe+2TkPfbJyHvtk5D32ych77cy/T2ych77ZOQ99snIe+2TkPfbJyHvtk5D32ych77ZjLT2ych77ZOQ99snIe+2TkPfbJyHvtk5D32ych77ZQMvFych77ZOQ99snIe+2TkPfbJx/AAP7/uB7+eW/M/d5P9zp46eIsks81GaTyWeajNJ5LPNRmk8lnmozSeSzzUVLcXDQACbsMpbhALe1mybEsE/jpxWiXomzDHADWxFKyxCAF4qHP2WCAHviKVliEALxUOfssEAPfEUrLEIAXioc/ZYIAe+IpWWIQAvFQ5+ywQA98RSssQgBeKhz9lggB74ilZYhAAAAA")


def _jpeg_sem_sos(width: int, height: int) -> bytes:
    sof_payload = bytes([8]) + struct.pack(">HH", height, width) + bytes([1, 1, 0x11, 0])
    sof = b"\xff\xc0" + struct.pack(">H", 2 + len(sof_payload)) + sof_payload
    return b"\xff\xd8" + sof + b"\xff\xd9"


def _jpeg_sem_dados(width: int, height: int) -> bytes:
    sof_payload = bytes([8]) + struct.pack(">HH", height, width) + bytes([1, 1, 0x11, 0])
    sof = b"\xff\xc0" + struct.pack(">H", 2 + len(sof_payload)) + sof_payload
    sos_payload = bytes([1, 1, 0, 0, 63, 0])
    sos = b"\xff\xda" + struct.pack(">H", 2 + len(sos_payload)) + sos_payload
    return b"\xff\xd8" + sof + sos + b"\xff\xd9"


def _webp_vp8x_only(width: int, height: int) -> bytes:
    vp8x = (
        bytes([0, 0, 0, 0])
        + (width - 1).to_bytes(3, "little")
        + (height - 1).to_bytes(3, "little")
    )
    corpo = b"WEBP" + b"VP8X" + struct.pack("<I", len(vp8x)) + vp8x
    return b"RIFF" + struct.pack("<I", len(corpo)) + corpo


def _webp_com_chunks(width: int, height: int, extras: list[tuple[bytes, bytes]]) -> bytes:
    vp8x = (
        bytes([0, 0, 0, 0])
        + (width - 1).to_bytes(3, "little")
        + (height - 1).to_bytes(3, "little")
    )
    corpo = b"WEBP" + b"VP8X" + struct.pack("<I", len(vp8x)) + vp8x
    for fourcc, payload in extras:
        corpo += fourcc + struct.pack("<I", len(payload)) + payload
        if len(payload) & 1:
            corpo += b"\x00"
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


def _relatorio_larguras(larguras: list[int]) -> dict:
    base = _relatorio()
    vp = base["viewports"][0]
    base["viewports"] = [
        {**vp, "nome": f"vp-{w}", "largura": w} for w in larguras
    ]
    return base


def _html_universal(css: str) -> str:
    return (
        '<!doctype html><html lang="pt-BR"><head>'
        '<meta name="viewport" content="width=device-width, initial-scale=1">'
        f"<style>{css}</style></head><body><p>ok</p></body></html>"
    )


def _auditar_html(html: str, **vp_extra: object) -> dict:
    with tempfile.TemporaryDirectory() as tmp:
        caminho = pathlib.Path(tmp) / "pagina.html"
        caminho.write_text(html, encoding="utf-8")
        return auditar_ui(_relatorio(**vp_extra), html_path=caminho)


def _auditar_html_com_larguras(html: str, larguras: list[int]) -> dict:
    with tempfile.TemporaryDirectory() as tmp:
        caminho = pathlib.Path(tmp) / "pagina.html"
        caminho.write_text(html, encoding="utf-8")
        return auditar_ui(_relatorio_larguras(larguras), html_path=caminho)


class TestUiAuditCaptura(unittest.TestCase):
    def test_capturas_validas_png_jpeg_webp_passam(self) -> None:
        formatos = (
            ("captura.png", _png(375, 667)),
            ("captura.jpg", _JPEG_REAL),
            ("captura.webp", _WEBP_VP8_REAL),
            ("captura-lossless.webp", _WEBP_VP8L_REAL),
            ("captura-vp8x.webp", _WEBP_VP8X_REAL),
        )
        with tempfile.TemporaryDirectory() as tmp:
            base = pathlib.Path(tmp)
            for nome, conteudo in formatos:
                with self.subTest(formato=nome):
                    (base / nome).write_bytes(conteudo)
                    res = auditar_ui(_relatorio(captura=nome), base_dir=base)
                    self.assertEqual(res["veredito"], "DECLARADO_CONSISTENTE", res["achados"])
                    self.assertEqual(res["achados"], [])
        if _PillowImage is not None:
            for nome, conteudo in formatos:
                with self.subTest(decodificacao=nome):
                    with _PillowImage.open(io.BytesIO(conteudo)) as imagem:
                        imagem.load()
                        self.assertEqual(imagem.size, (375, 667))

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

    def test_png_sem_pixels_reais_recusado(self) -> None:
        casos = (
            ("idat_vazio", _png_com_idat(375, 667, zlib.compress(b""))),
            ("idat_insuficiente", _png_com_idat(375, 667, zlib.compress(b"\x00\x10\x20\x30"))),
            ("idat_so_filtro", _png_com_idat(375, 667, zlib.compress(b"\x00"))),
        )
        with tempfile.TemporaryDirectory() as tmp:
            base = pathlib.Path(tmp)
            for nome, conteudo in casos:
                with self.subTest(caso=nome):
                    (base / f"{nome}.png").write_bytes(conteudo)
                    res = auditar_ui(_relatorio(captura=f"{nome}.png"), base_dir=base)
                    self.assertEqual(res["veredito"], "RECUSADO")
                    self.assertIn("captura_invalida", {a["tipo"] for a in res["achados"]})

    def test_png_adam7_valido_aceito(self) -> None:
        casos = (
            ("adam7_16x16", 16, 16, _png_adam7(16, 16)),
            ("adam7_375x667", 375, 667, _png_adam7(375, 667)),
        )
        with tempfile.TemporaryDirectory() as tmp:
            base = pathlib.Path(tmp)
            for nome, largura, altura, conteudo in casos:
                with self.subTest(caso=nome):
                    (base / f"{nome}.png").write_bytes(conteudo)
                    res = auditar_ui(
                        _relatorio(largura=largura, altura=altura, captura=f"{nome}.png"),
                        base_dir=base,
                    )
                    self.assertEqual(res["veredito"], "DECLARADO_CONSISTENTE", res["achados"])
                    self.assertEqual(res["achados"], [])
        if _PillowImage is not None:
            for nome, largura, altura, conteudo in casos:
                with self.subTest(decodificacao=nome):
                    with _PillowImage.open(io.BytesIO(conteudo)) as imagem:
                        imagem.load()
                        self.assertEqual(imagem.size, (largura, altura))

    def test_png_adam7_idat_curto_recusado(self) -> None:
        casos = (
            ("adam7_1byte", _png_com_idat(375, 667, zlib.compress(b"\x00"), entrelace=1)),
            ("adam7_4bytes", _png_com_idat(375, 667, zlib.compress(b"\x00\x10\x20\x30"), entrelace=1)),
        )
        with tempfile.TemporaryDirectory() as tmp:
            base = pathlib.Path(tmp)
            for nome, conteudo in casos:
                with self.subTest(caso=nome):
                    (base / f"{nome}.png").write_bytes(conteudo)
                    res = auditar_ui(_relatorio(captura=f"{nome}.png"), base_dir=base)
                    self.assertEqual(res["veredito"], "RECUSADO")
                    self.assertIn("captura_invalida", {a["tipo"] for a in res["achados"]})

    def test_png_entrelace_invalido_recusado(self) -> None:
        png = _png_com_idat(375, 667, zlib.compress(b""), entrelace=2)
        with tempfile.TemporaryDirectory() as tmp:
            base = pathlib.Path(tmp)
            (base / "entrelace2.png").write_bytes(png)
            res = auditar_ui(_relatorio(captura="entrelace2.png"), base_dir=base)
            self.assertEqual(res["veredito"], "RECUSADO")
            self.assertIn("captura_invalida", {a["tipo"] for a in res["achados"]})

    def test_jpeg_sem_sos_dados_ou_eoi_recusado(self) -> None:
        casos = (
            ("sem_sos", _jpeg_sem_sos(375, 667)),
            ("sem_dados", _jpeg_sem_dados(375, 667)),
            ("sem_eoi", _JPEG_REAL[:-2]),
        )
        with tempfile.TemporaryDirectory() as tmp:
            base = pathlib.Path(tmp)
            for nome, conteudo in casos:
                with self.subTest(caso=nome):
                    (base / f"{nome}.jpg").write_bytes(conteudo)
                    res = auditar_ui(_relatorio(captura=f"{nome}.jpg"), base_dir=base)
                    self.assertEqual(res["veredito"], "RECUSADO")
                    self.assertIn("captura_invalida", {a["tipo"] for a in res["achados"]})

    def test_webp_so_vp8x_ou_sem_payload_valido_recusado(self) -> None:
        casos = (
            ("so_vp8x", _webp_vp8x_only(375, 667)),
            ("vp8_vazio", _webp_com_chunks(375, 667, [(b"VP8 ", b"")])),
            ("vp8_curto", _webp_com_chunks(375, 667, [(b"VP8 ", b"\x00" * 10)])),
            ("vp8l_curto", _webp_com_chunks(375, 667, [(b"VP8L", b"\x2f\x00\x00\x00\x00")])),
            ("anmf_vazio", _webp_com_chunks(375, 667, [(b"ANMF", b"")])),
        )
        with tempfile.TemporaryDirectory() as tmp:
            base = pathlib.Path(tmp)
            for nome, conteudo in casos:
                with self.subTest(caso=nome):
                    (base / f"{nome}.webp").write_bytes(conteudo)
                    res = auditar_ui(_relatorio(captura=f"{nome}.webp"), base_dir=base)
                    self.assertEqual(res["veredito"], "RECUSADO")
                    self.assertIn("captura_invalida", {a["tipo"] for a in res["achados"]})

    def test_escala_hidpi_explicita_e_recusa_dimensoes_arbitrarias(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            base = pathlib.Path(tmp)
            (base / "normal.png").write_bytes(_png(20, 30))
            (base / "retina.png").write_bytes(_png(40, 60))
            (base / "triplo.png").write_bytes(_png(60, 90))
            (base / "misto.png").write_bytes(_png(40, 30))
            relatorio = {"largura": 20, "altura": 30}

            for extra in ({}, {"escala": 2}, {"dpr": 2}):
                with self.subTest(caso=f"retina {extra}"):
                    res = auditar_ui(
                        _relatorio(captura="retina.png", **relatorio, **extra),
                        base_dir=base,
                    )
                    self.assertEqual(res["veredito"], "DECLARADO_CONSISTENTE", res["achados"])

            for nome, extra in (
                ("retina_escala_1", {"escala": 1}),
                ("normal_escala_2", {"escala": 2}),
                ("misto_sem_escala", {}),
                ("triplo_sem_escala", {}),
            ):
                arquivo = {"retina_escala_1": "retina.png", "normal_escala_2": "normal.png",
                           "misto_sem_escala": "misto.png", "triplo_sem_escala": "triplo.png"}[nome]
                with self.subTest(caso=nome):
                    res = auditar_ui(
                        _relatorio(captura=arquivo, **relatorio, **extra),
                        base_dir=base,
                    )
                    self.assertEqual(res["veredito"], "RECUSADO")
                    self.assertIn(
                        "captura_dimensao_divergente",
                        {a["tipo"] for a in res["achados"]},
                    )

            res_triplo_explicito = auditar_ui(
                _relatorio(captura="triplo.png", **relatorio, escala=3),
                base_dir=base,
            )
            self.assertEqual(
                res_triplo_explicito["veredito"], "DECLARADO_CONSISTENTE",
                res_triplo_explicito["achados"],
            )

            for invalida in (0, -2, True, "2", "abc"):
                with self.subTest(escala_invalida=invalida):
                    res = auditar_ui(
                        _relatorio(captura="normal.png", **relatorio, escala=invalida),
                        base_dir=base,
                    )
                    self.assertEqual(res["veredito"], "RECUSADO")
                    self.assertIn("escala_invalida", {a["tipo"] for a in res["achados"]})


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

    def test_css_propriedade_vazia_nao_gera_indexerror(self) -> None:
        res = _auditar_html(
            _html_universal("div{overflow-x:;width:900px}"),
            largura=375,
        )
        self.assertEqual(res["veredito"], "RECUSADO")
        self.assertIn("overflow_horizontal_obvio", {a["tipo"] for a in res["achados"]})

        res_ok = _auditar_html(
            _html_universal("div{overflow-x:; max-width:100%; width:900px}"),
            largura=375,
        )
        self.assertEqual(res_ok["veredito"], "DECLARADO_CONSISTENTE", res_ok["achados"])

    def test_media_min_width_fora_do_escopo_do_viewport(self) -> None:
        css = "@media (min-width: 768px) { .largo { width: 600px; } }"
        for largura in (375, 1024):
            with self.subTest(largura=largura):
                res = _auditar_html(_html_universal(css), largura=largura)
                self.assertEqual(res["veredito"], "DECLARADO_CONSISTENTE", res["achados"])

        css_overflow = "@media (min-width: 768px) { .largo { width: 900px; } }"
        res_375 = _auditar_html(_html_universal(css_overflow), largura=375)
        self.assertEqual(res_375["veredito"], "DECLARADO_CONSISTENTE", res_375["achados"])
        res_800 = _auditar_html(_html_universal(css_overflow), largura=800)
        self.assertEqual(res_800["veredito"], "RECUSADO")
        self.assertIn("overflow_horizontal_obvio", {a["tipo"] for a in res_800["achados"]})

    def test_media_max_width_fora_do_escopo_do_viewport(self) -> None:
        css = "@media (max-width: 500px) { .largo { width: 900px; } }"
        for largura in (600, 1024):
            with self.subTest(largura=largura):
                res = _auditar_html(_html_universal(css), largura=largura)
                self.assertEqual(res["veredito"], "DECLARADO_CONSISTENTE", res["achados"])
        for largura in (375, 500):
            with self.subTest(largura=largura):
                res = _auditar_html(_html_universal(css), largura=largura)
                self.assertEqual(res["veredito"], "RECUSADO")
                self.assertIn("overflow_horizontal_obvio", {a["tipo"] for a in res["achados"]})

    def test_media_avaliada_para_cada_viewport_declarado(self) -> None:
        css_ok = "@media (min-width: 768px) { .largo { width: 900px; } }"
        res_ok = _auditar_html_com_larguras(_html_universal(css_ok), [375, 1024])
        self.assertEqual(res_ok["veredito"], "DECLARADO_CONSISTENTE", res_ok["achados"])

        css_overflow = "@media (min-width: 768px) { .largo { width: 1200px; } }"
        res_bad = _auditar_html_com_larguras(_html_universal(css_overflow), [375, 1024])
        self.assertEqual(res_bad["veredito"], "RECUSADO")
        self.assertIn("overflow_horizontal_obvio", {a["tipo"] for a in res_bad["achados"]})

    def test_min_width_prevalece_sobre_max_width(self) -> None:
        res = _auditar_html(
            _html_universal(".cartao { min-width: 900px; max-width: 100%; }"),
            largura=375,
        )
        self.assertEqual(res["veredito"], "RECUSADO")
        self.assertIn("overflow_horizontal_obvio", {a["tipo"] for a in res["achados"]})

        res_ok = _auditar_html(
            _html_universal(".cartao { min-width: 300px; max-width: 100%; }"),
            largura=375,
        )
        self.assertEqual(res_ok["veredito"], "DECLARADO_CONSISTENTE", res_ok["achados"])

        res_width = _auditar_html(
            _html_universal(".cartao { width: 900px; max-width: 100%; }"),
            largura=375,
        )
        self.assertEqual(res_width["veredito"], "DECLARADO_CONSISTENTE", res_width["achados"])

    def test_prefers_reduced_motion_vazio_ou_comentado_nao_silencia(self) -> None:
        movimento = ".botao { transition: opacity 0.2s ease; }"
        casos_vazios = (
            "@media (prefers-reduced-motion: reduce) { }",
            "@media (prefers-reduced-motion: reduce) { /* nada */ }",
            "@media (prefers-reduced-motion: reduce) { .vazio { } }",
            "@media (prefers-reduced-motion: reduce) { .vazio { transition: ; } }",
        )
        for media in casos_vazios:
            with self.subTest(media=media):
                res = _auditar_html(_html_universal(movimento + media), largura=375)
                self.assertEqual(res["veredito"], "RECUSADO")
                self.assertIn(
                    "html_sem_prefers_reduced_motion",
                    {a["tipo"] for a in res["achados"]},
                )

        res_ok = _auditar_html(
            _html_universal(
                movimento
                + "@media (prefers-reduced-motion: reduce) { .botao { transition: none; } }"
            ),
            largura=375,
        )
        self.assertEqual(res_ok["veredito"], "DECLARADO_CONSISTENTE", res_ok["achados"])

    def test_movimento_com_duracao_zero_ou_none_nao_dispara_alerta(self) -> None:
        css = """
        @keyframes girar { from { transform: rotate(0); } to { transform: rotate(360deg); } }
        .a { transition: all 0s; }
        .b { transition-property: opacity; transition-duration: 0s; }
        .c { transition-property: transform; transition-duration: 0ms; }
        .d { transition-duration: 0s; }
        .e { animation: none; }
        .f { animation: girar 0s linear infinite; }
        .g { animation-name: girar; animation-duration: 0s; }
        .h { scroll-behavior: auto; }
        .i { transition: all 0s, opacity 0s; }
        """
        res = _auditar_html(_html_universal(css), largura=375)
        self.assertEqual(res["veredito"], "DECLARADO_CONSISTENTE", res["achados"])
        self.assertEqual(res["achados"], [])

    def test_movimento_real_continua_disparando_alerta(self) -> None:
        casos = (
            (".botao { transition: opacity 0.2s ease; }", "html_sem_prefers_reduced_motion"),
            (".botao { transition: all 0.2s ease; }", "css_transition_all"),
            (".botao { animation: girar 1s linear infinite; }", "html_sem_prefers_reduced_motion"),
            (".botao { transition-property: opacity; transition-duration: 0.2s; }",
             "html_sem_prefers_reduced_motion"),
            (".botao { scroll-behavior: smooth; }", "html_sem_prefers_reduced_motion"),
        )
        for css, tipo in casos:
            with self.subTest(css=css):
                res = _auditar_html(_html_universal(css), largura=375)
                self.assertEqual(res["veredito"], "RECUSADO")
                self.assertIn(tipo, {a["tipo"] for a in res["achados"]})


if __name__ == "__main__":
    unittest.main()
