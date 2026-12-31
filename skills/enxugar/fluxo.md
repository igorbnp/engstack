# Tempo e custo por entrega aceita

Use este roteiro quando o alvo for o fluxo de trabalho. Para um ajuste de codigo isolado, basta medir o trecho afetado e provar o efeito no produto.

## Fixe a comparacao

Escolha casos representativos por classe e risco. Fixe antes do ensaio a revisao, o ambiente, o modelo, o esforco, as ferramentas, o estado de cache, o limite de tentativas, a meta de ganho acima do ruido e o criterio independente de aceite. Inclua casos de erro que a solucao deve rejeitar. Reserve casos ineditos para confirmar o ganho.

Compare uma variavel por vez, com copias isoladas e ordem alternada ou balanceada. Repita pelo menos tres vezes por variante e caso antes de alegar ganho. Para comparar Casa, Rapido e Livre, use tarefas equivalentes de baixo risco e um avaliador externo identico. Registre modo solicitado e efetivo. Nao atribua a Rapido uma execucao escalada para Casa. Livre so entra quando explicitamente solicitado, sem injetar o metodo na execucao. Preserve as exigencias do projeto em todos os modos.

## Localize o custo

Em agentes locais e APIs, meça a abertura e o custo até a entrega pelo [fluxo 3 de otimizar-ia](../otimizar-ia/SKILL.md#fluxo-3--higiene-de-contexto-regras-e-execucoes-longas). Separe entrada nova de cache já incluído.

Use apenas metadados autorizados, sem mensagens, argumentos, dados pessoais ou saidas brutas. Para cada etapa registre tempo de parede, espera, chamadas, falhas, repeticoes e tokens de entrada, cache e saida quando disponiveis. Separe etapas dispensadas por regra de observacoes ausentes (`NAO_MEDIDO`). Nao preencha lacunas com zero ou com tempo de outra tarefa.

| Etapa | O que testar | O que preservar |
| --- | --- | --- |
| Entrada e rota | Reclassificacoes e chamadas repetidas sem mudanca de efeito | Risco efetivo e escalonamento |
| Instrucoes, skills e perfis | Leituras repetidas e contexto fora do escopo | Contrato e regras aplicaveis |
| Memoria local | Consultas, volume recuperado e fichas usadas na decisao | Escopo, validade, quarentena e privacidade |
| Pesquisa e plano | Fontes repetidas, esperas e trabalho depois da regra de parada | Evidencia exigida pelo nivel e criterio de aceite |
| Delegacao e integracao | Fila, espera bloqueante, contexto duplicado e conflitos | Fronteiras de escrita e independencia |
| Implementacao e ferramentas | Chamadas, subprocessos, I/O, erros e novas tentativas | Resultado, efeitos proibidos e limites de recursos |
| Check, testes, provas e CI | Tempo por comando, matriz, cache e reexecucoes | Plataformas, testes negativos e prova valida para os mesmos insumos |
| Revisao, correcao e retrabalho | Rodadas, defeitos encontrados, reaberturas e repeticao de provas | Revisao exigida e defeitos que escaparam na janela fixada |
| Registros e entrega | Documentacao duplicada, recibos, publicacao e espera ate aceite | Rastreabilidade minima e verificacao da entrega |

## Corte de chamadas e contexto

- Ao validar coleta autorizada em lote de diff (ou apos mudanca de contrato/API), confronte caminhos, contagens e conteudo com controle independente. No uso normal, fixe base/head, revalide se mutavel, confira caminhos unicos, contagens, hunks e [paginacao](https://docs.github.com/en/rest/using-the-rest-api/using-pagination-in-the-rest-api)/[limites](https://docs.github.com/en/rest/pulls/pulls#list-pull-requests-files). Truncamento, erro ou divergencia: fallback autorizado ou `NAO_MEDIDO`, sem aceite.
- Deltas/eventos descobrem candidatos, nao provam cobertura integral. Reconcilie com inventario no fluxo existente; use sobreposicao temporal e dedup, nao avance checkpoint incompleto. Teste item fora da primeira pagina, [evento perdido](https://docs.github.com/en/webhooks/using-webhooks/handling-failed-webhook-deliveries)/duplicado e empate de timestamps.
- Compartilhe a coleta por referencia autorizada, com guardrails e crivo preservados. Caracteres/bytes medem volume, nao tokens ou latencia; sem medicao destes, `NAO_MEDIDO`.

## Decida com os dados

- Meca do pedido ao aceite ou abandono. Registre pausas humanas separadamente. Em paralelo, use inicio e fim reais para a latencia e a uniao dos intervalos para tempo ocupado. Some o trabalho dos agentes em coluna propria. Conte uma vez cada evento, inclusive tentativas descartadas. Para cache e inferencia, consulte [otimizar-ia, fluxo 4](../otimizar-ia/SKILL.md).
- Por etapa e modo, informe amostra, cobertura, media, mediana, pior tempo e falhas. Compare deltas pareados e dispersao. Para custo por entrega aceita, divida o consumo total das tarefas, inclusive falhas e abandonos, pelo numero de aceites. Calcule separadamente segundos, tokens e valor monetario com tarifa conhecida. Sem aceites, reporte a taxa zero e o quociente indefinido. Sem cobertura integral, explicite a parcela medida e marque o total afetado `NAO_MEDIDO`.
- Compare aceites/total, acerto na primeira tentativa, retrabalho e defeitos escapados por gravidade. Recuse economia que viole limites de qualidade, elimine uma prova exigida ou apenas desloque custo para outra etapa sem ganho final. Identifique o gargalo com evidencia, teste uma mudanca reversivel e aplique os limites de parada de [enxugar](SKILL.md).
- No registro existente, mostre por etapa a referencia, a variante, a diferenca, a qualidade, as lacunas e a decisao. Nao atribua ao metodo o tempo integral de execucao de uma tarefa.

**Contraprova de contagem.** Duas atividades de 0 a 8 s e de 3 a 10 s ocupam 10 s de parede e 15 s de trabalho. Se essa entrega foi aceita e outra falhou em 6 s, o custo foi 16 s por aceite e a taxa de sucesso foi 1/2. Se faltam tokens da falha, o custo total em tokens por aceite permanece `NAO_MEDIDO`.
