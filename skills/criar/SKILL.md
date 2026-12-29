---
name: criar
description: Direcao de arte, tokens, UI real em pixels/teclado, anti-clone visual, diagramas HTML+SVG, 3D, prosa limpa e som opcional.
---

# Criar

## Quando usar

- Criacao de interfaces, paginas, dashboards, diagramas tecnicos, cenas 3D, documentacao autoral ou identidade visual.

## Quando NAO usar

- Tarefas puramente internas de backend, CLI sem UI ou correcao mecanica de bug sem impacto visual/textual.

## Fluxo

1. **Direcao de arte e tokens**: defina intencao visual antes do markup (paleta limitada, hierarquia tipografica, espacamento e estados em tokens CSS/JSON).
2. **Anti-clone visual**: nao replique layouts genericos de template padrao (cards identicos sem ritmo, gradientes roxos gratuitos, iconografia sem proposito). Adapte a estetica ao assunto e ao publico real.
3. **UI real e acessivel**:
   - Navegacao completa por **teclado e setas** (foco visivel, `Escape`, `Enter`, ordem logica de `Tab`).
   - **Contraste verificado em pixels** (nao apenas "parece legivel" no CSS).
   - Funciona em tela estreita e larga sem overflow horizontal nem sobreposicao.
4. **Diagramas HTML+SVG** (padrao `diagram-design` / `effective-html`): prefira SVG semantico embutido em HTML limpo, offline, com setas sem cruzamento desnecessario, rotulos legiveis e contraste suficiente para impressao/leitura.
5. **3D (Three.js / Blender)**: carregue assets locais, controle orcamento de triangulos/texturas, ofereca fallback quando WebGL falhar e respeite `prefers-reduced-motion`.
6. **Prosa limpa (`lint_prosa`)**: frases diretas, voz ativa, sem enchimento corporativo ou chavoes vazios; valide consistencia de termos.
7. **Som opcional**: nunca reproduza audio automaticamente; ofereca controle explicito de mudo/volume quando som fizer parte da experiencia.

### Repertório aplicado (quando a intenção é criar ou alterar direção visual)

- Use o [atlas de repertório](repertorio/README.md) por intenção, público, superfície e restrições; selecione apenas as famílias e técnicas pertinentes. Uma correção restrita não exige pesquisar ou renderizar todo o atlas.
- Antes de desenhar, escreva uma meta perceptível no uso real e uma condição que a contradiz; escolha referências de composição e interação, não uma coleção de skins. Distinga referência, implementação e prova.
- Para decisões estruturais, produza alternativas com conteúdo/tarefa equivalentes, compare em pixels reais, explicite perdas e benefícios; preserve aprovação estética do responsável. Reuse laboratórios como exercícios, não como tema padrão.
- Ferramentas de notan/distribuição tonal, contraste e similaridade são diagnósticos auxiliares; um resultado numérico não prova beleza, originalidade, acessibilidade ou adequação. Um alto percentual de branco pode ser intencional e desejável. Aplique lint de prosa e estilo segundo gênero e intenção; escolha o alcance de cada portão e não extrapole regras de texto para decoração sem função.
- Aprendizado de uso real merece registro genérico com fonte, limite e contraprova; não transforme preferências locais em estética universal nem instale dependências sem necessidade.

### Direção visual e jornada

- Se houver escolha visual significativa, compare duas ou mais composições de verdade no mesmo conteúdo, tarefa e viewport; descreva hierarquia, agrupamento, ação dominante, benefício e perda. Correção local não exige concurso de propostas. Identifique esboço, protótipo e captura real.
- Em [ciclos de melhoria](../../docs/provas/ciclo-contrato.md), separe exploração (alternativas de estrutura) de refinamento (uma hipótese verificável sobre a referência escolhida). Compare antes/depois em render, mesmos estados e tarefas, com critério material e guardrails de legibilidade e interação. Teste se ganho aparente decorre de esconder conteúdo/ações; preserve o melhor candidato, rejeite regressões e não confunda aprovação técnica com estética. A imagem inspecionada pode revelar um defeito que a métrica não cobre; amplie a contraprova em nova série declarada, sem apagar o registro anterior.
- Em `auditar_ui`, `direcoes` compara composição/ação (IDs únicos e pares declarados distintos). A identidade cromática pode ser compartilhada. `alternativas` compara **paletas**, não estruturas; não replique ali direções monocromáticas. Se ambos forem informados, são alegações independentes: uma não sobrepõe nem dispensa a outra.
- Exercite a tarefa pública e todos os controles afetados por teclado/ponteiro conforme o alvo; verifique efeito, estado, foco, retorno à origem e persistência. Em fluxos importantes, relacione controles aos estados em que são permitidos (normal, carregando, erro, transição), não apenas a uma lista agregada. Não simule sucesso chamando diretamente métodos internos (ex.: fechar diálogo sem acionar o controle de fechar). Inclua contraprova em que remover/desconectar o controle deve falhar.
- Na mudança de estado, confirme que eventos atrasados não sobrescrevem nova edição, perda de foco, seleção ou dados; aguarde efeito observável com prazo, não pausa fixa.
- Separe inventário declarado, DOM simulado, navegador real, pixels inspecionados, entrada física, uso humano e aprovação estética. O auditor compara relato e não observa interface, ações, pixels ou gosto; não transforme relato aprovado em produto aprovado.

## Prova de pronto

- UI aberta e exercitada de verdade (teclado, setas, foco e contraste em pixels), ou marcada `NAO_MEDIDO` se nao houver navegador/display.
- Diagramas, fontes e assets carregam offline sem depender de CDN.
- Prosa revisada sem jargao gratuito e som (se houver) desligado por padrao.
