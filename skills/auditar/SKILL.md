---
name: auditar
description: Use ao auditar projeto, sistema ou processo por partes, com IA barata no levantamento e IA forte no julgamento, inclusive para uma IA forte melhorar o que uma mais fraca construiu.
---

# Auditar

Uma IA que confere tudo de uma vez olha bem o começo e supõe o resto. Por isso o método é **dividir, levantar, julgar e melhorar**.

Medicao historica de 30/12/2026, sobre 18 problemas conhecidos da mesma casa (uma rodada por linha, salvo a primeira; historico sem recibo guardado no repositorio):

| Quem audita | Acertos | Custo e tempo da IA forte |
|---|---|---|
| IA barata sozinha, tudo de uma vez (11 rodadas) | 5 a 6,5 em média | nenhum |
| IA forte sozinha | 14 | US$ 3,67, 7 min |
| Forte com o levantamento inteiro | 15 | US$ 3,71, 6 min: não poupou nada |
| Forte com dossiê curto, reescrevendo o relatório | 12 | US$ 1,23, 4 min: perdeu achados na reescrita |
| **Forte com dossiê curto, só decidindo** | **15** | **US$ 1,02, 2,5 min** |

O levantamento barato custa à parte, US$ 4 a 5 nesse projeto inteiro. O ganho é poupar a IA forte e não perder achado, não gastar menos no total; com `--base`, que olha só o que mudou, o levantamento encolhe junto.

## Quando usar

- Pedirem para auditar, avaliar por inteiro, dizer o que falta ou o que melhorar.
- Uma IA mais fraca construiu e uma mais forte vai revisar e melhorar.
- Pedido so de avaliar ou analisar (sem autorizar edicao) termina no relatorio e nas decisoes; a etapa 6 (**Melhore**) so executa quando o pedido pedir melhoria ou houver autorizacao explicita.
- Auditoria completa usa `--escopo completo` ou, sem `--escopo`, pedido inequivoco de auditoria completa: exige as dimensoes universais e a medicao de testes. Negacao, duvida, recorte, arquivo alvo ou `--escopo delimitado` usam o escopo delimitado e nao podem ser chamados de completa.

## Quando NAO usar

- Revisão de uma mudança pequena ou PR: use [revisar](../revisar/SKILL.md).
- Alvo com até uns 10 arquivos: uma IA só, seguindo as perguntas abaixo, basta.

## Quem faz o quê

| Etapa | Quem | O que entrega |
|---|---|---|
| Dividir, listar, rodar os testes | programa, sem IA | um pedido por parte e a cobertura |
| Ler, testar, anotar | IA barata, uma por parte, contexto limpo | achados com lugar, prova e conserto |
| Julgar | IA forte, lendo só o dossiê | uma linha de decisão por achado, o que faltou e a ordem; o programa monta o relatório |
| Melhorar | IA forte | o conserto que exige critério e a ordem exata para o resto |
| Repetição e ajuste mecânico | IA barata, com instrução exata e teste | mudança pronta para conferir |

Pedido amplo do dono vale para todas as etapas. Outra IA gasta cota: use as autorizadas, diga antes quantas partes são e comece por poucas em paralelo.

## Fluxo

1. **Prepare.** Escreva objetivo, limites e exemplos citados em separado; exemplo não reduz o escopo.
   `python engstack.py auditoria preparar --alvo <projeto> --saida <pasta fora dele> --pedido "<pedido original>" --testes "<comando>"`
   `--testes` e linha de comando sem operadores de shell (`&&`, `|`, redirecionamento); para shell explicito, use `cmd /c ...` no Windows ou `sh -c ...` no Linux.
   Só o que mudou desde uma revisão: acrescente `--base <revisão>`. Para auditoria completa, use `--escopo completo`; os detalhes das dimensões universais ficam em [dimensoes.md](dimensoes.md) e só entram quando esse escopo é pedido.
2. **Levante.** Entregue cada arquivo de `pedidos/` a uma IA de contexto limpo, sem mostrar as respostas das outras. `geral-escrito` e `geral-caminho` olham o conjunto; com `--escopo completo`, `geral-dimensoes` cobre as dimensões universais e partes manuais entram em `plano.json`. Não pule nenhuma.
3. **Confira a cobertura.** `auditoria conferir --saida <pasta>`. Parte sem resposta, linha inválida, dimensão sem prova/motivo concreto, `NAO_MEDIDO` ou medição de testes ausente (inclusive execução sem casos) é buraco: refaça só ela. Não diga "auditei tudo" com buraco aberto.
4. **Junte.** `auditoria dossie --saida <pasta>` mostra escopo, cobertura das dimensões e resultado dos testes separados.
5. **Julgue, com a IA forte.** Abra só os trechos citados. Confirme cada achado grave e médio, descarte o que não se sustenta e procure o que as partes não veem: pedido mal entendido, solução mais simples, risco entre peças, peça que não deveria existir. Ela grava `decisoes.md` no formato do dossiê, sem reescrever os achados, e `auditoria fechar --saida <pasta>` monta o relatório com tudo; decisões não fecham buraco de cobertura nem medição ausente.
6. **Melhore** (so com pedido de melhoria ou autorizacao explicita; pedido so de avaliar/analisar termina na etapa 5 com relatorio e decisoes). A forte conserta o que exige critério; o repetitivo volta para a barata com ordem exata: arquivos permitidos, comportamento esperado, casos que devem continuar passando e um teste que falha antes. A forte lê o diff, não refaz o trabalho. Meça antes e depois: só fica o que saiu igual ou melhor, e o que já estava bom não se reescreve.
7. **Prove o conserto com quem não o fez.** Outra IA refaz a reprodução e tenta a variante mais simples do mesmo defeito. "Resolvido" dito por quem corrigiu não conta.

## O que não cabe em arquivo

O programa só vê o projeto. Em casa, serviço ou processo, some à mão uma parte para cada item, no mesmo formato:

- **onde roda:** máquinas, ferramentas de IA e o que cada uma recebe ao abrir, contêineres, tarefas agendadas, inicialização, versões;
- **quem precisa saber, sabe?** escolha decisões recentes do dono e procure cada uma no texto que os agentes recebem;
- **uso real:** conte nos registros o que é usado e o que falha, antes e depois da última mudança grande;
- **o que o dono pede de novo e de novo:** pedido repetido aponta peça que falta;
- **o que se perde:** o que só existe em um lugar; procure a cópia nas outras máquinas antes de alarmar.

Para entrar na cobertura e no relatorio, a parte manual tambem precisa constar em `plano.json` (chave `partes`) e declarar `DIMENSAO` em `respostas/` com prova ou motivo concreto; ausência, `NAO_MEDIDO` ou exclusão vaga deixam o relatório `PARCIAL`.

## Perguntas para cada peça

Funciona de verdade? O teste falha quando o código quebra? Alguém usa? Deveria existir, ou há jeito mais simples? O que falta? Feche com **manter, melhorar, fundir, remover ou criar**. Pouco uso sozinho não justifica remover.

## Prova de pronto

- Escopo explícito e cobertura em números, sem buraco; auditoria completa só fecha sem "parcial" com todas as dimensões cobertas ou exclusões justificadas e teste medido. Cobertura não é sucesso do projeto.
- Achados graves confirmados por quem não os escreveu; consertos provados por quem não os fez.
- Um resultado só, em linguagem que o dono entende: conclusão, tabela com veredito e ação, o que falta, plano em ordem e as decisões que são mesmo dele. O detalhe vai para arquivo.
- Sem prova, omissão, `NAO_MEDIDO`, execução sem casos ou orçamento esgotado: o título diz "auditoria parcial" e lista os buracos rastreáveis; nunca chame de completa só por ter olhado arquivos ou PRs.

Fontes do método: [security-audit-skill](https://github.com/cloudflare/security-audit-skill) da Cloudflare (divisão em unidades, MIT), [skills da Trail of Bits](https://github.com/trailofbits/skills) (uma IA por requisito) e [estudo de revisão com outro modelo](https://arxiv.org/abs/2610.01471).
