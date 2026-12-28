# Atlas de direção visual e composição — referência para EngStack

**Proposta de conhecimento; não é padrão obrigatório nem adoção de bibliotecas.** O atlas é um mapa de decisões, não uma coleção de temas prontos ou uma ordem de "bonito". Serve para produto digital, app nativo, site, serviço, instrumento, documento, informação científica, jogo e experiência experimental. A fonte de evidência de cada família está em [evidence.md](evidence.md). Não há imagens de terceiros incorporadas ou código copiado.

## Comece pelo efeito, não pelo nome do estilo

Definir antes de desenhar:

1. **Intenção e ação:** quem é o leitor/jogador/operador, o que precisa perceber no primeiro olhar, o que precisa poder fazer e quais erros custam caro. Uma vitrine quer despertar desejo; uma operação de inventário quer encontrar discrepâncias sem erro; um capítulo quer leitura prolongada.
2. **Conteúdo real e formato:** ao menos um caso normal com quantidade representativa, um extremo (texto longo, tabela cheia, título enorme, tela dividida etc.) e um estado inesperado (vazio, erro, jogo encerrado). Não inventar dados funcionais nem feições do produto para preencher layout.
3. **Restrições:** distância de leitura, tela/papel, tempo de atenção, idiomas e glifos, teclado/toque/controle, ambiente, redução de movimento, desempenho, possibilidade de voltar, exportação, privacidade, direitos de arte e fontes. Estabelecer o critério de qualidade real daquele artefato.
4. **Escolher famílias candidatas por relação causal:** a forma deve melhorar uma tarefa/intenção. Pegar de uma família a estrutura, de outra uma técnica separável (por exemplo, impressão com contraste de um lado; paginação responsiva de outro). Documentar por que NÃO foi escolhida uma alternativa atraente.
5. **Apresentar alternativas estruturalmente independentes**, quando houver decisão de linguagem visual: mesmo conteúdo, mesmo estado, dimensões e fidelidade comparáveis; rascunho de composição antes da paleta. Cada candidato declara elemento protagonista, percurso visual, distribuição de massa, hierarquia, tipografia, escala, comportamento e falha provável. Não fixar o número de famílias ou variantes universalmente; ajustar ao risco e à escolha pedida.
6. **Provar em render e uso:** telas ou páginas reais, sem esconder defeitos de reflow, cortes ou dados. Revisão independente primeiro sem rótulo promocional: pedir ao crítico que localize a intenção, execute a ação e relate fricções. A aprovação estética do responsável não substitui acessibilidade/funcionalidade, nem o inverso. Se material/arte está provisório, rotular.

### Diagnóstico estrutural de candidatos

Compare lado a lado; ignore cor na primeira leitura. Esboce cada um em três massas cinza (texto, imagem/artefato, controles) ou capture em monocromia. Pergunte:

- O lugar de entrada e o percurso de atenção mudaram? Qual região domina?
- O conteúdo mudou de organização (lista, eixo, página contínua, arena, rede, sequência, grade assimétrica)? As relações ficaram legíveis?
- Mudaram tamanho relativo e densidade, alternância de pausas, posição e comportamento das ferramentas, ou função de imagem/tipo?
- As alternativas são honestamente diferentes para o usuário? A paleta seria o único sinal de qual variante é qual?
- As soluções ainda funcionam no caso estreito, longo e interrompido? Onde estão as perdas?

Se a única diferença for cor, borda, fonte ou ícone, chamá-la de **estudo de acabamento**, não de nova direção. Em contrapartida, uma alteração apenas de cor pode ser válida quando o objetivo explícito é testar legibilidade ou paleta. Não há obrigação de substituir um padrão útil por novidade.

## Famílias visuais: gramáticas e transferências

A coluna "gramática" aqui é uma síntese projetual, não classificação histórica exaustiva. Cada família oferece uma prova de que a forma pode servir ao efeito. **REF** = referência para aprender com a composição, nunca reproduzir ilustração/capa/marca. **TÉC** = mecanismo verificável que pode informar uma implementação própria; qualquer dependência, licença ou incorporação deve passar avaliação separada.

### F01. Grade assimétrica e tipografia racional (cartaz suíço) — REF+TÉC
- **Gramática:** eixos mensuráveis, alinhamentos repetidos, hierarquia por posição/peso, uma massa forte e blocos de informação em ritmos menores. Variações da mesma grade podem ser dramaticamente distintas. Em Poster House, um cartaz de Müller-Brockmann combina círculos pretos de tamanhos relacionados a texto agrupado; outro, de Büchler, usa o vazio e letras alinhadas como imagem.
- **Escolher quando:** catálogo, notícia, índice, agenda, painéis de comunicação ou identidade precisam criar ordem e personalidade com informação real. Transferir eixos, alinhamento e ritmo, não os círculos ou desenho do cartaz.
- **Evitar:** mosaico com dezenove cartões equivalentes; grade tão rígida que um título longo corta; texto pequeno por obediência ao módulo. Não tratar requintes de cartaz como regra de formulário.
- **Teste:** sem cor, os três níveis continuam reconhecíveis? Títulos de duas e três linhas convivem com os curtos sem filas deformadas? Imagine transformar a grade em uma lista de grupos em janela estreita. [E01]

### F02. Miolo editorial contínuo e notas laterais — REF+TÉC
- **Gramática:** coluna de leitura estável, entrelinha e margens em diálogo, títulos que pontuam o ritmo, distinção visual entre texto e comentário. Nota na margem próxima ao trecho, intercalada/expandível quando falta largura. Literata exemplifica desenho óptico voltado à leitura contínua; Tufte CSS demonstra a passagem entre nota lateral e narrow.
- **Escolher quando:** ensaio, ebook, documentação argumentativa, relatório narrativo. Usar medidas tipográficas da fonte efetiva, personagens realmente acentuados, itálicos reais, quebras sensatas e numeração da ligação.
- **Evitar:** transformar texto corrido em cartões, menu permanente competindo com parágrafo, dourado sobre creme de baixo contraste ou falso papel atrás de todas as letras. A largura ótima não é número fixo para todo alfabeto e modo.
- **Teste:** localizar referência e voltar sem perder posição; ler cinco parágrafos sem saltos indevidos; reflow/zoom/idioma e impressão. [E02]

### F03. Artes do livro: ornamento significativo e matéria — REF
- **Gramática:** moldura, capitular, colofão, contraste de papel e tinta, ilustração integrada ao assunto, repertório contido que reaparece em marcos do livro. A Chaucer da Kelmscott Press desdobra projeto de tipos, iniciais, margens e autoria de ilustração, em vez de aplicar textura depois.
- **Escolher quando:** edição especial, jogo narrativo, catálogo artístico, convite ou objeto cuja identidade de ofício e leitura tátil importam. Projetar marcas próprias em zonas de repouso e abertura, não invadir a ação.
- **Evitar:** ornamentar cada botão com ouro, papel sujo, excesso de iniciais ou misturar tradição histórica indiscriminadamente. O livro ornamental não prova ergonomia de aplicação.
- **Teste:** vinheta resiste a versão sem ornamentação? O conjunto ainda é legível em impressão monocromática e no tamanho efetivo? Interação marcada não se confunde com decoração. [E03]

### F04. Gravura de plano, vazio e escala narrativa (ukiyo-e) — REF
- **Gramática:** massas planas, contornos e recortes, desenho que dirige o olhar pela escala relativa de elementos distantes e próximos; composição pode sugerir profundidade sem modelagem fotográfica. No exemplo de Hokusai a escala da onda e do monte reorganiza a percepção, não apenas a cor.
- **Escolher quando:** capa, painel de história, mapa ficcional, cena de jogo ou campanha que precisa construir atmosfera original com poucos planos. Usar formas e paisagens próprias; pesquisar contexto da imagem se usar acervo.
- **Evitar:** converter "Japão" em fonte falsa oriental, carimbos inventados, imitação literal da Onda; não supor que toda imagem de acervo seja livre ou represente toda cultura.
- **Teste:** leitura dos planos em miniatura/escala de cinza, distância e recorte; protagonista distinto em todos os fundos. [E04]

### F05. Xilogravura e comunicação popular (cordel brasileiro) — REF
- **Gramática:** relação forte entre título, ilustração de leitura rápida, alto contraste de tinta e recorte impresso; repetição de linha e figura com caráter manual. A literatura de cordel é prática literária e social, não um filtro de textura; curadoria de diferentes autoras amplia repertório.
- **Escolher quando:** pequenas narrativas, projetos culturais, capa e ilustração editorial, jogos e materiais educativos enraizados no contexto. Gravuras originais ou encomenda/licença com crédito explícito se recorrer a artistas.
- **Evitar:** "estética nordestina" genérica/caricatura, aglutinar toda tradição popular brasileira, inventar símbolos ou copiar capas/gravuras de artistas vivos. Textura no texto funcional é diferente de tinta em arte.
- **Teste:** leitura do motivo em escala pequena e sem cor; contexto e crédito; contraste preservado; não substituir informação por figura decorativa. [E05]

### F06. Identidade modular em sistemas de objetos e comunicação — REF+TÉC
- **Gramática:** signo e regras comuns governam artefatos muito diferentes: papel, sinal, objeto, comunicação administrativa, janelas e espaços. No caso Aloisio Magalhães, a escala passa do símbolo a sistemas de comunicação de cidade.
- **Escolher quando:** família de produtos, marca/serviços com muitas áreas, ecossistema desktop/adaptações. Definir invariantes (tom, formas, escala, sinal, estados) separadas das decisões de cada superfície.
- **Evitar:** copiar marca; aplicar logotipo em tudo como substituto da arquitetura; garantir "unidade" com o mesmo template mesmo quando a função muda.
- **Teste:** uma peça de outra dimensão mantém parentesco sem perder sua função? Estados e iconografia são reconhecíveis em aplicações distintas? [E06]

### F07. Tipografia expressiva, colagem e linguagem pública — REF
- **Gramática:** texto como imagem; recortes, transparências, escala extrema, tensão, ritmo irregular e contraste de vozes. A identidade do Public Theater usa tipografia como linguagem reconhecível da instituição com campanhas variadas. New Wave, no arquivo Design Quarterly, oferece distância crítica ao dogmatismo do grid.
- **Escolher quando:** anúncio cultural, capa, título de vídeo/jogo, festa, instalação, lançamento com hierarquia expressiva. Reservar experimentação a contexto onde o leitor pode demorar ou reconhecer um gesto.
- **Evitar:** versão inteira do serviço com rótulos distorcidos, texto rotacionado e legibilidade baixa; colecionar todas as excentricidades de uma década; usar "brutalista" como desculpa para margens e contraste ruins.
- **Teste:** a informação primária sobrevive a recorte, formato e idioma? O texto continua legível no tamanho efetivo? Controles e informações operacionais ficam em camada funcional estável. [E07]

### F08. Objeto industrial, instrumentos e clareza material — REF
- **Gramática:** poucos volumes organizadores, proximidade entre operação e resposta, linguagem de controles com distinção real entre função e estado. Materiais são escolhas delimitadas. Em Rams/Gugelot, SK 4/10, a tampa transparente e corpo simples mudam a relação entre objeto e operação.
- **Escolher quando:** ferramenta de controle local, medidor, instrumento de áudio, configuração, temporizador ou jogo cuja manipulação deve parecer confiável. Extrair grupos de função, feedback e hierarquia, não duplicar um aparelho.
- **Evitar:** skeuomorfismo indiscriminado (parafusos, costuras, sombras) sem efeito de ação, controles gigantes para funções secundárias, botão rotativo virtual quando ajuste direto/teclado serve melhor. Não confundir precisão visual com precisão da medida.
- **Teste:** localizar ajuste, aplicar, confirmar/voltar; distinguir desativado, editado, selecionado, foco e alerta sem depender de sombra ou cor. Leitura de instrumento no brilho real. [E08]

### F09. Serviço público e declaração do próximo passo — REF+TÉC
- **Gramática:** cabeçalho discreto, perguntas e respostas em ordem de tarefa, status explícitos, erros junto ao campo mais resumo acessível, conteúdo antes de decoração. GOV.UK propõe lista de tarefas quando elas não são uma sequência obrigatória; não é lista para qualquer fluxo.
- **Escolher quando:** cadastro, onboarding, processo administrativo, compra, migração, formulário que pode levar várias sessões. Separar explicação, escolha, consequência e confirmação. Não copiar identidade institucional.
- **Evitar:** transformar fluxo linear simples em dashboard, jogar "feito/a fazer" em chips descritivos falhos, ocultar erro, colocar vários botões aparentemente primários ou fazer o usuário memorizar estado.
- **Teste:** continuar tarefa incompleta, voltar e editar um valor, validar e corrigir, reconhecer conclusão e efeito; navegação e anúncio em tecnologias assistivas. [E09]

### F10. Desktop nativo adaptativo (navegação e painel de utilidade) — REF+TÉC
- **Gramática:** janela funcional, título e estado pertencem ao conteúdo; seleção à esquerda, detalhe principal à direita quando faz sentido. Ao reduzir espaço, a navegação torna-se pilha e ferramentas viram overlay/painel; a função permanece.
- **Escolher quando:** arquivos, biblioteca, notas, configurações, coleção, leitor, organização de dados. Observar convenções da plataforma e os tipos concretos de painel. GNOME/libadwaita documenta colapsar navegação como subpágina versus sobrepor painel de utilidade: visual parecido em largura ampla, comportamento diferente em estreita.
- **Evitar:** sidebar fixa com rótulos truncados no telefone, reordenar foco arbitrariamente, tab bar para todo tipo de app, redesenhar controles nativos só por aparência, usar 3 painéis quando um detalhe único resolve.
- **Teste:** reduzir janela em uso e continuar do mesmo ponto; voltar foco/scroll à origem; teclado ou touch; nenhuma função desaparecida sem substituição. [E10]

### F11. Ferramenta de dados densos e precisa — REF+TÉC
- **Gramática:** tabelas verdadeiras, coluna alinhada por unidade/decimal, hierarquia de grupo e ações de lote, densidade deliberada, borda e estados discretos porém distintos. Carbon traz escalas de linha e tokens de tipo para tarefas densas; composição não é um desfile de cards.
- **Escolher quando:** inventário, financeiro, logs, comparação de versões, gestão de vários itens. Favorecer leitura comparativa, filtros persistentes/visíveis, espaço de colunas, unidade e ordenação coerentes.
- **Evitar:** microtexto para "power user", tabela desmontada em cartões difíceis de comparar, gráfico decorativo para cada número, foco parecido com hover, ação perigosa por ícone não identificado.
- **Teste:** encontrar linha discrepante em dados cheios e longos, navegar por teclado, mudar ordenação sem perder objeto selecionado, tocar sem acionamento por engano, testar densidade/zoom extremos. [E11]

### F12. Oficina centrada no artefato — REF+TÉC
- **Gramática:** documento/canvas/viewport domina; ferramentas e inspeção de propriedade em relação à seleção atual. Layouts de espaço de trabalho convencionam tarefas (por exemplo, pintura, animação); não todas as possíveis ferramentas abertas ao mesmo tempo. Krita salva distribuições de dockers por fluxo e permite recuperar sessão.
- **Escolher quando:** editor visual, CAD, pintura, composição musical, montagem, planilha com análise ou ferramenta científica interativa. Diferenciar ferramenta temporária, modo persistente, seleção e estado real do documento.
- **Evitar:** copiar a densidade de oficina gráfica para app casual; custom chrome impedindo atalhos e acessibilidade; mover ferramenta escondida com alteração de estado sem o usuário perceber.
- **Teste:** selecionar/editar/desfazer/alternar espaço de trabalho sem perder arquivo, zoom, seleção ou dados; retorno; o usuário sabe qual ferramenta está ativa. [E12]

### F13. Launcher de comandos, busca acionável e economia de interação — REF+TÉC
- **Gramática:** campo dominante, lista compacta de resultados, rótulo/atalho e ação contextual. Não há menu de todas as funções na mesma superfície; busca tem vocabulário orientado a tarefa.
- **Escolher quando:** comandos frequentes em produto complexo, troca de projetos/arquivos, ação rápida em desktop, paleta complementar a navegação explícita.
- **Evitar:** ocultar descoberta de funções só em atalhos, menus descontextualizados, confundir resultado selecionado com preview, entender "busca" como sequência de adivinhação. A interface em geral não precisa parecer terminal.
- **Teste:** encontrar por sinônimos e erros comuns, sair sem efeito e voltar a foco, executar ação consciente, resultado vazio com alternativa. Inspecionar interação teclado/mouse e leitor de tela. [E13]

### F14. Diagrama topológico e wayfinding — REF+TÉC
- **Gramática:** relações e conexões importam mais que distância métrica; linhas, nós/intercâmbio e rótulos governam um percurso. Beck sacrificou escala geográfica para tornar navegação da rede de metrô mais legível, decisão correta para aquela pergunta.
- **Escolher quando:** rota, dependências, etapas alternativas, árvore com relações, arquitetura e navegação de uma rede. Declarar quando largura, contiguidade, posição ou proximidade são convenções, não dados.
- **Evitar:** mapa "bonito" falso para distância/tempo/território; linhas de mesma cor no cruzamento indistinguíveis; fazer diagrama para dados que tabela resolve com menos esforço.
- **Teste:** localizar origem, transição e destino em caminho desconhecido; testar rota alternativa, nó ambíguo, impressão monocromática; legenda inequívoca. [E14]

### F15. Cartografia e escalas científicas — REF+TÉC
- **Gramática:** legenda semântica, camadas subordinadas ao fenômeno, generalização de símbolos por escala de mapa, cor para quantidade/categoria/desvio escolhida conforme a variável. USGS explicita simbolização à extensão; NASA HDS diferencia escalas categórica, sequencial e divergente.
- **Escolher quando:** mapa geográfico, mapa de calor, análise espaço-temporal, simulação, climatologia, geografia e visualização de fenômeno. Separar mundo observado de esquema de exibição. Mostrar unidade, escala, data, agregação e ausência de dado.
- **Evitar:** arco-íris sem monotonicidade perceptual para variável contínua, paleta da marca contendo níveis impossíveis de distinguir, confundir falta de dado com zero, render com iluminação que se parece com intensidade analítica.
- **Teste:** verificar extremos, nulo e fronteira, mesmo valor em tema claro/escuro; legenda, leitura monocromática/deficiência de visão de cores; comparar dados com geografia conhecida. [E15]

### F16. Reportagem analítica e pequenas múltiplas — REF+TÉC
- **Gramática:** pergunta quantitativa determina representação (comparação, mudança no tempo, desvio, distribuição etc.); marcas, escalas comuns, facetas comparáveis, referência e anotação próximas à evidência. FT organiza escolhas por finalidade; Observable Plot documenta facetas como repetição por partição.
- **Escolher quando:** artigo, dashboard com pergunta definida, relatório científico, auditoria e comparação de grupos. Um gráfico com escala comum ou uma tabela pode superar um painel enorme. Mostrar detalhe acessível quando gráfico não bastar.
- **Evitar:** pizza para seis números próximos, somar grupos com denominadores incompatíveis, truncar eixo de barra sem justificação, dezenas de gráficos sem resposta analítica, "infográfico" com figuras maiores que a medida.
- **Teste:** responder pergunta usando o gráfico sem informação oculta; conferir com dados originais, nulos, escalas, unidade, intervalo/estimativa quando pertinente; mesma distribuição em facetas permite comparação; alternativa textual/tabela. [E16]

### F17. Quantidade pictórica, educação visual e síntese — REF+TÉC
- **Gramática:** pictograma como vocabulário de quantidade, unidades repetidas consistentes e legenda; edição entre quem entende a informação e quem dá forma. A coleção Isotype conserva desenhos, blocos, provas, gráficos e livros de Marie Neurath: processo de produção, não só símbolo final.
- **Escolher quando:** educação, placas de museu, alfabetização visual, orientação de serviço, ciência para público amplo com limites explícitos de granularidade.
- **Evitar:** desenhos de tamanhos diferentes representando contagem sem respeitar área, pictogramas culturalmente estereotipados, utilizar como mapa de risco sem incerteza/denominador/referência.
- **Teste:** duas pessoas inferem a mesma contagem e unidade? Fração/resto e ausência ficam claros? Se não, texto e gráfico convencional. [E17]

### F18. Pixel art, linguagem de sprite e arena clássica — REF+TÉC
- **Gramática:** resolução-base e vocabulário de pixel, paleta por papéis, silhueta e pose informam estado, formas de personagem/ameaça distinguem-se em movimento. Yacht Club descreve iterar pose de repouso e restrições de sprites; Godot documenta escalonamento inteiro em jogos de pixel.
- **Escolher quando:** jogo retrô, brinquedo digital de tela curta, tilemap, HUD funcional com homenagem a limitações históricas. Decidir escala e entidade primeiro; arte, colisão e animação precisam conversar.
- **Evitar:** HUD de ícones modernos aleatórios sobre cenário, reduzir qualquer arte a pixel por filtro, confundir personagem com ameaça, copiar sprites/cenários/música protegida, insistir em paleta de console se não ajuda.
- **Teste:** resolução nativa, múltiplas escalas e bordas, silhueta monocromática, jogador em ação (não só frame estático), clareza de impacto e alvo, texto legível onde pixel font falha. [E18]

### F19. Arquitetura geométrica, diorama e mecânica espacial — REF
- **Gramática:** cena organizada como objeto/volume; plano, câmera, silhueta, interrupções e planos vazios explicam ação do jogador. Monument Valley constrói a mecânica em torno de geometria e caminhos que mudam, não apenas arte isométrica.
- **Escolher quando:** puzzle espacial, construção, jogos de tabuleiro digitais com narrativa espacial, demonstração arquitetônica. Câmera e oclusão são ferramentas de entendimento.
- **Evitar:** isometria aplicada a relatório sem função, geometria de fantasia copiada do jogo, efeitos que ocultam casas/atores, câmera que impede a leitura de objetivo.
- **Teste:** reconhecer rota e obstáculos, mudança de orientação e foco, ação tap/controle sem erro de seleção, contraste do ator com o cenário em estado real. [E19]

### F20. Identidade cinética, tipografia variável e transições — REF+TÉC
- **Gramática:** sistema de transformação com invariantes; tipografia se reorganiza sem perder identidade, movimento revela continuidade entre estados, versão impressa funciona congelada. Caso CATK do estúdio DIA resolve sistema em movimento e impresso.
- **Escolher quando:** campanha, animação de abertura, exposição, app de criação ou comunicação de transição de estado que precisa orientar atenção. Animação revela origem e destino, não demora ação.
- **Evitar:** parallax e blur em toda tela, texto impossível de ler por mudança constante, só funcionar como vídeo promocional com conteúdo controlado; "microinteração" atrasando resposta.
- **Teste:** versão imóvel e reduced-motion mantêm a mesma informação; frames inicial/final e interrupção; duração e custo medidos no dispositivo-alvo. Não usar a forma do estúdio, criar transformação própria. [E20]

### F21. Regras generativas e experimentação visual — REF+TÉC
- **Gramática:** definir vocabulário (elementos) e relações (regras), deixar variedade emergir; selecionar sementes e restrições conscientes. Em Process, Reas descreve regras simples para campos visuais de densidades variadas; Processing documenta prototipação visual com feedback.
- **Escolher quando:** ilustração original, instalação, cenário procedural, capa com série variável, exploração do espaço de soluções e arte cuja variação é resultado desejado.
- **Evitar:** confundir aleatoriedade com direção ou teste, despejar milhares de partículas, implementar experimento como fundo de tarefa crucial, copiar regras/deformações de uma obra protegida, efeito sem versão determinística quando é preciso reproduzir.
- **Teste:** capturar conjunto diverso de sementes (inclusive extremos), medir memória/tempo conforme escopo, confirmar legibilidade da informação em todos, permitir pausa/redução. [E21]

## Oficina de tipografia e composição (transversal)

Não transformar estes mecanismos em estética obrigatória; são perguntas de qualidade aplicáveis conforme tarefa.

| Elemento | Decisão explícita | Prova de efeito e armadilha |
| --- | --- | --- |
| Hierarquia | Papéis tipográficos (protagonista, leitura/corpo, metadado, utilitário, instrução, número). Escolher famílias por glifos, contraste e métricas, não popularidade. | Teste com título longo, itálico, ligaturas, diacríticos necessários e fallback. Um número grande não deve parecer título acionável. |
| Leitura | Largura e entrelinha na fonte de verdade, comprimento adequado ao conteúdo, parágrafos agrupados por sentido, evitar justificação que produza rios ou hifenização errada. | Ler página inteira no idioma real e a distância real; não só screenshot de três palavras. Variar tamanho e peso, contraste real. |
| Coluna/sistema | Alinhar em eixos visíveis/implícitos; reservar ritmos de espaçamento por relação; tamanho fixo só para elementos que precisam; usar eixo estável para comparações. | Conferir em conteúdo representativo, vazio, erro, zoom, páginas consecutivas/scroll. Não confundir espaço vazio intencional com falta de conteúdo. |
| Superfície/material | Definir se luz, papel, tinta, textura, 3D ou sombra comunicam volume, interação ou identidade. Onde há texto prioritário, preservar sua distinção. | Comparar com material removido e sem cor. Simular resolução/densidade real; textura que já parece ruído em captura não salva com gosto subjetivo. |
| Imagem | Imagem tem função: evidência, ator, atmosfera, orientação, ilustração; tratar enquadramento, foco, resolução e variação do acervo. | Hero não deve competir com ação; mostrar exemplos representativos e diversidade, validar títulos nativos e direitos. Não esticar deformando imagem ou substituir capa legítima por IA. |
| Informação | Diferenciar seleção, hover, foco, ação, modo, aviso, carregando, erro, desativado e conclusão; estabelecer sinal não exclusivamente cromático. | Invocar cada estado real e checar foco/retorno. Capas/ornamentos não são estados; aparência não equivale a autorização. |
| Dados | Escolher representação pela pergunta/unidade; legenda, nulo, categorias, desvio, incerteza. | Verificar conclusão contra fonte e texto alternativo; tema escuro, ampliação, impressão; faceta não autoriza escalas inconsistentes. |
| Movimento | Definir continuidade e interrupção; versão imóvel/baixo movimento. | Gravar/capturar estados antes/durante/depois, ações no meio; medir tempo sem penalizar uso. |

Para web, [W3C Contrast (Minimum)](https://www.w3.org/WAI/WCAG22/Understanding/contrast-minimum.html) e [Reflow](https://www.w3.org/WAI/WCAG22/Understanding/reflow.html) delimitam critérios específicos: contraste medido conforme critério (p.ex. 4,5:1 para texto usual e 3:1 para texto grande nas condições do SC 1.4.3) e reflow conforme exceções. Não usar isso como selo global de UX, estética ou de toda plataforma. Conferir estados não textuais, formato e necessidades locais além desses dois critérios. [E22]

## Três exercícios de comparação (para provar a diferença antes de transformar em produção)

Mesmos dados, ações, estado e formato em cada conjunto. São ideias de experimentos, não resultados executados.

1. **Acervo pessoal:** F02 estante editorial (retomar item principal + texto calmo), F10 navegação mestre/detalhe (consulta por coleção e seleção), F13 busca acionável (localizar e continuar por comando). Todos devem localizar título, retomar posição e não perder origem. Não inventar estatística vazia para a variante parecer cheia.
2. **Diagnóstico de operações:** F11 tabela (encontrar discrepância exata), F16 análise pequena múltipla (comparar tendência/grupo), F12 oficina (objeto/registro com inspetor e ação contextual). Critério de uso é detectar problema certo, revelar causa e voltar ao conjunto. Métrica de velocidade precisa ser comparada com erros, não sozinha.
3. **Experiência de jogo:** F18 pixel clássico (silhueta, tabuleiro, HUD mínimo), F19 diorama espacial (relações físicas e câmera), F20 identidade cinética (gesto inicial e feedback de transição). Se o pedido exige fidelidade a jogo clássico, F19/F20 podem atuar só no catálogo/orientação, não trocar a mecânica central. Na arena, observação sem rótulos e teste de jogador não podem ser substituídos por concept art.

## Limite de adoção

As referências históricas e de produto ajudam a formular hipótese e vocabulário. Uma referência famosa pode ser inadequada à tarefa. Proceder por evidência: fonte primária → regra transferível → hipótese baseada em intenção → protótipo com conteúdo real → uso e crítica. Registrar alternativa rejeitada e por quê. As licenças das implementações não liberam automaticamente todas as fontes, imagens, marcas e dados nelas encontrados. Este atlas é deliberadamente texto versionável; incorporar arte protegida, código, fonte ou marca exigiria verificação separada. Não está demonstrada melhoria de resultados de design pelo atlas em si; para torná-lo procedimento padrão, comparar tarefas equivalentes com/sem atlas, revisão cega, falhas e retrabalho.
