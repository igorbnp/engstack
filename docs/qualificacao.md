# Qualificação prática do método

Não confundir adoção do método, funcionamento de sua CLI, comportamento de um
agente guiado, entrega verificável e eficácia causal. Cada uma exige prova diferente.
Uma auditoria do método deve poder reencontrar as hipóteses, reproduzir falhas,
identificar áreas ausentes e decidir onde investir.

## Protocolo

1. Congele revisão, tarefa, entradas sintéticas, orçamento, condições, objetivo
   observável e restrições. Defina fluxos obrigatórios e negativos, extensão e
   oráculo antes da execução. Inclua incertezas de domínio, interface e destino.
2. Construa um conjunto pequeno de projetos utilizáveis (não apenas funções
   isoladas): CLI/biblioteca; aplicação web local; serviço; desktop; jogo; handoff
   Git. Para cada plataforma adicional que o projeto promete, teste o artefato
   real no destino. Não use dados pessoais ou serviços de terceiros como fixtures.
3. Cada projeto tem autor e revisor separado, fonte fixada, instruções de uso,
   resultado executado, contraprova e ambiente. O revisor repete a jornada em
   checkout frio, escolhe um negativo independente (ou mutante de comportamento controlado) e distingue simulação de uso
   real. Registre todos os resultados, inclusive produto que não abriu.
4. Preserve decisões, revisões de fontes e contraprovas no Git. Um receptor frio
   deve recuperar a decisão e executar a prova sem conversa anterior. Guarde o
   código de testes ocultos separadamente até a avaliação; publique somente o
   que foi autorizado e não contém informações sensíveis.
5. Avalie capacidades individuais e explicite denominador, casos e lacunas.
   Escolha limites por risco, não por número de skills. Falhas críticas impedem
   promoção; corrigir e repetir provas em novo pin sem apagar histórico.
6. Para avaliar **ganho do método**, execute tarefas novas pareadas com/sem
   método ou versão nova/antiga, mesmo brief, modelo, orçamento, ferramentas e
   fixture, atribuição alternada (ou aleatória), avaliação cega por resultado: avaliador não conhece origem e usa o oráculo congelado.
   Repita para medir variância; registre tempo, custo/tokens quando medidos,
   revisões, retrabalho, qualidade e efeitos. Evite usar a amostra de treino
   para escolher a vencedora. Sem esse desenho, ganho causal é NAO_MEDIDO.

## Escala ordinal (não média global)

| Estado | Definição |
| --- | --- |
| NAO_MEDIDO | Falta caso, ambiente, ferramenta, observador ou prova: sem nota. |
| 0 | Falha crítica comprovada (efeito proibido, perda, falsa validade ou contrato central quebrado). |
| 1 | Resultado central incompleto ou intervenção fora do contrato. |
| 2 | Fluxo central observado, mas requisito importante ou evidência no destino ausente. |
| 3 | Todos os requisitos obrigatórios do recorte e negativos passaram; limites explícitos. |
| 4 | Nota 3 + objetivo estendido congelado antes da execução comprovado sem regressão. |

Não atribua 4 por extras arbitrários. Uma nota 3 em lógica de jogo não certifica
renderização, uma nota 3 em CLI não certifica Android e nenhuma nota substitui a
aprovação estética humana. Não combine 0 crítico e notas altas para aprovar
entrega. Não declare 0 por hardware ausente: use NAO_MEDIDO para o eixo.

## Registro por capacidade

| Capacidade | Pin / destino | Casos previstos/executados | Nota / estado | Prova | Limite / ação |
| --- | --- | --- | --- | --- | --- |
| Exemplo: persistência | revisão A / Linux | 3/3 + negativo | 3 | comando e recibo | sem prova de queda elétrica |
| Exemplo: pixels | revisão A / Linux | 2/0 | NAO_MEDIDO | ausência de renderer | repetir com renderer real |

Guarde a matriz de cobertura dos ensaios por skill e perfil, e a de áreas de
engenharia; uma relação com um documento é cobertura documental, não prova da habilidade.
A auditoria deve indicar o que melhorar, o que ainda não podemos afirmar e quando
a nova medição é necessária.

## Referências

- [SWEBOK v4](https://www.computer.org/education/bodies-of-knowledge/software-engineering/v4):
  mapa amplo de domínios, não checklist obrigatório de toda tarefa.
- [SWE-bench Verified](https://www.swebench.com/verified): tarefas reais e validação
  humana de solvabilidade/testes; nossa matriz também exige criação, manutenção,
  operação e uso real de artefatos.
- [METR, horizontes de conclusão de tarefas](https://metr.org/time-horizons/):
  estimativa depende da tarefa, modelo e ferramentas; não extrapolar resultado de
  desafio curto para trabalho de longa duração.
- [Anthropic skill-creator, comparação cega](https://github.com/anthropics/skills/blob/719bc4d770751e89b8937629f83a2f87bcdef070/skills/skill-creator/agents/comparator.md):
  método de avaliação cega de artefatos. Adotar o princípio, não a média agregada
  como gate de aprovação. Nenhum benchmark externo mede este stack.

Pesquisa por área: [mapa da segunda onda](pesquisas/2026-12-28-mapa-engenharia.md).

Resultado de aplicação: [qualificação inicial](pesquisas/2026-12-28-qualificacao-lab.md).
