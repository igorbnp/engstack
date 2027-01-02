---
name: orquestrar
description: Organiza tarefas em 7 papeis agnosticos, delegacao economica e revisao independente.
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

1. **Delegacao economica** (padrao `shadcn/improve`): o Orquestrador/Arquiteto define contrato curto, arquivos permitidos e criterio de pronto. Escolha modelo e esforco por fatia conforme qualidade e custo total por entrega aceita, incluindo retries e falhas caras. Na duvida, valide por A/B cego.
   Adapte os niveis de esforco aos modelos e cotas disponiveis na sessao.
   - **Baixo (`low`)**: leitura de digest, triagem, patches triviais e codigo linear bem especificado.
   - **Medio (`medium`, padrao de melhor custo-beneficio)**: implementacao com multiplos requisitos, otimizacao de testes/CI e revisao cega adversarial.
   - **Alto (`high`)**: concorrencia, locks, I/O, seguranca, migracoes ou investigacao profunda de desempenho.
   **Admissao por capacidade compartilhada:** o numero maximo de agentes nao autoriza o mesmo numero de processos pesados simultaneos. Antes de cada onda, confira limites efetivos do executor (RAM/limites de grupo ou VM, CPU, disco e temporarios), consumo ja em curso e picos representativos dos trabalhos. Reserve folga para SO, integrador, caches/picos e escrita de checkpoints; a soma conservadora dos picos incrementais concorrentes e da reserva precisa caber na capacidade restante. A soma de RSS pode contar memoria compartilhada mais de uma vez; identifique medidas vs estimativas. Com pico desconhecido, execute um trabalho pesado isolado primeiro, meca e refine o teto. Distribua analises leves, enfileire simulacoes/browser/builds pesados e reavalie apos cada conclusao. Nunca interrompa processo alheio sem autoridade. [Exemplo](../../docs/provas/preflight-escopo.md).
2. Declare explicitamente a **fronteira de arquivos** de cada worker para evitar sobrescrita silenciosa. Quando houver mais de um escritor em paralelo, isole cada um em **worktree proprio com base declarada**. Use `git worktree add` registrado ou clone independente, nao copie `.git`. O worker confere `python engstack.py checkout --repo <raiz> --head <SHA-atribuido> --branch <branch-atribuida> --source <outra-raiz> --clean` antes de editar; integrador repete na fronteira congelada usando o SHA candidato esperado. Se divergir, estacione, nao rode reset sobre checkout alheio. [Prova](../../docs/provas/checkout-isolado.md).
3. Passe apenas o contexto necessario: resultado, limite/efeito proibido, arquivos alvo, provas e revisao. Referencie o mesmo registro existente; ficha/ADR/recibo separado so quando resolve continuidade, decisao ou verificacao adicional.
4. Exija retorno objetivo com o que mudou e saidas reais (`PASSOU` / `FALHOU` / `NAO_MEDIDO`).
5. Para risco medio ou alto, acione o **Revisor Independente** em contexto limpo antes de integrar.
6. **Protocolo de Park (pausa limpa em execucao autonoma)**: se um worker encontrar conflito de seguranca, arquivo protegido, dependencia nova nao aprovada, bloqueio aberto ou ambiguidade critica, **nao chute nem aguarde indefinidamente** — persista um checkpoint sanitizado com nota curta de retomada (commit WIP isolado quando seguro, progresso verificado, motivo do bloqueio, opcoes concretas e comando exato de retomada) e encerre limpo; estacionar e um desfecho valido e retomavel por idempotencia. Em execucao longa/pesada, confirme checkpoints e recibos aceitos em fronteiras duraveis ao longo da jornada, antes de pressao de recursos. Ao estacionar, preserve o ultimo aceite verificavel (reabra e confira identidade/revisao/recibo) e entradas/estado necessarios para retomada, nao uma promessa de progresso nao persistido.
7. Nunca aceite "feito" sem verificacao reproduzivel pelo Integrador. Em trabalho de varias ondas com efeitos encadeados, ao fechar cada onda compare a evidencia composta ao cenario original e seus criterios de aceite: o que ja chegou ao objetivo, qual elo material ainda falta e qual a proxima prova decisiva. Repriorize pelo elo faltante em vez de acumular features ou testes locais; preserve a trajetoria e revise o cenario se houve mudanca de escopo autorizada. O integrador executa a jornada na fonte composta, e o revisor independente ataca o cenario completo. Pare quando os criterios foram provados, ou declare bloqueio/NAO_MEDIDO e checkpoint retomavel; numero de PRs ou testes verdes nao encerra por si so.

## Prova de pronto

- Cada fatia tem dono unico de arquivo e criterio objetivo de aceite.
- Autor e revisor sao agentes/sessoes distintos quando o risco exige revisao.
- Bloqueios em execucao autonoma seguem o protocolo de Park com checkpoint sanitizado e retomada explicita.
- Integracao final passa pelos comandos de prova definidos no roteamento.
