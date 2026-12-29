---
name: enxugar
description: Remove codigo orfao e testes redundantes com contraprova, mede custo de CI e busca ganhos de desempenho com teto.
---

# Enxugar

## Quando usar

- Para refatorar preservando comportamento, reduzir manutencao ou investigar um gargalo medido.
- Selecione apenas os modulos ligados ao objetivo. Para inferencia e agentes, use [otimizar-ia](../otimizar-ia/SKILL.md).

## Quando NAO usar

- Para cumprir cota de linhas removidas, silenciar falhas, mudar contrato publico ou apagar dados.
- Sem referencia reproduzivel, limite-se ao inventario e declare o que falta medir.

## Camadas por papel

Descubra as capacidades, custos e cotas disponiveis na sessao. Atribua cada papel ao recurso suficiente mais barato, sem exigir fornecedor ou modelo especifico.

- **Camada 0** — script deterministico, 0 tokens. Enumere, conte, cronometre e agrupe duplicatas.
- **Camada 1** — modelo rapido/economico disponivel (local, flash, mini ou luna, por exemplo). Classifique candidatos com arquivo e linha.
- **Camada 2** — intermediario. Reproduza os achados e prepare a menor mudanca reversivel.
- **Camada 3** — fronteira, advogado de defesa. Em contexto limpo, procure razoes para preservar cada item e tente refutar o ganho.

Se faltarem modelos, acumule triagem e implementacao. Sem revisor independente, registre a pendencia e nao promova o corte.

## Fase 0 e modos

Fixe revisao, escopo permitido, exclusoes, metricas, contratos e orcamento cumulativo. Na Camada 0, liste arquivos rastreados elegiveis, referencias e resultados iniciais. Gere um digest por candidato com local, evidencia, risco e comando de reproducao. Exclua segredos e dados pessoais.

- **Modo Economico** (padrao) — Fase 0 → digest → revisao cetica. Aprofunde apenas candidatos sustentados por evidencia, em ate 15 minutos e uma rodada.
- **Modo Cota Abundante / Local** — com cota perto de resetar ou IA local/gratuita, distribua fatias disjuntas para varredura ampla. Agrupe duplicatas por causa, limite a 30 minutos ou 3 rodadas, o que vier primeiro.
- Nos dois modos, pare se nao houver progresso. Aplique o filtro cetico antes de abrir PR. Descarte ruido de estilo, suspeitas sem prova e trocas de complexidade sem beneficio.

## Slop Audit 100% + advogado de defesa

1. Concilie o inventario com os arquivos examinados. Informe examinados/total e lacunas. So declare 100% com o denominador completo.
2. Cruze busca textual, referencias estruturais, pontos de entrada e testes para identificar codigo morto, duplicacao e abstracoes sem uso.
3. O advogado procura consumidores externos, reflexao, registro por efeito colateral, compatibilidade e caminhos de erro. Na duvida, preserve.
4. Remova uma causa por vez. Compare a saida e os erros com a referencia e rode a suite completa. Reverta a fatia se houver regressao.

## Test Purge

1. Rode a mesma suite pelo menos 3 vezes antes e depois, no mesmo ambiente. Compare mediana, pior tempo, falhas, pulos e testes efetivos. Isole instabilidade antes de concluir.
2. Proteja os bons testes (good tests) de contrato, regressao, integracao, bordas e erros. Mapeie cada assercao candidata a outra que cubra o mesmo comportamento.
3. Reintroduza o defeito em copia isolada. O substituto deve falhar sozinho e passar com a correcao. Sem essa contraprova, mantenha o teste mesmo com cobertura de linhas identica.

## CI Win

- Compare antes → depois no mesmo executor, matriz, carga e estado de cache. Separe duracao do caminho critico de minutos somados dos executores. Preserve verificacoes e plataformas.
- Estime 30 dias por tarefa: (minutos por execucao antes − depois) × execucoes observadas em 30 dias. Some os deltas e explicite premissas. Sem frequencia, reporte apenas o delta unitario.

## 10x Win Hunt

- Meca o gargalo dominante e fixe carga, resultado esperado e limites de memoria e qualidade. Teste uma hipotese por rodada, alternando referencia e variante ao menos 3 vezes cada.
- Calcule a razao entre medianas (tempo anterior / novo ou vazao nova / anterior). So declare 10x se medido acima do ruido, com resultado equivalente e limites respeitados.
- Pare ao atingir a meta, na primeira rodada sem melhora ou no teto do modo. Preserve a melhor versao comprovada, inclusive quando for a original.

## Prova de pronto

- Registre escopo, exclusoes, comandos, antes/depois, contraprova, objecoes da defesa e como desfazer.
- Marque cada verificacao com PASSOU, FALHOU ou NAO_MEDIDO. Separe estimativas de medidas e nao proponha PR vazio.
