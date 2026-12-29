---
name: otimizar-ia
description: Hill-climbing cientifico de IA local (1 variavel, controles intercalados, teto de memoria, gate de contexto longo) e destilacao de sessao.
---

# Otimizar IA

## Quando usar

- Ajuste de modelos locais, quantizacao, parametros de inferencia, prompts ou destilacao de fluxos bem-sucedidos para modelo menor/local.

## Quando NAO usar

- Ajuste de codigo comum sem modelo/inferencia envolvido.
- Otimizacao no escuro sem metrica de linha de base nem avaliacao de qualidade.

## Fluxo 1 — Hill-climbing cientifico (`inference-optimisation-skill`)

1. **Linha de base medida**: registre hardware, versao do runtime, tamanho de contexto, memoria (VRAM/RAM), latencia, throughput e qualidade atual.
2. **1 variavel por vez**: mude apenas um parametro por experimento (ex.: batch, contexto, quantizacao, flags de kernel, temperatura).
3. **Controles intercalados**: intercale repeticoes da configuracao de referencia (`A - B - A - B`) para isolar variacao termica, cache frio ou carga do sistema.
4. **Teto de memoria**: defina limite rigido de RAM/VRAM antes do teste; ultrapassou o teto ou provocou swap severo, descarte a variante.
5. **Gate de contexto longo**: antes de promover qualquer otimizacao de velocidade, teste qualidade e latencia em contexto longo representativo (nao apenas prompt curto).
6. **Decisao documentada**: promova somente ganhos acima do ruido que passam no gate de qualidade e memoria.

## Fluxo 2 — Destilacao de sessao boa (`skill-distill`)

1. Selecione uma sessao comprovadamente boa (`proof` verde e baixo retrabalho).
2. Remova passos mortos, tentativas descartadas e dados pessoais/segredos.
3. Extraia apenas: pre-condicoes, sequencia minima de decisoes, padroes reutilizaveis e criterios de parada.
4. Teste a receita compacta no **modelo local/barato** em casos novos (fora da sessao original) e compare taxa de sucesso.

## Fluxo 3 — Higiene de contexto, regras e execucoes longas

1. **Poda de regras obsoletas**: ao trocar de geracao de modelo, revise instrucoes defensivas antigas em `AGENTS.md`/prompts removendo uma de cada vez em casos pareados — regras criadas para contornar limites antigos frequentemente degradam modelos novos.
2. **Teto de contexto e degrau de custo**: conte tokens antes de despejar repositorios ou logs grandes (ex.: degrau de preco em janelas longas); exclua primeiro lockfiles, codigo gerado, fixtures de teste, builds e minificados.
3. **Execucoes longas/persistentes**: rode apenas em branch ou clone isolado, com teto de custo/tempo e **linha de chegada verificavel por teste** (nunca instrucao aberta sem oraculo). Exija registro das tentativas para aproveitar a evidencia em caso de falha.

## Prova de pronto

- Tabela com baseline, variavel alterada, controles intercalados, pico de memoria e resultado no gate de contexto longo.
- Cobertura documental nao demonstra competencia. Ganho causal de metodo/modelo exige comparacao controlada em tarefas ineditas, mesmo criterio de aceite e avaliacao independente.
- Qualquer ganho reportado sem execucao comparavel fica marcado como `NAO_MEDIDO`.
- Receita destilada validada em ao menos um caso novo no modelo alvo.
