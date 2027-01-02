# Checklist sob demanda: banco de dados e persistência

**Quando usar:** ao criar, migrar ou consultar banco ou serviço com persistência. Custa 0 tokens até este contexto; não é regra global nem obriga usar banco.

## Modelagem
- [ ] Constraints no banco (PK, UNIQUE, FK, CHECK) como última linha de defesa, não só validação na aplicação.
- [ ] Uma fonte única de verdade por dado; cache ou índice derivado pode ser reconstruído.
- [ ] `NOT NULL` por padrão; `NULL` só com significado explícito.
- [ ] Cuidado com `CHECK` + `NULL`: `CHECK (x > 0)` aceita `NULL`; reforce `NOT NULL` ou `CHECK (x IS NOT NULL AND ...)`.
- [ ] Tipos próprios (`enum`, domínio ou `CHECK`) para valores fechados, sem string livre.
- [ ] Dinheiro em inteiro na menor unidade (ou decimal exato), nunca `float`.
- [ ] Data/hora em UTC (`timestamptz` no Postgres), convertendo só na borda de exibição.
- [ ] Dado sensível cifrado em repouso; busca por igualdade via blind index, nunca em claro.
- [ ] Integridade multi-dono: toda FK e consulta inclui o dono/tenant; PK/UNIQUE compostos quando couber.

## Estado e histórico
- [ ] Estados impossíveis bloqueados no banco (`CHECK`, `UNIQUE` parcial, FK).
- [ ] Máquina de estados explícita; transições só pelos caminhos permitidos.
- [ ] Timestamps por etapa (`criado_em`, `pago_em`, `cancelado_em`), não um `atualizado_em` genérico.
- [ ] Log/extrato append-only (só `INSERT`), sem `UPDATE`/`DELETE` em histórico.
- [ ] Estorno/ajuste como novo lançamento; nunca reescreva o passado.
- [ ] `ON DELETE CASCADE` longe de dinheiro e auditoria; prefira `RESTRICT` ou remoção lógica onde a perda importa.

## Transações e concorrência
- [ ] Isolamento adequado: no Postgres `SERIALIZABLE` onde houver invariante financeira/concorrente; no SQLite `BEGIN IMMEDIATE` + `WAL` + `busy_timeout`.
- [ ] Conflito de serialização ou `SQLITE_BUSY`: refaça a transação inteira desde a leitura, não só a última instrução.
- [ ] Nunca chame API ou serviço externo dentro de transação.
- [ ] Efeito externo (e-mail, fila, webhook) só depois do commit; ou grave a intenção transacional e dispare com retry.
- [ ] Idempotência por chave de negócio/`UNIQUE` (ex.: `idempotency_key`), não por "já executei".
- [ ] Fila com lease/prazo e confirmação atômica (`FOR UPDATE SKIP LOCKED` ou `UPDATE ... RETURNING`), sem dois workers no mesmo item.
- [ ] Timeout em query, lock e transação; transação curta, sem esperar humano.

## Migrações
- [ ] Nunca edite migração já aplicada; corrija com nova migração.
- [ ] Sem `IF EXISTS`/`IF NOT EXISTS` que mascare erro real de schema.
- [ ] Compatibilidade expandir-e-contrair: código antigo roda no schema novo durante a janela; retire o antigo só depois.
- [ ] Backup e ensaio da migração sobre cópia antes de troca maior, com volta pronta.

## Consultas e desempenho
- [ ] `LIMIT` em toda listagem; nunca retorne tabela inteira para o cliente.
- [ ] Paginação por cursor (chave ordenada) em tabelas grandes, não `OFFSET` crescente.
- [ ] `EXPLAIN`/`EXPLAIN ANALYZE` no Postgres ou `EXPLAIN QUERY PLAN` no SQLite antes de criar índice ou cache.
- [ ] Proibido `DELETE`/`UPDATE` manual em produção sem transação, `WHERE` conferido e plano de volta.

**Atribuição:** adaptado para uso offline (SQLite e Postgres), inspirado em dbdeslop.com (`reylosql/database-deslop`, MIT) e no resumo visual de @lorenzolfm; é checklist sob demanda da IA, não obriga banco nem vira regra global.
