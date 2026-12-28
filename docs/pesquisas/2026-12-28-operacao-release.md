# Pesquisa acumulada — operação, recuperação e release (28/12/2026)

**Base EngStack:** 1e5203921d4b33108c12887057099b9877c019ca. Objetivo: promoção de pacote e configuração testados, saúde ligada ao efeito útil, recuperação demonstrada sem substituir dados ativos. O guia [Operação](../../perfis/operacao.md) complementa Entrega e Serviço, sem nova skill, backend ou CI ativo.

## Decisões e fontes

| Decisão | Evidência primária | Limite |
| --- | --- | --- |
| **ADOTAR** startup, liveness e readiness distintos; provar dependência ocupada/ausente e recuperação. | [Kubernetes probes](https://kubernetes.io/docs/concepts/workloads/pods/probes/); [worker_test.go v1.35.0](https://github.com/kubernetes/kubernetes/blob/v1.35.0/pkg/kubelet/prober/worker_test.go), Apache-2.0: casos de pendência/terminação e comportamento distinto durante deleção. | Referência de lifecycle, não adoção de Kubernetes. Reiniciar não é resposta universal. |
| **ADOTAR** sinais de efeito útil, erros, latência e saturação, reduzidos ao necessário; incidente com fato, contenção, recuperação e contraprova. | Google SRE Book: [monitoramento](https://sre.google/sre-book/monitoring-distributed-systems/), [release engineering](https://sre.google/sre-book/release-engineering/), [postmortem](https://sre.google/sre-book/postmortem-culture/); [canarying](https://sre.google/workbook/canarying-releases/). | Referências conceituais à escala do produto; não copiam infraestrutura nem demonstram eficácia causal local. |
| **ADOTAR** backup consistente, restore em novo destino, RTO/RPO explícitos, rollback do código sobre dados escritos pela versão nova. | [SQLite Online Backup](https://www.sqlite.org/backup.html), [WAL](https://www.sqlite.org/wal.html), [domínio público](https://www.sqlite.org/copyright.html). | API cobre o banco; arquivos externos exigem coordenação própria. Voltar código não equivale a voltar dados. |
| **ADOTAR** CI documental reproduzindo comandos locais, artefato único, promoção independente e autorizada. | [pip 26.2.1 CI](https://github.com/pypa/pip/blob/26.2.1/.github/workflows/ci.yml) e [release](https://github.com/pypa/pip/blob/26.2.1/.github/workflows/release.yml), [MIT](https://github.com/pypa/pip/blob/26.2.1/LICENSE.txt). YAML inspecionado: matriz por destino, job zipapp, agregador com skips explícitos; build e publicação separados por artefatos. [GitHub secure use](https://docs.github.com/en/actions/reference/security/secure-use) e [lockfiles de workflow](https://docs.github.com/en/actions/concepts/security/workflow-dependency-lockfiles). | Upstream usa runners/downloads/gatilhos reais; nenhum foi ativado aqui. Não copiar workflow ou dar permissões de escrita a PR não confiável. |
| **REFERÊNCIA** proveniência e métricas de entrega longitudinal. | [SLSA v1.2 build provenance](https://slsa.dev/spec/v1.2/build-provenance); [DORA métricas](https://dora.dev/guides/dora-metrics/) (tempo da mudança, frequência, recuperação de implantação falha, taxa de falha, retrabalho). | Hash local não certifica SLSA. Sem implantação real, métricas DORA de produção NAO_MEDIDO. |
| **ADIAR** stack de telemetria, cluster, runner, atestação e deploy automático. | As provas abaixo funcionam com Git, Python stdlib e SQLite. | Reavaliar quando uma lacuna medida justificar custo, exposição e autorização. |

Foram examinados código/testes do EngStack, fontes primárias e código/workflows versionados, além das provas sintéticas e comparação de pacote. Busca exploratória em X não trouxe fonte adicional rastreável; não fundamenta as decisões. As referências são de método; não há código de terceiros copiado.

## Evidência empírica anterior — bancada B separada

**Dependência explícita:** projeto sintético Diário de Tarefas, commit 51167a67100e3794e382983ab4ae3326ec75c80b. O produto e o harness dessa bancada não integram esta árvore. Sua reprodução exata exige disponibilizar aquele checkout/harness isolado; os resultados abaixo são o registro do ensaio, não recibo executável a partir desta PR sozinha. Python 3.12.16, SQLite 3.55.0, Linux, apenas loopback. A candidata artificial adicionou marcador de versão; o esquema permaneceu igual. Uma segunda variante incompatível declarou esquema diferente para testar recusa.

| Caso medido | Resultado |
| --- | --- |
| Dois builds do pacote anterior | SHA-256 idêntico: 0366f964b9f413ef44d843f2922fcdf0064b03cc16a00911a2fcb3e052d39f4d. Candidata diferente; manifesto rejeitou digest divergente antes de executar. |
| Backup SQLite online | WAL não vazio, dois eventos confirmados incluídos; 0,22 ms observados. Sem escritor concorrendo durante a cópia. |
| Writer bloqueado | Health de leitura 200, readiness de escrita 503, recuperação sem reinício. Cinco respostas registradas; maior duração 1002 ms (bloqueio provocado). Não é disponibilidade ou p95. |
| Esquema de pacote incompatível | Exit 1 na tentativa de iniciar; banco original byte-idêntico, snapshot igual. |
| Rollback de código | Pacote anterior abriu os quatro eventos gravados pelas duas versões; nenhum perdido, retry sem duplicação, cerca de 0,065 s. Sem migração real. |
| Restore isolado | 2/2 eventos da cópia, dois eventos posteriores não estavam cobertos. Fonte e backup preservados byte a byte; backup truncado recusado. 0,065 s até confirmar uso útil, abaixo do alvo sintético de 5 s. Não substituiu dados ativos. |

Na bancada, os sete casos executados passaram; EngStack proof retornou PASS e verify VALID. Observou-se STALE após alteração do guia e uma nova execução, não reaproveitamento de recibo antigo. Tempos são uma rodada de laboratório, não SLA ou métricas de produção. Nenhuma publicação, assinatura, custo de CI hospedado ou coleta externa ocorreu.

## Prova independente nesta árvore

Execute `python -B -m unittest discover -s testes -p test_operacao.py -v`. Teste stdlib autossuficiente: cria SQLite sintético, mantém WAL não vazio por leitor anterior, faz backup nativo online, confirma ponto, grava evento posterior, restaura em arquivo novo, recusa cópia truncada e verifica preservação de origem e backup. Isso replica o mecanismo central, não a jornada HTTP/rollback do projeto B. Teste a operação real do próprio produto depois.

**NAO_MEDIDO:** migração real, falha elétrica/armazenamento, backup do usuário, produção, CI hospedado, atestação, CPU/RAM físicos, Windows, valor causal comparativo da adoção. Revisão independente antes de promoção.
