# Errata Executavel — <ERRATA-001>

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

Aplique a **escada de correcao** (nivel mais alto viavel primeiro):

1. **Arquitetura / tipo / contrato** (torna o estado invalido irrepresentavel).
2. **Analise estatica / `check` / lint** (bloqueia automaticamente antes do merge).
3. **Teste de regressao permanente** (cobre caso positivo e negativo).
4. **Documentacao / regra escrita** (ultimo recurso; marcar explicitamente como "so julgamento").

- **Limpeza de exemplos ruins**: remova ocorrencias antigas do padrao defeituoso no repositorio para evitar que agentes o copiem.
- **Prova da trava**: confirme que o novo controle reprova o erro real antes de encerrar:
  - `python engstack.py errata registrar --registro errata.json --id ERR-001 --titulo "Resumo da falha" --commit-defeituoso 0123456 --teste testes/test_repro.py -- python -m unittest testes.test_repro`
  - `python engstack.py errata verificar --registro errata.json`
  - `python engstack.py errata executar --registro errata.json --id ERR-001`
