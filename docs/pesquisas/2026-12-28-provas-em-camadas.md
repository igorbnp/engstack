# Pesquisa: estratégia de testes e evidência de saídas novas

## Problema observado no pin 1e52039

Um comando inofensivo que retorna zero sem produzir o arquivo prometido recebe PASS
quando o arquivo já existe. O recibo comprova os bytes associados à execução, não o
efeito observado nem a correção semântica. A ferramenta tampouco deve apagar arquivos
para forçar uma prova.

## Fontes consultadas (28/12/2026)

- Livro *Software Engineering at Google*, capítulos [11](https://abseil.io/resources/swe-book/html/ch11.html),
  [12](https://abseil.io/resources/swe-book/html/ch12.html) e [14](https://abseil.io/resources/swe-book/html/ch14.html):
  tamanho, escopo, independência e confiança na evolução do produto. Adotar princípios,
  não propor uma proporção fixa de testes para todos os projetos.
- [Hypothesis, stateful testing](https://hypothesis.readthedocs.io/en/latest/stateful.html) e o
  [teste do próprio projeto](https://github.com/HypothesisWorks/hypothesis/blob/9e779bb67ffb27380b603308a40ef623015f1956/hypothesis/tests/cover/test_stateful.py)
  (MPL-2.0 no arquivo): precondições, ações encadeadas e invariantes.
  Referência; ferramenta não instalada. Em pequenos domínios, oráculo independente em stdlib pode bastar.
- [mutmut, README fixado](https://github.com/boxed/mutmut/blob/cf92979094918cac88202565eeaad80998c3bfeb/README.rst)
  (BSD-3-Clause): distinguir mutantes sobreviventes, mortos, não exercitados e falha do harness.
  Referência; não confundir mutação manual localizada com cobertura global.
- [X Engineering, evolução da arquitetura de anúncios](https://blog.x.com/en/engineering/building-twitters-ad-platform-architecture-for-the-future):
  relato original de isolamento, comparação de desempenho e observação após entrega.
  O X serve como descoberta; métricas de terceiros não são medições deste repositório.
  Posts originais de X não puderam ser confirmados nesta consulta; resumos de tendências não são provas.

## Decisão e limites

Preservar compatibilidade do contrato antigo, mas adicionar opção booleana
`exigir_outputs_novos` para provas de construção. Verificar ausência antes de
`inspect` e novamente antes de `run`; recusar sem apagar. A saída final deve ser um
arquivo regular, não um link simbólico. A revisão independente também
detectou colisão entre recibo e saída: a execução deve recusar recibo que substituiria
a spec, um input ou um output antes de iniciar o comando. Prova de reutilização de um
artefato existente é outro caso: deve declará-lo em inputs e verificar semântica por
asserções. Para repetir a geração, use diretório sintético isolado novo, não apague dados.

A saída fresca não comprova semântica, identidade de quem a produziu, exclusividade
contra escritores concorrentes ou autenticidade criptográfica do recibo. O teste
funcional precisa validar o conteúdo, os efeitos e o resultado independente.
Não é sandbox. Não adotar dependências novas para esta mudança.

## Contraprova

`python -m unittest discover -s testes -p test_prova_outputs_novos.py -v`.
Casos: saída ausente normal e criação confirmada, saída preexistente não alterada,
saída que aparece após inspect, comando sem efeito, no modo legado compatível,
e tipo inválido. Recebimento não implica aprovação humana ou assinatura.
