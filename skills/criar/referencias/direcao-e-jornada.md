# Direção visual e prova de uso

Quando a forma muda o que alguém entende ou consegue fazer, teste **a decisão**, não um número genérico de beleza. Para uma correção local basta repetir a jornada afetada. Para uma mudança grande, escolha primeiro uma tarefa, o público, a situação real e o resultado que será visível. Exemplo: “voltar de editar uma tarefa sem perder o filtro, o rascunho salvo ou o lugar na fila”.

## Alternativas sem trocar apenas a tinta

1. Faça pelo menos duas propostas quando há escolha visual significativa; para simples bug não invente um concurso. Mostre **o mesmo conteúdo e a mesma tarefa** em cada uma, no mesmo tamanho. Comece com desenho barato, até monocromático. Identifique claramente desenho conceitual, protótipo interativo e captura da versão implementada.
2. Diga **o que muda de verdade**: o que domina a primeira tela, como a informação se agrupa, onde e como se age, o que some. Qual benefício compra qual perda? Uma tipografia, ícone ou cor pode ser essencial à identidade; não basta para chamar o mesmo fluxo de outra composição. Modos claro/escuro são temas, não direções.
3. Exemplo de planner, com a mesma tarefa de 25 minutos: **Caderno** ordena próximas tarefas numa fila; editar abre uma folha e cancelar retorna à linha. Favorece leitura sequencial. **Quadro** separa tarefas por situação e edita ao lado: favorece comparar carga e atrasa a escolha em tela estreita. **Sessão** (hipótese) abre numa única tarefa e revela a fila por demanda: bom para começar agora, ruim para reorganizar a semana. Não são três fileiras de cards recoloridas.
4. Primeiro olhar sem a justificativa do autor: dê a tarefa e os mesmos dados, registre primeira tentativa, hesitação, erro, retorno e o que não foi percebido. Só depois explique as hipóteses. Se uma pessoa experimentar as duas, alterne a ordem quando viável. Não invente usuários; um agente independente é revisão, não pesquisa com público. A decisão estética pertence ao responsável: pendente, provisória ou aprovada **para qual versão**. Uma rodada pode rejeitar todas.

[Experimente as três estruturas com os mesmos dados e paleta](tres-direcoes.html): procure a tarefa de 25 minutos, leia o primeiro passo e volte. A montagem deliberadamente não implementa o produto inteiro.

## Da tela à jornada

Reutilize o inventário e a receita de superfícies do projeto, se existirem. Distingua controle declarado, acionado e **efeito observado**; não copie o inventário manualmente para os três campos. Em cada família de controles, inclua estados que mudam seu destino (ex.: Concluir/Reabrir). Um fluxo de risco alto ou pequeno conjunto de botões merece acionamento individual; se o inventário não foi coberto, declare precisamente o que falta. Teste o **botão Salvar**, não apenas a função que deveria receber o submit.

| Situação da tarefa | Evidência a colher |
|---|---|
| Vazio inicial × zero resultados | Próxima ação clara sem inventar conteúdo; sem resultados, há saída que preserva os dados, foco e filtros previstos. |
| Editar, falhar, corrigir, salvar | Ação real do controle; erro compreensível no campo certo; correção remove erro antigo; sucesso só depois da gravação. Reabrir/recarregar confirma o resultado persistido. Falha de gravação nunca vira “salvo”. |
| Cancelar, voltar, origem removida | Rascunho não confirmado não modifica dados. Voltar ao mesmo contexto restaura item e posição relevantes ou destino lógico se a origem desapareceu; não restaure foco cego após mudança de contexto. |
| Teclado, ponteiro e modal | Tab/Shift+Tab, Enter, Escape, foco visível e não encoberto, sem atingir controles por trás da modal; clicar não prova teclado. Sem mouse virtual se a plataforma não o pede. |
| Estreito, largo, conteúdo realista | Abra os **pixels reais** com texto longo e ação em andamento, não só a tela vazia. Tente a largura-alvo em CSS px; 320 é referência do reflow web para fluxo vertical, com exceções para conteúdo inerentemente bidimensional. Inspecione quebra, recorte, sobreposição e legibilidade. Se promete leitor de tela ou dispositivo, exercite-o ou marque o limite. |

Em cada registro: build/revisão, estado inicial, entrada/modalidade, efeito esperado e observado, screenshot/recibo e limite. Se afirma contraste, cores CSS **declaradas** não são pixels finais em transparência, estados ou imagem de fundo. Mostre também um caso onde o teste falha quando o efeito se perde. Não conclua acessibilidade global só com uma lista de checks, nem beleza com acessibilidade.

**O auditor ajuda sem decidir:** `auditar_ui` verifica relato; `escopo` diz o que ele não observa. `alternativas` compara **paletas**; use `direcoes` opcionalmente para registrar pares `{id, composicao, acao_principal}`. Estruturas iguais e ações iguais repetidas são recusadas, mesmo mudando a cor. Redações diferentes podem descrever a mesma interface: quem decide isso precisa olhar as opções. Não use a distância entre cores para penalizar duas composições na mesma identidade visual.

Evidência crescente não é intercambiável: fonte/DOM simulado → browser real com eventos programáticos → entrada nativa com hit test/foco → pessoa/desempenho observado. Uma captura informa aparência de **um estado**; não atesta que o caminho até ele funciona. Guarde a aprovação estética à parte. [Pesquisa e contraprova](pesquisa-direcao-e-jornada.md).

**Eventos atrasados:** ao fechar uma edição e abrir outra, uma notificação da primeira não pode limpar o identificador, rascunho ou foco da segunda. Capture a origem da ação e teste fechamentos/reaberturas compatíveis com o cliente. Uma sequência programática no mesmo turno de JS pode revelar perda de integridade; descreva-a como tal, não como gesto humano comprovado. Na verificação, espere o evento/efeito pertinente com prazo, não uma pausa fixa. Registre também a persistência (editar 1 de 3 não pode criar uma quarta).
