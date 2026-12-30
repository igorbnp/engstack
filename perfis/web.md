# Perfil: web

## Quando usar
Aplicações web estáticas, SPAs, painéis locais e experiências interativas em navegador (2D ou 3D).

## Pré-requisitos offline
- Runtime e bundler fixados localmente com lockfile verificado (zero download em tempo de build/execução).
- Fontes, ícones, scripts e ativos embarcados localmente (zero CDN em produção).
- Navegador headless ou Playwright configurado via `PATH` ou variável explícita (ausente = `NAO_MEDIDO`).

## Build
- Gerar bundle determinístico em diretório de saída limpo (`dist/`).
- Exportar e validar tokens de cor com `tokens.py` (contraste WCAG `>= 4,5:1` texto, `>= 3:1` foco/borda).
- Registrar SHA-256 do bundle e manifesto de ativos locais (origem e licença).

## Prova mínima
- Servir `dist/` localmente sem rede externa e abrir em perfil limpo (`100%` e `150%`), inspecionando visualmente a página renderizada e suas interações reais ([prova-pratica-visual.md](../docs/provas/prova-pratica-visual.md)).
- Exercitar ação principal, estados vazio/carregando/erro/recuperação e ausência de erros no console.
- **Navegação por setas e foco (teclado):** percorrer listas, grades, menus e abas com `ArrowUp`/`ArrowDown`/`ArrowLeft`/`ArrowRight` (roving tabindex), confirmar com `Enter`/`Space`, fechar modais com `Escape` e comprovar retorno do foco ao gatilho original sem armadilha de foco.
- **Segurança de fronteira web ([prontidao.md](../skills/seguranca/prontidao.md)):** confirmar ausência de segredos/tokens de backend no bundle `dist/`, variáveis públicas ou sourcemaps; validar CSP/security headers/CORS, proteção anti-XSS em entradas renderizadas e validação de uploads (tamanho e tipo no cliente e no servidor).
- Confirmar ausência de requisições a domínios externos e integridade visual em desktop e viewport estreita.

## Seção dedicada: `web-3d` (Three.js)
- **Three.js vs Godot:** escolha Three.js para visualização integrada à DOM, configuradores, mapas e cenas leves embarcadas no navegador; escolha Godot para jogos completos, física densa, áudio posicional complexo, shaders pesados ou export nativo multiplataforma.
- **Zero CDN e ativos locais:** Three.js, decoders (DRACO/KTX2 se usados), texturas, HDRIs e modelos glTF devem estar no bundle local com hash registrado. Sem fallback silencioso para material ausente.
- **FPS e VRAM:** fixe orçamento antes de medir (ex.: `>= 30 FPS` no pior intervalo, sem vazamento de geometria/textura/render target ao desmontar e recriar a cena). Descarte recursos explícitos (`dispose()`).
- **Prova visual sem tela preta:** capture quadro renderizado real e valide distribuição tonal (evite tela 100% preta/chapada por falha de WebGL, câmera ou luz). Teste seleção (raycast) no centro e nas bordas após redimensionar, e ofereça mensagem/estado utilizável quando WebGL não estiver disponível.

## Casos que reprovam
- Qualquer referência a CDN, fonte remota ou script externo não autorizado.
- Foco oculto, `outline: none` sem substituto ou navegação por setas/Escape quebrada.
- Tela preta/branca em `web-3d`, exceção WebGL não tratada ou VRAM crescendo após ciclos de mount/unmount.
- Erro de JavaScript não tratado, recurso 404 ou contraste abaixo do limite.

## Rollback
- Manter pacote `dist/` anterior versionado com manifesto e SHA-256.
- Reverter publicação apontando o servidor/artefato para o diretório anterior validado e limpar service worker/cache se existir.
