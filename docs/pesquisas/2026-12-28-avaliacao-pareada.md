# Pesquisa — medir eficácia sem ampliar burocracia

Recorte: EngStack oficial `1e5203921d4b33108c12887057099b9877c019ca`, integração
descartável dos 15 PRs `d0a1a587c5beda84fea5d2396b769cf32b9bc9c5`.
A qualificação anterior mediu um H1 (ambos 17/17 subcasos). Os relógios
55 s até validação e 119 s até commit + recibos não têm o mesmo ponto final;
não permitem afirmar overhead percentual. Este PR complementa a metodologia
do #9 com um verificador de recibos **opcional**, sem gate novo no modo Casa,
sem automatizar agente ou instalar dependência.

## O que garimpei e como apliquei

| Fonte efetivamente examinada | Consequência no método, e limite |
| --- | --- |
| [NIST/SEMATECH, observações pareadas](https://www.itl.nist.gov/div898/handbook/prc/section3/prc311.htm) | A unidade é a tarefa pareada, não cada asserção dentro dela. Pareamentos ausentes permanecem visíveis; não aplicar teste estatístico sem desenho/amostra apropriados. |
| Kohavi, Tang, Xu, *Trustworthy Online Controlled Experiments*, Cambridge, 2020, [cap. 7](https://www.cambridge.org/core/books/abs/trustworthy-online-controlled-experiments/metrics-for-experimentation-and-the-overall-evaluation-criterion/0A8BF7F06A1338FF6D10C49F4CD8A198), [cap. 13](https://www.cambridge.org/core/books/abs/trustworthy-online-controlled-experiments/instrumentation/881B95EF2117606FFA9AD3EBFFB8592E), [cap. 21](https://www.cambridge.org/core/books/abs/trustworthy-online-controlled-experiments/sample-ratio-mismatch-and-other-trustrelated-guardrail-metrics/BE8B585FB88A367032D188A02D3F777C) (resumos públicos da editora, não leitura integral) | Definir métrica e instrumentação antes da execução; averiguar perdas na amostra e confiabilidade. Adaptar à bancada pequena, sem importar automaticamente OEC agregado, SRM estatístico ou processo de plataforma online. |
| [METR, RCT de produtividade 2025](https://metr.org/blog/2025-07-10-early-2025-ai-experienced-os-dev-study/), [mudanças no desenho 2026](https://metr.org/blog/2026-02-24-uplift-update/), [avaliação algorítmica x holística](https://metr.org/blog/2025-08-12-research-update-towards-reconciling-slowdown-with-time-horizons/) | Medir o trabalho até o mesmo resultado, não sensação de velocidade. A própria equipe documenta seleção de participantes e dificuldade de medir tempo com agentes simultâneos: não transplantar números históricos, nem comparar segundos de atividades diferentes. |
| [Anthropic, avaliações de agentes](https://www.anthropic.com/research/demystifying-evals-for-ai-agents), [ferramentas com evals inéditos](https://www.anthropic.com/research/writing-tools-for-agents) | Resultado demonstrado e não apenas conversa; revisão de asserções e casos inéditos separados de ajuste. Não inferir uso real de modelo local a partir de bancada remota. |
| Anthropic [comparator.md](https://github.com/anthropics/skills/blob/719bc4d770751e89b8937629f83a2f87bcdef070/skills/skill-creator/agents/comparator.md), [grader.md](https://github.com/anthropics/skills/blob/719bc4d770751e89b8937629f83a2f87bcdef070/skills/skill-creator/agents/grader.md), [aggregate_benchmark.py](https://github.com/anthropics/skills/blob/719bc4d770751e89b8937629f83a2f87bcdef070/skills/skill-creator/scripts/aggregate_benchmark.py), [issue #518](https://github.com/anthropics/skills/issues/518), [licença da skill](https://github.com/anthropics/skills/blob/719bc4d770751e89b8937629f83a2f87bcdef070/skills/skill-creator/LICENSE.txt) Apache-2.0. | Li arquivos no commit, sem rodar código de terceiros. Comparator separa identidade, grader exige evidência substantiva. Porém o agregador desse pin pula execuções sem grading, utiliza zero como default de métricas ausentes e pode usar output_chars como tokens; a issue relata uma execução sem ferramenta que recebeu nota por intenção. São leituras/relato, não medição do EngStack nem afirmação de falha universal do produto. Nossa rotina preserva denominador e null, nunca converte caracteres em tokens. |
| SWE-bench [harness/grading.py](https://github.com/SWE-bench/SWE-bench/blob/02e7a74ffd0b707aab73d203fe87bdc7c76afc8e/swebench/harness/grading.py), [testes de skipped](https://github.com/SWE-bench/SWE-bench/blob/02e7a74ffd0b707aab73d203fe87bdc7c76afc8e/tests/test_grading_skipped.py), MIT. | Li implementação e testes de regressão de casos não executados; o teste remoto demonstra a importância de preservar o denominador em vez de dar sucesso por ausência de resultado. Não importei o harness; nossa convenção conserva NAO_MEDIDO distinto de falha funcional. |
| Radar X: [história agregada sobre Verified](https://x.com/i/trending/2026026399778189419) e [CursorBench](https://x.com/i/trending/2032162913444905149), não post original verificável. Rastreado para [auditoria OpenAI do Verified](https://openai.com/index/why-we-no-longer-evaluate-swe-bench-verified/), [nova auditoria de SWE-bench Pro](https://openai.com/index/separating-signal-from-noise-coding-evaluations/), [metodologia CursorBench](https://cursor.com/blog/cursorbench) e [experimentos no harness](https://cursor.com/en-US/blog/continually-improving-agent-harness). | O radar levou a críticas de contaminação, testes que recusam solução válida, tarefas representativas e observação do trade-off latência/correção. Fontes são autores/operadores do benchmark; não transformar ranking/post em escolha de modelo ou ganho causal local. |

Estratégia adotada: registro mínimo guiado por decisão real; teste A/B somente
quando uma mudança promete benefício. Guardas de validade e resultado do
produto separados; condições incompatíveis não geram delta. Não há score
global, teste de significância, recomendação automática ou telemetry externa.

## Contraprovas locais e aplicação

As fixtures `testes/fixtures/pareado/` de exemplo são sintéticas. Testes
unitários exercitam: marco diferente/faltante, mesma janela e unidade,
zero medido versus null, par ausente, mudança do plano, orçamento, ocultação
não confirmada, julgamento pelo autor, artefato/oráculo antigo, falha crítica
e caso omitido. O exemplo 55 s smoke A versus 119 s handoff B deve emitir
NAO_MEDIDO em ambos os deltas. Uma documentação dizendo que passou, sem
caso e referência de prova, não produz PASSOU.

Aplicação a **dois ensaios de trabalho sintético reais H2/H3** (não a tempo de
produção). O orquestrador enviou autores frios em clones separados, tarefa
idêntica por par, 5 min, modo invertido na segunda tarefa. Os contratos
originais, juiz e resultado foram preservados separadamente pelo orquestrador
(ZIP privado de fonte/provas, SHA-256
`14238a7fd5b4e0840ed0d231396d58c6be4c7d13342d7ab15e483634d3dc1d2c`).
Aqui, `h2/` e `h3/` são **registros retrospectivos derivados** dos contratos
congelados antes das execuções, não pré-registros novos. Grade original,
referências, horários e commits constam nos JSONs. Conferi os hashes dos
resultados, do smoke em seed/ambos os commits e os tempos dos commits.
Conferi também que entre handoff comum e commit final do método no H2 só
mudaram os dois arquivos de evidência; não houve mudança de código/testes
README ou smoke. No H3, o diff rastreado estava vazio e a cauda manteve os
recibos privados, não enviados ao Git. Início, primeiro smoke, horário de
Proof e demais tempos vêm do relato do orquestrador em segundos UTC; não
há instrumentação monotônica independente.

| Tarefa | Condição | Oráculo independente | início → smoke (s) | início → handoff comum (s) | cauda adicional (s) |
| --- | --- | ---: | ---: | ---: | ---: |
| H2, fila JSON Python | A: sem stack | 12/12 | 46 | 191 | não aplicável |
| H2 | B: candidata dos 15 PRs | 12/12 | 73 | 106 | 80 |
| H3, planner Node | A: candidata dos 15 PRs | 10/10 | 32 | 70 | 16 |
| H3 | B: sem stack | 10/10 | 32 | 79 | não aplicável |

As caudas incluem intervalos de espera; não equivalem à totalidade da
cerimônia. H2 B registrou Proof PASS/VALID às 13:56:45 UTC; o commit de
evidência às 13:57:24 UTC. H3 A iniciou processamento extra às 13:59:37
UTC e terminou às 13:59:41, após o handoff às 13:59:25. Os testes próprios
não usam o mesmo denominador, logo não representam comparação de qualidade.

**Resultado:** ambos os braços passaram todos os casos ocultos observados;
nenhuma diferença de qualidade constatada nessa amostra de duas tarefas.
Versão exata do modelo e ferramentas não foram atestadas; o oráculo não
foi incluído no prompt ou checkout do autor, mas não há prova de exclusão
por permissões nem recibo explícito da calibração positiva e negativa da
revisão exata. Tokens/custos ausentes. A rotina retorna NAO_MEDIDO para
deltas formais (guarda de comparabilidade) e eficácia causal. Conservar os
tempos brutos, não inferir razão de overhead ou universalizar para projetos
longos. A cauda de H2 mostra que um recibo extra pode consumir tempo; o ganho
de handoff foi testado uma vez em extensão exploratória do H2 (abaixo).
Próxima decisão: selecionar tarefas de manutenção e handoff mais longas,
calcular tempos com marcos idênticos e medir custo e recuperação de maneira
controlada antes de tornar uma etapa obrigatória.

### Extensão H2: handoff frio

O orquestrador repetiu em clones isolados dos dois artefatos finais, mesmo
brief e 7 requisitos de recuperação, sem conversa anterior ou rede.
Rótulos ocultos até avaliação, mas o conteúdo pode revelar a condição.
Horários/observações abaixo são do orquestrador, não nova execução deste PR.

| Receptor | Condição revelada | início → fim UTC | tempo (s) | requisitos |
| --- | --- | --- | ---: | ---: |
| X | Casa final | 14:01:17–14:01:38 | 21 | 7/7 |
| Y | sem stack | 14:01:23–14:01:53 | 30 | 7/7 |

Ambos recuperaram pin, reproduziram os nove subprocessos CLI (incluindo
duplicata, não mutação e retorno 2), os próprios testes do artefato e a
limitação de escritor não concorrente; hashes intactos. Testes próprios de
X: 6, 2,086 s; de Y: 11, 3,799 s. Não são cargas idênticas. Resultado:
ambos conseguiram recuperar, sem diferença de qualidade observada. A
diferença descritiva de 9 s inclui as cargas distintas, sem estimativa
causal do ganho do recibo. Próximas repetições devem congelar também a
mesma jornada de reexecução/bench e separar leitura de teste efetivo.

Repetir a **leitura dos registros**, não confundir com novo julgamento:

```sh
python -B -m ferramentas.qualidade.pareado testes/fixtures/pareado/h2/plano-derivado.json testes/fixtures/pareado/h2/resultados.json
python -B -m ferramentas.qualidade.pareado testes/fixtures/pareado/h3/plano-derivado.json testes/fixtures/pareado/h3/resultados.json
python -B -m unittest discover -s testes -p 'test_pareado.py' -v
```

A prova de autoria/julgamento real depende dos bundles locais e dos recibos
autorizados que referenciam os hashes. Este repositório não precisa de dados
privados, logs brutos ou consumo de Codex para repetir o verificador.


## Errata da revisão independente (portabilidade e calibração)

Na revisão inicial `e134eccfe9364b1997fd9ce1bfad55e514a34d46`, o revisor
reproduziu erro de codificação com stdout ASCII estrito e texto Unicode,
erro não controlado com surrogate isolado e uma comparação formal PASSOU
sem guarda de calibração do oráculo. A correção universal é emitir JSON
ASCII com escapes que preservam Unicode válido ao decodificar, rejeitar
texto que não codifica em UTF-8 e normalizar a mensagem de erro para stream
ASCII. A guarda `oraculo_calibrado` é nullable; false, null e ausência em
registro anterior impedem delta formal, sem apagar qualidade observada.
H2/H3 não têm recibo exato dessa calibração: marcada null, sem retroinventar
evidência. Os negativos locais reproduzem os três casos, preservam bytes e
confirmam saída sem traceback; a função continua opt-in, sem gate diário.


Contraprova post-hoc independente: depois das execuções, o revisor rodou
os oráculos congelados nos seeds originais de H2 e H3. H2 teve 1/12 e
H3 0/10, ante 12/12 e 10/10 dos dois braços finais. Isso sustenta
sensibilidade ao menos nesses estados negativos; não transforma a
calibração em prévia, não prova rejeição de todos os erros e não descarta
falsos negativos para uma implementação válida. A guarda permanece null.
