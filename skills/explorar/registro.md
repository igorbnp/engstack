# Registro mínimo de exploração

Adapte o registro já existente da tarefa (contrato, teste, nota, recibo ou PR). Não duplique registro sem finalidade. Uma única ficha de campanha pode conter várias frentes. Não cole conversas, caminhos pessoais, segredos ou dados sensíveis; preserve evidência sanitizada no espaço autorizado. Este modelo é orientativo, nunca autorização.

## Antes (congelar critérios)

- **ID / pergunta / finalidade:** ...
- **Modo(s) escolhidos / nível de pesquisa / responsável pela possível adoção:** ...
- **Base/revisão/ambiente e alvo:** ...
- **Escopo autorizado / exclusões / efeitos proibidos:** ...
- **Hipótese / métrica e unidade / meta / delta material / tolerância:** ...
- **Gates eliminatórios + critérios e denominador (inclua ausências):** ...
- **Oráculo ou fonte independente / controles públicos / referências a holdouts restritos ao árbitro:** ...
- **Teto cumulativo** (tempo de parede, rodadas, tentativas, ferramentas, custo ou não medido): ...
- **Paradas:** meta/pergunta, platô, teto, bloqueio, cancelamento.
- **Papéis, fronteiras e independência:** autor(es), juiz/revisor, integrador; como impedir vazamento antes de congelar candidatos.

## Durante (uma linha por rodada/frente/candidato)

| ID + hipótese/caso | Fonte/versão ou comando/ambiente | Resultado bruto/artefato e digest quando aplicável | Status | Custo e limites | Refutação / revisão |
| --- | --- | --- | --- | --- | --- |
| ... | ... | ... | PASSOU / FALHOU / NAO_MEDIDO | ... | ... |

Referencie evidências realmente produzidas no espaço apropriado, sem declarar recibo validado se não executou `proof verify`. Um digest prova identidade de bytes, não sua semântica. O nível de independência é informativo: autor próprio, revisão posterior independente, holdout genuinamente reservado; não são equivalentes.

**Independência observada:** declare separadamente autoria, holdouts não compartilhados por procedimento e isolamento técnico realmente imposto. Workspace compartilhado, ainda que os autores não tenham recebido testes, não prova isolamento técnico nem anonimato do autor. Registre acesso possível, momento do congelamento e o que o árbitro verificou.

## Fechamento

- **Placar/cobertura:** numerador, denominador, ausências, por critério, sem compensar gates; ganhos e regressoes medidos contra base.
- **Parada e consumo:** motivo observado, rodadas/tentativas/custo/tempo; desconhecido = NAO_MEDIDO.
- **Decisão por item:** candidato à adoção / aprofundar / descartar / empate; por quê, risco, contraprova, alcance, invalidadores e próximo passo.
- **Destino proposto:** conhecimento técnico/registro de projeto, catálogo de instrumentos do ecossistema, material pessoal aprovado ou descarte. Resultado privado não se publica pelo simples fato de explorar.
- **Handoff:** revisão da base, evidências reais, pendências e comando de retomada quando necessário; não reexecute após parada sem nova campanha autorizada.
