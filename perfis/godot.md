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

## Casos que reprovam
- Caixa surpresa paga em jogo que menores provavelmente acessam: a [Lei 15.211](https://www.planalto.gov.br/ccivil_03/_ato2023-2026/2025/lei/l15211.htm) proíbe. Pergunte ao dono qual é o público.
- Testar apenas no editor ou em cena de teste isolada em vez da build exportada.
- Substituição silenciosa de material, textura, fonte ou áudio ausente.
- Save gravado em caminho fixo do projeto, truncado em queda ou incapaz de ler versão anterior.
- Dependência não declarada de GPU/Vulkan quando o destino só oferece fallback de compatibilidade.

## Rollback
- Manter build exportada anterior e versão correspondente do formato de save.
- Reverter binário/PCK preservando o diretório de saves do usuário; manter backup automático antes de migrar formato de save.
