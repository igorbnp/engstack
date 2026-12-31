---
name: otimizar-ia
description: Comparar e otimizar IA local, motores, quantizações e agentes com controle de qualidade, tempo até a entrega validada, proteção do hardware e destilação de sessão.
---

# Otimizar IA

## Quando usar

- Ajuste de modelos locais, quantizacao, parametros de inferencia, prompts ou destilacao de fluxos bem-sucedidos para modelo menor/local.
- Auditoria de compute, chamadas de ferramentas e falhas recorrentes de agentes.

## Quando NAO usar

- Para codigo, CI ou otimizacao do fluxo de entrega inteiro, comece por [enxugar](../enxugar/SKILL.md). Use o fluxo 4 abaixo para detalhar o custo dos agentes.
- Otimizacao no escuro sem metrica de linha de base nem avaliacao de qualidade.

## Fluxo 1 — Hill-climbing cientifico (`inference-optimisation-skill`)

1. **Defina a decisão antes do teste.** Fixe tarefas prioritárias, critérios de aceite e de regressão, orçamento, piso de velocidade, limites físicos e motivo para parar. Registre o perfil em uso e como restaurá-lo. Priorize segurança, qualidade e depois tempo até entrega validada, incluindo retrabalho.
2. **Pesquise os candidatos.** Verifique fontes primárias, versões, formatos, kernels e suporte real de cada motor no hardware alvo. Compare autores, calibração, tipos por tensor e tamanhos vizinhos que caibam com margem. Uma quantização maior pode ser mais rápida. Mesmo nome de quantização não garante pesos iguais. Confira revisão, tamanho e SHA-256 de cada parte contra a origem.
3. **Isole a montagem.** Use diretório, perfil, cache e porta locais separados. Confira tokenizer, template, PLE, MTP, perfil de especialistas, projeção visual e flags efetivas nos logs. Registre arredondamentos, conversões, fallback e camadas em CPU. Uma adaptação que inicia ainda precisa de prova funcional. Preserve o perfil diário.
4. **Proteja o hardware.** Antes de cada carga, confira uso concorrente, RAM, VRAM, disco, paginação e temperatura. Defina reservas e cortes explícitos para a máquina. Use vigia independente da requisição, prazo e sinal de parada. Interrompa o grupo do ensaio se faltar margem ou telemetria. Invalide a rodada incompleta, registre o motivo e deixe esfriar. Reduza a carga para repetir. Nunca relaxe o limite para obter uma nota.
5. **Faça triagem barata.** Separe partida fria, aquecimento e geração estável. Use prompts representativos e verifique coerência, parada e formato. Se ficar abaixo do piso acordado (por exemplo, 30 t/s), investigue apenas ajustes plausíveis e seguros. Sem perspectiva de atingir o piso, encerre e marque qualidade ampla como `NAO_MEDIDO`.
6. **Mude uma variável por vez.** Compare os mesmos casos pareados. Alterne controles em blocos A–B–B–A, repita com recarga e registre ruído. Fixe contexto, cache, semente, amostragem, ordem e limites. Faça uma comparação com orçamento igual e, separadamente, outra com o melhor perfil seguro de cada candidato. Mudanças simultâneas permitem concluir sobre o conjunto.
7. **Aplique a bateria em etapas.** Siga o [protocolo de avaliação](avaliacao.md). Use a seleção curta para decidir quem avança. Reserve o projeto completo, contexto longo, visão e repetições para finalistas e capacidades relevantes. Antes de promover, exija validação em casos novos, contexto representativo, qualidade preservada e ganho repetível acima do ruído.
8. **Encerre e limpe.** Confirme processos do ensaio encerrados, portas livres e perfil original intacto. Preserve evidências, instruções para reproduzir e pesos de origem autorizados. Remova só derivados identificados e reproduzíveis por meio da rotina de limpeza do ambiente.

Para IA local, reaproveite medições compatíveis e investigue apenas a falha que muda a decisão. Para medir uma partida ou conferir uma resposta, siga o [roteiro de partida e correção seletiva](partida-e-correcao.md). Separe verificação dos pesos, carga e primeira resposta. Repita a partida depois de conversar. Preserve a variante exigida, verifique os componentes efetivamente usados e compare revisão cega, nova tentativa e ferramenta com critérios independentes.

## Fluxo 2 — Destilacao de sessao boa (`skill-distill`)

1. Selecione uma sessao comprovadamente boa (`proof` verde e baixo retrabalho).
2. Remova passos mortos, tentativas descartadas e dados pessoais/segredos.
3. Extraia apenas: pre-condicoes, sequencia minima de decisoes, padroes reutilizaveis e criterios de parada.
4. Teste a receita compacta no **modelo local/barato** em casos novos (fora da sessao original) e compare taxa de sucesso.

## Fluxo 3 — Higiene de contexto, regras e execucoes longas

Antes de ajustar o modelo, meça a **primeira requisição** de uma sessão limpa, local ou por API, com pedido mínimo fixo e sem ferramentas executadas. Separe retomada, resumo e primeira chamada após compactação. Repita com cache frio e quente. Use os contadores da requisição inteira. Para atribuir parcelas, varie uma fonte por vez em cópia isolada. Confira instruções globais e do projeto, duplicatas, catálogo de skills, esquemas de ferramentas e MCP, memória, histórico e anexos. Estimativas pelo tokenizer não são a fatura. Registre o resíduo sem atribuição.

Use o [cálculo offline](../../ferramentas/qualidade/abertura.py) com metadados agregados. Na raiz do projeto, importe `medir` de `ferramentas.qualidade.abertura`. Informe entrada, leitura de cache, gravação, convenção e tarifas por milhão nessa ordem. Use categorias disjuntas e confira a documentação do provedor. Em `total` o cache já está incluído. Em `nova` ele é adicional. Não some raciocínio já contado na saída. Se houver várias tarifas, separe por faixa. Com dados faltantes ou regra incompatível, custo `NAO_MEDIDO`. Não presuma cache gratuito.

Exemplo fictício. `medir(15000, 12000, 0, "total", ("10", "1", None))` custa 0,042 de entrada. Encurtar para 8 mil sem cache custa 0,080. Compare o custo por entrega aceita incluindo chamadas auxiliares, gravações, releituras, saída e tentativas. No local, compare também tempo até o primeiro token, geração e memória. Preserve o prefixo estável e teste recuperação sob demanda. Rejeite o corte se perder regras, ferramentas, correções, qualidade ou apenas deslocar custo para turnos seguintes. Use casos reservados e registre a contraprova do fluxo 4.

1. **Poda de regras obsoletas**: ao trocar de geracao de modelo, revise instrucoes defensivas antigas em `AGENTS.md`/prompts removendo uma de cada vez em casos pareados — regras criadas para contornar limites antigos frequentemente degradam modelos novos.
2. **Teto de contexto e degrau de custo**: conte tokens antes de despejar repositorios ou logs grandes (ex.: degrau de preco em janelas longas); exclua primeiro lockfiles, codigo gerado, fixtures de teste, builds e minificados.
3. **Execucoes longas/persistentes**: rode apenas em branch ou clone isolado, com teto de custo/tempo e **linha de chegada verificavel por teste** (nunca instrucao aberta sem oraculo). Exija registro das tentativas para aproveitar a evidencia em caso de falha.

## Fluxo 4 — Auditoria de Compute, Tool Calls e Eval de Falhas (Agentes e IAs Locais)

1. **Extracao deterministica local**. Use script local somente leitura em metadados autorizados de `statev2.sqlite` ou equivalente. Inspecione o esquema e selecione apenas campos permitidos (categoria de ferramenta, duracao, contagens de tokens, cache, codigo de saida e tentativas). Nunca leia mensagens, argumentos, saidas brutas, segredos ou PII. Sem campos seguros, marque NAO_MEDIDO.
2. Fixe janela, versao e classe de tarefa. Agrupe eventos por tarefa e etapa, descarte duplicatas e exporte apenas agregados. Separe o resultado final verificavel (outcome) da trajetoria (trace). Meca custo acumulado ate sucesso ou abandono, discriminando retries e crescimento de contexto. Inclua falhas no custo por tarefa aceita.
3. **[COMPUTE WINS]**. Ordene por tempo de prefill e tokens de entrada nao reutilizados. Em **IAs locais**, cada retry, shell picado ou erro de quoting/encoding pode exigir novo prefill completo se o cache nao for reaproveitado. Meca acertos de cache e latencia antes de atribuir economia a um contexto menor.
4. **[TOOL CALL WINS]**. Conte chamadas, retries e falhas por categoria. Teste agrupar leituras independentes, passar argumentos estruturados e fixar UTF-8. Antes de devolver dados ao modelo, filtre, agregue e pagine por script local. Preserve erros por etapa, avisos de truncamento e confirmacoes de escrita. Compare chamadas e tempo total sob os mesmos casos.
5. **Antes de editar `AGENTS.md`, skills ou tools**, converta uma falha real em fixture sintetica minima com entrada, ambiente, comando, limite e resultado esperado. Exemplo: caminho com espaco e acento deve chegar como um argumento intacto. Um verificador deterministico compara os argumentos recebidos, efeito e codigo de saida. Confirme que rejeita a falha original e aceita o controle.
6. Repita o mesmo eval em qualquer agente autorizado pelo dono (Codex, Claude ou IA local; a revisao independente de PR ja e autorizada), com ferramentas e orcamento equivalentes. Altere uma variavel, repita em casos reservados e registre acertos/total, custo e regressoes por agente. Descarte ganhos que reduzam qualidade.
   Para medir confiabilidade, fixe `k` antes do eval. Reporte `pass@1` (casos com sucesso na primeira tentativa/total de casos) e `pass^k` (casos com sucesso em todas as `k` repeticoes independentes/total de casos avaliados `k` vezes). Nunca eleve a media a `k`.

## Prova de pronto

Para cada fluxo aplicado, apresente a evidencia correspondente.

- Auditoria com agregados sanitizados, eval antes/depois e taxa de sucesso por agente.
- Tabela com baseline, variavel alterada, controles intercalados, pico de memoria e resultado no gate de contexto longo.
- Entregue comparativo por perfil com acertos e falhas pareados, tempo, t/s, raciocínio, retrabalho, margens físicas, lacunas de medição e decisão por uso. Declare limitações, inclusive sensores ausentes e casos reutilizados.
- Cobertura documental nao demonstra competencia. Ganho causal de metodo/modelo exige comparacao controlada em tarefas ineditas, mesmo criterio de aceite e avaliacao independente.
- Qualquer ganho reportado sem execucao comparavel fica marcado como `NAO_MEDIDO`.
- Para o fluxo 2, receita destilada validada em ao menos um caso novo no modelo alvo.
