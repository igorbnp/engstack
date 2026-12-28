# Rito proporcional: menos cerimonia, sem menos evidencia

## Pergunta e escopo

Pode uma tarefa pequena e reversivel usar menos contexto/documentos, sem que o
modo rapido sirva para suavizar uma mudanca de impacto alto? Esta onda avalia o
contrato do roteador offline, nao o rendimento geral de um agente. Base oficial
`1e5203921d4b33108c12887057099b9877c019ca`; candidata combinada anterior
`d0a1a587c5beda84fea5d2396b769cf32b9bc9c5` lida para nao repetir regras de
rastreio, prova funcional, mapa de superficies ou workflows.

Alvo: rapida e somente baixo risco; se a consequencia declarar risco maior,
retornar Casa e motivo explicito; nunca reduzir prova minima frente a Casa em
baixo risco. Livre continua opt-out explicito. Um roteador orienta, nao executa
testes, reconhece automaticamente o codigo ou autoriza acoes. Sem novo skill,
template, instalacao ou dependencia obrigatoria.

## Pesquisa e contradicao (quatro canais)

### 1. Codigo e evidencias locais

A funcao `build_route` da base tem tabela de pesquisa por risco/intencao, mas
`rapido` devolve apenas verdade operacional em `provas_minimas` e, para alto
risco, recomenda revisao sem ativar a rota Casa. Assim:

```bash
python engstack.py route --intencao construir --risco alto --modo rapido --json
```

Na base: rc0, modo rapido, uma skill, sem prova positiva/negativa no resultado.
No baixo risco, a propria skill construir pede testes e check, portanto existe
uma contradicao entre instrucoes e campos de rota. O default medio tambem aceita
rapido quando o chamador omite risco. Nao e prova calculada de que agentes omitiram
testes; e um contrato de orientacao que pode induzir essa omissao.

No H1 da bancada anterior, dois bracos resolveram 17/17 subcasos. Tempos ~55 s
ate validacao e ~119 s ate commit nao tem o mesmo ponto final; nao medem
overhead comparavel. No H2 a equipe observou um recibo bruto de prova recusado
pelo proprio check de stage (marcador de aprovacao). A correcao operacional e
reter recibo bruto em armazenamento local privado e registrar procedencia
sanitizada, nao afrouxar o scanner. A reproducao fria continua obrigatoria
quando a alegacao depende dessa prova. Este trabalho nao tenta medir novamente
H1/H2 nem afirmar reducao de tokens com base em suas observacoes.

### 2. Fontes primarias, engenharia e livros

- Poppendieck & Poppendieck, [Lean Software Development (2003), amostra da
  editora](https://www.informit.com/content/images/9780321150783/samplepages/0321150783.pdf):
  remover desperdicio, aprender pelo feedback e preservar capacidade de mudar.
  Aplicacao: minimizar transcricoes e verificar comportamento cedo, nao remover
  teste devido ao tamanho textual da alteracao.
- Forsgren, Humble & Kim, [Accelerate](https://itrevolution.com/product/accelerate)
  e DORA, [Streamlining change approval](https://dora.dev/capabilities/streamlining-change-approval/):
  revisao no fluxo e automacao em vez de burocracia externa generalizada;
  escalar decisoes de risco material. Resultados organizacionais nao medem este
  agente ou roteador.
- Humble & Farley, [Continuous Delivery, trecho da editora sobre pipelines](https://www.informit.com/articles/article.aspx?p=1621865&seqNum=2)
  e Fowler, [Continuous Integration](https://martinfowler.com/articles/continuousIntegration.html):
  prova barata cedo, investimento crescente em ambientes mais representativos.
  A prova de comportamento e o custo/risco determinam profundidade.
- Fowler & colaboradores, [Harness engineering for coding agent users](https://martinfowler.com/articles/harness-engineering.html):
  sensores de feedback escolhidos por custo e criticidade ao longo da entrega,
  sem repetir sensores caros a cada microedicao.
- Anthropic, [Effective context engineering](https://www.anthropic.com/research/effective-context-engineering-for-ai-agents):
  contexto pequeno e recuperado quando necessario; [Demystifying evals](https://www.anthropic.com/research/demystifying-evals-for-ai-agents):
  avaliar o efeito externo e varias tentativas, nao a narracao do agente.

### 3. GitHub: implementacao, lacuna e teste upstream

- Matt Pocock, pin `a4351dd7ce7ab86cc94a183efb05abaccbae2470`:
  [ask-matt](https://github.com/mattpocock/skills/blob/a4351dd7ce7ab86cc94a183efb05abaccbae2470/skills/engineering/ask-matt/SKILL.md),
  [limites de fase](https://github.com/mattpocock/skills/blob/a4351dd7ce7ab86cc94a183efb05abaccbae2470/skills/engineering/ask-matt/PHASE-BOUNDARIES.md)
  e [implement](https://github.com/mattpocock/skills/blob/a4351dd7ce7ab86cc94a183efb05abaccbae2470/skills/engineering/implement/SKILL.md).
  O roteador aponta TDD isolado para comportamento concreto, fluxo mais denso
  para incerteza ampla e handoff apenas quando contexto realmente viaja.
  Na [issue #197 fechada](https://github.com/mattpocock/skills/issues/197), o
  autor do relato descreve friccao para decidir a sequencia de skills; e relato,
  nao benchmark nem prova de que toda sugestao virou implementacao.
- Cursor/pstack, pin `3f7f415a493a0d5d42c8a178469f0146e8e7f6a1`:
  [no-prose](https://github.com/cursor/plugins/blob/3f7f415a493a0d5d42c8a178469f0146e8e7f6a1/pstack/skills/no-prose/SKILL.md),
  [eval](https://github.com/cursor/plugins/blob/3f7f415a493a0d5d42c8a178469f0146e8e7f6a1/pstack/skills/poteto-mode/playbooks/eval.md),
  [bug-fix](https://github.com/cursor/plugins/blob/3f7f415a493a0d5d42c8a178469f0146e8e7f6a1/pstack/skills/poteto-mode/playbooks/bug-fix.md),
  [benchmark-checklist](https://github.com/cursor/plugins/blob/3f7f415a493a0d5d42c8a178469f0146e8e7f6a1/pstack/skills/benchmark-checklist/SKILL.md).
  A [PR #1422](https://github.com/cursor/plugins/pull/1422) vincula a mudanca de
  texto a desenho de experimento e verificacao documental; o
  [check-pstack-docs.mjs](https://github.com/cursor/plugins/blob/3f7f415a493a0d5d42c8a178469f0146e8e7f6a1/scripts/check-pstack-docs.mjs)
  inspeciona links, nomes e contagens, nao eficacia causal das instrucoes. O
  mecanismo relevante e substituir regra mecanica por verificacao e manter
  julgamento sob demanda; nao copiar a automacao de terceiros.
- X: [resumo indexado sobre lancamento de Matt Pocock](https://x.com/i/trending/2067299651783680433)
  levou a conferir os arquivos acima. Post original nao confirmado nesta
  rodada; numero viral de economia de tokens nao foi usado nem reproduzido.

### 4. Evidencia externa que contraria prescricoes universais

- [Gloaguen et al., v3](https://arxiv.org/abs/2602.11988v3): arquivos de contexto
  nao melhoraram significativamente sucesso no recorte e aumentaram custo
  medio; instrucoes humanas nao padrao continuam uteis.
- [Lulla et al., v2](https://arxiv.org/abs/2601.20404v2): 124 PRs em 10
  repositorios; resultados de tempo e tokens com AGENTS.md foram melhores no
  recorte. Outro desenho e populacao: nao contradicao resolvida por slogan.
- [SkillsBench, v4](https://arxiv.org/abs/2602.12670v4): avaliacao emparelhada
  em 87 tarefas / 18 configuracoes; skills curadas focadas tiveram resultados
  melhores que pacotes extensos. Os numeros nao se transferem ao Engstack.
- [Measuring Flow and Friction for Developers](https://research.google/pubs/measuring-flow-and-friction-for-developers-part-6-measuring-flow-and-friction-for-developers/):
  fluxo/friccao importam alem de um numero de throughput. Para agentes,
  comparar resultado, revisoes, espera e custo de contexto.

Decisao: corrigir contradicao mecanica demonstrada e reaproveitar evidencias,
nao eliminar controles de risco ou concluir que mais/menos texto sempre ganha.
Passagem independente pedida ao integrador; a avaliacao causal geral fica
`NAO_MEDIDO` ate tarefas novas, pareadas, repetidas, com limites congelados e
revisor cego.

## Uso proporcional (nenhuma nova etapa obrigatoria)

| Situacao | Caminho | Evidencia / registro |
| --- | --- | --- |
| Consulta direta ou alteracao conhecida, reversivel, sem efeito material | Rapido se selecionado; Casa ainda e default | A mesma resposta, teste/diff/PR com efeito esperado, fronteira, alvo/revisao, comando e resultado, limite nao medido. Sem ADR/ficha extra por formalidade. |
| Incerteza, mudanca material ou risco medio | Casa | Pesquisa focada; revisao independente da mudanca material e provas relevantes. Reaproveitar contrato existente; novo ADR apenas para decisao material. |
| Alteracao em dados duraveis com impacto na preservacao, quebra de contrato publico, permissoes/fronteira de acesso, efeito externo ou irreversivel | Casa, risco alto | Contrato/autoridade explicitos, prova positiva e negativa, rollback/perda quando aplicavel, errata para defeito, revisor independente. |
| Produto, decisao ou retomada com mudanca de agente, ambiente ou dono | Rota correspondente | Acrescente ficha/recibo quando realmente resolver handoff ou verificacao; referencie o artefato em vez de copiar. |

`--impacto` e declarativo e monotono: incerteza material eleva pelo menos a
medio; efeitos altos elevam a alto. Se quiser Rapido e o risco for maior, o
resultado orienta Casa; nao executa nada. Um risco declarado baixo por engano,
sem efeito sinalizado, nao e detectado automaticamente: reavaliar ao ler a
fronteira real ou descobrir efeito novo. O roteiro jamais amplia permissoes.
`memoria_ativa` e disponibilidade, nao obrigacao de consulta/gravar toda tarefa;
`orquestracao_ativa` nao fixa quantidade de agentes. Livre explicitamente
escolhido desabilita metodo, sem dispensar seguranca/autorizacao.

Guarde uma fonte de verdade. Recibos brutos podem conter dados ou marcadores
recusados pelo check; use temporario/artefato privado autorizado, sem ecoar,
publicar ou enfraquecer scanner. Registre no Git apenas resultado sanitizado,
comando reproduzivel, revisao/alvo e lacunas; se houver mudanca de checkout,
reexecute antes de declarar validade. `proof verify` quando contratado exige
o recibo real; texto sanitizado nao o substitui. Sem novo requisito de gerar
recibo Engstack duplicado se a suite equivalente ja prova o efeito no recorte.

## Evidencia de bancada reproduzivel

- `python -B -m unittest discover -s testes -p test_roteamento_proporcional.py -v`
  exercita a CLI real, todos os efeitos, modos (incluindo Livre), desconhecido,
  monotonicidade, default, saidas em JSON e texto e as oito intencoes.
- Contraprova: fixture descartavel local com dois programas diferindo em uma
  linha. Ambos `check --staged` LIMPO, ambos rc0 ao acrescentar item; oraculo
  sobre JSON final aprova preservacao do anterior e reprova a variante que
  sobrescreve a lista. A declaracao de efeito em dados duraveis eleva
  `baixo/rapido` a alto/Casa e seleciona prova e revisao. Nao e simulacao de
  ataque, nao usa dados reais e nao afirma que a rota executa oraculo.
- Caso simples: helper de diagnostico interno com um rotulo corrigido; um
  unico teste existente retorna rc1 antes e rc0 depois, staged LIMPO e apenas
  dois arquivos (codigo e teste), sem artefatos documentais adicionais.
- Os mesmos nove testes copiados para clone descartavel da base: rc1;
  treze falhas de assercao e nove erros de subcasos (inclui opcao inexistente).
  Sem depender desses erros, chamada antiga alto/rapido rc0 devolvia rapido,
  e baixo/rapido omitia provas funcionais, evidenciando defeito preexistente.

### Custo observado (somente processo CLI, nao produtividade do agente)

Linux x86_64, Python 3.12.16; 20 chamadas por braco em ordem alternada
A/B e B/A, mesmo comando `route --intencao construir --risco baixo --modo rapido --json`.
Todos 40 rc0, JSON interpretavel e modo/risco esperados. Base mediana 37,92 ms
(min 33,09, max 80,96); candidata mediana 38,28 ms (34,95–41,47). Dispersao
sobreposta: nao houve diferenca medivel de inicializacao neste ensaio.
JSON Casa comum idêntico (555 B); Rapido cresceu de 438 para 518 B somente
pelas provas explicitas, nao uma promessa de token economizado. Campos
adicionais de escalonamento aparecem apenas quando pertinentes.

| Rota baixo/construir | Base: skills / bytes das skills referenciadas / provas | Candidata |
| --- | --- | --- |
| Casa | 3 / 5.796 B / 2 | 3 / 5.796 B / 2 |
| Rapido | 1 / 2.079 B / 1 | 1 / 2.079 B / 3 |

Rapido mantem a reducao de leitura ja existente e preserva provas da intencao;
nao se afirma que o agente abriu esses arquivos, bytes nao sao tokens. Nenhum
novo skill ou template. AGENTS.md de 38 para 40 linhas, abaixo do limite
existente. Eficacia da recomendacao, economia de tempo na tarefa inteira,
custo de contexto, reducao de retrabalho e ganho de handoff sao `NAO_MEDIDO`
por esta PR. Um ensaio futuro deve congelar os mesmos pontos de tempo:
primeira prova valida, handoff comum e comprovantes adicionais, e avaliar
receptor frio, sem misturar qualidade e custo numa media.

Regra de parada: quando a tarefa cumpre prova do efeito e preservacao, nao
criar documento extra para elevar nota ou reexecutar suite identica sem
mudanca/necessidade de outro observador. Repetir quando a revisao, o destino,
o escopo ou a prova mudarem. Revisao independente mantem-se quando exigida.
