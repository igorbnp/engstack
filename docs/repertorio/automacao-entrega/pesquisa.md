# Pesquisa: como decidir sem aumentar o processo por inércia

**Recorte verificado em 28/12/2026.** Ensaios repetidos em Linux x86_64, CPython 3.11.16, SQLite 3.53.1, sem instalar pacotes.

**Pergunta:** quando um comando local, uma fila, um lockfile ou um manifesto bastam e qual evidência justificaria uma plataforma mais pesada? Recorte: escolhas transferíveis entre projetos. Não mede as ferramentas que um host específico tem hoje.

**Antes de pesquisar:** sucesso seria achar ao menos um falso verde na construção, na repetição de operação e no consumo do pacote; o catálogo não poderia transformar uma comparação em exigência obrigatória. Contraexemplos são mais úteis que acumular nomes.

## Ponto de partida, diferenças e limites

Base do EngStack: `21dd4f01ea18cbcff7737e53e0c4f8b85eb21745`. [Construir](../../../skills/construir/SKILL.md) já exige convenções locais e proíbe instalação global oculta. O [contrato](../../../perfis/entrega.md) separa descoberta, construção, transferência, inicialização e efeito; exige prova de restauração e aprovação independente. Os perfis de [biblioteca](../../../perfis/biblioteca.md), [serviço](../../../perfis/servico.md), [CLI](../../../perfis/cli.md), [web](../../../perfis/web.md), [Linux](../../../perfis/desktop-linux.md), [Windows](../../../perfis/desktop-win.md), [Android](../../../perfis/android.md) e [Godot](../../../perfis/godot.md) **já** distinguem, por exemplo, wheel instalado fora do checkout, rollback com dados, SDK e execução no alvo. Não faltava outro gate global. Faltavam alternativas proporcionais e uma forma barata de observar falhas que parecem sucesso.

Canais: leitura da revisão local → confronto entre produtores de ferramentas e operadores independentes → caso upstream com código, teste, nota de versão e licença → ensaio autoral com contraprovas. Busca no X por `"reproducible builds" "wheels"` e `"hidden files" "upload-artifact"` não produziu postagem primária verificável que acrescentasse evidência. Nada foi adotado por popularidade ou por postagem sem demonstração. Para recursos que mudam, revalidar a versão escolhida no momento do uso; o tag histórico estudado não recomenda instalar essa versão hoje.

## Evidências primárias por decisão

### S1
[systemd.timer](https://www.freedesktop.org/software/systemd/man/latest/systemd.timer.html) distingue relógio de calendário e monótono; `Persistent=` pode recuperar disparo perdido de calendário, não reproduzir todos os intervalos. [Kubernetes CronJob](https://kubernetes.io/docs/concepts/workloads/controllers/cron-jobs/) descreve criação aproximada, concorrência e horários perdidos: `Forbid` só vale entre jobs do mesmo CronJob. **Transferir** a pergunta “pode repetir, atrasar, ser suprimido?”; **não transferir** o cluster para a máquina do usuário.

### S2
[AWS Builders’ Library: safe retries](https://aws.amazon.com/builders-library/making-retries-safe-with-idempotent-APIs/) trata a chave emitida pelo cliente, a intenção e a resposta semanticamente equivalente; [timeouts, retries and backoff](https://aws.amazon.com/builders-library/timeouts-retries-and-backoff-with-jitter/) alerta sobre amplificar falhas repetindo em camadas. O [padrão outbox do autor](https://microservices.io/patterns/data/transactional-outbox.html) separa o commit local do envio e observa que um relay pode publicar mais de uma vez. A [documentação de transações sqlite3 3.11](https://docs.python.org/3.11/library/sqlite3.html#how-to-use-the-connection-context-manager) fundamenta a confirmação/reversão do modelo local. A fixture não valida duas bases, filas externas, morte do SO ou retenção indefinida. Para adotar nesses casos, testar casos tardios, concorrentes e falha entre commit e efeito remoto na infraestrutura autorizada.

### S3
[GitLab resource groups](https://docs.gitlab.com/ci/resource_groups/) apresenta a diferença entre exclusão mútua e os modos de ordenação. Para um deploy só, uma coordenação manual documentada pode custar menos; múltiplas pipelines pedem prova explícita sobre qual revisão pode ativar por último. Não foi provisionado GitLab.

### S4
[npm ci, documentação v11](https://docs.npmjs.com/cli/v11/commands/npm-ci/) descreve instalação limpa, lock exigido e erro por divergência; opções que alteram a árvore precisam estar alinhadas com a criação do lock. [Cargo build](https://doc.rust-lang.org/cargo/commands/cargo-build.html) separa `--locked` de `--offline`; `--frozen` combina ambos. Não confundir “não atualizar resolução” com “dependências e compilador já disponíveis”. Aqui não houve instalação npm/Cargo.

### S5
A comunidade [Reproducible Builds: metadados de arquivo](https://reproducible-builds.org/docs/archives/), [ordem de entrada](https://reproducible-builds.org/docs/stable-inputs/) e a [especificação SOURCE_DATE_EPOCH](https://reproducible-builds.org/specs/source-date-epoch/) explicam mecanismos distintos de variação. Em [Python ZipInfo](https://docs.python.org/3.11/library/zipfile.html#zipinfo-objects), data e atributos fazem parte de cada entrada. Ensaio usa ZIP sem compressão, duas datas sintéticas, ordem explícita e metadados fixos. Não testa cada compressor, SO, locale, toolchain, resolução de dependências nem assinaturas. Comparação condicional, não certificação.

### S6
[GitHub Actions: cache de dependências](https://docs.github.com/en/actions/concepts/workflows-and-actions/dependency-caching) distingue reutilização de insumo de retenção de saída; [artefatos](https://docs.github.com/en/actions/tutorials/store-and-share-data) transferem resultados entre jobs. [Docker: invalidação do cache](https://docs.docker.com/build/cache/invalidation/) mostra que um comando igual não implica revalidação de todas as fontes externas. **Descarte permitido** é bom critério prático para cache; se o conteúdo é a única release ou prova, armazená-lo como artefato identificado com retenção adequada.

### S7
[Matriz de execução do GitHub Actions](https://docs.github.com/en/actions/how-tos/write-workflows/choose-what-workflows-do/run-job-variations) permite combinar eixos e limitar paralelismo. A recomendação de escolher somente alvos prometidos é juízo de engenharia deste catálogo, não obrigação do serviço. Matriz declarada não atesta um dispositivo real.

### S8
[PyPA: src layout vs flat layout](https://packaging.python.org/en/latest/discussions/src-layout-vs-flat-layout/) explica por que o diretório do projeto pode mascarar pacote instalado incompleto. O ensaio usa ZIP executável pela entrada pública em processo isolado, não um wheel ou instalador. Para programa real, montar o pacote nativo e ativar a funcionalidade que depende dos recursos instalados.

### S9
Estudo histórico de **actions/upload-artifact**, licença [MIT](https://github.com/actions/upload-artifact/blob/ea165f8d65b6e75b540449e92b4886f43607fa02/LICENSE). A [issue #602](https://github.com/actions/upload-artifact/issues/602) anunciou mudança de comportamento e a [release v4.4.0](https://github.com/actions/upload-artifact/releases/tag/v4.4.0) registrou a exclusão padrão de arquivos ocultos. Em v4.6.2, tag resolvido a `ea165f8d65b6e75b540449e92b4886f43607fa02`, a [opção de glob no código](https://github.com/actions/upload-artifact/blob/ea165f8d65b6e75b540449e92b4886f43607fa02/src/shared/search.ts) inverte o opt-in; a [suíte de busca](https://github.com/actions/upload-artifact/blob/ea165f8d65b6e75b540449e92b4886f43607fa02/__tests__/search.test.ts) prepara arquivos/pastas ocultos e testa seleção. Conclusão: listar somente o que deve ir na release e testar o consumidor; exportar indiscriminadamente todos os dotfiles seria uma resposta pior. Leitura de código/teste, não execução da action nem cópia de seu código. O ensaio local de omissão é análogo, não reprodução do runner.

### S10
[SLSA 1.2: Build Provenance](https://slsa.dev/spec/v1.2/build-provenance) vincula artefato de saída, definição do build, dependências resolvidas e executor. Os [níveis da trilha de build](https://slsa.dev/spec/v1.2/build-track-basics) distinguem registro de informações e níveis com garantias de plataforma. Estabelecer procedência e verificar resultado funcional são tarefas diferentes; digest confere identidade dos bytes, não a autoridade de publicação.

### S11
[Google SRE Workbook: Canarying Releases](https://sre.google/workbook/canarying-releases/) contrasta candidato e controle por tempo limitado; [alertas com SLO](https://sre.google/workbook/alerting-on-slos/) ligam condição a impacto. [Argo Rollouts: Analysis](https://argo-rollouts.readthedocs.io/en/stable/features/analysis/) é uma implementação possível, não pré-requisito. Sem métrica representativa/tráfego suficiente, preferir piloto explicitamente autorizado ou teste isolado e não chamar isso de aprovação automática.

## Recibo, reavaliação e decisão

O [recibo local](recibo.json) contém observações, não indicadores inventados; [fonte executável](ensaios.py) compara esperado/observado e termina com erro se divergirem. Cada rodada cria uma base SQLite nova; cada chamada de negócio reconecta; o executável empacotado é invocado em processo próprio com caminho isolado. Nenhum serviço ou dado real. O teste de repetição simula exceção dentro da transação e reenvio após commit, não interrupção elétrica, fila distribuída nem execução simultânea. O teste de cópia detecta identidade entre bytes montados localmente e lidos no diretório temporário; isso **não** mede transporte remoto nem comprova autenticidade.

**Recomendação:** adotar a prova de consumo real, o lock compatível com o ecossistema e a contraprova de repetição quando aplicáveis. Avaliar mecanismos de proveniência forte, orquestração e rollout progressivo quando custo, risco ou múltiplos participantes justificarem. Para elevar referência a ferramenta-padrão, comparar com o comando mínimo no projeto real: defeitos relevantes detectados, tempo a frio/quente, custo de manutenção e o que deixou de ser medido. Se apenas aumentar tempo/configuração, ficar com o mínimo.
