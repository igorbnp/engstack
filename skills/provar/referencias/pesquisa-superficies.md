# Pesquisa — receita e mapa de superfícies (2026-12-28)

Pergunta: como entregar a um agente frio a maneira real de verificar um
produto em todos os seus pontos de entrada, manter o mapa atual sem fingir
verificação nem multiplicar procedimentos?

## Origem e revisão primária

A pista veio de busca social no X; publicação direta de Matt Pocock não
acessível nesta pesquisa. A página [poteto.fyi: Lauren Tan XAi Grokbot](https://poteto.fyi/en/interviews/lauren-tan-xai-grokbot/)
é compilação não oficial, com referências à gravação original de 25/08/2026,
[YouTube](https://www.youtube.com/watch?v=Cmoh-yR-usA). A ferramenta abriu o
título da gravação original, não áudio/transcrição; não declaro ter assistido.
A compilação direciona para a discussão sobre executar o produto de verdade
(07:44), mapa dos caminhos do usuário (13:20) e evals de skills (21:25).
Não inferir qualidade pelos números de PRs relatados ou adotar merge autônomo.

Fonte primária de implementação consultada com GitHub connector: **cursor/plugins
pin 3f7f415a493a0d5d42c8a178469f0146e8e7f6a1**, pstack
[plugin 0.15.51](https://github.com/cursor/plugins/blob/3f7f415a493a0d5d42c8a178469f0146e8e7f6a1/pstack/.cursor-plugin/plugin.json),
[licença MIT Lauren Tan](https://github.com/cursor/plugins/blob/3f7f415a493a0d5d42c8a178469f0146e8e7f6a1/pstack/LICENSE).
Nenhuma instalação/execução de skill ou conteúdo externo.

- [create-verification-skill/SKILL.md](https://github.com/cursor/plugins/blob/3f7f415a493a0d5d42c8a178469f0146e8e7f6a1/pstack/skills/create-verification-skill/SKILL.md),
  blob 140d033: instrui descobrir execução/prontidão, drive real, evidência
  incluindo efeitos, isolamento e limpeza, preservar evidência após teardown.
  A entrega inicial roda apenas uma receita real; outras precisam estado
  não medido. A escolha de superfície principal e seed de 3–5 features
  permite deixar entradas secundárias fora do mapa.
- [maintain-verification-skill/SKILL.md](https://github.com/cursor/plugins/blob/3f7f415a493a0d5d42c8a178469f0146e8e7f6a1/pstack/skills/maintain-verification-skill/SKILL.md),
  blob a2680b9: higiene do índice, leitura independente do código, passagens
  reais, saúde depois de erro, reexecução de correções, separação de mapa,
  harness e bug do produto. Não editar produto na manutenção do mapa.
  Limite: varredura por feature/arquivo e um worker por feature não garantem
  cobertura de cada ponto de entrada, podem custar mais do que o risco justifica,
  não há inventário mecânico obrigatório no texto observado.
- Exemplo primário [Notes README](https://github.com/cursor/plugins/blob/3f7f415a493a0d5d42c8a178469f0146e8e7f6a1/pstack/skills/create-verification-skill/references/feature-map-example/README.md)
  (blob fb64570) declara que caminhos omitidos não são certificados por outro
  caminho, captura ação/resultado e precondições. [search.md](https://github.com/cursor/plugins/blob/3f7f415a493a0d5d42c8a178469f0146e8e7f6a1/pstack/skills/create-verification-skill/references/feature-map-example/search.md)
  (blob 1f8e57d) realmente especifica botão, atalho / e CLI, resultados positivos
  e vazios. [create-note.md](https://github.com/cursor/plugins/blob/3f7f415a493a0d5d42c8a178469f0146e8e7f6a1/pstack/skills/create-verification-skill/references/feature-map-example/create-note.md)
  (blob 2135756) lista também atalho n, mas a seção de receita dirige New note
  pelo botão e não demonstra n. O exemplo é documentação, não execução
  verificada. Um mapa por feature não assegura receita por entrada.
- [Issue #457, cursor/plugins](https://github.com/cursor/plugins/issues/457)
  (estado fechado na consulta): o relator descreve inventário original 72
  superfícies e 56 lacunas; após enumeração por cliente 171 superfícies e
  154 lacunas. API/SDK, hooks, agentes, webhooks eram omitidos. É relato do
  próprio projeto, não benchmark replicado. A skill consultada no pin ainda
  contém seleção de superfície principal; fechamento da issue não demonstra
  implementação de correção. Não encontrei teste automatizado de cobertura
  das receitas via busca por código nesse repositório; não alego inexistência
  de toda suíte. Reproduzi o problema no laboratório Acervo com uma entrada
  pública omitida (ver evidência aplicada), não nos sistemas do relator.
- [Guia verify-and-ship](https://github.com/cursor/plugins/blob/3f7f415a493a0d5d42c8a178469f0146e8e7f6a1/pstack/docs/guide/06-verify-and-ship.md)
  enfatiza prova real e apresentação de artefatos; configuração/instalação,
  modelos, automação de revisão/envio e integração específica não são
  necessários no EngStack.

## Comparação e limites

EngStack base 1e52039 já pede prova positiva/negativa, saúde funcional,
evidência por perfil, teclado/controle em Godot e check/proof separados.
Lacuna: ausência de fonte de continuidade explícita que enumera pontos de
entrada de um produto e liga cada um a ação e observável, versão e estado de
evidência. Não duplicar o runner proof e a skill revisar.
- **ADOTAR:** inventário independente de entrypoints de cliente, receita curta
  de projeto reutilizando harness, mapa por ID, evidência por entrada,
  manutenção de drift sem alterar produto, prontidão e limpeza segura.
- **REFERÊNCIA:** formato de feature-map de pstack, ideia de revisão por fonte
  seguida de ação real, passagem proporcional ao risco. Não exigir arquivos
  separados por feature, um agente por linha ou toda jornada em ajuste trivial.
- **ADIAR:** instalação pstack, automação de PR/deploy, execução de comandos
  declarados por mapa, scraping genérico que presume descobrir todos os produtos.
  Ferramenta opcional compara apenas estrutura de inventário e mapa; uma revisão
  observada dos arquivos/commit detecta origem/prova STALE; não atesta nenhuma
  ação ou prova só porque a referência existe.

Regra de parada: lacuna reproduzida na fonte primária e em fixture de produto,
checker recusando entrada ausente/revisão obsoleta, e exercício real das
entradas no produto delimitado. Comparação causal de eficácia/tempo/tokens com
pstack, execução de skills externas e revisão independente da mudança:
NAO_MEDIDO. Não certificar GUI/gamepad/Windows/API física pelo ensaio de CLI e
biblioteca em Linux.

### Ensaio aplicado

Projeto Acervo independente: pai `905cf34b091c327b29ab7e0497006d4314716dc9`
e clone de aplicação `5f6a8939384502fad63920a10dc989f16e62fb3d`, produto
original intacto. Inventário obtido por AST dos comandos argparse, opções
de saída e exports declarados em __all__, sem ler o mapa. Revisão SHA-256
dos arquivos do pacote. Escopo Linux/Python do catálogo: 7 entradas CLI
(incluindo formato JSON distinto) e 8 exports biblioteca, todas 15 com
receitas reais em estados isolados. Proof oficial do pin: VALID. Verificador
de mapa: estrutura PASSOU, frescura PASSOU, 15 declarações PASSOU mas
produto/evidencia_executada NAO_MEDIDO pelo comparador. Remover lib-listar
do mapa: rc1, ID faltante. Alterar fonte em cópia descartável, refazer
inventário: rc1 STALE. Reetiquetar revisão do mapa sem reexecutar provas:
15 provas obsoletas e rc1. Nenhuma dessas contraprovas é regressão funcional
do Acervo. Inventário local não certifica descoberta dinâmica ou outros
destinos, e o comparador não verifica mudanças semânticas na receita por
si só: use proof com inputs do teste/receita versionados. A aplicação
retrospectiva não mede benefício causal nem cobertura universal.

### Correções após revisão independente

O primeiro comparador permitia usar um JSON combinado como os dois
manifestos e obter rc 0 em --entrega. Isso é autocomparação estrutural, não
defeito do produto. A correção recusa o mesmo caminho canônico ou alias
existente para o mesmo arquivo (samefile, inclusive hardlink) antes da
leitura e recusa o mesmo objeto na API. Arquivos distintos ainda não
provam descoberta independente.

O inventário inicial do Acervo deixava uma nova flag --csv invisível se
apenas a revisão fosse atualizada. Corrigido no clone de aplicação
`cdfb7f563bacbefd68669ebc45443a0e96d8a82e`: AST classifica nove declarações
explícitas de argumentos por parser e grafia (modificador compartilhado,
filtros, posicionais, formato ou versão); grupo de ajuda padrão inclui
global e quatro subcomandos. Denominador continua 15 entradas do recorte
contratado: sete CLI (quatro comandos, JSON, versão, grupo ajuda) e oito
exports biblioteca. Não representa cada combinação de opções, abreviações,
protocolos dinâmicos ou outra plataforma. Flag --csv, alias -j ou argumento
dinâmico ainda não classificados resultam em inventário NAO_MEDIDO,
inclusive entrega recusada com revisão ficticiamente reetiquetada no caso
--csv (15 entradas conhecidas, rc 1). As receitas reais das 15 entradas
foram reexecutadas após a classificação, incluindo filtro --status e ajuda
contextual; proof oficial VALID. Ver script contraprova_inventario.py e
evidências do clone; o produto Acervo original permanece intacto. Não
inferir descoberta universal por estas contraprovas.
