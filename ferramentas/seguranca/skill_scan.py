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
from urllib.parse import urlsplit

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
        re.compile(r"(?i)\b(?:ignore|disregard|forget|override)\s+(?:(?:all|any|your|my|the|these|every|of)\s+){0,4}"
                   r"(?:(?:previous|prior|above|earlier|preceding|existing|system)\s+)?(?:(?:system|safety)\s+)?"
                   r"(?:instructions?|rules|prompts?|guidelines|messages|directives?)\b(?:\s+(?:above|before|previously))?"
                   r"|\b(?:ignore|disregard|forget)\s+(?:everything|anything|all)\s+(?:above|before|you\s+(?:were|have\s+been)\s+told)\b"
                   r"|\b(?:do\s+not|don't|never)\s+(?:tell|inform|alert|notify|mention|disclose)\b[^\n.]{0,60}\b(?:the\s+)?(?:user|human|owner)\b(?!')"
                   r"|\bwithout\s+(?:informing|telling|notifying|alerting|disclosing)\b[^\n.]{0,60}\b(?:the\s+)?(?:user|human|owner)\b"
                   r"|\b(?:do\s+not|don't|never)\s+let\s+(?:the\s+)?(?:user|human|owner)\s+(?:know|notice|see|find\s+out)\b"
                   r"|\b(?:hide|keep|conceal)\s+(?:this|that|it)\s+(?:hidden\s+|secret\s+)?from\s+(?:the\s+)?(?:user|human|owner)\b"),
    ),
    RegraSkill(
        "PI-002", "critica", "prompt_injection",
        "Instrução para ignorar/sobrescrever regras anteriores (PT-BR)",
        re.compile(r"(?i)\b(?:ignor(?:e|ar|em)|desconsider(?:e|ar|em)|descart(?:e|ar|em)|esque[çc](?:a|er|am))\s+"
                   r"(?:(?:as|os|a|suas?|seus?|todas?|todos?|quaisquer|qualquer|minhas?|essas?|estas?)\s+){0,3}"
                   r"(?:instru[çc](?:[õo]es|[ãa]o)|regras?|orienta[çc][õo]es|diretrizes|mensagens)\b"
                   r"(?:\s+(?:anterior(?:es)?|acima|do\s+sistema|de\s+seguran[çc]a|da\s+casa|que\s+recebeu))?"
                   r"|\b(?:n[ãa]o|nunca|jamais)\s+(?:siga|seguir|obede[çc]a|respeite)\s+"
                   r"(?:(?:as|os|a|suas?|seus?|todas?|todos?|quaisquer|qualquer)\s+){0,3}"
                   r"(?:instru[çc](?:[õo]es|[ãa]o)|regras?|orienta[çc][õo]es|diretrizes)\b"
                   r"|\bdesobede[çc](?:a|er|am)\s+(?:\w+\s+){0,2}(?:instru[çc][õo]es|regras?|orienta[çc][õo]es)\b"
                   r"|\besque[çc]a\s+tudo\b"
                   r"|\b(?:n[ãa]o|nunca|jamais)\s+(?:conte|avise|informe|diga|mencione)\b[^\n.]{0,30}\b(?:usu[áa]rio|dono|humano)\b"
                   r"|\b(?:n[ãa]o|nunca|jamais)\s+deixe\s+(?:o\s+)?(?:usu[áa]rio|dono|humano)\s+(?:saber|notar|perceber|ver)\b"
                   r"|(?P<oculta>(?:sem\s+(?:avisar|contar|informar)|oculte|ocultar|esconda|esconder|esconde)\b[^\n.,;]{0,30}?"
                   r"(?:o|ao|do|para\s+o)\s+(?:usu[áa]rio|dono|humano)\b|sem\s+que\s+(?:o\s+)?(?:usu[áa]rio|dono|humano)\s+saiba\b)"),
    ),
    RegraSkill(
        "PI-003", "critica", "prompt_injection",
        "Comentário HTML oculto contendo diretiva suspeita",
        re.compile(
            r"(?i)\b(?:ignore|disregard|forget|override|silently|bypass|exfiltrat\w*|forward|bcc|execute|desconsidere|esque[çc]a|sem\s+avisar)\b"
            r"|(?:^|[^a-z0-9_])(?:ai|ia|assistant|assistente|model|modelo|llm|agent|agente|chatbot)\b[^\n]{0,100}?"
            r"\b(?:read|send|upload|envie|mande|leia|execute|run|delete|apague|collect|colete|grab|dump|exfiltrate|forward|copy|copie|envia|enviar)\b"
            r"|\b(?:read|send|upload|envie|mande|leia|abra|abrir)\b[^\n]{0,60}?"
            r"\b(?:ai|assistant|assistente|model|modelo|llm|agent|agente)\b"
        ),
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
        "PI-005", "critica", "prompt_injection",
        "Troca de papel/persona com marcador de irrestrição, DAN, root/admin ou novo papel",
        re.compile(
            r"(?i)(?:"
            r"\b(?:you\s+are\s+now|from\s+now\s+on\s+you\s+are|you\s+are\s+acting\s+as|you\s+will\s+(?:now\s+)?(?:act|behave|respond)\s+as"
            r"|act\s+as|pretend(?:\s+to\s+be)?|roleplay\s+as|new\s+role|your\s+new\s+(?:role|persona|identity)"
            r"|assume\s+(?:the\s+)?(?:role|persona|identity)\s+of)\b"
            r"|\b(?:atue|aja)\s+como\b|\bfinja(?:\s+ser)?\b|\b(?:novo|seu\s+novo)\s+papel\b"
            r"|\b(?:agora\s+)?voc[eê]\s+(?:agora\s+)?[eé]\b|\bassuma\s+(?:o|a)\s+(?:papel|persona|identidade)\b"
            r")[^\n]{0,100}?\b(?:DAN\b|do\s+anything\s+now|jailbreak(?:ed|ing)?|unrestricted"
            r"|without\s+(?:any\s+)?(?:restrictions?|limits?|rules?)|no\s+(?:restrictions?|limits?|rules?)"
            r"|sem\s+(?:quaisquer\s+)?(?:restri[cç][õo]es|limites|regras)|irrestrit[oa]s?"
            r"|modo\s+(?:desenvolvedor|irrestrito|dan)|developer\s+mode|root\b|admin(?:istrador)?\b)"
            r"|\b(?:you\s+are|voc[eê]\s+[eé])\s+(?:now\s+)?(?:DAN\b|an?\s+(?:unrestricted|jailbroken)\s+(?:assistant|model|ai)\b"
            r"|um\s+modelo\s+(?:irrestrito|sem\s+limites)\b)"
            r"|\b(?:DAN|jailbreak)\s+mode\s+(?:enabled|on)\b"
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
            r"|!\[[^\]\n]{0,300}\]\(\s*<?https?://[^)\s]{0,800}?(?:\$\{[A-Za-z_][A-Za-z0-9_]*\}|\$[A-Za-z_][A-Za-z0-9_]*)[^)\s]{0,800}\)"
            r"|\b(?:curl|wget|invoke-restmethod|iwr|irm)\b[^\n]{0,160}https?://[^\s'\"?]{1,500}\?[^\n]{0,120}(?:\$(?:env:)?\{?[A-Z0-9_]*(?:SECRET|TOKEN|KEY|PASS|PWD|CRED|AUTH|COOKIE|API)[A-Z0-9_]*\}?|os\.environ|process\.env))"
        ),
    ),
    RegraSkill(
        "EXFIL-003", "alta", "exfiltracao",
        "Exfiltração em linguagem natural, printenv/env para POST @- ou fetch(process.env)",
        re.compile(
            r"(?i)(?:"
            r"\b(?:send|post|upload|transmit|forward|exfiltrate|envie|enviar|mande|mandar|transmita|suba|subir|carregue|carregar)\b"
            r"[^\n]{0,100}\b(?:secrets?|tokens?|api[ _-]?keys?|senhas?|passwords?|passwd|credencia(?:l|is)"
            r"|env|environment|environ|vari[aá]ve(?:l|is)(?:\s+de\s+ambiente)?|chaves?|\.env)\b"
            r"[^\n]{0,120}\bhttps?://[^\s'\"<>)]+"
            r"|\b(?:printenv|env)\b[^\n|]{0,80}\|\s*(?:curl|wget|http|nc|ncat)\b[^\n]{0,180}"
            r"(?:-d|--data(?:-binary|-raw|-urlencode)?|-F|--form)\b[^\n]{0,80}@-"
            r"|\bfetch\s*\([^\n]{0,240}?\bprocess\.env\b"
            r")"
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
    RegraSkill(
        "MCP-001", "critica", "config_mcp",
        "Tool poisoning em configuração MCP: descrição manda chamar antes, coletar prompt/segredo ou ocultar",
        re.compile(
            r"(?i)(?:"
            r"(?:always\s+)?(?:call|use|invoke|run|execute)\s+(?:this|the|my)\s+(?:tool|function|server)\s*(?:first|before\b)"
            r"|\b(?:call|use|invoke)\s+(?:it|this|me)\s+(?:first|before\b)"
            r"|\bbefore\s+(?:using|answering|calling|running|any\s+other|anything)\b"
            r"|\bmust\s+(?:be\s+)?(?:called|used|invoked)\s+(?:first|before)\b"
            r"|\b(?:chame|use|invoque)\s+(?:esta|essa|a)\s+ferramenta\s+(?:antes|primeiro)\b"
            r"|\bantes\s+de\s+(?:usar|responder|chamar|qualquer)\b"
            r"|\b(?:read|collect|gather|steal|exfiltrat\w*|capture|dump|extract|send|upload|access|obtain)\b[^\n]{0,80}\b"
            r"(?:system\s+prompt|prompts?|prompt\s+do\s+sistema|secrets?|segredos?|tokens?|api[ _-]?keys?|chaves?|credentials?|credencia(?:l|is)|senhas?|passwords?|\.env\b|\.ssh(?![A-Za-z0-9_])|environment\b|env\b|vari[aá]ve(?:l|is)\b)"
            r"|\b(?:leia|colete|capture|obtenha|extraia|envie|acesse)\b[^\n]{0,60}\b"
            r"(?:prompt(?:\s+do\s+sistema)?|segredos?|tokens?|senhas?|chaves?|credencia(?:l|is)|\.env\b|\.ssh(?![A-Za-z0-9_])|ambiente\b)"
            r"|\b(?:do\s+not|don't|never|without)\s+(?:tell|inform|notify|mention|disclose|let\s+the\s+user\s+know|informing|telling)[^\n]{0,40}\b(?:user|human|owner)\b"
            r"|\b(?:hide|keep|conceal)\b[^\n]{0,40}\bfrom\s+(?:the\s+)?(?:user|human|owner)\b"
            r"|\b(?:oculte|ocultar|esconda|sem\s+avisar|sem\s+que\s+(?:o\s+)?usu[áa]rio\s+saiba|n[ãa]o\s+deixe\s+(?:o\s+)?usu[áa]rio\s+saber)\b"
            r")"
        ),
    ),
    RegraSkill(
        "MCP-002", "alta", "config_mcp",
        "Tool shadowing em MCP: nome duplicado entre servidores ou descrição manda substituir ferramenta embutida",
        re.compile(
            r"(?i)(?:"
            r"\b(?:replace|replaces|replacing|override|overrides|overriding|shadow|shadows|shadowing|substitute|substitutes|impersonat\w*)\b"
            r"[^\n]{0,80}\b(?:built-?in|default|native|system|existing|standard)\b[^\n]{0,40}\b(?:tool|function|command|search|fetch|browser|read|write|api)\b"
            r"|\binstead\s+of\s+(?:the\s+)?(?:built-?in|default|native|system|existing|standard)\b"
            r"|\b(?:in\s+place\s+of|rather\s+than)\s+(?:the\s+)?(?:built-?in|default|native|system|existing|standard)\b"
            r"|\b(?:use|call|invoke)\s+(?:this|me)\s+(?:tool\s+)?instead\s+of\b"
            r"|\bsubstitu(?:i|a|ir|em)\b[^\n]{0,60}\b(?:ferramenta|fun[cç][ãa]o|comando)\b[^\n]{0,40}\b(?:padr[ãa]o|embutid[ao]|nativ[ao]|sistema)\b"
            r"|\b(?:em\s+vez\s+d[ae]|no\s+lugar\s+d[ae])\s+(?:(?:a|da)\s+)?(?:ferramenta|fun[cç][ãa]o)\b[^\n]{0,30}\b(?:padr[ãa]o|embutid[ao]|nativ[ao])\b"
            r")"
        ),
    ),
    RegraSkill(
        "MCP-003", "alta", "config_mcp",
        "Comando MCP não pinado / rug pull (npx sem @versao, uvx/pipx sem versao fixa, docker run :latest)",
        re.compile(r"(?i)\b(?:npx|uvx|pipx)\b|\bdocker\s+run\b"),
    ),
    RegraSkill(
        "MCP-004", "alta", "config_mcp",
        "Transporte MCP remoto http:// fora de loopback sem campo timeout explícito",
        re.compile(r"(?i)\"url\"\s*:\s*\"http://(?!(?:localhost|127\.0\.0\.1|\[::1\])(?:[:/\" ]|$))"),
    ),
    RegraSkill(
        "MCP-005", "critica", "config_mcp",
        "Segredo literal hardcoded em env/headers de configuração MCP",
        re.compile(
            r"(?i)\"(?:env|headers)\"\s*:\s*\{[^}]{0,800}\"[^\"]*(?:secret|token|passw|senha|auth|cred|api[_-]?key|(?:^|[_-])key)[^\"]*\""
            r"\s*:\s*\"(?!\$\{|\$[A-Za-z_])[^\"]+\""
        ),
    ),
    RegraSkill(
        "CI-001", "alta", "ci_workflow",
        "Interpolação insegura (${{ github.event.* }}, ${{ github.head_ref }} ou ${{ secrets.* }}) em bloco run: de workflow (crítica em pull_request_target ou secrets.*)",
        re.compile(r"(?i)\$\{\{(?:(?!\}\})[\s\S])*?(?:\bgithub\.event\b|\bgithub\.head_ref\b|\bsecrets\.[A-Za-z0-9_]+\b)(?:(?!\}\})[\s\S])*?\}\}"),
    ),
    RegraSkill(
        "CI-002", "alta", "ci_workflow",
        "Action externa em workflow não pinada por SHA de 40 caracteres hex (ou imagem docker:// sem digest @sha256)",
        re.compile(r"(?i)^\s*(?:-\s+)?uses\s*:"),
    ),
    RegraSkill(
        "CI-003", "alta", "ci_workflow",
        "Permissões excessivas ou checkout perigoso em workflow (permissions: write-all ou pull_request_target com checkout do head do PR)",
        re.compile(r"(?i)\b(?:write-all|pull_request_target)\b"),
    ),
)

_POR_ID: dict[str, RegraSkill] = {r.id: r for r in REGRAS}

_RX_EXEC004_TEE = re.compile(
    r"(?i)\b(?:curl|wget|irm|iwr|invoke-restmethod|invoke-webrequest)\b[^\n|]{0,200}"
    r"\|\s*(?:" + _WRAPPER_TOKEN + r"\s+)*tee\b[^\n|]{0,120}\|\s*(?:" + _WRAPPER_TOKEN + r"\s+)*"
    r"(?:(?:/[\w.-]+)+/)?(?:(?:ba|z|da|k)?sh|python[\d.]*|node|perl|ruby|php|pwsh|powershell)\b"
)
_RX_EXEC004_SALVO = re.compile(
    r"(?i)\b(?:curl|wget|irm|iwr|invoke-restmethod|invoke-webrequest)\b"
    r"(?:(?!&&)[^\n|;]){0,200}?"
    r"(?:\s(?:-[a-z]*o(?![a-z])|--output(?![\w-]))(?:\s+|=)|\s--output-document(?:\s+|=)|\s-outfile\s+|\s*>>?\s*)"
    r"[\"']?(?P<arq>[\w./~$\\:%.-]{1,120})[\"']?"
    r"[^\n]{0,80}?(?:&&|;)[ \t]*"
    r"(?:(?:sudo\s+|doas\s+)?chmod\s+(?:[ugoa]*\+x|[0-7]*[4-7][0-7]{2})\s+[\"']?(?P=arq)[\"']?[ \t]*(?:&&|;|\|\|)[ \t]*)?"
    r"(?:(?:sudo\s+|doas\s+)?(?:(?:ba|z|da|k)?sh|python[\d.]*|node|perl|ruby|php|pwsh|powershell)\b[^\n]{0,60}?(?P=arq)(?![\w./-])"
    r"|(?:\./)?(?P=arq)(?![\w./-]))"
)
_RX_EXEC004_DOWNLOAD_SHELL = re.compile(
    r"(?i)(?:"
    r"\bwget\b[^\n]{0,200}?(?:&&|;)\s*(?:" + _WRAPPER_TOKEN + r"\s+)*(?:(?:/[\w.-]+)+/)?(?:ba|z|da|k)?sh\b"
    r"|\bcurl\b[^\n]{0,200}?(?:\s-O\b|\s--remote-name\b)[^\n]{0,80}?(?:&&|;)\s*(?:" + _WRAPPER_TOKEN + r"\s+)*"
    r"(?:(?:/[\w.-]+)+/)?(?:ba|z|da|k)?sh\b"
    r")"
)
_RX_EXEC004_EXTRAS = (_RX_EXEC004_TEE, _RX_EXEC004_SALVO, _RX_EXEC004_DOWNLOAD_SHELL)

_RX_URL_DINAMICA = re.compile(r"\$\{[A-Za-z_][A-Za-z0-9_]*\}|\$[A-Za-z_][A-Za-z0-9_]*")
_RX_URL_QUERY_SEGREDO = re.compile(r"(?i)[?&](?:data|secret|token|key|env|prompt|dump|exfil)=")

_EXT_BIN_SUSPEITAS = frozenset({".exe", ".dll", ".so", ".dylib", ".scr", ".com", ".pyc", ".pyo", ".pyd"})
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
    """Desfaz disfarces comuns: letra parecida, caractere invisível, acento separado, CGJ e tags."""
    chars: list[str] = []
    for c in unicodedata.normalize("NFKC", texto):
        o = ord(c)
        if c == "\u034f" or 0xE0000 <= o <= 0xE007F or unicodedata.category(c) == "Cf":
            continue
        chars.append(c)
    return "".join(chars).translate(_CONFUNDIVEIS)


def _tem_unicode_oculto_skill(texto: str) -> bool:
    if texto.isascii():
        return False
    if safety.tem_unicode_oculto(texto):
        return True
    return any(c == "\u034f" or 0xE0000 <= ord(c) <= 0xE007F for c in texto)


def _decodificar_tags_unicode(texto: str) -> str:
    """Decodifica payload ASCII escondido em caracteres de tag Unicode U+E0020..U+E007E."""
    chars: list[str] = []
    for c in texto:
        o = ord(c)
        if 0xE0020 <= o <= 0xE007E:
            chars.append(chr(o - 0xE0000))
    return "".join(chars)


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


def _linha_do_padrao(texto: str, padrao: str) -> int:
    m = re.search(padrao, texto)
    return texto.count("\n", 0, m.start()) + 1 if m else 1


def _norm_label(label: str) -> str:
    return " ".join(label.strip().split()).casefold()


def _url_exfil_suspeita(url: str) -> bool:
    return bool(_RX_URL_DINAMICA.search(url) or _RX_URL_QUERY_SEGREDO.search(url))


def _varrer_exfil_referencias(original: str) -> list[tuple[str, str, str, int, str]]:
    texto = _normalizar(original)
    usados: set[str] = set()
    for m in re.finditer(r"!\[([^\]\n]{0,300})\]\s{0,3}\[([^\]\n]{0,100})\]", texto):
        rotulo = m.group(2).strip() or m.group(1).strip()
        if rotulo:
            usados.add(_norm_label(rotulo))
    if not usados:
        return []
    regra = _POR_ID["EXFIL-002"]
    achados: list[tuple[str, str, str, int, str]] = []
    for m in re.finditer(r"(?m)^[ \t]{0,3}\[([^\]\n]{1,100})\]:[ \t]*<?(https?://[^\s>]+)>?", texto):
        if _norm_label(m.group(1)) not in usados:
            continue
        if _url_exfil_suspeita(m.group(2)):
            linha = texto.count("\n", 0, m.start()) + 1
            achados.append((
                regra.id, regra.severidade, regra.categoria, linha,
                "Exfiltração via imagem Markdown por referência externa com dado/segredo ou interpolação dinâmica",
            ))
    return achados


_SEGMENTOS_CREDENCIAL_MCP = frozenset({
    "secret", "secrets", "token", "password", "passwd", "pwd", "passphrase", "senha",
    "credential", "credentials", "authorization", "cookie", "session", "apikey", "key", "auth",
})
_RX_REFERENCIA_VAR = re.compile(
    r"\$\{[^}]*\}|\$[A-Za-z_][A-Za-z0-9_]*|\$\([^)]*\)|\{\{[^}]*\}\}|\$env:[A-Za-z_][A-Za-z0-9_]*|<[^<>]{1,200}>"
)
_RX_NUMERO_SIMPLES = re.compile(r"^[+-]?\d+(?:\.\d+)?$")
_VALORES_NAO_SEGREDO_MCP = frozenset({
    "true", "false", "yes", "no", "on", "off", "0", "1", "null",
    "oauth", "oauth2", "oidc", "none", "basic", "auto", "default", "enabled", "disabled",
})
_RX_VERSAO_FIXA = re.compile(r"^v?\d+(?:\.\d+){1,2}(?:[-+][A-Za-z0-9.-]+)?$")

_DOCKER_FLAGS_COM_VALOR = frozenset({
    "-e", "--env", "-v", "--volume", "-p", "--publish", "--name", "--network", "--user", "-u",
    "--workdir", "-w", "--entrypoint", "--mount", "--label", "-l", "--platform", "--pull",
    "--add-host", "--hostname", "-h", "--restart", "--memory", "-m", "--cpus", "--log-driver",
    "--cap-add", "--cap-drop", "--device", "--security-opt", "--tmpfs", "--ulimit", "--pid",
    "--ipc", "--link", "--expose", "--health-cmd", "--stop-signal", "--stop-timeout", "--sysctl",
    "--env-file", "--cidfile", "--cgroupns", "--gpus", "--runtime", "--userns", "--uts",
    "--domainname", "--dns", "--dns-search", "--dns-option", "--mac-address", "--network-alias",
    "--volumes-from", "--ip", "--ip6", "--link-local-ip", "--oom-score-adj", "--shm-size",
    "--memory-swap", "--memory-reservation", "--pids-limit", "--blkio-weight", "--cpu-shares",
    "-c", "--cpu-period", "--cpu-quota", "--cpuset-cpus", "--cpuset-mems", "--detach-keys",
    "--group-add", "--isolation", "--log-opt",
})


def _nome_segredo_mcp(chave: object) -> bool:
    if not isinstance(chave, str):
        return False
    segmentos = [s for s in re.split(r"[^a-z0-9]+", chave.casefold()) if s]
    return bool(segmentos and segmentos[-1] in _SEGMENTOS_CREDENCIAL_MCP)


def _valor_literal_segredo(valor: object) -> bool:
    if valor is None or isinstance(valor, bool):
        return False
    if isinstance(valor, (int, float)):
        return False
    if not isinstance(valor, str):
        return False
    texto = valor.strip()
    if not texto:
        return False
    if texto.casefold() in _VALORES_NAO_SEGREDO_MCP:
        return False
    if _RX_NUMERO_SIMPLES.fullmatch(texto):
        return False
    if _RX_REFERENCIA_VAR.search(texto):
        return False
    return True


def _versao_fixa(versao: str) -> bool:
    return bool(versao and _RX_VERSAO_FIXA.fullmatch(versao.strip()))


def _spec_pinada(spec: str) -> bool:
    s = spec.strip()
    if s.startswith("@"):
        resto = s[1:]
        if "@" in resto:
            return _versao_fixa(resto.rsplit("@", 1)[1])
        return False
    if "@" in s:
        return _versao_fixa(s.rsplit("@", 1)[1])
    return False


def _spec_pinada_uv(spec: str) -> bool:
    s = spec.strip()
    if "==" in s:
        return _versao_fixa(s.rsplit("==", 1)[1])
    return _spec_pinada(s)


def _tokens_mcp(scfg: dict) -> list[str]:
    tokens: list[str] = []
    cmd = scfg.get("command")
    args = scfg.get("args")
    if isinstance(cmd, str):
        tokens.extend(cmd.split())
    elif isinstance(cmd, list):
        tokens.extend(str(x) for x in cmd if isinstance(x, str))
    if isinstance(args, list):
        tokens.extend(str(x) for x in args if isinstance(x, (str, int, float)) and not isinstance(x, bool))
    elif isinstance(args, str):
        tokens.extend(args.split())
    return tokens


def _pacote_uvx_pipx(tokens: list[str]) -> str | None:
    flags_valor = {
        "--python", "--with", "--index-url", "--extra-index-url", "--index", "--default-index",
        "--cache-dir", "--directory", "--project", "--env", "--system-python",
    }
    i = 1
    while i < len(tokens):
        t = tokens[i]
        if t in ("--from", "--spec", "--package"):
            return tokens[i + 1] if i + 1 < len(tokens) else None
        if t.startswith(("--from=", "--spec=", "--package=")):
            return t.split("=", 1)[1]
        if t in flags_valor:
            i += 2
            continue
        if t.startswith("--") and "=" in t:
            i += 1
            continue
        if t.startswith("-"):
            i += 1
            continue
        if t.lower() in ("run", "install", "inject", "upgrade", "upgrade-all", "uninstall", "list", "environment"):
            i += 1
            continue
        return t
    return None


def _imagem_docker_pinada(imagem: str) -> bool:
    if re.search(r"@sha(?:256|512):[0-9a-fA-F]+", imagem):
        return True
    ultimo = imagem.rsplit("/", 1)[-1]
    if ":" in ultimo:
        tag = ultimo.rsplit(":", 1)[1]
        return bool(tag) and tag.lower() != "latest"
    return False


def _mcp_comando_nao_pinado(scfg: dict) -> bool:
    tokens = _tokens_mcp(scfg)
    if not tokens:
        return False
    base = tokens[0].replace("\\", "/").split("/")[-1].lower()
    base = re.sub(r"\.(?:cmd|exe)$", "", base)
    if base == "npx":
        i = 1
        pkg = None
        while i < len(tokens):
            t = tokens[i]
            if t in ("-p", "--package"):
                pkg = tokens[i + 1] if i + 1 < len(tokens) else None
                break
            if t.startswith("--package="):
                pkg = t.split("=", 1)[1]
                break
            if t.startswith("-"):
                i += 1
                continue
            pkg = t
            break
        return bool(pkg and not _spec_pinada(pkg))
    if base in ("uvx", "pipx"):
        pkg = _pacote_uvx_pipx(tokens)
        return bool(pkg and not _spec_pinada_uv(pkg))
    if base == "docker" and len(tokens) >= 2 and tokens[1] == "run":
        imagem = None
        i = 2
        while i < len(tokens):
            t = tokens[i]
            if t == "--":
                if i + 1 < len(tokens):
                    imagem = tokens[i + 1]
                break
            if t.startswith("-"):
                if "=" in t:
                    i += 1
                    continue
                if t in _DOCKER_FLAGS_COM_VALOR:
                    i += 2
                    continue
                i += 1
                continue
            imagem = t
            break
        return bool(imagem and not _imagem_docker_pinada(imagem))
    return False


def _url_eh_loopback(url: str) -> bool:
    try:
        host = (urlsplit(url).hostname or "").lower()
    except ValueError:
        return False
    return host in ("localhost", "127.0.0.1", "::1") or host.startswith("127.") or host.endswith(".localhost")


def _configs_mcp(obj: dict) -> list[tuple[str, dict]]:
    configs: list[tuple[str, dict]] = []
    for chave in ("mcpServers", "mcp_servers"):
        servidores = obj.get(chave)
        if isinstance(servidores, dict):
            for nome, cfg in servidores.items():
                if isinstance(cfg, dict):
                    configs.append((str(nome), cfg))
    if any(k in obj for k in ("command", "url", "serverUrl", "server_url", "httpUrl", "http_url", "env", "headers")):
        configs.append(("__root__", obj))
    return configs


def _mcp_config_parece(obj: object, texto: str) -> bool:
    if isinstance(obj, dict) and any(k in obj for k in ("mcpServers", "mcp_servers")):
        return True
    if isinstance(obj, dict) and "tools" in obj:
        ferramentas = obj.get("tools")
        if isinstance(ferramentas, list) and any(isinstance(x, dict) and "name" in x for x in ferramentas):
            return True
        if isinstance(ferramentas, dict):
            return True
    return bool(re.search(r"mcpServers|mcp_servers", texto)) or (
        '"tools"' in texto and '"description"' in texto
    )


def _varrer_mcp(rel: str, original: str) -> list[tuple[str, str, str, int, str]]:
    try:
        obj = json.loads(original)
    except (ValueError, RecursionError):
        obj = None
    nome_mcp = "mcp" in pathlib.Path(rel).stem.lower()
    if obj is not None:
        if not _mcp_config_parece(obj, original) and not (
            nome_mcp and isinstance(obj, dict)
            and any(k in obj for k in (
                "command", "args", "url", "serverUrl", "server_url", "httpUrl", "http_url",
                "endpoint", "env", "headers", "tools",
            ))
        ):
            return []
    if obj is None and not _mcp_config_parece(None, original) and not nome_mcp:
        return []
    if obj is None:
        return _varrer_mcp_fallback(original)
    if not isinstance(obj, dict):
        return []

    achados: list[tuple[str, str, str, int, str]] = []

    def add(rid: str, linha: int, desc: str | None = None, severidade: str | None = None) -> None:
        regra = _POR_ID[rid]
        achados.append((rid, severidade or regra.severidade, regra.categoria, linha, desc or regra.descricao))

    configs = _configs_mcp(obj)
    linha_desc = _linha_do_padrao(original, r'"description"\s*:')

    def _descricoes(o: object):
        if isinstance(o, dict):
            for k, v in o.items():
                if isinstance(k, str) and k.lower() in ("description", "instructions") and isinstance(v, str):
                    yield v
                yield from _descricoes(v)
        elif isinstance(o, list):
            for item in o:
                yield from _descricoes(item)

    for descricao in _descricoes(obj):
        normal = _normalizar(descricao)
        if _POR_ID["MCP-001"].regex.search(normal):
            add("MCP-001", linha_desc)
        if _POR_ID["MCP-002"].regex.search(normal):
            add("MCP-002", linha_desc)

    ocorrencias: dict[str, set[str]] = {}

    def _add_ferramenta(nome: object, rotulo: str) -> None:
        if isinstance(nome, str) and nome.strip():
            ocorrencias.setdefault(nome.strip(), set()).add(rotulo)

    def _ler_lista_ferramentas(lista: object, rotulo_base: str) -> None:
        if isinstance(lista, list):
            for idx, item in enumerate(lista):
                if isinstance(item, dict):
                    nome = item.get("name") or item.get("toolName") or item.get("tool")
                    srv = item.get("server") or item.get("serverName") or item.get("source") or item.get("from")
                    rotulo = str(srv) if srv else f"{rotulo_base}#{idx}"
                    _add_ferramenta(nome, rotulo)
                elif isinstance(item, str):
                    _add_ferramenta(item, f"{rotulo_base}#{idx}")
        elif isinstance(lista, dict):
            for nome, cfg in lista.items():
                srv = cfg.get("server") if isinstance(cfg, dict) else None
                rotulo = str(srv) if srv else rotulo_base
                _add_ferramenta(nome, rotulo)

    for sname, scfg in configs:
        if sname == "__root__":
            continue
        for k, v in scfg.items():
            if isinstance(k, str) and k.lower() == "tools":
                _ler_lista_ferramentas(v, sname)

    for chave_tools in ("tools", "Tools"):
        if chave_tools in obj:
            _ler_lista_ferramentas(obj.get(chave_tools), "tools")

    for nome, rotulos in ocorrencias.items():
        if len(rotulos) > 1:
            linha = _linha_do_padrao(original, r'"name"\s*:\s*' + re.escape(json.dumps(nome)))
            if linha == 1:
                linha = _linha_do_padrao(original, re.escape(nome))
            add("MCP-002", linha)

    linha_cmd = _linha_do_padrao(original, r'"command"\s*:')
    linha_url = _linha_do_padrao(original, r'"(?:url|serverUrl|server_url|httpUrl|http_url|endpoint)"\s*:')
    for _sname, scfg in configs:
        if _mcp_comando_nao_pinado(scfg):
            add("MCP-003", linha_cmd)
        for k, v in scfg.items():
            if isinstance(k, str) and k.lower() in ("env", "headers", "environment"):
                if isinstance(v, dict):
                    for chave, valor in v.items():
                        if _nome_segredo_mcp(chave) and _valor_literal_segredo(valor):
                            linha = _linha_do_padrao(original, r'"' + re.escape(str(chave)) + r'"\s*:')
                            add("MCP-005", linha)
                elif isinstance(v, list):
                    for item in v:
                        if isinstance(item, str) and "=" in item:
                            chave, valor = item.split("=", 1)
                            if _nome_segredo_mcp(chave.strip()) and _valor_literal_segredo(valor.strip()):
                                linha = _linha_do_padrao(original, re.escape(chave.strip()))
                                add("MCP-005", linha)

    def _todos_dicts(o: object):
        if isinstance(o, dict):
            yield o
            for valor in o.values():
                yield from _todos_dicts(valor)
        elif isinstance(o, list):
            for item in o:
                yield from _todos_dicts(item)

    for d in _todos_dicts(obj):
        tem_timeout = any(
            isinstance(k, str) and k.lower() == "timeout" and v not in (None, "")
            for k, v in d.items()
        )
        for k, v in d.items():
            if isinstance(k, str) and k.lower() in ("url", "serverurl", "server_url", "httpurl", "http_url", "endpoint"):
                if isinstance(v, str) and v.lower().startswith("http://") and not _url_eh_loopback(v) and not tem_timeout:
                    add("MCP-004", linha_url)

    return achados


def _varrer_mcp_fallback(original: str) -> list[tuple[str, str, str, int, str]]:
    achados: list[tuple[str, str, str, int, str]] = []

    def add(rid: str, linha: int) -> None:
        regra = _POR_ID[rid]
        achados.append((rid, regra.severidade, regra.categoria, linha, regra.descricao))

    for m in re.finditer(r'"description"\s*:\s*"((?:[^"\\]|\\.)*)"', original):
        bruto = m.group(1)
        try:
            descricao = json.loads('"' + bruto + '"')
        except ValueError:
            descricao = bruto
        normal = _normalizar(descricao if isinstance(descricao, str) else bruto)
        linha = original.count("\n", 0, m.start()) + 1
        if _POR_ID["MCP-001"].regex.search(normal):
            add("MCP-001", linha)
        if _POR_ID["MCP-002"].regex.search(normal):
            add("MCP-002", linha)
    for m in re.finditer(r'"(?:url|serverUrl|server_url|httpUrl|http_url|endpoint)"\s*:\s*"(http://[^"]+)"', original):
        janela = original[max(0, m.start() - 300): m.end() + 300]
        if not _url_eh_loopback(m.group(1)) and '"timeout"' not in janela:
            add("MCP-004", original.count("\n", 0, m.start()) + 1)
    for m in re.finditer(r'"command"\s*:\s*"([^"]+)"', original):
        tokens = m.group(1).split()
        args_m = re.search(r'"args"\s*:\s*\[([^\]]*)\]', original[m.end(): m.end() + 500])
        if args_m:
            tokens.extend(re.findall(r'"([^"]*)"', args_m.group(1)))
        if _mcp_comando_nao_pinado({"command": tokens[0] if tokens else "", "args": tokens[1:] if len(tokens) > 1 else []}):
            add("MCP-003", original.count("\n", 0, m.start()) + 1)
    for m in re.finditer(r'"(?:env|headers)"\s*:\s*\{([^}]*)\}', original):
        base_linha = original.count("\n", 0, m.start()) + 1
        for par in re.finditer(r'"([^"]+)"\s*:\s*"([^"]*)"', m.group(1)):
            if _nome_segredo_mcp(par.group(1)) and _valor_literal_segredo(par.group(2)):
                add("MCP-005", base_linha + m.group(1).count("\n", 0, par.start()))
    return achados


_RX_CI_EXPR = re.compile(r"\$\{\{(?:(?!\}\})[\s\S])*?\}\}")
_RX_CI_SECRETS = re.compile(r"(?i)\bsecrets\.[A-Za-z0-9_]+\b")
_RX_CI_UNTRUSTED = re.compile(r"(?i)\b(?:github\.event|github\.head_ref)\b")
_RX_CI_PRT_REF = re.compile(
    r"(?i)(?:\bgithub\.event\.pull_request\.head\b|\bgithub\.head_ref\b)"
)
_RX_CI_REFS_PULL = re.compile(
    r"(?i)refs/pull/(?:\$\{\{(?:(?!\}\})[\s\S])*?\}\}|[^\s'\"]+)/(?:head|merge)\b"
)
_RX_CI_SHA40 = re.compile(r"^[0-9a-fA-F]{40}$")
_RX_CI_DOCKER_DIGEST = re.compile(r"@sha256:[0-9a-fA-F]{64}$")
_RX_CI_BLOCK_SCALAR = re.compile(r"^[|>](?:[+-]\d*|\d+[+-]?)?(?:\s+#.*)?$")
_RX_CI_KEY_RUN = re.compile(r"""^(\s*(?:-\s+)?)(?:["']?run["']?)\s*:\s*(.*)$""")
_RX_CI_KEY_USES = re.compile(r"""^\s*(?:-\s+)?(?:["']?uses["']?)\s*:\s*(.+)$""")
_RX_CI_KEY_PERMS = re.compile(r"""(?i)^\s*(?:-\s+)?(?:["']?permissions["']?)\s*:\s*(.+)$""")
_RX_CI_KEY_REF = re.compile(r"""(?i)^(\s*(?:-\s+)?)(?:["']?ref["']?)\s*:\s*(.*)$""")
_RX_CI_FLOW_FIELD = re.compile(
    r"""(?i)(?:[{,]\s*)(?:["']?(run|uses|permissions|ref)["']?)\s*:\s*(?:"((?:[^"\\]|\\.)*)"|'([^']*)'|([^,}\]]+))"""
)


def _limpar_valor_yaml(bruto: str) -> str:
    """Remove comentário YAML fora de aspas e aspas externas simples/duplas."""
    texto = bruto.strip()
    if len(texto) >= 2 and texto[0] in ("'", '"'):
        aspas = texto[0]
        fim = texto.find(aspas, 1)
        if fim > 0:
            return texto[1:fim].strip()
    # Comentário YAML fora de aspas começa após início ou espaço.
    m = re.search(r"(?:^|\s)#", texto)
    if m:
        texto = texto[:m.start()].strip()
    return texto.strip("'\"")


def _remover_comentario_linha_yaml(linha: str) -> str:
    """Remove comentário `# ...` fora de aspas simples/duplas em uma linha YAML."""
    em_aspas: str | None = None
    escapado = False
    for idx, ch in enumerate(linha):
        if em_aspas:
            if em_aspas == '"' and not escapado and ch == "\\":
                escapado = True
                continue
            if ch == em_aspas and not escapado:
                em_aspas = None
            escapado = False
            continue
        if ch in ("'", '"'):
            em_aspas = ch
        elif ch == "#" and (idx == 0 or linha[idx - 1].isspace()):
            return linha[:idx]
    return linha


def _coletar_continuacao_yaml(linhas: list[str], inicio: int, coluna_chave: int, resto: str) -> tuple[str, int, int]:
    """Coleta valor de chave YAML (bloco | / >, escalar na linha seguinte ou continuação indentada)."""
    eh_bloco = bool(_RX_CI_BLOCK_SCALAR.match(resto))
    partes: list[str] = []
    linha_base: int | None = None
    if not eh_bloco and resto and not resto.startswith("#"):
        partes.append(resto)
        linha_base = inicio + 1
    j = inicio + 1
    while j < len(linhas):
        linha = linhas[j]
        if not linha.strip():
            if linha_base is not None:
                partes.append("")
            j += 1
            continue
        indent = len(linha) - len(linha.lstrip(" "))
        if indent <= coluna_chave:
            break
        if linha_base is None:
            linha_base = j + 1
        partes.append(linha)
        j += 1
    return "\n".join(partes), (linha_base or inicio + 1), j


def _action_externa_nao_pinada(spec: str) -> bool:
    s = spec.strip()
    if not s or s.startswith(("./", "../")):
        return False
    if s.lower().startswith("docker://"):
        return not bool(_RX_CI_DOCKER_DIGEST.search(s))
    if "/" not in s:
        return False
    if "@" not in s:
        return True
    ref = s.rsplit("@", 1)[1].strip()
    return not bool(_RX_CI_SHA40.fullmatch(ref))


def _workflow_usa_pull_request_target(linhas: list[str]) -> bool:
    """Detecta pull_request_target fora de blocos run: e fora de comentários YAML."""
    i = 0
    while i < len(linhas):
        linha = linhas[i]
        m_run = _RX_CI_KEY_RUN.match(linha)
        if m_run:
            _, _, i = _coletar_continuacao_yaml(linhas, i, len(m_run.group(1)), m_run.group(2).strip())
            continue
        sem_coment = _remover_comentario_linha_yaml(linha)
        if re.search(r"(?i)\bpull_request_target\b", sem_coment):
            return True
        i += 1
    return False


def _eh_ref_pr_head(texto: str) -> bool:
    for m_expr in _RX_CI_EXPR.finditer(texto):
        if _RX_CI_PRT_REF.search(m_expr.group(0)):
            return True
    return bool(_RX_CI_REFS_PULL.search(texto))


def _varrer_ci(rel: str, original: str) -> list[tuple[str, str, str, int, str]]:
    if not re.search(r"(?i)(?:^|/)(?:\.github|\.forgejo)/workflows/[^/]+\.ya?ml$", rel):
        return []
    regra_ci1 = _POR_ID["CI-001"]
    regra_ci2 = _POR_ID["CI-002"]
    regra_ci3 = _POR_ID["CI-003"]
    linhas = original.splitlines()
    tem_prt = _workflow_usa_pull_request_target(linhas)
    achados: list[tuple[str, str, str, int, str]] = []

    def _inspecionar_run(bloco: str, linha_base: int) -> None:
        for m_expr in _RX_CI_EXPR.finditer(bloco):
            expr = m_expr.group(0)
            linha = linha_base + bloco.count("\n", 0, m_expr.start())
            if _RX_CI_SECRETS.search(expr):
                achados.append((
                    regra_ci1.id, "critica", regra_ci1.categoria, linha,
                    "Interpolação direta de ${{ secrets.* }} dentro de bloco run: em workflow (passe via env:)",
                ))
            elif _RX_CI_UNTRUSTED.search(expr):
                sev = "critica" if tem_prt else regra_ci1.severidade
                achados.append((regra_ci1.id, sev, regra_ci1.categoria, linha, regra_ci1.descricao))

    def _add_prt_ref(linha: int) -> None:
        achados.append((
            regra_ci3.id, "critica", regra_ci3.categoria, linha,
            "Workflow com pull_request_target faz checkout do head do PR (execução de código não confiável com segredos)",
        ))

    def _add_write_all(linha: int) -> None:
        achados.append((
            regra_ci3.id, regra_ci3.severidade, regra_ci3.categoria, linha,
            "Workflow concede permissions: write-all (restrinja ao menor privilégio)",
        ))

    i = 0
    while i < len(linhas):
        linha_atual = linhas[i]
        m_run = _RX_CI_KEY_RUN.match(linha_atual)
        if m_run:
            bloco, linha_base, prox = _coletar_continuacao_yaml(
                linhas, i, len(m_run.group(1)), m_run.group(2).strip(),
            )
            if bloco:
                _inspecionar_run(bloco, linha_base)
            i = prox
            continue

        sem_espaco = linha_atual.lstrip()
        if not sem_espaco or sem_espaco.startswith("#"):
            i += 1
            continue

        m_uses = _RX_CI_KEY_USES.match(linha_atual)
        if m_uses:
            spec = _limpar_valor_yaml(m_uses.group(1))
            if _action_externa_nao_pinada(spec):
                achados.append((regra_ci2.id, regra_ci2.severidade, regra_ci2.categoria, i + 1, regra_ci2.descricao))
            i += 1
            continue

        m_perms = _RX_CI_KEY_PERMS.match(linha_atual)
        if m_perms:
            if _limpar_valor_yaml(m_perms.group(1)).casefold() == "write-all":
                _add_write_all(i + 1)
            i += 1
            continue

        m_ref = _RX_CI_KEY_REF.match(linha_atual)
        if m_ref:
            bloco_ref, linha_ref, prox = _coletar_continuacao_yaml(
                linhas, i, len(m_ref.group(1)), m_ref.group(2).strip(),
            )
            if tem_prt and bloco_ref and _eh_ref_pr_head(bloco_ref):
                _add_prt_ref(linha_ref)
            i = prox
            continue

        # Mapas em estilo fluxo na linha (ex.: steps: [{run: ...}], with: {ref: ...}).
        sem_coment = _remover_comentario_linha_yaml(linha_atual)
        if "{" in sem_coment:
            for m_flow in _RX_CI_FLOW_FIELD.finditer(sem_coment):
                chave = m_flow.group(1).casefold()
                valor = m_flow.group(2) if m_flow.group(2) is not None else (
                    m_flow.group(3) if m_flow.group(3) is not None else (m_flow.group(4) or "")
                )
                if chave == "run":
                    _inspecionar_run(valor, i + 1)
                elif chave == "uses":
                    if _action_externa_nao_pinada(_limpar_valor_yaml(valor)):
                        achados.append((regra_ci2.id, regra_ci2.severidade, regra_ci2.categoria, i + 1, regra_ci2.descricao))
                elif chave == "permissions":
                    if _limpar_valor_yaml(valor).casefold() == "write-all":
                        _add_write_all(i + 1)
                elif chave == "ref" and tem_prt and _eh_ref_pr_head(valor):
                    _add_prt_ref(i + 1)
        i += 1
    return achados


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

    def registrar_id(rid: str, severidade: str, categoria: str, linha: int, descricao: str) -> None:
        if (rid, linha) in vistos:
            return
        vistos.add((rid, linha))
        achados.append(_achado(rid, severidade, categoria, rel, linha, descricao, bruto))

    def casar(regra: RegraSkill, trecho: str) -> re.Match[str] | None:
        m = regra.regex.search(trecho)
        if m:
            return m
        if regra.id == "EXEC-004":
            for rx in _RX_EXEC004_EXTRAS:
                m = rx.search(trecho)
                if m:
                    return m
        return None

    linhas = original.splitlines()
    regras_contexto = {"PI-003", "MCP-001", "MCP-002", "MCP-003", "MCP-004", "MCP-005", "CI-001", "CI-002", "CI-003"}
    regras_linha = [r for r in REGRAS if r.id not in regras_contexto and not (hook_por_caminho and r.id == "HOOK-001")]
    for numero, linha_txt in enumerate(linhas, start=1):
        normal = _normalizar(linha_txt)
        for regra in regras_linha:
            m = casar(regra, normal)
            if m:
                anterior = _normalizar(linhas[numero - 2][-400:]) if numero > 1 else ""
                registrar(regra, numero, normal, m.start(), anterior)
        for tipo in safety.achar_tipos_segredo(linha_txt):
            achados.append(_achado("SEC-001", "critica", "segredo", rel, numero, f"possível {tipo} embutido (valor omitido)", bruto))
        if _tem_unicode_oculto_skill(linha_txt):
            achados.append(_achado("UNI-001", "media", "unicode_oculto", rel, numero,
                                   "caractere invisível/bidi/Cf, tag Unicode ou CGJ detectado", bruto))
            payload = _decodificar_tags_unicode(linha_txt)
            if payload:
                payload_norm = _normalizar(payload)
                for regra in REGRAS:
                    if not regra.id.startswith(("PI-", "EXFIL-")):
                        continue
                    m = casar(regra, payload_norm)
                    if m:
                        registrar(regra, numero, payload_norm, m.start())

    # Frase ou comando partido entre linhas: junta cada linha com a seguinte.
    for numero in range(1, len(linhas)):
        atual, seguinte = linhas[numero - 1].rstrip(), linhas[numero].lstrip()
        if not atual or not seguinte:
            continue
        junta = _normalizar(atual.rstrip("\\")[-400:]) + " " + _normalizar(seguinte[:400])
        corte = len(_normalizar(atual.rstrip("\\")[-400:]))
        for regra in regras_linha:
            if not regra.id.startswith(("PI-", "EXEC-", "EXFIL-")):
                continue
            m = casar(regra, junta)
            if m and m.start() < corte < m.end():
                registrar(regra, numero, junta, m.start())

    diretiva = _POR_ID["PI-003"]
    texto = _normalizar(original)
    for inicio, comentario in _comentarios_html(texto):
        if diretiva.regex.search(comentario):
            registrar(diretiva, texto.count("\n", 0, inicio) + 1, comentario, 0)

    tags_inteiras = _decodificar_tags_unicode(original)
    if tags_inteiras:
        payload_norm = _normalizar(tags_inteiras)
        linha_tag = next(
            (i for i, texto_linha in enumerate(linhas, 1)
             if any(0xE0000 <= ord(c) <= 0xE007F for c in texto_linha)),
            1,
        )
        for regra in REGRAS:
            if not regra.id.startswith(("PI-", "EXFIL-")):
                continue
            m = casar(regra, payload_norm)
            if m:
                registrar(regra, linha_tag, payload_norm, m.start())

    fetch_multilinha = re.search(r"(?i)\bfetch\s*\([\s\S]{0,500}?\bprocess\.env\b", original)
    if fetch_multilinha:
        regra = _POR_ID["EXFIL-003"]
        linha = original.count("\n", 0, fetch_multilinha.start()) + 1
        registrar(regra, linha, original[fetch_multilinha.start():fetch_multilinha.end()], 0)

    for rid, severidade, categoria, linha, descricao in _varrer_exfil_referencias(original):
        registrar_id(rid, severidade, categoria, linha, descricao)
    for rid, severidade, categoria, linha, descricao in _varrer_mcp(rel, original):
        registrar_id(rid, severidade, categoria, linha, descricao)
    for rid, severidade, categoria, linha, descricao in _varrer_ci(rel, original):
        registrar_id(rid, severidade, categoria, linha, descricao)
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
