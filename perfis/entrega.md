# Contrato de Entrega

Contrato único para verificar e promover qualquer artefato antes de ativação ou uso real.
Independente de ambiente, máquina ou plataforma nos critérios; a identidade de bytes de ZIP é reprodutível só por sistema operacional (ver Empacotamento).

## Estados universais

| RC | Estado | Significado |
|---|---|---|
| `0` | `PASSOU` | A prova descrita executou e confirmou o comportamento nos mesmos bytes e destino. |
| `1` | `FALHOU` | Erro, regressão, contradição ou efeito proibido observado. Prevalece sobre lacunas. |
| `2` | `NAO_MEDIDO` | Sem ferramenta, observador, caso ou recibo válido. Promoção continua bloqueada. |

Esta tabela é das ferramentas de prova. Um programa comum que sai com `2` costuma estar dizendo "uso inválido": leia a mensagem antes de traduzir para `NAO_MEDIDO`.

Nunca transforme `NAO_MEDIDO` em `PASSOU`.

**Portão real de entrega da casa:** `check` + testes reais + revisão independente/sandbox. O subcomando `proof` permanece apenas como utilitário experimental/opcional por retrocompatibilidade — não é portão de segurança nem passo padrão.

## Não faça

- Não ative versão com evidência ausente ou recibo de outra revisão.
- Não assine, apague dados nem altere permissões sem decisão explícita. Commit, PR, tag e publicação seguem a autonomia escrita no `AGENTS.md` do projeto; sem ela, entregue a mudança pronta e pergunte.
- Não confunda teste do método/mock com prova do artefato construído e instalado.
- Não descarte a versão anterior antes de validar abertura e rollback sobre cópia de dados efetivamente escritos pela versão nova, quando houver persistência em escopo.
- Quando recuperação e backup fizerem parte do contrato, prove restauração do backup em destino isolado com dados sintéticos e conferindo abertura, operações úteis e integridade; arquivo criado não prova restauração.

## Arquitetura e dados

Para decisões relevantes de persistência, formato de troca, migração ou sincronização, consulte (se útil) o [repertório de dados](../docs/repertorio/dados/catalogo-dados.md). É uma referência por invariante, perda aceitável e custo operacional, não um gate geral nem uma lista obrigatória de dependências.

- Separe regras de domínio, interface e adaptadores de sistema/plataforma.
- Defina entradas, saídas, donos de escrita e estratégia de volta antes dos testes.
- Se a origem deve permanecer intacta e o destino é gravável, avalie sua identidade efetiva, não só os nomes. Prove rejeição ou ausência do efeito proibido quando origem e destino são a mesma referência ou aliases pertinentes ao alvo; teste também caminhos realmente distintos. A comparação prévia de identidade não é proteção completa contra alterações concorrentes. [Exemplos](../docs/provas/origem-e-medicao.md).
- Em estado persistente, distinga dados autoritativos de cache/derivados e declare quais ações podem escrever cada um. Prove que retirar/recriar cache ou consultar/selecionar sem confirmar não altera dados duráveis fora do efeito contratado. Se houver escritores ou revisões simultâneas, exercite comando sobre vista antiga: preserve alterações não relacionadas e recuse/reconcilie conflito, sem sobrescrever o estado inteiro por conveniência.
- Escrita durável: valide tamanho, forma e versão antes de alocar; grave em arquivo temporário no mesmo volume, faça `fsync`, troque atomicamente e retenha a geração anterior.
- Para SQLite com WAL e mais de uma conexão, registre a versão da biblioteca e confira os [avisos](https://sqlite.org/wal.html): há defeito raro de corrupção da 3.7.0 até a 3.51.2 (corrigido também na 3.44.6 e na 3.50.7). O `doctor` diz se a sua está na faixa.
- Para SQLite: use API de backup (incluindo WAL confirmado), migre em transação explícita com versão e integridade referencial. Sem migração segura, abra em somente leitura.
- Dependência opcional de rede exige consentimento separado e estado utilizável offline.

## Isolamento de testes

- Cada caso usa diretório temporário exclusivo com dados sintéticos e testemunha.
- Nunca use diretórios pessoais do usuário, cofres, `.env` ou dados reais nos testes.
- Verifique ao final que variáveis de ambiente e caches de temporários voltaram ao estado anterior.
- Teste pulado (skip) conta como `NAO_MEDIDO` naquele sistema operacional, nunca como `PASSOU`.

## Acessibilidade e desempenho

- Acessibilidade: operável por teclado e ponteiro em `100%`, `150%` e `200%` da escala do sistema (web: ver o perfil), contraste mínimo `4,5:1` (texto), `3:1` (texto grande) e `3:1` (controles/foco), foco visível e movimento reduzido respeitado.
  - Se a interface compõe estados (seleção, destaque, camada, fotografia, tema) ou reconstrói controles, prove o caso combinado no render real e na jornada de entrada: amostre tinta e fundo adjacentes após composição; inclua efeitos acumulados e limite efetivo de repetições; durante reflow/recriação, conserve o foco no mesmo controle lógico ou no substituto justificável e comprove sua próxima ação por teclado. Se estado depende da geometria que ele próprio altera (indicadores, paginação, barras), prove convergência e ausência de oscilação após render, observando estado e dimensões em sucessivos frames. Tokens isolados e telas abertas já em cada tamanho não provam esses efeitos. [Receita e contraprovas](../docs/provas/estados-compostos.md).
- Desempenho: fixe limites antes de medir (abertura útil em ms, memória privada em MiB, CPU ociosa em %, pior intervalo entre quadros em ms). Execute referência e candidato em pelo menos 3 rodadas e compare mediana e pior valor.

Para investigar gargalos, caudas de latência, regressões e custo por tarefa útil, consulte opcionalmente o [repertório contextual de desempenho](../docs/repertorio/desempenho/catalogo.md). Escolha medições pertinentes ao alvo; os ensaios sintéticos não qualificam desempenho de outro artefato ou dispositivo.

## Empacotamento e evidência

Quando houver promessa de suporte a um destino, separe as evidências:

| Etapa | Prova no SO/arquitetura prometidos |
| --- | --- |
| Descoberta | Caminho de ferramenta localizado (arquivo); execução ainda `NAO_MEDIDO`. |
| Construção | Build da revisão exata e pacote produzido; sem inferir instalação. |
| Transferência | Confira SHA-256 dos bytes do pacote no destino; não recompile como substituto. |
| Inicialização | Abra/instale o pacote exato em ambiente descartável autorizado. |
| Efeito | Acione a tarefa central por entrada pública, confira o resultado; reabra e confira persistência quando aplicável. |

Registre `PASSOU`, `FALHOU` ou `NAO_MEDIDO` por etapa e por alvo; não
empreste sucesso de outro SO, de uma simulação ou de uma bancada genérica.
Teste também a falha esperada (ex.: recurso ausente). Sem evidência de
execução e efeito, não anuncie produto utilizável naquele destino.

- Quando determinismo ou compatibilidade de formato forem requisitos, reconstrua a mesma revisão em diretórios limpos variando condições relevantes (ex.: fuso, locale, ordem). Compare SHA-256 dos bytes, inventário/conteúdo decodificado e invariantes do formato por leitura independente do fluxo de gravação; explicite campos excluídos. Identidade de bytes não prova conteúdo correto; equivalência semântica não prova reprodutibilidade. Exemplos sintéticos de contraprovas de estado e ZIP: `python -m unittest discover -s docs/provas/exemplos -p test_contrato_entrega.py -v`.
- Para documento ou relatório publicado, confira no artefato final tanto o render inspecionado quanto o conteúdo extraído, a ordem e a estrutura/associações semânticas (quando prometidas), usando consumidor pertinente e independente do gerador. Aparência ou pixels idênticos não provam equivalência. Confronte palavras, relações e valores com a fonte autorizada e teste contraprova que mantém aparência ou formato mas perde efeito. Sem consumidor/alvo, declare a camada não medida; extração e tags não certificam acessibilidade por si sós. [Ensaio opcional](../docs/provas/documento-estrutura.md).
- Separe construir, verificar e autorizar publicação.
- O ZIP é reprodutível por sistema operacional, não entre sistemas: o cabeçalho grava `create_system` conforme o SO, e a comparação vale só na mesma máquina.
- Registre: destino (SO/arquitetura), revisão exata, comando reduzido, código de saída (`0`/`1`/`2`), início/fim em UTC, SHA-256 dos bytes entregues, contagem de casos e evidência reduzida.
- Nunca registre segredos, credenciais, tokens, chaves privadas ou caminhos privados do dono.
- O autor não aprova a própria entrega; revisão independente repete as contraprovas.

## Privacidade e rede

Conferência manual: sem verificador no núcleo; item não feito sai como NAO_MEDIDO.

- Afirmação de funcionamento offline só vale com execução sem rede e verificação de processo e filhos durante toda a janela.
- Ativos de terceiros registram origem, licença e SHA-256.
