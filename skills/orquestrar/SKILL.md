---
name: orquestrar
description: Use ao organizar tarefas em 7 papeis agnosticos, com delegacao economica e revisao independente.
---

# Orquestrar

## Quando usar

- Tarefa multi-arquivo, multi-camada ou com fronteiras claras entre execucao e revisao.
- Risco medio ou alto em que vale separar quem escreve de quem revisa.
- Trabalho paralelizavel onde fatias independentes podem avancar sem disputar o mesmo arquivo.

## Quando NAO usar

- Tarefa minuscula (ajuste de 1 arquivo, renome simples, correcao obvia em poucos passos): delegar custa mais que fazer.
- **Modo Livre** (*"nao use a casa"*), salvo pedido explicito de delegacao.
- Quando os arquivos se sobrepoem fortemente e exigem raciocinio unico continuo.

## Os 7 papeis agnosticos

Papeis sao responsabilidades, nao quantidade minima de agentes. Em mudanca simples, o proprio autor pode planejar e implementar; revisao independente exigida nao pode ser acumulada pelo autor.

1. **Orquestrador** — define escopo, quebra fatias sem colisao, integra e reporta verdade operacional.
2. **Arquiteto** — fixa contratos, interfaces, limites e ADRs antes da escrita.
3. **Pesquisador** — aplica a regua de 3 niveis (0/1/2) e devolve fatos com fonte.
4. **Implementador** — executa uma fatia delimitada respeitando fronteira de arquivos e perfil.
5. **Especialista** — entra apenas para dominio especifico (seguranca, UI, 3D, performance, IA local).
6. **Revisor Independente** — **nunca** e quem escreveu; revisa em contexto limpo com olhar adversarial.
7. **Integrador** — junta fatias, resolve conflitos, roda `check` e `proof verify` e prepara entrega.

## Fluxo

**Coordenador enxuto**: delegue edicao e varredura pesada a subagentes; a IA principal guarda contrato, decisao, integracao e revisao.

1. **Delegacao economica** (padrao `shadcn/improve`): o Orquestrador/Arquiteto define contrato curto, arquivos permitidos e criterio de pronto. Escolha modelo e esforco por fatia conforme qualidade e custo total por entrega aceita, incluindo retries e falhas caras. Na duvida, valide por A/B cego.
   Adapte os niveis de esforco aos modelos e cotas disponiveis na sessao.
   - **Baixo (`low`)**: leitura de digest, triagem, patches triviais e codigo linear bem especificado.
   - **Medio (`medium`, padrao de melhor custo-beneficio)**: implementacao com multiplos requisitos, otimizacao de testes/CI e revisao cega adversarial.
   - **Alto (`high`)**: concorrencia, locks, I/O, seguranca, migracoes ou investigacao profunda de desempenho.
2. Declare explicitamente a **fronteira de arquivos** de cada worker para evitar sobrescrita silenciosa. Quando houver mais de um escritor em paralelo, isole cada um em **worktree proprio com base declarada**.
   Uma delegacao que funciona cabe em poucas linhas:

   > **Resultado:** `exportar()` aceita datas com fuso. **Pode editar:** `exportar.py`, `test_exportar.py`. **Nao pode:** mudar o formato do arquivo ja gravado. **Base:** `a1b2c3d`. **Prova:** teste que falha hoje com `-03:00` e passa depois; suite inteira. **Se travar:** pare e devolva o que descobriu.

   "Arruma a exportacao" devolve meia entrega ou mexe onde nao devia.
3. Passe apenas o contexto necessario: resultado, limite/efeito proibido, arquivos alvo, provas e revisao. Referencie o mesmo registro; ficha/ADR/recibo separado so quando resolve continuidade, decisao ou verificacao adicional.
4. Exija retorno objetivo com o que mudou e saidas reais (`PASSOU` / `FALHOU` / `NAO_MEDIDO`).
5. Acione o **Revisor Independente** em contexto limpo antes de integrar; dispensa segue a regra unica do `AGENTS.md` do projeto.
6. **Protocolo de Park (pausa limpa em execucao autonoma)**: se um worker encontrar conflito de seguranca, arquivo protegido, dependencia nova nao aprovada, bloqueio ou ambiguidade critica, **nao chute nem aguarde indefinidamente** — persista um checkpoint sanitizado com nota curta de retomada (commit WIP isolado quando seguro, separando **fato verificado**, **hipotese** e **tentativa descartada**, motivo do bloqueio, opcoes concretas e comando exato de retomada) e encerre limpo; estacionar e um desfecho valido, retomavel por idempotencia.
7. Nunca aceite "feito" sem verificacao reproduzivel pelo Integrador. Voltou pela metade? Diga o que falta e mande **uma** vez de volta; na segunda, refaca voce ou troque quem executa.
8. Outra IA ou modelo gasta cota de quem usa: use so com autorizacao explicita do usuario ou do projeto, que nao se estende de uma para outra.

## Prova de pronto

- Cada fatia tem dono unico de arquivo e criterio objetivo de aceite.
- Autor e revisor sao agentes/sessoes distintos quando o risco exige revisao.
- Bloqueios em execucao autonoma seguem o protocolo de Park com checkpoint sanitizado e retomada explicita.
- Integracao final passa pelos comandos de prova definidos no roteamento.
