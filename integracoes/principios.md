# Principios de Integracao

O Engstack foi desenhado para funcionar em qualquer agente de codigo (Codex, Claude, OpenCode ou outro) sem prender o usuario a um fornecedor e sem espalhar arquivos ocultos no `HOME`.

## 5 invariantes

1. **Portavel e offline**: tudo roda localmente com Python 3.11+ (stdlib) e Git.
2. **Sem garras no HOME**: integracao e declarada por repositorio (um `AGENTS.md` curto + `engstack.lock`), nunca por hooks globais silenciosos.
3. **Metodo opcional**: o usuario sempre pode alternar entre **Modo Casa**, **Modo Rapido** e **Modo Livre** (*"nao use a casa"*).
4. **Contrato curto na entrada**: o arquivo lido em toda sessao deve ser enxuto (< 60 linhas) e apontar sob demanda para `skills/` e `perfis/`, evitando poluir o contexto.
5. **Verdade operacional e seguranca**: independente do cliente, o agente nunca imprime segredos, diferencia `PASSOU` / `FALHOU` / `NAO_MEDIDO` e separa quem escreve de quem revisa, conforme a regra unica do `AGENTS.md`.

## O que NAO fazer ao integrar

- Nao copiar todas as skills para dentro do prompt global do sistema.
- Nao sobrescrever regras proprias do produto; integre por referencia.
- Nao configurar envio automatico de logs, memoria privada ou historico local para nuvem.
