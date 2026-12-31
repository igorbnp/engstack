"""Validacao de contraste WCAG e exportacao deterministica de tokens (CSS, JSON e QML).

Apenas biblioteca padrao Python 3.11+, sem rede, saida LF sem BOM.

Entrada: um CSS com variaveis `--cor-*` em `#rrggbb` no `:root` (tema claro) e o
tema escuro em `:root[data-tema="escuro"]` ou em
`@media (prefers-color-scheme: dark)`. Com os dois, precisam ser iguais.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

COR = re.compile(r"^--cor-")
HEX = re.compile(r"#[0-9a-fA-F]{6}\Z")
PARES_PADRAO: tuple[tuple[str, str, float], ...] = (
    ("--cor-texto", "--cor-fundo", 4.5),
    ("--cor-texto", "--cor-superficie", 4.5),
    ("--cor-texto-suave", "--cor-fundo", 4.5),
    ("--cor-texto-suave", "--cor-superficie", 4.5),
    ("--cor-destaque", "--cor-fundo", 4.5),
    ("--cor-destaque-texto", "--cor-destaque", 4.5),
    ("--cor-destaque", "--cor-superficie", 4.5),
    ("--cor-borda", "--cor-fundo", 3.0),
    ("--cor-borda", "--cor-superficie", 3.0),
)
NOMES_SAIDA = ("tokens.css", "tokens.json", "ThemeTokens.qml")
_REGRA = re.compile(r"([^{}]+)\{([^{}]*)\}")
_DECL = re.compile(r"(--[\w-]+)\s*:\s*([^;]+)(?:;|$)")


_ESCURO = ':root[data-tema="escuro"]'
_AUTOMATICO = ':root:not([data-tema="claro"])'


def _separar_media(css: str) -> tuple[str, str]:
    """``(regras soltas, regras dentro de prefers-color-scheme: dark)``.

    Outras ``@media`` ficam de fora: um ``:root`` de tela estreita nao e tema.
    """
    soltas: list[str] = []
    escuras: list[str] = []
    pos = 0
    while (ini := css.find("@media", pos)) >= 0:
        soltas.append(css[pos:ini])
        abre = css.find("{", ini)
        if abre < 0:
            raise ValueError("tokens CSS: @media sem bloco")
        nivel, fim = 1, abre + 1
        while fim < len(css) and nivel:
            nivel += {"{": 1, "}": -1}.get(css[fim], 0)
            fim += 1
        if nivel:
            raise ValueError("tokens CSS: chave de @media nao fechada")
        if re.search(r"prefers-color-scheme\s*:\s*dark", css[ini:abre]):
            escuras.append(css[abre + 1 : fim - 1])
        pos = fim
    soltas.append(css[pos:])
    return "".join(soltas), "".join(escuras)


def _declaracoes(css: str, seletores: tuple[str, ...]) -> dict[str, dict[str, str]]:
    """Declaracoes por seletor exato; a ultima vence."""
    out: dict[str, dict[str, str]] = {}
    for m in _REGRA.finditer(css):
        for seletor in (s.strip().replace("'", '"') for s in m.group(1).split(",")):
            if seletor in seletores:
                out.setdefault(seletor, {}).update((n, v.strip()) for n, v in _DECL.findall(m.group(2) + ";"))
    return out


def parse_temas_css(css_texto: str) -> tuple[dict[str, str], dict[str, str]]:
    """Le temas claro e escuro de uma string CSS."""
    limpo = re.sub(r"/\*.*?\*/", "", css_texto.lstrip("\ufeff").replace("\r\n", "\n"), flags=re.S)
    soltas, media = _separar_media(limpo)
    blocos = _declaracoes(soltas, (":root", _ESCURO, _AUTOMATICO))
    claro = dict(blocos.get(":root", {}))
    if not claro:
        raise ValueError("tokens CSS: bloco :root ausente ou vazio")
    # O seletor automatico solto e aceito por compatibilidade com arquivos antigos.
    automaticos = {**blocos.get(_AUTOMATICO, {})}
    for bloco in _declaracoes(media, (":root", _AUTOMATICO)).values():
        automaticos.update(bloco)
    explicito = blocos.get(_ESCURO)
    if explicito is None and not automaticos:
        raise ValueError(
            "tokens CSS: tema escuro ausente; use :root[data-tema=\"escuro\"] ou @media (prefers-color-scheme: dark)"
        )
    if explicito is not None and automaticos and {**claro, **explicito} != {**claro, **automaticos}:
        raise ValueError("tokens CSS: tema escuro divergente do @media prefers-color-scheme")
    return claro, {**claro, **(explicito if explicito is not None else automaticos)}


def temas(raiz: Path) -> tuple[dict[str, str], dict[str, str]]:
    return parse_temas_css((raiz / "tokens" / "base.css").read_text(encoding="utf-8-sig"))


def luminancia(cor: str) -> float:
    """Luminancia relativa WCAG 2.x para cor #rgb ou #rrggbb."""
    h = cor.lstrip("#")
    if len(h) == 3:
        h = "".join(c * 2 for c in h)
    if not re.fullmatch(r"[0-9a-fA-F]{6}", h):
        raise ValueError(f"cor hexadecimal invalida: '{cor}'")
    canais: list[float] = []
    for i in (0, 2, 4):
        c = int(h[i : i + 2], 16) / 255.0
        canais.append(c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4)
    return 0.2126 * canais[0] + 0.7152 * canais[1] + 0.0722 * canais[2]


def contraste(a: str, b: str) -> float:
    x, y = sorted((luminancia(a), luminancia(b)), reverse=True)
    return (x + 0.05) / (y + 0.05)


def conferir(
    claro: dict[str, str],
    escuro: dict[str, str],
    pares: tuple[tuple[str, str, float], ...] = PARES_PADRAO,
) -> dict[str, dict[str, float]]:
    relatorio: dict[str, dict[str, float]] = {}
    for nome, tema in (("claro", claro), ("escuro", escuro)):
        resultados: dict[str, float] = {}
        for frente, fundo, minimo in pares:
            if not HEX.fullmatch(tema.get(frente, "")) or not HEX.fullmatch(tema.get(fundo, "")):
                raise ValueError(f"tokens {nome}: {frente}/{fundo} nao e #rrggbb")
            razao = contraste(tema[frente], tema[fundo])
            if razao < minimo:
                raise ValueError(
                    f"tokens {nome}: {frente} sobre {fundo} = {razao:.2f}:1 (minimo {minimo})"
                )
            resultados[f"{frente}/{fundo}"] = round(razao, 2)
        relatorio[nome] = resultados
    return relatorio


def exportar_css(claro: dict[str, str], escuro: dict[str, str]) -> str:
    linhas = ["/* Gerado por ferramentas/criacao/tokens.py. Nao editar a mao. */", "", ":root {", "  color-scheme: light;"]
    linhas += [f"  {k}: {v};" for k, v in claro.items()]
    mudancas = ["color-scheme: dark;"] + [f"{k}: {v};" for k, v in escuro.items() if v != claro.get(k)]
    linhas += ["}", "", f"{_ESCURO} {{", *(f"  {m}" for m in mudancas), "}"]
    # Sem isto, quem usa o sistema no escuro via o tema claro ate escolher.
    linhas += ["", "@media (prefers-color-scheme: dark) {", f"  {_AUTOMATICO} {{", *(f"    {m}" for m in mudancas), "  }", "}", ""]
    return "\n".join(linhas)


def exportar_json(claro: dict[str, str], escuro: dict[str, str], pares: dict[str, dict[str, float]]) -> str:
    dados = {
        "gerado_por": "ferramentas/criacao/tokens.py",
        "contraste": pares,
        "temas": {"claro": claro, "escuro": escuro},
    }
    return json.dumps(dados, ensure_ascii=False, indent=2, sort_keys=True) + "\n"


def _camel(nome: str) -> str:
    partes = nome.lstrip("-").split("-")
    return partes[0] + "".join(p[:1].upper() + p[1:] for p in partes[1:])


def exportar_qml(
    claro: dict[str, str],
    escuro: dict[str, str],
    pares: dict[str, dict[str, float]],
    *,
    rotulo: str = "engstack",
) -> str:
    linhas = [
        "pragma Singleton",
        "import QtQuick 2.15",
        "",
        "// Gerado por ferramentas/criacao/tokens.py. Nao editar a mao.",
        "QtObject {",
        f'    readonly property string labelText: "{rotulo}"',
        "    readonly property int formatoTexto: Text.PlainText",
        "",
    ]
    for nome, tema in (("Claro", claro), ("Escuro", escuro)):
        resumo = ", ".join(f"{k} {v}:1" for k, v in pares[nome.lower()].items())
        linhas.append(f"    // {nome}: contraste WCAG ({resumo})")
        for chave, valor in tema.items():
            if COR.match(chave):
                linhas.append(f'    readonly property color {_camel(chave)}{nome}: "{valor}"')
        linhas.append("")
    return "\n".join(linhas[:-1] + ["}", ""])


def gerar_de_css(
    css_texto: str,
    *,
    pares: tuple[tuple[str, str, float], ...] = PARES_PADRAO,
    rotulo: str = "engstack",
) -> dict[str, str]:
    claro, escuro = parse_temas_css(css_texto)
    relatorio = conferir(claro, escuro, pares=pares)
    return {
        "tokens.css": exportar_css(claro, escuro),
        "tokens.json": exportar_json(claro, escuro, relatorio),
        "ThemeTokens.qml": exportar_qml(claro, escuro, relatorio, rotulo=rotulo),
    }


def gerar(raiz: Path, *, rotulo: str = "engstack") -> dict[str, str]:
    return gerar_de_css((raiz / "tokens" / "base.css").read_text(encoding="utf-8-sig"), rotulo=rotulo)


def escrever(destino: Path, artefatos: dict[str, str]) -> None:
    destino.mkdir(parents=True, exist_ok=True)
    for nome, conteudo in artefatos.items():
        with (destino / nome).open("w", encoding="utf-8", newline="\n") as f:
            f.write(conteudo)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--raiz", type=Path, default=Path.cwd(), help="pasta que contem tokens/base.css (padrao: atual)")
    ap.add_argument("--css", type=Path, default=None, help="arquivo CSS de entrada, em vez de <raiz>/tokens/base.css")
    ap.add_argument("--saida", type=Path, default=None, help="pasta de saida (padrao: <raiz>/dist)")
    ap.add_argument("--check", action="store_true", help="so confere se a saida esta em dia")
    a = ap.parse_args(argv)
    destino = a.saida or (a.raiz / "dist")
    try:
        artefatos = gerar_de_css(a.css.read_text(encoding="utf-8-sig")) if a.css else gerar(a.raiz)
    except FileNotFoundError as exc:
        print(f"FALHA: nao achei {exc.filename}. Informe --css <arquivo> (formato em --help).", file=sys.stderr)
        return 1
    except (OSError, ValueError) as exc:
        print(f"FALHA: {exc}", file=sys.stderr)
        return 1
    if a.check:
        erros = []
        for nome in NOMES_SAIDA:
            alvo = destino / nome
            if not alvo.is_file():
                erros.append(f"falta {alvo}")
            elif alvo.read_bytes() != artefatos[nome].encode("utf-8"):
                erros.append(f"desatualizado: {alvo}")
        if erros:
            for erro in erros:
                print(f"FALHA: {erro}", file=sys.stderr)
            return 1
        print("ok: " + ", ".join(NOMES_SAIDA) + " em dia (contraste WCAG aprovado)")
        return 0
    escrever(destino, artefatos)
    print("gerado em " + str(destino) + ": " + ", ".join(NOMES_SAIDA))
    return 0


if __name__ == "__main__":
    sys.exit(main())
