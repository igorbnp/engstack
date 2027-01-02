---
name: provar
description: Use ao provar uma entrega antes de declarar PASSOU; exige Errata executavel, provas positivas/negativas e saude funcional real.
---

# Provar

## Quando usar

- Antes de declarar qualquer tarefa de construcao, correcao, seguranca ou entrega como `PASSOU`.

## Quando NAO usar

- Rascunho exploratorio descartavel explicitamente marcado como nao verificado.

## `check`, provas reais e `proof` opcional

- **`check`** (`engstack.py check`): verificacao rapida e barata de higiene, segredos, PII e regras estaticas.
- **Portao real de entrega**: `check` limpo + testes reais do comportamento prometido + revisao independente/sandbox.
- **`proof`** (`engstack.py proof inspect|run|verify`): utilitario experimental/opcional mantido por retrocompatibilidade (`templates/prova.json`); nao e passo padrao nem portao de seguranca.
- **`doctor`**: preflight barato e de escopo declarado. Versao de CLI nao prova o runtime/servico/driver exigido pela tarefa. Antes de investir no produto, rode uma sonda curta pela entrada real relevante (ex.: abrir e fechar navegador local, executar cena minima, ler/escrever banco descartavel), sem efeitos no ambiente real. Se a sonda nao for possivel, declare `NAO_MEDIDO` e nao promova versao a prontidao funcional. Limite do preflight: [preflight-escopo](../../docs/provas/preflight-escopo.md).

## Fluxo

1. **Provas positivas e negativas**: todo controle critico precisa de:
   - caso **positivo** (o uso valido funciona como esperado);
   - caso **negativo** (entrada invalida, erro ou violacao e rejeitada — evita falso `PASS`).
   - Se comparador ou conversao puder alterar o que conta como igual, declare a equivalencia do contrato (valor, tipo/estrutura, identidade ou bytes). Conforme o risco, prove a recusa de um falso igual e, quando houver, o aceite de representacoes diferentes que o contrato considera equivalentes.
   - em limiares quantitativos, compare o valor medido sem arredondar; preserve esse valor como evidencia e formate so para apresentacao. Exercite casos abaixo, no limite e acima.
   - Quando congelar oraculo, fixture ou contrato consumido por maquina, valide com o parser/esquema da execucao antes de selar o hash. Se houver erro tardio, preserve a entrada original e a errata sem reescrever criterios apos observar resultados.
   - Se uma decisao depende de um resumo calculado ou da completude de casos, fixe os requisitos/oraculo antes da execucao, fora do item avaliado. Recalcule a conclusao dos registros primarios pertinentes; conferir outro agregado consistente entre si nao basta. Inclua contraprova de resumo falso, requisito omitido ou medida ausente, conforme o risco. Ausencia de medida nao vira sucesso. [Exemplos](../../docs/provas/origem-e-medicao.md).
   - **Regra fail-closed:** erro de leitura/I/O, timeout, pasta ausente ou dado truncado nunca podem cair no ramo de sucesso nem virar zero/vazio — devem falhar explicitamente ou marcar `NAO_MEDIDO`, com ao menos um teste negativo de falha de coleta em todo portao critico.
2. **Saude funcional real**: nao aceite "HTTP 200" ou "arquivo existe". Exercite o fluxo real (consulta, persistencia, resposta semantica, saida de CLI, codigo de erro).
   - Liste pontos de entrada, superficies e clientes relevantes; a prova CLI nao cobre automaticamente teclado, GUI, API ou dispositivo. Verifique acao pela entrada publica e efeito observavel.
   - Em apps interativos, mantenha um mapa operavel curto por funcionalidade (o que existe, como o usuario chega la, como acionar e o que costuma mentir). Video ou trace entra como anexo da prova, nunca no lugar da revisao de diff em area critica.
   - **Telas, UI, 2D/3D e jogos ([prova-pratica-visual.md](../../docs/provas/prova-pratica-visual.md)):** abra o app/pagina/cena real com renderizacao ativa, capture e inspecione visualmente os estados criticos (desktop, compacto, alto contraste/escala e renderers suportados) e teste interacao real. Sem display/GPU, declare a camada visual como `NAO_MEDIDO` — nunca promova `--headless` a `PASSOU` visual.
   - Se não estiver claro o que ainda passaria com o comportamento errado, escolha pelo risco no [repertório de testes](../../docs/repertorio/qualidade/catalogo.md) e registre qual controle separa o correto do defeituoso. Consulta opcional, sem ferramentas obrigatórias.
   - Quando houver receita de teste, inclua seus bytes nos `inputs` da prova; distinga receita desatualizada, falha no teste e regressao observada. Omitido fica `NAO_MEDIDO`.
3. **Errata executavel (`templates/errata.md` para o relato e `errata.json` para o registro JSON do `engstack.py errata`)**: ao corrigir um bug real, escreva uma contraprova que:
   - **reprova** no commit/estado defeituoso exato;
   - **passa** no commit corrigido.
   - Registre no JSON (`errata.json`) e confira as duas pontas com o fluxo `errata` (`--registro errata.json`, `executar --antes`, `corrigir --commit-correcao`); o modelo Markdown e relato humano, nao registro da CLI. Guia: [errata-concorrente.md](../../docs/provas/errata-concorrente.md).
   - **Escada de correcao**: na 2a ocorrencia da mesma classe de defeito, promova a trava no nivel mais alto viavel (**arquitetura -> tipo/contrato -> check/lint -> teste -> doc por ultimo**), remova os exemplos antigos do padrao quebrado no repositorio e prove que a nova trava reprova o defeito real.
4. **Chaos local em pontos criticos ([chaos.md](chaos.md))**: em mudancas de risco alto ou dominio critico, ataque o diff localmente com mocks e dados 100% sinteticos (producao somente-leitura), classifique `KILLED` / `SURVIVED` / `INCONCLUSIVE` e promova ataques uteis a regressoes permanentes.
5. **Telemetria e saude sem ilusao**: em checagens de servico/release (Golden Signals e SLO burn), nunca faca media de percentis, exija janela completa/fresca e volume minimo; dado ausente ou atrasado e `UNKNOWN` (`NAO_MEDIDO`), nunca zero e nunca limpa incidente aberto.
6. **Honestidade operacional**:
   - `PASSOU`: comando executado agora, retorno valido e evidencia conferida.
   - `FALHOU`: comando executado e falhou (nao esconda).
   - `NAO_MEDIDO`: nao foi possivel executar (ferramenta ausente, sem ambiente alvo). Nunca promova `NAO_MEDIDO` a `PASSOU`.

Para promover artefato a ativacao ou uso real, siga o [contrato de entrega](../../perfis/entrega.md) (estados `PASSOU`/`FALHOU`/`NAO_MEDIDO` e recibos).

## Prova de pronto

- `check` executado e limpo.
- Testes reais executados com casos positivos e negativos; revisao independente/sandbox quando aplicavel.
- Correcao de defeito acompanhada de Errata executavel reproduzivel.

## Saidas novas e recibo (`proof` opcional)

So para o utilitario experimental `proof`: para saida nova, declare `"exigir_outputs_novos": true` e output; inspect/run recusam preexistentes sem remove-los. Use diretorio temporario exclusivo; `VALID` confere bytes do recibo sem reexecutar nem provar semantica; recibo ausente e `NAO_MEDIDO` (2). Recibo nao coincide com spec/input/output e a identidade do destino e conferida antes/depois.
