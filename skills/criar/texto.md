# Texto: microtexto, texto corrido, documentação e ficção

Escolha a parte que serve. A regra de uma atrapalha a outra: "frase curta e direta" ajuda um botão e empobrece um conto.

## Microtexto (botão, erro, vazio, título)

1. Diga o fato, com o dado verdadeiro.
2. Botão: verbo e resultado. Erro: o que houve, o que foi preservado, o que fazer.
3. Troque pelo nome do concorrente. Se continua verdade, não disse nada.

| Fraco | Melhor | Por quê |
|---|---|---|
| "Ops! Algo deu errado." | "O arquivo passa de 20 MB. Envie um menor ou divida em partes." | diz a causa e a saída |
| "Enviar" | "Pedir orçamento" | diz o que acontece depois |
| "Nenhum item encontrado" | "Você ainda não salvou receitas. Toque na estrela de uma delas." | ensina o próximo passo |
| "Mais que um app, uma experiência" | "Abre sem internet e guarda no seu aparelho" | fato no lugar de elogio |

## Texto corrido (artigo, relatório, e-mail, explicação)

1. Quem lê, e o que deve saber ou fazer no fim. Se há amostra de quem assina, o jeito dela vence as dicas daqui.
2. Comece pelo assunto e pare quando a ideia acaba. O fecho que repete o parágrafo sai.
3. Preserve fato, número, citação, condição e grau de certeza. A opinião de quem assina não se suaviza. Faltou um dado: pergunte, não invente.
4. Leia em voz alta. Alguém diria isso, desse jeito, a esse leitor?

Os números da coluna "Melhor" são exemplos: no seu texto, só entra o que foi medido.

| Fraco | Melhor | Por quê |
|---|---|---|
| "É importante destacar que a cópia ocupa 4 GB." | "A cópia ocupa 4 GB." | o anúncio atrasa o dado |
| "Não é só mais rápido. É outra forma de trabalhar." | "O relatório que levava uma hora sai em dois minutos." | negação de algo que ninguém disse |
| "Cortamos o tempo pela metade. Sem atalho. Sem truque." | "Cortamos o tempo pela metade sem tirar nenhuma conferência." | frase picada também é fôrma |
| "Rápido, intuitivo e eficiente." | "Abre em menos de um segundo." | o trio enfeita, o número informa |

"Não perdemos as cópias. Perdemos a senha." fica: a negação corrige um engano real. Trocar o burocrático por frases curtas de efeito só muda de máquina. Se o texto já soa natural, mexa o mínimo.

## Documentação

1. Quem lê e o que quer fazer ao terminar.
2. Resultado primeiro, depois os passos, depois o porquê.
3. Todo comando foi executado como está escrito, num ambiente limpo.
4. Diga o limite: o que não funciona, o que não foi medido.

## Ficção

1. O efeito em três palavras. Desejo, obstáculo e risco em uma frase.
2. Cinco detalhes que só aquele lugar tem.
3. Rascunho inteiro antes de polir.
4. Revise em passes separados: estrutura, cena, frase, som. Leia em voz alta.

| Parece | Mexa em |
|---|---|
| personagem diz o que sente | troque por gesto, objeto ou silêncio |
| fim explica a moral | corte o último parágrafo e releia |
| todos falam igual | dê a cada um o que evita dizer |
| bonito e sem gente | falta alguém querendo algo |
| ritmo de lista | varie o tamanho das frases e a abertura dos parágrafos |

## Conferir

```sh
python -m ferramentas.criacao.prosa lint texto.md
```

Aponta clichê, travessão em excesso, frase longa e fechos repetidos. É lista de suspeitos: português legítimo pode cair nela, e passar no lint não quer dizer que está bom. Para voz de autor use `--voz-pessoal`. A contagem não é nota de qualidade.

A parte de texto corrido aproveita ideias de [Brazilian Humanizer](https://github.com/freitasbtw/brazilian-humanizer) e [Sepia](https://github.com/Nanako0129/sepia), ambos MIT.
