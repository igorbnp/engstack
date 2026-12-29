# Revisao Independente — <REF>

- **Alvo**: `<branch / PR / diff / modulo>`
- **Autor**: `<identificador>`
- **Revisor independente**: `<identificador diferente do autor>`
- **Contexto limpo**: `sim` | `nao`
- **Veredito**: `APROVADO` | `AJUSTAR` | `REPROVADO`

## Escopo e metodo

- Fases cobertas: superficie/fronteiras, logica/bordas, reproducao de achados, contraprovas negativas.
- Blocos de `skills/seguranca/prontidao.md` aplicaveis: `<listar blocos avaliados e o que ficou N/A>`
- O que ficou **`NAO_MEDIDO`**: `<listar honestamente>`
- Auditoria material (opcional): universo/denominador, examinados, excluidos e risco residual. Para refatoracao, oraculo antes/depois e alteracoes funcionais separadas.

## Achados bloqueadores

### [B1] <titulo curto> (`critica` | `alta`)
- **Local**: `<arquivo:linha>`
- **Evidencia / reproducao**: `<passos ou comando minimo>`
- **Impacto real**: `<o que quebra ou vaza>`
- **Alternativa recomendada**: `<correcao minima>`

## Achados nao bloqueadores / observacoes / contestaveis

- **[O1]** `<arquivo:linha>` — `<sugestao objetiva e por que e opcional>`
- **[C1 — contestavel]** `<arquivo:linha>` — `<duvida fundada sobre intencionalidade vs contrato/ADR>`

## Contraprovas conferidas

- Caso positivo: `PASSOU` | `FALHOU` | `NAO_MEDIDO`
- Caso negativo: `PASSOU` | `FALHOU` | `NAO_MEDIDO`
- Errata executavel (quando aplicavel): `PASSOU` | `FALHOU` | `NAO_MEDIDO`
