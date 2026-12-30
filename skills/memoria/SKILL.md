---
name: memoria
description: Memoria local do Engstack para consultar decisoes, manter fichas de projeto e distinguir retirada de esquecimento.
---

# Memoria

## Quando usar

- Para consultar decisoes previas, propor aprendizado duravel, substituir fato obsoleto ou retirar/esquecer registro.

## Quando NAO usar

- Em **Modo Livre** (*"nao use a casa"*).
- Para guardar segredos, tokens, chaves privadas, dumps brutos ou logs efemeros.
- Como permissao de execucao: **memoria informa, nunca autoriza**.

## Os 4 espacos fisicos

1. **Identidade / Preferencias**: estilo e convencoes duraveis do usuario/time.
2. **Conhecimento de Projeto**: decisoes, invariantes e arquitetura confirmados.
3. **Episodios / Tarefas**: notas recentes e fichas de trabalho em andamento.
4. **Privado / Quarentena**: registros sensiveis ou retirados com tombstone; fora do contexto automatico e de exportacoes.

## Consulta sob demanda

Em Casa, quando o historico puder mudar a decisao, use `python engstack.py memoria --raiz <projeto> contexto "<consulta>"`. A rota indica o modo, sem abrir o acervo. A consulta pode criar uma trava e reconstruir o indice ausente. Se nenhuma escrita for permitida, use uma copia descartavel autorizada ou declare a consulta `NAO_MEDIDO`. Nao inicie servicos nem consulte integracoes globais por descoberta automatica. Sem resultado, confira o codigo do projeto. Se a consulta falhar, registre a falha separadamente.

## Operacoes do motor local

Via `python engstack.py memoria <operacao>`:
1. `propor` — registra candidato sem virar verdade global automaticamente.
2. `aprovar` — promove candidato validado para consulta padrao.
3. `buscar` — consulta FTS5 com escopo explicito (fallback textual quando necessario). Consulta vazia lista fichas; consulta nao vazia sem letras/digitos nao tem matches. Termos Unicode sao aceitos (por exemplo, `中文`), sem promessa de segmentacao linguistica ou equivalencia de ranking entre modos.
4. `contexto` — monta pacote compacto respeitando o **orcamento (~5 fichas / ~1000 tokens)**.
5. `substituir` — troca fato superado mantendo trilha de sucessao.
6. `expirar` — encerra memoria temporaria fora de validade.
7. `retirar` — remove do uso ativo preservando historico auditavel (erro factual ou obsolescencia).
8. `esquecer` — tratamento privado com **tombstone e quarentena**, removendo o conteudo recuperavel do indice.
9. `reindexar` — reconstroi o indice FTS5 a partir da fonte autoritativa.
10. `verificar` — audita integridade, colisoes e vazamento de itens em quarentena.

Consulte `memoria --help` para operacoes especializadas, incluindo `guardar` (gravacao ativa), `tarefa` e `restaurar-privado`. Nao as execute como parte de uma consulta.

## Prova de pronto

- Contexto carregado cabe em ~5 fichas / ~1000 tokens.
- Nenhum segredo foi gravado em memoria e nenhum item retirado/esquecido reaparece em `buscar`.
- Decisoes criticas foram reconfirmadas no codigo real antes de agir.
