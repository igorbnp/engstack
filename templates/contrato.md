# Contrato Curto de Tarefa

- **ID / Titulo**: `<TAREFA-001 — descricao curta>`
- **Modo**: `casa` | `rapido` | `livre`
- **Perfil**: `web` | `android` | `godot` | `desktop-win` | `desktop-linux` | `cli` | `biblioteca` | `servico`
- **Risco**: `baixo` | `medio` | `alto`
- **Nivel de pesquisa**: `0` | `1` | `2`

## 1. Resultado esperado

Descreva o estado final verificavel (1 a 3 frases objetivas).

- `<ex.: comando X passa a retornar Y em caso valido e codigo 2 em caso invalido>`

Para cada requisito material acordado, identifique origem/ID e alvo observavel.
Para atributo de qualidade relevante, descreva cenario (fonte, estimulo,
ambiente, artefato, resposta, medida). Registre exclusoes e decisoes abertas.

| Requisito / origem | Resultado / medida | ADR ou desenho/fatia | Prova positiva / contraprova critica | Evidencia / estado |
| --- | --- | --- | --- | --- |
| <R-01 / origem> | <alvo observavel> | <T-01, ADR se material> | <casos reais> | NAO_MEDIDO |

Use somente linhas necessarias; nao declare cumprimento por preencher a tabela.

## 2. Autoridade

- **Pode decidir sozinho**: `<ex.: estrutura interna dentro da pasta X, criacao de testes locais>`
- **Exige aprovacao humana**: `<ex.: mudanca de contrato publico, migracao de dados, instalacao de dependencia>`

## 3. Efeito proibido

O que **nao** pode acontecer em hipotese alguma:

- `<ex.: apagar dados existentes, expor segredos/PII, quebrar compatibilidade com versao anterior>`

## 4. Fronteira de arquivos

- **Permitidos**: `<lista curta>`
- **Intocaveis**: `<lista curta>`

## 5. Prova de pronto

- `check`: `<comando>`
- `proof`: `<comando ou caso positivo + negativo>`
- `revisor independente`: `sim` | `nao`
