# Perfil: servico

## Quando usar
APIs HTTP/gRPC, workers, daemons e serviços locais ou em rede com estado persistente ou fila.
Ao mexer com banco de dados ou persistência, consulte sob demanda o [checklist de banco de dados](../docs/repertorio/dados/checklist-dados.md) (opcional; não obriga banco nem é regra global).

## Escolha o degrau

Cada degrau soma ao anterior. Não cobre o de cima para quem está embaixo.

| Degrau | Quando | O que prova |
|---|---|---|
| **Local** | uma pessoa, nesta máquina | só escuta em `127.0.0.1`; operação principal de ponta a ponta; pedido repetido não duplica; duas abas não se sobrescrevem; entrada inválida e grande demais recusadas; fechar e reabrir preserva os dados; encerrar no meio não corrompe; cópia restaura; log sem segredo |
| **Rede interna** | outras pessoas ou máquinas | login e permissão por recurso, limite de pedidos, timeout em chamada externa, migração testada em cópia, versão anterior pronta para voltar |
| **Público** | internet, dinheiro ou dado de terceiros | o restante deste perfil |

## Pré-requisitos offline
- Dependências e runtime fixados localmente; configuração e segredos injetados via ambiente/cofre (nunca no repositório).
- Banco, fila ou dependências de teste sobem localmente ou em isolador sintético (ausente = `NAO_MEDIDO`).

## Build
- Produzir artefato imutável (container, binário ou pacote) com usuário não-root, portas e limites de memória/CPU explícitos.
- Registrar versão, commit, migrações incluídas e SHA-256 do artefato/imagem.

## Prova mínima

Conferência manual: sem verificador no núcleo; item não feito sai como NAO_MEDIDO.
- Subir o serviço em ambiente isolado com dados sintéticos: startup confirma inicialização; liveness detecta um processo incapaz de recuperar, sem reiniciar por falha temporária de dependência; readiness recusa tráfego quando a operação útil não é possível. Prove saúde funcional com consulta real, não apenas HTTP 200.
- Exercitar operação principal ponta a ponta (criar, consultar, atualizar, erro de validação e idempotência), timeouts, retry com backoff+jitter/circuit breaker, rate limit, limite de payload por camada e logs estruturados assíncronos sem segredos/PII.
- Conferir fronteira AppSec aplicável ([prontidao.md](../skills/seguranca/prontidao.md)): security headers/CORS/SSRF, Auth/MFA/IDOR por recurso e tenant, assinatura + anti-replay em webhooks, anti-SQLi e validação de uploads.
- Conferir desempenho e dados: ausência de queries N+1, índices adequados, paginação/limite obrigatório, streams com backpressure (sem carregar arquivos grandes inteiros em RAM), isolamento de tarefas CPU-bound vs I/O-bound e ausência de memory leak sob carga repetida.
- Conferir observabilidade, custo e LGPD: 4 Golden Signals (latência por histograma sem média de percentis, tráfego, erros, saturação), SLO burn com distinção `BREACH`/`UNKNOWN`/`OK`, revisão contra alertas trash (sem runbook/flapping), budgets de cloud/banco/tokens de IA e controles de LGPD quando houver dados pessoais.
- Testar encerramento pelo mecanismo do sistema (`SIGTERM` no Linux; evento de console ou parada de serviço no Windows, onde [`SIGTERM` mata sem aviso](https://docs.python.org/3/library/os.html#os.kill)), drenando requisições em andamento sem corromper escrita.
- Testar migração de banco sobre cópia com dados da versão anterior e confirmar funcionamento da versão nova e da volta.

## Casos que reprovam

Considere só os que pertencem ao degrau escolhido.

- Readiness que aprova tráfego sem dependência crítica, ou liveness que reinicia um processo saudável por falha transitória de dependência.
- Migração destrutiva sem backup/expansão-contração compatível com a versão anterior.
- Segredo ou PII em código, log, erro HTTP ou linha de comando; serviço rodando como `root` sem necessidade.
- Ausência de timeout/circuit breaker em chamadas externas, endpoint exposto sem rate limit/autorização por recurso (IDOR), query N+1 ou consulta sem `LIMIT`/paginação.
- Perda silenciosa de mensagens/transações em queda, alerta sem runbook ou tratamento de dado ausente (`UNKNOWN`) como saudável/zero.
- Recurso com API externa/LLM ou banco sem teto de custo/tokens ou tratamento de dados pessoais sem base legal, retenção definida ou resposta a pedido de exclusão, atendendo ou recusando com o motivo legal (LGPD).

## Rollback
- Manter imagem/binário anterior pronto para reversão imediata e esquema de banco compatível com ambas as versões durante a janela de deploy.
- Em falha de readiness ou erro funcional, redirecionar tráfego para a versão anterior, interromper rollout e revalidar a saúde funcional real.
