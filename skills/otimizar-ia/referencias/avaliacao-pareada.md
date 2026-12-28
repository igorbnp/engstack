# Avaliação pareada de um método/skill (opt-in)

**Quando vale a pena:** antes de adicionar cerimônia, trocar ferramenta, modelo,
prompt ou regra que promete economia/qualidade. Não é requisito de uma tarefa
comum nem um sistema de telemetria. Uma prova funcional verde mede o produto;
não mede o ganho do método.

## Preparar e executar

1. Hipótese e decisão antes do teste ("aumenta correção sem degradar X", ou
   "mesma qualidade com menos trabalho"). Congele brief, fixture, oráculo,
   smoke, requisitos de handoff, casos (marque falhas críticas), modelo/versão,
   esforço, ambiente, ferramentas, relógio e orçamento. Guarde plano e SHA-256
   antes de executar; preserve também desistências e erros de ambiente.
2. Use tarefas inéditas da distribuição de uso, com casos positivos, negativos
   e regressões. Calibre o oráculo com pelo menos solução válida e contraprova
   inválida, sem impor implementação específica. Se a tarefa já foi usada para
   ajustar o método, mantenha outra para confirmação. Não mostre oráculo,
   soluções ou outra execução ao autor; use contexto frio e checkout separado.
3. Uma condição por braço (mesmo tratamento planejado, não a mesma identidade
   de autor). Alterne/sorteie atribuição e ordem antecipadamente, execute ambos
   os braços, mantenha os pares que falharam ou não foram medidos no denominador.
   Não contabilize subcasos de uma única tarefa como repetições independentes.
4. Registre os marcos desde o início de cada execução, usando o mesmo relógio
   monotônico quando possível. O **smoke** deve ser o mesmo comando imutável
   observado passar. O **handoff comum** é o mesmo entregável e as mesmas
   condições de aceite (por exemplo código, testes funcionais, README e
   commit local); seus bytes não precisam ser idênticos. Registre recibos
   específicos do método **depois do handoff**, quando houver. Tempo entre
   handoff e último recibo é cauda observada, inclui espera e não estima todo
   o custo do método (parte do trabalho pode ocorrer antes do handoff).
5. Um revisor não autor recebe artefatos anonimizados e o mesmo oráculo fixo.
   Grade o produto executado, não o relato, volume de Markdown ou número de
   skills carregadas. Ligue julgamento e prova à revisão do artefato e à
   revisão do oráculo. Verifique a contraprova, incertezas de cobertura e a
   cauda também por evidência; só revele os rótulos após coletar os resultados.
   Se o ambiente não executou, é NAO_MEDIDO, não vitória nem derrota funcional.
6. Mostre estado/contagem de cada caso, pares previstos e faltantes, tempos de
   cada marco, cauda, tokens/custo quando realmente observados. Só compare
   unidades, contratos, janelas e condições iguais. Não misture tempo até
   primeira validação com até commit ou até recibos. Não use falha ou resultado
   incompleto como "mais rápido que a solução correta". Uma amostra pequena é
   exploratória; repetir em tarefas novas e medir variação antes de promover.

## Registro executável opcional (stdlib, somente leitura)

```sh
python -B -m ferramentas.qualidade.pareado testes/fixtures/pareado/plano.json testes/fixtures/pareado/resultados.json
python -B -m ferramentas.qualidade.pareado testes/fixtures/pareado/plano.json testes/fixtures/pareado/resultados-marcos-divergentes.json
```

Os dois exemplos são **dados sintéticos**, não medições de desempenho. O
segundo mantém 55 s até smoke no braço A e 119 s até handoff no B; ambas as
comparações temporais resultam NAO_MEDIDO. O primeiro mostra delta zero no
handoff, delta 15 s no smoke e cauda de 19 s só no B. Zero medido ≠ desconhecido.

Copie/adapte os dois JSONs quando houver decisão a investigar. O contrato é:

- Plano: condições e hashes das entradas congeladas (`fixture_pin` pode ser
  commit Git de 40 hex ou SHA-256), métodos/revisões A/B distintos, pares
  previstos e ordem (`AB`/`BA`/`SIMULTANEA`), lista de casos e criticidade.
  O hash SHA-256 dos **bytes do plano**, não outro formato, entra em resultados.
- Resultados: objeto de pares, braços ou par ausente, condições **observadas**
  (null se não confirmadas), papéis com identificadores pseudônimos e guardas
  de desenho (contexto frio, isolamento, oráculo oculto, oráculo calibrado,
  julgamento cego, atribuição prévia). `oraculo_calibrado` só é true quando
  houve caso válido e contraprova inválida da revisão exata do oráculo: false,
  null ou campo ausente mantêm a comparação NAO_MEDIDO (registro antigo
  permanece descritivo). Registre o início de cada execução em UTC como âncora e
  marcos em milissegundos decorridos, com hash do contrato e da evidência do
  marco. No handoff, registre também o pin entregue. `extra` contém somente
  fim adicional e hash da evidência.
- Julgamento: identificador independente dos dois autores, pin do artefato
  realmente julgado, hash do oráculo, hash do recibo e estados por caso.
  Referências são SHA-256; recibo por suíte pode servir a vários casos se
  discriminar casos individuais. Caso ausente/não executado é NAO_MEDIDO.
- Tokens e custo opcionais: valor inteiro na unidade declarada (ex.: tokens
  totais ou centavos BRL), janela e evidência. Compare a mesma janela/unidade
  apenas; `extra` específica do método é observação, não entrega equivalente.
  Nunca substitua tokens por caracteres; ausência é null.

O programa verifica estrutura e consistência das **declarações**, não
autentica arquivos por hashes, relógio, identidade, independência ou
pré-registro, nem executa testes. Cabe ao revisor conferir os bytes, os
comandos e o resultado real antes de confiar nas referências. A ferramenta
não vê ou lê traces privados; mantenha recibos sensíveis em armazenamento
autorizado e publique somente síntese consentida. Se algum controle for
desconhecido/divergente, o delta fica null/NAO_MEDIDO. Falha funcional
observada continua FALHOU mesmo com outros casos sem prova; não se calcula
delta de tempo até handoff se algum braço não passou o oráculo completo
ou se o pin do handoff não é exatamente o pin julgado. Se os recibos foram
commitados depois, reavalie o pin comum, em vez de presumir equivalência
com o artefato final.
O smoke é só o primeiro marco, mesmo que o produto depois não passe.
A CLI retorna 0 se o relatório foi gerado, não como aprovação da variante;
1 significa registro malformado/divergente. Entrada JSON UTF-8; saída JSON
usa escapes ASCII sem perder texto ao decodificar, inclusive caracteres
suplementares. Surrogates isolados em texto são erro controlado. O resultado causal permanece
NAO_MEDIDO: o programa não testa significância nem decide adoção.

Pesquisa e aplicação: [evidência comparativa](../../../docs/pesquisas/2026-12-28-avaliacao-pareada.md).
