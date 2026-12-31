---
name: construir
description: Use ao implementar codigo, script ou configuracao guiado pelos 8 perfis de plataforma, preservando dados e sem dependencia obrigatoria de CDN.
---

# Construir

## Quando usar

- Implementacao de codigo, scripts, servicos, interfaces, jogos ou bibliotecas apos escopo claro.
- Quando `engstack.py route` selecionar um perfil em `perfis/`.

## Quando NAO usar

- Tarefa apenas de pesquisa, diagnostico ou revisao sem alteracao de arquivos.
- Quando o contrato ou efeito proibido ainda estiver indefinido em tarefa de alto risco.

## Os 8 perfis (`perfis/`)

Leia apenas o perfil da plataforma alvo antes de editar:
`web`, `android`, `godot`, `desktop-win`, `desktop-linux`, `cli`, `biblioteca`, `servico`.

## Fluxo

1. **Inspecione o contexto existente**: siga convencoes reais do repositorio, nao imponha estilo paralelo.
2. **Aplique o perfil**: valide requisitos de empacotamento, caminhos cross-platform, encoding UTF-8 e ciclo de vida do alvo.
3. **Preserve dados**: nunca apague ou sobrescreva banco, estado do usuario ou configuracao local sem backup/migracao reversivel.
4. **Offline-first (sem CDN obrigatorio)**: fontes, icones, scripts e assets criticos devem funcionar localmente ou com fallback seguro offline.
5. **Sem instalacao global oculta**: nao escreva no `HOME`, registro do sistema ou pastas globais sem solicitacao explicita.
6. **Erros claros e contratos enxutos**: falhe com mensagem acionavel; nunca engula excecao silenciosamente para simular sucesso.
7. **Verifique imediatamente**: rode os testes e o `check` pertinentes antes de devolver a fatia. Em qualquer entrega com tela, interface, cena 2D/3D ou jogo, abra e teste o artefato renderizado na pratica ([prova-pratica-visual.md](../../docs/provas/prova-pratica-visual.md)).
8. **Git e versionamento de ponta a ponta**: o agente faz branch, commit, PR, revisao independente, integracao e atualizacao das copias sem esperar o dono, conforme o `AGENTS.md` do projeto e a autonomia da casa; so peca autorizacao quando o projeto disser explicitamente o contrario. Sem force-push e com revisao independente. PR nao e versao: tag anotada so quando um conjunto fica pronto; na duvida, sem tag.

Opcional, quando a decisão envolver CI, repetição de jobs, empacotamento ou publicação: consulte o [repertório de automação e entrega](../../docs/repertorio/automacao-entrega/README.md) para comparar o mínimo local com alternativas; ele não exige instalar nada.

## Quando o teste falha

Leia a primeira falha, nao a ultima. Se a causa nao estiver evidente em uma leitura, pare de ajustar por tentativa: reproduza pela mesma porta da queixa, teste uma hipotese por vez e refaca a queixa no fim. Nunca enfraqueca o teste para ele passar; se o teste esta errado, diga por que e mude-o em separado.

## Regras de fronteira

- Edite somente os arquivos necessarios para a tarefa (evite refatoracao oportuna fora do escopo).
- Em refatoracao material, caracterize o comportamento antes e depois com o mesmo oraculo; separe mudanca funcional em fatia propria. Preserve invariantes e adicione contraprova de regressao.
- Nunca grave segredos, caminhos absolutos pessoais ou dados reais de clientes em codigo, exemplos ou fixtures.

## Prova de pronto

- Codigo compila/executa no ambiente real ou relata `NAO_MEDIDO` para o alvo ausente.
- Nenhum dado existente foi perdido; sem dependencias obrigatorias de CDN.
- Checagem de seguranca e testes relevantes executados com saida real registrada.
