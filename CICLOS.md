# Ciclos limitados de qualidade

## Contrato e fronteira

O ciclo e um **registro de experimentos declarados**, nao um executor.
O objetivo e retomar uma investigacao sem contar duas vezes o mesmo defeito,
confundir falta de medida com sucesso ou mudar a regua de comparacao.
Antes de iniciar, fixe o resultado observavel no contrato de tarefa e referencie-o
em `meta`; fixe artefato/versao em `baseline`, lentes, efeitos proibidos e
orcamento (rodadas e unidades de esforco, por exemplo ensaios ou minutos).
Nao use uma nota universal para combinar dimensoes diferentes.

Para trabalhar em Modo Casa, roteie a tarefa, conduza os ensaios autorizados
separadamente (em ambiente descartavel ou de teste) e preserve as provas reais.
A pesquisa continua sendo `route --intencao pesquisar`: leitura, fontes e
hipoteses nao contam como ensaios. O ledger nao inicia agentes, executa comandos,
acessa rede/alvos, abre PR, altera produto, autoriza acoes ou decide deploy.
O orquestrador verifica as referencias e os resultados reais antes de agir.

## Estado local portavel

```bash
python engstack.py ciclo iniciar config.json estado.json
python engstack.py ciclo registrar estado.json rodada.json
python engstack.py ciclo resumo estado.json
python engstack.py ciclo cancelar estado.json
```

A saida e JSON; rc 0 indica operacao aceita, rc 2 entrada/estado recusado.
O estado v1 guarda contrato, SHA-256 do contrato e eventos; resumo, dedup,
contadores e parada sao calculados por replay. O SHA detecta mudanca acidental,
nao e assinatura nem prova de autenticidade. Mude a regua abrindo outro ciclo;
nao reescreva o estado. Reenviar o mesmo evento e idempotente; reaproveitar ID
com payload diferente e recusado. Cancelamento preserva o historico e encerra
novos registros. O arquivo de estado pode ser versionado ou copiado entre hosts,
mas nao mescle ledgers concorrentes automaticamente. Use **um escritor por vez**:
lock exclusivo cobre leitura/validacao/gravacao, arquivo temporario no mesmo
diretorio e substituicao atomica. Se um processo morrer deixando `.lock`,
verifique que nao ha escritor ativo antes de remover o lock abandonado.
Nao mantenha escritores em hosts diferentes sobre o mesmo estado.

Use identificadores opacos ASCII para meta, atores, referencias de evidencias,
versoes, componentes e demais campos. Nao grave nomes pessoais, emails,
credenciais, logs brutos, caminhos absolutos ou dados reais. A validacao de
identificadores e de segredos nao substitui a revisao de PII antes de versionar.
Evidencias sao referencias declaradas: o programa nao abre, autentica ou
certifica esses artefatos, autores ou sua independencia. Nao interprete
`confirmado`/`refutado` declarados como prova verificada ou votos majoritarios.
O resumo sempre identifica evidencia `DECLARADA_NAO_VERIFICADA` e veredito de
produto `NAO_MEDIDO`. Use `proof` e revisao independente para a prova funcional.

## 1. Descoberta exploratoria

Exemplo de `config.json` para uma fixture de lista:

```json
{
  "id": "lista-1",
  "trilha": "descoberta",
  "baseline": "fixture-v1",
  "meta": "contrato-retorno",
  "lentes": ["retorno", "entrada"],
  "efeitos_proibidos": ["perda"],
  "orcamento": {"rodadas": 5, "unidades": 12, "unidade": "ensaios"}
}
```

Exemplo de `rodada.json` (referencias ficticias, nao provas executadas):

```json
{
  "tipo": "rodada",
  "id": "r-1",
  "baseline": "fixture-v1",
  "experimento": "ensaio-1",
  "custo": 2,
  "lentes": {
    "retorno": {"status": "FALHOU", "evidencia": "observacao-1"},
    "entrada": {"status": "PASSOU", "evidencia": "observacao-2"}
  },
  "efeitos": {"perda": {"status": "PASSOU", "evidencia": "observacao-3"}},
  "achados": [
    {
      "identidade": {"componente": "lista", "invariante": "foco-restaurado", "gatilho": "voltar"},
      "lente": "retorno",
      "situacao": "confirmado",
      "papeis": {
        "cacador": {"ator": "papel-a", "evidencia": "relato-1"},
        "cetico": {"ator": "papel-b", "evidencia": "contraprova-1"},
        "arbitro": {"ator": "papel-c", "evidencia": "decisao-1"}
      }
    }
  ]
}
```

- O cacador registra observacao e hipotese. O cetico tenta reproduzir ou refutar
  pela entrada real. O arbitro inspeciona as provas, nao conta votos. Somente
  `confirmado` e `refutado` exigem os tres papeis e referencias distintas;
  `pendente` e `NAO_MEDIDO` exigem apenas cacador. Confirmado exige observacao
  FALHOU na lente; refutado exige lente medida. A identidade canonica usa a
  tupla componente/invariante/gatilho, nao titulo ou severidade. Use os mesmos
  IDs para o mesmo defeito; sinonimos diferentes precisam de reconciliacao humana.
- Cada lente/efeito omitido vira `NAO_MEDIDO`; explicite quando possivel como
  `{"status":"NAO_MEDIDO","motivo":"ferramenta-ausente"}`. Barreiras sem medida
  efetiva e falha de ferramenta nao sao `PASSOU` nem falha do produto.
- Registre novas observacoes identificadas e um experimento distinto por rodada;
  nao reutilize referencia de observacao anterior. Uma rodada seca exige todas
  as lentes e efeitos previstos medidos, efeitos proibidos ausentes, nenhuma
  identidade nova nem mudanca de situacao e nenhuma pendencia (inclusive de
  rodada anterior). Falha repetida conta como conhecida somente se o mesmo
  defeito confirmado estiver novamente associado a lente original nessa rodada.
  Falha sem explicacao, lente faltante ou `NAO_MEDIDO` quebra a sequencia.
- Pare por orcamento, cancelamento ou duas rodadas secas consecutivas.
  Saturacao de descoberta nao significa ausencia de defeitos: os confirmados
  permanecem visiveis. Se o artefato mudar, abra ciclo com novo baseline.

## 2. Carga e stress

Use a mesma estrutura, com `trilha: "carga"`, e acrescente ao config:

```json
{"carga": {
  "modo": "stress", "unidade_carga": "itens", "niveis": [1, 10, 100],
  "metrica": "latencia", "unidade_metrica": "ms",
  "direcao": "menor", "limite": 50, "protocolo": "procedimento-1"
}}
```

Em carga normal (`modo: "carga"`), meca se o volume planejado respeita o limite.
Stress e a investigacao controlada de fronteira, nunca licenca para exceder
limites de seguranca. Execute em alvo de teste autorizado, nao no ledger.
A rodada inclui `carga` com medidas ordenadas do primeiro nivel (baseline)
ao ultimo nivel efetivamente experimentado; por exemplo, um registro parcial:

```json
{"carga": {"protocolo": "procedimento-1", "medidas": [
  {"nivel": 1, "medida": {"status": "PASSOU", "evidencia": "carga-1", "valor": 3}},
  {"nivel": 10, "medida": {"status": "PASSOU", "evidencia": "carga-2", "valor": 25}}
]}}
```

Fixe a mesma unidade, metrica, direcao (menor/maior) e protocolo de observacao.
`NAO_MEDIDO` usa motivo em vez de valor/evidencia. O resumo registra carga
incompleta separadamente, compara cada nivel ao limite e identifica escalada
irregular apos um nivel nao medido/falhou/excedeu limite. Pare por
`VOLUME_PLANEJADO`, `LIMITE_OPERACIONAL`, orcamento ou cancelamento, nao por
rodadas secas. Uma falha ou violacao de limite e evidencia para o arbitro,
nao autorizacao para continuar testando.

## 3. Experimentos de melhoria

Use `trilha: "melhoria"` e acrescente ao config uma unica metrica por
experimento/ciclo (novas dimensoes requerem outras provas/contratos):

```json
{"melhoria": {"metrica": "latencia", "unidade": "ms",
              "direcao": "menor", "delta_minimo": 2, "protocolo": "procedimento-1"}}
```

A rodada deve identificar baseline fixo, hipotese e candidato isolado,
com observacoes distintas de controle e candidato pelo mesmo protocolo:

```json
{"melhoria": {
  "protocolo": "procedimento-1", "baseline": "fixture-v1",
  "candidato": "fixture-candidata", "hipotese": "hip-1",
  "controle": {"status": "PASSOU", "evidencia": "controle-1", "valor": 10},
  "medida": {"status": "PASSOU", "evidencia": "candidato-1", "valor": 7}
}}
```

Variar uma coisa por vez, medir controle e candidato em condicoes equivalentes,
alternar controles quando houver ruido e verificar todos os efeitos proibidos
sao tarefas do experimentador. `KEEP` indica candidato com ganho medido
declarado ao menos igual a variacao minima, todas as guardas/lentes aprovadas
e sem achados pendentes. Nao integra nada automaticamente nem compara
candidatos de protocolos diferentes. `DISCARD` indica falta de ganho suficiente
ou falha do candidato/guarda; empate exato, controle ausente/falho ou falta de
medida sem outra falha explicitada produz `INCONCLUSIVO`. Nenhum empate prova
superioridade; simplicidade deve ser demonstrada por outro criterio.
Dupla rodada seca so conta descartes comparaveis (controle e candidato validos),
sem novos/pendentes achados, falha de lente ou guarda. KEEP reinicia a sequencia;
novo baseline apos adotar uma mudanca exige novo ciclo.

## Provas e limites

`python -m unittest discover -s testes -p test_ciclo.py -v` exercita replay,
trilhas distintas, idempotencia, concorrencia de escritores e CLI local.
O programa verifica schema, referencias, regras de transicao e calculos,
nao executa os experimentos ou verifica as evidencias. Resultados de sistemas
reais, independencia de agentes, benchmark de ferramenta e compatibilidade
entre hosts precisam de provas proprias. O conceito combina saturacao
exploratoria, contraditorio, gates e aprendizagem por ciclos controlados;
nao importa scripts de terceiros, nao oferece loop infinito e nao transforma
uma contagem de rodadas em certificado de qualidade.
