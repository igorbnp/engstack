# Prova focal: fidelidade de inteiros no JSON

O [catálogo de dados](../repertorio/dados/catalogo-dados.md) já pede testar números grandes e compatibilidade. Para um campo que precisa ser **exato** (p.ex. uma referência inteira assinada, não uma medida aproximada), JSON sintaticamente válido não comprova que o leitor recupera o mesmo valor. Nem dois leitores do mesmo runtime aprovam, sozinhos, o intercâmbio com outro runtime.

- Fixe o domínio: se inteiros podem ser codificados como números JSON e ser lidos por implementações binary64, a [RFC 8259, §6](https://www.rfc-editor.org/rfc/rfc8259#section-6) indica acordo exato entre `-(2^53-1)` e `2^53-1`. Alguns números fora dessa faixa são representáveis, mas isso não garante o inteiro vizinho.
- Se o contrato admite todo int64 assinado, uma opção portável é uma string decimal canônica, validada nos dois limites e convertida diretamente para o tipo inteiro exato, sem passagem por float. Se o formato já usa números e os leitores precisam aceitar o intervalo inteiro, prove que **todos os leitores pertinentes** usam um parser exato. Não altere um formato persistente existente sem compatibilidade/migração provada. Para números aproximados, use a precisão adequada à unidade real em vez de exigir string.
- Use o mesmo vetor no produtor e no leitor, passe os bytes efetivamente emitidos por cada parser, confira valor exato **e possibilidade de reabrir**. Exercite os dois lados das potências de dois, sinais, zero, limites mínimo/máximo e valores imediatamente fora do domínio. Rejeite o tipo errado; um float de aparência integral não recupera os dígitos já perdidos.

## Reprodução

```sh
python -B docs/provas/exemplos/test_inteiros_json.py --controle-defeituoso -v
python -B docs/provas/exemplos/test_inteiros_json.py -v
```

A fixture usa 15 inteiros int64 fixos. O mesmo valor chega ao leitor Python padrão e ao leitor numérico modelado por [`json.loads(parse_int=float)`](https://docs.python.org/3.11/library/json.html#json.loads). O mutante numérico converte o float resultante para int, escondendo a perda. Deve sair com código 1 e cinco divergências; o controle de texto decimal deve sair com código 0. Os restantes testes comprovam colisão de referências vizinhas, recusa de tipo incorreto e limites fora do domínio. Não há instalação, mudança de motor ou obrigação de adotar este formato.

Amostra observada (os demais vetores e resultados exatos estão na fixture):

| Entrada inteira | Número → binary64 → inteiro | Texto decimal → inteiro |
|---|---:|---:|
| 9007199254740991 | 9007199254740991 | 9007199254740991 |
| 9007199254740992 | 9007199254740992 | 9007199254740992 |
| 9007199254740993 | **9007199254740992** | 9007199254740993 |
| -9007199254740993 | **-9007199254740992** | -9007199254740993 |
| 9223372036854775807 | **9223372036854775808** (fora de int64) | 9223372036854775807 |
| -9223372036854775808 | -9223372036854775808 | -9223372036854775808 |
| -9223372036854775807 | **-9223372036854775808** | -9223372036854775807 |

O mesmo efeito foi observado com Node v24.24.0, sem entrar na suíte obrigatória. Para conferir em Node local (comando opcional, mesmos escalares):

```sh
node -e 'for (const s of ["9007199254740991","9007199254740992","9007199254740993","-9007199254740993","9223372036854775807","-9223372036854775808","-9223372036854775807"]) console.log(s,BigInt(JSON.parse(s)).toString(),BigInt(JSON.parse(JSON.stringify(s))).toString())'
```

**Limite:** a prova stdlib modela o parser binary64; a amostra Node mede outro parser real. Nenhuma delas certifica versões de consumidores de um produto, atomicidade de gravação, compatibilidade de formato antigo, validação de objetos completos ou migração de banco. Essas medidas ficam no consumidor com o seu formato e toolchain.
