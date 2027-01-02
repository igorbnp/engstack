# Tela, tipografia e cor

Pontos de partida para uma tela que se lê bem. Não são leis: mude com motivo, e o assunto manda no estilo.

## Passos

1. **Uma frase**: quem usa, em que situação, e o que faz primeiro. Tudo abaixo serve a ela.
2. **Conteúdo real** antes do estilo: nomes longos, lista vazia, erro, número grande.
3. **Texto**: corpo de 16 a 20 px, rótulo de 13 a 14 em caixa de frase (caixa alta só com motivo), linha de 45 a 75 caracteres, entrelinha de 1,4 a 1,7 no corpo e 1,05 a 1,2 no título; título grande com tracking de `-0,02em` a `-0,05em`.
4. **Níveis**: cada tamanho pelo menos 1,25 vez o anterior. Duas famílias bastam; para números, use `font-variant-numeric: tabular-nums` em vez de uma terceira família mono.
5. **Espaço** numa escala só (4, 8, 12, 16, 24, 32, 48, 64). Mais espaço entre grupos que dentro deles, e mais acima do título que abaixo.
6. **Cor**: neutros primeiro, um destaque, estados à parte. Papéis: fundo, superfície, texto, texto suave, borda, destaque, texto sobre destaque.
7. **Escuro não é inverter**: fundo perto de `#111` a `#1a1a1a`, destaque mais claro, um pouco mais de entrelinha.
8. **Alvo de toque** de pelo menos 44 px no celular; foco visível em todo controle.
9. **Olhe a captura** em desktop e ~390 px, na abertura e depois de rolar, e reduzida a 25%: o que aparece primeiro é a ação da frase do passo 1?
10. **Abertura pelo formato**: notícia, documentação, painel, busca ou utilitário abrem direto no conteúdo; hero só quando marca, produto, evento ou portfólio pedem, evitando o molde 50/50 com faixa de estatísticas e mantendo no máximo uma ação principal.

Ferramenta densa pode pedir corpo de 13 a 14 px e linhas longas. Jogo, cartaz e capa quebram quase tudo de propósito. Diga qual regra quebrou e o que ganhou.

## Parece errado, mexa em

| Parece | Causa comum | Mexa em |
|---|---|---|
| amontoado | espaço igual em tudo | dobre o espaço entre grupos, mantenha dentro |
| tudo igual | níveis próximos | aumente a razão; peso só depois |
| tudo grita | muitos destaques | deixe um, o resto vira neutro |
| cansa ler | linha longa ou entrelinha curta | `max-width: 65ch`, entrelinha 1,6 |
| sujo | cinza puro sobre fundo colorido | puxe o cinza para o matiz do fundo |
| genérico | caberia em qualquer produto | troque o nome pelo do concorrente; o que não muda é enfeite |
| vazio sem graça | sobra espaço sem função | dê peso ao conteúdo, não acrescente enfeite |
| enfeitado sem função | página informativa ou ferramenta com kicker/sobrancelha antes do título, chip/selo decorativo, numeração `01/02` sem sequência, selo `LIVE`/`SCROLL` falso, cartão dentro de cartão ou muro de botões | corte o enfeite; escolha com abas, segmentado ou `select` e agrupe por espaço ou linha; jogo, cartaz e obra preservam o caráter |

## Movimento

Interação em 140 a 240 ms, com `ease-out` e propriedades nomeadas (nunca `transition: all`). Anime só `transform`, `opacity` e `clip-path`; sem laço parado e respeitando `prefers-reduced-motion`.

## Teclado

`Tab` percorre os controles na ordem de leitura; `Enter` e `Espaço` acionam; `Escape` fecha e devolve o foco a quem abriu. **Setas** só em abas, menus, grades e afins: num formulário comum, não se espera nada delas. Prefira `<button>` e `<a>` a `div` clicável.

## Conferir

- Contraste: 4,5:1 no texto e 3:1 em borda e ícone que informam.
- Sem rolagem lateral em 320 px; zoom de 200% não corta nada.
- Role a página: confira cabeçalho rolado, colisões, overflow horizontal, título display cortado e contraste do texto sobre foto no pior ponto; não tape tudo com véu escuro inteiro.
- Estados abertos de verdade: vazio, carregando, erro, sucesso, texto longo.
- [Prova prática visual](../../docs/provas/prova-pratica-visual.md). Medida aprovada não prova beleza: o gosto é do dono.
