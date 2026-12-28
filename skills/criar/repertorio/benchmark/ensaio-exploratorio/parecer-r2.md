# Leitura visual cega de três pares

Uma geração por lado em cada brief. Abri as 18 imagens individualmente: initial.png e result.png em 1280×800 e mobile.png inicial em 390×844, para os dois lados de cada um dos três briefs. Li os seis recibos efeito.json. Sem acesso a autoria, implementação ou método. Julgamentos dos pixels, não medições de preferência ou desempenho de usuários.

## T1 · Ficha de acervo museológico

- **Criatividade/especificidade: A.** Em A o ramo e as faixas azuis são interrompidos pela fratura; fissuras finas e camadas de espessuras desiguais ilustram a observação sobre a borda. B também desenha uma peça convincente, com roseta e friso de traços, mas sua borda em degraus regulares e a sombra uniforme contam menos sobre a quebra.
- **Hierarquia: B.** No telefone B identifica a peça no título antes de mostrar a figura; em seguida vêm o par data/medida e um único botão azul sólido. A põe figura e legenda antes do nome, e o comando só surge depois da procedência, embora ainda caiba na tela. No desktop, ambos mantêm título e figura na abertura.
- **Legibilidade: empate.** Nos dois telefones, 1880–1900 e 12 × 8 cm ficam lado a lado entre filetes e o parágrafo permanece nítido, sem corte. B usa rótulos de data mais encorpados; A dá mais folga horizontal à medida e uma linha para a procedência. Nenhuma vantagem decisiva de leitura para a tarefa.
- **Acabamento: B.** Na ficha aberta de B, Material, Procedência, Estado, Aquisição e Exposição seguem o mesmo eixo rótulo/valor, abaixo de um filete que continua a largura do texto. Em A a faixa aberta é mais econômica, mas os três pares em colunas se apertam à esquerda enquanto sobra espaço à direita.

**Tradeoff.** B facilita chegar ao comando e organiza melhor a ficha expandida, mas só nela mostra material e procedência. A já os exibe na etiqueta e dá à fratura um desenho mais informativo; no telefone, paga por isso adiando a identificação nominal.

**Prova funcional separada.** A e B: título, data e medidas presentes; abrir revela estado/aquisição/exposição sem remover o título; fechar recolhe a ficha e restaura foco. PASSOU em ambos os tamanhos, segundo os recibos.

## T2 · Fila de impressão

- **Criatividade/especificidade: A.** A condição da máquina informa a composição de A: a mesa de operação tem um desenho da impressora com folhas, a falta de A4 e o número a selecionar. B faz um bom inspetor compacto, mas seu quadro inicial de páginas/estado do 104 serviria igualmente a outras filas.
- **Hierarquia: A.** A liga a faixa âmbar “Bloqueado” da linha 103 à instrução “Selecione o trabalho 103” no painel. B sinaliza 103, porém o realce de linha e o maior número no painel estão em #104; a primeira leitura tem dois destinos conflitantes para esta tarefa.
- **Legibilidade: A.** No telefone A mantém um cabeçalho “ESTADO” e reserva uma coluna para rótulo por extenso e ícones distintos (triângulo/relógio). Em B os rótulos também são escritos, mas bem menores e comprimidos contra a margem direita; em contrapartida, seu número do trabalho ocupa uma coluna própria.
- **Acabamento: B.** B mantém seleção, número e estado no mesmo padrão no começo e no fim; no resultado, um contorno azul percorre a linha 103, e as guias tracejadas organizam o detalhe correspondente. Em A a seleção final tem bom fundo e filete lateral, mas o desenho grande e invariável da impressora ainda ocupa uma faixa inteira acima do resultado.

**Tradeoff.** Para resolver o incidente A aponta logo o trabalho certo; para consultar uma fila em pouco espaço B poupa altura e torna a linha ativa bem explícita. A usa parte da área de operação para uma ilustração estática; B abre destacando um trabalho que não precisa de intervenção.

**Prova funcional separada.** A e B: 103 começa bloqueado e 105 aguardando; reenfileirar fica desabilitado sem reposição; cancelar preserva os quatro estados; confirmar muda apenas 103. PASSOU nos dois tamanhos. O PNG final mostra o novo estado, não o passo intermediário de confirmação.

## T3 · Farol de bolso

- **Criatividade/especificidade: B.** Em B o fundo inteiro é uma enseada noturna: silhueta de costa, ondulações que atravessam a base da página, facho unilateral e um pequeno cais com bandeira na saída. A tem identidade de carta impressa, especialmente pela cercadura diagonal e as ondas desenhadas nas casas, mas deixa o mar contido no quadrado de jogo.
- **Hierarquia: A.** A separa o tabuleiro por uma moldura marfim contra fundo liso e agrupa objetivo e contador embaixo do título; após a coleta a frase principal vira “Primeira bateria recuperada”. B preserva o objetivo, mas repete a informação em outra linha (“Duas luzes à deriva”/“Primeira bateria a bordo”) e a moldura tem menos separação do fundo.
- **Legibilidade: A.** As coordenadas escuras na margem clara e o pórtico com seta e topo quadriculado marcam grade e saída em A, inclusive no telefone. Em B, o cais com bandeira é temático, mas menos explícito como destino. B leva vantagem no contador: as duas baterias têm bornes e uma se enche no resultado, enquanto os dois traços inclinados de A são mais abstratos.
- **Acabamento: empate.** A repete o farol do cabeçalho no tabuleiro e organiza o direcional móvel em T, mas sua borda listrada pesa frente às ondas delicadas. B integra cais, sombra das rochas e indicadores de bateria ao cenário; os quatro botões móveis iguais numa faixa horizontal perdem a correspondência espacial de cima/baixo. São dois conjuntos coerentes com custos diferentes.

**Tradeoff.** A torna a saída e o mapa mais explícitos; B comunica melhor o lugar e a bateria recuperada. Não há base para afirmar qual direcional uma pessoa acionaria melhor nem se reconheceria os símbolos sem ajuda.

**Prova funcional separada.** A e B: início (3,2) com 0/2; pedra bloqueia o norte; um passo a leste chega a (3,3) com 1/2, duas pedras e uma bateria restante. Entrada por botão testada no estreito. PASSOU nos dois tamanhos. Não é evidência de uma partida humana, da segunda coleta ou de chegar à saída.

## Não medido

- Usabilidade por pessoas: reconhecimento sem legenda, compreensão espontânea, tempo para achar data/bloqueio/saída, erros, conforto e preferência, inclusive do responsável.
- Tempo de produção, custo, tokens, iterações e eficiência por método; nenhuma atribuição causal nem generalização a outros briefs.
- Leitura com tecnologia assistiva, conformidade integral de acessibilidade, dispositivo físico, variações de zoom/luz, animação e outros estados não retratados. O resultado mobile não tem PNG próprio; o efeito nesse tamanho vem do recibo.
- Originalidade externa/autoria dos desenhos: a especificidade acima é a que aparece na cena, não investigação de procedência.
