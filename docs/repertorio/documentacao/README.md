# Documentação que funciona e pesquisa que pode ser reaproveitada

**Decisão:** antes de procurar uma biblioteca, identifique o que uma pessoa precisa conseguir fazer ou decidir. Uma lista de links serve para descobrir; instrução de uso exige efeito observado; alegação para reuso exige fonte pertinente, escopo e versão. Reative uma referência por mudança relevante, não porque passou um número arbitrário de dias.

## Escolha pela tarefa

“Baixo” significa minutos de edição/leitura sem nova dependência; “médio”, preparar amostra, rodar ou comparar resultados; “alto”, recrutamento ou curadoria recorrente. São custos relativos, não benchmarks. Links e limites das fontes estão na [pesquisa](pesquisa.md).

| Situação | Instrumento e evidência útil | Custo | Não usar para… |
|---|---|---|---|
| Primeiro contato com um produto | **Diátaxis, tutorial**: uma tarefa pequena, dados fornecidos, resultado reconhecível. | Baixo–médio | Ensinar toda a arquitetura antes do primeiro resultado. |
| Pessoa já sabe o objetivo | **How-to + Google Developer Style**: pré-requisitos, verbo/objeto, ação e efeito; indicar onde e como desfazer se necessário. | Baixo | Transformar uma resposta de uma linha em ritual. |
| Consulta a API/CLI | **Referência versionada**: assinaturas públicas, valores, efeitos e exemplos de borda conferidos na distribuição. | Médio | Substituir o tutorial por um catálogo gerado. |
| Explicar uma decisão durável | **ADR curto (Nygard/MADR)**: alternativas, perda aceita, status e futura substituição; use a ADR já existente. | Baixo | Criar ADR para escolha trivial, ou reescrever decisão histórica como se nunca tivesse existido. |
| Texto e comportamento mudam juntos | **Docs-as-code**: mesmo PR da mudança, revisão por quem conhece o leitor e a interface; publique na versão certa. | Médio | Forçar equipes não técnicas a escrever em Git ou guardar dados privados junto ao código. |
| Conferir exemplo de biblioteca | **doctest**: executar trecho com dados pequenos e resultados discriminantes; saída aprovada deve mudar sob uma mutação conhecida. | Baixo–médio | Declarar aprendizagem humana; reticências podem esconder a parte importante. |
| Conferir receita de CLI ou operação | **Replay pela entrada pública**: rode a instrução de fato em amostra isolada e confira efeito, não só exit code. | Médio | Executar comandos de terceiros ou contra dados reais. |
| Árvores de guias com muitos links | **Linkcheck (ex.: Sphinx)**: achar destino morto; conferir âncora e distinguir indisponibilidade temporária de defeito confirmado. | Médio | Provar conteúdo correto, acessível, atual ou autorizado. Não instalar Sphinx só para dois links. |
| Explicar arquitetura para públicos diferentes | **C4 + equivalente textual WAI**: escolha só uma vista que responda à pergunta, rotule relações e dê alternativa textual com a mesma informação. | Médio | Desenhar quatro níveis por obrigação ou trocar texto simples por diagrama decorativo. |
| Avaliar clareza no uso | **Tarefa moderada (GOV.UK)**: cenário sem sugerir o caminho; anote conclusão sem ajuda, ajuda dada e ponto de abandono. Compare versões em tarefas equivalentes. | Alto | Declarar eficácia com replay automatizado, nota de legibilidade ou uma pessoa apenas. |
| Pesquisa de alto impacto | **Registro de busca inspirado em PRISMA-S**: pergunta, consultas, plataformas, data e limites, exclusões relevantes e rastreamento de citações. | Médio–alto | Chamar busca exploratória de revisão sistemática; contar URLs como critério de verdade. |
| Atribuir resultados a fontes | **Ficha de alegação inspirada em W3C PROV**: fato atômico, localizador, autoria/origem, versão/escopo, observação contra hipótese e o que levaria à revisão. | Baixo–médio | Implantar grafo/RDF para guardar uma nota ou confundir proveniência com veracidade. |
| Reutilizar código/artefato citado | **Permalink de commit/DOI de versão (GitHub/Zenodo)**: preserve localizador preciso, versão efetivamente usada, permissão/licença e exceções. | Baixo | Referir-se a `main`, a um DOI de conceito ou a uma data isolada como prova de bytes reproduzíveis. |
| Saber se uma referência científica mudou | **Crossmark + página do autor/editor**: ver correções/retiradas quando disponíveis; revisar a alegação afetada. | Baixo | Concluir, pela ausência de aviso ou selo, que o artigo está correto ou atualizado. |
| Descobrir novidade | **Radar social + busca reversa**: GitHub/X → autor → código/teste/release → comparação local quando muda decisão. Desduplicar repostagens e forks de uma mesma origem. | Baixo–médio | Adotar por curtidas, estrelas, trechos sem contexto ou citação de citação. |
| Transferir trabalho a outra pessoa/máquina | **Handoff frio**: versão/escopo, última prova repetível, o que NÃO está provado, próxima ação segura, conflito/sucessor. Um leitor novo retoma sem ouvir a explicação original. | Médio | Copiar conversas integrais, guardar segredos ou tratar decisão antiga como autorização atual. |

### Exemplo de ficha preenchida

- **Pergunta:** “esta conexão SQLite recusa gravar um registro filho sem pai?”
- **Fonte e trecho:** [SQLite, §2](https://sqlite.org/foreignkeys.html#fk_enable); a configuração é da conexão.
- **Evidência do alvo:** na saída JSON de `python -B provar.py` (pasta `experimentos`), confira em `fontes` os campos `escopo` e `rejeita_orfao`. O mesmo INSERT foi aceito com a opção desligada e recusado com ela ligada.
- **Decisão:** confirme a configuração real ou teste a operação no ambiente isolado. Não responda “sim” sem conhecer a conexão. A conclusão sobre a outra configuração fica preservada, não apagada.
- **Invalidadores:** conexão ou configuração diferente, versão/build não exercitado, migração para outro mecanismo. Nenhum caso aqui mede todos os bancos SQLite ou a compreensão de um leitor.

### Adoção proporcional

1. Correção ortográfica, consulta local ou resposta reversível: revise direto. Não exija quatro fontes nem um laboratório.
2. Instrução pública que muda: guarde o menor exemplo que mede o resultado do leitor. Mantenha o comando/artefato junto da mudança para o próximo colaborador.
3. Pesquisa estrutural ou controversa: use a régua existente de quatro canais; confirme que o trecho sustenta **esta** alegação nesta versão. Quando dois resultados legítimos divergem, preserve o conflito e investigue escopo, em vez de contar votos.
4. Regra de fronteira: EngStack guarda o método, o catálogo e as contraprovas portáteis. RunStack pode oferecer o executável opcional quando houver projeto consumidor; manifesto, versão exata, licença e lock são responsabilidade desse projeto. Esta proposta não instala ferramenta, não replica bibliotecas nem introduz dependência comum.

**Uso junto às skills existentes:** `pesquisar` aponta para este guia; para documentação de usuário, combine-o com `criar` e a prova de efeito de `provar` quando pertinente. Não é nova skill obrigatória. A habilidade de comunicar precisa ser verificada no leitor; o catálogo só orienta.
