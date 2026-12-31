# Caçar real: cercas Markdown e localização de diagnóstico editorial

Contrato fixado antes da execução com SHA-256 `7d81d9f7eff18ff7a933277d2413af86db4a220d4e4a4d9934c951e3d1c9d105`; seis casos literais (SHA-256 `07053e0f3221e5e1efdfeea873d8dfab673f08732942ec1a16de7842167974aa`). Base `1669a77a39ad2c29a29ef65f030496da00dd0e29`, Caçar consultado `3f7e34ee0cd6cfa3b4a9829d5806a8e66e26f281`, Linux/Python 3.14.10. Uma tarefa no CLI existente, modalidades funcional e inconsistência; zero mutantes implantados. Entradas fictícias, sem segurança/rede/produtos.

| Caso | Esperado rc/achados | Base observada | Candidata observada | Estado base → candidata |
|---|---|---|---|---|
| controle-prosa | 1, Elara:1 | 1, Elara:1 | 1, Elara:1 | PASSOU → PASSOU |
| controle-cerca | 0, nenhum | 0, nenhum | 0, nenhum | PASSOU → PASSOU |
| cerca-longa | 0, nenhum | 1, Elara:1 | 0, nenhum | FALHOU → PASSOU |
| fecho-com-texto | 0, nenhum | 1, Elara:1 | 0, nenhum | FALHOU → PASSOU |
| linha-original | 1, Kaelen:7 | 1, Kaelen:4 | 1, Kaelen:7 | FALHOU → PASSOU |
| controle-marcadores | 0, nenhum | 0, nenhum | 0, nenhum | PASSOU → PASSOU |

**Achado PROSA-CERCA-01** (2 sintomas unidos por causa demonstrada): guarda de cerca conserva apenas o caractere, ignorando comprimento da abertura e texto após possível fechamento. A análise de código e dois casos distintos mostram encerramento indevido do bloco e falso positivo de prosa dentro de código. Correção guarda marcador completo, fechamento >= comprimento e sem texto posterior. Atinge experiência editorial de documentos Markdown com cercas, não execução do conteúdo.

**Achado PROSA-LINHA-02** (causa distinta, um sintoma): `normalizar_md` removia linhas antes de `lint_prosa`, deslocando número de linha do diagnóstico. O efeito é mandar corrigir a linha errada no arquivo original. Correção conserva posições em modo diagnóstico, usando linhas vazias nas cercas sem mudar o padrão de saída normalizada dos demais consumidores. Eixos afetados: funcional e inconsistência; total único 2 achados, não 3 sintomas. Avaliação independente pendente; severidade qualitativa moderada no domínio editorial (portão falso positivo/triagem na linha errada), não segurança.

## Prova e limites

```sh
python -B -m unittest discover -s testes -p test_prosa_cercas.py -v
```

Base primeira execução em 0,587 s, seis subcasos (log conservado, digest SHA-256 `a862a8915fc83df8d17605299e3fa105c78827e1323008c2628c833d4bb007c3`): a instrumentação incluiu indevidamente `stderr == ''`, que não constava no oráculo predefinido; todos tinham o mesmo RuntimeWarning runpy. Isso é falha da instrumentação, separada de comportamento medido. A tabela acima deriva dos valores rc/achados da primeira execução, preservados no log. Não se reexecutou a base nem se alteraram entradas, expectativas ou limites. O warning permanece observação fora do escopo (sem contá-lo como achado confirmado); sua causa e correção não investigadas.

Candidata segunda execução em 0,591 s (digest `6fbf530959868360f73313e468f80fa28288cd5e55d9813cc44cc039a2687ef4`): 6/6 subcasos verdes, incluindo controles, com mesmos oráculos. A asserção extra não pertencente ao contrato foi retirada, e registro do rc/achados foi acrescido. O warning ainda aparece em 6/6, como declarado. Total: 12/12 casos executados em 2/2 rodadas; encerramento por teto, nenhum caso de confirmação adicional, nenhuma suíte completa, Windows, outros dialetos Markdown ou revisão independente nesta rodada. O teste mede a correção estreita e não prova parser Markdown completo ou comportamento de outros consumidores de `normalizar_md`. Não promover sem qualificação e review posteriores.
