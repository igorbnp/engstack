# Integracao com OpenCode

## Configuracao minima (por repositorio)

1. Mantenha `AGENTS.md` enxuto na raiz do projeto conforme [entrada-minima.md](entrada-minima.md).
2. Configure o projeto para ler `AGENTS.md` como instrucao principal, sem embutir todas as skills nem o banco de memoria no prompt fixo.
3. Se usar modelos locais ou mais economicos para execucao, reserve o modelo mais forte para Orquestrador/Arquiteto e delegue fatias fechadas com contrato e fronteira de arquivo.

## Fluxo sugerido no OpenCode

1. Rode `python <engstack>/engstack.py doctor` uma vez ao clonar o projeto.
2. Antes de cada tarefa nao trivial, rode `route` e carregue apenas as skills devolvidas.
3. Para melhorar um modelo local no OpenCode, siga `skills/otimizar-ia/SKILL.md` (1 variavel por vez, controles intercalados, teto de memoria e gate de contexto longo).
4. Ao receber pedido *"nao use a casa"*, desative metodo, memoria e orquestracao na tarefa mantendo seguranca basica e regras do Git.
