## Resultado e escopo

- Problema, necessidade concreta e resultado observavel:
- Base Git (SHA) / revisao candidata avaliada (SHA):
- Risco / perfil / contrato da tarefa:
- O que muda, o que nao muda e por que esta fatia e suficiente:

## Pesquisa e decisao

- Nivel 0, 1 ou 2, conforme `route`:
- Fonte(s) primaria(s), revisao/data, caminho ou link, conclusao aplicavel e limites:
- Alternativas consideradas e motivo da escolha; em nivel 0, explique por que nao era necessario pesquisar externamente.
- Licao reutilizavel ou errata (link em `docs/pesquisas/` ou teste):

## Prova de comportamento

| Resultado esperado | Comando/entrada/cenario real | Base/antes | Candidata/depois | Evidencia e escopo |
|---|---|---|---|---|
| Caso positivo | | | | |
| Caso negativo / regressao | | | | |

- Testes de regressao/suite, `check --staged`, `git diff --check` e `proof verify` quando aplicavel; declare `PASSOU`, `FALHOU` ou `NAO_MEDIDO` para cada alvo relevante.
- Se UI: capturas reais, acoes/teclado e medidas pertinentes; aprovacao estetica e funcional sao distintas.
- Se carga ou performance: baseline, carga/duracao, integridade, metrica e limites; nao extrapolar.
- Riscos, efeitos proibidos, migracao/rollback e o que ficou NAO_MEDIDO:

## Revisao independente (mediante risco)

- Revisor distinto do autor; SHA exato revisado, ambiente, cenarios reproduzidos:
- Achados bloqueantes e resolucao; sugestoes opcionais e limitacoes:
- Veredito: APROVADO / AJUSTAR / REPROVADO / NAO_MEDIDO.

A pesquisa fundamenta a escolha, mas nao e prova de execucao. Nao marque uma etapa como concluida apenas por preencher o template. Nao inclua dados privados, segredos, logs brutos ou detalhes desnecessarios de falhas sensiveis em PR publico. Novo SHA/base material exige revalidacao. O merge fica condicionado ao portao do repositório e a autorizacao do mantenedor.
