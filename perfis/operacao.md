# Operação, recuperação e promoção (complemento transversal)

Use em tarefas que mudam uma versão implantável, configuração, dados persistentes ou rotina de operação. Combine com [Entrega](entrega.md), o perfil do destino e a revisão/prova do Modo Casa. Não cria um novo perfil da CLI, não instala serviço e não autoriza publicação. Para ajuste local reversível, use só os pontos afetados.

## 1. Planeje a operação antes de agir
- Defina a jornada útil, condição de sucesso/erro, destino e responsáveis por promover, interromper e recuperar. Dados e efeitos externos exigem autoridade explícita.
- Fixe orçamento conforme o impacto: tempo até uso útil, tolerância a erro/saturação, tempo aceitável de recuperação (RTO) e quantidade/idade de dados aceitavelmente perdidos (RPO). Use unidade e janela, não nota global. Onde não há meta aprovada, registre hipótese para revisão, sem prometer SLA.
- Separe versão do código, configuração efetiva não sensível, versão do esquema e dependências/runtime. Valide configuração antes de servir: obrigatórios, tipos, limites, versão e incompatibilidades. Não aceite opção desconhecida silenciosamente, nem implante configuração diferente daquela testada. Registre hash apenas de manifesto não sensível (não de valores de segredos).

## 2. Observe o efeito real
- Inicialização: recurso e esquema compatíveis, estado recuperado, prazo de startup. Liveness: processo consegue progredir; use reinício só para falha que ele pode corrigir. Readiness: capacidade atual de atender a jornada (por exemplo, leitura e escrita necessárias de banco, com teste barato/sem efeito durável). Falha temporária de dependência pode tornar o serviço indisponível sem justificar reinício automático.
- Prove a distinção: sucesso funcional, dependência indisponível/ocupada, recuperação, encerramento com trabalho em andamento, além de negativo que falhe mesmo com processo de pé. Health de CLI/desktop equivale a uma ação útil e estado consistente, não a um HTTP artificial.
- Escolha sinais mínimos: contagem de operações úteis, erro por classe (rejeição prevista separada de falha), distribuição de latência e recurso/fila saturada quando aplicável. Denominador, janela e versão acompanhando a medição. Para estado persistente, avance com ID/revisão idempotente e recibo de commit; resposta perdida não prova que operação não ocorreu.
- Logs locais estruturados e reduzidos: instante, operação, resultado, duração e versão; correlação opaca se necessária. Não inclua corpo, dados pessoais, valores de configuração sensível ou identificadores de alta cardinalidade nas métricas. Defina retenção, orçamento de armazenamento e alerta acionável (sintoma + próximo passo). Nada de coleta/upload automático sem aprovação.

## 3. Construa uma vez, prove os mesmos bytes, promova separadamente
- Na entrega, manifeste commit limpo, ambiente/runtime, lock de dependências/configuração, versão/esquema, SHA-256 do pacote e recibos atuais. Teste o pacote (instalação/abertura/operação), não apenas o fonte. Se requer reprodutibilidade, compare duas construções no ambiente definido. Um digest local liga os bytes à prova, não é assinatura/atestação nem certificação de cadeia de suprimentos.
- CI é uma maneira de repetir o mesmo contrato local: [exemplo documental abaixo](#ci-exemplo-documental). Separe teste sem credencial de promoção autorizada. Falha, teste obrigatório pulado ou recibo desatualizado bloqueiam promoção. Não aplique deploy/merge/assinatura/custo/telemetria de terceiros por padrão.
- Ative primeiro em destino descartável ou grupo pequeno autorizado, com condições e janela de parada definidas. Compare com versão anterior em jornada equivalente. Para aplicativo offline sem tráfego real, essa etapa é ensaio, não canário de produção.

## 4. Recupere antes de promover
- Guarde pacote anterior e configuração compatível; teste abertura da versão anterior **sobre uma cópia dos dados que a nova versão escreveu**. Voltar código não equivale a voltar dados. Migração: expansão/contração compatível ou plano de avanço/recuperação; não prometa rollback de esquema incompatível.
- Faça backup consistente antes de alteração arriscada: API nativa quando disponível (SQLite Online Backup, incluindo transações confirmadas no WAL); manifesto de horário, versão/esquema e ponto de dados; proteja retenção, acesso e destino. Arquivo copiado ou checksum sozinho não prova restauração. Política de cópias históricas e apagamento lógico é explícita.
- Ensaie restore em destino novo, verifique integridade/referências, abra o serviço com o pacote real, repita jornada e compare dados esperados (incluindo transações posteriores não cobertas). Meça tempo até recuperar uso útil e último ponto confirmado. Não sobrescreva estado ativo em teste. Em risco de perda: parar escrita, preservar origem e backup, conferir diferença e pedir autoridade antes de restaurar dados ativos.
- Interrompa promoção diante de falha crítica, estado inválido, regressão funcional ou falta de prova. Recupere com o pacote/configuração validados ou avanço seguro; revalide o efeito útil após a volta.

## 5. Incidente vira melhoria verificável
Registre a linha do tempo mínima (observação, impacto, versão, contenção, recuperação, lacunas), fatos separados de hipóteses e causas contribuintes sem culpar pessoas. Preserve evidência segura; diagnostique antes de repetir efeitos. Corrija a classe do erro na fronteira correta usando [Errata executável](../templates/errata.md): negativa na base, positiva na correção, regressões e revisão independente. Acompanhe ação, responsável, critério/prazo e revisão futura do resultado. Duração do ensaio não é MTTR de produção; sem implantação real, as métricas de entrega de produção ficam NAO_MEDIDO.

## Recibo operacional mínimo (preencha no produto)
| Campo | Registro esperado |
| --- | --- |
| Identidade | revisão/pacote SHA, runtime, destino, manifesto de configuração, esquema |
| Meta | jornada, sinal/limite/janela, RTO/RPO acordados ou hipóteses |
| Evidência | comandos/recibos atuais, positivo e negativo, estado antes/depois, métricas e limites |
| Recuperação | pacote anterior verificado, backup/ponto conferidos, restore em cópia, resultado medido |
| Decisão | PASSOU/FALHOU/NAO_MEDIDO por condição, revisão independente, autorização e próximo passo |

Referências primárias e escopo: [Google SRE — Monitoring](https://sre.google/sre-book/monitoring-distributed-systems/), [Release Engineering](https://sre.google/sre-book/release-engineering/), [Postmortem Culture](https://sre.google/sre-book/postmortem-culture/), [Kubernetes — probes](https://kubernetes.io/docs/concepts/workloads/pods/probes/), [SQLite — Backup API](https://www.sqlite.org/backup.html), [SLSA v1.2 — provenance](https://slsa.dev/spec/v1.2/build-provenance), [DORA — métricas](https://dora.dev/guides/dora-metrics/). São referências de método, não dependências ou validação de produção do EngStack.

## CI: exemplo documental

Não é workflow ativo nem habilita runner, download, custo, coleta ou deploy. O contrato repete os comandos locais em checkout descartável.

1. Checkout exato + runtime/lock verificados; workspace/fixtures isoladas; caminhos e entradas reduzidos. Sem segredos reais, permissões de escrita ou acesso a estado de usuário.
2. Testes unitários e integração; check da revisão limpa (ou staged antes do commit); contraprova real das fronteiras. Para artefato: construir em saída limpa, verificar hash, executar ação útil do **pacote**, não apenas fonte.
3. Inspecionar o contrato de prova e aprovar exatamente o comando e inputs (o valor local de aprovação vincula a prova; não é aprovação para efeitos externos). Gerar recibo e verificar após o build. Se um input/output mudou, nova prova. Um cache não substitui evidência.
4. Manter localmente só o pacote e recibos reduzidos autorizados, com manifesto e digest. Registrar destino e lacunas (teste obrigatório pulado é NAO_MEDIDO, não verde). Produzir revisão independente.
5. Uma etapa distinta, não acionada por este CI, compara o manifesto/recibos, confere autorização humana para o destino, avalia rollback/backup e, se aprovada, promove **o mesmo** pacote. Nunca reconstruir na promoção sem repetir a prova aplicável.

Exemplo de sequência de bancada (nomes adaptáveis ao produto; checkout e runtime já materializados localmente, sem downloads):

```text
python -B -m unittest discover -s testes -v
python -B <engstack>/engstack.py check --repo .
python -B <produto>/build.py
python -B <engstack>/engstack.py proof inspect <spec-do-produto> --json
# Conferir escopo, comando e hashes; usar o valor aprovado só nesta prova.
python -B <engstack>/engstack.py proof run <spec-do-produto> --approve <valor-aprovado> --receipt <recibo>
python -B <engstack>/engstack.py proof verify <spec-do-produto> --receipt <recibo> --json
# Revisor repete contraprova e verifica pacote/manifesto; NÃO publica.
```

### Se alguém pedir CI hospedado
Avaliar consumo, dados, rede, confiança do runner e retenção antes de autorização. Rodar código não confiável de PR/fork em ambiente isolado, sem credenciais, acesso a máquinas sensíveis ou permissão de alteração; não executar código de fork em contexto privilegiado. Ações externas e transitivas devem ser auditadas e fixadas (lockfile verificado onde disponível ou SHA completo verificado na origem); runtime e dependências fixos, permissões mínimas; limitar tempo/concorrência e distinguir testes necessários de skips permitidos. Proteção de branch/release, upload, atestação pública/assinatura e promoção são decisões separadas do usuário. Não duplicar/instalar pipeline global por conta própria.

Referências code-first: [pip 26.2.1 CI](https://github.com/pypa/pip/blob/26.2.1/.github/workflows/ci.yml) (MIT; separa testes de pacote/zipapp, matriz por destino e permissões mínimas) e [release](https://github.com/pypa/pip/blob/26.2.1/.github/workflows/release.yml) (MIT; separa build do job que recebe artefatos e publica). O upstream usa downloads, runners e gatilhos online; são referências, não configuração para copiar/ativar. [Uso seguro de Actions](https://docs.github.com/en/actions/reference/security/secure-use), [lockfiles](https://docs.github.com/en/actions/concepts/security/workflow-dependency-lockfiles), [SLSA](https://slsa.dev/spec/v1.2/build-provenance).

Pesquisa e prova acumuladas: [2026-12-28 — operação e release](../docs/pesquisas/2026-12-28-operacao-release.md).
