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
   - **Alvo de qualidade por requisito material**: resultado observavel, origem/ID estavel e contraprova. Priorize atributos que afetam a missao; descreva fonte, estimulo, ambiente, artefato, resposta e medida para cenarios relevantes.
2. **ADR curta** (`templates/adr.md`): para decisao material, compare alternativas genuinas (incluindo a simples/atual), restricoes, custos de construir/manter e reversibilidade. Defina fronteiras, dados e interfaces antes de detalhar desenho.
3. **Fatias reversiveis**: quebre em passos pequenos, demonstraveis de ponta a ponta, com dependencias e rollback; cada desenho/fatia vincula os requisitos e ADRs pertinentes.
4. **Ficha duravel de tarefa** (`templates/ficha-tarefa.yaml`): defina identificador estavel, **chave de idempotencia** (como detectar se a fatia ja foi aplicada), entradas, saidas, dono dos arquivos e criterios de prova.
5. **Pre-mortem breve**: liste os 2 ou 3 modos de falha mais provaveis e qual prova captura cada um.
6. **Rastreio e entrega**: requisito -> desenho/fatia -> prova (positiva, negativa para invariantes criticos) e resultado real no alvo. Reavalie ADR/escopo quando a prova contradizer a hipotese. Nao feche requisito obrigatorio com FALHOU/NAO_MEDIDO.

Para decisoes materiais, leia [referencia de arquitetura e rastreio](referencias/arquitetura.md) sob demanda; ela inclui cenarios, fundamentos de computacao/matematica quando pertinentes e custo de ciclo de vida. Nao exija documentos ou multiplos agentes em mudanca simples.

## Regras de qualidade

- Nao planeje o que nao pode ser provado.
- Se uma suposicao for critica, transforme-a em pesquisa nivel 1/2 antes de congelar o plano.
- Prefira a menor mudanca que resolve o problema real, sem abstracao especulativa.

## Prova de pronto

- Contrato curto responde resultado, autoridade e efeito proibido.
- Cada requisito material tem alvo e prova vinculados; cada fatia tem criterio de aceite, rollback claro e idempotencia definida.
- Riscos principais tem contraprova planejada (`templates/prova.json`).
