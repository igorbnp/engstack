---
name: provar
description: Separa check de proof, exige Errata executavel, provas positivas/negativas e saude funcional real.
---

# Provar

## Quando usar

- Antes de declarar qualquer tarefa de construcao, correcao, seguranca ou entrega como `PASSOU`.

## Quando NAO usar

- Rascunho exploratorio descartavel explicitamente marcado como nao verificado.

## `check` vs `proof`

- **`check`** (`engstack.py check`): verificacao rapida e barata de higiene, segredos, PII e regras estaticas.
- **`proof`** (`engstack.py proof inspect|run|verify`): prova funcional executada do comportamento real prometido (`templates/prova.json`). Um `check` verde **nao** substitui uma `proof` verde.
- **`doctor`**: preflight barato e de escopo declarado. Versao de CLI nao prova o runtime/servico/driver exigido pela tarefa. Antes de investir no produto, rode uma sonda curta pela entrada real relevante (ex.: abrir e fechar navegador local, executar cena minima, ler/escrever banco descartavel), sem efeitos no ambiente real. Se a sonda nao for possivel, declare `NAO_MEDIDO` e nao promova versao a prontidao funcional.

## Fluxo

1. **Provas positivas e negativas**: todo controle critico precisa de:
   - caso **positivo** (o uso valido funciona como esperado);
   - caso **negativo** (entrada invalida, erro ou violacao e rejeitada — evita falso `PASS`).
   - em limiares quantitativos, compare o valor medido sem arredondar; preserve esse valor como evidencia e formate so para apresentacao. Exercite casos abaixo, no limite e acima.
   - Se uma decisao depende de um resumo calculado ou da completude de casos, fixe os requisitos/oraculo antes da execucao, fora do item avaliado. Recalcule a conclusao dos registros primarios pertinentes; conferir outro agregado consistente entre si nao basta. Inclua contraprova de resumo falso, requisito omitido ou medida ausente, conforme o risco. Ausencia de medida nao vira sucesso. [Exemplos](../../docs/provas/origem-e-medicao.md).
   - **Falha de capacidade nao e veredito funcional por si so:** processo encerrado por sinal/RC137 nao prova OOM nem defeito do produto. Registre sinal, limite e uso efetivos, concorrencia e evidencia autorizada do SO/grupo de memoria quando houver; sem causa confirmada, marque-a `NAO_MEDIDO`. Execucao interrompida falhou; objetivo ainda nao exercitado nao vira PASSOU. Preserve recibos ja conferidos e retome do ultimo checkpoint aceito, mesma fonte/entrada, verificando efeitos sem duplicacao. Crescimento de memoria do proprio produto que viola o orcamento declarado sob carga prevista continua defeito se comprovado, nao desculpa de infraestrutura.
   - **Evidencia publica e privada sao entregas distintas:** preservar recibos originais localmente nao autoriza divulga-los. Para PR publico, priorize prova reproduzivel por fixture sintetica autocontida, excluindo identificadores, caminhos, hashes e detalhes de execucoes privadas; agregados sem identificacao somente quando a autorizacao e a finalidade cobrem a divulgacao. Revalide a variante publica (nao empreste o PASS da prova interna). Se a fronteira recusar, redija e reavalie antes de enviar; nao procure outro canal para contornar.
   - **Regra fail-closed:** erro de leitura/I/O, timeout, pasta ausente ou dado truncado nunca podem cair no ramo de sucesso nem virar zero/vazio — devem falhar explicitamente ou marcar `NAO_MEDIDO`, com ao menos um teste negativo de falha de coleta em todo portao critico.
2. **Saude funcional real**: nao aceite "HTTP 200" ou "arquivo existe". Exercite o fluxo real (consulta, persistencia, resposta semantica, saida de CLI, codigo de erro).
   - Liste pontos de entrada, superficies e clientes relevantes; a prova CLI nao cobre automaticamente teclado, GUI, API ou dispositivo. Verifique acao pela entrada publica e efeito observavel.
   - Mudanca opcional precisa preservar tambem a entrada padrao, sem ativacao implicita: exercite a mesma interface com a opcao ausente e explicitamente habilitada, e o formato/estado persistido de ambas conforme o contrato. Execute a regressao exigida pelo projeto no snapshot final, incluindo testes antigos afetados; compare comando, ambiente e resultado com a CI. Prova focal verde nao qualifica a regressao total; se a CI falhar, preserve o erro, reproduza o caso, corrija o contrato ou a implementacao segundo a especificacao (nao altere o comportamento correto apenas para satisfazer uma expectativa desatualizada), e revalide antes de promover.
   - Em apps interativos, mantenha um mapa operavel curto por funcionalidade (o que existe, como o usuario chega la, como acionar e o que costuma mentir). Video ou trace entra como anexo da prova, nunca no lugar da revisao de diff em area critica.
   - **Telas, UI, 2D/3D e jogos ([prova-pratica-visual.md](../../docs/provas/prova-pratica-visual.md)):** abra o app/pagina/cena real com renderizacao ativa, capture e inspecione visualmente os estados criticos (desktop, compacto, alto contraste/escala e renderers suportados) e teste interacao real. Sem display/GPU, declare a camada visual como `NAO_MEDIDO` — nunca promova `--headless` a `PASSOU` visual.
   - Se não estiver claro o que ainda passaria com o comportamento errado, escolha pelo risco no [repertório de testes](../../docs/repertorio/qualidade/catalogo.md) e registre qual controle separa o correto do defeituoso. Consulta opcional, sem ferramentas obrigatórias.
   - **Aceite causal do cenario:** para resultado com efeitos encadeados, execute a jornada pela entrada real, na escala e fronteira declaradas; confira cada consequencia material na fonte canonica, inclusive efeitos atrasados, parciais, recusas e alternativas plausiveis. Resultado de um modulo ou contagem de testes nao prova o objetivo. Revisor independente escolhe contraprova de cenario que poderia deixar checagens locais verdes, mas quebrar a jornada; confira tambem niveis pertinentes sem efeito e motivos de ausencia. Criterio material faltante ou nao medido bloqueia alegacao de completude, nao exige inventar efeito nem ampliar escopo. [Exemplo](../../docs/provas/cenario-causal.md).
   - **Escala semantica e horizonte:** para sistemas acumulativos, teste o volume, a duracao e as obrigacoes materiais do contrato em conjunto. Conservacao de saldo, throughput ou caminho feliz curto nao prova sustentabilidade. Compare cenarios adequadamente provisionados e contraprovas insuficientes; meca a distribuicao e desfechos por papel/coorte quando o agregado os esconder. Um checkpoint preparado e um ensaio curto nao provam campanha inteira; declare lacunas como `NAO_MEDIDO`.
   - **Agentes e rotinas:** se decisao repetida pretende progresso, defina oraculo material, janela/teto de repeticoes sem efeito, limite por intencao (nao somente por candidato) e motivo de parada. Uma proposta aceita nao prova trabalho concluido. Se o progresso depende de um limiar e a operacao consome tempo, recurso ou gera eventos concorrentes, meca o saldo apos todos os efeitos canonicos da operacao; teste um caso imediatamente abaixo do limiar, inclusive efeito liquido zero e repeticao, para detectar ponto fixo. Em sistemas com muitos agentes/entidades, confira ao longo do horizonte a distribuicao de elegibilidade, atividade e resultados por grupos materiais; contagem total ou sobrevivencia nao prova participacao, e grupos legitimamente inativos nao sao erro por si so. Preserve a trajetoria falha; diagnostique teste/harness, estrategia e motor separadamente.
   - **Identidade e custodia:** em consultas assincronas, fixe identidade imutavel, versao e escopo nos dois lados da resposta; recuse resultado obsoleto mesmo se o CAS posterior impedir escrita. Em reservas de tempo, recurso ou pessoa, prove exclusao no mesmo calendario/custodia canonica em ambas as ordens de chegada; nao use validacao isolada por modulo. A recuperacao do mesmo ID/ACK nao autoriza efeitos auxiliares sobre o compromisso mais novo. Em falta parcial de recursos, distinga obrigacao atomica de parcelas independentes pelo contrato: prove o que pode ser entregue sem inventar disponibilidade, duplicar pagamento ou marcar a obrigacao inteira como cumprida; se nada puder ser entregue, preserve recursos e falha explicita.
   - **Retencao e referencias duraveis:** se um registro canonico depende de uma fonte que tambem aparece em janela, cache, log ou projecao limitada, mapeie a vida util da referencia e de sua fonte. Prove a passagem real N→N+1 que retira a fonte da janela, reabra e execute a proxima acao legitima sem perder autoridade nem duplicar efeitos. A fonte deve continuar resolvivel na autoridade duravel (ou em certificado verificavel que preserve identidade, autoria, cronologia e efeito exigidos pelo contrato); ausencia ou fonte errada deve falhar fechada, nao virar aceite porque o log expirou. Limite explicito e expiracao legitima de direitos precisam de contrato e prova, nao retencao ilimitada por padrao. [Exemplo](../../docs/provas/transicoes-duraveis.md).
   - **Evolucao de contrato:** distinguir mudanca de representacao de mudanca de comportamento. Se migrar estado com compromisso pendente, preserve sua autorizacao e semantica anterior ou exija fronteira explicitamente quiescente. Prove prefixo historico, replay e retomada exatos; uma versao por contrato/feature declarada, nao por numero de arquivos.
   - Quando houver receita de teste, inclua seus bytes nos `inputs` da prova; distinga receita desatualizada, falha no teste e regressao observada. Omitido fica `NAO_MEDIDO`.
3. **Errata executavel (`templates/errata.md`, `engstack.py errata`)**: ao corrigir um bug real, escreva uma contraprova que:
   - **reprova** no commit/estado defeituoso exato;
   - **passa** no commit corrigido.
   - **Escada de correcao**: na 2a ocorrencia da mesma classe de defeito, promova a trava no nivel mais alto viavel (**arquitetura -> tipo/contrato -> check/lint -> teste -> doc por ultimo**), remova os exemplos antigos do padrao quebrado no repositorio e prove que a nova trava reprova o defeito real.
4. **Chaos local em pontos criticos ([chaos.md](chaos.md))**: em mudancas de risco alto ou dominio critico, ataque o diff localmente com mocks e dados 100% sinteticos (producao somente-leitura), classifique `KILLED` / `SURVIVED` / `INCONCLUSIVE` e promova ataques uteis a regressoes permanentes.
5. **Telemetria e saude sem ilusao**: em checagens de servico/release (Golden Signals e SLO burn), nunca faca media de percentis, exija janela completa/fresca e volume minimo; dado ausente ou atrasado e `UNKNOWN` (`NAO_MEDIDO`), nunca zero e nunca limpa incidente aberto.
6. **Honestidade operacional**:
   - `PASSOU`: comando executado agora, retorno valido e evidencia conferida.
   - `FALHOU`: comando executado e falhou (nao esconda).
   - `NAO_MEDIDO`: nao foi possivel executar (ferramenta ausente, sem ambiente alvo). Nunca promova `NAO_MEDIDO` a `PASSOU`.

## Prova de pronto

- `check` executado e limpo.
- `proof verify` (ou suite automatizada equivalente) executado com casos positivos e negativos.
- Correcao de defeito acompanhada de Errata executavel reproduzivel.

## Saidas novas e recibo

- Para uma saida prometida como nova, declare `"exigir_outputs_novos": true` e
  pelo menos um output. Inspect e run recusam preexistentes sem remove-los.
- Use diretorio temporario exclusivo, teste os bytes e efeitos esperados.
  Modo legado nao garante frescor; verify confere recibo e bytes, nao semantica.
- Recibo nao pode coincidir com spec, input ou output. A identidade do destino
  e conferida antes e depois do comando; a gravacao atomica troca o nome, sem
  escrever pelo inode anterior. Nao e sandbox de filesystem hostil concorrente.
