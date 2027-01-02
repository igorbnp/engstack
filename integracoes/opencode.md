# Integracao com OpenCode

`python` é o Python 3.11 ou mais novo. No Windows, se `python` não funcionar (alias da Store), use o caminho completo do interpretador com `-X utf8`.

## Configuracao minima (por repositorio)

1. Mantenha `AGENTS.md` enxuto na raiz do projeto conforme [entrada-minima.md](entrada-minima.md).
2. Configure o projeto para ler `AGENTS.md` como instrucao principal, sem embutir todas as skills nem o banco de memoria no prompt fixo.
3. Se usar modelos locais ou mais economicos para execucao, reserve o modelo mais forte para Orquestrador/Arquiteto e delegue fatias fechadas com contrato e fronteira de arquivo.

## Fluxo sugerido no OpenCode

1. Em tarefa nao trivial, escolha o guia pela tabela de rota do `AGENTS.md` (substitui rodar `route` so para selecao de guia); para risco, impacto, perfil ou detalhes use `python <engstack>/engstack.py route --intencao ... --risco ... --perfil ...` e abra so o que ele indicar.
2. Ao clonar o projeto, rode `python <engstack>/engstack.py doctor` uma vez.
3. Para melhorar um modelo local no OpenCode, siga `skills/otimizar-ia/SKILL.md` (1 variavel por vez, controles intercalados, teto de memoria e gate de contexto longo).
4. Ao receber pedido *"nao use a casa"*, desative metodo, memoria e orquestracao na tarefa mantendo seguranca basica e regras do Git.
