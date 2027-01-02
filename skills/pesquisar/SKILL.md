---
name: pesquisar
description: Use ao pesquisar incerteza, API mutavel ou risco medio/alto (3 niveis, 4 canais, passagem cega); nao para fato local reversivel.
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

Os 4 canais e a passagem cega são conferidos por quem revisa, sem comando mecânico.

## Fluxo (Nivel 2)

1. **Canal 1 — Codigo e docs locais**: leia o codigo real, testes e contratos do proprio projeto.
2. **Canal 2 — Documentacao primaria oficial**: especificacoes, RFCs, manuais oficiais e codigo-fonte upstream.
3. **Canal 3 — Evidencia empirica e contraprovas**: issues abertas, changelogs, regressao conhecida ou experimento local reproduzivel.
4. **Canal 4 — Perspectiva externa/independente**: busca ampla ou benchmark que desafie a hipotese inicial. Redes e radar social servem para descoberta; confirme alegacoes na fonte primaria e nao confunda popularidade com prova.
5. **Passagem cega**: antes de concluir, formule a pergunta neutra sem sua hipotese preferida (ou delegue a revisor sem o rascunho) para verificar se a conclusao se sustenta sem vies de confirmacao.
6. **Regra de parada**: pare assim que os canais convergirem na pergunta central ou quando duas fontes primarias contraditorias forem isoladas e registradas. Nao colete links por volume.

## Repertorio opcional

Para documentacao publica ou continuidade de pesquisas, consulte [Documentacao e pesquisa](../../docs/repertorio/documentacao/README.md) quando ajudar. O guia traz alternativas e ensaios portateis; nao cria novo gate.

Com rede e pedido explicito, consulte sob demanda a API REST da Genesis (`skill.genesisinnovation.io/api/v1/buscar?q=...`); o padrao e offline, sem MCP fixo e sem segredo ou PII.

## Saida esperada

- Fato confirmado com fonte e data/versao quando aplicavel.
- Separacao explicita entre o que foi **verificado** (`PASSOU`/`FALHOU`) e o que ficou **`NAO_MEDIDO`**.
- Decisao recomendada e o que invalidaria a conclusao.
- Para propostas novas, confronte a recomendacao com principios e metas do produto, diga a evidencia que mudaria a escolha e marque efeitos nao observados como `NAO_MEDIDO`.

## Triagem de links, repositorios e ideias

Quando o usuario enviar links, listas de repositorios ou ideias externas:

1. **Cruzar com a casa primeiro**: conferir o que ja foi adotado, o que ja existe no catalogo/radar e os limites reais de hardware/licenca/offline do ecossistema.
2. **Ir a fonte primaria**: ler README, licenca real (nao so badge), requisitos de VRAM/SO/rede e dependencias de nuvem antes de recomendar qualquer item.
3. **Separar em 4 baldes**: ja existe na casa; ferramenta externa que fecha lacuna real; padrao/ideia para absorver sem importar o repo inteiro; descarte fundamentado.
4. **Catalogar links aprovados por padrao**: quando houver catalogo de inspiracoes no ecossistema, registrar automaticamente os repositorios/padroes aproveitados com link da fonte (`fonte_url`) e classificacao (`adotado_padrao`, `ferramenta_externa` ou `radar`) — sem esperar pedido separado.
5. **Veredito enxuto**: descartar hype ou dependencia pesada com motivo documentado e resultado util.

## Prova de pronto

- Nivel aplicado corresponde ao risco da tarefa.
- Pergunta respondida sem inventar comportamento de API ou versao.
- Nivel 2 inclui sintese dos 4 canais e resultado da passagem cega.
