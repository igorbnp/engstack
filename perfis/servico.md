# Perfil: servico

## Quando usar
APIs HTTP/gRPC, workers, daemons e serviços locais ou em rede com estado persistente ou fila.

## Pré-requisitos offline
- Dependências e runtime fixados localmente; configuração e segredos injetados via ambiente/cofre (nunca no repositório).
- Banco, fila ou dependências de teste sobem localmente ou em isolador sintético (ausente = `NAO_MEDIDO`).

## Build
- Produzir artefato imutável (container, binário ou pacote) com usuário não-root, portas e limites de memória/CPU explícitos.
- Registrar versão, commit, migrações incluídas e SHA-256 do artefato/imagem.

## Prova mínima
- Subir o serviço em ambiente isolado com dados sintéticos: startup confirma inicialização; liveness detecta um processo incapaz de recuperar, sem reiniciar por falha temporária de dependência; readiness recusa tráfego quando a operação útil não é possível. Prove saúde funcional com consulta real, não apenas HTTP 200.
- Exercitar operação principal ponta a ponta (criar, consultar, atualizar, erro de validação e idempotência), timeouts, limite de payload e logs estruturados sem segredos.
- Testar shutdown gracioso (`SIGTERM`) drenando requisições em andamento sem corromper escrita.
- Testar migração de banco sobre cópia com dados da versão anterior e confirmar funcionamento da versão nova e da volta.

## Casos que reprovam
- Readiness que aprova tráfego sem dependência crítica, ou liveness que reinicia um processo saudável por falha transitória de dependência.
- Migração destrutiva sem backup/expansão-contração compatível com a versão anterior.
- Segredo em código, log, erro HTTP ou linha de comando; serviço rodando como `root` sem necessidade.
- Ausência de timeout em chamadas externas ou perda silenciosa de mensagens/transações em queda.

## Rollback
- Manter imagem/binário anterior pronto para reversão imediata e esquema de banco compatível com ambas as versões durante a janela de deploy.
- Em falha de readiness ou erro funcional, redirecionar tráfego para a versão anterior, interromper rollout e revalidar a saúde funcional real.
