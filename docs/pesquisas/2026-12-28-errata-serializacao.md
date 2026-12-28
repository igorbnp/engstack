# Pesquisa acumulada — concorrência e publicação do registro de Errata
Data: 2026-12-28. Base 1e5203921d4b33108c12887057099b9877c019ca. Escopo: JSON de Errata local, por caminho canônico, escritores cooperativos e dados sintéticos.

## Meta e achado
Uma chamada aceita ao registro precisa ficar registrada integralmente e exatamente uma vez por ID. Uma recusa de ID duplicado, timeout, erro de flush/replace ou interrupção pré-publicação precisa respeitar os bytes da última versão completa. Reabrir o arquivo deve preservar entradas antigas, verificar digests e permitir retry sem duplicar. O formato JSON v1 e a API pública ficam iguais.

A base fazia ler→validar ID→acrescentar→write_text diretamente, sem coordenação nem troca de arquivo. Ensaios com oito processos independentes, 80 chamadas únicas e dois registros prévios reproduziram perda mesmo com todos os 80 recibos positivos: uma rodada reteve somente 13 de 82 entradas esperadas (69 ausentes). Na rodada final da mesma contraprova, 58/80 chamadas foram aceitas, mas só 12/82 entradas permaneceram (70 ausentes); a mesma janela permitiu 6 aceitações em 16 tentativas do mesmo ID. Uma pequena pausa após leitura, somente na fixture, amplifica a disputa sem simular a escrita real.

## Decisão e fontes
- **ADOTAR** o lock local já usado pelo EngStack (fcntl/Windows msvcrt e RLock, espera finita de 10 s), aplicado a todo read-modify-write. [Python fcntl 3.11](https://docs.python.org/3.11/library/fcntl.html#fcntl.flock), [msvcrt 3.11](https://docs.python.org/3.11/library/msvcrt.html#msvcrt.locking). Referência e rotina stdlib; importação local do helper existente não consulta memória nem cria banco. Um lock lateral estável não muda de inode quando o registro é substituído.
- **ADOTAR** temporário exclusivo no volume do registro, flush, fsync, substituição do arquivo completo e fsync do diretório pai em POSIX. [Python os.replace](https://docs.python.org/3.11/library/os.html#os.replace) e [os.fsync](https://docs.python.org/3.11/library/os.html#os.fsync); [Linux fsync(2)](https://man7.org/linux/man-pages/man2/fsync.2.html) esclarece a diferença entre sincronização do arquivo e da entrada de diretório. Atomicidade do nome depende do sistema de arquivos; não confundir com garantia de robustez contra pane física. Depois de replace, erro de sincronização do diretório significa durabilidade incerta; verificar estado por ID antes de qualquer nova tentativa.
- **REFERÊNCIA** [Git v2.51.0 lockfile.h](https://github.com/git/git/blob/v2.51.0/lockfile.h), [COPYING](https://github.com/git/git/blob/v2.51.0/COPYING), GPL-2.0: exclusão mútua e publicação por rename; leitores veem versão anterior ou nova quando o filesystem implementa rename atômico. O Git usa lockfile de criação exclusiva e limpeza própria, distinto da trava lateral persistente já usada aqui. Nenhum código do Git foi copiado.
- **ADIAR** migrar todo o registro para SQLite: [SQLite Atomic Commit](https://www.sqlite.org/atomiccommit.html), [licença domínio público](https://www.sqlite.org/copyright.html), é uma alternativa de transação robusta se a escala justificar; hoje mudaria esquema e compatibilidade de leitura sem benefício medido. Conceito de ponto de compromisso foi aproveitado; nenhuma dependência nova.

## Contraprova incorporada e limites
Rode `python -B -m unittest discover -s testes -p test_errata_concorrencia.py -v`. Usa processos spawned, no máximo oito workers, timeout do pool de 30 s e arquivos temporários próprios. A candidata passou oito testes, com 80 registros únicos (82 finais, 82 IDs e digests íntegros), 16 tentativas de um ID (uma aceita e 15 recusadas), conflito posterior sem alteração dos bytes, lock ocupado com prazo curto controlado, fsync ou replace recusados sem publicação, interrupção antes da troca e nova tentativa, registro malformado e aliases hardlinks recusados, erro pós-publicação distinguido de recusa pré-commit. A interrupção real mata somente um processo filho da fixture antes de trocar o arquivo; não equivale a desligamento de máquina.
A trava é cooperativa, feita no mesmo computador/filesystem confiável. Não cobre escritor antigo que ignore a trava, aliases hardlinks (recusados), edição simultânea fora da API, symlink alterado concorrentemente ou lock removido por terceiros. Misturar clientes não corrigidos e corrigidos é inseguro. Deixe o arquivo lateral de lock estável, exclua-o da entrega e não o apague enquanto houver escritores. Temporário órfão após kill não é autoridade nem deve ser promovido; limpeza administrativa somente depois de confirmar ausência de escritor. Novo arquivo temporário tem modo privado; permissões POSIX do registro existente são conservadas. Em Windows, a stdlib faz flush do arquivo, mas não há fsync de diretório portável aqui; Windows físico, diretório recém-criado sob queda real, NFS e perda de energia NAO_MEDIDO. Não prometemos exatamente uma execução de efeitos externos, apenas registro por ID entre clientes cooperativos.

## Prova de aceite
Linha de base final: FALHOU (exit 1, oito testes, dez subfalhas). Candidata: PASSOU 8/8, incluindo retry após kill; suíte integral 80/80. Durante o desenvolvimento, a fixture que matava o filho utilizava um Event de liberação que podia bloquear o próprio harness após o kill; interrompi o teste e troquei a espera por pausa limitada sem a Condition compartilhada, mantendo o ponto de interrupção. Isso foi erro do harness, não evidência de corrupção adicional do registro. O agente não promove sua própria correção: revisor independente deve repetir a prova e inspecionar a publicação e o ponto de compromisso. Não há dados, tokens, caminhos locais de usuário ou saídas brutas no documento.

## Verificação independente adicional

Três rodadas de 80 escritas distintas: todas as 240/240 confirmações preservadas
(com as duas entradas anteriores por rodada). Processos separados: 48/48. Leitura
concorrente: 333 observações sem JSON parcial no candidato; disputa de um ID,
um sucesso/7 recusas. Falha antes da publicação preservou bytes; após substituição
e falha da sincronização, a mensagem de incerteza permitiu conferir o ID sem duplicar.

Quando houver aliases estáveis do mesmo registro em pastas diferentes, escritores
e leitores devem declarar o mesmo `base_dir` para interpretar referências relativas.
A trava usa a identidade do registro, mas não transforma bases de referência
distintas em uma mesma base. Windows, NFS e falha elétrica permanecem NAO_MEDIDO.
