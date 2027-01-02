# Dimensoes da auditoria completa

Carregue este detalhe só quando o pedido for de auditoria completa (`--escopo completo`).
Auditoria pequena ou delimitada usa `--escopo delimitado` (padrão) e fecha dentro do
escopo declarado; ela não pode ser apresentada como auditoria completa da casa.

## Regra de fechamento

- **Cobertura não é sucesso.** Resultado de teste, achados e veredito do projeto são
  medidos separadamente do que foi examinado.
- Para fechar como `# Auditoria completa`, cada dimensão abaixo precisa de uma linha
  `DIMENSAO | id | coberto, excluido ou NAO_MEDIDO | prova ou motivo concreto` nas
  respostas, proveniente de uma parte do plano (arquivo, geral ou manual).
- `coberto` exige evidência do que foi conferido (arquivo/linha, comando/resultado ou
  observação real). `excluido` exige motivo concreto e verificado de não aplicabilidade;
  "não se aplica" ou alegação vaga não conta. `NAO_MEDIDO` registra a medição que falta e
  obriga o relatório a sair `PARCIAL`, com o buraco rastreável.
- Ausência de linha, resposta inválida, `NAO_MEDIDO`, exclusão sem motivo concreto ou
  medição de testes ausente/sem casos deixam o título `# Auditoria parcial`.
- Não presuma serviço, produto, banco ou dependência externa. A dimensão de
  infraestrutura/serviços/rotinas/recuperação só existe se o alvo a tiver; se não houver,
  registre a exclusão com o motivo concreto conferido. O núcleo continua portátil e
  offline, sem ferramenta nova obrigatória.

## As dimensões universais

| id | O que verificar | Exemplo de prova ou exclusão |
| --- | --- | --- |
| `objetivo-ideia` | Pedido lido inteiro, objetivo real atendido, exemplo não virou limite. | Trechos do pedido confrontados com o resultado e a prova. |
| `arquitetura` | Fronteiras, decisões, alternativas, trade-offs e o que mudaria a escolha. | ADR/plano e contraprova ou comparação com a prática atual. |
| `codigo-bugs-causas-analogas` | Defeitos funcionais, causa raiz e casos equivalentes corrigidos de forma transversal. | Arquivo:linha, reprodução e busca dos análogos. |
| `enxugamento` | Duplicação, código morto, complexidade e custo de manter. | Inventário com uso e comparação antes/depois. |
| `skills` | Skills existentes cobrem o caso, não se sobrepõem nem faltam; detalhes sob demanda. | Rota e leitura das skills pertinentes. |
| `memoria-contexto` | Decisões e contexto chegam na fonte que todos leem, sem depender de lembrar. | Nota/arquivo e regra ou mecanismo correspondente. |
| `ferramentas` | Ferramentas e comandos existem, funcionam e têm uso real; sem ferramenta nova sem motivo. | Comando executado e efeito observado. |
| `tokens-cache-custo` | Abertura, contexto, cache e custo medidos, não estimados como certeza. | Medição ou relato `NAO_MEDIDO` explícito. |
| `orquestracao-retrabalho` | Papéis, delegação, autorizações e retrabalho avaliados com prova. | Registro de execução e contagem de retrabalho. |
| `uso-real` | Alguém usa de verdade, onde falha e o que pede de novo. | Registro real autorizado ou `NAO_MEDIDO` se não houver medição. |
| `pesquisa-alternativas` | Fontes, alternativas e contraprova foram confrontadas antes da decisão. | Fonte citada e alternativa descartada com motivo. |
| `desempenho-recursos` | Tempo, memória e recursos medidos no ambiente alvo. | Medição no alvo ou `NAO_MEDIDO` com o ambiente ausente. |
| `controles-defensivos` | Segurança, permissões, segredos, dados e falha segura; sem sondagem nem exposição. | Teste negativo/positivo e caminho de erro seguro. |
| `infraestrutura-servicos-rotinas-recuperacao` | Serviços, rotinas, cópia e recuperação; se não houver, excluir com motivo verificado. | Inventário ou exclusão justificada por arquivos conferidos. |
| `ponta-a-ponta` | Fluxo real do pedido ao efeito, inclusive falha, retorno e o que se perde. | Execução pelo caminho do usuário ou `NAO_MEDIDO`. |
| `o-que-falta` | Lacunas, ausências e o que deveria existir e não existe. | Lista de peças/falhas ausentes com evidência. |

## Testes e partes manuais

- `--testes` roda uma vez, sem shell, e grava código e `situacao` (`PASSOU`, `FALHOU`,
  `SEM_CASOS` ou `NAO_MEDIDO`). Código 5 ou saída de zero casos é `SEM_CASOS`, não sucesso;
  falha de teste é medição real e não esconde cobertura ausente. Em auditoria completa,
  ausência de medição, `NAO_MEDIDO` ou `SEM_CASOS` deixa o relatório `PARCIAL`.
- O prompt `geral-dimensoes` é criado só no escopo completo e não altera os prompts das
  partes de arquivo. Para áreas fora dos arquivos, some uma parte manual em `plano.json`
  (`partes`) e grave a resposta em `respostas/<parte>.md` com linhas `PECA`/`NADA` e
  `DIMENSAO` conforme o formato.
