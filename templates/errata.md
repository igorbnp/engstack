# Errata Executavel — <ERRATA-001>

> Relato humano. O registro executavel que `engstack.py errata` lê é JSON (`errata.json`), criado por `errata registrar`; este Markdown nao e aceito como `--registro`. Guia: [errata-concorrente.md](../docs/provas/errata-concorrente.md).

- **Data**: `AAAA-MM-DD`
- **Commit defeituoso exato**: `<SHA-curto-ou-completo>`
- **Commit corrigido**: `<SHA-ou-pendente>`
- **Severidade**: `critica` | `alta` | `media` | `baixa`

## O que falhou

Descreva o defeito real em 2 ou 3 linhas, sem culpar pessoas ou ferramentas.

## Causa raiz

Qual premissa falsa ou ausencia de validacao permitiu o defeito?

## Contraprova executavel

Comando ou teste minimo que **reprova** no commit defeituoso e **passa** no commit corrigido:

```bash
<comando de reproducao>
```

| Estado testado | Resultado esperado | Resultado medido |
| --- | --- | --- |
| Commit defeituoso (`<SHA>`) | `FALHOU` | `PASSOU \| FALHOU \| NAO_MEDIDO` |
| Commit corrigido (`<SHA>`) | `PASSOU` | `PASSOU \| FALHOU \| NAO_MEDIDO` |

## Prevencao

- **Trava escolhida**: `arquitetura` | `tipo ou contrato` | `check ou lint` | `teste` | `so texto` (o mais alto que der; texto e o ultimo recurso)
- **Exemplos ruins retirados do repositorio**: `<caminhos ou nenhum>`
- **Prova de que a trava reprova o erro real**: `<comando e resultado>`
