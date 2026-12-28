# Auditoria, refatoração e dissenso — evidência da proposta

**Hipótese:** ampliar as skills existentes com critérios verificáveis, sem criar novas skills, hooks, frameworks ou autoridade. Base Engstack `1e5203921d4b33108c12887057099b9877c019ca`. O autor não é o revisor independente desta proposta.

## Pesquisa e regra de parada

Pergunta: como demonstrar que uma auditoria cobriu seu escopo, que uma refatoração preservou comportamento e que uma discordância tem razão objetiva? Quatro canais: (1) análise da base local (skills, revisão, planejamento e contratos); (2) livros/documentação primária; (3) implementação e testes upstream; (4) contraste com experiência recente de engenharia e ensaio local. Parar quando cada lacuna tiver requisito operacional, comparação que possa refutá-lo e limitação explícita; não acrescentar regras pela quantidade. Revisão independente da proposta continua pendente, não substituída pelos autores.

| Fonte primária / revisão e licença | O que foi examinado | Decisão e limite |
| --- | --- | --- |
| Martin Fowler, [Refactoring, 2ª edição (2018)](https://martinfowler.com/books/refactoring.html), [exemplo de refatoração preparatória](https://martinfowler.com/articles/preparatory-refactoring-example.html); livro/texto sob direitos dos autores/editor. | Definição observável e exemplo público em que estrutura muda em pequenos passos antes de modificar funcionalidades. | ADOTAR separação da mudança estrutural e funcional, passos reversíveis e contrato de paridade. Não reproduzir textos, catálogo de refatorações ou prometer equivalência global. |
| Michael Feathers, [Working Effectively with Legacy Code, capítulo público sobre seams](https://www.informit.com/articles/article.aspx?p=359417&seqNum=2) (Addison-Wesley, 2004), e [sumário da edição](https://www.informit.com/store/working-effectively-with-legacy-code-9780132931779); direitos do autor/editor. | Exemplo de tornar uma dependência testável antes de alterar código legado; sumário identifica testes de caracterização. | ADOTAR prova de comportamento anterior sem reescrever teste para acomodar efeito novo. Baseline pode conter defeito: especificação explícita prevalece. Leitura do capítulo/amostra, não do livro inteiro. |
| [google/eng-practices em 3bb3ec25](https://github.com/google/eng-practices/tree/3bb3ec25b3b0199f4940b1aa75f0ac5c5753301c), [looking-for.md](https://github.com/google/eng-practices/blob/3bb3ec25b3b0199f4940b1aa75f0ac5c5753301c/review/reviewer/looking-for.md), [standard.md](https://github.com/google/eng-practices/blob/3bb3ec25b3b0199f4940b1aa75f0ac5c5753301c/review/reviewer/standard.md), [pushback.md](https://github.com/google/eng-practices/blob/3bb3ec25b3b0199f4940b1aa75f0ac5c5753301c/review/reviewer/pushback.md); documentação [CC BY 3.0](https://github.com/google/eng-practices/blob/3bb3ec25b3b0199f4940b1aa75f0ac5c5753301c/LICENSE). | Escopo do diff e contexto, fatos acima da preferência, distinção de sugestão de estilo, solução de desacordo. | ADOTAR denominador de cobertura, evidência e resolução explícita; regras escritas aqui em formulação própria. Repo arquivado; não é prova de comportamento ou política do Engstack. |
| X, [relato de engenharia de Yagiz Nizipli de 4/11/2026](https://blog.x.com/en/engineering/rebuilding-the-global-town-square-from-scratch) e [Diffy: relato primário de 3/9/2015](https://blog.x.com/en/engineering/diffy-testing-services-without-writing-tests); textos sob direitos dos respectivos titulares. | Radar por consultas públicas em x.com sobre refatoração, testes e agentes. Resultados sociais indexados não traziam post com texto verificável; rastreado para os relatos originais de engenharia. O relato de 2026 descreve testes de paridade e comportamento legado como especificação, além de migração reversível. | REFERÊNCIA de hipótese, não validação independente de produtividade ou de segurança. Nenhum benchmark, usuário, serviço ou tráfego real reproduzido. |
| [twitter-archive/diffy em 6212af84](https://github.com/twitter-archive/diffy/tree/6212af84fcc2a1d3bbf3f3223ec65fec5273329d), [DifferenceSpec.scala](https://github.com/twitter-archive/diffy/blob/6212af84fcc2a1d3bbf3f3223ec65fec5273329d/src/test/scala/com/twitter/diffy/compare/DifferenceSpec.scala), [JoinedDifferences.scala](https://github.com/twitter-archive/diffy/blob/6212af84fcc2a1d3bbf3f3223ec65fec5273329d/src/main/scala/com/twitter/diffy/analysis/JoinedDifferences.scala), [LICENSE Apache-2.0](https://github.com/twitter-archive/diffy/blob/6212af84fcc2a1d3bbf3f3223ec65fec5273329d/LICENSE). | Testes de semelhança, valor/tipo e ordem diferentes; implementação filtra diferenças e ruído com métricas; README documenta arquivamento e dependência antiga. | REFERÊNCIA do comparador diferencial; ADIAR ferramenta. Não instalar, capturar tráfego ou copiar código; oráculo local sintético é suficiente para este recorte. Não tratar diferenças de tempo/ordem como ruído sem critério explícito. |

Não houve reprodução de código/textos das fontes; o ensaio é original, usa somente Python stdlib e o projeto sintético da bancada. Links servem para rastreabilidade, não ficam como dependências runtime.

## Prova autocontida (independente do checkout da bancada)

```sh
python3 -B -m unittest testes.test_refatoracao_exemplo -v
```

Amostra sintética disponível nesta revisão: um cálculo inteiro de centavos com contrato de quantidade/preço, sete casos de saída/erro e ausência de modificação da entrada. O original e a extração de subtotal satisfazem o mesmo oráculo literal. O mutante perde a quantidade, continua correto para um item unitário, mas é recusado pelo caso de multiplicidade (esperado 290, observado 165). A suíte testa que exatamente essa divergência é encontrada. É uma prova mínima do procedimento, não comprova a jornada de um produto real.

## Aplicação concreta: Caderno, revisão congelada

O Caderno fonte é o Git local da bancada E, commit `3af6f7ecd7c7643e7bec55cf0ed051d5040a0413`. O ensaio usa checkout de referência apenas via `git archive` e três extrações descartáveis. Não modifica o produto nem o repositório oficial. Conceito refatorado: extrair predicado da busca e normalizar o texto uma vez por nota, sem alterar a lógica de conjunção. A contraprova muda apenas o predicado para disjunção na terceira cópia (mutante deliberado).

Executar com Python 3.11+ no Linux com a referência disponível; sem checkout local, registrar NAO_MEDIDO.

```sh
python3 -B evidencias/auditoria-refatoracao/ensaio.py --caderno <checkout-local-Caderno> --saida <arquivo-novo.json>
```

**Errata da própria evidência:** revisão independente encontrou que o ensaio em `d7e8612` sobrescrevia um resultado anterior. Na versão anterior à correção (`cc06666`), um arquivo sentinela sintético foi substituído apesar de rc0. A criação agora é exclusiva; teste sem Caderno comprova primeira gravação válida, recusa de nova rodada sobre o mesmo nome e bytes anteriores preservados. Use sempre caminho de saída novo; o ensaio não altera evidências existentes.

Cada extração usa o mesmo corpus de três notas inventadas, o mesmo ambiente, oráculo e estado próprio. Os estados mantêm a mesma chave de coleção porque o corpus é comum; o ensaio compara o conteúdo de estado e confirma que as notas originais ficam intactas. O arquivo [resultado.json](resultado.json) é a saída observada na bancada, não uma previsão.

| Grupo delimitado (6 grupos) | Efeito exigido | Observação e status para a candidata |
| --- | --- | --- |
| Consulta (quatro casos) | Consulta inicial sem escrita, termos conjuntivos e sem acento, resultado vazio. | PASSOU; mesmas respostas do baseline, incluindo lista ordenada. |
| Abertura (um caso) | Nota e corpo corretos. | PASSOU; rc e conteúdo iguais. |
| Favoritos/retomada (quatro casos) | Favoritar, reabrir, desfavoritar e reabrir novamente. | PASSOU; resultados e estado final iguais. |
| Erros (dois casos) | Nota ausente rc1 e estado inválido rc2; bytes preservados. | PASSOU. |
| Interface gráfica/teclado | Interação real e foco no destino. | NAO_MEDIDO; fora do recorte CLI. |
| Desempenho | Ganho medido com objetivo/baseline. | NAO_MEDIDO; a transformação elimina normalização repetida no código, não demonstrou ganho de tempo. |

Denominador conhecido desta comparação: 6 grupos, 4 PASSOU, 0 FALHOU, 2 NAO_MEDIDO, com 11 observações CLI nos 4 grupos medidos. Não representa inventário de todo o produto, segurança geral ou equivalência em todos os estados. O próprio protocolo de auditoria exige declarar os itens ausentes antes de dizer cobertura completa.

## Discordância exercitada

Premissa: “a suíte do produto fica verde, então a refatoração é segura”.

Fato: a suíte original retorna zero em baseline, refatoração e mutante. Com as novas observações de paridade, a busca por “mapa bussola” retorna só `01.md` no baseline e na refatoração, mas também `02.md` e `03.txt` no mutante. A suíte antiga não discriminava correspondência de apenas uma das duas palavras. O oráculo de uso encontra o comportamento divergente.

Decisão proposta: aceitar a candidata apenas para continuar revisão de paridade neste recorte, recusar o mutante como refatoração (mudança de funcionalidade). Sem decisão de produto ou promoção: autor identifica defeito e alternativa, revisão responsável ainda pendente. Reabrir se o contrato de busca mudar explicitamente ou nova observação contrariar a paridade. Custo pequeno de manter caso de entrada e saída fixo; benefício diretamente observado apenas nesta fixture. Não extrapolar para redução universal de defeitos/inferir eficácia causal sem experimento comparado de agentes.

### O que não foi medido

Auditoria completa de todos os produtos, independência do revisor desta alteração, equivalência formal, concorrência sob novas mudanças, outros sistemas, renderizador real e desempenho. Uma próxima auditoria precisa definir seu inventário próprio e seus critérios; este caso não certifica o método inteiro.
