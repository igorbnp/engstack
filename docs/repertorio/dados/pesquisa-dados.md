# Roteiro e prova: dados, concorrência e recuperação

**Pergunta sem opção favorita:** para quais necessidades um arquivo e uma comparação de valores bastam; em quais a escolha muda ao haver mais de um escritor, ausência de rede ou obrigação de restaurar? Uma fonte de verdade é o registro autorizado a decidir o estado; um índice derivado e uma réplica não necessariamente o são.

**Base inspecionada:** EngStack `21dd4f01ea18cbcff7737e53e0c4f8b85eb21745`. `perfis/entrega.md` **já** exige backup SQLite, restauro isolado, integridade e volta sobre dados escritos pela nova versão; `perfis/servico.md` cobre migração, expandir/contrair e rollback; `skills/construir/SKILL.md` exige preservar dados. `ferramentas/memoria/indice.py` já separa índice descartável por escopo e detecta FTS por query real. `testes/test_errata_concorrencia.py` já intercala processos e observa interrupção antes de substituir o arquivo. Não propomos reimplementar isso nem generalizar escolhas internas da memória para outros projetos.

**Lacuna delimitada:** falta uma porta de entrada para escolher **não trocar nada**, arquivo, embedded, serviço, tipo de intercâmbio ou política de conflito conforme quem escreve e o que se perde. Um ponteiro opcional em `perfis/entrega.md`, seção *Arquitetura e dados*, basta. Não tornar a matriz outro gate. Proposta de texto: “Ao escolher persistência, migração, formato de troca ou sincronização, consulte o repertório de dados para comparar opções por invariante, perda aceitável e custo de operação.” Adaptar apenas o link ao local de integração.

**Pesquisa nível 2:** contrato, fonte e testes locais; manuais/RFCs/código/teste upstream; regressão de compatibilidade em Apache Parquet #599 + três experimentos abaixo; contraponto de Bailis às garantias que poderiam ser atribuídas indevidamente a soluções local-first. Os dois trabalhos não são antagonistas: respondem a perguntas diferentes sobre propriedade dos dados e integridade da fusão. Regra de parada: a escolha depende da propriedade em risco, e há pelo menos uma contraprova falsificável para cada família. Adoção em alvo e comparação cega entre produtos continuam **NAO_MEDIDO**.

### Execução reproduzível

A partir desta pasta, rode `python3 -I -B provar_dados.py`. Requer só Python 3.11+ com módulo sqlite3, suporte a WAL e diretório temporário gravável. O script cria exclusivamente fixtures sintéticas temporárias e termina com código não zero se qualquer testemunha divergir. Não rode sobre bancos reais. As saídas desta bancada estão em `recibo-dados.json` (gere ao rodar o ensaio; não é versionado) (Python 3.14.10 / SQLite 3.54.1) e `recibo-dados-311.json` (gere ao rodar o ensaio; não é versionado) (Python 3.11.16 / SQLite 3.53.1). As três estruturas de resultados foram idênticas entre as versões; cada uma repetida duas vezes. Versão/arquitetura ficam nos recibos. Reprodução em outro ambiente deve comparar efeitos, não exigir igualdade literal dos campos de ambiente.

| Experimento | Critério estabelecido | Resultado e limite |
|---|---|---|
| E1, identidade | Preservar todos os pares de identificador textual e centavos; aceitar reordenação. As cinco entradas passam na forma, quatro no total e só uma na igualdade por registro. | PASSOU nas cinco comparações da matriz. Oráculo fixado separadamente no script; não é um importador universal nem ensaio com leitores externos. |
| E2, revisão | Dois editores guardam a mesma revisão, a primeira alteração se confirma e a segunda não pode substituí-la silenciosamente. | PASSOU em três pares de operações; CAS detectou 3/3 revisões antigas, sem CAS o estado perdeu uma soma em 3/3. Intercalação controlada de conexões independentes no mesmo processo; não é stress de threads, throughput, isolamento entre tabelas nem cluster. |
| E3, recuperação | Commit no WAL em banco vivo, checkpoint anterior conhecido. Recuperar em novo caminho, provar conteúdo e que novo registro sobrevive à reabertura. | PASSOU na API; o controle copiando somente o principal teve integridade estrutural OK e manteve exatamente (1, alfa), perdendo só (2, beta). Revisão independente encontrou que o oráculo anterior aceitava também uma cópia vazia; a verificação de ambos os braços agora exige pares exatos. Duas cópias adicionais com integrity_check OK (nenhuma linha e uma linha com valor trocado) reprovaram corretamente pela divergência de conteúdo. A nova escrita do controle errado não foi executada, por faltar o pré-requisito semântico. Não é simulação de energia, prova de RTO, arquivo WAL em outro sistema ou backup de produção. |

**Como tentar desmentir o catálogo:** se o estado precisa ser lido/modificado por um operador só e cabe em arquivo sem relação entre entidades, exija que o proponente mostre por que instalar banco supera o arquivo; se conteúdo concorrente não pode ser combinado automaticamente, desafie qualquer política de repetição silenciosa. Uma escolha baseada só na escalabilidade teórica, sem carga ou custo comparado, ainda não venceu esta referência.

**Revisão:** o autor das três fixtures não é seu revisor independente. Repetição pelo autor não é passagem cega com outra pessoa. Revisor: receba primeiro apenas a pergunta e as condições de êxito, escreva suas expectativas para um caso adicional, então execute o script e tente contradizê-lo. Aceitação independente só com recibo separado; não está embutida nestes resultados.

A regressão do falso-verde também é reproduzível por `python3 -I -B testar_oraculo.py`: dois testes alteram apenas a cópia sintética no fluxo integral (remoção de alfa ou troca por omega). Ambos exigem erro de conteúdo e ausência de qualquer recibo de sucesso. PASSOU nos dois runtimes. O teste não substitui a reexecução pelo revisor.

### Validação durante a integração

- Python 3.11.16: `python3.11 -B -m unittest discover -s testes -v` — 159 testes, exit 0.
- Python 3.14.10: `python3 -B -m unittest discover -s testes -v` — 159 testes, exit 0.
- Bancada de dados: três experimentos, dois motores SQLite versionados pelos respectivos runtimes Python; mesma testemunha de domínio em todas as comparações, sem instalação nova.
- Os testes do core são evidência de não regressão no ambiente exercitado, não medição de bancos ou plataformas adicionais. A checagem de nomes pessoais automatizada não possui configuração de PII; os novos arquivos são exemplos e fontes públicas, sem dados privados.
