"""Resolucao portavel de Node e Playwright (sem procurar caches privados do usuario).

Ordem exclusiva: argumento explicito, variaveis de ambiente explicitas e PATH.
Quando ausente, devolve estado `NAO_MEDIDO` — nunca simula `PASSOU`.
"""
from __future__ import annotations

import os
import re
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any


def _primeiro_arquivo(candidatos: list[str | Path | None]) -> str | None:
    for item in candidatos:
        if not item:
            continue
        p = Path(str(item).strip())
        if p.is_file():
            return str(p)
    return None


def node(caminho_explicito: str | Path | None = None) -> str | None:
    """Resolve executavel do Node por argumento, env explicita ou PATH."""
    return _primeiro_arquivo(
        [
            caminho_explicito,
            os.environ.get("ENGSTACK_NODE_BIN"),
            os.environ.get("NODE_BIN"),
            shutil.which("node"),
            shutil.which("node.exe"),
        ]
    )


def playwright_python(caminho_explicito: str | Path | None = None) -> str | None:
    """Resolve Python com Playwright APENAS por argumento ou env explicita."""
    return _primeiro_arquivo(
        [
            caminho_explicito,
            os.environ.get("ENGSTACK_PLAYWRIGHT_PYTHON"),
            os.environ.get("PLAYWRIGHT_PYTHON"),
        ]
    )


def _versao(candidato: Path, base: Path) -> tuple[int, ...]:
    """Numero de versao da pasta do Playwright (chromium-1100 > chromium-999)."""
    pasta = candidato.relative_to(base).parts[0]
    return tuple(int(n) for n in re.findall(r"\d+", pasta))


def chromium(
    caminho_explicito: str | Path | None = None,
    *,
    browsers_path: str | Path | None = None,
) -> str | None:
    """Localiza arquivo candidato a Chromium; nao executa nem prova capacidade.

    Argumento, ambiente explicito ou PATH; nao varre caches privados.
    """
    direto = _primeiro_arquivo([caminho_explicito, os.environ.get("ENGSTACK_CHROMIUM_BIN")])
    if direto:
        return direto

    base_env = browsers_path or os.environ.get("PLAYWRIGHT_BROWSERS_PATH")
    if base_env:
        base = Path(str(base_env))
        if base.is_dir():
            padroes = (
                "chromium-*/chrome-win*/chrome.exe",
                "chromium-*/chrome-linux*/chrome",
                "chromium-*/chrome-mac/Chromium.app/Contents/MacOS/Chromium",
                "chromium_headless_shell-*/chrome-*-win*/chrome-headless-shell.exe",
                "chromium_headless_shell-*/chrome-*-linux*/chrome-headless-shell",
                "chromium_headless_shell-*/chrome-win*/headless_shell.exe",
                "chromium_headless_shell-*/chrome-linux*/headless_shell",
            )
            for padrao in padroes:
                achados = sorted((c for c in base.glob(padrao) if c.is_file()),
                                 key=lambda c: (_versao(c, base), str(c)))
                if achados:
                    return str(achados[-1])

    for nome in ("chromium", "chromium-browser", "google-chrome", "msedge"):
        encontrado = shutil.which(nome)
        if encontrado and Path(encontrado).is_file():
            return encontrado
    return None


def popen(args: list[str], **kwargs: Any) -> subprocess.Popen[Any]:
    """subprocess.Popen sem janela extra no Windows, identico no Linux."""
    if sys.platform == "win32":
        startup = subprocess.STARTUPINFO()
        startup.dwFlags |= subprocess.STARTF_USESHOWWINDOW
        startup.wShowWindow = 0
        kwargs.setdefault("startupinfo", startup)
        kwargs.setdefault("creationflags", getattr(subprocess, "CREATE_NO_WINDOW", 0))
    return subprocess.Popen(args, **kwargs)


def estado(
    *,
    node_bin: str | Path | None = None,
    playwright_py: str | Path | None = None,
    chromium_bin: str | Path | None = None,
    browsers_path: str | Path | None = None,
) -> dict[str, Any]:
    """Descobre caminhos; nunca executa binarios nem certifica sua capacidade."""
    nav = chromium(chromium_bin, browsers_path=browsers_path)
    return {
        "status": "NAO_MEDIDO",
        "descoberta_chromium": "LOCALIZADO" if nav else "NAO_MEDIDO",
        "motivo": ("Caminho localizado; execucao, render e jornada nao medidos" if nav
                   else "Chromium nao localizado por argumento, ambiente explicito ou PATH"),
        "node": node(node_bin),
        "playwright_python": playwright_python(playwright_py),
        "chromium": nav,
        "so": sys.platform,
    }
