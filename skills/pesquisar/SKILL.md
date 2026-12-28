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
4. **Canal 4 — Perspectiva externa/independente**: busca ampla ou benchmark que desafie a hipotese inicial.
5. **Passagem cega**: antes de concluir, formule a pergunta neutra sem sua hipotese preferida (ou delegue a revisor sem o rascunho) para verificar se a conclusao se sustenta sem vies de confirmacao.
6. **Regra de parada**: pare assim que os canais convergirem na pergunta central ou quando duas fontes primarias contraditorias forem isoladas e registradas. Nao colete links por volume.

## Saida esperada

- Fato confirmado com fonte e data/versao quando aplicavel.
- Separacao explicita entre o que foi **verificado** (`PASSOU`/`FALHOU`) e o que ficou **`NAO_MEDIDO`**.
- Decisao recomendada e o que invalidaria a conclusao.

## Prova de pronto

- Nivel aplicado corresponde ao risco da tarefa.
- Pergunta respondida sem inventar comportamento de API ou versao.
- Nivel 2 inclui sintese dos 4 canais e resultado da passagem cega.

## Pesquisa acumulada e radar de inovação

Em nível 2, além de livros/autores e documentação oficial, pesquise repositórios
por problema (não só popularidade): leia fonte, teste, issue/release/limite e licença
no pin consultado. Redes sociais, inclusive X, são fontes de descoberta:
registre se leu o post original ou apenas resumo indexado, siga para código,
paper, demo ou relato primário e tente contraprova. Não trate viralidade, estrelas
ou promessa de benchmark como resultado nosso. Documente hipótese descartada,
limite e critério de adoção, em Markdown versionado, sem dados sensíveis.

Exemplo de índice de lacunas e suas fontes: [mapa de engenharia](../../docs/pesquisas/2026-12-28-mapa-engenharia.md).
