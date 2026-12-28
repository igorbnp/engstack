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

## Prova de pronto

- `check` executado e limpo.
- `proof verify` (ou suite automatizada equivalente) executado com casos positivos e negativos.
- Correcao de defeito acompanhada de Errata executavel reproduzivel.

## Estratégia proporcional ao risco (não confundir cobertura com qualidade)

- Defina previamente resultado, oráculo (como distinguir certo de errado), fronteira,
  cenário negativo, revisão e destino. Teste unitário rápido para regras; integração
  para contratos/arquivos/DB; jornada real de ponta a ponta para o efeito do usuário.
- Estado persistente: exercite sequências e invariantes após cada ação, reinício,
  entrada inválida e concorrência quando aplicável. Compare com modelo simples
  independente quando houver divergência difícil de detectar.
- Antes de aceitar regressão corrigida, observe o caso falhar no estado antigo e
  passar no novo. Para teste crítico, um mutante local e deliberado deve ser
  detectado; sobrevivente, timeout e falha de configuração não são sucesso.
- Testes de volume, latência e duração têm carga, orçamento, limites e ambiente
  congelados. Registre distribuição, falhas, pico e limites não medidos.
  Não extrapole do laboratório à produção.
- Em UI, cada controle exige ação e efeito esperado; confirme navegação, foco e
  pixels no runtime real quando o critério for visual. Geometria e DOM simulado não
  substituem renderização. Teste manual independente não substitui teste automatizado.
- Saídas prometidas como novas: declare `"exigir_outputs_novos": true` na spec,
  use diretório temporário exclusivo e afirme conteúdo/efeitos dentro do teste.
  Arquivos preexistentes são recusados sem remoção. Modo legado não garante frescor.
  `proof verify` confirma o recibo e bytes, não certifica semântica nem observador.
- Escolha camadas por risco; registre NAO_MEDIDO quando faltar ambiente, dispositivo,
  observador ou caso. Não agregue tudo numa nota que esconda um bloqueador crítico.

Pesquisa e contraprova: [provas em camadas](../../docs/pesquisas/2026-12-28-provas-em-camadas.md).
