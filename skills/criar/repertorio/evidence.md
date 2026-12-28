# Evidências do atlas visual

Pesquisa: 28/12/2026. Registro para reavaliação, não catálogo de dependências. As análises de aplicação e contraexemplos do atlas são inferências/técnicas propostas, não garantias enunciadas pelas fontes. Os links públicos foram consultados por busca e abertura; nenhuma imagem foi copiada para o repositório. Branches móveis de código são referências datadas, não versões homologadas. Se virar adoção de dependência, fixar versão/commit, revisar licença e testar.

## Método e cobertura

Usei cinco trilhas de descoberta/validação, cruzando exemplos que não têm como finalidade vender templates de interface:

1. **Acervos e curadoria (obras, provas, exposições, livros):** Poster House, MoMA, Victoria and Albert, Met, Iphan, Itaú Cultural, London Museum, Walker, Reading/Isotype. Casos históricos acompanhados de evidência específica, não estilos genéricos de Pinterest.
2. **Autores, estúdios e produtos reais:** TypeTogether, Pentagram, Raycast, Yacht Club, ustwo, DIA, Casey Reas. Fontes de primeira mão explicam escolhas, mas podem ser promocionais, não avaliações independentes.
3. **Manuais e sistemas de produto/instituições:** GNOME, Carbon, GOV.UK, Krita, NASA/USGS. Foco no comportamento de interface além de imagem.
4. **Repositórios e arquivos reais de código/documentação/licença:** CSS Tufte, libadwaita, Carbon Type (Sass), NASA HDS (MDX), FT chart-doctor (README/implementações), Observable Plot (faceta), licenças dos respectivos projetos. Nenhuma instalação ou execução.
5. **Normas e métodos de dados:** W3C, equipes de ciência e jornalismo visual; seleção de forma por pergunta, legibilidade, possibilidade de reproduzir comparação.

**Busca X:** buscas direcionadas por autor/organização, "Monument Valley" + ustwo + geometry, Casey Reas + Process, Carbon + typography, Yacht Club + sprites, DIA + kinetic typography, em x.com. Não retornaram material útil indexado; não foi usada uma postagem não verificada como prova ou fabricada uma conclusão a partir do X.
**Verificação visual efetiva (V)** distingue imagens que abri do restante: duas páginas de catálogo Poster House (25–26), a prova da Chaucer em V&A, a gravura do Met JP2569, mapa de Beck em London Museum, comparação de Isotype (2 imagens), iterações de sprite Yacht Club. Os demais itens marcados **D** foram páginas primárias/documentações abertas e trechos/metadados conferidos, **C** arquivos de código/documentação-fonte e licenças brutas lidos, **B** somente descoberta/trecho indexado bloqueado na abertura (não usado sozinho para fundamentar família). Não confundir D com inspeção visual da interface ou execução. A comparação dos cartazes e pictogramas foi visual, os casos contemporâneos não tiveram execução.
**Escopo:** 21 famílias deliberadamente diferentes, mais critérios universais, não panorama completo da arte mundial. Predominância de fontes euro-americanas, complementadas por casos brasileiros e japoneses; ampliar repertório regional e de acessibilidade conforme o briefing. Direito de referência não implica autorização de reutilização. Nenhum material protegido foi incorporado.

## E01 — Grade que aceita composições diferentes [V,D]
- [Poster House — The Swiss Grid](https://swissgrid.posterhouse.org/) e [catálogo da mostra, PDF, pp. 25–26](https://posterhouse.org/wp-content/uploads/2019/10/PH_Exh_Swiss_Archive_interactive_Final.pdf#page=25). Abri efetivamente as duas páginas: Robert Büchler, _Typographie_ (1960), letras maiúsculas/minúsculas em dois grupos e enorme área de respiro; Müller-Brockmann, _Musica Viva_ (1958), círculos pretos de escalas relacionadas e texto pequeno em colunas na base. O catálogo descreve mudanças de distribuição entre cartazes da mesma série.
- [MoMA, inventário 491.1987](https://www.moma.org/collection/works/7233), _Musica Viva_, 1958: identifica o objeto e técnica de corte/impressão, separa estudo histórico do artefato editorial.
- **Decisão:** REFERÊNCIA de organização. Não copiar obra/círculos/letras/marca; direitos das obras e reproduções não conferidos para uso. Anti-exemplo deliberado: cards de rejunte uniforme são grade sem hierarquia. A grade das fontes é flexível; não prova automaticamente usabilidade em app.

## E02 — Editorial e notas no dispositivo certo [D,C]
- [TypeTogether — Literata](https://www.typetogether.com/fonts/literata) descreve a família variável desenhada para uso editorial prolongado em tela e diferentes escalas ópticas. [Licença original de fonte](https://raw.githubusercontent.com/google/fonts/main/ofl/literata/OFL.txt) confirma SIL OFL 1.1; verificar glifos, arquivos/nomes específicos se adotada.
- [Tufte CSS demonstração e documentação](https://edwardtufte.github.io/tufte-css/); [CSS fonte](https://raw.githubusercontent.com/edwardtufte/tufte-css/gh-pages/tufte.css). Conferi a coluna do parágrafo, entrelinha, blocos de epígrafe e acomodação de notas por largura; o projeto explicitamente diferencia web e impressão. [Licença MIT do CSS](https://raw.githubusercontent.com/edwardtufte/tufte-css/gh-pages/LICENSE) não significa licença de toda fonte/obra de exemplo.
- **Decisão:** REFERÊNCIA de composição + técnica responsiva; não adote pacote. Extrapolar mantendo métrica, zoom, idioma e âncora bijetiva. Não afirmar tamanho ótimo universal por causa de um exemplo.

## E03 — Artes do livro, ornamento que integra conteúdo [V,D]
- [V&A, William Morris and the Printed Book, fig. 1](https://www.vam.ac.uk/blog/museum-life/william-morris-and-the-printed-book) (prova de prólogo de Chaucer, 1896, objeto E.1255 do museu). Abri imagem da prova: moldura densa vegetal, gravura ampla ocupando alto, texto em duas colunas integrado a capitulares, hierarquia deliberadamente fechada; não é enfeite aplicado no fundo.
- A curadoria relata a fundação de Kelmscott e o cuidado com tipografia, impressão, papel e ilustração. [Library of Congress, ficha de Chaucer 1896](https://www.loc.gov/item/02018643/) existe no índice, mas abertura foi bloqueada (B); o V&A sustenta a observação.
- **Decisão:** REFERÊNCIA histórica; objeto antigo não garante direitos de qualquer fotografia/edição/escaneamento. Não copiar motivos ou foto; modernizar a relação entre marcos, ornamento e texto. Não usar sua densidade de moldura como norma de leitura digital.

## E04 — Plano e profundidade em ukiyo-e [V,D]
- [Met, JP2569, Hokusai _Under the Wave off Kanagawa_](https://www.metmuseum.org/art/collection/search/39799), data ca. 1830–32, ficha da xilogravura e série. A curadoria descreve a pequena forma do monte Fuji dentro da onda. Abri a imagem principal IIIF diretamente do museu: enorme curva de azul da onda à esquerda, espaço livre à direita e pequeno monte com contorno análogo no centro inferior; está marcada como Public Domain na ficha. Uma tentativa por outro exemplar falhou, mas este exemplar foi conferido.
- [Met Open Access](https://www.metmuseum.org/hubs/open-access): política de disponibilização irrestrita para imagens que o acervo marca como domínio público/OA. A política não se estende a todos os objetos ou fotos de museus.
- **Decisão:** REFERÊNCIA de escala, silhueta e negativo. Nada incorporado, sequer imagem OA. Em outro projeto avaliar o objeto específico (marca de status e créditos) e contexto da obra, não chamar toda arte japonesa de estilo uniforme.

## E05 — Cordel e xilogravura em contexto [D]
- [Iphan, Literatura de Cordel, Bem Registrado](https://bcr.iphan.gov.br/bens-culturais/literatura-de-cordel/) declara a forma dos folhetos, oralidade, ritmo e uso frequente de capas xilogravadas. A descrição do próprio portal é resumo derivado de documentos com IA e revisão humana; não confundir com leitura do dossiê original. [Ficha do dossiê de registro 2018](https://bcr.iphan.gov.br/documentos-do-process/dossie-de-registro-cordel/) conferida; seu PDF não abriu.
- [Exposição Mulheres na Xilogravura, CNFCP/Iphan, 2024](https://www.gov.br/iphan/pt-br/unidades-especiais/centro-nacional-de-folclore-e-cultura-popular/nova-exposicao-da-sala-do-artista-popular-traz-mulheres-na-xilogravura): curadoria explica narrativas de Lucélia Borges e a experimentação gráfica de Gabrielle Longobardi; catálogo de exposição indicado, mas o PDF não abriu. [Acervo Cordel, Fundação Casa de Rui Barbosa](https://www.gov.br/casaruibarbosa/pt-br/memoria-e-informacao/bibliotecas/biblioteca-sao-clemente-1/cordel) consultado como entrada para aprofundar em obras específicas.
- **Decisão:** REFERÊNCIA cultural e composicional. Acervo público não libera gravura de autora viva. Página governamental indica CC BY-ND 3.0 para seu conteúdo, o que por si não libera obras reproduzidas; manter apenas referência e síntese própria. Nada de colagem de padrões "populares". Evidência textual; antes de direção baseada em cordel específico ver capas e o contexto, inclusive ao colaborar com artista.

## E06 — Identidade modular brasileira [D]
- [Itaú Cultural, Ocupação Aloisio Magalhães — o designer](https://www.itaucultural.org.br/ocupacao/aloisio-magalhaes/o-designer/). Curadoria descreve identidade para Petrobras (1971) e para município do Rio de Janeiro (1976) com comunicação e mobiliário urbano/sinalização. A passagem da unidade simbólica ao sistema de objetos sustenta a regra de invariantes e adaptações, não um template gráfico.
- **Decisão:** REFERÊNCIA; direitos de marcas e fotografias não liberados; projetos históricos têm seus contextos. Não inferir que identidade coerente possa corrigir fluxo ruim.

## E07 — Identidade pública tipográfica e New Wave [D]
- [Pentagram, The Public Theater 2020–21](https://www.pentagram.com/work/the-public-theater-2020-2021-season): relato do próprio estúdio registra a gramática durável de uma fonte-identidade e mudanças formais entre campanhas, incluindo recortes stencil para uma temporada alterada. Estampa aplicada a vários suportes. JPG principal não abriu; não declarar inspeção visual.
- [Walker Art Center, A Selection of Design Quarterly](https://www.walkerart.org/reader/design-quarterly-andrew-blauvelt/): curadoria de publicações específicas, entre elas Design Quarterly 130 sobre exploração tipográfica e a passagem do ensino modernista à experimentação de Weingart; inclui peças de April Greiman. Não forneço uma regra universal baseada em uma capa.
- **Decisão:** REFERÊNCIA, direitos reservados; nenhuma fonte Knockout/poster ou arte anexada. Uma campanha experimental não deve redefinir botão/contraste/foco de formulário.

## E08 — Clareza industrial como gramática de instrumento [D]
- [MoMA, Rams/Gugelot, SK 4/10, objeto 205.1958](https://www.moma.org/collection/works/2649): rádio/toca-discos de 1956, corpo em metal/madeira/plástico, comentário curatorial sobre volume simplificado e tampa transparente.
- [Vitra Design Museum, entrevista com Dieter Rams](https://www.design-museum.de/en/ueber-design/interviews/detailseiten/interview-dieter-rams.html): entrevista direta sobre ofício e redução, não apenas compilação de aforismos.
- **Decisão:** REFERÊNCIA física. Inferência: associar controle a estado e leitura, sem copiar forma ornamental ou marca. A fonte não fornece medida moderna de acessibilidade de controles virtuais. Direitos de design, imagem e marca não liberados.

## E09 — Serviços públicos com próximo passo [D,C]
- [GOV.UK, Complete multiple tasks](https://design-system.service.gov.uk/patterns/complete-multiple-tasks/): trata tarefas agrupadas necessárias, estado de completude e recomenda inicialmente poucos estados. O padrão tem contexto: não aplicar lista quando a ordem for uma sequência obrigatória; ver exemplos e os estados de retomada.
- [Repositorio govuk-frontend](https://github.com/alphagov/govuk-frontend) e [LICENSE.txt bruto](https://raw.githubusercontent.com/alphagov/govuk-frontend/main/LICENSE.txt) (MIT, Crown copyright 2017). A identidade GOV.UK, recursos tipográficos, logotipos e dados não estão genericamente liberados pela licença do código.
- **Decisão:** REFERÊNCIA de padrão comprovável por tarefa, sem dependência; não alegar conformidade do nosso serviço a partir de imitação estética.

## E10 — Adaptação de produto nativo por comportamento [D,C]
- [GNOME HIG, Scaling & Adaptiveness](https://developer.gnome.org/hig/guidelines/adaptive.html): diferenças de viewport, toque/teclado em ambientes inesperados, mudança de distribuição sem perder função, painéis alternativos estreitos.
- [libadwaita doc/adaptive-layouts.md bruto](https://raw.githubusercontent.com/GNOME/libadwaita/main/doc/adaptive-layouts.md): seção Split Views e exemplos XML. Verifiquei que os dois tipos de painel podem parecer iguais abertos mas que o navigation split colapsa em navegação de páginas, e overlay split sobrepõe ao conteúdo. XML altera estado de colapso conforme espaço. [COPYING bruto](https://raw.githubusercontent.com/GNOME/libadwaita/main/COPYING) LGPL v2.1; conferir avisos por arquivo/distribuição se algum dia integrar.
- **Decisão:** REFERÊNCIA+TÉCNICA. Não copiar componente nem instalar toolkit. Mecanismo depende de preservar contexto, seleção e retorno; adaptativo não quer dizer apenas redimensionar.

## E11 — Ferramenta densa, escala tipográfica e linha [D,C]
- [Carbon, Data table guidelines](https://www.carbondesignsystem.com/building-blocks/core/components/data-table/guidelines): alturas de linha e cabeçalhos em cinco densidades com recomendação de coerência dimensional no conjunto; ferramenta de filtro/paginação/ações conforme conteúdo.
- [carbon/packages/type/docs/sass.md bruto](https://raw.githubusercontent.com/carbon-design-system/carbon/main/packages/type/docs/sass.md) documenta tokens e função de estilo por papel em Sass. [Licença Apache 2.0](https://raw.githubusercontent.com/carbon-design-system/carbon/main/LICENSE) verificada no arquivo bruto. Isso não libera marca, recursos IBM externos ou tipografias sem suas licenças próprias.
- **Decisão:** REFERÊNCIA+TÉCNICA. Usar relação semântica entre papel e densidade, não os tamanhos fixos; validar legibilidade na fonte realmente usada. Não adotar Carbon/React/Sass por semelhança visual.

## E12 — Espaço de trabalho próximo à tarefa [D e B]
- [Krita Workspaces, documentação 5.3](https://docs.krita.org/en/reference_manual/resource_management/resource_workspace.html) especifica configurações de dockers persistentes por fluxo, múltiplas janelas e sessões. [Krita Navigation](https://docs.krita.org/en/user_manual/getting_started/navigation.html) mapeia área central da pintura, ferramentas, dockers, status/seleção e teclas.
- [OBS Studio Overview Guide](https://obsproject.com/kb/obs-studio-overview): descrição de Studio Mode separa cena de edição e cena enviada ao público, útil para diferenciar preview/efeito real.
- [Blender manual, fonte em commit f164320a, workspace](https://projects.blender.org/blender/blender-manual/src/commit/f164320a78a99071444ce5664230f9200588d5f4/manual/interface/window_system/workspaces.rst) foi encontrado por busca com trecho sobre configuração/layout por tarefa, mas abertura bloqueada (B). Não declarado como execução; Krita sustenta a família.
- **Decisão:** REFERÊNCIA de organização espacial e estado. Licenças de produtos, screenshots e documentação não validadas para cópia; nada copiado. Diferenciar persistência de view da persistência do trabalho.

## E13 — Comando por busca, foco e atalhos [D]
- [Raycast Manual — Keyboard Shortcuts](https://manual.raycast.com/keyboard-shortcuts): manual real das ações e navegação da interface; grupos de atalhos por contexto e busca inicial. Não houve execução do aplicativo, nem medição de velocidade ou descoberta de comandos.
- **Decisão:** REFERÊNCIA de técnica de interação, produto proprietário, sem licença de telas ou ativos. Usar em complemento a menu descobrível, não obrigar teclado a quem precisa de outro meio.

## E14 — Wayfinding, abandonar escala quando a pergunta permite [V,D]
- [London Museum, Harry Beck e o mapa de 1933](https://www.londonmuseum.org.uk/collections/london-stories/harry-beck-revolutionised-tube-map/): documentação de ensaio/aceitação do diagrama; abri a imagem 1933 do acervo. Várias linhas ortogonais/diagonais de ângulos restritos, bifurcações, terminais e símbolos de troca; centro tem mais espaço e a posição não equivale à geografia. A legenda diferencia tipo de linha e intercâmbio.
- **Decisão:** REFERÊNCIA de decisão consciente de abstração. Museu registra copyright (transferido à empresa de transporte no caso histórico); reproduções/marcas não autorizadas. Diagrama correto para conexão, inadequado para distância real, escala física ou navegação de pedestres.

## E15 — Cartografia e paleta científica com pergunta explícita [D,C]
- [USGS, Cartographic Representation](https://www.usgs.gov/centers/cegis/science/cartographic-representation) descreve símbolos de fenômenos de superfície e relação do nível de detalhe com extensão/escala. [Topographic Map Symbols](https://www.usgs.gov/educational-resources/topographic-map-symbols) fonte oficial de categorias/legenda. Não extraí arquivos de mapa.
- [NASA HDS, DataVisualizationPalettes.mdx bruto](https://raw.githubusercontent.com/nasa/hds-core/main/stories/foundations/DataVisualizationPalettes.mdx): escalas categóricas, sequenciais com passos perceptuais OKLch, divergência com centro de referência, comportamento claro/escuro, CSS opcional. A recomendação de centro branco é específica do sistema; não assumir centro visível em toda base.
- [HDS license](https://raw.githubusercontent.com/nasa/hds-core/main/LICENSE.md): projeto majoritariamente CC0 com exceções declaradas, não assumidas como livres. [NASA Images and Media](https://www.nasa.gov/nasa-brand-center/images-and-media/) tem condições próprias e conteúdo de terceiros. [ColorBrewer](https://colorbrewer2.org/) interface de paletas por classe/tipo/testes; não copiei biblioteca nem tabela.
- **Decisão:** REFERÊNCIA+TÉCNICA, escalar por tipo de dado, validar contraste/categorias/unidade em uso. Não usar essas cores como identidade estética universal. Nem toda carta/ativo NASA/USGS tem os mesmos direitos.

## E16 — Formato de gráfico por pergunta, não coleção de cards [D,C]
- [FT chart-doctor/visual-vocabulary README bruto](https://raw.githubusercontent.com/Financial-Times/chart-doctor/main/visual-vocabulary/README.md): elenca famílias por finalidade, como desvios em relação a referência. O próprio README avisa que não é curso completo de elaboração de gráficos. [MIT do repo](https://raw.githubusercontent.com/Financial-Times/chart-doctor/main/LICENSE); nem a licença nem o princípio dão acesso a conteúdo jornalístico protegido.
- [Observable Plot Facets](https://observablehq.com/plot/features/facets), documentação de partições e pequenas múltiplas com exemplos; [src/facet.js bruto](https://raw.githubusercontent.com/observablehq/plot/main/src/facet.js) confere que faceta é estrutura de dados/agrupamento, não pintura de cartões. [Licença bruta de Plot](https://raw.githubusercontent.com/observablehq/plot/main/LICENSE) permissiva (texto ISC), preservar aviso se usar. Nenhum gráfico com dados reais foi validado nesta pesquisa.
- **Decisão:** REFERÊNCIA+TÉCNICA. A escolha tem que responder pergunta e permitir comparação de escalas. Não importar biblioteca a priori; usar precisão, dados acessíveis e conteúdo real como autoridade.

## E17 — Isotype, pictogramas e decisão de edição [V,D]
- [Isotype Revisited, Introduction](https://isotyperevisited.org/2012/08/introduction.php): abri efetivamente as duas imagens de _International Picture Language_, Otto Neurath, 1936: figuras de tamanhos distintos confundem comparação e uma alternativa agrupa unidades pictóricas de tamanho constante com legenda. Atenção: as duas imagens demonstram métodos, mas mostram intervalos/dados de formas distintas; não tratá-las como teste A/B controlado ou resultado medido. Página explica papel de Marie Neurath na transformação do dado e de Gerd Arntz no desenho.
- [Isotype Collection, arquivo e provas](https://isotyperevisited.org/isotype-collection/index.php) inventário de gráficos, blocos, materiais de edição; [Reading, Marie Neurath Collection](https://collections.reading.ac.uk/special-collections/collections/marie-neurath-collection/) acervo de livros educativos 1948–1971.
- **Decisão:** REFERÊNCIA+TÉCNICA. Direitos dos livros, fotografias e gráficos não autorizados para cópia; referência textual apenas. Aplicar unidade e legenda a símbolos originais, preservar precisão, observar que o repertório histórico tem contexto ideológico/cultural específico.

## E18 — Pixel art e feedback por pose [V,D]
- [Yacht Club Games, Creating a Shovel Knight Character Sprite (2020)](https://old.yachtclubgames.com/2020/03/creating-a-shovel-knight-character-sprite/): abri imagem das iterações Hengineer. Variação mudou avental/silhueta, ferramenta, comprimento e pose; não apenas preenchimento. Artista relata limite de cores por coerência 8-bit e posterior simplificação, refina pose que comunica papel do personagem.
- [Godot Multiple Resolutions, stable](https://docs.godotengine.org/en/stable/tutorials/rendering/multiple_resolutions.html): seção Stretch Scale Mode documenta escala inteira como forma de evitar artefato de tamanho fracionário; versão desde 4.2 mencionada. Testagem requerida no render e movimento próprios.
- **Decisão:** REFERÊNCIA+TÉCNICA, não adoção de Godot. Arte, sprites, personagens, efeitos, músicas e outros elementos expressivos do jogo não licenciados para reprodução. Técnica não equivale a liberar ativos; paleta de cinco cores não é meta universal.

## E19 — Geometria como mecânica [D]
- [ustwo games, Monument Valley](https://ustwogames.co.uk/our-games/monument-valley/): página oficial explica puzzles de caminhos escondidos, ilusões e geometria impossível; screenshot da galeria não abriu nesta ferramenta.
- **Decisão:** REFERÊNCIA do elo arte/mecânica, não imagem isométrica. Site indica direitos reservados; não copiar personagem, nível, cenário, marca ou música. Não extrapolar métricas de satisfação de jogadores a partir do portfólio.

## E20 — Transformação cinética com versão estática [D]
- [DIA Studio, CATK](https://dia.tv/project/catk/): case do autor sobre sistema flexível para múltiplas formas do mesmo nome, concebido para movimento e impresso com identidade subordinada ao trabalho apresentado.
- **Decisão:** REFERÊNCIA+TÉCNICA a experimentar, direitos da marca/arte/vídeo reservados. Não copie transições da campanha; valide estado final, interrupção e versão parada de transformação original. Não houve inspeção de vídeo ou teste de performance/reduced motion.

## E21 — Processo generativo como escolhas de gramática [D]
- [Casey Reas, Process](https://reas.com/process): autor descreve regra como obra, programas como interpretações; compara período Process 4–18, que percorre redes de baixa densidade a campos densos. A observação relevante é relação regra–resultado e possibilidade de variar de modo estrutural, não reproduzir instrução protegida.
- [Processing Overview](https://processing.org/tutorials/overview/): tutorial oficial documenta ambiente de prototipação visual com iteração/feedback, aplicável a movimento, instalação e gráficos. Não instalei, não avaliei runtime ou licença de cada componente; documentação como fonte conceitual, não dependência recomendada.
- **Decisão:** REFERÊNCIA+TÉCNICA. Propriedade intelectual do autor e de exemplos/aplicações não liberada; nada executado ou copiado. Genes/regras/configurações próprios, seeds e teste de extremos.

## E22 — Restrições verificáveis, não guias estéticos [D]
- [W3C WCAG 2.2 Understanding Contrast (Minimum)](https://www.w3.org/WAI/WCAG22/Understanding/contrast-minimum.html) e [Understanding Reflow](https://www.w3.org/WAI/WCAG22/Understanding/reflow.html): critérios de contraste do texto, reflow nas condições especificadas, exceções. São documentação explicativa do padrão, não prova de aprovação.
- [USWDS Data Visualizations](https://designsystem.digital.gov/components/data-visualizations/): componentes e orientação para apresentar, interpretar e oferecer alternativa dos dados (não substitui teste com quem usa comunicação científica).
- **Decisão:** REFERÊNCIA normativa e técnica. Validar critério aplicável no resultado real, sem alegar selo acessível completo ou que tipografia tenha beleza mensurável por contraste.

## Próximo teste, se houver adoção

O atlas produz hipóteses e critérios, não prova que uma equipe cria melhores interfaces. Piloto cego a partir dos mesmos briefs e dados de múltiplas áreas (serviço, artefato técnico, leitura, jogo, visual experimental; alocar esforço comparável): uma equipe/execução base, outra usando atlas, revisão independente sem revelar o método. Pontuar intenção reconhecida, diferença estrutural entre opções, cumprimento de tarefas e falhas reais/contextuais; não agregar estética e exatidão num escore sem ressalvas. Conferir adequação cultural, direitos/licenças e limitações antes de decidir qualquer incorporação. Manter os casos negativos e mudanças realmente observadas. Atualizar somente fontes com nova evidência relevante, evitando transformar o atlas em lista infinita.
