---
name: auditar
description: Auditoria completa de projeto, sistema ou processo a partir de um unico pedido, com lista fechada do que existe, veredito de valor por peca, uso real medido, lacunas e plano unico.
---

# Auditar

Auditar é responder **se cada peça serve ao que o dono quer**, o que melhorar, criar, mudar ou remover e o que falta. Achar defeito técnico é só uma parte. Um pedido amplo do dono já vale para todas as etapas abaixo.

## Quando usar

- Quando pedirem para auditar, avaliar por inteiro, achar o que melhorar ou dizer o que falta em algo que já existe.

## Quando NAO usar

- Revisão de uma mudança, diff ou PR: use [revisar](../revisar/SKILL.md).
- Defeito único já conhecido: reproduza e corrija com [provar](../provar/SKILL.md).

## Antes

1. Escreva em separado **objetivo**, **limites** e **exemplos citados**. Exemplo mostra interesse; não reduz nem define o escopo.
2. Gere por comando a lista de tudo o que existe no alvo. Essa lista é o denominador: sem ela, "auditei tudo" não quer dizer nada.
3. Descubra o que o dono realmente pede: leia os pedidos recentes e conte os temas que voltam. Pedido repetido aponta peça que falta ou que não funciona.
4. Fixe a revisão examinada e o que o dono excluiu. Dúvida que não bloqueia vira suposição declarada.

Para montar a lista, passe por estas camadas e marque `N/A` com motivo onde não couber:

| Camada | O que entra |
|---|---|
| O que existe | arquivos, comandos, serviços, integrações, dados, ramos, trabalho sem commit |
| Onde roda | cada máquina, cada ferramenta de IA e o que ela carrega ao abrir, contêineres, volumes, tarefas agendadas, inicialização, versões |
| Como se trabalha | instruções, skills, fluxos, papéis, revisão, memória, automações |
| O que se promete | cada afirmação da documentação, uma a uma |
| O que custa | tempo, tokens, espaço, dinheiro, passos manuais |
| O que se perde | cópias, segredos, dado pessoal, o que só existe num lugar |
| O que sobra | morto, repetido, sem uso, sem dono, apontando para lugar que não existe mais |
| O que falta | fluxo sem fim, passo que sempre depende do dono, aviso que ninguém resolve, automação ausente |
| As ideias por trás | premissas, decisões antigas, propostas pendentes, inclusive as do dono |

## Durante: cinco perguntas para cada parte

1. **Funciona?** Use de verdade, com entrada boa, ruim e ausente. Defeito só conta como confirmado com reprodução. Se o achado parece forte demais, desconfie primeiro do seu teste.
2. **A prova prova?** Quebre algo de propósito, em cópia, e veja se o alarme toca. Teste verde sobre código quebrado é um achado.
3. **Alguém usa e segue?** Procure uso real. Se a promessa for "melhora o trabalho", compare com e sem.
4. **Deveria existir?** Que problema resolve, quanto custa e qual a alternativa mais simples. Vale para as ideias do dono e para as suas. Manter, melhorar, somar, fundir e remover têm o mesmo peso.
5. **Quem precisa saber, sabe?** Escolha decisões recentes do dono e procure cada uma no texto que os agentes recebem ao abrir. Decisão que só está numa conversa, num relatório ou num PR parado não chegou.

Feche cada peça com um veredito: **manter, melhorar, fundir, remover ou criar**, com a evidência ao lado. Pouco uso sozinho não justifica remover; muito uso sozinho não prova que ajuda.

Cada item da lista recebe: lido, executado, achado ou "nada encontrado", e a evidência. Achado grave é repetido por quem não o encontrou. A auditoria não altera o alvo.

### O histórico é prova

- Conte nos registros, só para consulta, o que falha e em quantas conversas, sem expor conteúdo privado. Leia uma amostra: saída com erro nem sempre é defeito.
- Separe antes e depois da última mudança grande; a média mistura problema já resolvido com problema vivo.
- Erro que se repete apesar de já existir regra escrita pede conserto na causa, não mais texto.
- Antes de alarmar sobre perda, procure a cópia em todas as máquinas e compare a revisão.

| Parece auditoria | É auditoria |
|---|---|
| "Os testes passam" | "Troquei `<=` por `<` no cálculo de prazo e 40 testes continuaram verdes" |
| "A documentação está boa" | "Rodei os 12 comandos do README; o 7º falha num clone novo" |
| "Sugiro acrescentar uma skill de X" | "Ninguém abriu a skill Y em 40 tarefas; proponho fundi-la em Z" |

Os casos acima só ilustram o tipo de evidência. Não procure por eles; procure o que o seu alvo tem.

Interrompa só por risco urgente ou bloqueio. Junte as perguntas no fim. Chamar outras IAs gasta cota do dono: só com autorização dele, que não se estende de uma IA para outra. Sem ela, trabalhe sozinho e marque como `NAO_MEDIDO` o que exigiria outro olhar.

## Só termina quando

- a lista fecha sem item em branco; o que não deu para medir traz o motivo e o que falta para medir;
- os achados graves foram repetidos;
- o alvo foi comparado de novo com o estado atual, pois pode ter mudado;
- as propostas foram contestadas, e as derrubadas saíram. Em alvo grande ou arriscado, por quem não as escreveu; em alvo pequeno, a autocrítica declarada basta.

Se o orçamento acabar antes, diga "auditoria parcial" e liste o que ficou aberto.

## Prova de pronto

- Um resultado só, em linguagem que o dono entende, nesta ordem: conclusão; tabela por área com veredito e ação; o que falta; plano único em ordem; e só as decisões que são mesmo do dono. O detalhe técnico vai para um arquivo.
- As propostas trazem teste de aceite; a lista de defeitos não substitui o veredito.
- Cobertura em números: itens na lista, examinados, executados e abertos. Medida de outra rodada leva a data.
- Nenhuma ação fora da autorização dada; propor não é aplicar.
