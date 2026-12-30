---
name: auditar
description: Auditoria completa por partes, com IA barata no levantamento e IA forte no julgamento. Serve para avaliar projeto, sistema ou processo e para uma IA forte melhorar o que uma mais fraca construiu.
---

# Auditar

Uma IA que confere tudo de uma vez olha bem o começo e supõe o resto. Medido aqui: sozinha, achou de 5 a 6 de 18 problemas conhecidos; dividida em partes, 15. Por isso o método é **dividir, levantar, julgar e melhorar**.

## Quando usar

- Pedirem para auditar, avaliar por inteiro, dizer o que falta ou o que melhorar.
- Uma IA mais fraca construiu e uma mais forte vai revisar e melhorar.

## Quando NAO usar

- Revisão de uma mudança pequena ou PR: use [revisar](../revisar/SKILL.md).
- Alvo com até uns 10 arquivos: uma IA só, seguindo as perguntas abaixo, basta.

## Quem faz o quê

| Etapa | Quem | O que entrega |
|---|---|---|
| Dividir, listar, rodar os testes | programa, sem IA | um pedido por parte e a cobertura |
| Ler, testar, anotar | IA barata, uma por parte, contexto limpo | achados com lugar, prova e conserto |
| Julgar e melhorar | IA forte, lendo só o dossiê | o que é verdade, o que importa e o conserto difícil |
| Repetição e ajuste mecânico | IA barata, com instrução exata e teste | mudança pronta para conferir |

Pedido amplo do dono vale para todas as etapas. Outra IA gasta cota: use as autorizadas, diga antes quantas partes são e comece por poucas em paralelo.

## Fluxo

1. **Prepare.** Escreva objetivo, limites e exemplos citados em separado; exemplo não reduz o escopo.
   `python engstack.py auditoria preparar --alvo <projeto> --saida <pasta fora dele> --pedido "<pedido original>" --testes "<comando>"`
   Só o que mudou desde uma revisão: acrescente `--base <revisão>`.
2. **Levante.** Entregue cada arquivo de `pedidos/` a uma IA de contexto limpo, sem mostrar as respostas das outras. `geral-escrito` e `geral-caminho` olham o conjunto; não pule nenhum.
3. **Confira a cobertura.** `auditoria conferir --saida <pasta>`. Parte sem resposta é buraco: refaça só ela. Não diga "auditei tudo" com buraco aberto.
4. **Junte.** `auditoria dossie --saida <pasta>`.
5. **Julgue, com a IA forte.** Abra só os trechos citados. Confirme cada achado grave e médio, descarte o que não se sustenta e procure o que as partes não veem: pedido mal entendido, solução mais simples, risco entre peças, peça que não deveria existir.
6. **Melhore.** A forte conserta o que exige critério; o repetitivo volta para a barata. Meça antes e depois: só fica o que saiu igual ou melhor, e o que já estava bom não se reescreve.
7. **Prove o conserto com quem não o fez.** Outra IA refaz a reprodução e tenta a variante mais simples do mesmo defeito. "Resolvido" dito por quem corrigiu não conta.

## O que não cabe em arquivo

O programa só vê o projeto. Em casa, serviço ou processo, some à mão uma parte para cada item, no mesmo formato:

- **onde roda:** máquinas, ferramentas de IA e o que cada uma recebe ao abrir, contêineres, tarefas agendadas, inicialização, versões;
- **quem precisa saber, sabe?** escolha decisões recentes do dono e procure cada uma no texto que os agentes recebem;
- **uso real:** conte nos registros o que é usado e o que falha, antes e depois da última mudança grande;
- **o que o dono pede de novo e de novo:** pedido repetido aponta peça que falta;
- **o que se perde:** o que só existe em um lugar; procure a cópia nas outras máquinas antes de alarmar.

## Perguntas para cada peça

Funciona de verdade? O teste falha quando o código quebra? Alguém usa? Deveria existir, ou há jeito mais simples? O que falta? Feche com **manter, melhorar, fundir, remover ou criar**. Pouco uso sozinho não justifica remover.

## Prova de pronto

- Cobertura em números, sem buraco: partes, arquivos, o que ficou fora e por quê.
- Achados graves confirmados por quem não os escreveu; consertos provados por quem não os fez.
- Um resultado só, em linguagem que o dono entende: conclusão, tabela com veredito e ação, o que falta, plano em ordem e as decisões que são mesmo dele. O detalhe vai para arquivo.
- Se o orçamento acabou antes, o título diz "auditoria parcial" e lista os buracos.

Fontes do método: [security-audit-skill](https://github.com/cloudflare/security-audit-skill) da Cloudflare (divisão em unidades, MIT), [skills da Trail of Bits](https://github.com/trailofbits/skills) (uma IA por requisito) e [estudo de revisão com outro modelo](https://arxiv.org/abs/2610.01471).
