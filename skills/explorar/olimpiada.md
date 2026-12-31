# Olimpíada — medir capacidade, não contar execuções

Use quando a questão for a capacidade de resolver uma família de tarefas ou a existência de lacunas do método. Não use um desafio conhecido para inferir desempenho geral.

## Contrato e execução

1. Antes de entregar o desafio, defina competências e classe de risco, entradas, resultado e efeitos proibidos; fixar casos abertos, oráculo externo, pesos, denominador, gates eliminatórios, cargas representativas e rodadas. Reserve casos novos (holdouts) no espaço do árbitro. Não entregue entradas ou respostas reservadas aos autores; registre se a inacessibilidade técnica foi demonstrada ou se houve somente reserva procedimental.
2. Exija a mesma tarefa e limites comparáveis dos concorrentes; registre modelo, modo, recursos, ferramentas, orçamento e tentativas realmente disponíveis. Quando não houver alternativa comparável, use uma referência explícita (mesmo ingênua); não atribua diferença causal ao método/modelo.
3. Faça os concorrentes trabalhar em cópias distintas, com a mesma base identificada e não compartilhe as respostas entre autores. Congele candidatos antes dos holdouts. Sem separação comprovável, denomine "ensaio ilustrativo", nunca disputa cega. Reserva procedimental não permite afirmar isolamento técnico; nem isolamento garante anonimato do autor perante o árbitro.
4. Árbitro valida pela entrada pública, recalcula saída esperada fora da candidata e mostra ao menos um controle discriminante. Compare casos válidos, limites, ausência, entradas inválidas, erro e invariantes que não podem piorar. Não conte uma família como aprovada se houver cenário crítico faltante.
5. Registre por competência o denominador declarado, aprovados, falhas, ausentes, tempo/custo observado e motivo de cada falha material. Nota parcial não é nota do total; resultado de casos amostrados não mede competência universal. Pare pela regra comum.
6. Organize o mapa de lacunas: requisito não conhecido, implementação, dados, teste fraco, prova ou processo. Se uma regra existente foi ignorada, qualifique a adoção antes de criar outra. Se houver bug observado, use a rota de correção/Errata separadamente, sem modificar o produto durante a exploração.

**Saída:** placar auditável por competência, baseline/candidatos, holdouts, controle negativo, limites e próximo desafio independente. Veja [exemplos](exemplos.md).
