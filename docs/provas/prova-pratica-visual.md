# Prova prática e visual para telas, interfaces e jogos

Testes unitários, checagens estáticas e execuções `--headless` validam lógica, contratos e persistência, mas **não comprovam o que o usuário realmente vê nem como o produto responde na prática**. Em qualquer tarefa que altere telas, layouts, componentes de UI, cenas 2D/3D, shaders, jogos, apps desktop, web ou mobile, a entrega só está pronta após **abrir e testar o artefato de verdade**.

## Regra obrigatória

1. **Abrir na prática:** execute a aplicação, página ou cena real (preferencialmente o build/pacote alvo ou a cena principal montada com renderer real, não apenas um stub ou teste `--headless`).
2. **Inspecionar visualmente o que foi renderizado:** capture e examine a tela real nos estados críticos da mudança — no mínimo:
   - viewport padrão (ex.: desktop `1280×720`) e viewport estreita/compacta quando suportada (ex.: `320×500` ou mobile);
   - modos visuais suportados (ex.: tema claro/escuro, alto contraste, texto ampliado: `200%` e largura de `320 px` na web; `150%` e `200%` da escala do sistema no desktop);
   - todos os renderers anunciados (ex.: Forward+ e Compatibility no Godot; WebGL e fallback na web).
3. **Exercitar interação real:** clique, navegue por teclado/foco (`Tab`, setas, `Enter`, `Esc`), teste mouse/toque ou controle conforme prometido, verifique pausa, modais, redimensionamento e feedback visual imediato.
4. **Procurar defeitos visíveis:** tela preta/chapada, estouro de luz/exposição entre renderers, texto cortado ou sobreposto, contraste insuficiente, foco invisível, elemento fora da viewport ou animação travando entrada.
5. **Honestidade operacional (`PASSOU` / `FALHOU` / `NAO_MEDIDO`):**
   - Se o ambiente não possuir GPU, display, emulador ou dispositivo físico para renderizar e abrir a interface, registre explicitamente `NAO_MEDIDO` para a camada visual/interativa — **nunca** promova teste `--headless` ou revisão só de código a `PASSOU` visual.
   - Salve capturas temporárias fora do repositório versionado (ou remova-as após a inspeção, salvo quando o projeto versionar goldens explícitos).

## Oráculo mínimo de sanidade de captura

Antes mesmo da inspeção humana/visual, qualquer pipeline de captura PNG deve falhar fechado quando:
- o arquivo de captura não existir ou estiver vazio;
- a assinatura PNG (`\x89PNG\r\n\x1a\n`), dimensões (`IHDR`) ou chunks `IDAT` forem inválidos;
- o quadro renderizado for **100% monocromático/chapado** (ex.: tela totalmente preta ou branca por erro de câmera, shader, WebGL ou viewport 0×0).

## Reprodução em bancada

```sh
python -B testes/test_prova_visual_pratica.py -v
```
