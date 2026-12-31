"""Contraprova PDF sintética e opcional; não testa tags ou PDF/UA."""
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest


def _pdf(ordem, valor):
    # Três fragmentos em coordenadas fixas, sem sobreposição.
    trechos = [
        f"BT /F1 14 Tf 20 110 Td (Amostra ficticia) Tj ET",
        f"BT /F1 12 Tf 20 80 Td (Item Azul: {valor}) Tj ET",
        "BT /F1 12 Tf 20 55 Td (Item Ouro: 9) Tj ET",
    ]
    corpo = ("\n".join(trechos[i] for i in ordem) + "\n").encode("ascii")
    objetos = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 240 140]"
        b" /Resources << /Font << /F1 4 0 R >> >> /Contents 5 0 R >>",
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
        f"<< /Length {len(corpo)} >>\nstream\n".encode("ascii") + corpo + b"endstream",
    ]
    dados = bytearray(b"%PDF-1.4\n")
    offsets = []
    for i, obj in enumerate(objetos, 1):
        offsets.append(len(dados))
        dados.extend(f"{i} 0 obj\n".encode("ascii") + obj + b"\nendobj\n")
    xref = len(dados)
    dados.extend(f"xref\n0 {len(objetos)+1}\n0000000000 65535 f \n".encode("ascii"))
    for pos in offsets:
        dados.extend(f"{pos:010d} 00000 n \n".encode("ascii"))
    dados.extend(f"trailer\n<< /Size 6 /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF\n".encode("ascii"))
    return bytes(dados)


@unittest.skipUnless(shutil.which("pdftoppm") and shutil.which("pdftotext"),
                     "NAO_MEDIDO: utilitários Poppler ausentes")
class TestDocumentoEstrutura(unittest.TestCase):
    def test_mesmos_pixels_podem_ter_ordem_textual_distinta(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            correto, trocado, valor = [root / f"{n}.pdf" for n in ("a", "b", "c")]
            correto.write_bytes(_pdf([0, 1, 2], 7))
            trocado.write_bytes(_pdf([0, 2, 1], 7))
            valor.write_bytes(_pdf([0, 1, 2], 8))

            def pixels(pdf):
                out = root / pdf.stem
                subprocess.run(["pdftoppm", "-singlefile", "-r", "72", str(pdf), str(out)],
                               capture_output=True, check=True, timeout=10)
                data = out.with_suffix(".ppm").read_bytes()
                self.assertTrue(data.startswith(b"P6\n"))
                self.assertGreater(len(data), 1000)
                return data

            def extrair(pdf):
                p = subprocess.run(["pdftotext", "-raw", "-enc", "UTF-8", str(pdf), "-"],
                                   capture_output=True, check=True, timeout=10)
                self.assertFalse(p.stderr, p.stderr)
                return p.stdout.decode("utf-8").split()

            esperado = "Amostra ficticia Item Azul: 7 Item Ouro: 9".split()
            # Contraprova concreta de um renderer que aceita os dois.
            golden = pixels(correto)
            self.assertEqual(pixels(trocado), golden)
            self.assertNotEqual(correto.read_bytes(), trocado.read_bytes())
            self.assertNotEqual(pixels(valor), golden)
            self.assertEqual(extrair(correto), esperado)
            self.assertEqual(extrair(trocado), "Amostra ficticia Item Ouro: 9 Item Azul: 7".split())
            self.assertEqual(extrair(valor), "Amostra ficticia Item Azul: 8 Item Ouro: 9".split())
            for pdf in (trocado, valor):
                self.assertNotEqual(extrair(pdf), esperado)


if __name__ == "__main__":
    unittest.main()
