# Contrato Curto de Tarefa

- **ID / Titulo**: `<TAREFA-001 — descricao curta>`
- **Modo**: `casa` | `rapido` | `livre`
- **Perfil**: `web` | `android` | `godot` | `desktop-win` | `desktop-linux` | `cli` | `biblioteca` | `servico`
- **Risco**: `baixo` | `medio` | `alto`
- **Nivel de pesquisa**: `0` | `1` | `2`

## 1. Resultado esperado

Descreva o estado final verificavel (1 a 3 frases objetivas).

- `<ex.: comando X passa a retornar Y em caso valido e codigo 2 em caso invalido>`

Rastreio opcional para mudanca material:

| Requisito | Fatia | Efeito observavel | Prova executavel |
| --- | --- | --- | --- |
| <ID> | <ID> | <entrada e resultado> | <comando/caso> |

## 2. Autoridade

- **Pode decidir sozinho**: `<ex.: estrutura interna dentro da pasta X, criacao de testes locais>`
- **Exige aprovacao humana**: `<ex.: mudanca de contrato publico, migracao de dados, instalacao de dependencia>`

## 3. Efeito proibido e criticidade de dominio

O que **nao** pode acontecer nem corromper em hipotese alguma (ancora severidade em revisao e chaos):

- `<ex.: apagar dados existentes, corromper saldo, expor segredos/PII/LGPD, quebrar compatibilidade com versao anterior>`
- **Superficies tocadas** (define quais blocos de `skills/seguranca/prontidao.md` aplicar): `<ex.: API/auth, banco, fila, chamadas externas, custo/IA, LGPD | nenhuma>`

## 4. Fronteira de arquivos

- **Permitidos**: `<lista curta>`
- **Intocaveis**: `<lista curta>`

## 5. Prova de pronto

- `check`: `<comando>`
- `proof`: `<comando ou caso positivo + negativo>`
- `revisor independente`: `sim` | `nao`
