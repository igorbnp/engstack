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

O que muda para impedir que a mesma classe de erro volte? (Ex.: teste negativo permanente, regra de `check`, invariante de perfil.)

## Operação concorrente do registro JSON
Use a API de registro para todas as escritas; não misture clientes antigos que escrevem sem a trava. O arquivo lateral `.<nome-do-registro>.lock` permanece entre operações (não é uma indicação de trava ativa); não o remova enquanto puder haver escritores e exclua-o do pacote. Em timeout ou ID duplicado a entrada é recusada sem regravar o JSON. Se a API informar troca concluída e durabilidade não confirmada, verifique a entrada e os digests antes de repetir. Um temporário órfão nunca é o registro autoritativo.

Antes da substituição atômica, os bytes JSON finais devem respeitar o mesmo parser, schema v1, digests e limite de 5 MiB do leitor. Registro inválido ou acréscimo acima desse teto é recusado sem alterar os bytes anteriores. Verificação dos arquivos de contraprova é uma operação separada; nenhuma tentativa é executada durante o registro. Prova reproduzível: `python -m unittest testes.test_errata_concorrencia`.

Se o registro for acessado por caminhos/aliases em pastas diferentes, informe
o mesmo `base_dir` a escritores e leitores: as referências de testes são relativas
a essa base, não à identidade da trava.
