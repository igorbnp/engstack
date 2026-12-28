# Errata executável — publicar: árvore exata

- **Commit defeituoso:** `1e5203921d4b33108c12887057099b9877c019ca`
- **Commit corrigido:** `4d70aed72967f5453b0c9de58566523d79cbd5f2`
- **Severidade:** alta (falso sucesso e integridade da entrega).

## O que falhou

Uma seleção explícita de arquivos rastreados em HEAD podia retornar LIMPO com parte
dos arquivos omitida ou com bytes/modos alterados na nova árvore. A auditoria
do índice não demonstrava a equivalência com a árvore solicitada. A quantidade
informada ao chamar publicar vinha da seleção original, e não do que foi
efetivamente auditado e commitado.

## Causa raiz e prevenção

Materializar arquivos e depois reconstruir um índice com a adição comum deixa
o Git reaplicar regras de ignore e de conversão de conteúdo e consultar o modo
do filesystem. Isso não equivale a reproduzir a seleção por allowlist.

Para exportar árvores, a correção importa os blobs selecionados por identidade,
forma as entradas de índice com os modos do Git e compara a árvore do índice
com a seleção exata. Exige cobertura integral da auditoria staged e verifica
que a árvore commitada é a mesma. A auditoria de histórico permanece obrigatória.
Os únicos objetos de origem importados são blobs permitidos, não o histórico.

Regra geral: em operações seletivas de cópia/conversão, a lista de entradas
não prova completude da saída. Defina a equivalência de paths, conteúdo e
metadados relevantes ao formato, compare o resultado materializado e vincule
a prova ao estado final liberado. Um retorno LIMPO da inspeção parcial não
basta para confirmar o conjunto pretendido.

## Contraprovas

No checkout corrigido, executar:

```bash
python -m unittest -v testes.test_seguranca.TestPublicar
python -m unittest discover -s testes -v
python engstack.py check --staged
```

Os casos `test_publicar_preserva_arvore_por_allowlist`,
`test_publicar_recusa_arvore_final_divergente` e
`test_publicar_exige_cobertura_integral_da_auditoria` usam Git real em
diretórios temporários, dados fictícios e alterações simuladas de estado
para os dois controles negativos. Na base defeituosa, ao aplicar **somente**
o arquivo de testes corrigido, essas três contraprovas falharam. Na correção,
os três casos passaram, assim como os dois casos anteriores de publicar.

| Estado | Contraprovas | Suíte completa |
|---|---|---|
| Defeituoso | FALHOU (3/3) | NAO_MEDIDO nesta contraprova |
| Corrigido | PASSOU (3/3) | PASSOU (75/75) |

**Limites:** Linux com Git 2.56.1 e Python 3.12.16. O teste fixa
o modo no índice com core.filemode=false e verifica o bit de execução no
filesystem POSIX; execução nativa em Windows não foi medida. A árvore
exportada e a materialização inicial preservam os bytes originais.
Quando atributos locais influenciam a representação na origem, a nova
cópia não os herda; futuras operações normais do Git podem aplicar as regras
do destino. A prova de equivalência refere-se à árvore exportada.
