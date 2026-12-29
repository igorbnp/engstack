# Ciclo comparativo: prova de um conceito, nao garantia geral
## Problema
Uma equipe pode apresentar tres designs ou uma nova versao funcional e chamar diferenca de melhoria. Numa rodada comparativa, reduzir friccao escondendo uma acao ou acumular pequenas regressoes permitidas pode produzir falso progresso. Um criterio que nao distingue dado ausente de zero pode validar formato e errar significado. Uma medida sem negativo discriminante nao e suficiente.

## Reproducao publica pequena
`python -B docs/provas/ciclo-melhoria.py`
Fixture original, sintetica; mesma entrada para baseline (media de parcelas) e candidato (ponderada por area), estimando explicitamente massa por area observada. O oraculo independente e (10+90)/(1+3)=25. Baseline da 20; candidato 25; mutante com ausente no denominador da 20. Gate falso/desconhecido recusa/inconclusivo mesmo se valor parece perfeito; delta abaixo do limiar nao promove. Guardrail de memoria 20→22→24, tolerancia2, reprova a terceira medida apesar de variar so2 em relacao ao campeao. Esta receita ilustra decisao, nao mede IA, estetica, seguranca ou producao. Nenhum novo framework ou dependencia no nucleo.

## Pesquisa aplicada
- IHI PDSA: https://www.ihi.org/library/model-for-improvement/testing-changes — teste pequeno, predição/estudo/ajuste, expandir contextos.
- NIST DOE: https://itl.nist.gov/div898/handbook/pri/section1/pri11.htm — fatores, resposta, controle e replicacao; comparar condicoes equivalentes.
- COS preregistration: https://www.cos.io/initiatives/prereg — separar exploracao e confirmacao, manter criterio previo.
- Anthropic evaluator–optimizer: https://www.anthropic.com/research/building-effective-agents — so repetir com criteros claros e evidencia de beneficio. Experimento de agente longo https://www.anthropic.com/research/building-c-compiler relata limites mesmo com muito trabalho; quantidade de iteracoes nao e prova.
- Design Council: https://www.designcouncil.org.uk/resources/the-double-diamond/ — divergir/convergir. Dow et al.: https://hci.stanford.edu/publications/2010/parallel-prototyping/ParallelPrototyping2010-final.pdf — prototipagem paralela em um contexto especifico, nao garantia visual universal.
- Playwright snapshots: https://playwright.dev/docs/test-snapshots — diff indica mudanca sob ambiente controlado, nao beleza. https://www.w3.org/WAI/test-evaluate/ — ferramentas automaticas nao substituem avaliacao humana.
- SLSA provenance: https://slsa.dev/spec/v1.2/build-provenance — identidade de insumos e artefatos; digest nao prova significado ou autoridade.

## Limites
O formulario nao executa testes nem substitui revisao independente. Nao transformar experimentos privados em repositorios publicos; a prova acima usa fixture nova e nao e exportacao de outro projeto. Uma tarefa simples segue a skill ja existente, sem preencher este contrato. Aprovar estetica ou integrar mudanca continua decisao do responsavel.
