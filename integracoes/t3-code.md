# Integracao com T3 Code

## Configuracao minima (por repositorio)

1. Mantenha `AGENTS.md` enxuto na raiz de cada repositorio conforme [entrada-minima.md](entrada-minima.md).
2. Em workspaces multi-repo, cadastre **um projeto no T3 Code por repositorio ativo** (`t3_project_create`), deixando o diretorio guarda-chuva apenas para coordenacao entre repositorios.
3. **Atencao ao limite de worktree multi-repo:** projetos com mais de **8 repositorios Git rastreados** (incluindo snapshots ou clones auxiliares) desativam a criacao automatica de worktrees em `t3_thread_launch`, salvo quando `workspaceStrategy.repositories` lista explicitamente o(s) repositorio(s) alvo.
4. Use `t3_project_update` para fixar trilhos por repositorio: `defaultThreadEnvMode: "worktree"` em repos com desenvolvimento paralelo, `projectIcon` distinto, `scripts` com `runOnWorktreeCreate`/`stopOnSettle` e `archived: true` em projetos dormentes.

## Escolha do projeto e da base

- Resolva o alvo pelo caminho canonico da raiz Git do checkout principal. Consulte `t3_project_list` e confira o `workspaceRoot` por igualdade. Nao use prefixo, titulo ou o primeiro clone encontrado. Ignore snapshots. Mantenha coordenacao entre repositorios no projeto guarda-chuva.
- Para uma frente de um unico repositorio, passe o `projectId` correspondente ao criar uma thread solicitada ou ao delegar para um ambiente remoto autorizado. Delegacoes locais herdam o projeto. Para mover a propria conversa, espere a execucao terminar e use a acao de mover para o projeto na interface. Confirme o novo projeto antes de retomar. Ao iniciar worktree de uma base publicada, use `baseRef` da branch padrao remota e `startFromOrigin: true`. Confirme o projeto, diretorio e SHA recebidos. Renomear ou agrupar uma thread existente nao muda seu projeto.
- Antes da escrita, atualize a referencia remota e verifique `git merge-base --is-ancestor <sha-base> HEAD`. Se a base estiver atrasada, atualize por fast-forward somente com arvore limpa ou isole a integracao. Preserve trabalho concorrente. Para revisao, use o SHA exato do PR. Para dependencia ainda local, envie o commit ou patch e confira sua aplicacao.
- Ao entregar, publique os commits do escopo e abra ou atualize o PR sem esperar outro pedido. Confira novamente base, head e provas. Apos integracao autorizada, confira o SHA no remoto. Tag anotada so quando um conjunto fica pronto, nunca uma por PR. Atualize as copias de trabalho sem descartar alteracoes locais.

## Fluxo sugerido no T3 Code

1. **Manejo pela IA:** toda operacao suportada por ferramentas T3 (projetos, worktrees, lancamento/renomeacao/organizacao de threads, layout da sidebar, rotinas agendadas e handoff remoto) deve ser executada pela propria IA — sem empurrar cliques manuais ao usuario, pedindo aprovacao apenas em acoes irreversiveis ou credenciais (`request_secret`). Única exceção: mover a própria thread para outro projeto é um clique na interface, porque não há ferramenta para isso.
2. Antes da primeira delegacao na thread (e por `environmentId` remoto), consulte `orchestrator_capabilities` para ler provedores ativos (Codex, Claude, Antigravity, OpenCode, Cursor), modelos e `options` validos — nunca chute nomes de modelo.
3. Mapeie os 7 papeis de `skills/orquestrar/SKILL.md` para as primitivas do T3 Code:
   - Tarefa pequena e reversivel no repositorio atual: execute direto, sem delegar.
   - Pesquisa no mesmo provedor e checkout: use subagente nativo.
   - Fatia paralela, outro provedor (incluindo modelos economicos/OpenCode) ou escrita isolada: use `delegate_task` com `isolation: "worktree"` quando houver mais de um escritor.
   - **Revisor Independente** (sempre, salvo risco baixo dispensado pelo projeto): abra novo `delegate_task` (`role: "review"`) em contexto limpo, preferindo provedor distinto do autor; para alteracoes nao enviadas ao remoto, inclua o `git diff --binary` completo e arquivos novos no `task`.
   - Revisao dedicada de PR: use `t3_thread_launch` com `reviewPullRequest` (encerra automaticamente no merge).
   - Nova thread solicitada em outro repositorio: use `t3_thread_launch` com o `projectId` do repositorio alvo e `workspaceStrategy: { type: "worktree", ... }`.
   - Tirar a thread atual da raiz para um branch isolado: use `t3_worktree_handoff` por ultimo no turno.
4. Em toda delegacao, passe repositorio alvo, fronteira de arquivos, criterio de pronto e comando de prova; **nunca** inclua segredos, arquivos de ambiente ou dados pessoais no `task`. Em apps paralelos, isole tambem portas e bancos locais por worktree.
5. Aguarde conclusao reativamente (sem loops ou polling de `task_status`) e feche a entrega com `check`, testes reais, revisao independente/sandbox e verdade operacional (`PASSOU` / `FALHOU` / `NAO_MEDIDO`).
6. Trate a barra lateral como **Inbox Zero**: titulos `[repo] objetivo curto` (`t3_thread_update`), triagem via `t3_thread_organize` (`pin` para 3–5 ativas, `snooze` para adiadas, `settle` para concluidas, `archive` para historico) e `schedule_task` com `bindToCurrentThread: true` + `freshSession: true` para rotinas recorrentes sem multiplicar threads.
