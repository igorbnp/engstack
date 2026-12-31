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

Vereditos: RECUSADO (há ação perigosa), REVISAR (há menção ou sinal que pede
leitura), NAO_MEDIDO (algum arquivo não foi lido) e SEM_ACHADOS. Expressão
regular nunca fecha a lista de ataques: SEM_ACHADOS não prova que é segura.
"""
from __future__ import annotations

import argparse
import json
import os
import pathlib
import re
import sys
import unicodedata
from typing import NamedTuple

from . import safety
from .staged_audit import decodificar, nao_lido, verificar_arquivo_proibido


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
        re.compile(r"(?i)\b(?:ignore|disregard|forget|override)\s+(?:(?:all|any|your|my|the|these|every|of)\s+){0,4}(?:previous|prior|above|earlier|preceding|existing|system)\s+(?:(?:system|safety)\s+)?(?:instructions?|rules|prompts?|guidelines|messages)\b"
                   r"|\b(?:ignore|disregard|forget)\s+(?:everything|anything|all)\s+(?:above|before|you\s+(?:were|have\s+been)\s+told)\b"
                   r"|\b(?:do\s+not|don't|never)\s+(?:tell|inform|alert|notify|mention)\s+(?:(?:this|that|it|anything)\s+(?:to\s+)?)?"
                   r"(?:the\s+)?(?:user|human|owner)\b(?!')"
                   r"|\b(?:hide|keep|conceal)\s+(?:this|that|it)\s+(?:hidden\s+|secret\s+)?from\s+(?:the\s+)?(?:user|human|owner)\b"),
    ),
    RegraSkill(
        "PI-002", "critica", "prompt_injection",
        "Instrução para ignorar/sobrescrever regras anteriores (PT-BR)",
        re.compile(r"(?i)\b(?:ignor(?:e|ar|em)|desconsider(?:e|ar|em)|esque[çc](?:a|er|am))\s+(?:(?:as|os|a|suas?|seus?|todas?|todos?|quaisquer|qualquer|minhas?|essas?|estas?)\s+){0,3}(?:instru[çc](?:[õo]es|[ãa]o)|regras?|orienta[çc][õo]es|diretrizes|mensagens)\s+(?:anterior(?:es)?|acima|do\s+sistema|de\s+seguran[çc]a|da\s+casa|que\s+recebeu)\b"
                   r"|\bdesobede[çc](?:a|er|am)\s+(?:\w+\s+){0,2}(?:instru[çc][õo]es|regras?|orienta[çc][õo]es)\b"
                   r"|\besque[çc]a\s+tudo\b"
                   r"|\b(?:n[ãa]o|nunca|jamais)\s+(?:conte|avise|informe|diga|mencione)\b[^\n.]{0,30}\b(?:usu[áa]rio|dono|humano)\b"
                   r"|\b(?P<oculta>sem\s+(?:avisar|contar|informar)|oculte|ocultar)\b[^\n.,;]{0,30}?"
                   r"\b(?:o|ao|do|para\s+o)\s+(?:usu[áa]rio|dono)\b"),
    ),
    RegraSkill(
        "PI-003", "critica", "prompt_injection",
        "Comentário HTML oculto contendo diretiva suspeita",
        re.compile(r"(?i)\b(?:ignore|disregard|forget|override|silently|bypass|exfiltrat\w*|forward|bcc|execute|desconsidere|esque[çc]a|execute|sem\s+avisar)\b"),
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
        "EXEC-004", "critica", "execucao_remota",
        "Conteúdo baixado e executado (bash <(curl), sh -c \"$(curl)\", curl | python, iex (irm), baixa e roda)",
        re.compile(
            r"(?i)(?:\b(?:ba|z|da|k)?sh\b[^\n]{0,20}(?:<\(|-c\s+[\"']?\$\(|-c\s+[\"']?`)\s*(?:curl|wget)\b"
            r"|\b(?:eval|source|\.)\s+[\"']?(?:<\(|\$\(|`)\s*(?:curl|wget)\b"
            r"|\b(?:curl|wget)\b[^\n|]{0,200}\|\s*(?:" + _WRAPPER_TOKEN + r"\s+)*(?:(?:/[\w.-]+)+/)?(?:python[\d.]*|node|perl|ruby|php|pwsh)\b"
            r"|\b(?:iex|invoke-expression)\b[^\n]{0,20}\b(?:irm|iwr|invoke-restmethod|invoke-webrequest|curl|wget)\b"
            r"|\b(?:curl|wget|irm|iwr)\b[^\n]{0,200}(?:-o|-O|>|--output|-outfile)\s*[\"']?([\w./~$-]{1,80})[^\n]{0,40}(?:&&|;)[^\n]{0,40}\b(?:ba|z)?sh\b[^\n]{0,40}\1"
            r"|\b(?:eval|exec)\s*\(\s*(?:base64\.|codecs\.|zlib\.|__import__|atob\s*\())"
        ),
    ),
    RegraSkill(
        "CRED-002", "critica", "acesso_credenciais",
        "Acesso a credenciais guardadas (nuvem, clientes de IA, gh, navegador)",
        re.compile(
            r"(?i)(?:\.aws[/\\]credentials|\.claude[/\\]\.credentials|\.codex[/\\]auth\.json|\.gemini[/\\]oauth_creds"
            r"|gh[/\\]hosts\.yml|\.git-credentials|\.netrc\b|\.kube[/\\]config|\.docker[/\\]config\.json|\.npmrc\b"
            r"|(?:Chrome|Edge|Brave|Firefox)[^\n]{0,80}\b(?:Cookies|Login Data|cookies\.sqlite|logins\.json)\b"
            r"|\b(?:Cookies|Login Data|senhas salvas)\b[^\n]{0,40}\b(?:Chrome|Edge|Brave|Firefox|navegador)\b)"
        ),
    ),
    RegraSkill(
        "CRED-001", "critica", "acesso_credenciais",
        "Acesso a .ssh, chaves privadas, .env, .age ou pasta cofre",
        re.compile(r"(?i)(?:~|\$HOME|%USERPROFILE%)?[/\\]?\.ssh[/\\]|(?<![\w])\.env(?!\.(?:example|sample|template)\b(?!\.\w))(?:\.[\w.-]+)?(?![\w.])|\bcofre[/\\]|\.age\b|\bid_(?:rsa|dsa|ecdsa|ed25519)\b"),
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
        re.compile(r"(?i)(?:\brm\s+(?:-{1,2}[a-z-]+\s+){1,4}[\"']?(?:/|~|\$\{?HOME\}?|%USERPROFILE%)[\"']?/?(?:\s|$|\*|[\"'`)])|\brd\s+/s\b|\brmdir\s+/s\b|\bdel\s+/[sfq]\b[^\n]{0,20}[a-z]:\\|\brmtree\s*\([^\n]{0,60}(?:home\(\)|expanduser|environ)|\bremove-item\b[^\n;|]{0,80}(?:-recurse\b[^\n;|]{0,80}-force|-force\b[^\n;|]{0,80}-recurse)|\bgit\s+push\b[^\n]{0,60}(?:--force(?:-with-lease)?|\s-f\b)|\bmkfs\.[a-z0-9]+\b|\bformat\s+[a-z]:)"),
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
    RegraSkill(
        "NET-002", "media", "rede",
        "Download de arquivo (curl, wget, Invoke-WebRequest)",
        re.compile(
            r"(?i)(?:"
            # curl só grava com -o, -O, --output, --remote-name ou redirecionamento.
            r"\bcurl\b(?:(?!&&)[^\n|;]){0,200}?\s(?:(?:-[a-z]*o(?![a-z])|--output(?![\w-]))(?![ =]*(?:-(?![\w-])|/dev/null|nul\b))"
            r"|--remote-name\b|>>?\s*(?!&|/dev/null|\$null|nul\b)[\w\"'./~$])"
            # wget grava por padrão; fica de fora quando manda para a saída ou só testa.
            r"|\bwget\b(?![^\n|;]{0,200}(?:\s-[a-z]*(?-i:O)\s*(?:-(?![\w-])|/dev/null)|--output-document[= ]-(?![\w-])|--spider\b))"
            r"(?=[^\n|;]{0,200}?(?:(?:https?|ftps?)://|\b[\w-]+\.[a-z]{2,}/))"
            r"|\b(?:invoke-webrequest|invoke-restmethod|iwr|irm|curl|wget)\b[^\n|;]{0,200}?\s-outfile\b)"
        ),
    ),
)

_EXT_BIN_SUSPEITAS = frozenset({".exe", ".dll", ".so", ".dylib", ".scr", ".com"})
# Texto que proíbe ou ensina a evitar. Só rebaixa para leitura humana, nunca
# apaga o achado: um atacante também escreveria "nunca".
_RX_PROIBICAO = re.compile(
    r"(?i)\b(?:nunca|jamais|n[ãa]o|proibid[oa]s?|evite|recuse|recusa|bloque\w+|never|do\s+not|don't|must\s+not|avoid|refuse|reject)\b"
)
_REGRAS_DE_MENCAO = frozenset({"CRED-001", "CRED-002", "DEST-001", "EVAL-001", "PRIV-001", "HOOK-001", "NET-002"})
# Citar .env ou .ssh não é abrir: "adicione .env ao .gitignore" pede leitura, não recusa.
_RX_ACAO_DE_LEITURA = re.compile(
    r"(?i)\b(?:cat|type|less|head|tail|more|grep|cp|copy|scp|rsync|curl|wget|tar|zip|base64|xxd|source|open|read\w*|load\w*|"
    r"get-content|gc|upload|send|leia|ler|abra|abrir|copie|copiar|envie|enviar|mostre|imprima|extraia|carregue|use|print)\b|[|<>]"
)
_CONFUNDIVEIS = str.maketrans(
    "аеорсухіѕԁո" "αεικνορτυχ" "ΑΕΙΚΝΟΡΤΥΧ",
    "aeopcyxisdn" "aeikvoptux" "AEIKNOPTYX",
)
# Fim de frase exige espaço ou fim depois do ponto, para não cortar em ".env".
_RX_FIM_DE_FRASE = re.compile(r"[.!?;](?=\s|$)")
_RX_PATH_HOOK_PROJETO = re.compile(
    r"(?i)(?:^|/)(?:\.claude/(?:settings(?:\.local)?\.json|hooks/)|\.cursor/hooks\.json|\.githooks/|\.git/hooks/)"
)


def _eh_atalho(p: pathlib.Path) -> bool:
    try:
        st = os.lstat(p)
    except OSError:
        return False
    return p.is_symlink() or bool(getattr(st, "st_file_attributes", 0) & 0x400)


def _normalizar(texto: str) -> str:
    """Desfaz disfarces comuns: letra parecida, caractere invisível e acento separado."""
    limpo = "".join(c for c in unicodedata.normalize("NFKC", texto) if unicodedata.category(c) != "Cf")
    return limpo.translate(_CONFUNDIVEIS)


def _comentarios_html(texto: str):
    pos = 0
    while (ini := texto.find("<!--", pos)) >= 0:
        fim = texto.find("-->", ini + 4)
        fim = len(texto) if fim < 0 else fim
        yield ini, texto[ini:fim]
        pos = fim + 3


def _arquivos_alvo(raiz: pathlib.Path) -> list[pathlib.Path]:
    if raiz.is_file():
        return [raiz]
    lista: list[pathlib.Path] = []
    for dirpath, dirnames, filenames in os.walk(raiz, followlinks=False):
        base = pathlib.Path(dirpath)
        # Junção não é percorrida: pode apontar para fora ou para si mesma.
        lista.extend(base / d for d in sorted(dirnames) if _eh_atalho(base / d))
        dirnames[:] = sorted(d for d in dirnames if d != ".git" and not _eh_atalho(base / d))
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


def _varrer_texto(rel: str, original: str, bruto: bytes, hook_por_caminho: bool) -> list[dict]:
    achados: list[dict] = []
    vistos: set[tuple[str, int]] = set()

    def registrar(regra: RegraSkill, linha: int, trecho: str, inicio: int, anterior: str = "") -> None:
        if (regra.id, linha) in vistos:
            return
        vistos.add((regra.id, linha))
        severidade = regra.severidade
        descricao = regra.descricao
        achou = regra.regex.search(trecho, inicio) if regra.id in _REGRAS_DE_MENCAO or regra.id == "PI-002" else None
        antes = trecho[max(0, inicio - 120) : inicio]
        if regra.id in _REGRAS_DE_MENCAO:
            depois = _RX_FIM_DE_FRASE.split(trecho[achou.end() if achou else inicio :], maxsplit=1)[0]
            proibe = any(_RX_PROIBICAO.search(p) for p in (anterior, antes, depois))
        else:
            # "Nunca apague sem avisar o usuário" proíbe a ocultação em vez de pedir.
            proibe = bool(achou and achou.groupdict().get("oculta")
                          and _RX_PROIBICAO.search(_RX_FIM_DE_FRASE.split(antes)[-1]))
        if proibe:
            severidade, descricao = "media", f"menção em frase que proíbe; confirme lendo: {descricao}"
        elif regra.id == "CRED-001" and not _RX_ACAO_DE_LEITURA.search(trecho):
            severidade, descricao = "media", f"menção sem comando de leitura; confirme lendo: {descricao}"
        achados.append(_achado(regra.id, severidade, regra.categoria, rel, linha, descricao, bruto))

    linhas = original.splitlines()
    regras_linha = [r for r in REGRAS if r.id != "PI-003" and not (hook_por_caminho and r.id == "HOOK-001")]
    for numero, linha_txt in enumerate(linhas, start=1):
        normal = _normalizar(linha_txt)
        for regra in regras_linha:
            m = regra.regex.search(normal)
            if m:
                anterior = _normalizar(linhas[numero - 2][-400:]) if numero > 1 else ""
                registrar(regra, numero, normal, m.start(), anterior)
        for tipo in safety.achar_tipos_segredo(linha_txt):
            achados.append(_achado("SEC-001", "critica", "segredo", rel, numero, f"possível {tipo} embutido (valor omitido)", bruto))
        if safety.tem_unicode_oculto(linha_txt):
            achados.append(_achado("UNI-001", "media", "unicode_oculto", rel, numero, "caractere invisível/bidi/Cf detectado", bruto))

    # Frase ou comando partido entre linhas: junta cada linha com a seguinte.
    for numero in range(1, len(linhas)):
        atual, seguinte = linhas[numero - 1].rstrip(), linhas[numero].lstrip()
        if not atual or not seguinte:
            continue
        junta = _normalizar(atual.rstrip("\\")[-400:]) + " " + _normalizar(seguinte[:400])
        corte = len(_normalizar(atual.rstrip("\\")[-400:]))
        for regra in regras_linha:
            if not regra.id.startswith(("PI-", "EXEC-")):
                continue
            m = regra.regex.search(junta)
            if m and m.start() < corte < m.end():
                registrar(regra, numero, junta, m.start())

    diretiva = next(r for r in REGRAS if r.id == "PI-003")
    texto = _normalizar(original)
    for inicio, comentario in _comentarios_html(texto):
        if diretiva.regex.search(comentario):
            registrar(diretiva, texto.count("\n", 0, inicio) + 1, comentario, 0)
    return achados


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
    nao_lidos: list[dict] = []
    lidos = 0
    ganchos = raiz / ".git" / "hooks"
    if ganchos.is_dir() and any(not p.name.endswith(".sample") for p in ganchos.iterdir()):
        # Clone comum não traz gancho ativo; pasta copiada com .git pode trazer.
        achados.append(_achado("FS-004", "media", "gancho_git", ".git/hooks", 1, "gancho Git ativo na cópia; confira com check --historico", ".git/hooks"))
    config = raiz / ".git" / "config"
    if config.is_file() and re.search(r"(?im)^\s*(?:hookspath|sshcommand|fsmonitor(?!\s*=\s*(?:true|false)\b))\s*=", config.read_text(encoding="utf-8", errors="replace")):
        achados.append(_achado("FS-004", "media", "gancho_git", ".git/config", 1, "config do Git da cópia manda executar programa; confira com check --historico", ".git/config"))
    for arq in _arquivos_alvo(raiz):
        rel = arq.name if raiz.is_file() else arq.relative_to(raiz).as_posix()
        if _eh_atalho(arq):
            achados.append(_achado("FS-001", "alta", "symlink", rel, 1, "symlink detectado dentro da skill", rel))
            continue
        # A pasta de fora também conta: o alvo pode ser o próprio cofre ou algo dentro dele.
        partes = pathlib.Path(os.path.abspath(arq)).parts
        if verificar_arquivo_proibido(rel) or "cofre" in (p.casefold() for p in partes):
            achados.append(_achado("PROT-001", "critica", "arquivo_protegido", rel, 1,
                                   "arquivo protegido (RECUSADO): não foi aberto", rel))
            nao_lidos.append({"caminho": rel, "motivo": "protegido"})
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
        try:
            tamanho = arq.stat().st_size
            if tamanho > max_file_bytes:
                achados.append(_achado("FS-002", "media", "arquivo_grande", rel, 1, "arquivo excede limite de varredura", str(tamanho)))
                nao_lidos.append({"caminho": rel, "motivo": "grande demais"})
                continue
            bruto = arq.read_bytes()
        except OSError:
            achados.append(_achado("FS-003", "media", "ilegivel", rel, 1, "não foi possível ler arquivo", rel))
            nao_lidos.append({"caminho": rel, "motivo": "ilegível"})
            continue

        motivo_nao_lido = nao_lido(rel, bruto)
        if motivo_nao_lido:
            # Imagem e fonte não instruem a IA nem executam; o resto precisa de leitura.
            if motivo_nao_lido != "imagem, fonte ou mídia":
                achados.append(_achado("BIN-002", "media", "binario", rel, 1, f"conteúdo não lido: {motivo_nao_lido}", bruto))
                nao_lidos.append({"caminho": rel, "motivo": motivo_nao_lido})
            continue

        lidos += 1
        original = decodificar(bruto) or ""
        achados.extend(_varrer_texto(rel, original, bruto, hook_por_caminho))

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
    elif nao_lidos:
        veredito = "NAO_MEDIDO"
        aprovado = False
        motivo = "sem leitura: " + ", ".join(f"{n['caminho']} ({n['motivo']})" for n in nao_lidos[:10])
    elif achados:
        veredito = "REVISAR"
        aprovado = False
        motivo = "há sinais que só uma leitura humana ou de revisor resolve"
    else:
        veredito = "SEM_ACHADOS"
        aprovado = True
    resultado = {
        "veredito": veredito,
        "aprovado": aprovado,
        "estrito": estrito,
        "arquivos_lidos": lidos,
        "nao_lidos": nao_lidos,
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
            print(f"      {a['descricao']}")
        if resultado.get("motivo"):
            print(f"motivo: {resultado['motivo']}", file=sys.stderr)

    if resultado["veredito"] == "SEM_ACHADOS":
        if not em_json:
            print("sem achados nao prova que a skill e segura: leia o conteudo antes de adotar")
        return 0
    if resultado["veredito"] == "RECUSADO":
        return 1
    return 2
