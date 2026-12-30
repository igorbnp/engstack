# Ciclo de melhoria (quando repeticao deliberada traz valor)
Nao e exigencia para correcao trivial. Aplique skills/perfis pertinentes; nao crie um novo motor para cada tarefa.

## Contrato antes da medicao
- Objetivo, hipotese, efeito proibido e responsavel pela eventual aprovacao.
- Baseline fixada (fonte/revisao), alvo, ambiente, casos, entradas e versao do criterio; diferenciar exploracao de confirmacao independente.
- Gates obrigatorios nao compensaveis. Para cada metrica: unidade, direcao, meta, delta minimo material e regressao maxima admissivel por passo e cumulativa frente a base inicial. Ausente = NAO_MEDIDO, nao zero. A regressão vale só para a proteção (guardrail), não para a métrica primária: a primária decide por ganho e delta; o guardrail reprova (regressão acima do limite) ou deixa inconclusivo.
- Limite de rodadas, tempo/recursos e tentativas, paciencia sem ganho, parada antecipada/bloqueios. Decida como tratar a meta cruzada abaixo do delta (ex.: inconclusiva ate nova prova).
- Papel autor, revisor distinto quando risco justificar, decisao do responsavel separada de qualificacao tecnica.

## Rodada
1. Selecione melhor referencia conhecida; declare uma hipotese concreta e preserve essa referencia.
2. Produza candidato isolado. Modifique somente as variaveis da hipotese ou declare fatores confundidores.
3. Execute prova real mesma tarefa/casos/ambiente, inclua contraprova discriminante. Registre fonte, comando, saida, valores brutos, artefato/hash, limites; prova nova por tentativa (artefato comum pode ser compartilhado).
4. Compare: gate obrigatorio vermelho/regressao acima do limite → rejeitar. Ausencia, incompatibilidade, ganho abaixo do delta ou discordancia relevante → inconclusivo. Ganho demonstrado sem perda proibida → candidato tecnicamente elegivel, nao aprovado automaticamente.
5. Preserve o melhor conhecido; registre rejeitados e inconclusivos. Meta, plato, orcamento, bloqueio ou cancelamento encerram. Retry transitório conta no orçamento. Não avalie/execute nova rodada após parada; auditoria retrospectiva pode ler registros existentes.
6. Se sobrar incerteza, registre limitacoes e proxima hipotese; nao altere a regua depois de observar os resultados. Mudanca da regua inicia nova serie.

## Evidencia de aprendizado
- Problema real, RED/GREEN, contraprova, delta, novo contexto independente quando generalizar, custo/overhead, limites e revisao. Se o resultado ja era coberto por regra ignorada, melhore o uso/prova em vez de duplicar a regra. Ver [ensaio sintetico](ciclo-melhoria.md).
