# Duas contraprovas de preservação e evidência primária

**Proposta focal, não novo gate ou biblioteca:** os contratos existentes já pedem donos de escrita, preservar dados autoritativos, oráculo independente e limites definidos antes de medir; `proof` já protege a identidade do seu próprio recibo. Faltavam explicitar dois controles aplicáveis, conforme o risco, à saída do produto e à revisão de sua evidência. Não repetir regras em cada perfil.

## 1. Nomes distintos, objeto efetivamente igual

A fixture de prévia textual deve preservar a matriz. Comparar somente nomes recusa o mesmo caminho literal mas aceita um alias por componente de caminho. Canonicalizar nomes ainda não identifica dois hardlinks do mesmo arquivo. O ensaio local confirma o efeito proibido por leitura dos próprios bytes da matriz e do destino, não apenas pelo retorno. A versão que verifica identidade recusa ambos, e continua aceitando arquivos realmente distintos, inclusive quando têm os mesmos bytes, ou quando o destino é novo.

Use a operação de identidade apropriada ao alvo. Não é recomendação para recusar todos os aliases em qualquer programa: aplique ao contrato em que coincidir induz efeito proibido. A fixture é cooperativa; a verificação prévia não prova proteção contra mudanças concorrentes, sistemas de arquivos remotos ou outros tipos de objeto.

Fonte primária: [Python 3.11, os.path.samefile](https://docs.python.org/3.11/library/os.path.html#os.path.samefile) (identidade determinada por informações do sistema de arquivos, erro em stat; disponibilidade POSIX/Windows). A disponibilidade documentada não prova execução no Windows. A decisão é sobre o efeito, não a adoção de uma API em toda linguagem.

## 2. Evidência primária e critério externo

A segunda fixture tem três durações inteiras e conjunto requerido fixado separadamente. Uma síntese manipulada tem total e subtotais internamente compatíveis, mas os valores não representam os registros primários. Outra variante remove um dos casos do resumo e das medições. O verificador que se orienta pela própria síntese aceita ambas; o verificador contra referência externa e registros primários acusa divergência. Dados ausentes com requisito intacto ficam `NAO_MEDIDO`, não sucesso. O controle positivo deve aceitar a síntese correta.

A revisão de avaliação derivada deve trabalhar com a medida original pertinente ao efeito (ou entrada e oráculo, quando semântico). Pin da síntese, por si só, prova identidade dos bytes, não correção do que afirmam. Recomputação não autentica a medição original; para afirmações de execução real, a produção e revisão das evidências continuam separadas.

Fontes primárias: [MLPerf Audit Guidelines, 2.2 Reproduce Results](https://github.com/mlcommons/inference_policies/blob/master/MLPerf_Audit_Guidelines.adoc#22-reproduce-results) (revisar sistema e reproduzir/comparar medidas em auditoria de benchmark) e [Center for Open Science, Preregistration](https://www.cos.io/initiatives/prereg) (critério independente dos dados para diminuir falsos positivos, distinguir exploração de confirmação). Consultadas em 2026-12-29. A adaptação não alega certificar MLPerf nem realizar pré-registro científico externo.

## Reprodução

```sh
python -B -m unittest discover -s docs/provas/exemplos -p test_prova_origem.py -v
```

Stdlib, temporários isolados, sem dados reais ou rede. A suíte executa o defeito sintético e a referência corrigida, com controles positivos; a ausência do recurso hardlink é skip explícito, não resultado medido. Esses exemplos são uma forma econômica de testar as duas classes de falso verde: verificar o recurso efetivo e a origem da decisão. Não os transforme em suíte compulsória de projetos sem esses riscos. Revisão independente deve repetir as contraprovas e conferir seu escopo. Sem código, dados ou artefatos de produto.
