# Garimpo — instrumentos justificados pelo efeito

Use quando uma dificuldade recorrente, desperdício ou necessidade sem solução conhecida justificar procurar uma técnica ou ferramenta. Não adote por popularidade, quantidade de bibliotecas ou promessa de velocidade.

## Contrato e execução

1. Descreva o problema real, resultado desejado e restrições (plataformas, memória, disco, offline, licença, dados, manutenção, dependências e permissão). Cruze primeiro o catálogo já existente e a solução vigente, inclusive a opção de não acrescentar ferramenta. Fixe a operação mínima observável e a meta.
2. Siga a régua de pesquisa e triagem de [pesquisar](../pesquisar/SKILL.md). Para cada candidato, confirme fonte oficial, versão/commit e licença real, dependências/transporte, manutenção e limitações. Questões ou opiniões de terceiros são pistas, não comprovação. Descarte candidatos fora do escopo antes de rodar.
3. Se a execução for autorizada, valide no ambiente isolado, de preferência com ferramenta existente e dados sintéticos. Não instale no ambiente do dono por esta skill; dependências novas e efeitos externos requerem a autorização pertinente. Use operações benignas, sem acesso a terceiros ou informações privadas.
4. Compare operação e resultado reais com baseline; controle saída e conteúdo, taxas/unidades, custo e trabalho poupado. Inclua input negativo e verifique ausência de perda silenciosa, mudança de cardinalidade/identidade ou conversão inválida. Se baseline inexiste, descreva utilidade demonstrada, não ganho.
   - Declare previamente o que significa equivalência para aquele contrato, não identidade textual por padrão: por exemplo identidade, precisão numérica, ordem, multiplicidade, campos ausentes versus nulos e efeitos observáveis. Teste a versão e as opções exatas do comparador com pares que diferem precisamente nessas propriedades; um código de saída igual ou visualização vazia não prova equivalência. Para dados estruturados valide entradas ambíguas antes de comparar; para código, use também oráculo comportamental quando o efeito depender dele. Se a ferramenta esconder diferença material, limite-a à visualização auxiliar. Em pacotes, separe identidade dos membros (nomes completos, cardinalidade, conteúdo e metadados exigidos) de identidade dos bytes da embalagem; normalize somente o que o contrato autoriza.

5. Registre candidato à adoção somente se ganho relevante observado superar custo e gates; documentação sem execução é radar, não evidência de funcionamento. Marque o que não foi testado (plataforma, escala, licenciamento da distribuição ou integração). Encaminhe ferramenta/versão ao catálogo autorizado já existente, sem publicar ou integrar automaticamente.

**Saída:** shortlist com origem, versão, licença, resultado por operação, refutação e decisão. Não mantenha alternativas duplicadas só para encher catálogo. Veja [exemplos](exemplos.md).
