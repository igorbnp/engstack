# Explorar — evidência da campanha piloto (2026-12-30)

**Escopo:** quatro frentes, sem criação de aplicativos, operação de produtos, dados pessoais ou integração automática. Resultados de uma sessão Linux/Python 3.12.16, em cópias e dados sintéticos. Este documento registra a procedência sanitizada e o efeito observado na campanha; os corpus e recibos completos ficam no arquivo de trabalho separado. Os [exemplos portáteis](../../skills/explorar/exemplos.md) incluídos no PR servem para reexecutar controles didáticos, não para reproduzir integralmente os números desta campanha.

## 1. Olimpíada

Dois desafios: migrar registros JSON para SQLite preservando identidades, números exatos e vínculos; agendar tarefas fictícias com dependências e eventos simultâneos conforme contrato determinístico. A régua foi congelada antes das variantes. Baseline permissiva vs candidata: **23/99 vs 99/99** (migração 16/54 vs 54/54; agenda 7/45 vs 45/45), 198 invocações públicas CLI. Outro agente executou 3 grupos adicionais sem usar o juiz original: decimais aninhados/ID textual/zero conhecido; chave JSON duplicada com saída anterior preservada; 16 tarefas/4 trabalhadores, conclusões simultâneas e invariância à ordem. **3/3 PASSOU**. Os 99 casos foram escritos pelo mesmo autor das variantes; os 3 grupos adicionais foram independentes, não cegos. Não atribuir o delta ao método nem medir competência universal. O ciclo de prova executado sobre uma revisão anterior do stack retornou PASS/VALID; isto não é a validação do PR atual.

**Lição:** converter identidade alfanumérica em inteiro, ou decimal em ponto flutuante, pode destruir conteúdo em uma importação bem-sucedida. Separar formato válido, invariantes de domínio e efeito real; agenda precisa definir quando observa conclusões simultâneas.

## 2. Garimpo

8 projetos pesquisados; 3 executados com versões fixadas: [check-jsonschema 0.40.0](https://github.com/python-jsonschema/check-jsonschema/releases/tag/0.40.0), [yamllint 1.38.0](https://github.com/adrienverge/yamllint/releases/tag/v1.38.0), [Frictionless 5.21.0](https://github.com/frictionlessdata/frictionless-py/releases/tag/v5.21.0). 29 invocações CLI; **33/33 grupos de verificação PASSOU**, não 33 ferramentas aprovadas. Os controles confirmaram inclusive casos aceitos pelo validador, mas recusados pelo oráculo:

- Um digest sintaticamente válido, porém incorreto para os bytes reais, passou no schema; a comparação semântica rejeitou. Chave JSON duplicada passou no parser testado do check-jsonschema; leitor estrito recusou. O resultado não implica incapacidade de todo JSON Schema.
- O validador tabular preservou IDs 001 e 1, e rejeitou sete das nove tabelas avaliadas. Uma válida e uma semanticamente inválida passaram no schema; nesta última, dois registros contraditórios (medido/nulo, não medido/zero) passaram nas regras isoladas de campo e falharam no oráculo de domínio.
- yamllint achou chave YAML duplicada, mas revisão estrutural ainda é necessária para valores fora do domínio.

**Lição:** parser estrito + contrato estrutural + invariantes de domínio + prova independente. Candidatos apenas condicionais; comparar com instrumentos existentes antes de introduzir dependências. Windows, escala, cadeia completa de atestação e integração NAO_MEDIDO.

## 3. Investigação

Pergunta delimitada: escalas diagramáticas ajudam humanos a estimar severidade visual de doença em folhas/frutos contra uma referência independente? Regra de inclusão prévia, fontes primárias e casos sintéticos de triagem. 10 registros pesquisados: 4 estudos primários incluídos, 1 duplicata, 2 pendentes, 2 contexto, 1 excluído. Fontes primárias incluídas: [Godoy et al.](https://doi.org/10.1590/S0100-41582006000100011), [Soares et al.](https://doi.org/10.1590/S1982-56762009000500007), [Franceschi et al.](https://doi.org/10.1111/ppa.13148), [Melo et al.](https://doi.org/10.1094/PDIS-08-19-1708-RE). Triagem: 12 casos sintéticos, 4 holdouts, 3 testes de ordem, 11 controles negativos aprovados. Uma contraprova inicial (FALHOU) expôs deduplicação dependente da ordem: resumo pendente antes do texto completo tornava este último duplicata. A correção preservou a fonte mais informativa, e a reexecução dos testes de ordem passou. Contrastes publicados: para a escala antiga, CCC +0,03 não significativo; escala nova +0,14 significativo no estudo de Franceschi; no estudo de Melo, laboratórios tiveram +0,051 (não significativo) e +0,089 (significativo). A aritmética descritiva não é replicação dos dados brutos ou metanálise. Seleção não cega, eficácia e transferência para um alvo real NAO_MEDIDO. Decisão: validar localmente antes de adotar, nunca extrapolar a todo contexto agronômico.

## 4. Competição

Dois autores e árbitro distintos, acervo sintético portátil: A arquivos imutáveis com manifestos; B SQLite transacional. **8/8 gates, 100/100 cada**, inclusive dois holdouts reservados. Em primeira leitura, A teve 90/100 por recusar um pacote antigo; o árbitro anotou que exigia aceitação não prevista no contrato, corrigiu a própria interpretação e repetiu ambas, sem alterar candidatos.

| Mesmo corpus, três rodadas; medianas | A | B |
| --- | ---: | ---: |
| 600 referências / 20 blobs | 88.000 B únicos | 88.000 B únicos |
| Armazenamento físico | 276.574 B | 409.600 B |
| Restauração | 18,62 ms | 46,09 ms |

A recusou coleção disjunta mantendo estado; B incorporou ambas. A escolha depende da necessidade, não há campeão universal. Apenas o cenário medido; concorrência, evolução do histórico, perda física, integração e custos de operação NAO_MEDIDO. Decisão: aprofundar se o problema justificar; não criar armazenamento concorrente por moda.

## Fechamento e controle de escopo

Não adotar automaticamente ferramentas/protótipos nem copiar os dados de trabalho para o núcleo. O aprendizado material que serve ao método: preservar identidade e distinguir ausência de zero; separar semântica de formato; evitar falso-verdade em seleção/triagem; árbitro responsável por respeitar régua, documentar correções e repetir ambos; empate é possível. A campanha foi encerrada após os ensaios; o consumo total de tokens, eficácia longitudinal e desempenho em outras máquinas ficam NAO_MEDIDO.
