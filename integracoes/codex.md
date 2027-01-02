# Integracao com Codex

`python` é o Python 3.11 ou mais novo. No Windows, se `python` não funcionar (alias da Store), use o caminho completo do interpretador com `-X utf8`.

## Configuracao minima (por repositorio)

1. Copie o modelo de [entrada-minima.md](entrada-minima.md) para o `AGENTS.md` na raiz do repositorio alvo.
2. Mantenha o arquivo abaixo de 60 linhas para preservar a janela de contexto.
3. Nao adicione copias completas das skills no `AGENTS.md`; referencie `skills/<nome>/SKILL.md` sob demanda.

## Fluxo sugerido no Codex

1. Em tarefa nao trivial, escolha o guia pela tabela de rota do `AGENTS.md` (substitui rodar `route` so para selecao de guia); para risco, impacto ou perfil use `python <engstack>/engstack.py route --intencao ... --risco ... --perfil ...` e abra so o que ele indicar.
2. Se o usuario disser *"nao use a casa"*, passe `--modo livre` e siga direto sem carregar skills nem memoria.
3. Antes de integrar, conforme a regra de revisao do `AGENTS.md`, use uma segunda sessao limpa do Codex como **Revisor Independente** (recebendo apenas diff, contrato e provas).
4. Feche a entrega com `check`, testes reais e revisao independente/sandbox, reportando `PASSOU`, `FALHOU` ou `NAO_MEDIDO`.

## Armadilhas comuns

- Evite instrucoes globais conflitantes no perfil do usuario.
- Se uma ferramenta opcional (`node`, `godot`, `playwright`) faltar, o Codex deve marcar o item como `NAO_MEDIDO`, nunca simular saida.
