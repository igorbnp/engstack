# Três ensaios de decisão, não três promessas para produção

**Receita:** Python 3.11+ stdlib, sem instalar ferramentas. Use o caminho completo do interpretador em `PY` (no Windows, o seu Python 3.11+; alias da Store não serve). Para apenas conferir o histórico: `"$PY" -X utf8 -I -B verificar.py CAMINHO_DO_RECIBO`; sem argumento e sem `recibo.json` nesta pasta, o script diz o que falta e sai com código 2. Para refazer **sem sobrescrever** o recibo, crie uma pasta nova fora do checkout e rode a partir desta pasta:

```sh
PY=/caminho/completo/do/python
mkdir DIRETORIO_NOVO
"$PY" -X utf8 -I -B experimentos.py > DIRETORIO_NOVO/novo.json
"$PY" -X utf8 -I -B verificar.py DIRETORIO_NOVO/novo.json
```

Os dois CLIs recusam `-O` explicitamente, inclusive o worker. O oráculo semântico e as consultas SQLite não dependem de `assert`. O recibo guarda identidade do script, valores brutos, latências individuais, semente, UTC e contexto genérico de runtime/hardware **sem** nome de máquina/usuário; `null` declara informação opcional não medida. O verificador confere proveniência e resumos, recusa 11 mutações (inclusive ausência de máquina, UTC ou semente), aceita casos sintéticos válidos com percentis empatados ou campos opcionais nulos e executa quatro contraprovas em Python `-O`: rejeição dos três pontos de entrada e recusa de uma soma errada em função chamada diretamente. Ele não autentica o operador nem prova que JSON fabricado é impossível.

**Condições:** uma máquina Linux x86_64, i7-1165G7 / 8 CPUs lógicas na afinidade; Python 3.11.16, SQLite 3.53.1, arquivo de ensaio em Btrfs. Cada execução integral contém seis rodadas por variante, blocos determinísticos com ordem balanceada para evitar sempre favorecer a primeira/última posição; sem fixar frequência/temperatura, controlar SSD/estado do SO ou parar outros processos. Sem perfis de usuário, rede, cliente real, kernel global modificado, crash forçado ou produto real. Apresentar mediana [mín.–máx.]; arredondamento **somente** na apresentação. Sem teste de significância: observação aqui não prevê outra máquina. Espaço de tempo medido é o bloco de trabalho, não lançamento do script.

### 1. Escrita local: transação unitária, em lote e única

72 pares determinísticos (ID, ID²) em um **novo banco por rodada**, mesmo SQLite, `journal_mode=DELETE`, `synchronous=FULL`, mesma instrução, mesma entrada. Tempo da primeira transação a último COMMIT (não inclui schema/reabertura). Após fechar e reabrir: `integrity_check=ok` e igualdade exata de todas as linhas ordenadas.

| Itens/commit | Lote total ms |
|---:|---:|
| 1 | 340,38 [326,83–347,70] |
| 12 | 26,90 [26,02–29,39] |
| 72 | 4,49 [4,32–4,99] |

*medicao historica, sem recibo guardado: refaca antes de usar como numero*

**Decisão:** para uma importação cujo aceite só ocorre no fim, testar agrupar commits antes de buscar outro banco. Se cada item precisa confirmação durável imediata, esse ganho muda o contrato e **não** é uma substituição equivalente. A série anterior à correção dos falsos verdes está preservada no commit `35fa89f48fdf18f4817545b5a1b79c6d7ecb0b3a` (mediana 523,96 ms e máximo 2.553,16 ms para um registro por commit). A nova série foi medida com os bytes corrigidos; os resumos desta página são dela, sem ocultar a variação entre séries nem imputar causa. Btrfs identifica filesystem, não a política real do hardware em falta de energia. Banco novo não significa disco ou caches frios. Não há conclusão sobre WAL, SQL concorrente nem curva assintótica.

### 2. Cálculo: materializar ou consumir em fluxo

75.000 inteiros determinísticos, mesma soma exata comparada com oráculo constante. Cada caso roda em **processo novo**; relógio cobre apenas o cálculo, sem inicialização/imports. Um segundo processo mede o pico de alocações Python com tracemalloc separadamente do tempo para não transformar custo de instrumentação em resultado.

| Variante | Tempo ms | Pico Python rastreado |
|---|---:|---:|
| Lista materializada | 5,36 [5,03–5,65] | 2.414.640 B em todas as seis |
| Gerador | 4,55 [4,27–5,13] | 536 B em todas as seis |

*medicao historica, sem recibo guardado: refaca antes de usar como numero*

**Decisão:** se o uso é uma única passagem, medir retenção antes de sugerir uma reescrita nativa. Não há medição de RSS, GC global, GPU, energia, Rust/C, workload textual ou algoritmo que exija indexação. Os intervalos de tempo se sobrepõem; o ensaio sustenta a redução de retenção, não uma afirmação geral de ganho de velocidade. O número de 536 B exclui interpretador, dados anteriores ao tracer e alocações não rastreadas.

### 3. Concorrência: sobrepor espera vs deslocar fila

Rajada de 40 operações locais, capacidade simulada do serviço = 4; quatro operações esperam 10 ms e as outras 3 ms com asyncio. Todas disponíveis no início: as latências contam da chegada **comum** até a conclusão, incluindo espera na fila dos dois semáforos. Limite do cliente varia. Ordem/conteúdo dos pares (ID, ID²) verificados. Cada rajada usa novo loop no mesmo processo; os 40 coroutines são criados nos três cenários. Pico abaixo é concorrência **admitida pelo cliente**, não quantidade de tarefas alocadas. Tempos reais medidos em relógio monotônico, mas I/O é **simulado**, sem servidor/rede.

| Limite do cliente | Lote total ms | p95 da rajada ms (mediana de 6 p95, não p95 global) | Máx. admitidas |
|---:|---:|---:|---:|
| 1 | 154,58 [152,98–156,12] | 148,31 | 1 |
| 4 | 41,67 [41,11–42,50] | 38,93 | 4 |
| 40 | 41,85 [40,93–42,84] | 38,98 | 40 |

*medicao historica, sem recibo guardado: refaca antes de usar como numero*

**Decisão:** 4 sobrepôs esperas e 40 não mostrou benefício identificável sobre 4; os intervalos se sobrepõem. Não é prova de equivalência estatística, valor universal de limite, gasto de RAM ou p99 em tráfego contínuo. Se a carga real for independente e contínua, fixe as chegadas e capture eventos atrasados, falhos e desistências.

### Onde parar

Os três comportamentos locais e a integridade semântica no escopo indicado foram exercitados; não há evidência para promover bibliotecas específicas nem ajustar um projeto real. Nenhum aplicativo de leitura/jogo, plataforma móvel, biblioteca nova, bateria, renderização ou pipeline de CI foi qualificado. Para adoção, repetir com a jornada real, orçamento predeclarado, variação entre sessões e segundo operador independente. Se a repetição divergir, publicar as duas séries, não só a conveniente.
