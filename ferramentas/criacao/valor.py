"""Leitor PNG 8-bit puro em stdlib e analise de distribuicao tonal / notan.

Aceita PNG 8-bit em tons de cinza (0), RGB (2) ou RGBA (6), sem entrelacamento.
Composicao de alfa sobre branco. Recusa o restante com `PngRecusado`.
"""
from __future__ import annotations

import struct
import sys
import zlib
from pathlib import Path
from typing import Any

ASSINATURA = b"\x89PNG\r\n\x1a\n"
LIMITE_FAIXA = 80.0      # % acima do qual a imagem e considerada chapada
LIMITE_QUADRANTE = 20.0  # diferenca minima (0..255) entre quadrante mais claro e mais escuro
TONS_NOTAN = (28, 128, 228)
NOMES3 = ("escuro", "medio", "claro")
LADO_NOTAN = 240


class PngRecusado(ValueError):
    """PNG fora do formato suportado, truncado ou corrompido."""


def _paeth(a: int, b: int, c: int) -> int:
    p = a + b - c
    pa, pb, pc = abs(p - a), abs(p - b), abs(p - c)
    if pa <= pb and pa <= pc:
        return a
    return b if pb <= pc else c


def ler_png(dados: bytes) -> tuple[int, int, bytearray]:
    """Devolve (largura, altura, luminancia 0..255 linha a linha)."""
    if dados[:8] != ASSINATURA:
        raise PngRecusado("nao e um PNG (assinatura invalida)")
    pos, ihdr, idat, tem_iend = 8, None, [], False
    while pos + 8 <= len(dados):
        tam, tipo = struct.unpack(">I4s", dados[pos : pos + 8])
        if pos + 12 + tam > len(dados):
            raise PngRecusado("PNG truncado (bloco incompleto)")
        corpo = dados[pos + 8 : pos + 8 + tam]
        pos += 12 + tam
        if tipo == b"IHDR":
            try:
                ihdr = struct.unpack(">IIBBBBB", corpo)
            except struct.error as exc:
                raise PngRecusado("PNG corrompido (cabecalho IHDR invalido)") from exc
        elif tipo == b"IDAT":
            idat.append(corpo)
        elif tipo == b"IEND":
            tem_iend = True
            break
    if ihdr is None or not idat or not tem_iend:
        raise PngRecusado("PNG incompleto (sem IHDR, IDAT ou IEND)")
    larg, alt, prof, cor, _comp, _filtro, entrelaca = ihdr
    if larg == 0 or alt == 0:
        raise PngRecusado("PNG com largura ou altura zero")
    if entrelaca != 0:
        raise PngRecusado("PNG entrelacado (Adam7) nao e aceito")
    if prof != 8:
        raise PngRecusado(f"PNG de {prof} bits nao e aceito; use 8 bits")
    if cor == 3:
        raise PngRecusado("PNG paletado nao e aceito; exporte em RGB ou RGBA")
    if cor not in (0, 2, 6):
        raise PngRecusado("aceito apenas PNG 8-bit cinza, RGB ou RGBA")
    canais = {0: 1, 2: 3, 6: 4}[cor]
    linha = larg * canais
    try:
        cru = zlib.decompress(b"".join(idat))
    except zlib.error as exc:
        raise PngRecusado("PNG truncado ou corrompido (IDAT invalido)") from exc
    if len(cru) != alt * (linha + 1):
        raise PngRecusado("dados do PNG com tamanho incoerente")

    lum = bytearray(larg * alt)
    anterior = bytearray(linha)
    for y in range(alt):
        base = y * (linha + 1)
        filtro = cru[base]
        atual = bytearray(cru[base + 1 : base + 1 + linha])
        if filtro == 1:
            for i in range(canais, linha):
                atual[i] = (atual[i] + atual[i - canais]) & 255
        elif filtro == 2:
            for i in range(linha):
                atual[i] = (atual[i] + anterior[i]) & 255
        elif filtro == 3:
            for i in range(linha):
                esq = atual[i - canais] if i >= canais else 0
                atual[i] = (atual[i] + ((esq + anterior[i]) >> 1)) & 255
        elif filtro == 4:
            for i in range(linha):
                esq = atual[i - canais] if i >= canais else 0
                diag = anterior[i - canais] if i >= canais else 0
                atual[i] = (atual[i] + _paeth(esq, anterior[i], diag)) & 255
        elif filtro != 0:
            raise PngRecusado(f"filtro PNG {filtro} desconhecido")
        anterior = atual
        for x in range(larg):
            o = x * canais
            if canais == 1:
                lum[y * larg + x] = atual[o]
                continue
            r, g, b = atual[o], atual[o + 1], atual[o + 2]
            if canais == 4:
                a = atual[o + 3]
                r = (r * a + 255 * (255 - a)) // 255
                g = (g * a + 255 * (255 - a)) // 255
                b = (b * a + 255 * (255 - a)) // 255
            lum[y * larg + x] = int(0.2126 * r + 0.7152 * g + 0.0722 * b + 0.5)
    return larg, alt, lum


def _chunk(tipo: bytes, corpo: bytes) -> bytes:
    return struct.pack(">I", len(corpo)) + tipo + corpo + struct.pack(">I", zlib.crc32(tipo + corpo) & 0xFFFFFFFF)


def codificar_png_cinza(larg: int, alt: int, pixels: bytes) -> bytes:
    cru = b"".join(b"\x00" + pixels[y * larg : (y + 1) * larg] for y in range(alt))
    return (
        ASSINATURA
        + _chunk(b"IHDR", struct.pack(">IIBBBBB", larg, alt, 8, 0, 0, 0, 0))
        + _chunk(b"IDAT", zlib.compress(cru, 9))
        + _chunk(b"IEND", b"")
    )


def gravar_cinza(caminho: Path, larg: int, alt: int, pixels: bytes) -> None:
    caminho.write_bytes(codificar_png_cinza(larg, alt, pixels))


def faixas(lum: bytearray, n: int) -> list[float]:
    cont = [0] * n
    for v in lum:
        cont[min(n - 1, v * n // 256)] += 1
    total = len(lum) or 1
    return [100.0 * c / total for c in cont]


def medias_quadrantes(larg: int, alt: int, lum: bytearray) -> list[float]:
    mx, my = larg // 2, alt // 2
    soma, cont = [0, 0, 0, 0], [0, 0, 0, 0]
    for y in range(alt):
        qy = 0 if y < my else 1
        linha = lum[y * larg : (y + 1) * larg]
        for qx, parte in ((0, linha[:mx]), (1, linha[mx:])):
            q = qy * 2 + qx
            soma[q] += sum(parte)
            cont[q] += len(parte)
    return [s / c if c else 0.0 for s, c in zip(soma, cont)]


def avisos(f3: list[float], quad: list[float]) -> list[str]:
    saida: list[str] = []
    for nome, p in zip(NOMES3, f3):
        if p > LIMITE_FAIXA:
            saida.append(
                f"imagem chapada: {p:.0f}% da area na faixa {nome} (limite {LIMITE_FAIXA:.0f}%)"
            )
    dif = max(quad) - min(quad)
    if dif < LIMITE_QUADRANTE:
        saida.append(
            f"sem estrutura: diferenca entre quadrantes de {dif:.0f}/255 (minimo {LIMITE_QUADRANTE:.0f})"
        )
    return saida


def notan(larg: int, alt: int, lum: bytearray) -> tuple[int, int, bytes]:
    passo = max(1, -(-max(larg, alt) // LADO_NOTAN))
    # A última célula pode ter menos pixels em qualquer eixo. Inclua toda
    # a imagem e calcule a média só sobre os pixels existentes do bloco.
    nl, na = -(-larg // passo), -(-alt // passo)
    saida = bytearray()
    for by in range(na):
        y0, y1 = by * passo, min(alt, (by + 1) * passo)
        for bx in range(nl):
            x0, x1 = bx * passo, min(larg, (bx + 1) * passo)
            soma = 0
            for y in range(y0, y1):
                soma += sum(lum[y * larg + x0 : y * larg + x1])
            media = soma // ((y1 - y0) * (x1 - x0))
            saida.append(TONS_NOTAN[min(2, media * 3 // 256)])
    return nl, na, bytes(saida)


def analisar_bytes(dados: bytes) -> dict[str, Any]:
    """Analisa bytes de PNG em memoria e devolve metricas, avisos e notan."""
    larg, alt, lum = ler_png(dados)
    f3 = faixas(lum, 3)
    f5 = faixas(lum, 5)
    quad = medias_quadrantes(larg, alt, lum)
    av = avisos(f3, quad)
    nl, na, px_notan = notan(larg, alt, lum)
    return {
        "largura": larg,
        "altura": alt,
        "faixas_3": dict(zip(NOMES3, [round(x, 2) for x in f3])),
        "faixas_5": [round(x, 2) for x in f5],
        "quadrantes": [round(x, 2) for x in quad],
        "avisos": av,
        "ok": not av,
        "notan": (nl, na, px_notan),
    }


def analisar(caminho: Path, gravar_notan: bool = False, substituir: bool = False) -> tuple[str, int]:
    info = analisar_bytes(caminho.read_bytes())
    linhas = [f"{caminho.name}: {info['largura']}x{info['altura']}", "3 faixas:"]
    linhas += [f"  {n:<7} {info['faixas_3'][n]:5.1f}%" for n in NOMES3]
    linhas.append("5 faixas (escuro -> claro): " + "  ".join(f"{p:5.1f}%" for p in info["faixas_5"]))
    linhas.append("quadrantes: " + ", ".join(f"{q:.0f}" for q in info["quadrantes"]))
    if gravar_notan:
        nl, na, px = info["notan"]
        alvo = caminho.with_name(caminho.stem + "-notan.png")
        if alvo.exists() and not substituir:
            raise FileExistsError(f"{alvo.name} ja existe; use --substituir para gravar de novo")
        gravar_cinza(alvo, nl, na, px)
        linhas.append(f"notan gravado em {alvo}")
    linhas += [f"AVISO: {a}" for a in info["avisos"]]
    if info["ok"]:
        linhas.append("ok: estrutura de valor com massas e contraste")
    return "\n".join(linhas), (0 if info["ok"] else 1)


def main(argv: list[str] | None = None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    args = [a for a in argv if not a.startswith("--")]
    if len(args) != 1 or "--ajuda" in argv:
        print("uso: python -m ferramentas.criacao.valor imagem.png [--notan [--substituir]]")
        return 2
    caminho = Path(args[0])
    if not caminho.is_file():
        print(f"erro: arquivo nao encontrado: {caminho}", file=sys.stderr)
        return 2
    try:
        texto, codigo = analisar(caminho, "--notan" in argv, "--substituir" in argv)
    except (PngRecusado, FileExistsError, zlib.error, struct.error) as exc:
        print(f"erro: {exc}", file=sys.stderr)
        return 2
    print(texto)
    return codigo


if __name__ == "__main__":
    sys.exit(main())
