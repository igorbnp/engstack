---
name: pesquisar
description: Regua mecanica de pesquisa em 3 niveis (0/1/2), 4 canais complementares e passagem cega.
---

# Pesquisar

## Quando usar

- Antes de planejar ou implementar quando ha incerteza tecnica, API mutavel, risco de seguranca ou decisao irreversivel.
- Quando `engstack.py route` indicar nivel `1` ou `2`.

## Quando NAO usar

- Escopo local conhecido, baixo risco e facilmente reversivel (nivel `0`: aja direto e verifique no codigo).
- **Modo Livre**, se o usuario pediu execucao direta sem protocolo.

## Regua mecanica de 3 niveis

| Nivel | Criterio | Acao |
| --- | --- | --- |
| **0 (agir)** | Fato local no repositorio ou baixo risco reversivel | Nao pesquise fora; leia o arquivo exato e aja. |
| **1 (pesquisa curta)** | Duvida pontual, risco medio ou sintaxe/API especifica | Consulte 1 a 2 fontes primarias, confirme e pare. |
| **2 (pesquisa profunda)** | Alto risco, auditoria, escolha estrutural ou tema conflitante | Execute os **4 canais complementares** + **passagem cega**. |

## Fluxo (Nivel 2)

1. **Canal 1 — Codigo e docs locais**: leia o codigo real, testes e contratos do proprio projeto.
2. **Canal 2 — Documentacao primaria oficial**: especificacoes, RFCs, manuais oficiais e codigo-fonte upstream.
3. **Canal 3 — Evidencia empirica e contraprovas**: issues abertas, changelogs, regressao conhecida ou experimento local reproduzivel.
4. **Canal 4 — Perspectiva externa/independente**: busca ampla ou benchmark que desafie a hipotese inicial. Redes e radar social servem para descoberta; confirme alegacoes na fonte primaria e nao confunda popularidade com prova.
5. **Passagem cega**: antes de concluir, formule a pergunta neutra sem sua hipotese preferida (ou delegue a revisor sem o rascunho) para verificar se a conclusao se sustenta sem vies de confirmacao.
6. **Regra de parada**: pare assim que os canais convergirem na pergunta central ou quando duas fontes primarias contraditorias forem isoladas e registradas. Nao colete links por volume.

## Repertorio opcional

Para documentacao publica, verificacao do escopo de fontes e continuidade de pesquisas, consulte [Documentacao e pesquisa](../../docs/repertorio/documentacao/README.md) quando ajudar a tarefa. O guia traz alternativas e ensaios portateis; nao cria novo gate.

## Saida esperada

- Fato confirmado com fonte e data/versao quando aplicavel.
- Separacao explicita entre o que foi **verificado** (`PASSOU`/`FALHOU`) e o que ficou **`NAO_MEDIDO`**.
- Decisao recomendada e o que invalidaria a conclusao.
- Para propostas novas, confronte a recomendacao com os principios e metas aplicaveis do produto, identifique a evidencia que mudaria a escolha e marque efeitos nao observados como `NAO_MEDIDO`.

## Prova de pronto

- Nivel aplicado corresponde ao risco da tarefa.
- Pergunta respondida sem inventar comportamento de API ou versao.
- Nivel 2 inclui sintese dos 4 canais e resultado da passagem cega.
