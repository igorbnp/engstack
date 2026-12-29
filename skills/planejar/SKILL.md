---
name: planejar
description: Fecha contrato curto (resultado, autoridade, efeito proibido), ADRs, fatias reversiveis e ficha duravel de tarefa.
---

# Planejar

## Quando usar

- Inicio de mudanca media ou grande, arquitetura nova ou refatoracao com impacto em dados/contratos.
- Antes de delegar trabalho para workers ou abrir multiplas frentes paralelas.

## Quando NAO usar

- Correcao trivial de uma linha ou pergunta direta de leitura.
- Quando um plano detalhado ja existe e so falta executar a proxima fatia aprovada.

## Fluxo

1. **Contrato curto** (modelo Lauren/Miessler — `templates/contrato.md`):
   - **Resultado esperado**: o que precisa existir ao final, mensuravel.
   - **Autoridade**: o que o agente pode decidir sozinho e o que exige aprovacao humana.
   - **Efeito proibido**: o que nao pode acontecer em hipotese alguma (perda de dados, exposicao de segredo, quebra de contrato publico).
2. **ADR curta** (`templates/adr.md`): registre decisoes arquiteturais que mudam o futuro do projeto, incluindo alternativas descartadas e trade-offs. Considere manter a solucao atual como alternativa quando viavel. Quando houver principios e metas do produto, indique qual criterio distingue as alternativas (inclusive manter o estado atual) e explicite conflitos sem inventar prioridades.
   - Se duas solucoes disputam uma fronteira, contrato, tratamento de falha ou compra, consulte, **se util**, o [catalogo de arquitetura](../../docs/repertorio/arquitetura/catalogo.md) e prove o caso que as distingue. Nao cria gate adicional.
3. **Fatias reversiveis**: quebre em passos pequenos que deixem o repositorio funcional e passivel de rollback limpo a cada fatia.
4. **Ficha duravel de tarefa** (`templates/ficha-tarefa.yaml`): defina identificador estavel, **chave de idempotencia** (como detectar se a fatia ja foi aplicada), entradas, saidas, dono dos arquivos e criterios de prova.
5. **Pre-mortem breve**: liste os 2 ou 3 modos de falha mais provaveis e qual prova captura cada um.

## Regras de qualidade

- Nao planeje o que nao pode ser provado. Ligue cada requisito material a uma fatia, efeito observavel e prova correspondente; prova declarada nao equivale a prova executada com recibo conferido por `proof verify`.
- Se uma suposicao for critica, transforme-a em pesquisa nivel 1/2 antes de congelar o plano.
- Prefira a menor mudanca que resolve o problema real, sem abstracao especulativa.

## Prova de pronto

- Contrato curto responde resultado, autoridade e efeito proibido.
- Cada fatia tem criterio de aceite, rollback claro e idempotencia definida.
- Riscos principais tem contraprova planejada (`templates/prova.json`).
