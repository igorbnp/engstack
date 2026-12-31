# Comparar direções e exercitar a jornada

Leia quando houver escolha visual importante, mais de uma proposta ou uso de `auditar_ui`. Correção local não precisa disto.

## Repertório

- Use o [atlas de repertório](repertorio/README.md) por intenção, público, superfície e restrições; selecione apenas as famílias e técnicas pertinentes. Uma correção restrita não exige pesquisar ou renderizar todo o atlas.
- Antes de desenhar, escreva uma meta perceptível no uso real e uma condição que a contradiz; escolha referências de composição e interação, não uma coleção de skins. Distinga referência, implementação e prova.
- Para decisões estruturais, produza alternativas com conteúdo/tarefa equivalentes, compare capturas da mesma tela, explicite perdas e benefícios; preserve aprovação estética do responsável.
- Ferramentas de distribuição tonal (`valor.py`) e de contraste dos pares declarados (`ui_audit`) são diagnósticos auxiliares; um resultado numérico não prova beleza, originalidade, acessibilidade ou adequação. Um alto percentual de branco pode ser intencional e desejável. Aplique lint de prosa e estilo segundo gênero e intenção; escolha o alcance de cada portão e não extrapole regras de texto para decoração sem função.
- Aprendizado de uso real merece registro genérico com fonte, limite e contraprova; não transforme preferências locais em estética universal nem instale dependências sem necessidade.

## Direção e jornada

- Se houver escolha visual significativa, compare duas ou mais composições de verdade no mesmo conteúdo, tarefa e viewport; descreva hierarquia, agrupamento, ação dominante, benefício e perda. Correção local não exige concurso de propostas. Identifique esboço, protótipo e captura real.
- Em [ciclos de melhoria](../../docs/provas/ciclo-contrato.md), separe exploração (alternativas de estrutura) de refinamento (uma hipótese verificável sobre a referência escolhida). Compare antes/depois em render, mesmos estados e tarefas, com critério material e guardrails de legibilidade e interação. Teste se ganho aparente decorre de esconder conteúdo/ações; preserve o melhor candidato, rejeite regressões e não confunda aprovação técnica com estética. A imagem inspecionada pode revelar um defeito que a métrica não cobre; amplie a contraprova em nova série declarada, sem apagar o registro anterior.
- Chame `auditar_ui(relato)` de `ferramentas/qualidade/ui_audit.py` com pelo menos `not_proven` (o que não foi observado), `viewports` (nome, controles declarados e acionados, estados) e `pares_contraste` (`id`, `fg`, `bg` em hexadecimal). Contraste medido nos pixels da captura é `NAO_MEDIDO`: o núcleo não tem medidor para isso.
- Em `auditar_ui`, `direcoes` compara composição/ação (IDs únicos e pares declarados distintos). A identidade cromática pode ser compartilhada. `alternativas` compara **paletas**, não estruturas; não replique ali direções monocromáticas. Se ambos forem informados, são alegações independentes: uma não sobrepõe nem dispensa a outra.
- Exercite a tarefa pública e todos os controles afetados por teclado/ponteiro conforme o alvo; verifique efeito, estado, foco, retorno à origem e persistência. Em fluxos importantes, relacione controles aos estados em que são permitidos (normal, carregando, erro, transição), não apenas a uma lista agregada. Não simule sucesso chamando diretamente métodos internos (ex.: fechar diálogo sem acionar o controle de fechar). Inclua contraprova em que remover/desconectar o controle deve falhar.
- Na mudança de estado, confirme que eventos atrasados não sobrescrevem nova edição, perda de foco, seleção ou dados; aguarde efeito observável com prazo, não pausa fixa.
- Separe inventário declarado, DOM simulado, navegador real, pixels inspecionados, entrada física, uso humano e aprovação estética. O auditor compara relato e não observa interface, ações, pixels ou gosto; não transforme relato aprovado em produto aprovado.
