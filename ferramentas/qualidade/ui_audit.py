"""Validador de auditoria de UI (controles, viewports, contraste WCAG AA e clones cromáticos).

Verifica:
- Inventário declarado, comparado com a lista de acionamentos informados por viewport
- Contraste WCAG 2.2 calculado por luminância relativa (>= 4.5:1 normal, >= 3.0:1 texto grande)
- Rejeição de clone cromático idêntico ou quase idêntico disfarçado de 2ª alternativa
- Campo `not_proven` explícito (lista obrigatória).
- Evidência local opcional: captura referenciada em `viewports[].captura`
  (PNG/JPEG/WebP válido com pixels/scan/imagem real, não vazio, dimensão
  compatível com `largura`/`altura` declarados — 1x exato, 2x exato em HiDPI
  ou `escala`/`dpr` explícito) e inspeção estática determinística de HTML/CSS
  local passado por `html_path` ou pelo campo `html` do relatório (`lang`,
  `meta viewport`, `img alt`, `transition: all` só com duração positiva,
  `prefers-reduced-motion` com regra real quando há movimento e largura fixa
  em px maior que o viewport aplicável, respeitando `@media` de largura).

Valida os dados declarados e evidências locais fornecidas; não abre navegador,
não certifica acessibilidade em uma UI renderizada nem substitui inspeção real.
"""
from __future__ import annotations

import math
import pathlib
import re
import struct
import unicodedata
import zlib
from html.parser import HTMLParser
from typing import Any

from ferramentas.seguranca import safety

_HEX_RX = re.compile(r"^#?([0-9A-Fa-f]{3}|[0-9A-Fa-f]{6})$")
_PNG_ASSINATURA = b"\x89PNG\r\n\x1a\n"
_PNG_CANAIS = {0: 1, 2: 3, 3: 1, 4: 2, 6: 4}


def parse_hex_color(color: str) -> tuple[int, int, int]:
    """Converte `#rgb` ou `#rrggbb` em tupla `(r, g, b)` 0..255."""
    if not isinstance(color, str):
        raise ValueError("cor deve ser string hex")
    m = _HEX_RX.match(color.strip())
    if not m:
        raise ValueError(f"cor hex inválida: {color!r}")
    h = m.group(1)
    if len(h) == 3:
        h = "".join(c * 2 for c in h)
    return int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)


def _canal_linear(c_255: int) -> float:
    s = c_255 / 255.0
    if s <= 0.04045:
        return s / 12.92
    return ((s + 0.055) / 1.055) ** 2.4


def luminancia_relativa(color: str) -> float:
    """Calcula luminância relativa WCAG 2.2 (0.0 a 1.0)."""
    r, g, b = parse_hex_color(color)
    return 0.2126 * _canal_linear(r) + 0.7152 * _canal_linear(g) + 0.0722 * _canal_linear(b)


def contraste_wcag(fg: str, bg: str) -> float:
    """Calcula razão de contraste WCAG 2.2 entre foreground e background (1.0 a 21.0)."""
    l1 = luminancia_relativa(fg)
    l2 = luminancia_relativa(bg)
    claro, escuro = (l1, l2) if l1 >= l2 else (l2, l1)
    return (claro + 0.05) / (escuro + 0.05)


def distancia_cromatica(c1: str, c2: str) -> float:
    """Distância euclidiana normalizada (0.0 = idênticas, 1.0 = preto vs branco) em sRGB."""
    r1, g1, b1 = parse_hex_color(c1)
    r2, g2, b2 = parse_hex_color(c2)
    dist = math.sqrt((r1 - r2) ** 2 + (g1 - g2) ** 2 + (b1 - b2) ** 2)
    return dist / math.sqrt(3 * (255 ** 2))


def _texto_grafico(texto: object) -> bool:
    """Rótulos exigem ao menos letra, número, pontuação ou símbolo Unicode."""
    return isinstance(texto, str) and any(unicodedata.category(c)[0] in "LNPS" for c in texto)


def _chave(texto: object) -> str:
    return " ".join(unicodedata.normalize("NFKC", texto).casefold().split()) if _texto_grafico(texto) else ""


def _lista_ids(valor: object) -> bool:
    """Rótulos gráficos; IDs de controles são literais e podem diferir por caixa."""
    return (isinstance(valor, list)
            and all(_texto_grafico(x) and x == x.strip() for x in valor)
            and len(set(valor)) == len(valor))


def _checar_direcoes(direcoes: object) -> list[dict[str, Any]]:
    """Apanha duplicatas declaradas; não julga imagens nem equivalência semântica."""
    if not isinstance(direcoes, list) or len(direcoes) < 2:
        return [{"tipo": "direcoes_invalidas", "detalhe": "para comparar, informe duas ou mais direções"}]
    achados: list[dict[str, Any]] = []
    vistos: set[tuple[str, str]] = set()
    ids: set[str] = set()
    for i, d in enumerate(direcoes):
        vals = [_chave(d.get(k)) for k in ("id", "composicao", "acao_principal")] if isinstance(d, dict) else []
        if not vals or not all(vals) or vals[0] in ids:
            achados.append({"tipo": "direcao_invalida", "indice": i, "detalhe": "ID único, composição e ação são obrigatórios"})
            continue
        ident, composicao, acao = vals
        ids.add(ident)
        if (composicao, acao) in vistos:
            achados.append({"tipo": "direcao_repetida", "indice": i, "detalhe": "mesma composição e ação declaradas; mudar a cor não é outra direção"})
        vistos.add((composicao, acao))
    return achados


def _int_positivo(valor: object) -> int | None:
    if isinstance(valor, bool) or not isinstance(valor, int) or valor <= 0:
        return None
    return valor


_ADAM7_PASSES = (
    (0, 0, 8, 8),
    (4, 0, 8, 8),
    (0, 4, 4, 8),
    (2, 0, 4, 4),
    (0, 2, 2, 4),
    (1, 0, 2, 2),
    (0, 1, 1, 2),
)


def _tamanho_minimo_png(
    largura: int, altura: int, profundidade: int, cor: int, entrelace: int
) -> int | None:
    if entrelace not in (0, 1):
        return None
    canais = _PNG_CANAIS[cor]
    if entrelace == 0:
        bytes_linha = (largura * canais * profundidade + 7) // 8
        return altura * (1 + bytes_linha)
    esperado = 0
    for x0, y0, dx, dy in _ADAM7_PASSES:
        pw = (largura - x0 + dx - 1) // dx if largura > x0 else 0
        ph = (altura - y0 + dy - 1) // dy if altura > y0 else 0
        if pw > 0 and ph > 0:
            esperado += ph * (1 + (pw * canais * profundidade + 7) // 8)
    return esperado


def _dimensoes_png(data: bytes) -> tuple[tuple[int, int] | None, str]:
    if len(data) < 33 or not data.startswith(_PNG_ASSINATURA):
        return None, "assinatura PNG inválida"
    pos = 8
    largura = altura = 0
    profundidade = cor = entrelace = 0
    viu_ihdr = viu_iend = False
    idat: list[bytes] = []
    idat_fechado = False
    while pos + 12 <= len(data):
        comprimento, tipo = struct.unpack(">I4s", data[pos:pos + 8])
        pos += 8
        if comprimento > len(data) - pos - 4:
            return None, "chunk PNG truncado"
        payload = data[pos:pos + comprimento]
        pos += comprimento
        crc = struct.unpack(">I", data[pos:pos + 4])[0]
        pos += 4
        if (zlib.crc32(tipo + payload) & 0xFFFFFFFF) != crc:
            return None, "CRC PNG inválido"
        if not viu_ihdr:
            if tipo != b"IHDR" or comprimento != 13:
                return None, "IHDR PNG inválido"
            largura, altura, profundidade, cor, compressao, filtro, entrelace = struct.unpack(
                ">IIBBBBB", payload
            )
            if (largura < 1 or altura < 1 or profundidade not in (1, 2, 4, 8, 16)
                    or cor not in (0, 2, 3, 4, 6) or compressao != 0 or filtro != 0
                    or entrelace not in (0, 1)):
                return None, "cabeçalho IHDR inválido"
            viu_ihdr = True
        elif tipo == b"IDAT":
            if idat_fechado:
                return None, "IDAT PNG fora de ordem"
            idat.append(payload)
        else:
            if idat:
                idat_fechado = True
            if tipo == b"IEND":
                if comprimento or pos != len(data):
                    return None, "IEND PNG inválido"
                viu_iend = True
                break
    if not viu_ihdr or not idat or not viu_iend:
        return None, "PNG incompleto"
    try:
        decodificador = zlib.decompressobj()
        restante = b"".join(idat)
        total = 0
        while restante:
            saida = decodificador.decompress(restante, 1 << 20)
            total += len(saida)
            restante = decodificador.unconsumed_tail
            if not saida and restante:
                return None, "IDAT PNG corrompido"
        if decodificador.eof:
            total += len(decodificador.flush(1 << 16))
        if not decodificador.eof or decodificador.unused_data:
            return None, "IDAT PNG incompleto"
    except zlib.error:
        return None, "IDAT PNG corrompido"
    minimo = _tamanho_minimo_png(largura, altura, profundidade, cor, entrelace)
    if minimo is None or total < minimo:
        return None, "IDAT PNG sem pixels suficientes"
    return (largura, altura), ""


def _dimensoes_jpeg(data: bytes) -> tuple[tuple[int, int] | None, str]:
    if len(data) < 4 or not data.startswith(b"\xff\xd8"):
        return None, "assinatura JPEG inválida"
    pos = 2
    largura = altura = 0
    viu_sos = viu_dados_scan = False
    sof = {0xC0, 0xC1, 0xC2, 0xC3, 0xC5, 0xC6, 0xC7, 0xC9, 0xCA, 0xCB, 0xCD, 0xCE, 0xCF}
    while pos < len(data):
        if data[pos] != 0xFF:
            return None, "segmento JPEG inválido"
        while pos < len(data) and data[pos] == 0xFF:
            pos += 1
        if pos >= len(data):
            return None, "JPEG truncado"
        marcador = data[pos]
        pos += 1
        if marcador == 0xD9:
            if largura < 1 or altura < 1 or not viu_sos or not viu_dados_scan:
                return None, "JPEG sem scan de imagem"
            if pos != len(data):
                return None, "dados após EOI JPEG"
            return (largura, altura), ""
        if marcador == 0x01 or 0xD0 <= marcador <= 0xD7:
            continue
        if marcador == 0xD8:
            return None, "SOI JPEG duplicado"
        if pos + 2 > len(data):
            return None, "segmento JPEG truncado"
        tamanho = struct.unpack(">H", data[pos:pos + 2])[0]
        if tamanho < 2 or pos + tamanho > len(data):
            return None, "segmento JPEG truncado"
        if marcador in sof:
            if tamanho < 7:
                return None, "SOF JPEG inválido"
            altura, largura = struct.unpack(">HH", data[pos + 3:pos + 7])
            if largura < 1 or altura < 1:
                return None, "dimensões JPEG inválidas"
        if marcador == 0xDA:
            if largura < 1 or altura < 1:
                return None, "JPEG sem SOF antes do scan"
            if tamanho < 6:
                return None, "SOS JPEG inválido"
            pos += tamanho
            viu_sos = True
            dados_scan = 0
            while pos < len(data):
                byte = data[pos]
                if byte != 0xFF:
                    dados_scan += 1
                    pos += 1
                    continue
                j = pos + 1
                while j < len(data) and data[j] == 0xFF:
                    j += 1
                if j >= len(data):
                    return None, "JPEG truncado"
                proximo = data[j]
                if proximo == 0x00:
                    dados_scan += 1
                    pos = j + 1
                    continue
                if 0xD0 <= proximo <= 0xD7:
                    pos = j + 1
                    continue
                if proximo == 0xD9:
                    if dados_scan < 1:
                        return None, "JPEG sem dados de imagem"
                    viu_dados_scan = True
                    if j + 1 != len(data):
                        return None, "dados após EOI JPEG"
                    return (largura, altura), ""
                if dados_scan < 1:
                    return None, "JPEG sem dados de imagem"
                viu_dados_scan = True
                pos = j - 1
                break
            else:
                return None, "JPEG sem EOI"
            continue
        pos += tamanho
    return None, "JPEG sem EOI"


def _dimensoes_webp(data: bytes) -> tuple[tuple[int, int] | None, str]:
    if len(data) < 12 or data[:4] != b"RIFF" or data[8:12] != b"WEBP":
        return None, "assinatura WebP inválida"
    tamanho_riff = struct.unpack("<I", data[4:8])[0]
    if tamanho_riff < 4 or 8 + tamanho_riff > len(data):
        return None, "RIFF WebP inválido"
    fim_riff = 8 + tamanho_riff
    pos = 12
    dims: tuple[int, int] | None = None
    tem_payload_imagem = False
    while pos + 8 <= fim_riff:
        fourcc = data[pos:pos + 4]
        tamanho = struct.unpack("<I", data[pos + 4:pos + 8])[0]
        pos += 8
        if pos + tamanho + (tamanho & 1) > fim_riff:
            return None, "chunk WebP truncado"
        payload = data[pos:pos + tamanho]
        if fourcc == b"VP8X":
            if tamanho < 10:
                return None, "VP8X inválido"
            largura = 1 + int.from_bytes(payload[4:7], "little")
            altura = 1 + int.from_bytes(payload[7:10], "little")
            if largura > 0 and altura > 0:
                dims = (largura, altura)
        elif fourcc == b"VP8 ":
            if tamanho < 10 or payload[3:6] != b"\x9d\x01\x2a":
                return None, "VP8 inválido"
            particao = int.from_bytes(payload[0:3], "little") >> 5
            if particao < 1 or tamanho < 10 + particao:
                return None, "VP8 sem payload de imagem"
            largura = struct.unpack("<H", payload[6:8])[0] & 0x3FFF
            altura = struct.unpack("<H", payload[8:10])[0] & 0x3FFF
            if largura < 1 or altura < 1:
                return None, "dimensões VP8 inválidas"
            if dims is None:
                dims = (largura, altura)
            tem_payload_imagem = True
        elif fourcc == b"VP8L":
            if tamanho < 6 or payload[0] != 0x2F:
                return None, "VP8L inválido"
            bits = int.from_bytes(payload[1:5], "little")
            largura = (bits & 0x3FFF) + 1
            altura = ((bits >> 14) & 0x3FFF) + 1
            if largura < 1 or altura < 1:
                return None, "dimensões VP8L inválidas"
            if dims is None:
                dims = (largura, altura)
            tem_payload_imagem = True
        elif fourcc == b"ANMF":
            if tamanho < 1:
                return None, "ANMF vazia"
            tem_payload_imagem = True
        pos += tamanho + (tamanho & 1)
    if dims is None:
        return None, "WebP sem dimensões reconhecidas"
    if not tem_payload_imagem:
        return None, "WebP sem payload de imagem"
    return dims, ""


def _dimensoes_imagem(data: bytes) -> tuple[tuple[int, int] | None, str]:
    if data.startswith(_PNG_ASSINATURA):
        return _dimensoes_png(data)
    if data.startswith(b"\xff\xd8"):
        return _dimensoes_jpeg(data)
    if len(data) >= 12 and data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return _dimensoes_webp(data)
    return None, "não é PNG, JPEG ou WebP válido"


def _checar_captura(
    vp: dict[str, Any],
    viewport: str,
    base_dir: pathlib.Path | None,
    achados: list[dict[str, Any]],
) -> None:
    if "captura" not in vp:
        return
    captura = vp.get("captura")
    if not isinstance(captura, str) or not captura.strip():
        achados.append({
            "tipo": "captura_invalida",
            "viewport": viewport,
            "detalhe": "campo 'captura' deve ser caminho de arquivo em texto não vazio",
        })
        return
    caminho = pathlib.Path(captura)
    if not caminho.is_absolute() and base_dir is not None:
        caminho = base_dir / caminho
    if not caminho.exists():
        achados.append({
            "tipo": "captura_ausente",
            "viewport": viewport,
            "caminho": captura,
            "detalhe": "arquivo de captura não existe",
        })
        return
    if not caminho.is_file():
        achados.append({
            "tipo": "captura_invalida",
            "viewport": viewport,
            "caminho": captura,
            "detalhe": "captura não é arquivo regular",
        })
        return
    try:
        if caminho.stat().st_size <= 0:
            achados.append({
                "tipo": "captura_vazia",
                "viewport": viewport,
                "caminho": captura,
                "detalhe": "arquivo de captura vazio",
            })
            return
        dados = caminho.read_bytes()
    except OSError as exc:
        achados.append({
            "tipo": "captura_invalida",
            "viewport": viewport,
            "caminho": captura,
            "detalhe": f"falha ao ler captura: {exc}",
        })
        return
    dims, motivo = _dimensoes_imagem(dados)
    if dims is None:
        achados.append({
            "tipo": "captura_invalida",
            "viewport": viewport,
            "caminho": captura,
            "detalhe": motivo,
        })
        return
    largura_real, altura_real = dims
    escala_presente = "escala" in vp or "dpr" in vp
    escala = 1.0
    if escala_presente:
        bruto = vp.get("escala", vp.get("dpr"))
        if isinstance(bruto, bool) or not isinstance(bruto, (int, float)) \
                or not math.isfinite(bruto) or bruto <= 0:
            achados.append({
                "tipo": "escala_invalida",
                "viewport": viewport,
                "detalhe": "campo 'escala'/'dpr' deve ser número positivo finito",
            })
            return
        escala = float(bruto)
    declarados: list[tuple[str, int]] = []
    for campo, real in (("largura", largura_real), ("altura", altura_real)):
        if campo not in vp:
            continue
        declarado = _int_positivo(vp.get(campo))
        if declarado is None:
            achados.append({
                "tipo": "dimensao_viewport_invalida",
                "viewport": viewport,
                "campo": campo,
                "detalhe": f"viewport declara '{campo}' inválido para comparar com a captura",
            })
        else:
            declarados.append((campo, declarado))
    if not declarados:
        return
    # Escala explícita é estrita; sem escala, aceita 1x exato ou 2x exato (HiDPI).
    escalas = [escala] if escala_presente else [1.0, 2.0]
    reais = {"largura": largura_real, "altura": altura_real}
    if any(
        all(math.isclose(reais[campo], declarado * fator, rel_tol=0, abs_tol=1e-9)
            for campo, declarado in declarados)
        for fator in escalas
    ):
        return
    sufixo = (
        f" com escala {escala:g}"
        if escala_presente
        else " (esperado 1x exato ou 2x exato em HiDPI)"
    )
    for campo, declarado in declarados:
        achados.append({
            "tipo": "captura_dimensao_divergente",
            "viewport": viewport,
            "campo": campo,
            "declarado": declarado,
            "real": reais[campo],
            "caminho": captura,
            "detalhe": (
                f"captura tem {largura_real}x{altura_real} px, mas o viewport "
                f"declara {campo}={declarado}{sufixo}"
            ),
        })


class _InspetorHTML(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.lang: str | None = None
        self.tem_viewport = False
        self.viewport_conteudo = ""
        self.imgs_sem_alt: list[tuple[int, str]] = []
        self.style_css: list[tuple[str, int]] = []
        self.inline_css: list[tuple[str, int]] = []
        self._em_style = False
        self._style_partes: list[str] = []
        self._style_linha = 1

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        dados = {str(k).lower(): v for k, v in attrs}
        linha, _ = self.getpos()
        tag = tag.lower()
        if tag == "html" and self.lang is None:
            self.lang = dados.get("lang")
        if tag == "meta":
            nome = (dados.get("name") or "").strip().lower()
            if nome == "viewport":
                self.tem_viewport = True
                self.viewport_conteudo = (dados.get("content") or "").strip()
        if tag == "img" and "alt" not in dados:
            self.imgs_sem_alt.append((linha, str(dados.get("src") or "")))
        if tag == "style":
            self._em_style = True
            self._style_partes = []
            self._style_linha = linha
        estilo = dados.get("style")
        if isinstance(estilo, str) and estilo.strip():
            self.inline_css.append((estilo, linha))

    def handle_endtag(self, tag: str) -> None:
        if tag.lower() == "style" and self._em_style:
            self.style_css.append(("".join(self._style_partes), self._style_linha))
            self._em_style = False
            self._style_partes = []

    def handle_data(self, data: str) -> None:
        if self._em_style:
            self._style_partes.append(data)


def _sem_comentarios_css(texto: str) -> str:
    return re.sub(r"/\*.*?\*/", lambda m: "\n" * m.group(0).count("\n"), texto, flags=re.S)


def _blocos_css(css: str) -> list[dict[str, Any]]:
    css = _sem_comentarios_css(css)
    blocos: list[dict[str, Any]] = []
    pilha: list[dict[str, Any]] = []
    buffer: list[str] = []
    buffer_linha = 1
    linha = 1
    quote: str | None = None
    escape = False
    parenteses = 0

    def flush() -> None:
        nonlocal buffer, buffer_linha
        if not pilha or pilha[-1]["grupo"]:
            buffer = []
            buffer_linha = linha
            return
        texto = "".join(buffer).strip()
        if texto and ":" in texto:
            prop, valor = texto.split(":", 1)
            prop = prop.strip().lower()
            valor = valor.strip()
            if prop and not prop.startswith("@"):
                pilha[-1]["declaracoes"].append((prop, valor, buffer_linha))
        buffer = []
        buffer_linha = linha

    i = 0
    while i < len(css):
        ch = css[i]
        if quote:
            buffer.append(ch)
            if escape:
                escape = False
            elif ch == "\\":
                escape = True
            elif ch == quote:
                quote = None
            if ch == "\n":
                linha += 1
            i += 1
            continue
        if ch in ('"', "'"):
            quote = ch
            buffer.append(ch)
            i += 1
            continue
        if ch == "(":
            parenteses += 1
        elif ch == ")" and parenteses:
            parenteses -= 1
        if ch == "{" and parenteses == 0:
            prelude = "".join(buffer).strip()
            buffer = []
            buffer_linha = linha
            baixo = prelude.lower()
            ignorar = (
                (pilha[-1]["ignorar"] if pilha else False)
                or baixo.startswith("@keyframes")
                or baixo.startswith("@-webkit-keyframes")
                or (baixo.startswith("@media") and "print" in baixo)
            )
            pilha.append({
                "prelude": prelude,
                "grupo": prelude.startswith("@"),
                "ignorar": ignorar,
                "declaracoes": [],
            })
            i += 1
            continue
        if ch == "}" and parenteses == 0:
            if pilha:
                atual = pilha[-1]
                if not atual["grupo"]:
                    flush()
                medias = [
                    e["prelude"] for e in pilha[:-1]
                    if e["grupo"] and e["prelude"].strip().lower().startswith("@media")
                ]
                fechado = pilha.pop()
                if not fechado["grupo"] and fechado["prelude"]:
                    fechado["medias"] = medias
                    blocos.append(fechado)
            buffer = []
            buffer_linha = linha
            i += 1
            continue
        if ch == ";" and parenteses == 0:
            flush()
            i += 1
            continue
        if ch == "\n":
            linha += 1
        buffer.append(ch)
        i += 1
    return blocos


def _declaracoes_inline(estilo: str, linha: int) -> list[tuple[str, str, int]]:
    estilo = _sem_comentarios_css(estilo)
    partes: list[str] = []
    buffer: list[str] = []
    quote: str | None = None
    escape = False
    parenteses = 0
    for ch in estilo:
        if quote:
            buffer.append(ch)
            if escape:
                escape = False
            elif ch == "\\":
                escape = True
            elif ch == quote:
                quote = None
            continue
        if ch in ('"', "'"):
            quote = ch
            buffer.append(ch)
            continue
        if ch == "(":
            parenteses += 1
        elif ch == ")" and parenteses:
            parenteses -= 1
        if ch == ";" and parenteses == 0:
            partes.append("".join(buffer))
            buffer = []
            continue
        buffer.append(ch)
    if buffer:
        partes.append("".join(buffer))
    declaracoes: list[tuple[str, str, int]] = []
    for parte in partes:
        if ":" not in parte:
            continue
        prop, valor = parte.split(":", 1)
        prop = prop.strip().lower()
        valor = valor.strip()
        if prop and not prop.startswith("@"):
            declaracoes.append((prop, valor, linha))
    return declaracoes


def _tem_tempo_positivo(valor: str) -> bool:
    tempos = re.findall(r"(?i)((?:\d+(?:\.\d+)?|\.\d+))(ms|s)\b", valor)
    return any(float(numero) > 0 for numero, _ in tempos)


def _valor_nenhum(valor: str) -> bool:
    return valor.strip().lower() in ("none", "initial", "inherit", "unset", "")


def _declaracao_e_movimento(prop: str, valor: str) -> bool:
    baixo = valor.strip().lower()
    if prop in ("transition", "animation"):
        if _valor_nenhum(valor):
            return False
        return _tem_tempo_positivo(valor)
    if prop in ("transition-duration", "animation-duration"):
        return _tem_tempo_positivo(valor)
    if prop in ("transition-property", "animation-name"):
        # sozinho não anima sem duração positiva correlata
        return False
    if prop == "scroll-behavior":
        return baixo == "smooth"
    return False


def _bloco_tem_movimento(declaracoes: list[tuple[str, str, int]]) -> bool:
    sh_trans = [v for p, v, _ in declaracoes if p == "transition"]
    sh_anim = [v for p, v, _ in declaracoes if p == "animation"]
    long_trans_dur = [v for p, v, _ in declaracoes if p == "transition-duration"]
    long_trans_prop = [v for p, v, _ in declaracoes if p == "transition-property"]
    long_anim_dur = [v for p, v, _ in declaracoes if p == "animation-duration"]
    long_anim_name = [v for p, v, _ in declaracoes if p == "animation-name"]
    for valor in sh_trans:
        if not _valor_nenhum(valor) and _tem_tempo_positivo(valor):
            return True
    for valor in sh_anim:
        if not _valor_nenhum(valor) and _tem_tempo_positivo(valor):
            return True
    for prop, valor, _ in declaracoes:
        if prop == "scroll-behavior" and valor.strip().lower() == "smooth":
            return True
    if long_trans_dur:
        if any(_tem_tempo_positivo(v) for v in long_trans_dur) \
                and (not long_trans_prop or any(not _valor_nenhum(v) for v in long_trans_prop)):
            return True
    elif long_trans_prop and any(not _valor_nenhum(v) for v in long_trans_prop):
        return True
    if long_anim_dur:
        if any(_tem_tempo_positivo(v) for v in long_anim_dur) \
                and (not long_anim_name or any(not _valor_nenhum(v) for v in long_anim_name)):
            return True
    elif long_anim_name and any(not _valor_nenhum(v) for v in long_anim_name):
        return True
    return False


def _transicao_all_ativa(
    prop: str, valor: str, declaracoes: list[tuple[str, str, int]]
) -> bool:
    if not re.search(r"(?i)(?<![\w-])all(?![\w-])", valor):
        return False
    if prop == "transition":
        for item in valor.split(","):
            if re.search(r"(?i)(?<![\w-])all(?![\w-])", item) \
                    and _tem_tempo_positivo(item):
                return True
        return False
    if prop == "transition-property":
        if _valor_nenhum(valor):
            return False
        return any(
            _tem_tempo_positivo(v)
            for p, v, _ in declaracoes
            if p in ("transition", "transition-duration")
        )
    return False


def _blocos_evitam_overflow(
    declaracoes: list[tuple[str, str, int]],
) -> tuple[bool, bool]:
    evita_x = max_rel = False
    for prop, valor, _ in declaracoes:
        baixo = valor.strip().lower()
        partes = baixo.split()
        if prop == "max-width" and ("%" in baixo or "vw" in baixo):
            max_rel = True
        if prop == "overflow-x" and partes and partes[0] in ("auto", "scroll", "hidden", "clip"):
            evita_x = True
    return evita_x, max_rel


_MEDIA_LARGURA_RX = re.compile(
    r"(?i)\(\s*(min-width|max-width)\s*:\s*([0-9]*\.?[0-9]+)\s*(px|em|rem)\s*\)"
)


def _media_aplica_largura(prelude: str, largura: int) -> bool:
    consulta = re.sub(r"(?i)^\s*@media\b", "", prelude).strip()
    if not consulta:
        return True
    for parte in consulta.split(","):
        baixo = parte.strip().lower()
        if not baixo or "print" in baixo:
            continue
        ok = True
        for tipo, numero, unidade in _MEDIA_LARGURA_RX.findall(parte):
            valor = float(numero) * (16.0 if unidade.lower() in ("em", "rem") else 1.0)
            if tipo.lower() == "min-width" and largura < valor:
                ok = False
            elif tipo.lower() == "max-width" and largura > valor:
                ok = False
        if ok:
            return True
    return False


def _valor_px(valor: str) -> float | None:
    m = re.fullmatch(r"\s*(\d+(?:\.\d+)?)px\s*(?:!important\s*)?", valor, flags=re.I)
    return float(m.group(1)) if m else None


def _checar_html(
    entrada: object,
    base_dir: pathlib.Path | None,
    larguras: list[int],
    achados: list[dict[str, Any]],
) -> None:
    if isinstance(entrada, pathlib.Path):
        caminho_texto = str(entrada)
    elif isinstance(entrada, str):
        caminho_texto = entrada
    else:
        achados.append({
            "tipo": "html_invalido",
            "detalhe": "caminho HTML deve ser texto não vazio",
        })
        return
    if not caminho_texto.strip():
        achados.append({
            "tipo": "html_invalido",
            "detalhe": "caminho HTML deve ser texto não vazio",
        })
        return
    caminho = pathlib.Path(caminho_texto)
    if not caminho.is_absolute() and base_dir is not None:
        caminho = base_dir / caminho
    if not caminho.exists():
        achados.append({
            "tipo": "html_ausente",
            "caminho": caminho_texto,
            "detalhe": "arquivo HTML local não existe",
        })
        return
    if not caminho.is_file():
        achados.append({
            "tipo": "html_invalido",
            "caminho": caminho_texto,
            "detalhe": "HTML apontado não é arquivo regular",
        })
        return
    try:
        if caminho.stat().st_size <= 0:
            achados.append({
                "tipo": "html_vazio",
                "caminho": caminho_texto,
                "detalhe": "arquivo HTML vazio",
            })
            return
        texto = caminho.read_text(encoding="utf-8-sig", errors="replace")
    except OSError as exc:
        achados.append({
            "tipo": "html_invalido",
            "caminho": caminho_texto,
            "detalhe": f"falha ao ler HTML: {exc}",
        })
        return

    inspetor = _InspetorHTML()
    try:
        inspetor.feed(texto)
        inspetor.close()
    except Exception as exc:  # HTMLParser pode levantar em entradas patológicas
        achados.append({
            "tipo": "html_invalido",
            "caminho": caminho_texto,
            "detalhe": f"HTML não pôde ser analisado: {exc}",
        })
        return

    if not isinstance(inspetor.lang, str) or not inspetor.lang.strip():
        achados.append({
            "tipo": "html_sem_lang",
            "caminho": caminho_texto,
            "detalhe": "<html> sem atributo 'lang' não vazio",
        })
    if not inspetor.tem_viewport or not inspetor.viewport_conteudo:
        achados.append({
            "tipo": "html_sem_viewport",
            "caminho": caminho_texto,
            "detalhe": "falta <meta name=\"viewport\" content=\"...\">",
        })
    for linha, src in inspetor.imgs_sem_alt:
        achados.append({
            "tipo": "html_img_sem_alt",
            "caminho": caminho_texto,
            "linha": linha,
            "detalhe": f"<img> sem atributo alt (src={src!r})",
        })

    estilos = [
        (bloco, linha_base)
        for css, linha_base in inspetor.style_css
        for bloco in _blocos_css(css)
    ]

    tem_movimento = False
    tem_reduced_motion = any(
        any(re.search(r"(?i)prefers-reduced-motion\s*:\s*reduce", m) for m in bloco.get("medias", []))
        and any(valor.strip() for _, valor, _ in bloco["declaracoes"])
        for bloco, _ in estilos
    )

    def analisar_declaracoes(
        declaracoes: list[tuple[str, str, int]],
        linha_base: int,
        origem: str,
        largura_efetiva: int | None,
    ) -> None:
        nonlocal tem_movimento
        if not declaracoes:
            return
        if _bloco_tem_movimento(declaracoes):
            tem_movimento = True
        evita_x, max_rel = _blocos_evitam_overflow(declaracoes)
        for prop, valor, linha_rel in declaracoes:
            linha_abs = linha_base + linha_rel - 1
            if prop in ("transition", "transition-property") and _transicao_all_ativa(
                prop, valor, declaracoes
            ):
                achados.append({
                    "tipo": "css_transition_all",
                    "caminho": caminho_texto,
                    "linha": linha_abs,
                    "propriedade": prop,
                    "valor": valor,
                    "detalhe": f"{origem}: '{prop}: {valor}' anima todas as propriedades sem intenção",
                })
            if largura_efetiva is not None and prop in ("width", "min-width"):
                # min-width prevalece sobre max-width no CSS; só overflow-x contém.
                evita_largo = evita_x or (max_rel and prop == "width")
                if not evita_largo:
                    largura_px = _valor_px(valor)
                    if largura_px is not None and largura_px > largura_efetiva:
                        achados.append({
                            "tipo": "overflow_horizontal_obvio",
                            "caminho": caminho_texto,
                            "linha": linha_abs,
                            "propriedade": prop,
                            "valor": valor,
                            "detalhe": (
                                f"{origem}: '{prop}: {valor}' excede o viewport declarado "
                                f"de {largura_efetiva} px sem max-width relativo/overflow-x"
                            ),
                        })

    for bloco, linha_base in estilos:
        if bloco["ignorar"] or not bloco["declaracoes"]:
            continue
        medias = bloco.get("medias", [])
        if larguras:
            aplicaveis = [
                w for w in larguras
                if all(_media_aplica_largura(m, w) for m in medias)
            ]
            largura_efetiva = min(aplicaveis) if aplicaveis else None
        else:
            largura_efetiva = None
        analisar_declaracoes(
            bloco["declaracoes"],
            linha_base,
            f"bloco '{bloco['prelude']}'",
            largura_efetiva,
        )
    for estilo, linha_base in inspetor.inline_css:
        analisar_declaracoes(
            _declaracoes_inline(estilo, 1),
            linha_base,
            "style inline",
            min(larguras) if larguras else None,
        )

    if tem_movimento and not tem_reduced_motion:
        achados.append({
            "tipo": "html_sem_prefers_reduced_motion",
            "caminho": caminho_texto,
            "detalhe": (
                "há transição, animação ou scroll suave sem @media "
                "(prefers-reduced-motion: reduce) com regra real"
            ),
        })


def auditar_ui(
    relatorio: dict[str, Any],
    *,
    contraste_min: float = 4.5,
    contraste_grande_min: float = 3.0,
    clone_threshold: float = 0.05,
    base_dir: str | pathlib.Path | None = None,
    html_path: str | pathlib.Path | None = None,
) -> dict[str, Any]:
    """Valida relatório estruturado de auditoria de UI.

    `texto_grande` é booleano (ausente = False); True pressupõe classificação
    verificada na interface: em geral, ao menos 18 pt ou 14 pt em negrito
    (WCAG 2.2, SC 1.4.3). Não representa controles/gráficos não textuais
    (SC 1.4.11) nem infere tamanho, peso, transparência ou cor adjacente.
    A razão numérica no relatório é preservada sem arredondamento; qualquer
    formatação para apresentação é posterior ao veredito.

    Evidências locais opcionais: cada viewport pode trazer `captura` (caminho
    relativo a `base_dir` ou absoluto), `escala`/`dpr` (número positivo; padrão
    aceita 1x exato ou 2x exato em HiDPI) e o relatório pode trazer `html` (ou
    `html_path` no argumento) com um arquivo HTML local; sem esses campos o
    contrato anterior permanece inalterado.
    """
    achados: list[dict[str, Any]] = []
    try:
        safety.safe_json(relatorio, field="ui_audit", check_secrets=True)
    except safety.SafetyError as exc:
        return {
            "escopo": _escopo_ui(),
            "veredito": "RECUSADO",
            "achados": [{"tipo": "relatorio_invalido", "detalhe": str(exc)}],
            "contrastes": [],
            "cobertura": {},
            "not_proven": [],
        }

    if not isinstance(relatorio, dict):
        return {
            "escopo": _escopo_ui(),
            "veredito": "RECUSADO",
            "achados": [{"tipo": "relatorio_invalido", "detalhe": "deve ser objeto"}],
            "contrastes": [],
            "cobertura": {},
            "not_proven": [],
        }

    # 1. not_proven explícito obrigatório
    if "not_proven" not in relatorio or not isinstance(relatorio["not_proven"], list):
        achados.append({"tipo": "falta_not_proven", "detalhe": "campo obrigatório 'not_proven' (lista)"})
        not_proven: list[str] = []
    else:
        not_proven = [x for x in relatorio["not_proven"] if _texto_grafico(x)]
        if len(not_proven) != len(relatorio["not_proven"]):
            achados.append({"tipo": "not_proven_invalido", "detalhe": "itens de 'not_proven' devem ser strings não vazias"})

    # 2. Inventário de controles por viewport/estado
    viewports = relatorio.get("viewports", [])
    cobertura: dict[str, Any] = {}
    base_dir_path = pathlib.Path(base_dir) if base_dir is not None else None
    larguras_viewport: list[int] = []
    if isinstance(viewports, list):
        for item in viewports:
            if isinstance(item, dict):
                largura = _int_positivo(item.get("largura"))
                if largura is not None:
                    larguras_viewport.append(largura)
    if not isinstance(viewports, list) or not viewports:
        achados.append({"tipo": "sem_viewports", "detalhe": "informe ao menos um viewport auditado"})
    else:
        nomes: set[str] = set()
        for idx, vp in enumerate(viewports):
            if not isinstance(vp, dict):
                achados.append({"tipo": "viewport_invalido", "detalhe": "entrada de viewport deve ser objeto"})
                continue
            nome = vp.get("nome")
            chave = _chave(nome)
            if not chave:
                achados.append({"tipo": "viewport_invalido", "indice": idx, "detalhe": "nome de viewport deve ser texto não vazio"})
                continue
            if chave in nomes:
                achados.append({"tipo": "viewport_duplicado", "indice": idx, "viewport": nome, "detalhe": "identidade de viewport já declarada"})
                continue
            nomes.add(chave)
            _checar_captura(vp, nome, base_dir_path, achados)
            invalidos = [campo for campo in ("controles_declarados", "controles_acionados", "estados")
                         if not _lista_ids(vp.get(campo))]
            if invalidos:
                achados.append({"tipo": "inventario_invalido", "viewport": nome, "campos": invalidos,
                                "detalhe": "esperada lista de textos únicos, não vazios e sem espaços nas bordas"})
                continue
            declarados = set(vp["controles_declarados"])
            acionados = set(vp["controles_acionados"])
            estados = vp["estados"]
            faltando = sorted(declarados - acionados)
            extras = sorted(acionados - declarados)
            cobertura[nome] = {
                "declarados": len(declarados),
                "acionados": len(declarados & acionados),
                "faltando": faltando,
                "extras": extras,
                "estados": estados if isinstance(estados, list) else [],
            }
            if not declarados:
                achados.append({"tipo": "viewport_sem_controles", "viewport": nome, "detalhe": "nenhum controle declarado"})
            if faltando:
                achados.append({
                    "tipo": "controle_nao_acionado",
                    "viewport": nome,
                    "faltando": faltando,
                    "detalhe": f"{len(faltando)} controle(s) declarado(s) não acionado(s)",
                })
            if extras:
                achados.append({
                    "tipo": "controle_nao_declarado",
                    "viewport": nome,
                    "extras": extras,
                    "detalhe": f"{len(extras)} controle(s) acionado(s) fora do inventário",
                })
            if not isinstance(estados, list) or not estados:
                achados.append({"tipo": "viewport_sem_estados", "viewport": nome, "detalhe": "nenhum estado registrado"})

    # 3. Contraste WCAG AA real
    pares = relatorio.get("pares_contraste", [])
    contrastes: list[dict[str, Any]] = []
    if not isinstance(pares, list) or not pares:
        achados.append({"tipo": "sem_pares_contraste", "detalhe": "informe pares_contraste para medir WCAG AA"})
    else:
        for par in pares:
            if not isinstance(par, dict):
                achados.append({"tipo": "par_contraste_invalido", "detalhe": "entrada deve ser objeto"})
                continue
            pid = str(par.get("id") or "sem-id")
            grande = par.get("texto_grande", False)
            if not isinstance(grande, bool):
                achados.append({
                    "tipo": "texto_grande_invalido",
                    "id": pid,
                    "detalhe": "campo 'texto_grande' deve ser booleano",
                })
                continue
            minimo = contraste_grande_min if grande else contraste_min
            try:
                # WCAG 2.2: compare a razão sem arredondar ao limiar.
                razao = contraste_wcag(par["fg"], par["bg"])
            except (KeyError, ValueError) as exc:
                achados.append({"tipo": "cor_invalida", "id": pid, "detalhe": str(exc)})
                continue
            aprovado = razao >= minimo
            contrastes.append({"id": pid, "razao": razao, "minimo": minimo, "aprovado": aprovado})
            if not aprovado:
                achados.append({
                    "tipo": "contraste_insuficiente",
                    "id": pid,
                    "razao": razao,
                    "minimo": minimo,
                    "detalhe": f"contraste {razao}:1 abaixo do mínimo {minimo}:1",
                })

    # 4. Alternativas são uma alegação independente de diversidade de PALETA.
    # A mesma identidade visual em direções distintas pertence só a "direcoes".
    # Se ambos os campos forem informados, nenhum anula a validação do outro.
    alternativas = relatorio.get("alternativas", [])
    if isinstance(alternativas, list) and len(alternativas) >= 2:
        for i in range(len(alternativas)):
            for j in range(i + 1, len(alternativas)):
                a = alternativas[i] if isinstance(alternativas[i], dict) else {}
                b = alternativas[j] if isinstance(alternativas[j], dict) else {}
                id_a = str(a.get("id") or f"alt-{i}")
                id_b = str(b.get("id") or f"alt-{j}")
                pal_a = a.get("paleta") if isinstance(a.get("paleta"), dict) else {}
                pal_b = b.get("paleta") if isinstance(b.get("paleta"), dict) else {}
                chaves_comuns = sorted(set(pal_a) & set(pal_b))
                if not chaves_comuns:
                    # Sem nome de cor em comum nada foi comparado; calar pareceria diversidade provada.
                    achados.append({"tipo": "paletas_nao_comparaveis", "alternativas": [id_a, id_b],
                                    "detalhe": f"'{id_a}' e '{id_b}' não têm nome de cor em comum; use os mesmos nomes nas paletas"})
                    continue
                dists: list[float] = []
                for k in chaves_comuns:
                    try:
                        dists.append(distancia_cromatica(pal_a[k], pal_b[k]))
                    except ValueError as exc:
                        achados.append({"tipo": "cor_invalida", "alternativa": f"{id_a}/{id_b}", "detalhe": str(exc)})
                if dists and (max(dists) < clone_threshold):
                    achados.append({
                        "tipo": "clone_cromatico",
                        "alternativas": [id_a, id_b],
                        "distancia_max": round(max(dists), 4),
                        "detalhe": f"'{id_a}' e '{id_b}' têm paletas quase idênticas nas cores comparadas (distância máx {max(dists):.4f} < {clone_threshold})",
                    })

    # Composições e ações não são inferidas das cores; valide a decisão declarada.
    # Duas direções podem e frequentemente devem compartilhar as mesmas cores.
    if "direcoes" in relatorio:
        achados.extend(_checar_direcoes(relatorio["direcoes"]))

    # 5. Evidências locais determinísticas (capturas já checadas no laço acima).
    # HTML/CSS local só é analisado quando referenciado; não há navegador nem DOM renderizado.
    entrada_html_enviada = html_path is not None
    entrada_html: object = html_path
    if not entrada_html_enviada:
        if "html" in relatorio:
            entrada_html_enviada = True
            entrada_html = relatorio["html"]
        elif "html_path" in relatorio:
            entrada_html_enviada = True
            entrada_html = relatorio["html_path"]
    if entrada_html_enviada:
        _checar_html(
            entrada_html,
            base_dir_path,
            sorted(set(larguras_viewport)),
            achados,
        )

    # Só confere a coerência do relato do autor: nunca é aprovação de UI observada.
    veredito = "RECUSADO" if achados else "DECLARADO_CONSISTENTE"
    return {
        "escopo": _escopo_ui(),
        "veredito": veredito,
        "achados": achados,
        "contrastes": contrastes,
        "cobertura": cobertura,
        "not_proven": not_proven,
    }


def _escopo_ui() -> dict[str, str]:
    # Esta função não substitui a inspeção renderizada; mesmo quando valida
    # capturas/HTML locais, o veredito é sobre consistência de relato e
    # evidências estáticas, não sobre pixels, jornada ou aprovação estética.
    return {"objeto": "relatorio_declarado", "execucao_ui": "NAO_MEDIDO",
              "pixels": "NAO_MEDIDO", "aprovacao_estetica": "NAO_MEDIDO"}
