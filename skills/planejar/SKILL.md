---
name: planejar
description: Use ao planejar mudanca media ou grande; fecha contrato curto (resultado, autoridade, efeito proibido), ADRs, fatias reversiveis e ficha duravel de tarefa.
---

# Planejar

## Quando usar

- Inicio de mudanca media ou grande, arquitetura nova ou refatoracao com impacto em dados/contratos.
- Antes de delegar trabalho para workers ou abrir multiplas frentes paralelas.

## Quando NAO usar

- Correcao trivial de uma linha ou pergunta direta de leitura.
- Quando um plano detalhado ja existe e so falta executar a proxima fatia aprovada.

## Fluxo

0. **Triagem pre-construcao (`assess`, para ideia ou investimento novo)**: quando o pedido ainda e uma ideia aberta ou frente nova, passe por `entrada -> pesquisa primaria -> definicao -> veredito` (`go`, `esclarecer` ou `descartar`) antes de abrir codigo. Parar com motivo documentado e resultado util.
1. **Detectar antes de perguntar**: leia codigo, linters, loggers, testes e padroes existentes no repositorio e proponha-os como resposta recomendada — nunca canonize silenciosamente um padrao detectado sem confirmar quando houver escolha aberta.
2. **Contrato curto** (modelo Lauren/Miessler — `templates/contrato.md`):
   - **Resultado esperado**: o que precisa existir ao final, mensuravel.
   - **Autoridade**: o que o agente pode decidir sozinho e o que exige aprovacao humana.
   - **Efeito proibido e criticidade de dominio**: o que nao pode acontecer nem corromper em hipotese alguma (dinheiro, dados pessoais/LGPD, integridade de estado, segredos, contrato publico) — isso ancora severidade em `revisar` e `chaos`.
   - **Rigor seletivo por subsistema (`system_overrides`)**: mantenha o projeto leve por padrao e eleve rigor/provas bloqueantes apenas nos subsistemas criticos (ex.: persistencia/save, seguranca, contrato publico), distinguindo o que bloqueia do que apenas alerta.
3. **ADR curta e mapa de arquitetura** (`templates/adr.md`): registre decisoes arquiteturais que mudam o futuro do projeto, incluindo alternativas descartadas e trade-offs. Considere manter a solucao atual como alternativa quando viavel. Quando houver principios e metas do produto, indique qual criterio distingue as alternativas (inclusive manter o estado atual) e explicite conflitos sem inventar prioridades. Quando houver novos servicos, integracoes ou fluxo de dados sensiveis, registre tambem um **mapa curto de arquitetura** (componentes, fluxos de dados, fronteiras de confianca e dependencias externas).
   - Se duas solucoes disputam uma fronteira, contrato, tratamento de falha ou compra, consulte, **se util**, o [catalogo de arquitetura](../../docs/repertorio/arquitetura/catalogo.md) e prove o caso que as distingue. Nao cria gate adicional.
4. **Fatias reversiveis**: quebre em passos pequenos que deixem o repositorio funcional e passivel de rollback limpo a cada fatia.
5. **Ficha duravel de tarefa** (`templates/ficha-tarefa.json`, lida por `engstack.py memoria tarefa ler`): preencha `tarefa` (identificador estavel), `objetivo` (resultado verificavel), `restricao` (dono dos arquivos, intocaveis, rollback e criterios de prova), `base_git` (SHA da base), `estado` (inicial `pendente`; aceitos `pendente`, `em_andamento`, `bloqueada`, `concluida`, `falhou` e `cancelada`), `proxima_acao`, `efeitos_realizados` (lista do que ja foi feito) e a **chave de idempotencia** em `idempotencia` (como detectar se a fatia ja foi aplicada). Entradas e saidas nao cabem nessa ficha: registre-as no contrato ou na `restricao`.
6. **Pre-mortem breve**: liste os 2 ou 3 modos de falha mais provaveis e qual prova captura cada um (incluindo blocos aplicaveis de `skills/seguranca/prontidao.md`).

## Plano vago ou plano que se confere

| Vago | Da para conferir | O que mudou |
|---|---|---|
| "Melhorar a busca" | "Buscar `botão` encontra a nota que diz `botões`; as 20 perguntas atuais continuam certas" | resultado observavel e o que nao pode piorar |
| "Migrar o banco" em uma fatia | copiar, conferir contagem, trocar leitura, observar, so entao remover | cada passo volta atras sozinho |
| "Cuidar da seguranca" | "Efeito proibido: o arquivo do cliente sair desta maquina, inclusive em log" | proibicao que alguem consegue violar e notar |

**Leia o pedido em tres partes.** "Quero algo como a tela do banco X, sem mexer no login": objetivo e a facilidade, `X` e exemplo, o login e limite. Copiar `X` ou parar nele erra o pedido.

## Regras de qualidade

- Nao planeje o que nao pode ser provado. Ligue cada requisito material a uma fatia, efeito observavel e prova correspondente; prova declarada nao equivale a prova executada com recibo conferido por `proof verify`.
- Se uma suposicao for critica, transforme-a em pesquisa nivel 1/2 antes de congelar o plano.
- Prefira a menor mudanca que resolve o problema real, sem abstracao especulativa.

## Prova de pronto

- Contrato curto responde resultado, autoridade e efeito proibido.
- Cada fatia tem criterio de aceite, rollback claro e idempotencia definida.
- Riscos principais tem contraprova planejada (`templates/prova.json`).
- Se mudar um requisito, contrato ou dependencia material, confronte o plano anterior com o uso atual. Revalide os efeitos atingidos, inclusive pelas fatias que os consomem, sem repetir automaticamente a acao original.
  Preserve o trabalho independente indicando por que a prova ainda se aplica. Se uma relacao relevante ficou fora do plano ou nao foi conferida, registre esse limite; ausencia de vinculo nao prova independencia.
