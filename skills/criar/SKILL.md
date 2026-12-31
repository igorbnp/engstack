---
name: criar
description: Criar tela, texto, diagrama, 3D ou som com direcao propria, acessivel e olhado de verdade. Indice que leva ao guia curto de cada assunto.
---

# Criar

## Quando usar

- Interface, página, painel, diagrama, cena 3D, texto autoral, identidade visual ou som.

## Quando NAO usar

- Backend, CLI sem interface ou correção mecânica sem efeito visual nem textual.

## Abra só o que o pedido usa

| O pedido é | Abra |
|---|---|
| tela, página, tipografia, cor, tema escuro | [tela.md](tela.md) |
| botão, mensagem, artigo, relatório, documentação, conto, roteiro | [texto.md](texto.md) |
| objeto, cena ou jogo em 3D | [3d.md](3d.md) |
| trilha, efeito, som de interface | [som.md](som.md) |
| escolher entre direções visuais, auditar jornada | [comparar.md](comparar.md) |
| referência por finalidade ou por técnica | [repertório](repertorio/README.md) |
| tokens de cor em CSS, JSON e QML | `python -m ferramentas.criacao.tokens --help` |

## Fluxo

1. **Direção antes da forma.** Escreva quem vai usar, o que a pessoa sente ou faz primeiro, e o que reprovaria o resultado.
2. **O assunto manda.** Tire a forma, a cor e as palavras do tema real. Teste: se trocar o nome pelo de outro produto e nada soar errado, ainda está genérico.
3. **Do grande para o pequeno.** Estrutura, depois ritmo, depois detalhe. Não enfeite o que ainda não funciona.
4. **Olhe o que fez.** Abra, capture, escreva três defeitos com o lugar, conserte o pior. Repita até três vezes.
5. **Diagrama**: uma pergunta por desenho, caminho principal evidente, rótulo junto da linha, sem cruzamento evitável. SVG em HTML, offline.
6. **Acessível por padrão**: teclado, foco visível, contraste medido, tela estreita, movimento reduzido.

Os números e tabelas dos guias são pontos de partida. **Exemplo não é molde**: se o seu resultado repete a cor, o objeto ou a frase de um exemplo sem motivo do pedido, refaça.

## Prova de pronto

- UI aberta e exercitada de verdade (teclado, foco e contraste dos pares declarados), ou marcada `NAO_MEDIDO` se nao houver navegador/display.
- Com risco médio ou alto, revisão independente da mudança material.
- Diagramas, fontes e assets carregam offline sem depender de CDN.
- Prosa revisada sem jargao gratuito e som (se houver) desligado por padrao.
