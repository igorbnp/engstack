---
name: enxugar
description: Otimiza codigo, testes, CI e o fluxo completo da Casa. Mede tempo, tokens e custo por entrega aceita, com contraprova de qualidade.
---

# Enxugar

## Quando usar

- Para refatorar preservando comportamento, reduzir manutencao ou investigar um gargalo medido.
- Para otimizar a Casa, o trabalho dos agentes ou o tempo ate a entrega, use o [fluxo de ponta a ponta](fluxo.md). Cubra da rota a revisao e ao retrabalho. Localize a etapa dominante antes de escolher um corte.
- Para um gargalo local, use apenas os modulos pertinentes abaixo. Para ajuste de inferencia, use [otimizar-ia](../otimizar-ia/SKILL.md).

## Quando NAO usar

- Para cumprir cota de linhas removidas, silenciar falhas, mudar contrato publico ou apagar dados.
- Em repositorios em construcao ativa ou com arquitetura/UI em movimento rapido (nesses casos, restrinja-se a auditoria pontual de perda de dados ou seguranca).
- Sem referencia reproduzivel, limite-se ao inventario e declare o que falta medir.

## Camada 0 e delegacao

**Triagem local** — Prefira ferramentas deterministicas ja disponiveis no projeto (`ruff`, `vulture`, `knip`) antes de escrever um analisador AST proprio. Resuma achados estaticos, baseline de testes, flakes e tempos de CI/runtime em um digest enxuto.

Para escolha de modelo, nivel de esforco e delegacao, siga [orquestrar](../orquestrar/SKILL.md).

Em contexto limpo, o revisor independente tenta refutar o ganho e defender cada item. Sem ele, registre a pendencia e nao promova o corte.

## Fase 0 e modos

Fixe revisao, escopo permitido, exclusoes, metricas, contratos e orcamento cumulativo. Na Camada 0, liste arquivos rastreados elegiveis, referencias e resultados iniciais. Gere um digest por candidato com local, evidencia, risco e comando de reproducao. Exclua segredos e dados pessoais.

- **Modo Economico** (padrao) — Fase 0 → digest → revisao cetica. Aprofunde apenas candidatos sustentados por evidencia, em ate 15 minutos e uma rodada.
- **Modo Cota Abundante / Local** — com cota perto de resetar ou IA local/gratuita, distribua tarefas mecanicas em fatias disjuntas para varredura ampla. Agrupe duplicatas por causa, limite a 30 minutos ou 3 rodadas, o que vier primeiro.
- Nos dois modos, pare se nao houver progresso. Aplique o filtro cetico antes de abrir PR. Descarte ruido de estilo, suspeitas sem prova e trocas de complexidade sem beneficio.

## Slop Audit 100% + advogado de defesa

1. Concilie o inventario com os arquivos examinados. Informe examinados/total e lacunas. So declare 100% com o denominador completo.
2. Cruze busca textual, referencias estruturais, pontos de entrada e testes para identificar codigo morto, duplicacao e abstracoes sem uso.
3. Para uma integracao antiga, confira entrada, registro, instalador, hooks, servicos e instrucao global. Separe arquivos rastreados de instalacoes locais. Confirme propriedade e preserve dados unicos. Remocao local exige escopo autorizado, simulacao, recuperacao e verificacao de ausencia com controle positivo do substituto.
4. O advogado procura consumidores externos, reflexao, registro por efeito colateral, compatibilidade e caminhos de erro. Na duvida, preserve.
5. Remova uma causa por vez. Compare a saida e os erros com a referencia e rode a suite completa. Reverta a fatia se houver regressao.

## Test Purge

1. Rode a mesma suite pelo menos 3 vezes antes e depois, no mesmo ambiente. Compare mediana, pior tempo, falhas, pulos e testes efetivos. Isole instabilidade antes de concluir.
2. Proteja os bons testes (good tests) de contrato, regressao, integracao, bordas e erros. Mapeie cada assercao candidata a outra que cubra o mesmo comportamento.
   Se a expectativa vier da propria implementacao ou mock, exija oraculo independente ou perturbacao localizada de predicado em copia isolada, sem tocar em producao.
3. Reintroduza o defeito em copia isolada. O substituto deve falhar sozinho e passar com a correcao. Sem essa contraprova, mantenha o teste mesmo com cobertura de linhas identica.

## CI Win

- Compare antes → depois no mesmo executor, matriz, carga e estado de cache. Separe duracao do caminho critico de minutos somados dos executores. Preserve verificacoes e plataformas.
- Estime 30 dias por tarefa: (minutos por execucao antes − depois) × execucoes observadas em 30 dias. Some os deltas e explicite premissas. Sem frequencia, reporte apenas o delta unitario.

## 10x Win Hunt

- Meca o gargalo dominante e fixe carga, resultado esperado e limites de memoria e qualidade. Em experimentos concorrentes no mesmo executor, aplique a admissao e folga de [orquestrar](../orquestrar/SKILL.md); controle a concorrencia para que pressao de RAM/CPU/disco nao confunda comparacao de desempenho ou provoque retrabalho caro. Teste uma hipotese por rodada, alternando referencia e variante ao menos 3 vezes cada.
- **Alavancas prioritarias antes de micro-otimizar:** (1) subprocessos repetidos em loops/testes (mover combinacoes internas para chamada em processo mantendo provas ponta a ponta pela CLI, ou agrupar chamadas Git/I/O em lote); (2) buscas quadraticas (`in lista`, `realpath`/stat repetido dentro de loop -> particao linear, `set` ou pre-calculo); (3) leituras redundantes de disco/SQLite (projecao minima de colunas e hashing em streaming); (4) esperas independentes em rede/servico (concorrencia limitada com timeout explicito).
- Calcule a razao entre medianas (tempo anterior / novo ou vazao nova / anterior). So declare 10x se medido acima do ruido, com resultado equivalente e limites respeitados.
- Se o ganho estiver perto do ruido ou exigir complexidade permanente, aplique o delta minimo material e os limites cumulativos do [contrato de ciclo](../../docs/provas/ciclo-contrato.md).
- Pare ao atingir a meta, na primeira rodada sem melhora ou no teto do modo. Preserve a melhor versao comprovada, inclusive quando for a original.

## Prova de pronto

- Registre escopo, exclusoes, comandos, antes/depois, contraprova, objecoes da defesa e como desfazer.
- Marque cada verificacao com PASSOU, FALHOU ou NAO_MEDIDO. Separe estimativas de medidas e nao proponha PR vazio.
