# Laboratório visual transversal — seis protótipos originais

**Objetivo:** dar ao EngStack exemplos reproduzíveis de decisões de estrutura visual, diferentes por disciplina, e demonstrar que uma imagem bonita ou um controle clicável não provam o efeito da tarefa. Não é um sistema de design genérico, uma implementação de produto, uma aprovação estética ou uma certificação de acessibilidade. Todo serviço, dado, nome de teste e ensaio são fictícios/originais. Nada é enviado a terceiros. O laboratório não depende dos projetos ou dados do usuário.

## Pares comparáveis

Cada par preserva o mesmo conteúdo, dados e tarefa central. O vocabulário visual é deliberadamente quase igual *dentro* do par, para comparar estrutura em vez da paleta; varia *entre* disciplinas conforme o propósito.

| Disciplina | A | B | Escolha por efeito esperado |
|---|---|---|---|
| Serviço público, inscrição fictícia | `01-inscricao-etapas`: uma pergunta por vez, progressão explícita, revisão anterior ao recibo | `02-inscricao-ficha`: ficha completa, resumo simultâneo, empilhamento no celular | A para diminuir decisões simultâneas e guiar novatos; B para visão global e revisão rápida. Não presumir que uma estrutura seja universalmente melhor. |
| Visualização científica | `03-campo-curvas`: linhas temporais, formas/traço distintos, eixo °C, referência didática, lacuna real sem interpolação, tabela exata expansível | `04-campo-matriz`: tabela de valores, anotação + e —, valor escolhido contornado; legenda sem depender de cor | A para ver tendência/descontinuidade; B para recuperar valores e conferir limiar exato. Em ambos, consultar Sul/18h declara ausência, não inventa 0. |
| Edição/leitura | `05-margem-leitura`: uma coluna, índice discreto e caderno revelado sob demanda | `06-margem-estudo`: índice, narrativa e caderno simultâneos no desktop; sequência linear responsiva no celular | A para leitura contínua sem distração; B para leitura de estudo com contexto e nota à vista. Ambas retornam ao trecho real, permitem cancelar/remover e explicitam que a nota dura só a sessão. |

Metas: serviço = completar, revisar e recomeçar inscrição inequívoca; ciência = distinguir tendência e leitura pontual, unidade, ausência e referência; leitura = manter legibilidade, nota e retorno ao contexto sem perda do rascunho submetido. A qualidade visual dessas metas exige julgamento e testes de pessoas; as provas automatizadas aqui qualificam apenas os efeitos e o layout medidos.

## Referências primárias e direitos

- Serviço: GOV.UK Design System [Question pages](https://design-system.service.gov.uk/patterns/question-pages/) e [Check answers](https://design-system.service.gov.uk/patterns/check-answers/) orientam separar perguntas, permitir revisão e não confundir confirmação com envio. [USWDS Form controls](https://designsystem.digital.gov/components/form-controls/) orienta controles e rótulos previsíveis. Referências de código e direitos: [govuk-frontend](https://github.com/alphagov/govuk-frontend) (MIT; conteúdo GOV.UK geralmente OGL 3.0 nas condições indicadas), [USWDS LICENSE](https://github.com/uswds/uswds/blob/develop/LICENSE.md) (CC0 com exceções/componentes de terceiros). Não há código/recursos importados.
- Ciência: [Nature Research Figure Guide](https://research-figure-guide.nature.com/figures/preparing-figures-our-specifications/), [ONS Line chart](https://service-manual.ons.gov.uk/data-visualisation/chart-types/line-chart) e [ONS Tables](https://service-manual.ons.gov.uk/data-visualisation/guidance/tables) justificam unidade, escala legível, tabela/curva conforme o trabalho; [W3C WAI Complex Images](https://www.w3.org/WAI/tutorials/images/complex/) fundamenta alternativa textual/exata e explicação da lacuna. Nenhuma figura ou dado publicado foi copiado; licenças de figuras/publicações não são presumidas.
- Editorial: [EPUB Accessibility 1.1](https://www.w3.org/TR/epub-a11y/) é referência para ordem de leitura e navegação, não prova que este HTML seja EPUB; [WCAG Reflow](https://www.w3.org/WAI/WCAG22/Understanding/reflow) e [Visual Presentation](https://www.w3.org/WAI/WCAG21/Understanding/visual-presentation) informam percurso linear, largura e espaçamento do texto. [Direitos WAI](https://www.w3.org/WAI/about/using-wai-material/). Nenhum texto das normas foi reproduzido.

Todo HTML, CSS, SVG, JS, frase literária e exemplo numérico do laboratório é criação original. Só fontes genéricas do sistema são usadas; nenhum arquivo de fonte, ícone, imagem, template ou biblioteca externa é redistribuído. As contribuições originais do laboratório são propostas sob a licença MIT do repositório; nenhuma licença é reivindicada para material referenciado. As referências são fundamentos de decisão, não código incorporado nem selo de conformidade.

## Reproduzir

Abra qualquer arquivo em `prototipos/` diretamente no navegador (autocontido). A geração é estável e usa apenas Python padrão. A prova automatizada requer Chromium e Playwright **já disponíveis** em uma instalação autorizada. Não instala nem consulta a rede externa.

```sh
python -B gerar.py
PLAYWRIGHT_PATH=/caminho/autorizado/playwright-core/index.mjs \
  CHROMIUM=/usr/bin/chromium node provas/testar.mjs
```

O servidor serve exclusivamente os seis HTML em loopback efêmero, fecha automaticamente, impede requisições externas, e o runner coloca o contexto offline **depois** de carregar o HTML. Os mutantes injetados apenas na resposta do teste bloqueiam `confirm`, `consult` ou `save`; não modificam os protótipos. Cada mutante deve falhar pela asserção de efeito, não timeout ou sintaxe inválida. Os PNGs são capturas reais, não reconstruções. O ambiente medido foi Linux Omarchy, Chromium 158.0.8127.107, Node 26.13.1, Python 3.14.10; Playwright existente, sem novas dependências.

## Prova e inspeção

- Execução final: exit 0; 18/18 jornadas (6 variantes × desktop, mobile, reflow 150%) e 6/6 controles mutantes rejeitados pelo efeito correto. Sem page errors ou requisições externas observadas. Ver `provas/resultado.json` e `provas/testar.mjs`.
- Desktop: viewport CSS 1440×900; teclado Tab/Enter/setas/Space/texto. Mobile: 375×812, cliques automatizados com mouse e seleções nativas via `selectOption`. Equivalência de reflow 150%: 250×541 CSS, DPR 1,5, **não** controle físico de zoom do navegador. Mediu ausência de overflow horizontal nos estados inicial e final. Não prova recarga fria offline, leitor de tela, toque físico, outros motores, escalas superiores ou conformidade integral WCAG.
- 18 PNG: seis telas iniciais em cada tamanho, seis resultados mobile com scroll ao efeito. Todas as capturas finais foram abertas e examinadas individualmente. São vistas parciais de viewport; o scroll é esperado em certas telas, não screenshot de toda página.
- 01: contraste hierárquico e três rádios legíveis, CTA presente na primeira dobra mobile; recibo visível, não sugere vaga real reservada. 02: ficha e resumo lado a lado em desktop; ficha inteira exige scroll mobile; resultado tem o mesmo contrato de recibo.
- 03: legenda forma/tracejado, escala legível nos dois tamanhos, rótulo da referência sem colidir com os últimos pontos; no resultado mobile, seleção Sul/18h e "Sem leitura" visíveis. 04: alinhamento das colunas, destaque de escolha separado da faixa acima de referência, travessão de ausência; resultado apresenta célula sem leitura e resultado textual. O resultado mobile é alcançável por scroll, não na primeira dobra.
- 05: hierarquia editorial e branco de respiro; caderno de leitura ausente até ação, no resultado nota e retorno/remover visíveis. 06: índice à esquerda, texto e caderno à vista no desktop; no mobile ordem empilhada; resultado com nota destacada e ações. A disposição mobile dos dois converge por necessidade de largura, preservando diferença de presença do caderno e ordem de navegação.

**Falhas realmente encontradas e corrigidas.** (1) O identificador `reset` do botão sombreava `HTMLFormElement.reset`, e o reinício da consulta falhava; renomeado para `reset-query`, comprovado por consultar Sul/18h e voltar a Norte/15h 24,6. (2) O rótulo da referência do gráfico sobrepunha pontos do fim da série no primeiro render; realocado para a esquerda, reaberto em ambos tamanhos, e enunciado corrigido de seis leituras para seis horários, pois uma está ausente. (3) Validação explícita de alias vazio/espaços, preservação no retorno e foco na primeira opção da etapa guiada; provas de não avançar sem escolha, voltar, editar e tentar novamente. (4) Caderno da leitura focal só aberto sob ação, com cancelamento e retorno ao trecho validado. O teste mutante é a contraprova de que capturar uma tela/acionar um evento não basta. (5) Revisão fria reproduziu runner com inventário vazio (RC 0 indevido) e reconfirmação/reinício desktop feitos com mouse. Agora a lista exata das seis variantes, 18 jornadas, 18 capturas e seis mutantes é exigida; retirada de uma variante reprova antes de iniciar o navegador. Reconferir e reiniciar por teclado retornou uma falha real de foco na ficha simples; o botão Editar deve focar a opção de horário já selecionada. Após ajuste, a jornada completa passa exclusivamente por teclado no desktop.

Não foram medidos preferência de usuários, compreensão sem instrução, tempo para completar tarefa, contraste de todas as cores, duração entre sessões ou desempenho real. Próxima decisão de design deve comparar variantes com pessoas e a meta própria da disciplina, não agregar tudo em uma nota estética.

A crítica independente reproduziu incompatibilidade de sintaxe do gerador em Python 3.11 (f-string com escape). A correção extrai a expressão para uma variável: Python 3.11.16 regenerou os seis HTML com SHA-256 idênticos aos gerados na versão mais recente do Python. O Chromium 158 da rodada permanece Linux; outras plataformas não medidas.
