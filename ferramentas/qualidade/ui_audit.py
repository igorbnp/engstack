"""Validador de auditoria de UI (controles, viewports, contraste WCAG AA e clones cromáticos).

Verifica:
- Inventário declarado, comparado com a lista de acionamentos informados por viewport
- Contraste WCAG 2.2 calculado por luminância relativa (>= 4.5:1 normal, >= 3.0:1 texto grande)
- Rejeição de clone cromático idêntico ou quase idêntico disfarçado de 2ª alternativa
- Campo `not_proven` explícito (lista obrigatória).

Valida os dados declarados, não certifica acessibilidade em uma UI renderizada.
"""
from __future__ import annotations

import math
import re
import unicodedata
from typing import Any

from ferramentas.seguranca import safety

_HEX_RX = re.compile(r"^#?([0-9A-Fa-f]{3}|[0-9A-Fa-f]{6})$")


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


def auditar_ui(
    relatorio: dict[str, Any],
    *,
    contraste_min: float = 4.5,
    contraste_grande_min: float = 3.0,
    clone_threshold: float = 0.05,
) -> dict[str, Any]:
    """Valida relatório estruturado de auditoria de UI.

    `texto_grande` é booleano (ausente = False); True pressupõe classificação
    verificada na interface: em geral, ao menos 18 pt ou 14 pt em negrito
    (WCAG 2.2, SC 1.4.3). Não representa controles/gráficos não textuais
    (SC 1.4.11) nem infere tamanho, peso, transparência ou cor adjacente.
    A razão numérica no relatório é preservada sem arredondamento; qualquer
    formatação para apresentação é posterior ao veredito.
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
    # Esta função não lê builds, DOM, screenshots nem a decisão do responsável.
    # Metadado de saída constante, inclusive em recusa; não aceitar como atestado de UX.
    return {"objeto": "relatorio_declarado", "execucao_ui": "NAO_MEDIDO",
              "pixels": "NAO_MEDIDO", "aprovacao_estetica": "NAO_MEDIDO"}
