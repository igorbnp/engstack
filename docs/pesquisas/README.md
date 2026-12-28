# Conhecimento versionado — EngStack

## Como usar

O Git do EngStack preserva **conhecimento de engenharia reutilizavel**, nao transcricoes de conversa nem memoria privada. Uma pesquisa registravel deve ter questao, data, fonte primaria (repositorio, revisao/release e caminho quando possivel), licenca, achado, contraprova ou limite, decisao e estado. Distinguir referencia, proposta, PR e mudanca realmente integrada. Atualize uma entrada quando houver nova evidencia; nao reescreva a historia para simular acerto. Nenhuma pesquisa externa exigida para nivel 0.

- `ADOTAR`: proposta fundamentada, ainda exige prova e aprovacao antes de integrar.
- `REFERENCIA`: conceito ou fonte util; nao instalar nem copiar automaticamente.
- `ADIAR`: custo/risco/beneficio ainda nao justificado.
- `PASSOU` / `FALHOU` / `NAO_MEDIDO` dizem respeito ao ensaio e ao escopo indicado, nunca sao aprovacao global.

As provas executaveis ficam nos testes/erratas correspondentes, ligadas ao commit exato e ao PR. A revisao e o PR devem citar as origens relevantes, o contrato e o efeito observado. Uma descricao textual so nao substitui execucao; links quebrados ou mudanca de versao pedem verificacao novamente. Logs completos podem permanecer em armazenamento autorizado privado, nunca depender deles para executar a regressao publica.

EngStack e portavel por Git: cada agente consulta `AGENTS.md`, carrega somente as skills e pesquisas do recorte, fixa `engstack.lock` por produto e confere a revisao antes de usar. Ao trocar de computador, um checkout da mesma revisao recupera codigo, testes e conhecimento integrado. PRs abertos ficam em branches nao promovidos. Bases de memoria operacional, dados privados, credenciais e logs nao entram no Git; qualquer sincronizacao privada exige um fluxo proprio e revisado.

## Indice

- [Onda 1 — 2026-12-28](2026-12-28-onda-1.md): pesquisa, testes de estresse, auditoria e prioridades; referencia do pin original, nao selo de promocao.
