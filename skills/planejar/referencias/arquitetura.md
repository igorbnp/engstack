# Da necessidade ao desenho verificável (referência sob demanda)

Use em decisão material, risco médio/alto, mudança de fronteira, dados ou
arquitetura. Para ajuste simples, preencha apenas a linha do contrato e a prova.
Isto amplia a skill planejar, não cria uma fase obrigatória extra.

## 1. Requisitos e alvos

- **O quê / por quê:** identifique quem usa, objetivo, contexto, entrada/saída
  e erro relevante. Marque requisitos acordados e fora de escopo; tecnologia é
  restrição somente se realmente imposta. Dê ID estável ao requisito material
  (R-01, Q-01) e rastreie sua origem; não invente critérios de aceitação.
- **Qualidade:** priorize poucos atributos que afetam a missão (integridade,
  desempenho, acessibilidade, manutenção, fidelidade, segurança, entre outros).
  Concretize cada cenário importante em **fonte, estímulo, ambiente, artefato,
  resposta e medida**. Ex.: operador importa lote contendo linha inválida,
  catálogo local existente, processo CLI, recusa lote inteiro, zero registros
  incluídos ou alterados e código de saída previsto.
- Medida pode ser invariável, contagem, distribuição, orçamento e evidência
  observacional específica; não invente uma nota universal nem substitua juízo
  visual/uso real por um número. Distinguir validação da necessidade do usuário
  de verificação da implementação. Se a medida ainda não for comprovável,
  registre NAO_MEDIDO, o porquê e o próximo passo.

## 2. Arquitetura, decisão e custo

- Formule a pergunta que afeta os requisitos. Considere pelo menos a alternativa
  simples/atual e outra genuinamente distinta quando houver escolha material.
  Elimine a que viola uma restrição obrigatória antes de comparar vantagens.
- Mostre contexto, fronteiras relevantes, dependências, quem possui/escreve
  estado, ciclo de vida dos dados, transições/erros, recuperação e interfaces.
  Uma lista ou pequeno diagrama basta; detalhe só decisões com efeito além da
  própria função/módulo. ADR existente guarda contexto, opções, tradeoffs,
  decisão, fontes, gatilho de reavaliação e reversibilidade.
- Compare custo de construir **e manter** durante o horizonte real: tempo humano
  e de agentes, implantação/operação, memória/latência, dependências,
  migração/rollback, carga cognitiva e custo de falhar. Use números medidos
  ou estimativas rotuladas com premissas; não compare pontos arbitrários.
  Se diferença não mudar decisão, mantenha solução mínima. O custo de uma
  investigação só se justifica se ela puder mudar uma decisão ou reduzir risco.
- Consulte fundamentos **quando discriminam** alternativas: invariantes,
  estados/grafos, representação e precisão numérica, complexidade de tempo e
  espaço com variável e tamanho real de entrada, concorrência e atomicidade,
  estatística/ruído. Demonstre um caso adverso e compare medição ao orçamento.
  Big-O não é latência; resultado de fixture não garante escala desconhecida.
  Não aplique padrões de arquitetura por prestígio. Para questão incerta,
  use a régua de pesquisa já existente, com limite e regra de parada.

## 3. Desenho, fatias e prova

- A arquitetura escolhe limites e contratos; o desenho decide os mecanismos que
  implementam esses contratos (API, estado, algoritmo, interação, dependências).
  Preserve informação dentro do módulo responsável; API estreita não significa
  dezenas de classes. Faça fatias verticais demonstráveis e registre IDs,
  dependências reais, arquivos/owner, prova e rollback na ficha-tarefa existente.
- Ligue requisito/atributo -> decisão (quando material) -> fatia/desenho ->
  prova observável. O mesmo teste pode atender vários requisitos se mostrar o
  efeito de cada um. Requisito sem prova e prova sem objetivo precisam correção.
  Cada vínculo requisito/fatia declarado exige prova positiva daquela entrega;
  se o requisito for crítico, contraprova negativa também naquele vínculo,
  não herdada implicitamente de outra fatia. A mesma execução pode ser
  referenciada em mais de uma fatia se comprovar cada efeito declarado.
  Uma fatia apenas preparatória deve ter seu próprio resultado verificável e
  ser registrada como dependência, sem reivindicar requisito ainda não atendido.
- Na integração, releia contrato e ADR, valide rastreio nas duas direções e
  atualize evidências a partir de execução real no commit/aparelho alvo. Prova
  desatualizada, FALHOU ou NAO_MEDIDO não autoriza fechar requisito obrigatório.
  Registre lacunas e obtenha redução de escopo explícita quando necessária.
  Revisão semântica independente continua necessária conforme risco.

## Rastreio opcional executável (muitas fatias/risco)

Use a tabela do contrato ou, quando IDs se espalham por vários artefatos, um
manifesto JSON mínimo. Não copie todos os requisitos em outra documentação;
os campos textuais podem apontar para as seções canônicas. Exemplo ilustrativo
(declaração planejada, sem prova executada):

```json
{
  "versao": 1,
  "requisitos": [
    {"id":"Q-01","origem":"CONTRATO.md#Q-01","tipo":"qualidade","alvo":"Lote invalido nao muda cadastro","critico":true,
     "cenario":{"fonte":"operador","estimulo":"lote invalido","ambiente":"acervo existente","artefato":"CLI e persistencia","resposta":"recusa lote","medida":"zero registros alterados e exit 2"}}
  ],
  "decisoes": [
    {"id":"ADR-01","referencia":"ADR-01.md","requisitos":["Q-01"]}
  ],
  "fatias": [
    {"id":"T-01","desenho":"importacao transacional","requisitos":["Q-01"],"decisoes":["ADR-01"]}
  ],
  "provas": [
    {"id":"P-01","tipo":"positiva","fatia":"T-01","requisitos":["Q-01"],"criterio":"lote valido gravado e reaberto","estado":"NAO_MEDIDO","evidencia":null},
    {"id":"P-02","tipo":"negativa","fatia":"T-01","requisitos":["Q-01"],"criterio":"linha invalida recusa lote inteiro","estado":"NAO_MEDIDO","evidencia":null}
  ]
}
```

Todos os requisitos listados são compromissos desta fatia/entrega; itens
adiados ficam fora do manifesto e no contrato com motivo. Decisões
arquiteturais são opcionais quando a fatia segue arquitetura já definida.
Execute, a partir do checkout Engstack, sem mutar projeto:
`python -m ferramentas.qualidade.rastreabilidade caminho/manifesto.json`.
Use `--entrega` para recusar pendências **declaradas**. O módulo verifica
IDs, referências e cobertura estrutural; não abre referências, não executa
e nem atesta mérito/proveniência de provas, conformidade do código, autoria
ou independência. Mesmo uma estrutura PASSOU não prova que a arquitetura
funciona. Use proof inspect/run/verify e revisão de contrato como sempre.
