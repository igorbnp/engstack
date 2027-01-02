# Engstack

Kit leve, independente e offline de engenharia assistida por IA. Funciona em Windows e Linux com **Python 3.11+ (biblioteca padrao)** e **Git**, sem instalacao global no `HOME` e sem dependencias de nuvem.

## Comeco rapido

Clone o repositorio e rode o diagnostico:

```bash
git clone <url-do-repositorio> engstack
cd engstack
python engstack.py doctor
```

Para escolher o guia da tarefa no dia a dia, consulte a tabela enxuta de rota em `AGENTS.md`; ela substitui rodar `route` so para selecao de guia. `engstack.py route` continua compativel para scripts e para detalhar risco, impacto, perfil e provas:

```bash
python engstack.py route --intencao construir --risco medio --perfil cli
python engstack.py route --intencao construir --modo rapido
python engstack.py route --intencao construir --risco baixo --modo rapido --impacto dado-novo
python engstack.py route --intencao construir --risco baixo --modo rapido --impacto dados-duraveis
python engstack.py route --intencao memoria --risco medio
python engstack.py route --intencao pesquisar --risco alto --modo livre
```

## Os 3 modos (o metodo e opcional)

| Modo | Quando usar | Efeito |
| --- | --- | --- |
| **Casa** (`--modo casa`, padrao) | Trabalho normal ou importante | Ativa roteamento, skills aplicaveis, memoria e provas minimas. |
| **Rapido** (`--modo rapido`) | Baixo risco e reversivel | Menos skills e registros; mantem prova proporcional do efeito e verdade operacional. Risco medio/alto recomenda Casa. |
| **Livre** (`--modo livre` / *"nao use a casa"*) | Quando quiser agir sem o metodo | Desativa metodo, memoria e orquestracao **naquela tarefa**, preservando restricoes fisicas e regras do servidor Git. |

`--risco` omitido significa baixo quando Rapido foi pedido, medio em Casa; risco medio/alto declarado ou piso material acima de baixo recomenda Casa. `--impacto` e repetivel: `incerteza` e `dado-novo` (criar dado novo) elevam ao menos a medio; `dado-existente` (alterar ou apagar dado existente, aceitando tambem `alterar-dado`, `apagar-dado` e `dados-duraveis`), `contrato-publico`, `permissoes`, `efeito-externo` e `irreversivel` elevam a alto. Declare apenas efeitos reais/materialmente relevantes. `modo` e `risco` no JSON sao efetivos; `modo_solicitado`, `risco_informado` e `escalonamentos` aparecem quando ha efeitos ou escalonamento, explicando a recomendacao (`risco_informado: null` quando omitido). Livre permanece explicito e separado. A rota nao le o codigo nem concede autorizacao. Em Rapido, use a prova de efeito ja disponivel; nao se exige novo recibo nem publicacao. O portao real de entrega da casa e `check` + testes reais + revisao independente/sandbox; o subcomando `proof` permanece como utilitario experimental/opcional por retrocompatibilidade, nao como portao de seguranca. Se o projeto ja exige um gate proprio, ele continua obrigatorio.

## Subcomandos da CLI (`engstack.py`)

| Comando | O que faz |
| --- | --- |
| `python engstack.py doctor [--json]` | Preflight minimo: versao Python/Git, consulta SQLite FTS5 e versao de ferramentas opcionais (`node`, `godot`, `playwright`). O uso funcional de CLIs permanece NAO_MEDIDO. |
| `python engstack.py route --intencao <...> [--risco ...] [--perfil ...] [--modo ...] [--impacto ...]` | Devolve nivel de pesquisa (`0`, `1` ou `2`), skills, perfil e provas minimas em texto ou JSON. A tabela de rota em `AGENTS.md` e a fonte primaria para escolher o guia; o comando continua compativel para scripts e detalhes. |
| `python engstack.py check [--repo .] [--staged] [--alterados] [--pii-config PATH]` | Procura segredo, dado pessoal e arquivo proibido no indice do Git. Diz o que nao leu e o que ficou fora. `--alterados` olha so o que mudou no indice em relacao ao HEAD. Abre os textos de ZIP e DOCX/XLSX/PPTX/ODT/JAR com teto. `--historico` varre commits antigos; `--json` para maquina. |
| `python engstack.py audit-skill <pasta>` | Aponta sinais de ataque em skill externa (alias: `audit`). `SEM_ACHADOS` nao prova que e segura: leia antes de adotar. |
| `python engstack.py proof <inspect\|run\|verify> ...` | Utilitario experimental/opcional por retrocompatibilidade; executa, inspeciona e verifica provas funcionais sem ser portao de seguranca. |
| `python engstack.py auditoria <preparar\|conferir\|dossie\|fechar> ...` | Divide a auditoria em partes para IA barata e junta o dossie para a IA forte; com as decisoes dela, monta o relatorio. |
| `python engstack.py errata <registrar\|verificar\|executar\|corrigir> ...` | Registra, valida integridade e executa contraprovas de Errata. |
| `python engstack.py memoria <operacao> ...` | Motor local do Engstack. Veja [quando consultar](skills/memoria/SKILL.md) e `python engstack.py memoria --help` para as operacoes disponiveis. |
| `python engstack.py publicar --repo . --destino PATH --allowlist PATH` | Exporta uma arvore limpa orientada por allowlist, sem force-push. |

Em `auditoria preparar`, `--testes` recebe uma linha de comando sem operadores de shell (`&&`, `|`, redirecionamento); para shell explicito use `cmd /c ...` no Windows ou `sh -c ...` no Linux.

## Os 8 perfis aceitos por `route --perfil` (`perfis/`)

`entrega.md` é o contrato de entrega, não um perfil: `route` não o aceita, e ele vale para qualquer artefato antes da ativação.

1. `web` — interfaces web, acessibilidade, teclado e renderizacao local sem CDN obrigatorio.
2. `android` — aplicativos moveis, permissoes, ciclo de vida e build reproduzivel.
3. `godot` — jogos e cenas Godot, testes de cena/input e assets locais.
4. `desktop-win` — aplicativos desktop Windows, caminhos, empacotamento e encoding.
5. `desktop-linux` — aplicativos desktop Linux, permissoes, empacotamento e XDG.
6. `cli` — ferramentas de linha de comando, contratos de saida, codigos de retorno e UX.
7. `biblioteca` — APIs publicas, compatibilidade, versionamento e testes isolados.
8. `servico` — APIs/servicos locais ou remotos, saude funcional real, migracoes e rollback.

## Memoria: dois lugares, seis tipos

A memoria informa e **nunca autoriza**: uma nota nao vale como permissao para apagar, publicar ou gastar. Sao dois escopos, em pastas e indices separados:

- **projeto** — fichas Markdown em `fichas/`, na raiz do repositorio, versionadas no Git. Recusa segredo, CPF e e-mail pessoal.
- **privado** — fora do Git, na pasta de `--privado` ou `ENGSTACK_MEMORIA_PRIVADA`. Permite `esquecer` de verdade, com tombstone e quarentena.

Cada ficha tem um tipo: `decisao`, `restricao`, `preferencia`, `armadilha`, `procedimento` ou `handoff`.

```sh
python engstack.py memoria lembrar "Deploy so de segunda a quinta" --origem "pedido do dono"
python engstack.py memoria contexto "posso publicar hoje?"
python engstack.py memoria listar
```

A busca aceita pergunta em frase, plural e flexao. `correspondencia` diz se o acerto foi `completa`, `flexao`, `parcial` ou `nenhuma`; em `parcial`, leia antes de confiar. Sinonimo sem raiz comum nao e achado: tente outra palavra ou `listar`. Ficha trocada por fora (`git pull`, editor) entra na busca seguinte sem comando extra.

Orcamento padrao de contexto: cerca de 5 fichas (~1000 tokens) por tarefa.

### Integridade do esquecimento privado

- Um registro de tombstones invalido bloqueia leituras e mutacoes privadas; o escopo projeto continua independente. Registro ausente com geracao anterior ou desconhecida no indice, ou registro valido com geracao inferior a geracao privada comprovada no indice, tambem bloqueia, inclusive durante restauracao sob trava.
- O compromisso logico do esquecimento ocorre ao gravar o tombstone valido, antes da remocao da ficha e da limpeza do indice. Se a gravacao falhar antes desse compromisso, a ficha permanece intacta. Se a limpeza falhar depois dele, a ficha ja esta logicamente esquecida: repita `esquecer` para concluir a limpeza e, se necessario, `reindexar` para recuperar a busca. Nao restaure conteudo para contornar o tombstone.
- Na quarentena, `verificar` sinaliza erro sem ler as fichas nem consultar o conteudo do indice; totais e presenca do indice ficam nulos (nao medidos). Recupere o registro de tombstones autentico e mais recente a partir de uma guarda conferida antes de tentar a restauracao. Nao substitua um registro invalido ou antigo por um vazio. A verificacao privada nao cria raiz nem inicializa trava; raiz inexistente esta vazia, raiz existente sem trava utilizavel fica nao medida. Indice anterior a guarda nao fornece linhas nem conflitos a auditoria.
- Memoria nova/legada sem tombstones e sem evidencia de geracao anterior ainda pode ser usada. O indice e cache reconstruivel: geracao superior valida e evidencia de regressao, nao autentica a guarda. Com guarda existente valida e indice ilegivel, e possivel reconstruir o cache; a substituicao/perda simultanea da guarda e da evidencia de geracao nao e detectavel automaticamente. Mantenha guarda autentica separada. O esquecimento e logico, nao uma garantia de apagamento forense ou de copias historicas.

### Ficha duravel de tarefa

Os comandos `memoria tarefa criar --arquivo CAMINHO ...`, `memoria tarefa ler
--arquivo CAMINHO` e `memoria tarefa efeito --arquivo CAMINHO --chave CHAVE
--descricao DESCRICAO` registram o progresso local. Criar em caminho ocupado
falha sem sobrescrever a ficha. O registro de efeito le, altera e grava sob a
mesma trava, preservando registros confirmados por outros processos.

Na API Python, atualize usando `carregar_ficha_tarefa`, modifique a ficha e
depois use `salvar_ficha_tarefa`. A gravacao compara a revisao observada com a
atual sob trava. Em caso de conflito, releia e reaplique a alteracao; nao
regrave a copia obsoleta. Uma versao de esquema desconhecida e recusada.

A troca atomica protege o arquivo contra escrita parcial; apos interrupcao,
releia a ficha antes de repetir um efeito e use a mesma chave idempotente.
Isto protege o registro local, nao torna transacionais efeitos externos nem
garante durabilidade contra falha fisica do disco. Escritores devem usar
essa versao da API/CLI para respeitar a trava; nao misture escritores antigos
ou alteracoes manuais concorrentes.

## Estrutura do repositorio

```text
engstack/
  AGENTS.md              # Contrato curto de entrada (< 60 linhas)
  README.md              # Este guia
  LICENSE                # MIT (Engstack Contributors)
  engstack.py            # CLI unificada (stdlib + Git)
  skills/<nome>/SKILL.md # skills enxutas por assunto
  templates/             # 8 templates prontos (contrato, ADR, tarefa, errata, revisao, prova, critica, decisao)
  integracoes/           # 7 guias de integracao (principios, entrada minima, Codex, Claude, OpenCode, T3 Code, testes)
  perfis/                # Guias dos 8 perfis de plataforma
  ferramentas/           # Implementacoes de seguranca, qualidade e memoria
  testes/                # Suite de testes unittest offline
```

## Ferramentas de criacao

Sem dependencia externa. Rode da raiz do Engstack:

| Comando | Para que serve |
|---|---|
| `python -m ferramentas.criacao.prosa lint texto.md` | Aponta cliche, frase longa e fechos repetidos |
| `python -m ferramentas.criacao.prosa nota critica.md` | Confere a nota dada por um critico que nao e o autor (formato: `templates/critica.md`) |
| `python -m ferramentas.criacao.tokens --css base.css --saida dist` | Mede contraste e gera CSS, JSON e QML com tema claro e escuro |
| `python -m ferramentas.criacao.valor captura.png [--notan [--substituir]]` | Diz se a imagem esta toda clara, escura ou chapada; grava `-notan.png` so com `--notan` e nao sobrescreve sem `--substituir` |

`som.py` e `plataforma.py` sao bibliotecas: `from ferramentas.criacao import som`.

## Skills disponiveis (`skills/`)

`orquestrar`, `pesquisar`, `planejar`, `construir`, `criar`, `auditar`, `revisar`, `provar`, `memoria`, `seguranca`, `otimizar-ia`, [`enxugar`](skills/enxugar/SKILL.md).

Para otimizar codigo, testes, CI ou o [fluxo da Casa](skills/enxugar/fluxo.md), a tabela de rota indica `enxugar`; para risco ou impacto detalhado, use `python engstack.py route --intencao enxugar --risco medio` ajustando o risco aos efeitos. A rota orienta o trabalho, sem coletar telemetria. Para ajustar inferencia e modelos, use `otimizar-ia`.

Para escolhas estéticas e de interação, a skill `criar` aponta para o [repertório visual](skills/criar/repertorio/README.md): referências por finalidade, catálogo técnico, exercícios e protocolo de comparação. É consulta sob demanda, não dependência obrigatória nem tema do Engstack.

Para ir direto ao guia de um assunto, use a tabela (ex.: `criar` + `tela`) ou `route --intencao criar --assunto 3d`. Ha guias de tela, texto, 3D, som, dados, desempenho, testes, arquitetura, documentacao, entrega, producao e memoria (`route --help`).

Guias modulares sob demanda (carregados apenas quando a superficie ou o risco exige):
- [skills/seguranca/prontidao.md](skills/seguranca/prontidao.md) — checklist modular por superficie (AppSec/headers/CORS/SSRF, Auth/MFA/IDOR, webhooks, rate limit, SQLi/XSS/uploads, supply chain, dados, resiliencia/circuit breaker, memoria/streams, N+1/indices, CPU vs I/O, logs assincronos, APM/Golden Signals/alertas trash, budgets cloud/DB/IA, arquitetura e LGPD).
- [skills/provar/chaos.md](skills/provar/chaos.md) — protocolo de Chaos Engineering local (vetores adversariais, `KILLED`/`SURVIVED`/`INCONCLUSIVE`, teste defense-lawyer e promocao de regressoes).

## Templates (`templates/`)

`contrato.md`, `adr.md`, `ficha-tarefa.json`, `errata.md`, `revisao.md`, `prova.json`, `critica.md`, `decisao.html`.

O modelo `decisao.html` e offline e acessivel: pergunta/decisao e status, contexto com fato verificado x premissa, opcoes manter/corrigir/substituir pelo mesmo criterio (perdas, custo e porta de mao unica), evidencia/contraprova, area `NAO_MEDIDO` e escolha do dono.

O modelo `ficha-tarefa.json` e o unico formato de ficha de tarefa; `memoria tarefa ler --arquivo templates/ficha-tarefa.json` o aceita. O modelo `errata.md` e o relato humano; o registro executavel de Errata e o JSON (`errata.json`) criado por `engstack.py errata registrar`, com o fluxo em [errata-concorrente.md](docs/provas/errata-concorrente.md).

### Utilitario opcional `proof` (experimental)

O subcomando `proof` permanece por retrocompatibilidade e fora do caminho padrao: o portao real de entrega e `check` + testes reais + revisao independente/sandbox. Na raiz do Engstack, usando o Python disponivel (em Linux sem alias, use `python3`):

```bash
python engstack.py proof inspect templates/prova.json --json
python engstack.py proof run templates/prova.json --approve TOKEN_DO_INSPECT --receipt local/prova-recibo.json --json
python engstack.py proof verify templates/prova.json --receipt local/prova-recibo.json --json
```

O marcador explícito `@python` apenas em `comando[0]` resolve o executavel do
interpretador Python atual antes da aprovacao. O `inspect` exibe o argv absoluto
resultante, incluido no token; se mudar o interpretador, inspecione novamente.
Nenhum executavel literal e substituido silenciosamente. Confira o argv e
substitua `TOKEN_DO_INSPECT` pelo token exibido por `inspect`.
O exemplo executa dois testes reais de `route`: modo rapido com JSON valido
e intencao invalida com codigo de saida 2. Se qualquer teste falhar, a prova
falha. `run` retorna `PASS` e `verify` retorna `VALID` quando a prova passa
e seu recibo permanece atual; mudancas na spec ou nos arquivos declarados
tornam a verificacao `STALE`.

Adapte `comando` (um argv, sem shell), `cwd` (relativo ao arquivo da spec),
`inputs` e `outputs` (arquivos relativos ao cwd) e `timeout_s` ao produto.
Use um comando que execute casos positivo e negativo e retorne nao zero
quando algum falhar. Nao inclua o proprio teste de ciclo de prova no argv
do exemplo. `outputs: []` indica que o comando nao gera arquivos de resultado;
o recibo e salvo separadamente. Rode `python engstack.py check --staged` para
higiene e os testes reais do produto para o comportamento funcional.

Errata: no commit `1e5203921d4b33108c12887057099b9877c019ca` o
template usava `comandos`, incompatível com o campo `comando` da CLI.
O teste `test_template_prova_fluxo_e_stale`, em `testes/test_cli.py`,
reprova quando executado contra o template defeituoso e verifica o ciclo real
de prova e a invalidação de recibo após alterar um input em copia descartavel.

## Integracao em outro projeto

Leia [integracoes/entrada-minima.md](integracoes/entrada-minima.md) para adicionar apenas um `AGENTS.md` curto e um `engstack.lock` no projeto alvo, sem poluir seu `HOME`.

Guias especificos por cliente: [Codex](integracoes/codex.md), [Claude](integracoes/claude.md), [OpenCode](integracoes/opencode.md), [T3 Code](integracoes/t3-code.md) e os [8 testes comportamentais](integracoes/testar.md).

## Licenca

Distribuido sob a licenca [MIT](LICENSE).
