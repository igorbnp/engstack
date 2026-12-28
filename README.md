# Engstack

Kit leve, independente e offline de engenharia assistida por IA. Funciona em Windows e Linux com **Python 3.11+ (biblioteca padrao)** e **Git**, sem instalacao global no `HOME` e sem dependencias de nuvem.

## Comeco rapido

Clone o repositorio e rode o diagnostico:

```bash
git clone <url-do-repositorio> engstack
cd engstack
python engstack.py doctor
```

Para rotear uma tarefa antes de agir:

```bash
python engstack.py route --intencao construir --risco medio --perfil cli
python engstack.py route --intencao construir --risco baixo --modo rapido
python engstack.py route --intencao construir --risco baixo --modo rapido --impacto dados-duraveis
python engstack.py route --intencao pesquisar --risco alto --modo livre
```

## Os 3 modos (o metodo e opcional)

| Modo | Quando usar | Efeito |
| --- | --- | --- |
| **Casa** (`--modo casa`, padrao) | Trabalho normal ou importante | Ativa roteamento, skills aplicaveis, memoria e provas minimas. |
| **Rapido** (`--modo rapido`) | Baixo risco e reversivel | Menos skills e registros; mantem provas da intencao e verdade operacional. Risco medio/alto recomenda Casa. |
| **Livre** (`--modo livre` / *"nao use a casa"*) | Quando quiser agir sem o metodo | Desativa metodo, memoria e orquestracao **naquela tarefa**, preservando restricoes fisicas e regras do servidor Git. |

`--impacto` e repetivel: `incerteza` eleva ao menos a medio; `dados-duraveis`, `contrato-publico`, `permissoes`, `efeito-externo` e `irreversivel` elevam a alto. Declare apenas efeitos reais/materialmente relevantes. `modo` e `risco` no JSON sao efetivos; `modo_solicitado`, `risco_informado` e `escalonamentos` aparecem quando ha efeitos ou escalonamento, explicando a recomendacao. Livre permanece explicito e separado. A rota nao le o codigo nem concede autorizacao. [Criterios e evidencia](docs/pesquisas/2026-12-28-criterio-proporcional.md).

## Subcomandos da CLI (`engstack.py`)

| Comando | O que faz |
| --- | --- |
| `python engstack.py doctor [--json]` | Verifica Python, Git, SQLite + FTS5 e ferramentas opcionais (`node`, `godot`, `playwright`). |
| `python engstack.py route --intencao <...> [--risco ...] [--perfil ...] [--modo ...] [--impacto ...]` | Devolve nivel de pesquisa (`0`, `1` ou `2`), skills, perfil e provas minimas em texto ou JSON. |
| `python engstack.py check [--repo .] [--staged] [--pii-config PATH]` | Verificacoes rapidas de seguranca, segredos e higiene de repositorio. |
| `python engstack.py audit-skill <pasta>` | Audita uma skill externa antes de adota-la (alias: `audit`). |
| `python engstack.py proof <inspect\|run\|verify> ...` | Executa, inspeciona e verifica provas funcionais e contraprovas. |
| `python engstack.py memoria <operacao> ...` | Gerencia os 4 espacos de memoria (`propor`, `aprovar`, `buscar`, `contexto`, `substituir`, `expirar`, `retirar`, `esquecer`, `reindexar`, `verificar`). |
| `python engstack.py publicar --repo . --destino PATH --allowlist PATH` | Exporta uma arvore limpa orientada por allowlist, sem force-push. |

## Os 8 perfis (`perfis/`)

1. `web` — interfaces web, acessibilidade, teclado e renderizacao local sem CDN obrigatorio.
2. `android` — aplicativos moveis, permissoes, ciclo de vida e build reproduzivel.
3. `godot` — jogos e cenas Godot, testes de cena/input e assets locais.
4. `desktop-win` — aplicativos desktop Windows, caminhos, empacotamento e encoding.
5. `desktop-linux` — aplicativos desktop Linux, permissoes, empacotamento e XDG.
6. `cli` — ferramentas de linha de comando, contratos de saida, codigos de retorno e UX.
7. `biblioteca` — APIs publicas, compatibilidade, versionamento e testes isolados.
8. `servico` — APIs/servicos locais ou remotos, saude funcional real, migracoes e rollback.

## Os 4 espacos de memoria

A memoria informa e **nunca autoriza**. Fica separada fisicamente em 4 espacos:

1. **Identidade / Preferencias** — estilo de comunicacao e convencoes estaveis do usuario ou time.
2. **Conhecimento de Projeto** — arquitetura, decisoes (ADRs) e invariantes do repositorio.
3. **Episodios / Tarefas** — contexto temporario, fichas de tarefa e historico recente de execucao.
4. **Privado / Quarentena** — registros sensiveis ou retirados com tombstone; nunca entram em exportacoes publicas nem no contexto automatico.

Orcamento padrao de contexto: cerca de 5 fichas (~1000 tokens) por tarefa.

## Estrutura do repositorio

```text
engstack/
  AGENTS.md              # Contrato curto de entrada (< 60 linhas)
  README.md              # Este guia
  LICENSE                # MIT (Engstack Contributors)
  engstack.py            # CLI unificada (stdlib + Git)
  skills/<nome>/SKILL.md # 10 skills enxutas por assunto
  templates/             # 6 templates prontos (contrato, ADR, tarefa, errata, revisao, prova)
  integracoes/           # 6 guias de integracao (principios, entrada minima, Codex, Claude, OpenCode, testes)
  perfis/                # Guias dos 8 perfis de plataforma
  ferramentas/           # Implementacoes de seguranca, qualidade e memoria
  testes/                # Suite de testes unittest offline
```

## Skills disponiveis (`skills/`)

`orquestrar`, `pesquisar`, `planejar`, `construir`, `criar`, `revisar`, `provar`, `memoria`, `seguranca`, `otimizar-ia`.

## Templates (`templates/`)

`contrato.md`, `adr.md`, `ficha-tarefa.yaml`, `errata.md`, `revisao.md`, `prova.json`.

## Integracao em outro projeto

Leia [integracoes/entrada-minima.md](integracoes/entrada-minima.md) para adicionar apenas um `AGENTS.md` curto e um `engstack.lock` no projeto alvo, sem poluir seu `HOME`.

Guias especificos por cliente: [Codex](integracoes/codex.md), [Claude](integracoes/claude.md), [OpenCode](integracoes/opencode.md) e os [8 testes comportamentais](integracoes/testar.md).

## Licenca

Distribuido sob a licenca [MIT](LICENSE).
