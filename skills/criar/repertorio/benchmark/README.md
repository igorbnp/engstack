# Piloto de comparação visual cega (protocolo, não ranking de beleza)

## Decisão

**REFERÊNCIA + experimentar**, não promover como gate universal obrigatório.
Separar comparação de métodos de design, inspeção de pixels e prova funcional.
Engenharia não deve dar nota de beleza nem substituir a escolha do usuário.
O piloto não usa geração pareada por modelo, avaliador humano ou teste de uso;
dois mockups desenhados manualmente a partir do mesmo conteúdo servem apenas
para testar o mecanismo de coleta. Nenhum dado privado.

### Procedimento para um estudo real

1. Congelar antes: brief de produto, dados/textos e assets licenciados com
   digest, tarefas observáveis e critérios de sucesso/falha, estados,
   plataformas, viewports e orçamento. Definir baseline (método atual) e
   candidato (mudança específica). Mesma versão do modelo, esforço,
   ferramentas, insumos, limites de tempo e tokens, número de tentativas e
   condições. Registrar receita, commit, duração e consumo reais, incluindo
   falha/timeout; não selecionar apenas os melhores outputs depois de vê-los.
   Reservar briefs novos para validar ganho, separados do ajuste de regras.
2. Gerar ambas em contextos frios independentes, sem ver a outra solução.
   Renderizar com mesmo renderer, fontes, viewport, escala, tema e estado.
   Congelar outputs, capturas de estados relevantes e provas funcionais
   com digests. Mockup não equivale a produto instalado.
3. Coordenador sorteia A/B (balancear lados e ordem de tarefas por avaliador),
   mantém chave fora dos pacotes e só abre após fechar avaliações. Usar
   avaliador independente do autor; não informar método/modelo/tempo/custo.
   Compartilhar apenas subpasta do avaliador, revisar conteúdo, metadados
   de PNG e recibos para não revelar autoria. O programa verifica IDs
   declarados, não as pessoas nem vazamento semântico. Não executar HTML
   não confiável: captura congelada; tarefa interativa só em sandbox
   sintético autorizado, em passo separado.
4. Julgar separadamente:
   - criatividade: especificidade do contexto e diferença de composição
     pertinente, não só paleta; não premiar novidade inútil.
   - hierarquia: leitura, prioridade, ação principal e informação relevante.
   - legibilidade: contraste percebido, texto, densidade; medir contraste
     objetivo, teclado, foco e reflow em provas distintas.
   - acabamento: alinhamento, espaçamento, consistência e estados testados.
     Abrir screenshot em tamanho original, não inferir de thumbnail.
   - usabilidade: facilidade/obstáculos da mesma tarefa realmente executada,
     incluindo erro, foco, retorno e persistência. Sem interação, NAO_MEDIDO.
   - efeito: êxito, tempo, erros e observação concreta em recibo separado.
     PASSOU/FALHOU/NAO_MEDIDO por tarefa e alvo. Preferência não substitui
     funcionalidade; sucesso técnico não comprova estética.
   Aceitar A, B, empate, ambas inadequadas ou não medido por dimensão, motivo
   específico e evidência dos dois lados. Captura não prova acessibilidade.
5. Checar viés de posição: sessões independentes e ordem invertida do mesmo
   par, registrar repetição; medir mudança de preferência, não contar como
   novo brief. Humanos representam preferências individuais; IA independente
   é triagem, não substitui uso humano. Separar avaliações humana e IA;
   discordâncias por dimensão (kappa/alpha apenas com amostra e escala
   adequadas). Não misturar modelos, culturas, dispositivos e tarefas numa
   nota única. Sem revelação de método antes de fechar avaliação.
6. Relatar por dimensão e brief: control/candidate/empate/ambos inadequados/
   NAO_MEDIDO, fatos de uso, erros, tempos válidos e custo de geração.
   Mostrar denominador, discordâncias, condições e capturas. Empate, falha e
   ausência de prova não são zeros intercambiáveis. Repetições do mesmo
   usuário/brief são correlacionadas; não tratar votos como independentes.
   Com amostra suficiente, análise pareada pré-registrada (bootstrap por
   cluster de brief/avaliador ou teste de sinais com empates separados);
   antes, contagem descritiva. Começaria com 12 briefs retidos de famílias
   distintas (documento, dashboard, formulário, leitura, produto, visualização),
   duas seeds por braço, dois avaliadores cegos, uso humano quando objetivo
   envolve uso. Piloto exploratório sem generalização; estimar tamanho
   necessário conforme efeito/variação e custo. Este mecanismo não implementa
   análise inferencial, repetição pareada, geração nem votação de usuário.
7. Decidir com fatos: melhora da dimensão pretendida sem regressões em
   tarefas/acessibilidade, com opções e tradeoffs ao dono. Se ambas ruins,
   corrigir, não escolher a menos ruim. Não premiar só diversidade. Repetir em
   briefs novos até confirmar; sem aumentar cerimônia em bug trivial.

## Pesquisa primária e decisão

Consultada em 28/12/2026. Nada foi copiado/instalado dos repositórios externos;
versões fixas quando disponíveis, main móvel marcado.

- [VisAWI, Moshagen & Thielsch (2010), DOI:10.1016/j.ijhcs.2010.05.006](https://doi.org/10.1016/j.ijhcs.2010.05.006)
  ([manuscrito](https://www.uni-muenster.de/OWMS/uploads/drafts_thielsch/pdf/moshagen_2010.pdf)):
  sete estudos distinguem simplicidade, diversidade, cor e execução.
  **REFERÊNCIA**: dimensões distintas; não reproduzir questionário nem usar
  score validado de websites em outros contextos sem validação.
- [DesignPref v1, Peng et al., 2025](https://arxiv.org/abs/2511.20513v1):
  20 profissionais, 12 mil pares; alpha .25 para preferência binária.
  **REFERÊNCIA**: manter desacordo e gosto individual; não afirmar que IA
  conhece o gosto do usuário. O estudo força escolhas; aqui não forçamos.
- [Design Creativity Bench v2, 2026](https://arxiv.org/abs/2610.11539v2)
  e [repositório MIT](https://github.com/kombai-io/design-creativity-bench)
  (main consultado): separa originalidade, alcance criativo entre domínios
  e adequação ao brief; mede estrutura com projeções treinadas. A
  [subamostra pública](https://huggingface.co/datasets/Kombai/design-creativity-bench)
  de 20 tarefas não equivale ao conjunto do artigo. **REFERÊNCIA**:
  comparar estrutura e adequação, contraprova alteração só de cor.
  **ADIAR** embeddings/projeções: custo e calibragem; similaridade não prova UX.
- [FigmaEval v1, 2026](https://arxiv.org/abs/2611.32321v1),
  [rubrica fixed-v4](https://github.com/PCNNgyy/figmaeval/blob/main/benchmark/benchmarks/rubrics/fixed-v4.json),
  [evidência](https://github.com/PCNNgyy/figmaeval/blob/main/benchmark/docs/evaluation.md):
  84 briefs/783 telas, pré-gate de viabilidade, rubrica e arena humana
  cegas separadas. Repo distingue smoke demo de protocolo do artigo;
  tradução da rubrica mudou hash e não reavaliou resultados. **REFERÊNCIA**:
  congelar critérios e exigir evidência real, não similaridade de pixels.
  A [licença](https://github.com/PCNNgyy/figmaeval/blob/main/LICENSE)
  CC BY-SA do site não libera screenshots/dataset; não copiar.
- [Judging the Judges v9, 2025](https://arxiv.org/abs/2406.07791v9)
  mede viés de posição, repetibilidade e consistência; [MT-Bench/Arena
  v1, 2023](https://arxiv.org/abs/2306.05685v1) descreve também viés de
  verbosidade e autopreferência. **REFERÊNCIA**: inverter lados, repetir
  contexto frio, medir discrepância. Julgamento de texto não transfere à UI.
- [Design Arena metodologia](https://notes.designarena.ai/methodology/) e
  [Anthropic skill-creator comparator](https://github.com/anthropics/skills/blob/main/skills/skill-creator/agents/comparator.md)
  (main móvel): anonimizar versões, mesmo caso, fechar resultado antes de
  revelar. Design Arena usa Bradley-Terry; Anthropic agrega rubrica e
  desempates. **REFERÊNCIA**: comparação cega; **NÃO ADOTAR** Elo/vencedor
  global em amostra pequena ou critérios heterogêneos.
- [NN/g, Usability Testing 101](https://www.nngroup.com/articles/usability-testing-101/)
  e [success rate](https://www.nngroup.com/articles/success-rate-the-simplest-usability-metric/):
  definir tarefas, sucesso, tempo e erro; satisfação separada. Estudo
  qualitativo pequeno descobre problemas, não mede efeito populacional.
  **REFERÊNCIA**: usuário real, não apenas prints.
- [WCAG 2.2](https://www.w3.org/TR/WCAG22/) e
  [Playwright snapshots](https://playwright.dev/docs/test-snapshots):
  testes de contraste, foco, teclado e estabilidade de pixels; ambiente
  muda screenshot. [pixelmatch 8.0.0](https://github.com/mapbox/pixelmatch/blob/main/package.json)
  (ISC), [testes upstream](https://github.com/mapbox/pixelmatch/blob/main/test/test.js)
  incluem regiões de diferença locais, transparência, igualdade e tamanho
  incompatível. **REFERÊNCIA**: regressão no mesmo ambiente, contraprova
  de deslocamento; não converter diff baixo em beleza.
- Busca exploratória no X (site:x.com Design Arena blind, Design Creativity
  Bench, Design Skill Arena) não produziu post direto verificável pelo índice;
  achados confirmados em artigos, repositórios/páginas primárias acima.
  X não contou como evidência.

## Execução do piloto

Python stdlib e HTML estático. Browser opcional apenas para capturar páginas
fictícias e testar coletor; não é dependência do avaliador. Capturas acompanham
piloto. Sem modelo pareado, humanos, uso real, nota de beleza ou adoção.

    python3 -m unittest -v
    python3 pilot.py novo-diretorio-de-saida
    python3 bench.py validate-review novo-diretorio-de-saida/r1/packet.json novo-diretorio-de-saida/r1/synthetic-review.json

Abra apenas review.html na subpasta cega do avaliador. Copie o JSON exibido;
o smoke de UI também o salva. Inputs de geração em study-private.json,
coordinator-only.json contém seed/mapa. A alocação é reconstruída do study
e seed antes de descegar; compara mapa, digests e packets esperados e exige
todos avaliadores declarados. Não é antifraude/assinatura: custódia do study,
seed e arquivos antes da avaliação é responsabilidade humana. O programa
recusa campos extras, IDs/chaves repetidos, evidência ausente/adulterada,
orçamento incompatível declarado, autor como avaliador declarado, tarefas
contraditórias e selo/winner/score forçado. Recibo de interação exige tarefa,
critério, estado, tempo, erros, observação e ambiente; a validação estrutural
não comprova que o executor realmente fez a tarefa. O módulo não executa
artefatos arbitrários nem aprova estética. A evidência de interação deve
ser anonimizada e semanticamente examinada; recibos JSON são apenas
referências, não atestados. Os assets de origem são verificados novamente
antes de descegar. Estudo real necessita custódia externa dos registros.

### Evidência

17/17 testes stdlib. Duas páginas HTML renderizadas 1024x768 no Chromium,
listas em coluna lateral vs cartões em faixa, mesmo conteúdo JSON.
Dois revisores têm lados opostos, respostas **simuladas**, form real em
Chromium: imagens carregadas, campos, botão gerador e JSON válido,
nenhuma requisição externa observada pela página. Viewer screenshot
inspecionado. Nenhum tempo de uso/do modelo medido. Inversão do mapa A/B
com mesmos packet digests faria 2 votos sintéticos control virar candidate;
agora reconstrução rejeita. Remover avaliador de packet, review e chave
também falha. Não é proteção contra alteração coordenada de documentos. Também reprovam assinatura PNG sem pixels, truncamento, CRC inválido, dimensões diferentes do viewport declarado e tentativa de ocultar falha entre recibos. A validação PNG limita-se a 8 bits não entrelaçado (cinza/RGB/RGBA), largura e altura de 200–4096 pixels; o protocolo usa o viewport de saída em pixels a DPR 1. Não certifica a origem dos pixels. Cada estudo tem uma única coorte (humana, IA independente ou sintética), e não mistura votos. Recibo de geração deve corresponder à variante, contrato, modelo, esforço, ferramenta e contadores declarados; não pode ser o arquivo de conteúdo ou o recibo de outro braço. Capturas citadas exatamente idênticas em bytes (ignorando duplicações) não sustentam preferência visual por um lado, ainda que existam arquivos adicionais não citados, mas podem terminar empatadas ou ambas inadequadas; equivalência visual de bytes diferentes continua sendo juízo, não inferência do parser. Um efeito deve considerar todos os recibos declarados, inclusive falha e não medido, sem seleção de tentativas favoráveis.

Saída: MECHANISM_ONLY, dois revisores sintéticos, dois votos de **um único
par**, eficácia NAO_MEDIDO, approval NOT_AUTOMATED. Não atribuir
preferências reais. Proponho como ensaio opt-in para verificar se mudança
material da skill Criar melhora briefs retidos após revisão independente;
não como condição de merge de toda tarefa.

## Ensaio exploratório de três briefs inéditos

[Repertório versus método atual](ensaio-exploratorio/README.md) traz seis gerações frias e dois pareceres cegos independentes. Não foi submetido ao modo PAIRED_PROTOCOL porque consumo de tokens/tempo dos autores não foi instrumentado de modo comparável; é observação exploratória, não resultado do mecanismo sintético. Os dois avaliadores convergiram em ganhos de especificidade para dois briefs e perda de hierarquia em outros; o repertório segue opt-in.
