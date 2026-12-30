import pathlib
import struct
import tempfile
import unittest
import zlib

ROOT = pathlib.Path(__file__).resolve().parents[1]
PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"


def chunk(kind: bytes, data: bytes) -> bytes:
    crc = zlib.crc32(kind + data) & 0xFFFFFFFF
    return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", crc)


def make_png(width: int, height: int, rows_rgb: list[bytes], filtro: int = 0) -> bytes:
    """Constroi um PNG RGB 8-bit valido usando apenas stdlib."""
    ihdr = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
    raw = b"".join(bytes([filtro]) + row for row in rows_rgb)
    idat = zlib.compress(raw)
    return PNG_SIGNATURE + chunk(b"IHDR", ihdr) + chunk(b"IDAT", idat) + chunk(b"IEND", b"")


def verify_capture_png(path: pathlib.Path) -> tuple[bool, str]:
    """Oraculo minimo: rejeita arquivo ausente, PNG invalido ou tela 100% chapada."""
    if not path.is_file():
        return False, "arquivo ausente"
    data = path.read_bytes()
    if len(data) < 33 or not data.startswith(PNG_SIGNATURE):
        return False, "assinatura PNG invalida"
    pos = 8
    width = height = bit_depth = color_type = 0
    idat_parts: list[bytes] = []
    saw_iend = False
    idat_fechado = False
    while pos + 8 <= len(data):
        length, kind = struct.unpack(">I4s", data[pos : pos + 8])
        pos += 8
        if pos + length + 4 > len(data):
            return False, "chunk truncado"
        payload = data[pos : pos + length]
        expected_crc = struct.unpack(">I", data[pos + length : pos + length + 4])[0]
        if (zlib.crc32(kind + payload) & 0xFFFFFFFF) != expected_crc:
            return False, "CRC invalido"
        pos += length + 4
        if idat_parts and kind != b"IDAT":
            idat_fechado = True
        if kind == b"IHDR":
            if pos != 33 or length != 13 or payload[10:] != bytes(3):
                return False, "IHDR invalido"
            width, height, bit_depth, color_type, _, _, _ = struct.unpack(">IIBBBBB", payload)
        elif kind == b"IDAT":
            if idat_fechado:
                return False, "IDAT nao consecutivo"
            idat_parts.append(payload)
        elif kind == b"IEND":
            if length or pos != len(data):
                return False, "IEND invalido"
            saw_iend = True
            break
    if not saw_iend or width < 1 or height < 1 or not idat_parts:
        return False, "PNG incompleto"
    if bit_depth != 8 or color_type not in (2, 6):
        return False, "formato nao suportado pelo oraculo"
    try:
        decoder = zlib.decompressobj()
        raw = decoder.decompress(b"".join(idat_parts))
        if not decoder.eof or decoder.unused_data:
            return False, "IDAT incompleto ou excedente"
    except zlib.error:
        return False, "IDAT corrompido"
    bpp = 3 if color_type == 2 else 4
    stride = 1 + width * bpp
    if len(raw) != stride * height:
        return False, "dimensao inconsistente"
    # O primeiro pixel tem preditor zero em qualquer filtro. Compare os
    # residuos esperados de uma tela uniforme, sem decodificar a imagem toda.
    pixel = raw[1 : 1 + bpp]
    zero = bytes(bpp)
    metade = bytes(c - c // 2 for c in pixel)
    uniforme = True
    transparente = color_type == 6
    for y in range(height):
        start = y * stride
        filtro = raw[start]
        # Alfa nulo em toda a imagem implica residuos alfa todos nulos
        # nos cinco filtros, independentemente dos canais RGB ocultos.
        if transparente and any(raw[start + 4 : start + stride : 4]):
            transparente = False
        if filtro > 4:
            return False, "filtro PNG invalido"
        # None, Sub, Up, Average, Paeth. Nas bordas falta um vizinho.
        acima = zero if y else pixel
        primeiro, outros = (
            (pixel, pixel), (pixel, zero), (acima, acima),
            (metade, zero) if y else (pixel, metade), (acima, zero),
        )[filtro]
        if raw[start + 1 : start + stride] != primeiro + outros * (width - 1):
            uniforme = False
    if transparente:
        return False, "quadro transparente"
    if not uniforme:
        return True, f"PASSOU ({width}x{height})"
    return False, "quadro 100% monocromatico/chapado"


class ProvaVisualPraticaTests(unittest.TestCase):
    def test_contrato_documentado_em_todos_perfis_visuais(self) -> None:
        doc = ROOT / "docs" / "provas" / "prova-pratica-visual.md"
        self.assertTrue(doc.is_file())
        targets = [
            ROOT / "AGENTS.md",
            ROOT / "skills" / "construir" / "SKILL.md",
            ROOT / "skills" / "provar" / "SKILL.md",
            ROOT / "skills" / "revisar" / "SKILL.md",
            ROOT / "perfis" / "godot.md",
            ROOT / "perfis" / "web.md",
            ROOT / "perfis" / "desktop-win.md",
            ROOT / "perfis" / "desktop-linux.md",
            ROOT / "perfis" / "android.md",
        ]
        for target in targets:
            text = target.read_text(encoding="utf-8")
            self.assertIn("prova-pratica-visual.md", text, f"faltou referencia em {target}")

    def test_rejeita_transparencia_total_e_idat_interrompido(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            p = pathlib.Path(tmp) / "captura.png"
            cabecalho = PNG_SIGNATURE + chunk(b"IHDR", struct.pack(">IIBBBBB", 2, 1, 8, 6, 0, 0, 0))
            fim = chunk(b"IEND", b"")
            for alfa in (0, 255):
                dados = zlib.compress(bytes([0, 10, 20, 30, alfa, 90, 80, 70, alfa]))
                partes = chunk(b"IDAT", dados[:4]) + chunk(b"IDAT", dados[4:])
                p.write_bytes(cabecalho + partes + fim)
                self.assertEqual(bool(alfa), verify_capture_png(p)[0])
            p.write_bytes(cabecalho + partes[:16] + chunk(b"tEXt", b"k\0v") + partes[16:] + fim)
            self.assertFalse(verify_capture_png(p)[0])

    def test_oraculo_considera_filtros_png(self) -> None:
        pixel = bytes([81, 40, 21])
        zero = bytes(3)
        metade = bytes([41, 20, 11])
        # Cada par codifica o mesmo bloco uniforme de 2x2.
        with tempfile.TemporaryDirectory() as tmp:
            p = pathlib.Path(tmp) / "captura.png"
            for filtro, linhas in enumerate((
                [pixel * 2, pixel * 2],
                [pixel + zero, pixel + zero],
                [pixel * 2, zero * 2],
                [pixel + metade, metade + zero],
                [pixel + zero, zero * 2],
            )):
                with self.subTest(filtro=filtro):
                    p.write_bytes(make_png(2, 2, linhas, filtro))
                    self.assertIn("monocromatico", verify_capture_png(p)[1])
                    linhas[1] = linhas[1][:-1] + bytes([90])
                    p.write_bytes(make_png(2, 2, linhas, filtro))
                    self.assertTrue(verify_capture_png(p)[0])
            p.write_bytes(make_png(2, 1, [pixel + zero], 5))
            self.assertFalse(verify_capture_png(p)[0])

    def test_oraculo_rejeita_tela_preta_e_aceita_quadro_real(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            base = pathlib.Path(tmp)
            ok_missing, reason_missing = verify_capture_png(base / "inexistente.png")
            self.assertFalse(ok_missing)
            self.assertIn("ausente", reason_missing)

            corrupt = base / "corrupt.png"
            corrupt.write_bytes(b"nao-e-png")
            ok_corrupt, _ = verify_capture_png(corrupt)
            self.assertFalse(ok_corrupt)

            black = base / "black.png"
            black.write_bytes(make_png(4, 4, [b"\x00\x00\x00" * 4 for _ in range(4)]))
            ok_black, reason_black = verify_capture_png(black)
            self.assertFalse(ok_black)
            self.assertIn("monocromatico", reason_black)

            real = base / "real.png"
            rows = [
                b"\x14\x11\x0e" * 4,
                b"\x14\x11\x0e\xed\xe9\xdc\xed\xe9\xdc\x14\x11\x0e",
                b"\x14\x11\x0e\xa6\x34\x2a\xc9\xa1\x5e\x14\x11\x0e",
                b"\x14\x11\x0e" * 4,
            ]
            real.write_bytes(make_png(4, 4, rows))
            ok_real, detail = verify_capture_png(real)
            self.assertTrue(ok_real, detail)


if __name__ == "__main__":
    unittest.main()
