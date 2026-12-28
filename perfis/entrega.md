# Contrato de Entrega

Contrato único para verificar e promover qualquer artefato antes de ativação ou uso real.
Independente de ambiente, máquina ou plataforma.

## Estados universais

| RC | Estado | Significado |
|---|---|---|
| `0` | `PASSOU` | A prova descrita executou e confirmou o comportamento nos mesmos bytes e destino. |
| `1` | `FALHOU` | Erro, regressão, contradição ou efeito proibido observado. Prevalece sobre lacunas. |
| `2` | `NAO_MEDIDO` | Sem ferramenta, observador, caso ou recibo válido. Promoção continua bloqueada. |

Nunca transforme `NAO_MEDIDO` em `PASSOU`.

## Não faça

- Não ative versão com evidência ausente ou recibo de outra revisão.
- Não publique, assine, apague dados ou altere permissões sem decisão explícita.
- Não confunda teste do método/mock com prova do artefato construído e instalado.
- Não descarte a versão anterior antes de validar abertura e rollback sobre cópia de dados efetivamente escritos pela versão nova, quando houver persistência em escopo.
- Quando recuperação e backup fizerem parte do contrato, prove restauração do backup em destino isolado com dados sintéticos e conferindo abertura, operações úteis e integridade; arquivo criado não prova restauração.

## Arquitetura e dados

- Separe regras de domínio, interface e adaptadores de sistema/plataforma.
- Defina entradas, saídas, donos de escrita e estratégia de volta antes dos testes.
- Escrita durável: valide tamanho, forma e versão antes de alocar; grave em arquivo temporário no mesmo volume, faça `fsync`, troque atomicamente e retenha a geração anterior.
- Para SQLite: use API de backup (incluindo WAL confirmado), migre em transação explícita com versão e integridade referencial. Sem migração segura, abra em somente leitura.
- Dependência opcional de rede exige consentimento separado e estado utilizável offline.

## Isolamento de testes

- Cada caso usa diretório temporário exclusivo com dados sintéticos e testemunha.
- Nunca use diretórios pessoais do usuário, cofres, `.env` ou dados reais nos testes.
- Verifique ao final que variáveis de ambiente e caches de temporários voltaram ao estado anterior.

## Acessibilidade e desempenho

- Acessibilidade: operável por teclado e ponteiro em `100%` e `150%`, contraste mínimo `4,5:1` (texto) e `3:1` (controles/foco), foco visível e movimento reduzido respeitado.
- Desempenho: fixe limites antes de medir (abertura útil em ms, memória privada em MiB, CPU ociosa em %, pior intervalo entre quadros em ms). Execute referência e candidato em pelo menos 3 rodadas e compare mediana e pior valor.

## Empacotamento e evidência

- Separe construir, verificar e autorizar publicação.
- Registre: destino (SO/arquitetura), revisão exata, comando reduzido, código de saída (`0`/`1`/`2`), início/fim em UTC, SHA-256 dos bytes entregues, contagem de casos e evidência reduzida.
- Nunca registre segredos, credenciais, tokens, chaves privadas ou caminhos privados do dono.
- O autor não aprova a própria entrega; revisão independente repete as contraprovas.

## Privacidade e rede

- Afirmação de funcionamento offline só vale com execução sem rede e verificação de processo e filhos durante toda a janela.
- Ativos de terceiros registram origem, licença e SHA-256.
