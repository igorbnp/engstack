# Qualificação inicial — seis ensaios reais isolados

Contrato e escala ordinal congelados antes dos projetos (ver [método](../qualificacao.md)).
Base do método: `1e5203921d4b33108c12887057099b9877c019ca`. A integração descartável
dos sete primeiros PRs tinha 114/114 testes e foi reconstituída a partir de bundle
Git; não é main nem release. As fontes dos microprodutos sintéticos são artefatos
separados, não dependências desta biblioteca. Sem os bundles, não alegar
reexecução desses ensaios; esta nota preserva resultados e limitações, não os
substitui por uma promessa de certificação.

| Projeto (recorte, ambiente) | Observação independente | Nota do recorte |
| --- | --- | --- |
| A — catálogo CLI, biblioteca; Python/SQLite Linux | importação UTF-8, consulta read-only, atualização, exportação; 1.000 registros e saídas idênticas; lote inválido sem mutação | 4/4 |
| B — diário HTTP em loopback, Python/SQLite Linux | jornada 15 etapas, 17 negativos, 48 chamadas/32 efeitos/16 retries, restart frio, health/ready; requisições simultâneas com mesmo identificador e conteúdo distinto deram um efeito e conflito | 4/4 |
| C — planner web offline | 9 testes do núcleo/DOM simulado, revisor adicionou 2; erro de atributo aria-invalid demonstrado (10/11), correção fria 11/11; **navegador/pixels/teclas reais não medidos** | 2/4 (núcleo; interface real NAO_MEDIDO) |
| D — jogo Godot original | 135 verificações headless, 3 mapas concluídos por jogador automatizado, entradas sintéticas, saves/restore; contraprovas e negativo independente; renderer/dispositivo físico não medido | 3/4 funcional |
| E — leitor desktop Linux | 5 testes e jornada em subprocessos; revisor encontrou estado Unicode malformado com erro descontrolado, correção 6/6 e 3 negativos independentes + Unicode válido; GUI não abriu no ambiente sem display | 2/4 motor; GUI NAO_MEDIDO |
| F — continuidade Git, snapshot descartável dos 7 PRs | clone frio, recuperação da decisão e teste executável sem chat; 17/17 testes do ciclo e sequência de 6 rodadas; base não possui ciclo; 78/78 arquivos e modos conferidos | 3/4 |

Pins de fonte de A/B/C/D/E respectivamente `905cf34b`, `51167a67`, `43029f21`
(correção após `2ce87126`), `3b554799`, `5a035c5c` (correção após `3af6f7ec`);
F integração `bd2c5c71`. Resultados pertinentes ao pin e ambiente, sem
aprovação estética ou release multiplataforma.

## Capacidade demonstrada e lacunas

| Skill | Observação/estado no ensaio | Limite |
| --- | --- | --- |
| pesquisar | fontes primárias, métodos, aplicação em decisões; F recuperou decisão do Git | avaliação causal/saturação da pesquisa NAO_MEDIDO |
| planejar | contrato A–F congelado, negativos e critérios de extensão | qualidade de arquitetura de sistemas grandes NAO_MEDIDO |
| construir | A/B 4, D 3 funcional, C/E 2 no produto | composição de perfis e destinos ausentes não certificados |
| criar | opções estruturais em C/D e lógica de uso; C/E sem renderer | estética/UX visual NAO_MEDIDO |
| revisar | negativos novos em C/E/D e reexecução independente A–F | não certifica todos bugs ou ausência de erro |
| provar | provas CLI e stale; contraprova antiga encontrou aprovação falsa de saída preexistente | integridade do recibo não é semântica; controlo crítico de frescor na base FALHOU |
| memoria | F demonstrou handoff Git, não conteúdo de memória privada | eficácia da memória local ao longo do tempo NAO_MEDIDO |
| seguranca | staged, fixtures e isolamento; não houve acesso a dados reais | inventário, plataforma, revisão de release e cobertura de controles restantes NAO_MEDIDO |
| orquestrar | autoria paralela em fatias, revisão independente e integração separada | custo/latência comparados com execução única NAO_MEDIDO |
| otimizar-ia | método de comparação previsto | ganho causal, tokens/VRAM e modelo alternativo NAO_MEDIDO |

Perfis: CLI/biblioteca A; serviço local B; web C; Godot D; desktop-linux E.
Android, desktop-win e hardware físico NAO_MEDIDO. Não calcular média desses
resultados. A nota do projeto não mede isoladamente contribuição de uma skill.
A próxima rodada deve usar tarefas desconhecidas em comparação pareada, com
origens ocultas do avaliador, e fechar ambientes de UI/portabilidade. Um projeto
com teste verde pode ter critérios obrigatórios não demonstrados.
