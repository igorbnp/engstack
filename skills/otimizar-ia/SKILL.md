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

## Prova de pronto

- Tabela com baseline, variavel alterada, controles intercalados, pico de memoria e resultado no gate de contexto longo.
- Qualquer ganho reportado sem execucao comparavel fica marcado como `NAO_MEDIDO`.
- Receita destilada validada em ao menos um caso novo no modelo alvo.

## Qualificar método e skills (além de otimizar inferência)

Para afirmar melhoria de comportamento do agente, siga a
[qualificação prática](../../docs/qualificacao.md): tarefas desconhecidas pareadas,
mesmo modelo/orçamento, avaliações cegas, resultados funcionais mais limites. Não
confunda uma sessão boa ou cobertura documental com eficácia. Não examine dados
privados nem divulgue traces brutos como parte da comparação.
