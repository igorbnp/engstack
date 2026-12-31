# Competição — arquitetura e alternativas sob a mesma régua

Use quando houver duas ou mais abordagens plausíveis para uma decisão estrutural. Não force alternativas apenas de aparência/nome ou um vencedor por preferência.

## Contrato e execução

1. Defina a mesma necessidade, invariantes e efeitos proibidos, contexto autorizado, interfaces, carga, prazo/recursos, critérios eliminatórios e critérios graduais com pesos e tolerância prévia. Fixe referência quando existir. Se as alternativas dependerem de premissas diferentes, exponha isso antes da avaliação.
2. Delegue alternativas independentes. Cada autor produz raciocínio, desenho/implementação isolada quando necessário ao efeito, trade-offs e como refutar sua opção. Registre por que as alternativas são estruturalmente diferentes; convergência em um princípio é achado válido, não fabrique distinção. Congele versões e preserve autoria.
3. Árbitro independente recebe contrato e candidatas identificadas de forma neutra sempre que viável. Execute o mesmo observador e casos comuns; reserve holdouts que os autores não viram. O árbitro acusa, e cada autor pode defender sua alternativa com evidência; resposta pode abrir uma rodada nova apenas dentro do orçamento.
   - Inclua a alternativa simples (sem índice, cache ou dependência adicional) como referência quando plausível. Antes de medir, estratifique a carga por escala e perfil de uso (frequência, distribuição, operações frias/quentes, leitura/escrita e atualizações aplicáveis); meça custo de preparação, execução, memória total quando possível e amortização. Registre unidade, N e frequência de reconstrução/invalidação por perfil, inclusive número de operações até amortizar quando calculável. Repita sob condições equivalentes; não agregue perfis de forma que esconda inversões de desempenho. Diferencie memória do processo de alocação observada por um rastreador parcial; validade, latência, rendimento e relevância são dimensões distintas. Contagem de operações não equivale a tempo. Se resultados inverterem por perfil, a decisão é condicional.

4. Reprovação em gate eliminatório bloqueia promoção, quaisquer que sejam as notas. Se faltam medidas críticas, a comparação é inconclusiva. Use pontuações somente para métricas compatíveis, não sobreponha medidas ausentes ou fatores confundidores; declare empate quando a diferença ficar aquém da tolerância ou a evidência não distinguir.
5. Preserve alternativas rejeitadas e razão. Escolha tecnicamente elegível pela meta e custos/complexidade, se houver prova; decisão de adoção e mudança/integracao pertencem ao responsável autorizado.

**Saída:** quadro comparativo, critérios e resultados brutos, acusação/defesa, regressões, riscos e decisão ou empate. Se a decisão persistir, use um ADR já existente. Veja [exemplos](exemplos.md).
