# Pesquisa da proposta (2026-12-28)

Base EngStack `1e5203921d4b33108c12887057099b9877c019ca`. Pergunta:
qual mecanismo mínimo conecta necessidade, atributos de qualidade, arquitetura,
desenho e evidência, sem impor burocracia nem confundir forma com qualidade?
As quatro perspectivas abaixo não são lista de popularidade. Nenhum conteúdo
externo foi incorporado como código, pacote ou skill.

## Canais, comparação e refutação

1. **Código e docs locais.** Planejar já registra contrato, ADR, fatias reversíveis,
   ID e idempotência; route entregar já pede check/proof/revisão. Boa base: não
   criar nova skill nem novo workflow. Lacuna: templates não ligam explicitamente
   requisitos a mecanismos e contraprovas, nem priorizam cenários ou custos;
   prova/teste pode passar sem cobrir um requisito. O validador experimental
   verifica referências, não o conteúdo ou a execução. Exigir todos os detalhes
   em cada tarefa contraria modo rápido e a entrada mínima.
2. **Fontes primárias da prática e teoria.**
   - [SEI Quality Attribute Workshop 3rd ed. 2003, PDF](https://www.sei.cmu.edu/library/file_redirect/2003_005_001_14249.pdf/):
     estruturar cenários priorizados de atributo de qualidade pelos atores,
     estímulos, ambiente, objeto, resposta e medida. [ATAM, 1998, SEI](https://www.sei.cmu.edu/library/the-architecture-tradeoff-analysis-method/):
     comparar efeitos entre atributos e riscos de decisões. © CMU nos
     relatórios; referência conceitual, não redistribuição ou adoção do método
     formal inteiro. ADOTAR cenário curto e tradeoff; ADIAR workshop ritual.
   - [NASA SWE-059, handbook oficial](https://swehb.nasa.gov/spaces/7150/pages/16449675/SWE-059%2B-%2BBidirectional%2BTraceability%2BBetween%2BSoftware%2BRequirements%2Band%2BSoftware%2BDesign)
     e [NASA SE Handbook Appendix](https://www.nasa.gov/reference/system-engineering-handbook-appendix/):
     origem identificável, rastreio bidirecional e matriz de verificação,
     verificar se proposta desnecessária não veio sem requisito. Textos
     governamentais oficiais usados como referência (não presumir licença
     de todo conteúdo de terceiros referenciado). ADOTAR IDs e ligação,
     não impor sistema formal de missão crítica a um título de botão.
   - [Simon Brown, C4 model](https://c4model.com/) e [FAQ](https://c4model.com/faq):
     contexto e limites/estruturas explicados em níveis apropriados ao público.
     REFERÊNCIA para pequenos diagramas; nenhum renderer/notation obrigatórios.
   - John Ousterhout, *A Philosophy of Software Design* 2ª ed., 2021:
     [site/extrato do autor, Stanford](https://web.stanford.edu/~ouster/cgi-bin/aposd.php),
     [curso CS190 do autor](https://web.stanford.edu/~ouster/cs190-winter24/info/).
     Foco em gerenciar complexidade, limites e abstrações que escondem detalhes;
     reconhecer discordâncias explícitas sobre métricas como comprimento de
     método. Livro/extrato sob copyright (não redistribuído). ADOTAR reduzir
     carga cognitiva e acoplamento demonstrável, não contar classes/linhas.
   - Titus Winters, Tom Manshreck, Hyrum Wright (eds.), *Software Engineering
     at Google*, O'Reilly, 2020, [editora](https://www.oreilly.com/library/view/software-engineering-at/9781492082781/)
     e [capítulo publicado pelos autores](https://abseil.io/resources/swe-book/html/ch01.html):
     decisões ao longo do tempo e escala exigem pesar recursos, tempo de
     desenvolvedor, operação e retorno; a escala do Google não representa
     a de um catálogo pessoal. REFERÊNCIA/ADOTAR custo de ciclo de vida.
     Livro © Google/O'Reilly; sem copiar capítulos.
   - [MIT OCW 6.006, Spring 2020, syllabus](https://ocw.mit.edu/courses/6-006-introduction-to-algorithms-spring-2020/pages/syllabus/)
     e [lecture 1](https://ocw.mit.edu/courses/6-006-introduction-to-algorithms-spring-2020/resources/lecture-1-algorithms-and-computation/):
     formular problema, indicar correção e analisar complexidade em tempo/espaço.
     Curso OCW CC BY-NC-SA (ver termos nos materiais particulares), referência
     de fundamentos, não reproduz materiais educativos. ADOTAR análise quando
     relevante ao tamanho real; não exigir prova matemática inócua. Ex.:
     varrer N itens é O(N) sobre elementos limitados; armazenamento em memória
     O(N); medidas reais complementam, não substituem análise.
3. **Implementação/testes GitHub e empiria.** Consultados com plugin GitHub,
   code search e revisão de arquivos/refs; não houve instalação/execução dos
   repositórios externos.
   - Spec Kit MIT (release 1.5.1 constatada em pesquisa anterior; ref
     [571736d/spec-template](https://github.com/github/spec-kit/blob/571736d35db0f0611f2faf90bc0703f2eb632670/templates/spec-template.md),
     [analyze](https://github.com/github/spec-kit/blob/571736d35db0f0611f2faf90bc0703f2eb632670/templates/commands/analyze.md),
     [test_tasks_template_constraints.py](https://github.com/github/spec-kit/blob/571736d35db0f0611f2faf90bc0703f2eb632670/tests/test_tasks_template_constraints.py)).
     Suporte a IDs estáveis, análise read-only entre spec/plan/task e sem
     copiar restrições; testes validam presença de instruções, não eficácia
     do agente. ADOTAR critério de consistência, ADIAR ferramenta inteira.
   - MADR [template](https://github.com/adr/madr/blob/0aeec91ad7d208ecc1e8244b4d8b73ee11aeb26d/template/adr-template.md),
     [LICENSE](https://github.com/adr/madr/blob/0aeec91ad7d208ecc1e8244b4d8b73ee11aeb26d/LICENSE)
     (MIT OR CC0-1.0, arquivo verificado): alternativas, drivers, decisão e
     consequências opcionais. ADOTAR elementos discriminantes no ADR existente,
     sem copiar ou adicionar modelos alternativos.
   - OpenSpec MIT [archive.ts](https://github.com/Fission-AI/OpenSpec/blob/a3a5b0425e0499d126e8bd320d6cbca0e59a645b/src/core/archive.ts),
     [test/core/archive.test.ts](https://github.com/Fission-AI/OpenSpec/blob/a3a5b0425e0499d126e8bd320d6cbca0e59a645b/test/core/archive.test.ts#L931)
     e [issue #1202](https://github.com/Fission-AI/OpenSpec/issues/1202):
     tarefas aninhadas não contabilizadas criavam discrepância de progresso;
     regressão atual procura subdiretórios. ADOTAR cobertura explícita; marcar
     checkbox ou dizer PASSOU não prova o efeito real. ADIAR instalação.
   - Matt Pocock MIT [to-tickets a4351dd](https://github.com/mattpocock/skills/blob/a4351dd7ce7ab86cc94a183efb05abaccbae2470/skills/engineering/to-tickets/SKILL.md):
     fatias verticais e dependências reais, exceção para alterações transversais
     que precisam expandir/migrar/contrair. REFERÊNCIA para fatias reversíveis,
     não criar tracker nem instalar skills por padrão.
   - Ensaio local Acervo (clone separado do commit
     `905cf34b091c327b29ab7e0497006d4314716dc9`): ver ADR/rastreio do laboratório
     e saída das provas no relatório do supervisor; verificar negativos de
     rastreio e de comportamento (matriz verde não substitui caso real).
4. **Perspectiva independente / tecnologia radar.**
   [Thoughtworks Technology Radar, lightweight ADRs](https://www.thoughtworks.com/pt-br/radar/techniques/lightweight-architecture-decision-records)
   recomenda histórico versionado; [autores Thoughtworks, fitness-function-driven development](https://www.thoughtworks.com/en-gb/insights/articles/fitness-function-driven-development)
   explicam feedback concreto de atributos, e [livro dos autores, capítulo oficial](https://www.thoughtworks.com/content/dam/thoughtworks/documents/books/bk_building_evolutionary_architectures_second_edition_free_chapter.pdf)
   liga características à evolução. Referência de método sob copyright,
   ADOTAR feedback por efeitos observáveis, não exigir plataforma de fitness
   functions. Radar é hipótese, não evidência de superioridade. Busca pública
   específica por X.com sobre arquitetura/specs não encontrou publicação
   utilizável na ferramenta; radar social X fica NAO_MEDIDO, sem citações
   fabricadas; voltei a fontes originais.

## Regra de parada e limite

Concluir proposta quando lacuna local, mecanismo/fonte original e contraprova
em produto delimitado concordarem. Alternativas: (i) manter templates atuais
sem vínculos explícitos, menor custo inicial porém lacuna de cobertura; (ii)
IDs e vínculos mínimos com revisão semântica e checker opcional; (iii) um
workflow SDD/arquitetural completo, benefício não medido aqui e mais arquivos,
ferramentas e estados concorrentes. Escolher (ii) apenas para mudança material.
Não adotar o verificador como certificação de prova, não declarar métrica
universal de qualidade, não simular independência. Se passagem cega independente
não estiver disponível, sua execução fica NAO_MEDIDO e o supervisor precisa
avaliá-la antes de promover a proposta. Ganho causal, custo em tokens e
validade de todos os projetos/destinos: NAO_MEDIDO.

### Resultado aplicado, escopo fechado

Clone independente do Acervo, commit de demonstração
`dd376bbf27e576e50dc2a14e0286c1b6b0789fc9` (pai da bancada
`905cf34b091c327b29ab7e0497006d4314716dc9` intacto). ADR-01, manifesto,
recibo resumido e evidências são novos; nenhuma mudança ao núcleo original.
O verificador passou a estrutura do plano (8 requisitos, 1 fatia, 7 provas)
mas recusou fechamento com 7 pendências (rc1). Proof oficial do pin executou
7 testes reais e verify VALID. Após declarar as evidências e mais uma
contraprova de aceitação, o rastreio estrutural passa 8 requisitos/8 provas e
continua afirmando evidencia_executada=NAO_MEDIDO pelo verificador. Remoção
de contraprovas críticas: recusada (rc1). Duas cópias mutantes do produto,
importação que deixa passar conflito e list que cria arquivo, ambas reprovam
o teste de aceitação de seus requisitos (rc1). A arquitetura não é aprovada
pelo checker; mérito e revisão independente continuam fora dele. A execução
retroativa demonstra utilidade do vínculo e contraprova, não causalidade nem
nota comparativa do EngStack.
