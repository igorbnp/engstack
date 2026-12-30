# Contraprova: consulta de memória não vazia não é listagem

- Base oficial: `1669a77a39ad2c29a29ef65f030496da00dd0e29`.
- Contrato: o comando `memoria buscar`/`contexto` consulta termos; uma consulta deliberadamente vazia continua listando fichas. Uma consulta não vazia de símbolos/pontuação, sem termos úteis, não lista fichas arbitrárias.
- Fonte primária: `ferramentas/memoria/indice.py`, funções `tokenizar`, `IndiceMemoria.buscar`; consumidor CLI em `ferramentas/memoria/cli.py`. Não foi usado acervo real.

## Reprodução e oráculo

Quatro fichas sintéticas: uma contém `中文`, outra contém `Урок`, outra trata de agronomia e outra menciona mandarim sem caracteres chineses. A busca `中文 mandarim` deve selecionar somente a primeira; termos inexistentes ou `?!` não devem retornar fichas. As consultas `decisao`, `decisão`, `cult` e consulta vazia são controles positivos. O contexto deve manter a mesma seleção relevante. O teste é repetido em FTS5 e fallback textual, e também exercita a CLI real (com raiz explícita, temporária).

```sh
python -B -m unittest discover -s testes -p test_memoria_consulta_unicode.py -v
python -B -m unittest discover -s testes -v
```

Na base, com o mesmo arquivo de teste, 20 subcasos falharam (3 métodos, rc 1). O filtro ASCII eliminava `中文` e `Урок`, e a condição `not tokens` interpretava a consulta como vazia. O candidato aceita termos alfanuméricos Unicode e separa ausência deliberada de consulta da consulta sem termos. Na versão corrigida, 3/3 métodos passam, inclusive 30 subcasos (11 consultas e 2 contextos em cada modo + 4 chamadas de CLI). Ambiente local Linux, Python 3.14.10, SQLite 3.54.1 com FTS5.

Limites: não é segmentação de palavras CJK, nem promessa de equivalência de tokenização/ranking entre FTS5 e fallback para todos os idiomas. Windows e versões Python/SQLite diferentes não foram medidos. Nenhum acervo privado, serviço ou repositório de produto foi acessado; a suíte local mantém os 3 testes Godot como `NAO_MEDIDO` sem configuração explícita. Revisão independente pendente.

Suíte completa final: 207 métodos executados, 204 aprovados / 3 não medidos (Godot), sem falhas.
