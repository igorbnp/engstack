---
name: revisar
description: Revisao adversarial de uma mudanca em contexto limpo, em fases, com achados reproduziveis e discordancia com prova.
---

# Revisar

## Quando usar

- Antes de integrar qualquer mudanca; o projeto so pode dispensar risco baixo (regra unica no `AGENTS.md`).
- Revisao de seguranca, arquitetura, qualidade ou regressao de uma mudanca (padrao `cloudflare/security-audit-skill`).

Projeto, sistema ou processo inteiro: use [auditar](../auditar/SKILL.md).

## Quando NAO usar

- Como carimbo do proprio autor: quem escreveu o codigo **nao** pode ser o unico revisor independente.

## Principio central

**Discorde com prova.** Aponte defeitos reais, premissas quebradas ou riscos concretos com evidencia minima reproduzivel e alternativa mais segura. Elogios vagos nao sao revisao.

| Achado fraco | Achado que da para agir |
|---|---|
| "O tratamento de erro pode melhorar" | "`salvar()` engole `OSError` na linha 88: com o disco cheio, a tela diz 'salvo' e o arquivo nao existe" |
| "Falta teste" | "Troquei `>` por `>=` no limite de desconto e a suite continuou verde" |
| "Acho a API confusa" | "Dois chamadores passam os argumentos invertidos (a.py:12, b.py:40); nomear os parametros resolve" (sugestao, nao bloqueio) |

Os casos ilustram a forma do achado, nao o que procurar.

## Fluxo (em fases)

1. **Contexto limpo**: comece pelo diff/codigo final, contrato e criterios de aceite — nao pelo otimismo do autor. Confronte a mudanca com os criterios das skills aplicaveis e, quando houver, com os principios e metas do produto definidos ou referenciados no `AGENTS.md`.
2. **Fase 1 — Superficie e fronteiras**: mapeie entradas nao confiaveis, permissoes, acesso a disco/rede, segredos, custos e migracoes de dados. Em auditoria, declare denominador, itens examinados, exclusoes e risco residual; nao generalize amostra para todo o alvo. Quando tocar servico, web, producao ou dados pessoais, aplique apenas os blocos pertinentes de [prontidao.md](../seguranca/prontidao.md).
3. **Fase 2 — Logica e casos de borda**: procure falsos positivos em testes, estados impossiveis, race conditions, tratamento de erro silencioso e violacoes de idempotencia. Em pontos criticos, acione o protocolo local de [chaos.md](../provar/chaos.md).
4. **Fase 3 — Reproducao e teste do advogado de defesa**: transforme cada suspeita em **achado reproduzivel** (arquivo, linha, passos de reproducao, impacto real, severidade `critica|alta|media|baixa` ancorada na criticidade de dominio). Antes de fechar um bloqueador, verifique se ha contrato/ADR que torne o comportamento intencional; se houver duvida fundada, marque como `contestavel` separando fato de interpretacao.
5. **Fase 4 — Validacao de cobertura**: verifique se existe contraprova negativa (o teste realmente falha quando o bug volta?).
6. **Registre com `templates/revisao.md`**: separe bloqueadores de sugestoes opcionais e liste blocos `NAO_MEDIDO`.

## Revisao de PRs (2 camadas)

- **Camada 1 (mecanica, antes de opinar)**: rode a suite de testes nos SOs suportados (ex.: Linux + Windows), `engstack check --repo .`, `git diff --check` e verifique higiene (sem pastas de diario/laboratorio com hashes ausentes no repositorio publico).
- **Camada 2 (merito independente)**: revisor distinto do autor avalia fronteira de escopo, anti-bloat e reproduz bloqueadores com contraprova executavel. Em PRs de skills ou metodo, verifique fronteira entre skills para nao duplicar nem absorver responsabilidade de outra skill.
- **Ciclo assincrono**: comentarios de revisao ficam no fio do PR; apos ajustes ou discordancia tecnica fundamentada, o autor marca `PRONTO_PARA_REVISAO` com o novo SHA. Merge final segue a autonomia definida pelo projeto; sem definicao, e do mantenedor.

**Selecao de evidencia conforme a alegacao do PR**

| Evidencia | Quando usar | Quando dispensar |
| --- | --- | --- |
| Pesquisa previa | API mutavel, decisao estrutural, skill/metodo novo ou risco medio/alto | Fato local simples e reversivel |
| Teste A/B cego | Preferencia subjetiva ou vies ao julgar prompts, modelos ou estrategias de agente | Oraculo objetivo |
| Benchmark pareado | Reducao de custo, latencia, memoria ou tokens, ou ganho de vazao | Correcao funcional sem alegacao de desempenho |
| Perturbacao localizada de predicado em copia isolada | Predicado critico alterado, teste removido ou suspeito de tautologia | Docs, renome simples ou defeito ja discriminado por RED→GREEN real |

- Evidencia ausente so bloqueia se impedir verificar o aceite ou um risco concreto. Fora disso, e sugestao opcional. Em PRs de IA, confira dependencia alucinada, erro silenciado e assercao enfraquecida.
- Passagem cega confere conclusoes da pesquisa, revisao independente busca defeitos no diff e A/B cego compara alternativas sem revelar autoria ou modelo.

## Ciclos iterativos (quando o risco justifica)

- Fixe hipótese, escopo, meta observável, contraprova, orçamento e regra de parada.
- Faça rodadas curtas: procurar, reproduzir, corrigir, retestar com revisor distinto. Para carga, declare cenário, limites e baseline.
- Classifique severidade e bloqueio; achado confirmado bloqueante impede promoção até correção/reteste no SHA novo ou decisão explícita de escopo/risco pelo mantenedor. Omitir achado nunca o resolve.
- Pare por meta atingida, orçamento ou ausência de progresso; reporte riscos residuais e `NAO_MEDIDO`. Não simule aprovação por preencher um formulário.
- Quando houver comparação de alternativas/versões, use [contrato de ciclo](../../docs/provas/ciclo-contrato.md): preserve a melhor referência, gates não compensáveis, comparação sob os mesmos casos/alvo, deltas materiais e limites cumulativos; uma nova tentativa não substitui o campeão sem benefício demonstrado.

## Prova de pronto

- Todo achado bloqueador traz evidencia e passos para reproduzir (nunca "talvez falhe").
- Diferenca clara entre defeito real, risco teorico e preferencia de estilo.
- Em mudancas com tela, interface, jogo ou cena 2D/3D, a aprovacao exige teste pratico e inspecao visual real conforme [prova-pratica-visual.md](../../docs/provas/prova-pratica-visual.md) (ou `NAO_MEDIDO` explicito para a camada visual quando o ambiente nao puder renderizar).
- Veredito explicito: `APROVADO`, `AJUSTAR` ou `REPROVADO` (com o que ficou `NAO_MEDIDO`).
