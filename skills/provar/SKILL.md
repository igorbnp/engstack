---
name: provar
description: Separa check de proof, exige Errata executavel, provas positivas/negativas e saude funcional real.
---

# Provar

## Quando usar

- Antes de declarar qualquer tarefa de construcao, correcao, seguranca ou entrega como `PASSOU`.

## Quando NAO usar

- Rascunho exploratorio descartavel explicitamente marcado como nao verificado.

## `check` vs `proof`

- **`check`** (`engstack.py check`): verificacao rapida e barata de higiene, segredos, PII e regras estaticas.
- **`proof`** (`engstack.py proof inspect|run|verify`): prova funcional executada do comportamento real prometido (`templates/prova.json`). Um `check` verde **nao** substitui uma `proof` verde.

## Fluxo

1. **Provas positivas e negativas**: todo controle critico precisa de:
   - caso **positivo** (o uso valido funciona como esperado);
   - caso **negativo** (entrada invalida, erro ou violacao e rejeitada — evita falso `PASS`).
2. **Saude funcional real**: nao aceite "HTTP 200" ou "arquivo existe". Exercite o fluxo real (consulta, persistencia, resposta semantica, saida de CLI, codigo de erro).
3. **Errata executavel (`templates/errata.md`)**: ao corrigir um bug real, escreva uma contraprova que:
   - **reprova** no commit/estado defeituoso exato;
   - **passa** no commit corrigido.
4. **Honestidade operacional**:
   - `PASSOU`: comando executado agora, retorno valido e evidencia conferida.
   - `FALHOU`: comando executado e falhou (nao esconda).
   - `NAO_MEDIDO`: nao foi possivel executar (ferramenta ausente, sem ambiente alvo). Nunca promova `NAO_MEDIDO` a `PASSOU`.

5. **Mapa local de superficies (sob demanda)**: em produto com varias entradas
   de usuario ou clientes de programa, descubra as entradas no codigo/contrato
   e mantenha uma receita curta por funcionalidade e entrada real. Teclado,
   controle, CLI, biblioteca, API e GUI nao se certificam entre si. Leia
   [mapa e manutencao](referencias/superficies.md). Nao crie nova skill obrigatoria:
   reaproveite o harness e a prova existentes.

## Prova de pronto

- `check` executado e limpo.
- `proof verify` (ou suite automatizada equivalente) executado com casos positivos e negativos.
- Correcao de defeito acompanhada de Errata executavel reproduzivel.
