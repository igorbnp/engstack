---
name: otimizar-ia
description: Hill-climbing cientifico de IA local (1 variavel, controles intercalados, teto de memoria, gate de contexto longo) e destilacao de sessao, auditoria de custos e eval de falhas de agentes.
---

# Otimizar IA

## Quando usar

- Ajuste de modelos locais, quantizacao, parametros de inferencia, prompts ou destilacao de fluxos bem-sucedidos para modelo menor/local.
- Auditoria de compute, chamadas de ferramentas e falhas recorrentes de agentes.

## Quando NAO usar

- Para codigo, CI ou otimizacao do fluxo de entrega inteiro, comece por [enxugar](../enxugar/SKILL.md). Use o fluxo 4 abaixo para detalhar o custo dos agentes.
- Otimizacao no escuro sem metrica de linha de base nem avaliacao de qualidade.

## Fluxo 1 — Hill-climbing cientifico (`inference-optimisation-skill`)

1. **Linha de base medida**: registre hardware, versao do runtime, tamanho de contexto, memoria (VRAM/RAM), latencia, throughput e qualidade atual.
2. **1 variavel por vez**: mude apenas um parametro por experimento (ex.: batch, contexto, quantizacao, flags de kernel, temperatura).
3. **Controles intercalados**: intercale repeticoes da configuracao de referencia (`A - B - A - B`) para isolar variacao termica, cache frio ou carga do sistema.
4. **Teto de memoria**: defina limite rigido de RAM/VRAM antes do teste; ultrapassou o teto ou provocou swap severo, descarte a variante.
5. **Gate de contexto longo**: antes de promover qualquer otimizacao de velocidade, teste qualidade e latencia em contexto longo representativo (nao apenas prompt curto).
6. **Decisao documentada**: promova somente ganhos acima do ruido que passam no gate de qualidade e memoria.

Para IA local, siga o [roteiro de partida e correção seletiva](partida-e-correcao.md). Separe verificação dos pesos, carga e primeira resposta. Repita a partida depois de conversar. Preserve a variante exigida, verifique os componentes efetivamente usados e compare revisão cega, nova tentativa e ferramenta com critérios independentes.

## Fluxo 2 — Destilacao de sessao boa (`skill-distill`)

1. Selecione uma sessao comprovadamente boa (`proof` verde e baixo retrabalho).
2. Remova passos mortos, tentativas descartadas e dados pessoais/segredos.
3. Extraia apenas: pre-condicoes, sequencia minima de decisoes, padroes reutilizaveis e criterios de parada.
4. Teste a receita compacta no **modelo local/barato** em casos novos (fora da sessao original) e compare taxa de sucesso.

## Fluxo 3 — Higiene de contexto, regras e execucoes longas

1. **Poda de regras obsoletas**: ao trocar de geracao de modelo, revise instrucoes defensivas antigas em `AGENTS.md`/prompts removendo uma de cada vez em casos pareados — regras criadas para contornar limites antigos frequentemente degradam modelos novos.
2. **Teto de contexto e degrau de custo**: conte tokens antes de despejar repositorios ou logs grandes (ex.: degrau de preco em janelas longas); exclua primeiro lockfiles, codigo gerado, fixtures de teste, builds e minificados.
3. **Execucoes longas/persistentes**: rode apenas em branch ou clone isolado, com teto de custo/tempo e **linha de chegada verificavel por teste** (nunca instrucao aberta sem oraculo). Exija registro das tentativas para aproveitar a evidencia em caso de falha.

## Fluxo 4 — Auditoria de Compute, Tool Calls e Eval de Falhas (Agentes e IAs Locais)

1. **Extracao deterministica local**. Use script local somente leitura em metadados autorizados de `statev2.sqlite` ou equivalente. Inspecione o esquema e selecione apenas campos permitidos (categoria de ferramenta, duracao, contagens de tokens, cache, codigo de saida e tentativas). Nunca leia mensagens, argumentos, saidas brutas, segredos ou PII. Sem campos seguros, marque NAO_MEDIDO.
2. Fixe janela, versao e classe de tarefa. Agrupe eventos por tarefa e etapa, descarte duplicatas e exporte apenas agregados. Separe o resultado final verificavel (outcome) da trajetoria (trace). Meca custo acumulado ate sucesso ou abandono, discriminando retries e crescimento de contexto. Inclua falhas no custo por tarefa aceita.
3. **[COMPUTE WINS]**. Ordene por tempo de prefill e tokens de entrada nao reutilizados. Em **IAs locais**, cada retry, shell picado ou erro de quoting/encoding pode exigir novo prefill completo se o cache nao for reaproveitado. Meca acertos de cache e latencia antes de atribuir economia a um contexto menor.
4. **[TOOL CALL WINS]**. Conte chamadas, retries e falhas por categoria. Teste agrupar leituras independentes, passar argumentos estruturados e fixar UTF-8. Antes de devolver dados ao modelo, filtre, agregue e pagine por script local. Preserve erros por etapa, avisos de truncamento e confirmacoes de escrita. Compare chamadas e tempo total sob os mesmos casos.
5. **Antes de editar `AGENTS.md`, skills ou tools**, converta uma falha real em fixture sintetica minima com entrada, ambiente, comando, limite e resultado esperado. Exemplo: caminho com espaco e acento deve chegar como um argumento intacto. Um verificador deterministico compara os argumentos recebidos, efeito e codigo de saida. Confirme que rejeita a falha original e aceita o controle.
6. Repita o mesmo eval em qualquer agente disponivel (Codex, Claude ou IA local), com ferramentas e orcamento equivalentes. Altere uma variavel, repita em casos reservados e registre acertos/total, custo e regressoes por agente. Descarte ganhos que reduzam qualidade.
   Para medir confiabilidade, fixe `k` antes do eval. Reporte `pass@1` (casos com sucesso na primeira tentativa/total de casos) e `pass^k` (casos com sucesso em todas as `k` repeticoes independentes/total de casos avaliados `k` vezes). Nunca eleve a media a `k`.

## Prova de pronto

Para cada fluxo aplicado, apresente a evidencia correspondente.

- Auditoria com agregados sanitizados, eval antes/depois e taxa de sucesso por agente.
- Tabela com baseline, variavel alterada, controles intercalados, pico de memoria e resultado no gate de contexto longo.
- Cobertura documental nao demonstra competencia. Ganho causal de metodo/modelo exige comparacao controlada em tarefas ineditas, mesmo criterio de aceite e avaliacao independente.
- Qualquer ganho reportado sem execucao comparavel fica marcado como `NAO_MEDIDO`.
- Receita destilada validada em ao menos um caso novo no modelo alvo.
