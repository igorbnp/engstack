## Problema e escopo
- Dor concreta que este PR resolve (em 1–3 linhas):
- Por que pertence ao `engstack` (base portatil, stdlib-only, offline, sem garras no `HOME`, sem operacao/infra do `runstack`):

## Prova autocontida e contraprova
- Comando reproduzivel dentro do proprio repositorio (ex.: `python -m unittest discover -s testes`):
- Contraprova (falha antes / passa depois):
- Ambientes executados (`PASSOU` / `FALHOU` / `NAO_MEDIDO`): Linux [ ] · Windows [ ] · `engstack check --staged` [ ]

## Limites e higiene do repo publico
- O que ficou `NAO_MEDIDO`:
- Ensaios de laboratorio, benchmarks externos, logs e referencias a projetos/commits fora deste repositorio ficam **aqui na descricao do PR**, nunca commitados em `docs/pesquisas/` ou `evidencias/`.

## Revisao
- Revisor independente avalia pelo fio deste PR. Ao atualizar apos pedidos de ajuste, comente `PRONTO_PARA_REVISAO` com o novo SHA e responda aos achados (ou apresente discordancia tecnica com prova). Sem merge automatico.
