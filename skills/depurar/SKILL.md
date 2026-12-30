---
name: depurar
description: Achar a causa de um defeito, reproduzir pela porta da queixa, reduzir, localizar, provar a causa e refazer a queixa antes de declarar corrigido.
---

# Depurar

## Quando usar

- Algo deveria funcionar e não funciona, inclusive "às vezes", "só na máquina dele" ou "ficou lento".

## Quando NAO usar

- Erro de digitação evidente na própria mensagem: corrija e prove.
- Comportamento correto que alguém quer diferente: isso é mudança, use [planejar](../planejar/SKILL.md).

## Fluxo

1. **Escreva a queixa** em uma linha: o que se esperava, o que se viu, onde e desde quando.
2. **Reproduza pela mesma porta da queixa.** Se a pessoa reclamou do relatório, rode o relatório, não a função que você suspeita. Intermitente: repita de 50 a 200 vezes com semente gravada e anote a taxa.
3. **Reduza.** Tire metade da entrada ou dos passos; se ainda falha, continue. Pare quando tirar qualquer peça faz a falha sumir.
4. **Localize.** Já funcionou antes? `git bisect run <teste>`. Nunca funcionou? Meça o valor no meio do caminho e siga para a metade errada.
5. **Uma hipótese por vez**, escrita antes de rodar: "se a causa for X, ao mudar Y verei Z".
6. **Prove a causa.** Ligue e desligue só ela. A falha precisa ir e voltar.
7. **Corrija na origem**, com teste que falha antes e passa depois. Procure o mesmo padrão em outros lugares.
8. **Volte à queixa original.** Se ela continua, há outra causa. Achar um defeito não prova que era aquele.

## Pistas

| Sintoma | Causas frequentes | Primeira medida |
|---|---|---|
| falha às vezes | ordem, tempo, estado compartilhado | fixe semente e ordem; rode sozinho e em grupo |
| só na segunda vez | cache, arquivo ou conexão que sobrou | repita com estado limpo |
| só em outra máquina | versão, codificação, fuso, caminho, fim de linha | compare ambientes; teste acento e espaço |
| some ao pôr log | corrida | grave em memória e imprima no fim |
| passou sem explicação | coincidência | desfaça a correção; a falha tem de voltar |
| erro estranho longe da mudança | dependência ou configuração | confira o que mudou fora do código |
| lento só com dados reais | trabalho que cresce com o volume | meça com 1×, 10× e 100× os dados |

A lista ajuda a começar. Se nada bater, siga o fluxo.

## Remendo ou correção

- Espera fixa (`sleep`) que faz passar esconde a corrida. Espere a condição, com prazo.
- `try` que engole o erro muda a queixa, não a causa.
- Validar na tela um valor que chega errado do banco deixa os outros leitores com o defeito.

## Quando parar

- Causa provada **e** queixa refeita com sucesso; ou
- três hipóteses derrubadas: registre o que foi excluído e troque de método ou peça outro olhar. Repetir a mesma tentativa com ajuste pequeno não é hipótese nova.

## Prova de pronto

- Passos para reproduzir, a causa e a evidência de ligar e desligar.
- Teste que falha sem a correção.
- A queixa original refeita, ou `NAO_MEDIDO` com o motivo. Defeito relevante vira [errata](../../templates/errata.md).
