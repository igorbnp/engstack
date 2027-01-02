# Sonda de identidade do checkout

**Quando:** delegação com mais de um checkout, preparação de snapshot isolado ou prova que deve representar um SHA específico. Não é exigência nova para toda tarefa simples. A base atual já exige branch/SHA declarado, isolamento por worktree e revisão independente (AGENTS e orquestrar). A segunda ocorrência de colisão de metadados justifica uma trava executável pequena em vez de repetir a orientação.

## Uso seguro

Crie worktree por `git worktree add -b <branch-unica> <pasta-nova> <SHA>` ou clone independente e confira o SHA. Se só precisar dos bytes de uma árvore, use `git archive <SHA>` em pasta nova (sem metadados `.git`); não declare esse arquivo exportado como checkout Git. Não copie uma pasta de trabalho com seus metadados e tente corrigir a referência por `git init`. Não faça repair/reset/prune em árvore de trabalho alheia.

Passe o SHA completo **atribuído pelo integrador**, não um SHA calculado no alvo que está sendo verificado:

```shell
python engstack.py checkout --repo /caminho/worker --head SHA_COMPLETO --branch branch-atribuida --source /caminho/origem --clean
```

- A sonda lê raiz resolvida, registro Git, diretório administrativo, diretório comum, HEAD e árvore. Um worktree legítimo pode compartilhar o diretório comum, mas não a administração do outro checkout. `--source` não é obrigatório para o único checkout; isolamento fica `NAO_MEDIDO` sem contraparte.
- `--branch` confere a branch atribuída antes de editar e recusa referência simultânea em outro worktree registrado; pode ser omitido para prova em HEAD destacado (branch então `NAO_MEDIDO`). `--clean` exige ausência de alterações Git e não rastreados não ignorados, além de recusar flags de índice que poderiam esconder alteração. Sem esse argumento a sonda informa a limpeza, sem proibir WIP.
- RC 0 / JSON `PASSOU` significa precondições conferidas naquele instante; RC 2 / `FALHOU` exige parar e conferir a atribuição. Nenhum reparo, commit, checkout ou publicação é executado pela ferramenta. Caminhos absolutos não entram no recibo.
- A sonda não é trava de concorrência, não autentica história nem detecta toda clonagem/cópia de metadados de um repositório independente. Repositórios com refs de substituição são recusados; nenhuma consulta usa o overlay de `git replace`. Clones `--separate-git-dir` sem vínculo verificável da raiz no registro Git são explicitamente não suportados: aceitar somente o diretório administrativo permitiria a mesma cópia acidental de gitfile. Também recusa submódulos e drivers `filter.*.clean/process` aplicáveis a arquivos rastreados antes de `git status`, para não executar comandos configurados. A configuração global de LFS sem atributo ativo não é impedimento: cruza nomes de drivers (sem ler seus comandos para o recibo) com atributos do índice e da árvore de trabalho via `git check-attr -z --stdin`. Recusa resposta incompleta ou ambígua. Desabilita fsmonitor, locks opcionais e fetch perezoso. Não é sandbox para um Git hostil ou uma configuração mutável por terceiros. Não prova conteúdo ignorado, dependências, runtime, semântica ou segurança. Aplique depois `check`, prova funcional e revisão já existentes. Execute somente em repositório local confiável; não é auditoria de conteúdo externo.

## Reprodução real e contraprova

`python -m unittest testes.test_checkout -v` (Git e Python da máquina, sem rede).

O teste cria um repositório descartável, um worktree registrado e uma cópia literal local do worktree. O caso positivo de worktree registrado compartilha apenas diretório comum; clone legítimo tem administração separada. A cópia conserva o gitfile apontando para o worktree original: `rev-parse HEAD` **e** `--show-toplevel` dão os valores esperados, mas `--absolute-git-dir` é o mesmo da outra árvore, com caminho registrado diferente. A sonda recusa a cópia antes de qualquer escrita e a origem permanece intacta. Testa também SHA divergente, branch errada ou duplicada por criação forçada, raiz aninhada, configuração redirecionadora de Git, mudança rastreada, não rastreada e flag oculta no índice; não apaga o arquivo contrário.

Referências primárias: [git-worktree](https://git-scm.com/docs/git-worktree), [git-rev-parse](https://git-scm.com/docs/git-rev-parse) e manuais locais equivalentes: formato estável `git worktree list --porcelain -z` e `--absolute-git-dir`. Requer Git com essas opções; versão antiga/consulta indisponível retorna falha explícita. Teste é sintético novo; nenhuma informação de produto é necessária ou publicada.

Medição local inicial: Git 2.56.1, Python 3.12.16, Linux; seis casos (incluindo colisão registrada forçada). Portabilidade Windows fica NAO_MEDIDO até execução da matriz.


## Segunda revisão: controles adicionais

A revisão independente encontrou quatro problemas reais na primeira proposta: SHA do HEAD sem distinguir árvore substituída, diretório POSIX com LF final truncado, clone com administração separada não reconhecido e execução efetiva de um filtro clean durante a suposta sonda de leitura. Os testes novos exercitam:

- Dois commits sintéticos, HEAD mantido no SHA original, índice/bytes da versão substituta e status limpo pelo Git convencional; a sonda recusa a ref de substituição e não altera os bytes.
- Worktree registrado com LF real no fim do nome, sem remoção além do único terminador emitido pelo comando (Windows não admite esse nome; o caso é ignorado nessa plataforma).
- Clone convencional com diretório Git separado cujo registro lista a administração, não a raiz de trabalho; a recusa agora explica a limitação, e a cópia daquele gitfile continua recusada.
- Filtro clean/process sintético que gravaria um marcador externo: a sonda recusa antes de status, nenhum marcador aparece. No controle negativo, Git status real sobre os mesmos bytes alterados com o mesmo comprimento aciona o filtro benigno e cria o marcador. Submódulo registrado no índice também é recusado antes de consultar sua árvore.

A matriz de CI da primeira proposta revelou Git LFS configurado globalmente mesmo em árvores sem atributos LFS. A contraprova usa configuração global sintética com clean/process que escreveriam um marcador se executados: checkout sem uso do driver passa; atributo ativo na árvore, no índice ou em arquivo global é recusado antes de status, sem marcador. Arquivo não rastreado com atributo LFS não aciona filtro e continua sujando a árvore normalmente.
