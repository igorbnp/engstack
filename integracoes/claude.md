# Integracao com Claude

`python` é o Python 3.11 ou mais novo. No Windows, se `python` não funcionar (alias da Store), use o caminho completo do interpretador com `-X utf8`.

## Configuracao minima (por repositorio)

1. Use um `CLAUDE.md` enxuto na raiz do projeto apenas apontando para `AGENTS.md` (evita duplicar regras e divergir com o tempo):

```markdown
# CLAUDE.md

Siga as orientacoes curtas de `AGENTS.md` (metodo opcional: Casa, Rapido ou Livre).
```

2. Opcionalmente, copie apenas as skills usadas no projeto para uma pasta local do repositorio apos auditar com `python <engstack>/engstack.py audit-skill <pasta>`.
3. Evite hooks globais no `HOME` que bloqueiem ou alterem outros repositorios fora do projeto.

## Fluxo sugerido no Claude

1. Em tarefa nao trivial, escolha o guia pela tabela de rota do `AGENTS.md` (substitui rodar `route` so para selecao de guia); para risco, impacto ou perfil use `python <engstack>/engstack.py route --intencao ... --risco ...` e abra so o que ele indicar.
2. Planeje e feche o contrato curto (`templates/contrato.md`) antes de editar varios arquivos.
3. Use delegacao para subagentes apenas quando houver fatias com fronteira de arquivo clara.
4. Use um subagente ou sessao separada em contexto limpo para revisao adversarial (`skills/revisar/SKILL.md`).
5. Respeite o orcamento de memoria (~5 fichas / ~1000 tokens) e trate memoria como contexto, nunca autorizacao.
