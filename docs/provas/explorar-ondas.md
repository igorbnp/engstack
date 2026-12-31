# Explorar — aprendizado das ondas experimentais

## Ondas 1–3 (2026-12-30)

Após a campanha piloto, executou-se uma campanha separada com teto de 30 minutos e três ondas (produção, contraprova, perfil de uso/decisão). Dados sintéticos e pesquisa de fontes públicas; sem produto alterado ou adoção. Concorrentes e revisores trabalharam em arquivos distintos no mesmo workspace. A reserva de casos foi procedimental, não isolamento técnico. Tokens, custo de inferência e eficácia longitudinal NAO_MEDIDO.

- Olimpíada: duas implementações de reconstrução incremental com propagação transitiva, ordem determinística e preservação da saída anterior em caso de erro. Cada candidata passou 62/62 holdouts do árbitro (124 invocações). No teste de cadeia, medianas 49,22 e 40,72 ms (cinco repetições, intervalos sobrepostos). Não há vencedor seguro, nem comparação causal do método.
- Garimpo: [Difftastic 0.72.0](https://github.com/Wilfred/difftastic), [jd 2.5.1](https://github.com/josephburnett/jd), [DeepDiff 9.3.0](https://github.com/seperman/deepdiff). Sete projetos, três executados, 36 observações iniciais + 12 suplementares + 12 repetições; duas contraprovas adicionais independentes. No recorte testado, jd confundiu inteiros adjacentes a partir de 2^53 e aceitou membro JSON duplicado; flags SET esconderam ordem/multiplicidade. Difftastic --exit-code não distinguiu mudança de indentação com efeito observável; --ignore-comments ocultou diretiva de encoding Python cujo comportamento mudou. Comparadores auxiliam a revisão, não substituem parse estrito e prova comportamental. Não instalar ou adotar automaticamente.
- Investigação: consulta a fontes sobre aprendizagem de caracteres mandarins. A [retratação 10.1017/S0272263125000087](https://doi.org/10.1017/S0272263125000087) refere-se ao [corrigendum 10.1017/S0272263124000780](https://doi.org/10.1017/S0272263124000780), substituído por [10.1017/S0272263125000099](https://doi.org/10.1017/S0272263125000099), não ao [artigo original 10.1017/S0272263124000184](https://doi.org/10.1017/S0272263124000184). A classificação inicial do agente foi FALHOU; após conferência do aviso e revisão independente, PASSOU neste recorte. A eficácia de um método de estudo para uma pessoa não foi medida.
- Competição: índice SQLite FTS5 e índice invertido Python, ambos 140/140 consultas independentes. Uma nova série introduziu scan normalizado e três perfis, com 300/3.000 documentos. Em 3.000 documentos, medianas de 3 processos (ms por lote de 60 consultas): scan 124,25 rara/137,97 comum; SQLite 9,16/102,93; Python 0,91/204,41. Construção 34,14/60,55/122,11 ms; RSS 12.032/16.896/22.912 KiB respectivamente. ID exato também medido. A inversão por perfil e custo inicial impedem declarar campeão universal; relevância, update, escala maior e integração NAO_MEDIDO.

**Correções universais:** identidade exata da fonte e relações editoriais; equivalência semântica por flags, precisão, ordem, multiplicidade e efeitos; baseline mais simples, estratificação e amortização; distinção entre holdout procedimental e cegamento físico. A skill incorpora esses quatro pontos; estas observações não são notas de qualidade global.

## Ondas 4–6 (2026-12-31 UTC)

Novo teto compartilhado de 30 minutos, sem criação de apps, produto, PC pessoal, instalação ou adoção. Onda 4: autores de frentes distintas; onda 5: árbitro e revisores de artefatos congelados, com holdouts procedimentais; onda 6: perfil de uso reduzido e síntese para decisão. O árbitro fixou os casos antes de ler as implementações; workspace compartilhado, anonimato/isolamento técnico NAO_MEDIDO. Código e relatório originais congelados por SHA-256; as provas didáticas portáveis nesta branch exercitam os princípios, não reproduzem os benchmarks integralmente.

### Olimpíada: agendamento de intervalos

Contrato de tarefas inteiras [início,fim), peso positivo; maximizar peso de subconjunto não sobreposto, empate por menos tarefas e IDs ordenados. DP ponderado com predecessor por busca binária: 184/184 casos autorais vs 105/184 greedy de menor término, 15/15 entradas inválidas rejeitadas, duas cargas estruturadas de 500 intervalos cada. Árbitro: 102/102 grupos adicionais (5 manuais, 90 gerados com oráculo enumerativo, 7 inválidos). Candidato SHA-256 `95cdb53e4ccf9ea8f5515ac45f1cdad0e0b5ba84f223c7beaa63f0a9e8980cb1`. Tuplas de desempate podem custar O(n²); não mede agendamento de múltiplos recursos, datas civis ou escala real. Decisão: técnica candidata sob requisito de maximização; sem incorporar novo agendador.

### Garimpo: pacotes de evidência

[zipfile](https://docs.python.org/3.12/library/zipfile.html), [tarfile](https://docs.python.org/3.12/library/tarfile.html), [gzip](https://docs.python.org/3.12/library/gzip.html), [Reproducible Builds: archives](https://reproducible-builds.org/docs/archives/). CPython 3.12.16. Duas árvores de sete arquivos com metadados/ordem distintos; Unicode e binários, dois nomes iguais em diretórios distintos. ZIP_STORED com ZipInfo fixo, membros ordenados; tar PAX com mtime, mode, uid/gid e nomes de usuário/grupo fixos, gzip filename vazio/mtime zero. 76/76 observações, repetição em outro processo com TZ/seed diferentes; ambas as receitas canônicas conservaram hashes (ZIP 1749 B, tar.gz 686 B). Baselines preservaram conteúdo mas variaram bytes. Sete negativos por formato incluíam duplicata idêntica, que o dicionário ingênuo aceitou por colapsar cardinalidade. Revisão independente: 29/29 hashes e 6/6 observações sobre modo 0644 contra 0755 e mudança de conteúdo. Mesmo nome/conteúdo pode ser equivalente para pacote normalizado, mas não para backup fiel. Não medir tamanho deste fixture como ranking de compressão. Interoperabilidade, perda física, escala e Windows NAO_MEDIDO. Decisão: stdlib suficiente para recorte, sem nova dependência.

### Investigação: mutation score

- [Just et al. FSE 2014](https://doi.org/10.1145/2635868.2635929): 357 defeitos reais de cinco projetos Java; 262 acoplados (73,39%). Seleção de falhas isoláveis, não causalidade de prevenção.
- [Papadakis et al. ICSE 2018](https://doi.org/10.1145/3180155.3180183): correlação ~0,05–0,20 ao controlar tamanho; suítes top 10% melhoraram significativamente contra referência de mesmo tamanho em 138/231 falhas Defects4J e 59/68 CoreBench (proporção de falhas com melhora, não taxa de detecção). [Chen et al. ASE 2020](https://doi.org/10.1145/3324884.3416667) questionam estratificação rígida e reusam 231 falhas; não é população independente.
- [Petrović et al. ICSE 2021](https://doi.org/10.1109/ICSE43902.2021.00087): de 1.502 bugs analisados retrospectivamente, 1.043 acoplados; intervenção longitudinal em uma empresa, não prova redução causal de incidentes. [Schuler e Zeller, STVR](https://doi.org/10.1002/stvr.1473): equivalência é custo real; amostra de 140 mutações, ~45% dos não detectados eram equivalentes (resumo, não texto integral).
- Objetos/DOIs conferidos por identidade; diferenças de pré-print/data não são novos estudos. Relações editoriais ausentes na resposta parcial não provam inexistência de avisos; estado global de revisão/retração NAO_MEDIDO. Revisão de autor distinto confrontou Papadakis/Petrović; sem replicação dos estudos.
- Controle funcional sintético finito: base 11/11 no oráculo integral; suíte de dois casos mata 2/2 mutantes gerados, mas deixa sobreviver 1 defeito reservado autoral que viola o caso 11. Um equivalente demonstrado nos 11 casos. Não há nota universal. Decisão: teste de mutação como feedback incremental de sensibilidade, não substituir prova de requisito, triagem de equivalente, regressão ou revisão. Ver [Provar](../../skills/provar/SKILL.md).

### Competição: evento durável de um escritor

A: JSONL com scan, validação e fsync por append, bloqueio cooperativo flock Unix; B: SQLite DELETE/FULL, transação por append, índice (kind,seq), unique ID. Consulta preserva ordem, identidade textual Unicode e int64; 24/24 grupos do árbitro cada, incluindo 300 eventos gerados, extremos, erros e reabertura. A recusa cauda truncada sem recuperação; B observou falha de processo pré/pós commit autoral, não energia física. Não são garantias equivalentes sob falhas. Sem produto, integração ou Windows.

| Eventos e medida (ms salvo bytes) | JSONL A | SQLite B |
| --- | ---: | ---: |
| 100 append | 9,76 | 2,97 |
| 1.000 append | 797,49 | 31,22 |
| 1.000, 30 seletivas | 46,60 | 0,29 |
| 1.000, 30 comuns | 45,99 | 11,57 |
| 1.000, bytes lógicos após fechar | 23.671 | 77.824 |
| 1.000, pico RSS KiB (processo inteiro) | 14.592 | 15.744 |
| 1, criar + append + 90 consultas | 0,424 | 1,485 |
| 5, mesmo perfil | 1,324 | 1,460 |
| 20, mesmo perfil | 3,478 | 1,876 |

Três processos separados por candidato/escala, mediana, dados iguais e verificações antes/depois dos lotes. A série pequena foi executada pelo autor A com runner do árbitro e ambos congelados. No microperfil de 1 evento não há consulta comum positiva; em 5 eventos as faixas de tempo total se sobrepõem, sem vencedor seguro. RSS inclui interpretador e libs; isso não mede blocos físicos, energia, amplificação de escrita, concorrência nem amortização em produto. JSONL plausível para poucos registros descartáveis e transparência textual; SQLite candidato para volume/consultas e reabertura. Nenhum campeão universal; não promover sem necessidade medida. Fontes: [Python sqlite3](https://docs.python.org/3.12/library/sqlite3.html), [SQLite transações](https://sqlite.org/lang_transaction.html), [SQLite journal modes](https://sqlite.org/pragma.html#pragma_journal_mode), [os.fsync](https://docs.python.org/3.12/library/os.html#os.fsync).

## Destino

Incorporar ao método: critérios de equivalência por finalidade, identidade editorial dirigida, comparação estratificada e honestidade do isolamento; qualificar mutação como feedback proporcional no passo já existente de prova. Seis exemplos executáveis de contraprova em `testes/test_explorar_contraprovas.py`. Nenhuma adoção de algoritmos ou bibliotecas, sem PR adicional de produto. Parada após três ondas com hipótese nova testada e decisão fundamentada; novas campanhas dependem de pergunta material.
