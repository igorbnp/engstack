---
name: revisar
description: Revisao adversarial em contexto limpo, auditoria em fases com achados reproduziveis e discordancia com prova.
---

# Revisar

## Quando usar

- Antes de integrar mudancas de risco medio ou alto.
- Auditorias de seguranca, arquitetura, qualidade ou regressao (padrao `cloudflare/security-audit-skill`).

## Quando NAO usar

- Como carimbo do proprio autor: quem escreveu o codigo **nao** pode ser o unico revisor independente.

## Principio central

**Discorde com prova.** Aponte defeitos reais, premissas quebradas ou riscos concretos com evidencia minima reproduzivel e alternativa mais segura. Elogios vagos nao sao revisao.

## Fluxo (em fases)

1. **Contexto limpo**: comece pelo diff/codigo final, contrato e criterios de aceite — nao pelo otimismo do autor.
2. **Fase 1 — Superficie e fronteiras**: mapeie entradas nao confiaveis, permissoes, acesso a disco/rede, segredos e migracoes de dados.
3. **Fase 2 — Logica e casos de borda**: procure falsos positivos em testes, estados impossiveis, race conditions, tratamento de erro silencioso e violacoes de idempotencia.
4. **Fase 3 — Reproducao**: transforme cada suspeita em **achado reproduzivel** (arquivo, linha, passos de reproducao, impacto real, severidade `critica|alta|media|baixa`).
5. **Fase 4 — Validacao de cobertura**: verifique se existe contraprova negativa (o teste realmente falha quando o bug volta?).
6. **Registre com `templates/revisao.md`**: separe bloqueadores de sugestoes opcionais.

## Auditoria completa dentro de escopo explicito

- Antes de investigar, fixe revisao, alvo, contrato, fronteiras permitidas, exclusoes e regra de parada. Construa o inventario de fluxos/componentes/arquivos afetados, dependencias, dados/estado, perfis e destinos relevantes; indique desconhecidos. Comece em leitura, preserve evidencias e lotes isolados.
- Para cada item declare observacao esperada, prova concreta, resultado PASSOU/FALHOU/NAO_MEDIDO e lacuna. Veja o diff inteiro atribuido e o contexto necessario; examine requisitos reais do uso, falhas e recuperacao, testes, acessibilidade/desempenho quando aplicaveis. Nao confunda leitura, teste simulado e evidencia do destino real.
- Feche com a matriz em `templates/revisao.md`: totais por estado e denominador de itens identificados, exclusoes e riscos residuais; denominador desconhecido nunca e cobertura total. Lacunas criticas ou bloqueadores nao desaparecem por media, teste verde ou voto.

## Discordancia com evidencia e decisao

1. Explicite a premissa ou proposta, fato reproduzivel, impacto no objetivo e alternativa com custo/beneficio. Separe observacao, inferencia, risco ainda NAO_MEDIDO e preferencia de estilo.
2. Discorde antes de mudar; apresente o caminho validavel e a contraprova que poderia mudar sua opiniao. Responda ao argumento do outro lado em vez de repetir conviccao.
3. Se persistir divergencia material, registre a decisao e autoridade responsavel (ADR quando estrutural), razao, risco residual e condicao de reabertura. Respeite a preferencia informada e a decisao autorizada, sem carimbar falha ou executar acao fora de escopo. Falhas/ausencias de prova irreconciliaveis continuam explicitas; sinalize bloqueio, nao mude o criterio para aprovar.

## Prova de pronto

- Todo achado bloqueador traz evidencia e passos para reproduzir (nunca "talvez falhe").
- Diferenca clara entre defeito real, risco teorico e preferencia de estilo.
- Veredito explicito: `APROVADO`, `AJUSTAR` ou `REPROVADO` (com o que ficou `NAO_MEDIDO`).
