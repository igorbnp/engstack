# Prontidão de Produção, AppSec, Resiliência, Observabilidade e LGPD

Catálogo modular **sob demanda** para serviços, APIs, aplicações web, pipelines de dados e produtos com IA.

## Regra de ativação (anti-bloat e anti-teatro)

- **Não rode todos os blocos cegamente em toda tarefa.** Selecione apenas os blocos cuja **superfície foi tocada** pelo diff ou pela auditoria.
- Classifique cada item avaliado com honestidade operacional: `PASSOU` (com prova executada), `FALHOU` (com reprodução), `NAO_MEDIDO` (superfície aplicável sem verificação executada) ou `N/A` (superfície ausente na tarefa).
- Nunca simule aprovação preenchendo formulário sem contraprova negativa.

---

## Bloco A — Fronteira Web/API e AppSec

**Gatilho:** rotas HTTP/GraphQL/RPC, front-end, autenticação, webhooks ou upload de arquivos.

1. **Security headers, CORS, confiança em proxy e SSRF**
   - *Exigir:* `CSP` (com `nonce` único por resposta ou hashes estritos), `HSTS` (em HTTPS), `X-Content-Type-Options: nosniff`, `Referrer-Policy`, `X-Frame-Options`/`frame-ancestors`; CORS com allowlist explícita (nunca `*` com credenciais); headers de proxy normalizados no edge (nunca usar o primeiro hop de `X-Forwarded-For`, ex.: `split(',')[0]`, nem aceitar `X-Original-URL`/`X-Rewrite-URL`/`X-HTTP-Method-Override` ou `X-User-Id`/`X-Org-Id` vindos do cliente); chamadas iniciadas por URL do usuário resolvendo DNS antes, fixando/validando o IP efetivamente conectado contra IPs privados/loopback/link-local/metadata em cada redirect (anti-DNS-rebinding) e exigindo IMDSv2 (hop limit 1) em nuvem.
   - *Reprova se:* wildcard de CORS com cookies/tokens, confiança cega em primeiro hop de `X-Forwarded-For` ou headers de identidade do cliente, ausência de headers críticos em produção ou cliente HTTP seguindo redirect arbitrário para rede interna.
2. **Auth, MFA e IDOR/autorização por recurso**
   - *Exigir:* autenticação forte com expiração/rotação de sessão/token e **revogação server-side** (ex.: contador `session_version` incrementado no logout, troca/reset de senha, troca de MFA e mudança de papel/e-mail — trocar senha sozinho não mata cookie/JWT roubado); senha guardada só com hash próprio para senha e sal ([parâmetros atuais](https://cheatsheetseries.owasp.org/cheatsheets/Password_Storage_Cheat_Sheet.html)); sessão em cookie com `HttpOnly`, `Secure`, `SameSite` e [proteção contra CSRF](https://cheatsheetseries.owasp.org/cheatsheets/Cross-Site_Request_Forgery_Prevention_Cheat_Sheet.html) em toda mutação; MFA em contas privilegiadas ou ações sensíveis; autorização verificada **no servidor por recurso e por tenant** (anti-IDOR/BOLA) em toda leitura e mutação; quando usar RLS no banco, conectar com role `NOSUPERUSER NOBYPASSRLS` e políticas `USING` + `WITH CHECK`.
   - *Reprova se:* cookie/JWT antigo continua válido após logout ou troca de senha/papel, senha em texto puro ou hash comum (MD5, SHA), mutação por cookie sem proteção contra CSRF, autorização apenas no front-end, ausência de checagem de posse/tenant por ID, role de banco com `BYPASSRLS` ou falha de controle de acesso em endpoints secundários/admin.
3. **Assinaturas e anti-replay em webhooks**
   - *Exigir:* validação de assinatura criptográfica (HMAC-SHA256 ou Ed25519) sobre o corpo bruto com comparação em tempo constante; janela estrita de timestamp (ex.: `<= 5 min`) e deduplicação por ID/nonce de evento; validação de valor, moeda e ID do pedido contra o banco antes de conceder efeito; suporte a rotação de segredo sem queda; resposta `400`/`401` + alerta em assinatura inválida.
   - *Reprova se:* webhook aceita payload sem assinatura verificada, devolve `200` silencioso em assinatura inválida, compara string com `==` comum, confia no valor do payload sem conferir o banco ou reprocessa evento antigo/duplicado.
4. **Rate limit defensivo**
   - *Exigir:* limites por IP (agregando IPv6 em `/64`), usuário, tenant e rota cara (login, recuperação de senha, criação, busca pesada, chamadas de IA), com resposta `429` + `Retry-After`, proteção contra brute-force/credential stuffing e **teto na taxa de logs por IP sob flood** para evitar exaustão de disco.
   - *Reprova se:* endpoints públicos, de login ou custosos aceitam tráfego ilimitado ou uma rajada de `429` inunda o disco com dezenas de milhares de linhas de log por minuto.
5. **Anti-SQLi, anti-XSS e validação de uploads**
   - *Exigir:* consultas parametrizadas (zero concatenação de SQL/NoSQL); escaping contextual/sanitização estrita anti-XSS (sem `innerHTML`/`dangerouslySetInnerHTML` cru); uploads validando tamanho máximo, tipo real por *magic bytes* (não só extensão/Content-Type), nome aleatório sem path traversal, re-encoding removendo metadados/EXIF, limites de razão/tamanho após descompressão (anti-zip/gzip bomb) e entrega em domínio/origem isolada sem cookie de sessão com `X-Content-Type-Options: nosniff` (`Content-Disposition: attachment` e `CSP: default-src 'none'; sandbox` para SVG/HTML).
   - *Reprova se:* query montada por interpolação, HTML não confiável renderizado sem sanitização, upload SVG/HTML servido inline na mesma origem da sessão, arquivo compactado sem teto de descompressão ou salvo com nome original/executável.

---

## Bloco B — Segredos, Supply Chain e Limites de Dados

**Gatilho:** qualquer build, dependência nova, front-end, CI/CD ou entrada de dados externa.

6. **Vazamento de segredos e arquivos de ambiente (front, logs e Git)**
   - *Exigir:* zero segredos ou arquivos de ambiente no índice/histórico Git (`engstack check --staged`), em logs/erros HTTP e no **bundle de front-end** (conferir variáveis públicas `VITE_`/`NEXT_PUBLIC_`, sourcemaps e `dist/`).
   - *Reprova se:* chave privada, token de backend ou arquivo de ambiente vaza em bundle público, log, traceback ou commit.
7. **Dependências e supply chain (CVEs, lockfile e CI)**
   - *Exigir:* lockfile commitado e verificado; aprovação explícita antes de adicionar dependência nova (nome + versão); sem registries não autorizados nem instalação por pipe de download para shell; varredura de CVEs conhecidas (SCA/OSV/KEV/audit da stack, conferindo a versão dentro do container/runtime em execução); workflows de CI com `permissions:` explícito de menor privilégio (nunca `write-all`), actions/imagens fixadas por digest/SHA de 40 hex imutável, sem interpolação de `github.event.*`, `github.head_ref` ou `secrets.*` direto em `run:` e sem `pull_request_target` fazendo checkout do head do PR.
   - *Reprova se:* dependência sem lockfile, CVE crítica/alta ignorada sem mitigação registrada ou workflow de CI com tag mutável, `write-all`, interpolação insegura em `run:` ou checkout de fork com segredos.
8. **Controle do tamanho dos dados**
   - *Exigir:* limites explícitos em **cada camada** — proxy/gateway, body JSON (bytes e profundidade máxima), strings/campos, upload, número de itens por lote, tamanho de resposta e política de retenção.
   - *Reprova se:* body/JSON/lote sem teto, permitindo exaustão de memória ou DoS por payload gigante.

---

## Bloco C — Resiliência, Concorrência e Anti-frágil

**Gatilho:** escrita persistente, pagamentos/estado crítico, filas/jobs, integrações externas ou risco alto.

9. **Idempotência, race conditions, transações e resiliência de fluxos**
   - *Exigir:* chave idempotente em mutações críticas e consumidores de fila/webhook gravada na mesma transação do efeito; transações com nível de isolamento adequado, lock otimista/pessimista ou *outbox pattern* quando há banco + evento externo; contraprova concorrente real (ex.: 20 chamadas simultâneas com a mesma chave produzindo exatamente 1 efeito); fila de cartas mortas (DLQ) e recuperação segura após queda no meio do fluxo.
   - *Reprova se:* duas ou mais requisições simultâneas duplicam cobrança/efeito, teste cobre apenas 1 chamada isolada, erro parcial deixa estado corrompido ou job interrompido perde trabalho silenciosamente.
10. **Timeouts, retry com backoff e circuit breaker em chamadas externas**
    - *Exigir:* timeout explícito de conexão e leitura em toda chamada externa (e propagação de deadline); retry **apenas** para erros transitórios/idempotentes com backoff exponencial + *jitter* e orçamento de retry; **circuit breaker** (e *bulkhead* quando houver dependências críticas) para evitar cascata de falhas.
    - *Reprova se:* chamada externa sem timeout, retry infinito ou em erro `4xx` não transitório, ou queda de terceiros derrubando o serviço inteiro.
11. **Técnicas anti-frágil em pontos críticos**
    - *Exigir:* definir a **criticidade de domínio** (o que nunca pode corromper neste produto); aplicar degradação graciosa / fallback seguro onde cabível e rodar o protocolo local de [Chaos Engineering](../provar/chaos.md) (injeção de falhas via mocks/fakes com dados 100% sintéticos) promovendo ataques úteis a testes permanentes de regressão.
    - *Reprova se:* ponto crítico só tem teste de caminho feliz ou falha de dependência não crítica derruba o fluxo principal.

---

## Bloco D — Performance, Memória e Banco de Dados

**Gatilho:** consultas a banco, processamento de arquivos/lotes, caches, workers ou serviços de longa duração.

12. **Memory leaks, controle de memória e uso de streams**
    - *Exigir:* caches em memória sempre limitados (LRU/LFU + TTL); liberação explícita de listeners, timers, conexões e recursos gráficos (`dispose()`); uso de **streams com backpressure** para leitura/escrita/exportação de arquivos ou respostas grandes, com limites de memória do processo/container configurados.
    - *Reprova se:* arquivo grande é carregado inteiro em RAM, cache cresce sem teto ou uso de memória sobe monotonicamente sob carga repetida.
13. **Queries N+1, índices e consultas sem paginação/limite**
    - *Exigir:* prevenção e verificação de N+1 (eager loading/batching); plano de execução (`EXPLAIN`) e índices adequados para filtros/ordenações quentes (criação concorrente sem travar produção); toda listagem com `LIMIT` obrigatório e paginação (preferir cursor em tabelas grandes).
    - *Reprova se:* consulta em loop por item, full table scan em tabela crescente ou endpoint `GET /itens` retornando a tabela inteira sem teto.
14. **Análise de tarefas CPU-bound e de I/O**
    - *Exigir:* distinguir trabalho CPU-bound (criptografia pesada, parsing/compressão, imagem/vídeo, inferência) de I/O-bound; nunca bloquear o event loop ou threads de requisição HTTP com tarefa pesada — isolar em worker pool, processo dedicado ou fila assíncrona com timeout próprio.
    - *Reprova se:* operação CPU-bound trava latência de outras requisições ou pool de I/O fica saturado sem fila/backpressure.

---

## Bloco E — Observabilidade, Alertas e Budgets de Custo

**Gatilho:** serviços em produção, jobs recorrentes, infraestrutura cloud, banco gerenciado ou consumo de APIs/LLMs.

15. **Logs seguros, corretos e assíncronos**
    - *Exigir:* logs estruturados (JSON), **não-bloqueantes/assíncronos** (sem travar I/O sob pico), com níveis corretos (`debug`/`info`/`warn`/`error`), `request_id`/`trace_id`, sanitização contra *log injection* (CRLF/controle) e redação garantida de segredos e PII.
    - *Reprova se:* log síncrono no caminho crítico sob alto throughput, ausência de correlação entre serviços ou dado sensível/PII impresso em log.
16. **Alertas e monitoramento (incluindo checagem de alertas trash)**
    - *Exigir:* alertas baseados em sintoma/SLO e impacto ao usuário, com janela mínima de amostras, *freshness* (atraso máximo de ingestão), confirmação em janelas consecutivas, deduplicação e **runbook acionável**; auditar periodicamente e remover **alertas trash** (flapping, sem ação humana clara, duplicados, órfãos ou ruidosos que geram fadiga).
    - *Reprova se:* alerta dispara sem runbook/dono, ignora atraso de coleta ou trata dado ausente (`UNKNOWN`) como zero/saudável.
17. **APM e Golden Signals**
    - *Exigir:* instrumentação dos **4 Golden Signals** (*latência*, *tráfego*, *erros* e *saturação*) + sinais críticos de negócio; percentis reais (`p50`/`p95`/`p99` por histograma compatível — **nunca fazer média de percentis**); propagação de contexto distribuído (ex.: W3C Trace Context) e comparação de release contra baseline de mesma coorte/janela completa.
    - *Reprova se:* monitoramento só checa "HTTP 200", faz média de percentis entre instâncias ou declara saúde sem cobrir erros/latência/saturação.
18. **Limites de custo e budgets (cloud, banco e tokens de IA)**
    - *Exigir:* alertas e hard caps de faturamento cloud (compute, egress, storage); limites de consumo/query/timeout no banco; e, em qualquer recurso que chame LLM/IA, **orçamento explícito de tokens/custo** por requisição, usuário e tenant (`max_tokens`, teto de contexto, cache, rate limit e *circuit breaker* de gasto).
    - *Reprova se:* loop ou usuário malicioso pode gerar conta ilimitada em nuvem, banco ou API de IA.

---

## Bloco F — Arquitetura, Harness e LGPD

**Gatilho:** novos serviços/fluxos, uso de agentes autônomos ou qualquer tratamento de dados pessoais.

19. **Mapa de arquitetura**
    - *Exigir:* artefato curto e atualizado (diagrama Mermaid/C4 ou inventário estruturado) mostrando componentes, fluxos de dados, **fronteiras de confiança**, armazenamento de dados sensíveis e dependências externas (inclusive APIs/LLMs).
    - *Reprova se:* serviço entra em produção sem visibilidade clara de quais sistemas recebem ou armazenam dados críticos.
20. **Harness e guardrails**
    - *Exigir:* invariantes de segurança imutáveis (**Camada 1 > Camada 2**, regras do projeto só apertam), conteúdo externo tratado como dado (anti prompt-injection), arquivos protegidos com confirmação explícita, protocolo de *Park* em automode e validação periódica com [integracoes/testar.md](../../integracoes/testar.md).
    - *Reprova se:* regra local/card/PR tenta relaxar controle de segurança ou agente executa ação irreversível sem autorização.
21. **LGPD (produto e operação)**
    - *Exigir:* mapeamento de dados pessoais e sensíveis com **base legal** e finalidade explícita (minimização — coletar só o estritamente necessário); política de **retenção/TTL e expurgo**; fluxo testado para direitos do titular (acesso, correção, portabilidade, revogação de consentimento, anonimização/eliminação propagada a banco, caches, filas e política clara para backups/logs); registro do consentimento **quando ele for a base legal**, controle de transferência internacional/suboperadores e plano de resposta a incidentes com o [prazo vigente da ANPD](https://www.gov.br/anpd/pt-br/canais_atendimento/agente-de-tratamento/comunicado-de-incidente-de-seguranca-cis) para avisar autoridade e titulares. Pergunte: menores podem usar isto? Se sim, em qualquer plataforma (jogo, app ou site), caixa surpresa paga é proibida; veja a [Lei 15.211](https://www.planalto.gov.br/ccivil_03/_ato2023-2026/2025/lei/l15211.htm). Não é parecer jurídico.
    - *Reprova se:* coleta dado pessoal sem base legal/TTL, guarda PII indefinidamente em logs/analytics sem necessidade ou não consegue atender um pedido de exclusão, nem recusá-lo com o motivo legal (ex.: nota fiscal que precisa ser guardada).
