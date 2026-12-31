"""Lint editorial configuravel e julgamento de rubrica de critica (stdlib).

Remove BOM, normaliza CRLF e ignora blocos cercados (``` ou ~~~) antes de qualquer
checagem ou decisao. Sem caminhos fixos de repositorio.
"""
from __future__ import annotations

import re
import sys
import unicodedata
from datetime import date
from pathlib import Path
from typing import Any

_CERCA = re.compile(r"^[ \t]{0,3}(`{3,}|~{3,})")

LISTAS_PADRAO: dict[str, list[str]] = {
    "nomes": ["Elara", "Kaelen", "Lyra", "Seraphina", "Vaelen"],
    "fortes": ["tapecaria de", "tapeçaria de", "ecoa no vazio", "um testemunho de", "nao apenas"],
    "comuns": [
        # "mergulhar em" sozinho acusava mergulho de verdade: so o figurado entra
        "mergulhar no universo", "mergulhar no mundo", "mergulhar em um mundo", "mergulhar em um universo",
        "mergulhar em uma jornada", "sussurrou suavemente", "sem duvida",
        # anuncio vazio e enfeite de comunicado: some da frase e nada se perde
        "e importante destacar que", "e importante ressaltar que", "vale ressaltar que", "vale destacar que",
        "cabe mencionar que", "cabe destacar que", "cabe ressaltar que",
        "a parte que ninguem conta", "nao me entenda mal",
        "em sua essencia", "papel crucial", "papel fundamental", "um divisor de aguas", "jornada inesquecivel",
    ],
    "aberturas": ["Era uma vez", "Em um mundo onde", "Naquela manha chuvosa"],
}

SECOES_LISTA = {
    "## Nomes genéricos": "nomes",
    "## Nomes genericos": "nomes",
    "## Expressões quase exclusivas": "fortes",
    "## Expressoes quase exclusivas": "fortes",
    "## Expressões comuns": "comuns",
    "## Expressoes comuns": "comuns",
    "## Aberturas fracas": "aberturas",
}

EIXOS_PADRAO: dict[str, list[str]] = {
    "tela": ["Hierarquia", "Contraste", "Tipografia", "Ritmo", "Acessibilidade"],
    "texto": ["Premissa", "Personagem", "Voz", "Ritmo", "Clareza"],
    "arte": ["Silhueta", "Valor", "Composicao", "Cor", "Acabamento"],
    "ideia": ["Originalidade", "Clareza", "Viabilidade", "Escopo"],
    "som": ["Forma", "Timbre", "Dinamica", "Tecnica"],
}

LIMITE_FRASE = 28
MAX_FRACOS = 4
FECHO_CURTO = 6
SEGUIDOS = 3
MINIMO_NOTA = 4
MAX_RODADAS = 3
SEM_ID = {"", "-", "nenhum", "ninguem"}
LIGACAO = {"e", "ao", "a", "de", "do", "da", "o", "no", "na"}

SUFIXOS_ADJ = (
    "oso", "osa", "ado", "ada", "ido", "ida", "ente", "ável", "ivel", "ível",
    "ico", "ica", "ivo", "iva", "ante", "ento", "enta", "udo", "uda", "eiro",
    "eira", "al", "ar", "il", "ul", "bre", "re",
)
ADJ = {
    "macio", "macia", "frio", "fria", "doce", "suave", "calmo", "calma", "claro", "clara",
    "leve", "velho", "velha", "antigo", "antiga", "belo", "bela", "lindo", "linda",
    "quente", "grande", "vazio", "vazia", "escuro", "escura", "tranquilo", "tranquila",
    "acolhedor", "acolhedora", "triste", "alegre", "simples", "sereno", "serena", "forte", "fundo", "funda",
}
NAO_ADJ = {
    "e", "ou", "mas", "que", "com", "para", "por", "uma", "um", "mais", "menos",
    "ainda", "agora", "antes", "depois", "sempre", "nunca", "mesmo", "como", "lugar",
    "mar", "ar", "dar", "olhar", "falar", "voltar", "pensar", "ficar", "estar", "ser",
    "ver", "ter", "ir", "vir", "fazer", "dizer", "chegar", "passar", "levar", "casal",
    "metal", "sinal", "canal", "jornal", "sal", "mal", "real", "natal", "final",
}


def _sem_acento(texto: str) -> str:
    """Tira acento mantendo uma letra por letra, para as posicoes continuarem valendo."""
    return "".join(
        unicodedata.normalize("NFD", c)[0] if ord(c) > 127 else c for c in unicodedata.normalize("NFC", texto)
    )


def norm(texto: str) -> str:
    s = unicodedata.normalize("NFD", texto.strip().lower())
    return "".join(c for c in s if unicodedata.category(c) != "Mn")


def normalizar_md(texto: str, *, preservar_linhas: bool = False) -> str:
    """Remove BOM, normaliza LF e descarta blocos cercados.

    Para diagnosticos, conserva linhas descartadas como linhas vazias, sem
    deslocar a posicao do texto original. Cercas de fechamento precisam ter
    o mesmo marcador, comprimento suficiente e nenhum texto posterior.
    """
    limpo = texto.lstrip("\ufeff").replace("\r\n", "\n").replace("\r", "\n")
    saida: list[str] = []
    marca = ""
    for linha in limpo.split("\n"):
        m = _CERCA.match(linha)
        if marca:
            if m and m.group(1)[0] == marca[0] and len(m.group(1)) >= len(marca) and not linha[m.end():].strip():
                marca = ""
        elif m and not (m.group(1)[0] == "`" and "`" in linha[m.end():]):
            marca = m.group(1)
        else:
            saida.append(linha)
            continue
        if preservar_linhas:
            saida.append("")
    return "\n".join(saida)


def carregar_lista(caminho: Path | str) -> dict[str, list[str]]:
    """Carrega listas editoriais de um arquivo Markdown com itens '- `termo`'."""
    alvo = Path(caminho)
    listas: dict[str, list[str]] = {"nomes": [], "fortes": [], "comuns": [], "aberturas": []}
    secao: str | None = None
    for linha in normalizar_md(alvo.read_text(encoding="utf-8-sig")).split("\n"):
        if linha.startswith("## "):
            secao = next((v for k, v in SECOES_LISTA.items() if linha.startswith(k)), None)
            continue
        if secao:
            m = re.match(r"- `([^`]+)`", linha)
            if m:
                listas[secao].append(m.group(1))
    return listas


def paragrafos(texto: str) -> list[tuple[int, str]]:
    linhas = texto.split("\n")
    ini, fim = 0, len(linhas)
    for i, l in enumerate(linhas):
        if l.strip() == "<!-- conto -->":
            ini = i + 1
        elif l.strip() == "<!-- /conto -->" and ini:
            fim = i
            break
    saida: list[tuple[int, str]] = []
    atual: list[str] = []
    inicio = 0
    for i in range(ini, fim):
        l = linhas[i]
        if l.lstrip().startswith("#") or not l.strip():
            if atual:
                saida.append((inicio + 1, "\n".join(atual)))
                atual = []
            continue
        if not atual:
            inicio = i
        atual.append(l)
    if atual:
        saida.append((inicio + 1, "\n".join(atual)))
    return saida


def _linha(inicio: int, texto: str, pos: int) -> int:
    return inicio + texto.count("\n", 0, pos)


def _frases(par: str) -> list[tuple[int, str]]:
    achadas: list[tuple[int, str]] = []
    for m in re.finditer(r"[^.!?…\n]+(?:\n[^.!?…\n]+)*[.!?…]*[\"”’)]*", par):
        trecho = m.group(0).strip()
        if trecho:
            achadas.append((m.start(), trecho))
    return achadas


def _palavras(frase: str) -> list[str]:
    return re.findall(r"\w+(?:-\w+)*", frase, re.U)


def _padrao(item: str, nome: bool) -> re.Pattern[str]:
    fim = r"(?!\w)" if nome else ""
    return re.compile(r"(?<!\w)" + re.escape(_sem_acento(item)) + fim, re.I | re.U)


def lint_prosa(
    texto: str,
    *,
    listas: dict[str, list[str]] | None = None,
    voz_pessoal: bool = False,
    limite_frase: int = LIMITE_FRASE,
    fecho_curto: int = FECHO_CURTO,
    seguidos: int = SEGUIDOS,
) -> list[tuple[int, str, str, str]]:
    """Devolve [(linha, 'forte'|'fraco', sinal, trecho)] ordenado por linha."""
    cfg = listas if listas is not None else LISTAS_PADRAO
    achados: list[tuple[int, str, str, str]] = []
    pars = paragrafos(normalizar_md(texto, preservar_linhas=True))

    itens = (
        [(i, "nome") for i in cfg.get("nomes", ())]
        + [(i, "forte") for i in cfg.get("fortes", ())]
        + [(i, "comum") for i in cfg.get("comuns", ())]
    )
    itens.sort(key=lambda x: -len(x[0]))
    padroes = [(_padrao(item, tipo == "nome"), tipo) for item, tipo in itens] if pars else []
    for inicio, par in pars:
        usados: list[tuple[int, int]] = []
        par = unicodedata.normalize("NFC", par)
        chao = _sem_acento(par)
        for padrao, tipo in padroes:
            for m in padrao.finditer(chao):
                if any(a < m.end() and m.start() < b for a, b in usados):
                    continue
                usados.append((m.start(), m.end()))
                sinal, grau = {
                    "nome": ("nome generico", "forte"),
                    "forte": ("expressao de IA", "forte"),
                    "comum": ("expressao comum", "fraco"),
                }[tipo]
                achados.append((_linha(inicio, par, m.start()), grau, sinal, par[m.start() : m.end()]))

    if pars:
        inicio, par = pars[0]
        primeira = par.lstrip()
        for ab in cfg.get("aberturas", ()):
            if re.match(re.escape(_sem_acento(ab)) + r"(?!\w)", _sem_acento(primeira), re.I | re.U):
                achados.append((inicio, "fraco", "abertura fraca", ab))
                break

    for inicio, par in ([] if voz_pessoal else pars):
        if par.lstrip().startswith(("—", "–")):
            continue
        n = sum(l.count("—") - (1 if l.lstrip().startswith("—") else 0) for l in par.split("\n"))
        if n > 1:
            achados.append((inicio, "forte", f"travessao ({n} no paragrafo, maximo 1)", "—"))

    fechos: list[bool] = []
    for _inicio, par in pars:
        if par.lstrip().startswith(("—", "–")):
            fechos.append(False)
            continue
        fr = _frases(par)
        curto = len(fr) >= 2 and len(_palavras(fr[-1][1])) <= fecho_curto
        fechos.append(curto)
    seq = 0
    for k, curto in enumerate(fechos):
        seq = seq + 1 if curto else 0
        if seq == seguidos:
            achados.append(
                (
                    pars[k][0],
                    "forte",
                    f"{seguidos} paragrafos seguidos fechando em frase curta",
                    pars[k][1].strip().split("\n")[-1][-40:],
                )
            )

    for inicio, par in pars:
        for pos, fr in _frases(par):
            n = len(_palavras(fr))
            if n > limite_frase:
                achados.append(
                    (
                        _linha(inicio, par, pos),
                        "fraco",
                        f"frase com {n} palavras (limite {limite_frase})",
                        " ".join(fr.split()[:8]) + "...",
                    )
                )
        for m in re.finditer(
            r"\b([a-záéíóúâêôãõç]+), ([a-záéíóúâêôãõç]+) e ([a-záéíóúâêôãõç]+)\b",
            par,
            re.I | re.U,
        ):
            if all(
                w.lower() in ADJ
                or (len(w) > 4 and w.lower() not in NAO_ADJ and w.lower().endswith(SUFIXOS_ADJ))
                for w in m.groups()
            ):
                achados.append((_linha(inicio, par, m.start()), "fraco", "trio de adjetivos", m.group(0)))

    return sorted(achados, key=lambda a: (a[0], a[1] != "forte"))


def _casa_eixo(chave: str, eixo: str) -> bool:
    c, e = norm(chave), norm(eixo)
    if c == e:
        return True
    return c in [p for p in re.split(r"\W+", e) if p and p not in LIGACAO]


def _campo(bloco: str, nome: str) -> str:
    m = re.search(rf"(?mi)^{re.escape(nome)}:[ \t]*(.*)$", bloco)
    return m.group(1).strip().casefold() if m else ""


def _ler_rodadas(texto: str) -> list[dict[str, Any]]:
    rodadas: list[dict[str, Any]] = []
    limpo = normalizar_md(texto)
    for bloco in re.split(r"(?m)^##\s+Rodada\s+", limpo)[1:]:
        num = re.match(r"(\d+)", bloco)
        rodadas.append(
            {
                "n": int(num.group(1)) if num else -1,
                "tipo": norm(_campo(bloco, "Tipo")),
                "autor_id": _campo(bloco, "Autor-id"),
                "critico_id": _campo(bloco, "Crítico-id") or _campo(bloco, "Critico-id"),
                "notas": _campo(bloco, "Notas"),
                "ouvido": _campo(bloco, "Ouvida"),
            }
        )
    return rodadas


def _ouvido_por_humano(valor: str, hoje: date | None = None) -> bool:
    achado = re.fullmatch(r"humano:[a-z0-9._-]+[ \t]+(\d{4}-\d{2}-\d{2})", valor.strip().casefold())
    if not achado:
        return False
    ref = hoje or date.today()
    try:
        return date.fromisoformat(achado.group(1)) <= ref
    except ValueError:
        return False


def julgar_critica(
    texto: str,
    *,
    eixos_por_tipo: dict[str, list[str]] | None = None,
    minimo: int = MINIMO_NOTA,
    hoje: date | None = None,
) -> dict[str, Any]:
    """Avalia critica.md e devolve {status: PASSOU|PASS_TECNICO|FALHOU, codigo: 0|3|1, motivos: [...]}."""
    tabela = eixos_por_tipo or EIXOS_PADRAO
    rodadas = _ler_rodadas(texto)
    if not rodadas:
        return {"status": "FALHOU", "codigo": 1,
                "motivos": ["nenhuma secao '## Rodada N' (modelo: templates/critica.md)"]}
    numeros = [r["n"] for r in rodadas]
    ultima = rodadas[-1]
    if min(numeros) < 0:
        return {"status": "FALHOU", "codigo": 1, "motivos": ["cabecalho de rodada sem numero"]}
    if len(set(numeros)) != len(numeros):
        return {"status": "FALHOU", "codigo": 1, "motivos": ["numero de rodada repetido"]}
    if numeros != sorted(numeros) or ultima["n"] != max(numeros):
        return {"status": "FALHOU", "codigo": 1, "motivos": ["rodadas fora de ordem"]}
    if ultima["n"] < 1:
        return {
            "status": "FALHOU",
            "codigo": 1,
            "motivos": ["rodada decisiva e a 0 (nota do autor): falta revisor independente"],
        }

    tipo = ultima["tipo"]
    if tipo == "mista":
        eixos = list(tabela.get("arte", [])) + [e for e in tabela.get("tela", []) if norm(e) == "tipografia"]
    elif tipo in tabela:
        eixos = list(tabela[tipo])
    else:
        return {"status": "FALHOU", "codigo": 1, "motivos": [f"tipo desconhecido: '{tipo or 'ausente'}'"]}

    motivos: list[str] = []
    aid, cid = ultima["autor_id"], ultima["critico_id"]
    if norm(aid) in SEM_ID:
        motivos.append("Autor-id ausente ou vazio")
    if norm(cid) in SEM_ID:
        motivos.append("Critico-id ausente ou vazio (falta revisor independente)")
    elif aid and norm(cid) == norm(aid):
        motivos.append("Critico-id igual ao Autor-id: autor nao aprova a propria peca")

    notas: dict[str, int] = {}
    for par in filter(None, (p.strip() for p in ultima["notas"].split("|"))):
        m = re.fullmatch(r"(.+?)\s+(\d+)", par)
        if not m or not 1 <= int(m.group(2)) <= 5:
            motivos.append(f"nota ilegivel ou fora de 1..5: '{par}'")
        elif m.group(1) in notas:
            motivos.append(f"chave de nota repetida: {m.group(1)}")
        else:
            notas[m.group(1)] = int(m.group(2))

    usadas: set[str] = set()
    for eixo in eixos:
        achadas = [c for c in notas if _casa_eixo(c, eixo)]
        if not achadas:
            motivos.append(f"eixo faltando: {eixo}")
            continue
        if len(achadas) > 1:
            motivos.append(f"eixo coberto por duas chaves: {eixo}")
        usadas.update(achadas)
        for c in achadas:
            if notas[c] < minimo:
                motivos.append(f"eixo abaixo de {minimo}: {eixo} = {notas[c]}")
    for c in notas:
        if c not in usadas:
            motivos.append(f"eixo fora da rubrica '{tipo}': {c}")
    if motivos and len([r for r in rodadas if r["n"] >= 1]) > MAX_RODADAS:
        motivos.append(f"mais de {MAX_RODADAS} rodadas sem PASS")

    if motivos:
        return {"status": "FALHOU", "codigo": 1, "motivos": motivos}
    if tipo == "som" and not _ouvido_por_humano(ultima["ouvido"], hoje=hoje):
        return {
            "status": "PASS_TECNICO",
            "codigo": 3,
            "motivos": ["som aprovado tecnicamente; falta 'Ouvida: humano:<id> AAAA-MM-DD'"],
        }
    return {"status": "PASSOU", "codigo": 0, "motivos": []}


def _ler(arq: Path) -> str | None:
    try:
        return arq.read_text(encoding="utf-8-sig")
    except UnicodeDecodeError:
        print(f"erro: arquivo nao e UTF-8: {arq}", file=sys.stderr)
    except OSError:
        print(f"erro: arquivo nao encontrado ou ilegivel: {arq}", file=sys.stderr)
    return None


def main(argv: list[str] | None = None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    if not argv:
        print("uso: python -m ferramentas.criacao.prosa (lint|nota) arquivo.md [--voz-pessoal]", file=sys.stderr)
        return 2
    cmd = argv[0]
    if cmd == "lint" and len(argv) >= 2:
        arq = Path(argv[1])
        texto = _ler(arq)
        if texto is None:
            return 2
        voz = "--voz-pessoal" in argv[2:]
        achados = lint_prosa(texto, voz_pessoal=voz)
        for linha, grau, sinal, trecho in achados:
            print(f"{arq.name}:{linha}: [{grau}] {sinal}: {trecho}")
        fortes = sum(1 for a in achados if a[1] == "forte")
        fracos = len(achados) - fortes
        return 1 if (fortes or fracos >= MAX_FRACOS) else 0
    if cmd == "nota" and len(argv) == 2:
        arq = Path(argv[1])
        texto = _ler(arq)
        if texto is None:
            return 2
        res = julgar_critica(texto)
        print(res["status"])
        for m in res["motivos"]:
            print(f"  - {m}")
        return int(res["codigo"])
    print("uso invalido", file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main())
