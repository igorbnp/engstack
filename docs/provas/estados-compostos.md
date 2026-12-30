# Prova focal: composição visual e continuidade da interação

**Escopo:** complemento do [contrato de entrega](../../perfis/entrega.md), não novo catálogo, biblioteca ou métrica de estética. Use somente quando o efeito composto ou a transformação do layout integra uma jornada prometida. O resultado observado é o que a pessoa consegue ler/acionar, não a cor declarada ou a quantidade de eventos enviados.

## Escolher os casos antes de executar

| Risco | Casos pertinentes e testemunha | O que não demonstra |
|---|---|---|
| Cores opacas, sem composição | Tokens + render no alvo; texto e controles reais, estado afetado. | Tokens verdes não medem opacidade de ancestral, seleção, textura, foto ou painel sobreposto. |
| Combinação de estados | Enumere os estados alcançáveis que compartilham a região de texto/controle: tema × seleção × intensidade × estados simultâneos (hover/foco/erro quando pertinentes); reduza os incompatíveis e justifique amostragem por risco. Cubra combinações de falha conhecidas mesmo que uma matriz pairwise já passe. Inspecione a região pior, não só a média do quadro. | Uma combinação verde não autoriza as outras. Não criar produto cartesiano de estados sem relação causal. |
| Efeitos repetíveis ou cumulativos | Comece sem efeito, um, dois, três; se houver teto, teste abaixo/no/acima e repetição/remover/reaplicar. Se não houver teto lógico, demonstre um limite de composição (p.ex. unir a região com opacidade limitada sem perder identidades/ações individuais) e teste uma sequência representativa. | 12 repetições nesta sonda não provam infinitude nem se tornam mínimo universal. Um número de objetos na tela não é prova do limite de alfa. |
| Transformação responsiva, reflow, reconstrução de controles | Comece usando teclado, transforme a mesma sessão em ambos os sentidos; observe identidade lógica, foco visível e a próxima ação **com efeito exatamente uma vez**. Se a origem some, escolha antes o destino funcional justificável. Prove também que uma ação independente em foco não é sequestrada. | Abrir telas já em cada tamanho ou refocar após resize esconde abandono; manter `document.activeElement` sem poder operar também não basta. |
| Geometria decidida por estado que ela mesma altera | Ex.: indicador ocupa espaço conforme posição; a nova geometria muda a posição e o indicador novamente. Observe estado, tamanho/posição e efeito por frames sucessivos após mudança real. Fixe prazo e janela de estabilidade antes; exija convergência e rejeite ciclo, inclusive 1px. Use evento/condição observável, não espera arbitrária. | Um screenshot, evento de resize isolado ou um sleep longo não demonstra estabilidade. Esta família **não foi ensaiada** na sonda abaixo: exigir prova da aplicação quando pertinente. |

Para composição, determine a cor efetiva da tinta e do fundo **adjacente** depois de transparência, mistura, camadas e texturas. Use inspeção do renderer/estilo resolvido quando suficiente; em composições cuja cor final não é recuperável desse modo, amostre a captura real nos pontos relevantes com método reproduzível. Evite tratar bordas antialias como cor de tinta, escolher pixels distantes ou substituir os piores casos por média. Nas imagens complexas, selecione vários trechos locais com o texto/fundo correspondente; quando não há amostra confiável, `NAO_MEDIDO`. Aplique a régua do contrato no tipo de texto/controle, sem arredondar antes da decisão.

## Lacuna demonstrada, sem duplicar validadores

No baseline `21dd4f01ea18cbcff7737e53e0c4f8b85eb21745`, `skills/criar` já requer pixels, foco e jornada; `perfis/web` já exige teclado, retorno e viewports; `ferramentas/criacao/tokens.py` e `ferramentas/qualidade/ui_audit.py` já calculam contraste. Este último declara explicitamente `pixels: NAO_MEDIDO`, pois só valida o relato. `valor.py` mede distribuição tonal, não relação local de tinta/fundo. A inspeção dos candidatos de repertório visual (`a05e68ed4055bd3b3b5a4955d33531cd4c3375ff`) e qualidade (`44339f92c015186730e43222aad6c79df18472da`) confirma recomendações de render/estados, contraprovas de efeito e foco, mas não uma prova de composição acumulativa e foco durante **transformação da mesma tarefa**. Não alterar o contrato/API desses diagnósticos nem repetir os catálogos. Esta proposta depende só do baseline oficial, não desses PRs.

Meta prévia: texto normal de 20 CSS px/400 manter 4,5:1 inclusive com dois ou mais sinais coincidentes; ação focada deve continuar a executar exatamente uma vez após reconstrução, sem roubar foco de outra ação. O painel fictício conta sinais aplicados; versões de controle e mutantes exibem o mesmo conteúdo e botões.

### Executar localmente

Na raiz do checkout, usando Chromium e Playwright já disponíveis no executor (nenhuma instalação):

```sh
# Use pasta nova fora do checkout. PLAYWRIGHT_PATH/CHROMIUM/PYTHON são opcionais
# quando os respectivos runtimes já são resolvidos no ambiente.
node docs/provas/estados-compostos.mjs DIRETORIO_NOVO
```

O runner opcional usa `PLAYWRIGHT_PATH` (módulo `playwright-core` local), `CHROMIUM` (executável), `PYTHON` (Python 3.11+), sem baixar runtimes. RC 2 se ferramenta/testemunha adequada não estiver disponível; RC 1 se prova divergir, pasta existente ou erro de execução. RC 0 significa que os controles passaram e as contraprovas **falharam pelo efeito esperado**, não que o mutante foi aprovado. Salva PNGs e recibo com SHA-256, versões, valores e contagem. Recapturar em pasta nova; não comparar hashes entre renderers como gate de qualidade. Nenhuma mudança de dependências do EngStack.

A fixture usa região uniforme e geometria de glifo fixa. O runner captura e decodifica PNG do Chromium; seleciona posições interiores de pixels sólidos de tinta/fundo na imagem inicial, exclui antialiasing, recusa ausência de amostra suficiente e mede as mesmas posições após cada ação real. Só então reutiliza `ui_audit.contraste_wcag` para obter a razão. Essa técnica **não** é auditor automático de fotos, fontes arbitrárias, texto grande, acessibilidade integral ou outros motores. A regra de contraste não substitui anatomia do texto, seleção, interação, leitor de tela e teste de uso. Verifique também a pertinência do critério normativo em cada produto.

### Evidência sintética

Execução em Chromium headless, DPR 1, 900×600 e 320×600 CSS px. Sem chamadas de rede nem erros de página. Razões abaixo arredondadas só para apresentar; ver `recibo` (gere ao rodar o ensaio; não é versionado) e PNGs de cada estado. `auditar_ui` com pares declarados retorna veredito positivo/`pixels: NAO_MEDIDO`; fornecer essa saída como prova de render esconderia o mutante.

| Camadas pedidas | 0 | 1 | 2 | 3 | 12 |
|---|---:|---:|---:|---:|---:|
| Dia, opacidade efetiva limitada | 14,95 | 7,00 | 7,00 | 7,00 | 7,00 |
| Dia, mutante sobreposto | 14,95 | 7,00 | **3,89** | **2,54** | **1,04** |
| Noite, opacidade efetiva limitada | 15,88 | 7,76 | 7,76 | 7,76 | 7,76 |
| Noite, mutante sobreposto | 15,88 | 7,76 | **4,24** | **2,75** | **1,04** |

*medicao historica, sem recibo guardado: refaca antes de usar como numero*

- 20 capturas: 2 temas × 5 contagens × 2 implementações. Controle preserva `n` e mantém uma camada visual nesta região uniforme. Mutante acumula opacidade; com apenas uma camada passa. Limpar recupera a imagem inicial. Não há conclusão sobre a melhor solução para um layout com regiões parcialmente sobrepostas/cores diferentes.
- Foco: controle e mutante iniciam corretamente em cada largura. Após Tab/Enter no largo, mudar para estreito e de volta sem refocar deve permitir 1→2→3. Controle mantém foco com outline visível e sem overflow; mutante sem restauração fica em 1 e perde foco. Há outra contraprova com foco fora do grupo reconstruído: mutante rouba a ação independente e Enter incrementa o contador errado; controle mantém a identidade e o efeito corretos. Não se exige que um controle removido mantenha foco impossível, nem que um controle em outra parte perca seu foco.
- 4 jornadas e 26 imagens reais ao todo. A sonda não certifica dispositivo, zoom físico, IME, leitor de tela, conformidade WCAG global, interação assistiva, estética, outras composições ou estabilidade de feedback geométrico ao longo de frames. O projeto consumidor precisa provar suas próprias regiões e transições.

## Fontes primárias consultadas em 28/12/2026

- [W3C WCAG 2.2, Understanding Contrast (Minimum), SC 1.4.3](https://www.w3.org/WAI/WCAG22/Understanding/contrast-minimum.html): limites de texto e exceções, comparação sem arredondamento; preferir cor efetiva resolvida pelo agente a antialiasing. Nossa sonda controlada verifica cor composta em interiores sólidos; não é certificação normativa automática.
- [W3C Compositing and Blending Level 1, Simple Alpha Compositing](https://www.w3.org/TR/compositing-1/#simplealphacompositing), CR Draft de 21/03/2024: transparências sucessivas mudam o resultado, inclusive quando cada objeto isolado usa o mesmo alfa. A camada única é um exemplo, não exigência de tecnologia.
- [W3C WCAG 2.2, Understanding Focus Order, SC 2.4.3](https://www.w3.org/WAI/WCAG22/Understanding/focus-order.html) e [Understanding Reflow, SC 1.4.10](https://www.w3.org/WAI/WCAG22/Understanding/reflow.html): ordem que continua operável e ausência de perda funcional nas condições aplicáveis. A continuidade de ação/foco no ensaio é um contrato de produto derivado, não uma citação de obrigação idêntica na norma.

**Parada:** a contraprova distingue token isolado, efeito composto e efeito de foco numa reprodução curta. Reutilizar a metodologia no alvo e escolher casos por risco; ampliar apenas quando a UI real requer novos oráculos. Revisão independente ainda precisa confirmar o pin e repetir os casos. Sem implementação ou dados de produto.
