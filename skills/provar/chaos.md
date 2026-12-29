# Protocolo de Chaos Engineering Local (Anti-frágil)

Protocolo sob demanda para atacar mudanças críticas **localmente** antes da entrega (ou após correção), descobrindo onde o código aguenta e onde cede, e deixando testes permanentes de regressão.

## Regras invioláveis

1. **Chaos é 100% local:** nunca dispare requisições contra staging, produção ou APIs de parceiros. Simule falhas externas com mocks, fakes e fixtures.
2. **Código de produção somente-leitura durante o ataque:** esta etapa cria e executa **apenas testes, mocks, fixtures e o relatório**. Encontrar e corrigir são papéis separados; se um ataque derrubar o código, registre a falha e passe a correção para uma fatia própria.
3. **Dados 100% sintéticos:** jamais use dados reais de clientes, usuários ou produção nas fixtures.
4. **Proibido caos teatral:** não teste cenários impossíveis por construção só para inflar relatório, não declare falha quando o defeito está no mock/relógio, e nunca escreva asserção validando o comportamento bugado atual.

## Gate de linha de base

- Antes de atacar, rode a suíte existente relevante ao alvo.
- **Linha de base vermelha ou sem runner executável:** pare e reporte `NAO_MEDIDO` / bloqueio de baseline — não dá para distinguir defeito novo de ambiente quebrado.

## Catálogo de vetores (selecione só os aplicáveis ao diff)

Priorize por `impacto × probabilidade` usando a **criticidade de domínio** definida no plano/contrato (o que nunca pode corromper neste negócio: saldo/dinheiro, dados de saúde/LGPD, integridade de estoque/fila, controle de acesso):

1. **Fronteiras e tempo:** zero, negativo, inteiros extremos, coleção vazia/1/N+1, ano bissexto, fuso horário/DST, payload no limite e acima do limite.
2. **Nulos e ausência:** campo opcional omitido, `null` vs indefinido, objeto vazio, campo ausente em resposta externa.
3. **Dinheiro e precisão numérica:** arredondamento de centavos, soma de parcelas diferente do total, desconto `> 100%`, ponto flutuante (`0.1 + 0.2`).
4. **Dependências hostis:** API externa retornando `500`/`429`/timeout/JSON truncado/HTML inesperado, cache fora do ar, deadlock no banco, worker morrendo no meio da operação.
5. **Concorrência e idempotência:** mesma requisição duas vezes em paralelo, webhook duplicado/fora de ordem, job reprocessado, corrida entre cron e requisição HTTP.
6. **Payloads hostis:** strings gigantes, Unicode/emoji/bidi, payloads de injeção/HTML em texto livre, número como string, arquivo com extensão falsa.
7. **Estado inesperado e quebra de contrato:** enum fora do domínio, FK órfã, sessão expirada, transição de estado "impossível", mudança de tipo ou campo extra em API externa, página 2 vazia.

## Execução, classificação e triagem

- Escreva cada ataque afirmando o **comportamento correto esperado** (assim, se falhar agora, vira teste de regressão pronto após a correção).
- Limite o ciclo a no máximo **3 rodadas** (plano inicial + até 2 aprofundamentos).
- Classifique cada ataque com vocabulário fixo:
  - **`KILLED`** (defeito encontrado — o ataque quebrou o código): produza a **reprodução mínima** (menor entrada hostil que ainda quebra).
  - **`SURVIVED`** (código resistiu — resultado positivo válido): verifique se cobre uma lacuna real dos testes existentes.
  - **`INCONCLUSIVE`** (erro de mock/flaky/ambiente): corrija o teste até 2 vezes; se persistir, registre como `INCONCLUSIVE` (`NAO_MEDIDO`), nunca promova para `KILLED` nem `SURVIVED`.
- **Teste do advogado de defesa (defense-lawyer):** antes de cravar severidade (`critica`, `alta`, `media`, `baixa`), pergunte se existe contrato, ADR ou decisão explícita tornando aquele comportamento intencional. Se houver dúvida fundada, marque como `contestavel` separando fato de interpretação.

## Destino do arsenal

1. **`SURVIVED` que cobre lacuna real:** promova para a suíte permanente de regressão.
2. **`KILLED` em branch/PR ainda aberto:** mantenha o teste falhando como critério de aceite da correção (bloqueia entrega até corrigir).
3. **`KILLED` em código já entregue:** registre como defeito/Errata com teste isolado/marcado e dono explícito (nunca deixe CI vermelho sem dono nem relatório).
4. **`SURVIVED` redundante ou `INCONCLUSIVE`:** descarte — o arsenal não é acúmulo de ruído.
