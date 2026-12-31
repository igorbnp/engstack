# Caçar — terceira onda de QA criações locais

Base oficial conferida do EngStack `1669a77a39ad2c29a29ef65f030496da00dd0e29`; guia Caçar ampliado `3f7e34ee0cd6cfa3b4a9829d5806a8e66e26f281`. Excluídas prosa, memória, roteamento, segurança, produtos, rede, serviços, dados reais e execução de terceiros. Apenas três operações públicas locais: tokens (CLI geração/verificação), valor/notan (CLI imagem válida sintética), decodificação WAV PCM (API local de bytes de amostras inertes, sem música/síntese, sem reprodução). Modalidades funcional, inconsistência e falso verde (quando um verificador afirma estado em dia apesar de contrato de bytes). Oráculos definidos abaixo a partir de docstrings e contratos no próprio código; sem fonte externa/rede. Nenhuma falha da implementação será introduzida.

## Superfície 1 — tokens CSS/JSON/QML
Hipótese: uma declaração CSS final validamente sem `;` pode ser ignorada; `--check` talvez normalize LF/CRLF e dê falso verde apesar da promessa de saída LF determinística sem BOM. Fixture local usa 7 cores hex de seis dígitos, claro texto/preto sobre branco e escuro inverso, todos pares de contraste 21:1. Oráculo independente literal e esperado do módulo `ferramentas/criacao/tokens.py` (docstring: exportação determinística LF sem BOM; parse de temas CSS). Não testamos CSS arbitrário, QML runtime ou qualidade estética.
1. T1: gerar com ponto e vírgula final → rc 0, exatas três saídas, chaves/valores de tema literal e contraste 21, sem CR/BOM.
2. T2: mesma declaração final sem `;` em cada seletor → semanticamente/byte a byte idêntico à T1, rc 0. É sintaxe CSS comum, não entrada corrompida.
3. T3: geração normal seguida de `--check` sem alterações → rc 0, saídas preservadas.
4. T4: geração normal, conversão exclusiva de `tokens.css` para CRLF, `--check` → rc 1, sem reescrever bytes. Contrato de bytes exatos determinado pelo módulo, não equivalência semântica CSS.

## Superfície 2 — notan do valor
Hipótese: blocos parciais de redução podem descartar a borda ou calcular média com denominador maior que o número de pixels. PNGs válidos gerados independentemente em stdlib; verificar PNG de saída em parser pequeno independente (cinza 8-bit, filter0 emitido pelo codificador). Escala preserva toda a área, saída <=240 px no lado maior, branco uniforme resulta tom claro 228; bloco parcial usa só pixels reais, não preto implícito. Consequência física: notan falso escurece faixa branca ou omite borda. Sem corrupção de PNG, vulnerabilidades ou imagem de produto.
5. N1: 2x2 branco → notan 2x2, 4 pixels 228 (rc 1 aviso imagem chapada, esperado).
6. N2: 240x1 branco → notan 240x1, 240 pixels 228 (rc 1 esperado).
7. N3: 241x1 branco → notan 121x1 por passo 2 (inclui borda), 121 pixels 228 (rc 1 esperado).
8. N4: 241x3, tudo preto salvo última coluna branca em todas linhas → notan 121x2, cada linha 120 pixels 28 + 1 pixel 228 (rc 1 aviso faixa dominante esperado).

## Superfície 3 — WAV PCM decode
Hipótese: escala/ordem/interleave dos tamanhos de amostra podem divergir. `ler_wav_bytes` anuncia PCM 8,16,24,32; usar FIXTURES INERTES de três amostras ou dois quadros, não música, áudio não reproduzido nem salvo, decodificação apenas. Oráculo literal escala assinada de intervalo [-1,1) e separação por canal; sample rate 8000. Nenhuma síntese ou análise musical.
9. W1: 8-bit mono bytes [0,128,255] → [-1.0,0.0,127/128], taxa 8000, bits 8.
10. W2: 16-bit mono valores [-32768,0,32767] → [-1.0,0.0,32767/32768], taxa 8000, bits 16.
11. W3: 24-bit mono [-8388608,0,8388607] → [-1.0,0.0,8388607/8388608], taxa 8000, bits 24.
12. W4: 32-bit estéreo frames [mínimo,0] e [máximo,-metade] → canais [[-1,2147483647/2147483648],[0,-0.5]], taxa 8000, bits 32.

## Orçamento/parada
12 cenários baseline e até 12 candidatos, teto 24 cenários / 3 rodadas / 10 min, sequenciais, dados <1 MiB por caso. Preparação (CLI de geração para casos T3/T4) conta como parte do cenário e suas chamadas serão contadas separadamente. Oráculos não mudam após resultados. Se base passar no recorte, não corrigir. Se falhar, preservar resultado e confirmar causa, correção mínima apenas no(s) componente(s) relevante(s), reexecutar os mesmos 12 cenários como uma segunda rodada (incluindo controles em superfície sem mudanças), parar no teto/meta. Não alegar parser CSS completo, garantia visual/estética, decoder geral, Windows ou ausência global de bugs. Suítes extensas fora do orçamento ficam NAO_MEDIDO até nova autorização/revisor.
