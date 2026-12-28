---
name: construir
description: Execucao limpa guiada pelos 8 perfis de plataforma, preservacao de dados e zero dependencia obrigatoria de CDN.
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
7. **Verifique imediatamente**: rode os testes e o `check` pertinentes antes de devolver a fatia.

## Refatoracao disciplinada

- Declare a intencao: refatorar preserva comportamento observavel; correcao de bug, mudanca de contrato ou funcionalidade sao fatias distintas. Nao esconda uma mudanca funcional sob o nome de limpeza.
- Antes da alteracao, fixe a revisao e o contrato a preservar: entradas, saidas/ordem, erros, efeitos e persistencia; inclua desempenho e interacao apenas se fizerem parte do contrato. Identifique comportamento conhecido que precisa de correcao separada.
- Onde a suite nao descreve o comportamento, crie contraprovas de caracterizacao pelo ponto de entrada real e rode-as na revisao anterior. Use os mesmos casos, oraculo e ambiente isolado antes/depois. Um baseline defeituoso documentado nao vira requisito correto.
- Fatie em passos pequenos e reversiveis, mantendo as provas verdes. Nao apague uma diferenca ajustando expectativa sem justificativa: se comportamento mudar, interrompa a integracao, classifique a mudanca e obtenha a decisao apropriada.
- Em risco medio/alto, registre os resultados de paridade, uma contraprova que detecte regressao e o que ficou NAO_MEDIDO. Reexecutar a suite sem observar o contrato nao garante equivalencia. Compare custo/beneficio; nao refatore por volume ou por estetica de codigo.
- Exemplo de ensaio diferencial: `evidencias/auditoria-refatoracao/README.md`.

## Regras de fronteira

- Edite somente os arquivos necessarios para a tarefa (evite refatoracao oportuna fora do escopo).
- Nunca grave segredos, caminhos absolutos pessoais ou dados reais de clientes em codigo, exemplos ou fixtures.

## Prova de pronto

- Codigo compila/executa no ambiente real ou relata `NAO_MEDIDO` para o alvo ausente.
- Nenhum dado existente foi perdido; sem dependencias obrigatorias de CDN.
- Checagem de seguranca e testes relevantes executados com saida real registrada.
