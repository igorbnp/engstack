# Mapa de engenharia — onda 2

Recorte examinado: revisão oficial `1e5203921d4b33108c12887057099b9877c019ca`,
10 skills, 8 perfis (mais contrato comum) e ferramentas locais.
Os estados a seguir classificam documentação e capacidade aparente: não são
certificação nem notas de competência. O mapa deriva das 18 áreas do
[IEEE SWEBOK v4.0a](https://www.computer.org/education/bodies-of-knowledge/software-engineering).
Agrupar propostas e adaptar por risco evita criar uma skill para cada disciplina.

| Área de conhecimento | Existe no pin | Lacuna prioritária / prova exigida |
| --- | --- | --- |
| Requisitos | planejar, contrato | rastrear necessidade→critério→teste/efeito; caso obrigatório omitido |
| Arquitetura | templates/adr.md: alternativas, consequências, custos e reversão; planejar, entrega | cenários de atributos de qualidade quantificados e comparação por cenário; demonstrar ADR existente |
| Design | criar, construir, perfis | fronteira, contratos, estados, acessibilidade e continuidade; render/uso real |
| Construção | construir, 8 perfis | práticas por linguagem, isolamento, compatibilidade pública; testes no artefato |
| Testes | provar, proof, errata e check | estratégia em camadas; invariantes, mutação, carga/duração e saídas frescas |
| Operações | perfis/servico.md: health/ready, logs, shutdown, migração e rollback; perfis/entrega.md: backup e reversão | SLO, sinais/alertas úteis, exercício de restauração e fluxo de incidente; demonstrar saúde e rollback existentes |
| Manutenção | menções de refatoração, errata e memória | preservar comportamento, caracterizar legado, depreciar e migrar com teste |
| Gerência de configuração | Git, hashes, staged e publicação; integracoes/entrada-minima.md já define engstack.lock; perfis/web.md manifesto | estender inventário de release, configuração e dependências; comparação independente de build e promoção separadas |
| Gerência de engenharia | orquestrar, contrato | orçamento, risco, escopo, dívida, responsáveis e limites de parada |
| Processo | roteamento, modos e papéis | ciclos de descoberta, carga, melhoria; encerramento não equivale a certificação |
| Modelos e métodos | ADR, perfis, roteamento | modelos simples e invariantes; selecionar método pela natureza do problema |
| Qualidade | verdade operacional, revisar, provar, criar | metas observáveis, critérios por capacidade e qualificação fria |
| Segurança | segurança, check, isolamento, publicação; perfis/entrega.md já exige origem/licença/hash de ativos | inventário transitivo de dependências e evidência de proveniência de build; validar regras existentes e mínima autoridade |
| Prática profissional | regras de ouro e discordância | dissenso inclusive por custo/complexidade/usabilidade; alternativa, evidência e autoridade |
| Economia | delegação proporcional e otimização; templates/adr.md custos; perfis/entrega.md limites e medianas de desempenho | custo total e comparação de benefício mensurado em tarefas reais |
| Fundamentos de computação | ponteiros a perfis e especialistas (não prova de algoritmo) | escolha de estruturas/algoritmos baseada em restrições, não preferência por linguagem |
| Fundamentos matemáticos | utilitário de contraste; orientação de desempenho em perfis/entrega.md | invariantes, unidades, precisão, distribuições e oráculo independente quando aplicável |
| Fundamentos de engenharia | provas, risco e rollback | experimentos controlados, requisitos de qualidade, análise de falhas e ciclo de aprendizado |

## Como decidir a proposta

Agrupar mudanças pequenas e verificáveis: requisitos/arquitetura; auditoria,
refatoração e prática profissional; testes e provas; operações/release;
cadeia de dependências; qualificações e processo. Não transformar mapa em 18
checklists obrigatórios. Os fundamentos são referências para consulta quando
mudam uma escolha. As lacunas se fecham com demonstração prática, não presença
de texto; não promover mudanças sem revisão independente.

## Fontes primárias de aprofundamento

- [SEI Quality Attribute Workshop](https://www.sei.cmu.edu/library/the-sei-quality-attribute-workshop/)
  e [ATAM](https://www.sei.cmu.edu/library/the-architecture-tradeoff-analysis-method/):
  cenários observáveis e análise de trade-offs. Adaptar em escala pequena.
- Martin Fowler, [Refactoring](https://martinfowler.com/books/refactoring.html)
  e [Continuous Integration](https://martinfowler.com/articles/continuousIntegration.html):
  distinguir melhoria interna de mudança funcional; integrar incrementos pequenos e testados.
- [Software Engineering at Google](https://abseil.io/resources/swe-book/html/toc.html):
  manutenção, revisão, testes, documentação e construção de longo prazo.
- [DORA Research](https://dora.dev/research/) e [Google SRE Workbook](https://sre.google/workbook/table-of-contents/):
  entregas, medição de serviço e resposta a falhas; não prometer métricas sem operação real.
- [NIST SSDF](https://csrc.nist.gov/projects/ssdf), [SLSA provenance](https://slsa.dev/spec/v1.1/provenance),
  [CycloneDX SBOM](https://www.cyclonedx.org/capabilities/sbom/) e
  [reproducible builds](https://reproducible-builds.org/docs/definition/):
  proveniência e inventário, não instalação automática.
- [Google engineering practices, code review](https://google.github.io/eng-practices/review/reviewer/looking-for):
  revisão proporcional e melhoria da saúde do código.
- [X Engineering, migração de arquitetura](https://blog.x.com/en/engineering/rebuilding-the-global-town-square-from-scratch):
  relato primário de comparação de comportamento no rollout; não transfere
  resultados quantitativos do X ao nosso laboratório.
- Radar X: [autorresearch](https://x.com/i/trending/2029724838001315969) e
  [Matt Pocock](https://x.com/i/trending/2067299651783680433) retornaram resumos
  indexados, não posts originais. Usar como descoberta: seguir ao código em
  [karpathy/autoresearch](https://github.com/karpathy/autoresearch) e
  [mattpocock/skills](https://github.com/mattpocock/skills), conferir versão,
  mecanismo e prova antes de copiar. Não assumir promessas de economia de tokens.

## Aplicação prevista

[Qualificação prática](../qualificacao.md) congela rubric e escopo, produz
matriz e exige checkout frio. O resultado de uma rodada deve apontar o
denominador e capacidades NAO_MEDIDO; não publicar fixtures privadas nem
generalizar notas de laboratório para produção.
