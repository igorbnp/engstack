# Perfil: godot

## Quando usar
Jogos 2D/3D, simulações interativas ou aplicações gráficas em tempo real feitas com Godot.

## Pré-requisitos offline
- Binário exato do Godot (versão e patch fixados) e templates de exportação instalados localmente.
- Projeto sem dependência de rede ou loja de ativos durante o build.
- Ambiente gráfico ou renderer compatível disponível no destino (ausente = `NAO_MEDIDO`).

## Build
- Exportar explicitamente por destino (Windows, Linux, Android ou Web) com preset versionado.
- Fixar renderer alvo (Forward+, Mobile ou Compatibility; na web só existe Compatibility) e registrar o renderer **que rodou**, lido do log: sem Vulkan o motor [troca sozinho](https://docs.godotengine.org/en/stable/tutorials/rendering/renderers.html) e a aparência pode mudar. Validar inclusão de todos os `.tscn`, scripts, recursos e shaders.
- Registrar versão do engine, commit, flags de export e SHA-256 do executável/PCK gerado.

## Prova mínima

Conferência manual: sem verificador no núcleo; item não feito sai como NAO_MEDIDO.
- Executar o pacote exportado (não apenas o editor) em diretório limpo e instanciar a **cena real**.
- **Prova prática e visual obrigatória ([prova-pratica-visual.md](../docs/provas/prova-pratica-visual.md)):** abrir/renderizar a cena real com GPU (nos renderers suportados, ex.: Forward+ e Compatibility), capturar e inspecionar visualmente os estados críticos (layout padrão, compacto e alto contraste) — `--headless` sozinho não aprova entrega visual.
- Testar **input real** (teclado, mouse/toque ou controle), transições de cena, pausa/retomada e resposta a redimensionamento.
- Testar **save/load**: criar progresso sintético, salvar, fechar, reabrir o binário e confirmar restauração exata dos campos e tratamento de save corrompido/ausente.
- Conferir logs sem erros de script, nós nulos, recursos faltantes, queda severa de quadros ou vazamentos de encerramento ([prova de runtime Godot](../docs/provas/runtime-godot.md)).
- **Replay determinístico por semente (*seeded replay*)**: após mudanças de regra ou lógica, reexecutar a mesma rodada com semente fixa e inspecionar qualquer divergência de estado/saída.
- **Playtest automatizado local em 4 modos** (sem nuvem obrigatória): separar harnesses headless em `Exploração` (descobrir estados/bordas), `Teste` (varrer regressões), `Verificação` (checar invariante específica) e `Objetivo` (alcançar condição de vitória/derrota).
- **Cartão honesto de entrega**: toda rodada exclusivamente automatizada/headless sem sessão humana real deve registrar explicitamente `"Ainda não jogado por humano"`, sem confundir prova mecânica com aprovação jogável.

## Craft de jogo (ndragun92/gamedev-craft, MIT)

Pontos de partida absorvidos de [ndragun92/gamedev-craft](https://github.com/ndragun92/gamedev-craft) (MIT). Os números abaixo são valores iniciais para calibrar contra medições do jogo real; não são regra rígida para jogo de carta, tabuleiro ou turnos.

### Controles e movimento
- Mapeie entradas em ações nomeadas; consuma `pressed`/`released` uma vez por passo de regra (um toque menor que um quadro não pode sumir, e um quadro com vários passos não pode entregar a mesma pressão duas vezes). Em perda de foco ou aba oculta, solte tudo; menus têm dono explícito do evento.
- Buffer de ação/jump cerca de 0,13–0,16 s útil no relógio de regras, consumido uma vez; *coyote time* cerca de 0,1 s. Se o cooldown restante superar o buffer, recuse na hora com motivo legível. Valores ajustáveis ao feel.
- Regras em passo fixo alimentado por acumulador; limite um quadro longo a cerca de 0,05–0,1 s e descarte o atraso após aba oculta/travada. Ordem do passo: timers → ações em buffer → sonda de apoio → velocidade/tangente → pulo → gravidade → colisão/movimento → eventos de pouso; preserve eventos de um passo até o quadro desenhar.
- Desenho interpolado só na apresentação: interpole amostras anterior/atual pela fração restante do passo para personagem, plataforma e câmera na **mesma fração**; plataformas móveis atualizam antes do passageiro e somam o deslocamento uma vez; pule interpolação em respawn/teleporte. Câmera segue por eixo com fator `1 - e^(-taxa × dt)`; snapping no respawn.
- Para plataformas e rampas, sub-passo para não andar mais que ~40% do raio do corpo por passo; não deixe step-up/snap transformar rampa íngreme em escada; plataforma unidirecional só colide de cima, caindo e se a posição anterior estava acima.

### Áudio
- Uma tabela por som com papel, nível em dB, variação de pitch (~±5%), máximo de vozes simultâneas e categoria; normalize a fonte antes (ex.: loudest 400 ms). Níveis iniciais em LUFS: efeitos −16, interface −18, voz −20, música −23, ambiente −28.
- Buses separados: efeitos do mundo, música e interface. Comprima o bus de efeitos do mundo; música passa por fora desse compressor; limitador no master. Ducking por grupo com *hold*, *release* e atraso curto (~0,12 s) para ouvir a causa primeiro; **nunca corte nem faça duck de aviso essencial**. Crossfade de música com potência igual por alguns segundos e rate-limit de sons-assinatura.
- Legendas: fala palavra por palavra e nome do falante quando não estiver claro; para sons, diga o acontecimento (ex.: “O portão vai fechar”), não o nome do som, sem revelar mais do que um ouvinte perceberia. No máximo duas de cada vez, mais importante primeiro, tempo de leitura suficiente, seta quando a fonte estiver fora da tela.
- Créditos: guarde título, autoria, origem, permissão/licença, texto obrigatório e modificações de cada ativo; gere créditos no jogo e texto copiável a partir dos mesmos dados e confira o texto copiado contra o que toca. Sinalize direitos desconhecidos antes de distribuir.

### Frame pacing
- Alvo em ms = `1000 / taxa de atualização`; derive o limiar da taxa real detectada/medida, não de um número fixo (ex.: em 100 Hz, 1 período = 10 ms e meio período = 5 ms; em 90 Hz, 1 período ≈ 11,1 ms e meio período ≈ 5,6 ms). Os valores 21/34 ms são exemplo de origem, não constante universal.
- Aquecimento: descarte cerca de 1 s inicial e use a mediana dos ~3 s seguintes para a primeira chamada de qualidade. Relate mediana, p95, p99, pior intervalo, contagem de *missed deadlines* e maior sequência de falhas, com tamanho de amostra e convenção do percentil; repita a mesma rota ≥3 vezes com o mesmo estado de cache e sem outro trabalho de GPU. Um pico em 100 pode escapar do p99 nearest-rank: inspecione também a linha do tempo em volta do pior evento.
- Qualidade adaptativa reage a carga sustentada, com margem de recuperação e cooldown separados, sem oscilar ao sair de área pesada; resolução dinâmica em degraus de ~0,125 e limite para subir de volta. Prepare shaders/efeitos caros atrás do título ou em alvo descartável, a poucos quadros por vez, e mostre efeito novo com alguns quadros de atraso em vez de segurar o quadro; efeitos ambientes caem antes dos de gameplay.

### Feedback e leitura visual
- Hit-stop (single-player): pausa os passos de regras por ~0,04–0,05 s (leve), ~0,075–0,09 s (pesado) ou ~0,12 s (morte); em sobreposição, vale o maior, nunca a soma. Enquanto parado, pare de encher o acumulador e zere-o depois para nada “recuperar” em rajada; partículas/interface continuam. Em rede, mantenha as regras rodando e congele só a visão do atacante.
- Shake por `trauma²` em ruído suave com decaimento; não trema números de dano nem HUD; suspenda em menu aberto e evento fora da tela. Um núcleo brilhante por golpe, aliados com efeito reduzido quando a tela estiver cheia.
- Histerese de alarme: entre no limiar baixo `T` e só saia no limiar de recuperação `T+h`; dentro da banda mantenha o estado e toque o alarme uma vez na entrada. Escolha a banda pelos dados de dano observados (ex.: entrada 35% e saída 39% num caso real), nunca por palpite.
- Limite flashes a 2–3 por segundo; ofereça alternativa estável e sem movimento que carregue a mesma informação para `prefers-reduced-motion`, e não use flash como único canal. Teste a composição mais cheia sem cor (escala de cinza/forma) e sem som (mudo), além de fundo de baixo contraste e pausa; canais alternativos por forma, texto ou tato.

### Co-op e multiplayer (quando houver)
- Regras determinísticas em relógio fixo, aleatoriedade só por gerador com semente (nunca relógio de parede, dispositivo ou renderer); comandos+seed entram, estado+eventos saem; save é dado simples. Rode solo como sessão sem convidados e recuse par com fingerprint de build divergente.
- Autoridade do host no co-op: convidados enviam entradas a ~30 Hz repetindo as últimas, numeradas para nenhuma pressão sumir ou ser aplicada duas vezes; ao ficar silencioso, repita só estado segurado (movimento/mira) por ~0,25 s, **nunca** um press. Prediga o local e desenhe os outros ~80–330 ms atrás; competitivo exige servidor confiável.
- Rejoin/reconexão: identidade por chave de sessão, nunca por nome, porta de controle ou ID de transporte; reserve a cadeira ~120 s e pare cliente velho (ex.: aba antiga) sem salvar. Restaure snapshot com revisão e reconcele inventário, vida, missões, posição e UI local antes de habilitar entrada; rejeite comandos atrasados da conexão anterior. Se perda do host não tiver migração, ofereça saída segura explícita e diga o que sobrevive.
- Recompensa idempotente: separe **direito** de **entrega**; repetir a mesma transação/reentrega tem um único efeito. Defina elegibilidade durante ausência e nunca faça rollback da party inteira para o save de um cliente.

### Playtest e entrega
- Ferramentas de desenvolvimento ficam fora da build de release (ex.: import dinâmico atrás de flag); release ignora parâmetros de debug e marque qualquer corrida que usou ferramenta. Jump-to-state protege o save real: fotografe o estado antes/depois, a primeira ferramenta que muda estado **para de salvar** e avisa, e nunca salve o pulo. Prefira estado real (bot com semente até o checkpoint, revalidado quando o conteúdo muda; falhe em save obsoleto); resetar para padrões preserva bindings e a corrida atual.
- Relatório de playtest opt-in e copiável: sequência curta de transições de estado, resultado esperado e espaço para as palavras do testador; exclua IDs de conta, chat, credenciais, entrada bruta e caminhos pessoais; fique local salvo autorização. Reproduza o mesmo caminho a partir de início limpo e do atalho; se diferirem, falta história.
- **Nenhuma feature placeholder listada:** teste falha quando uma linha de dados (poder, vantagem ou número exibido) não tem comportamento atrás; construa ou remova em vez de esconder. Toda linha de dados/alcance tem regra e teste; todo ativo referenciado entra na build.
- **Ficha de asset** ao lado de cada ativo: fonte, licença/permissão, ferramenta, modelo ou seed, pais, quem escolheu e **SHA-256**; gere tabela de assets e créditos a partir das fichas e remova fichas só de desenvolvimento da build.
- Antes da entrega: confira interface em tela pequena, comum e grande, rode suíte tocada e completa, e faça revisão independente sobre a build empacotada (com um caso adverso e um caminho não afetado). Notas de versão falam do que o jogador pode fazer/notar e do que ainda ficou `NAO_MEDIDO`.

## Casos que reprovam
- Caixa surpresa paga em jogo que menores provavelmente acessam: a [Lei 15.211](https://www.planalto.gov.br/ccivil_03/_ato2023-2026/2025/lei/l15211.htm) proíbe. Pergunte ao dono qual é o público.
- Testar apenas no editor ou em cena de teste isolada em vez da build exportada.
- Substituição silenciosa de material, textura, fonte ou áudio ausente.
- Save gravado em caminho fixo do projeto, truncado em queda ou incapaz de ler versão anterior.
- Dependência não declarada de GPU/Vulkan quando o destino só oferece fallback de compatibilidade.

## Rollback
- Manter build exportada anterior e versão correspondente do formato de save.
- Reverter binário/PCK preservando o diretório de saves do usuário; manter backup automático antes de migrar formato de save.
