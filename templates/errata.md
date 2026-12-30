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
  - `python engstack.py errata executar --registro errata.json --id ERR-001 --antes` (exige falha no commit defeituoso, em worktree temporaria; sem `--antes` o resultado diz `antes: NAO_MEDIDO`)
  - `python engstack.py errata corrigir --registro errata.json --id ERR-001 --commit-correcao <SHA>` (so marca `corrigida` se a contraprova passa agora)

## Operação concorrente do registro JSON
Use a API de registro para todas as escritas; não misture clientes antigos que escrevem sem a trava. O arquivo lateral `.<nome-do-registro>.lock` permanece entre operações (não é uma indicação de trava ativa); não o remova enquanto puder haver escritores e exclua-o do pacote. Em timeout ou ID duplicado a entrada é recusada sem regravar o JSON. Se a API informar troca concluída e durabilidade não confirmada, verifique a entrada e os digests antes de repetir. Um temporário órfão nunca é o registro autoritativo.

Antes da substituição atômica, os bytes JSON finais devem respeitar o mesmo parser, schema v1, digests e limite de 5 MiB do leitor. Registro inválido ou acréscimo acima desse teto é recusado sem alterar os bytes anteriores. Verificação dos arquivos de contraprova é uma operação separada; nenhuma tentativa é executada durante o registro. Prova reproduzível: `python -m unittest testes.test_errata_concorrencia`.

Se o registro for acessado por caminhos/aliases em pastas diferentes, informe
o mesmo `base_dir` a escritores e leitores: as referências de testes são relativas
a essa base, não à identidade da trava.
