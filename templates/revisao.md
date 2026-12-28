# Revisao Independente — <REF>

- **Alvo**: `<branch / PR / diff / modulo>`
- **Autor**: `<identificador>`
- **Revisor independente**: `<identificador diferente do autor>`
- **Contexto limpo**: `sim` | `nao`
- **Veredito**: `APROVADO` | `AJUSTAR` | `REPROVADO`

## Escopo e metodo

- Fases cobertas: superficie/fronteiras, logica/bordas, reproducao de achados, contraprovas negativas.
- O que ficou **`NAO_MEDIDO`**: `<listar honestamente>`

## Matriz de escopo (auditoria completa ou risco alto)

- Contrato, revisao exata, ambiente/destino, fronteiras autorizadas e regra de parada: `<...>`
- Inventario: `<metodo e componentes/fluxos/dados identificados; partes desconhecidas>`
- Exclusoes justificadas: `<...>`

| Item/risco | Efeito observavel esperado | Prova e revisao | Estado | Lacuna / dono |
| --- | --- | --- | --- | --- |
| <item> | <criterio> | <comando/evidencia> | PASSOU / FALHOU / NAO_MEDIDO | <...> |

- Denominador identificado: `<N>`; PASSOU `<N>`, FALHOU `<N>`, NAO_MEDIDO `<N>`; inventario completo dentro do escopo? `<sim/nao; o que falta>`.

## Achados bloqueadores

### [B1] <titulo curto> (`critica` | `alta`)
- **Local**: `<arquivo:linha>`
- **Evidencia / reproducao**: `<passos ou comando minimo>`
- **Impacto real**: `<o que quebra ou vaza>`
- **Alternativa recomendada**: `<correcao minima>`

## Achados nao bloqueadores / observacoes

- **[O1]** `<arquivo:linha>` — `<sugestao objetiva e por que e opcional>`

## Contraprovas conferidas

- Caso positivo: `PASSOU` | `FALHOU` | `NAO_MEDIDO`
- Caso negativo: `PASSOU` | `FALHOU` | `NAO_MEDIDO`
- Errata executavel (quando aplicavel): `PASSOU` | `FALHOU` | `NAO_MEDIDO`

## Paridade de refatoracao (quando aplicavel)

- Contrato observavel preservado (e mudanca funcional separada, se houver): `<...>`
- Revisao anterior / candidata e mesmo oraculo/ambiente: `<...>`
- Caso negativo demonstra deteccao de comportamento alterado: `<evidencia>`
- O que nao foi medido: `<...>`

## Discordancia e fechamento (se houver divergencia material)

- Premissa, fato/evidencia e impacto: `<...>`
- Alternativas, trade-offs e o que invalidaria o argumento: `<...>`
- Decisao/autoridade (ou bloqueada), razao, risco residual e condicao de reabertura: `<...>`
