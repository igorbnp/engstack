# Perfil: web

## Quando usar
Aplicações web estáticas, SPAs, painéis locais e experiências interativas em navegador (2D ou 3D).

## Pré-requisitos offline
- Runtime e bundler fixados localmente com lockfile verificado (zero download em tempo de build/execução).
- Fontes, ícones, scripts e ativos embarcados localmente (o essencial funciona sem servidor de terceiros; produto anunciado como offline: zero requisição externa).
- Navegador headless ou Playwright configurado via `PATH` ou variável explícita (ausente = `NAO_MEDIDO`).

## Build
- Gerar bundle determinístico em diretório de saída limpo (`dist/`).
- Exportar e validar tokens de cor com `tokens.py` (contraste WCAG `>= 4,5:1` texto, `>= 3:1` texto grande, `>= 3:1` foco/borda).
- Registrar SHA-256 do bundle e manifesto de ativos locais (origem e licença).

## Prova mínima
- Servir `dist/` localmente sem rede externa e abrir em perfil limpo (`100%`, `200%` e largura de `320 px`, conforme a [WCAG 2.2](https://www.w3.org/WAI/WCAG22/Understanding/reflow.html); mapa e tabela podem rolar nos dois sentidos), inspecionando visualmente a página renderizada e suas interações reais ([prova-pratica-visual.md](../docs/provas/prova-pratica-visual.md)).
- Exercitar ação principal, estados vazio/carregando/erro/recuperação e ausência de erros no console.
- **Teclado e foco:** `Tab` entre controles; setas (`ArrowUp`, `ArrowDown`, `ArrowLeft`, `ArrowRight`, com roving tabindex) só dentro de [controles compostos](https://www.w3.org/WAI/ARIA/apg/practices/keyboard-interface/), como abas, menus, grades e grupos de opção. Lista comum de links usa `Tab`. Confirmar com `Enter`/`Space`, fechar modais com `Escape` e comprovar retorno do foco ao gatilho original sem armadilha de foco.
- **Segurança de fronteira web ([prontidao.md](../skills/seguranca/prontidao.md)):** confirmar ausência de segredos/tokens de backend no bundle `dist/`, variáveis públicas ou sourcemaps; validar CSP/security headers/CORS, proteção anti-XSS em entradas renderizadas e validação de uploads (tamanho e tipo no cliente e no servidor).
- Confirmar ausência de requisição externa **não declarada** (pagamento, mapa ou API próprios entram na lista, com o que acontece se falharem) e integridade visual em desktop e viewport estreita.

## Seção dedicada: `web-3d` (Three.js)
- **Three.js vs Godot:** escolha Three.js para visualização integrada à DOM, configuradores, mapas e cenas leves embarcadas no navegador; escolha Godot para jogos completos, física densa, áudio posicional complexo, shaders pesados ou export nativo multiplataforma.
- **Zero CDN e ativos locais:** Three.js, decoders (DRACO/KTX2 se usados), texturas, HDRIs e modelos glTF devem estar no bundle local com hash registrado. Sem fallback silencioso para material ausente.
- **FPS e VRAM:** fixe orçamento antes de medir (ex.: `>= 30 FPS` no pior intervalo, sem vazamento de geometria/textura/render target ao desmontar e recriar a cena). Descarte recursos explícitos (`dispose()`).
- **Prova visual sem tela preta:** capture quadro renderizado real e valide distribuição tonal (evite tela 100% preta/chapada por falha de WebGL, câmera ou luz). Teste seleção (raycast) no centro e nas bordas após redimensionar, e ofereça mensagem/estado utilizável quando WebGL não estiver disponível.

## Casos que reprovam
- Requisição, fonte remota ou script externo não declarado, ou função essencial que para sem ele.
- Foco oculto, `outline: none` sem substituto controle composto sem setas ou `Escape` quebrado.
- Tela preta/branca em `web-3d`, exceção WebGL não tratada ou VRAM crescendo após ciclos de mount/unmount.
- Erro de JavaScript não tratado, recurso 404 ou contraste abaixo do limite.

## Rollback
- Manter pacote `dist/` anterior versionado com manifesto e SHA-256.
- Reverter publicação apontando o servidor/artefato para o diretório anterior validado e limpar service worker/cache se existir.
