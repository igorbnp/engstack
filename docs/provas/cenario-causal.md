# Cenário antes das features: aceite por consequências

Para trabalho material com efeitos encadeados, use o contrato curto existente. Não crie ficha, workflow ou gate global adicional. A regra anterior já exigia efeito observável e prova; a lacuna é a jornada completa poder falhar apesar de cada fatia isolada passar.

## Um cenário e lentes relevantes

Exemplo sintético de logística: cliente solicita 3 unidades, depósito A tem 10 e depósito B tem 4, contrato vence no dia 3. Usuário quer **recebimento real no destino**, não apenas pedido aceito. Fornecedor aceita no dia 1, mercadoria passa por trânsito no dia 2 e chega no dia 3. A reserva compromete estoque; despacho não quita uma entrega. Uma alternativa válida é recusar mercadoria insuficiente; a jornada termina com motivo explícito, não um sucesso fictício.

| Lente (escolher conforme escopo) | Consequência e fonte de verdade neste cenário |
| --- | --- |
| Indivíduo/registro | O pedido correto muda de reservado para em trânsito e recebido, somente com recibo. |
| Relações/contrapartes | Prazo e compromisso do cliente/fornecedor permanecem abertos até entrega; nenhuma outra encomenda é quitada. |
| Instituição/sistema | Custódia e lançamentos concordam: reserva, trânsito, recebimento; registros de transição têm identidade e dia. |
| Território/partição | O estoque do depósito A cai de 10 para 7, B sobe de 4 para 7; mercadoria em trânsito pertence a uma custódia, não aos dois. |
| Mundo/ecossistema | Soma física de 14 preservada em cada etapa; total correto não basta para provar entrega ao destino correto. |

Escala/horizonte são premissas explícitas, e as lentes não são camadas de código obrigatórias. Exemplo de data tooling: transformar arquivo A em B pode afetar registro, contrato do consumidor e dataset, sem consequência territorial ou sistêmica além disso; marque o motivo de N/A. Em simulação, um acordo pode alterar relação entre agentes sem produzir instantaneamente mudanças territoriais; efeitos ausentes são verificações de não-efeito, não lacunas a preencher artificialmente.

## Prova e critério de parada

- Caso positivo percorre a entrada real de pedido, despacho e confirmação. Antes do aceite, confere registros primários em cada fase e após reabertura, sem confiar no total calculado pelo próprio candidato.
- Contraprova do cenário: um mutante quita o compromisso no despacho. Outro aplica estoque no destino errado. O indicador de conservação e a contagem de comandos bem-sucedidos continuam verdes; ambos quebram o efeito solicitado.
- Condição de parada: somente afirmar entrega quando identidade, autorização, trânsito, prazo, custódia, destino e registro foram demonstrados; a trajetória recusada mantém os saldos originais. Se qualquer efeito material estiver ausente, localizar o elo causal, registrar a falha e atacar esse elo na próxima onda. Se não for mensurável, declarar NAO_MEDIDO e não vender como completo.

`python -m unittest testes.test_cenario_causal -v` executa uma receita didática nova em SQLite temporário, com reabertura da autoridade entre fases, dois mutantes e controle de recusa. É uma prova do oráculo de cenário, não um sistema de logística real, benchmark, teste de toda escala nem substituto para revisão independente. No produto, use o mesmo princípio com a entrada pública e fonte de verdade reais. O revisor independentemente escolhe uma alternativa plausível e verifica a cadeia de consequências, não apenas repete a lista de PASS do autor.
