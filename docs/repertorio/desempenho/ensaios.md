# Três ensaios de decisão, não três promessas para produção

**Receita:** Python 3 stdlib e armazenamento temporário privado. Não instalar ferramentas. Para apenas conferir o histórico: `python3 -I -B verificar.py`. Para refazer **sem sobrescrever** o recibo, a partir desta pasta:

```sh
D=$(mktemp -d /var/tmp/engstack-perf.XXXXXXXX)
TMPDIR="$D" python3 -I -B experimentos.py > "$D/novo.json"
python3 -I -B verificar.py "$D/novo.json"
```

Python deve estar sem `-O`; as invariantes semânticas são conferidas durante a medição. O recibo JSON guarda a identidade do script, valores brutos de cada rodada e latências individuais por rajada, contexto do runtime e hardware **sem** nome de máquina/usuário. O verificador recalcula os resumos e recusa quatro mutações: mediana inventada, pico de concorrência incorreto, percentil incoerente e identidade de script trocada. Ele não autentica o operador nem prova que JSON fabricado é impossível.

**Condições:** uma máquina Linux x86_64, i7-1165G7 / 8 CPUs lógicas na afinidade; Python 3.11.16, SQLite 3.53.1, arquivo de ensaio em Btrfs. Uma execução integral; seis rodadas por variante, blocos determinísticos com ordem balanceada para evitar sempre favorecer a primeira/última posição; sem fixar frequência/temperatura, controlar SSD/estado do SO ou parar outros processos. Sem perfis de usuário, rede, cliente real, kernel global modificado, crash forçado ou PC1. Apresentar mediana [mín.–máx.]; arredondamento **somente** na apresentação. Sem teste de significância: observação aqui não prevê outra máquina. Espaço de tempo medido é o bloco de trabalho, não lançamento do script.

### 1. Escrita local: transação unitária, em lote e única

72 pares determinísticos (ID, ID²) em um **novo banco por rodada**, mesmo SQLite, `journal_mode=DELETE`, `synchronous=FULL`, mesma instrução, mesma entrada. Tempo da primeira transação a último COMMIT (não inclui schema/reabertura). Após fechar e reabrir: `integrity_check=ok` e igualdade exata de todas as linhas ordenadas.

| Itens/commit | Lote total ms |
|---:|---:|
| 1 | 523,96 [309,58–2.553,16] |
| 12 | 33,91 [28,08–39,21] |
| 72 | 4,92 [4,39–7,43] |

**Decisão:** para uma importação cujo aceite só ocorre no fim, testar agrupar commits antes de buscar outro banco. Se cada item precisa confirmação durável imediata, esse ganho muda o contrato e **não** é uma substituição equivalente. A rodada de 2.553,16 ms foi mantida; causa não isolada. Btrfs identifica filesystem, não a política real do hardware em falta de energia. Banco novo não significa disco ou caches frios. Não há conclusão sobre WAL, SQL concorrente nem curva assintótica.

### 2. Cálculo: materializar ou consumir em fluxo

75.000 inteiros determinísticos, mesma soma exata comparada com oráculo constante. Cada caso roda em **processo novo**; relógio cobre apenas o cálculo, sem inicialização/imports. Um segundo processo mede o pico de alocações Python com tracemalloc separadamente do tempo para não transformar custo de instrumentação em resultado.

| Variante | Tempo ms | Pico Python rastreado |
|---|---:|---:|
| Lista materializada | 6,71 [6,09–10,35] | 2.414.640 B em todas as seis |
| Gerador | 5,72 [5,49–10,42] | 536 B em todas as seis |

**Decisão:** se o uso é uma única passagem, medir retenção antes de sugerir uma reescrita nativa. Não há medição de RSS, GC global, GPU, energia, Rust/C, workload textual ou algoritmo que exija indexação. Os intervalos de tempo se sobrepõem; o ensaio sustenta a redução de retenção, não uma afirmação geral de ganho de velocidade. O número de 536 B exclui interpretador, dados anteriores ao tracer e alocações não rastreadas.

### 3. Concorrência: sobrepor espera vs deslocar fila

Rajada de 40 operações locais, capacidade simulada do serviço = 4; quatro operações esperam 10 ms e as outras 3 ms com asyncio. Todas disponíveis no início: as latências contam da chegada **comum** até a conclusão, incluindo espera na fila dos dois semáforos. Limite do cliente varia. Ordem/conteúdo dos pares (ID, ID²) verificados. Cada rajada usa novo loop no mesmo processo; os 40 coroutines são criados nos três cenários. Pico abaixo é concorrência **admitida pelo cliente**, não quantidade de tarefas alocadas. Tempos reais medidos em relógio monotônico, mas I/O é **simulado**, sem servidor/rede.

| Limite do cliente | Lote total ms | p95 da rajada ms (mediana de 6 p95, não p95 global) | Máx. admitidas |
|---:|---:|---:|---:|
| 1 | 153,13 [152,71–161,62] | 146,90 | 1 |
| 4 | 41,92 [41,72–42,47] | 38,73 | 4 |
| 40 | 41,94 [41,87–43,12] | 38,74 | 40 |

**Decisão:** 4 sobrepôs esperas e 40 não mostrou benefício identificável sobre 4; os intervalos se sobrepõem. Não é prova de equivalência estatística, valor universal de limite, gasto de RAM ou p99 em tráfego contínuo. Se a carga real for independente e contínua, fixe as chegadas e capture eventos atrasados, falhos e desistências.

### Onde parar

Os três comportamentos locais e a integridade semântica no escopo indicado foram exercitados; não há evidência para promover bibliotecas específicas nem ajustar um projeto real. Nenhum aplicativo de leitura/jogo, plataforma móvel, biblioteca nova, bateria, renderização ou pipeline de CI foi qualificado. Para adoção, repetir com a jornada real, orçamento predeclarado, variação entre sessões e segundo operador independente. Se a repetição divergir, publicar as duas séries, não só a conveniente.
