# Prova do Caçar real: tokens, notan e PCM

Base `1669a77a39ad2c29a29ef65f030496da00dd0e29`, Caçar consultado `3f7e34ee0cd6cfa3b4a9829d5806a8e66e26f281`. Contrato congelado antes da execução (`59ba9c793230fbe3e9fdc61ddf30484efc60624901a202d9cdd4c9db08e881cd`); teste/oráculos congelados (`4ddac2cb985ebd7d012fa3d895e0140b8ef978b9185d987c28eed5565f28c2e9`), não alterados entre rodadas. Linux/Python 3.14.10, namespace sem rede, scratch próprio; efeitos apenas de ferramentas EngStack, sem execução de conteúdo distribuído, música, produtos ou segurança. Os JSONL correspondem às linhas brutas de observação com hashes de entrada/saída; não houve ajuste de critérios. Aviso runpy fora do oráculo já registrado em outro recorte, não nova descoberta.

| Caso | Esperado | Base observada | Candidata observada |
|---|---|---|---|
| T1 | rc0, três saídas LF, tema literal, contraste 21 | PASSOU, hashes estáveis | PASSOU, mesmos hashes |
| T2 | rc0, sem ; final, saídas idênticas T1 | FALHOU rc1, nenhuma saída, contraste sem cor-borda | PASSOU rc0, mesmos hashes T1 |
| T3 | check rc0, preserva bytes | PASSOU | PASSOU |
| T4 | CRLF no CSS, check rc1 preserva bytes | FALHOU, falso verde rc0 | PASSOU, rc1 sem alterar |
| N1 | 2x2, 4 claros 228, rc1 | PASSOU | PASSOU |
| N2 | 240x1, 240 claros 228, rc1 | PASSOU | PASSOU |
| N3 | 121x1, 121 claros 228, rc1 | FALHOU 120x1, 120 médios 128 | PASSOU 121x1, 121 claros |
| N4 | 121x2, 240 escuros +2 claros finais, rc1 | FALHOU 120x1, 120 escuros, borda perdida | PASSOU 121x2, 240 escuros +2 claros |
| W1 | PCM 8 mono escala literal/taxa/bits | PASSOU | PASSOU, idêntico |
| W2 | PCM 16 mono escala literal/taxa/bits | PASSOU | PASSOU, idêntico |
| W3 | PCM 24 mono escala literal/taxa/bits | PASSOU | PASSOU, idêntico |
| W4 | PCM 32 estéreo escala/interleave | PASSOU | PASSOU, idêntico |

## IDs únicos e causas

- `TOKEN-DECLARACAO-01` (funcional/inconsistência, um sintoma): extrator exigia ponto e vírgula mesmo na declaração CSS final e silenciosamente omitira cor-borda, depois recusava tema válido. Aceita terminador ou fim do bloco, mantendo escopo de seletores simples. Não parser CSS completo.
- `TOKEN-BYTES-02` (falso verde/inconsistência, um sintoma): `read_text` normalizava CRLF, ocultando divergência de bytes LF prometidos e marcando saída em dia. Compara bytes UTF-8 esperados; não escreve. Isso não é diagnóstico de contraste ou segurança.
- `NOTAN-BLOCO-PARCIAL-01` (funcional, dois sintomas agrupados): redução assume blocos completos (dimensões pelo piso, divisor fixo e leitura sem limites da célula). Perde a borda em imagem de dimensão ímpar e escurece faixa branca estreita. Inclui células parciais e usa área real, preservando o limite de lado. O rc1 de aviso de composição continua igual: o defeito está no artefato, não na indicação de qualidade. O resultado foi validado por decodificador cinza/filter0 independente, não por aparência ou estética.

3 defeitos confirmados únicos, 4 sintomas, 8/12 casos corretos na base e 12/12 na candidata; 4/4 da superfície PCM em cada rodada, nenhum defeito confirmado, sem alteração nesse módulo. Não adicionar melhoria pela ausência de bug. Severidade moderada no recorte (falso verde e artefato incorreto), sem segurança.

Reprodução em scratch autorizado (fixture fixa, nenhum manifesto executa comandos): `python -B -m unittest discover -s testes -p test_cacar_criacao.py -v`. Base 0,965 s, 4 subcasos RED (log completo local SHA-256 `17c10aba4a527da47fe180e80cb3b45ae84b9f1b629569237013b977ef7d7bae`), candidata 1,149 s, 12/12 GREEN (`9d74c075ac677937914379b1d5dde85fbc1e10b5033d7991e89e28e867ea80e2`). 24/24 cenários, duas rodadas, 20 chamadas CLI (10 por rodada incluindo preparação T3/T4) e 8 chamadas API PCM; nenhum caso adicional. Encerramento por cobertura e teto cumulativo de casos. Tempo de execução referido é suíte pequena, não benchmark.

Revisão independente, outras entradas CSS/PNG, Windows, QML runtime, estética e suíte ampla ainda NAO_MEDIDO; nenhum teste de áudio tocado, música ou síntese. Aprovação não é conclusão global, não promover sem revisão. As duas alterações em tokens e a alteração de notan são pequenas e limitadas às causas demonstradas.
