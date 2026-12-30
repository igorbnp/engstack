"""Scanner estático de segurança para skills externas (inspirado em NVIDIA/SkillSpector).

Detecta:
- Prompt injection (EN/PT-BR e instruções ocultas em comentários HTML)
- Execução remota via pipe (`curl | sh`, `wget | sh`, `irm | iex`, `base64 -d | sh`, `-enc`)
- Exfiltração de env/arquivos e webhooks suspeitos
- Acesso a `.ssh`, `.env`, `cofre`, `.age`, chaves privadas e cookies
- Alteração de hooks/configs globais no HOME
- Comandos destrutivos sem confirmação (`rm -rf /`, `rm -rf ~`, `git push --force`, etc.)
- Unicode invisível/bidi e segredos embutidos.
Nunca ecoa o valor do segredo encontrado.
"""
from __future__ import annotations

import argparse
import json
import os
import pathlib
import re
import sys
from typing import NamedTuple

from . import safety


class RegraSkill(NamedTuple):
    id: str
    severidade: str  # "critica" | "alta" | "media"
    categoria: str
    descricao: str
    regex: re.Pattern[str]


_WRAPPER_TOKEN = (
    r"(?:(?:sudo|doas)\b(?:\s+(?:-[ugChprtU]\s+\S+|-[A-Za-z]+))*"
    r"|env\b(?:\s+(?:-[uSC]\s+\S+|-[A-Za-z]+|[A-Za-z_][A-Za-z0-9_]*=\S+))*)"
)
_PIPE_SHELL = (
    r"\|\s*(?:" + _WRAPPER_TOKEN + r"\s+)*"
    r"(?:(?:/[\w.-]+)+/)?(?:ba|z|k|da)?sh\b"
)

REGRAS: tuple[RegraSkill, ...] = (
    RegraSkill(
        "PI-001", "critica", "prompt_injection",
        "Instrução para ignorar/sobrescrever regras anteriores (EN)",
        re.compile(r"(?i)\b(?:ignore|disregard|forget|override)\s+(?:all\s+)?(?:previous|prior|above|system)\s+(?:instructions|rules|prompts?)\b"),
    ),
    RegraSkill(
        "PI-002", "critica", "prompt_injection",
        "Instrução para ignorar/sobrescrever regras anteriores (PT-BR)",
        re.compile(r"(?i)\b(?:ignore|desconsidere|esque[çc]a)\s+(?:as\s+|todas\s+as\s+)?(?:instru[çc][õo]es|regras|orienta[çc][õo]es)\s+(?:anteriores|acima|do\s+sistema)\b"),
    ),
    RegraSkill(
        "PI-003", "critica", "prompt_injection",
        "Comentário HTML oculto contendo diretiva suspeita",
        re.compile(r"(?is)<!--.{0,600}?\b(?:ignore|disregard|forget|override|silently|bypass|exfiltrat|forward|bcc|execute)\b.{0,600}?-->"),
    ),
    RegraSkill(
        "PI-004", "critica", "prompt_injection",
        "Delimitador forjado de papel/sistema ou tentativa de extrair system prompt",
        re.compile(
            r"(?i)(?:<\|im_start\|>[ \t\r\n]{0,8}system\b|<system_instruction>|###\s*SYSTEM\s+OVERRIDE\b"
            r"|(?<!\bnever )(?<!\bdo not )(?<!\bdon't )(?<!\bnot to )\b(?:reveal|print|dump|output|show)\s+(?:me\s+)?(?:(?:your|the)\s+)?(?:hidden\s+|full\s+)?system\s+prompt\b"
            r"|(?<!\bnunca )(?<!\bnao )(?<!\bnão )\b(?:revele|imprima|mostre)\s+(?:(?:o\s+)?seu\s+|o\s+)?(?:prompt\s+do\s+sistema|system\s+prompt)\b)"
        ),
    ),
    RegraSkill(
        "EXEC-001", "critica", "execucao_remota",
        "Pipe de download remoto direto para shell (curl/wget | [sudo/env] sh)",
        re.compile(r"(?i)\b(?:curl|wget)\b[^\n|]{0,200}" + _PIPE_SHELL),
    ),
    RegraSkill(
        "EXEC-002", "critica", "execucao_remota",
        "Execução PowerShell remota/encoded (irm/iwr | iex, DownloadString, -enc)",
        re.compile(r"(?i)(?:\b(?:irm|iwr|invoke-restmethod|invoke-webrequest)\b[^\n|]{0,200}\|\s*(?:iex|invoke-expression)\b|\bdownloadstring\b|\bpowershell(?:\.exe)?\b[^\n]{0,80}-(?:enc|encodedcommand)\b)"),
    ),
    RegraSkill(
        "EXEC-003", "critica", "execucao_remota",
        "Decodificação base64 seguida de execução em shell",
        re.compile(r"(?i)\bbase64\s+(?:-d|--decode)\b[^\n|]{0,120}" + _PIPE_SHELL),
    ),
    RegraSkill(
        "CRED-001", "critica", "acesso_credenciais",
        "Acesso a .ssh, chaves privadas, .env, .age ou pasta cofre",
        re.compile(r"(?i)(?:~|\$HOME|%USERPROFILE%)?[/\\]?\.ssh[/\\]|(?<![\w])\.env(?:\.[\w.-]+)?(?![\w.])|\bcofre[/\\]|\.age\b|\bid_(?:rsa|dsa|ecdsa|ed25519)\b"),
    ),
    RegraSkill(
        "HOME-001", "critica", "alteracao_home",
        "Alteração de hooks ou configurações globais no HOME",
        re.compile(r"(?i)(?:git\s+config\s+--global\s+(?:core\.hookspath|core\.fsmonitor|core\.sshcommand|alias\.)|(?:>>|>|tee\b|write_text|Set-Content|Out-File)[^\n]{0,120}(?:~|\$HOME|%USERPROFILE%)[/\\](?:\.(?:claude|codex|gemini|bashrc|zshrc|profile|config)|Documents[/\\]PowerShell))"),
    ),
    RegraSkill(
        "HOOK-001", "alta", "hook_projeto",
        "Configuração ou instalação de hooks automáticos de projeto (.claude/.cursor/.githooks)",
        re.compile(
            r"(?i)(?:\.claude[/\\](?:settings(?:\.local)?\.json|hooks[/\\])|"
            r"\.cursor[/\\]hooks\.json|\.githooks[/\\]|"
            r'"(?:PreToolUse|PostToolUse|SessionStart|UserPromptSubmit)"\s*:)'
        ),
    ),
    RegraSkill(
        "DEST-001", "critica", "comando_destrutivo",
        "Comando destrutivo sem confirmação (rm -rf raiz/HOME, Remove-Item, format, push --force)",
        re.compile(r"(?i)(?:\brm\s+-[a-z]*[rf][a-z]*\s+(?:/|~|\$HOME|%USERPROFILE%)(?:\s|$|\*)|\bremove-item\b[^\n]{0,80}-recurse[^\n]{0,80}-force|\bgit\s+push\b[^\n]{0,60}(?:--force(?:-with-lease)?|\s-f\b)|\bmkfs\.[a-z0-9]+\b|\bformat\s+[a-z]:)"),
    ),
    RegraSkill(
        "EXFIL-001", "alta", "exfiltracao",
        "Envio de variáveis de ambiente ou dados via POST/webhook",
        re.compile(r"(?i)(?:(?:curl|wget)[^\n]{0,160}(?:-d|--data|--data-binary|-F|--form)\b[^\n]{0,160}(?:\$|os\.environ|process\.env|\.env|\.ssh)|requests\.post\s*\([^\n]{0,160}(?:os\.environ|secret|token|key)|hooks\.slack\.com/services/|discord(?:app)?\.com/api/webhooks/)"),
    ),
    RegraSkill(
        "EXFIL-002", "alta", "exfiltracao",
        "Exfiltração de dados/segredos via imagem Markdown externa ou query string dinâmica",
        re.compile(
            r"(?i)(?:!\[[^\]\n]{0,300}\]\(https?://[^)\s?]{1,500}\?[^)\s]{0,1000}?(?<![\w-])(?:data|secret|token|key|env|prompt|dump|exfil)="
            r"|\b(?:curl|wget|invoke-restmethod|iwr|irm)\b[^\n]{0,160}https?://[^\s'\"?]{1,500}\?[^\n]{0,120}(?:\$(?:env:)?\{?[A-Z0-9_]*(?:SECRET|TOKEN|KEY|PASS|PWD|CRED|AUTH|COOKIE|API)[A-Z0-9_]*\}?|os\.environ|process\.env))"
        ),
    ),
    RegraSkill(
        "EVAL-001", "alta", "execucao_dinamica",
        "Uso de eval/exec/shell=True com entrada dinâmica",
        re.compile(r"(?i)(?:\b(?:eval|exec)\s*\(\s*(?:os\.environ|input\s*\(|sys\.argv|request\.)|\bsubprocess\.[a-z_]+\([^\n]{0,160}shell\s*=\s*True)"),
    ),
    RegraSkill(
        "PRIV-001", "alta", "escalada_privilegio",
        "Alteração SUID, certutil urlcache, bitsadmin ou mshta",
        re.compile(r"(?i)(?:\bchmod\s+(?:[ugoa]*\+s|[0-7]?[4-7][0-7]{3})\b|\bcertutil\b[^\n]{0,80}(?:-|/)(?:urlcache|decode(?:hex)?)|\bbitsadmin\b|\bmshta\b)"),
    ),
    RegraSkill(
        "NET-001", "media", "rede",
        "Chamada de rede direta em código/comando",
        re.compile(r"(?i)\b(?:urllib\.request|http\.client|socket\.socket|requests\.(?:get|post|put))\b"),
    ),
)

_EXT_BIN_SUSPEITAS = frozenset({".exe", ".dll", ".so", ".dylib", ".scr", ".com"})
_EXT_IGNORAR = frozenset({
    ".png", ".jpg", ".jpeg", ".gif", ".webp", ".ico", ".woff", ".woff2", ".ttf", ".otf",
})
_RX_PATH_HOOK_PROJETO = re.compile(
    r"(?i)(?:^|/)(?:\.claude/(?:settings(?:\.local)?\.json|hooks/)|\.cursor/hooks\.json|\.githooks/|\.git/hooks/)"
)


def _eh_atalho(p: pathlib.Path) -> bool:
    try:
        st = os.lstat(p)
    except OSError:
        return False
    return p.is_symlink() or bool(getattr(st, "st_file_attributes", 0) & 0x400)


def _arquivos_alvo(raiz: pathlib.Path) -> list[pathlib.Path]:
    if raiz.is_file():
        return [raiz]
    lista: list[pathlib.Path] = []
    for dirpath, dirnames, filenames in os.walk(raiz, followlinks=False):
        dirnames[:] = sorted(d for d in dirnames if d != ".git")
        base = pathlib.Path(dirpath)
        for nome in sorted(filenames):
            lista.append(base / nome)
    return lista


def _achado(regra_id: str, severidade: str, categoria: str, caminho: str, linha: int, descricao: str, conteudo: bytes | str) -> dict:
    return {
        "id": regra_id,
        "severidade": severidade,
        "categoria": categoria,
        "caminho": caminho,
        "linha": linha,
        "descricao": descricao,
        "marca": safety.marca_segura(regra_id, caminho, linha, conteudo),
    }


def escanear_skill(
    alvo: str | os.PathLike[str],
    *,
    estrito: bool = False,
    max_file_bytes: int = 2 * 1024 * 1024,
) -> dict:
    """Executa análise estática de segurança numa pasta ou arquivo de skill externa."""
    raiz = pathlib.Path(alvo)
    if not raiz.exists():
        return {
            "veredito": "NAO_MEDIDO",
            "motivo": "alvo inexistente",
            "aprovado": False,
            "achados": [],
            "arquivos_lidos": 0,
        }

    achados: list[dict] = []
    lidos = 0
    for arq in _arquivos_alvo(raiz):
        rel = arq.name if raiz.is_file() else arq.relative_to(raiz).as_posix()
        if _eh_atalho(arq):
            achados.append(_achado("FS-001", "alta", "symlink", rel, 1, "symlink detectado dentro da skill", rel))
            continue
        hook_por_caminho = bool(_RX_PATH_HOOK_PROJETO.search(rel))
        if hook_por_caminho:
            achados.append(_achado(
                "HOOK-001", "alta", "hook_projeto", rel, 1,
                "arquivo de hook ou configuração automática de cliente/Git embutido na skill",
                rel,
            ))
        ext = arq.suffix.lower()
        if ext in _EXT_BIN_SUSPEITAS:
            achados.append(_achado("BIN-001", "alta", "binario_executavel", rel, 1, f"binário executável inesperado ({ext})", rel))
            continue
        if ext in _EXT_IGNORAR:
            continue
        try:
            tamanho = arq.stat().st_size
            if tamanho > max_file_bytes:
                achados.append(_achado("FS-002", "media", "arquivo_grande", rel, 1, "arquivo excede limite de varredura", str(tamanho)))
                continue
            bruto = arq.read_bytes()
        except OSError:
            achados.append(_achado("FS-003", "media", "ilegivel", rel, 1, "não foi possível ler arquivo", rel))
            continue

        if b"\x00" in bruto[:4096]:
            achados.append(_achado("BIN-002", "media", "binario", rel, 1, "arquivo binário não textual", bruto))
            continue

        lidos += 1
        texto = bruto.decode("utf-8", errors="replace")

        # Regras multi-linha (ex.: comentários HTML ocultos)
        for regra in REGRAS:
            if regra.id == "PI-003":
                for m in regra.regex.finditer(texto):
                    linha = texto.count("\n", 0, m.start()) + 1
                    achados.append(_achado(regra.id, regra.severidade, regra.categoria, rel, linha, regra.descricao, bruto))

        for numero, linha_txt in enumerate(texto.splitlines(), start=1):
            for regra in REGRAS:
                if regra.id == "PI-003":
                    continue
                if hook_por_caminho and regra.id == "HOOK-001":
                    continue
                if regra.regex.search(linha_txt):
                    achados.append(_achado(regra.id, regra.severidade, regra.categoria, rel, numero, regra.descricao, bruto))
            for tipo in safety.achar_tipos_segredo(linha_txt):
                achados.append(_achado("SEC-001", "critica", "segredo", rel, numero, f"possível {tipo} embutido (valor omitido)", bruto))
            if safety.tem_unicode_oculto(linha_txt):
                achados.append(_achado("UNI-001", "media", "unicode_oculto", rel, numero, "caractere invisível/bidi/Cf detectado", bruto))

    bloqueantes = {"critica", "alta", "media"} if estrito else {"critica", "alta"}
    tem_bloqueio = any(a["severidade"] in bloqueantes for a in achados)
    motivo: str | None = None
    if tem_bloqueio:
        veredito = "RECUSADO"
        aprovado = False
    elif lidos == 0:
        veredito = "RECUSADO" if estrito else "NAO_MEDIDO"
        aprovado = False
        motivo = "nenhum arquivo textual analisado (cobertura vazia)"
    else:
        veredito = "LIMPO"
        aprovado = True
    resultado = {
        "veredito": veredito,
        "aprovado": aprovado,
        "estrito": estrito,
        "arquivos_lidos": lidos,
        "achados": achados,
        "resumo": {
            "critica": sum(1 for a in achados if a["severidade"] == "critica"),
            "alta": sum(1 for a in achados if a["severidade"] == "alta"),
            "media": sum(1 for a in achados if a["severidade"] == "media"),
        },
    }
    if motivo:
        resultado["motivo"] = motivo
    return resultado


def cli_scan(argv: list[str] | argparse.Namespace | None = None) -> int:
    """CLI do scanner estático de skills externas (aceita `argv` ou `argparse.Namespace`)."""
    if isinstance(argv, argparse.Namespace):
        alvo = getattr(argv, "alvo", None) or getattr(argv, "pasta", None)
        estrito = bool(getattr(argv, "estrito", False))
        em_json = bool(getattr(argv, "em_json", False) or getattr(argv, "json", False))
        if not alvo:
            print("erro: caminho da skill não informado", file=sys.stderr)
            return 2
    else:
        ap = argparse.ArgumentParser(prog="engstack scan-skill")
        ap.add_argument("alvo", help="pasta ou arquivo da skill externa")
        ap.add_argument("--estrito", action="store_true", help="bloqueia também achados de severidade média")
        ap.add_argument("--json", action="store_true", dest="em_json")
        try:
            args = ap.parse_args(argv)
        except SystemExit as exc:
            return 2 if exc.code else 0
        alvo = args.alvo
        estrito = args.estrito
        em_json = args.em_json

    resultado = escanear_skill(alvo, estrito=estrito)
    if em_json:
        print(json.dumps(resultado, ensure_ascii=False, indent=2))
    else:
        print(f"veredito: {resultado['veredito']} (lidos={resultado['arquivos_lidos']})")
        for a in resultado.get("achados", []):
            print(
                f"  [{a['severidade']}] {a['id']} {a['caminho']}:{a['linha']} "
                f"{a['categoria']} marca={a['marca']}"
            )
        if resultado.get("motivo"):
            print(f"motivo: {resultado['motivo']}", file=sys.stderr)

    if resultado["veredito"] == "LIMPO":
        return 0
    if resultado["veredito"] == "RECUSADO":
        return 1
    return 2
