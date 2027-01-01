# Prova focal: conclusão do runtime Godot

O [perfil Godot](../../perfis/godot.md) já exige verificar logs e executar o pacote exportado. Esta receita opcional mostra **como desmentir um verde** mesmo quando o contador do teste está correto.

- Fixe antes da execução o resultado positivo (casos/efeitos esperados e um marcador final inequívoco). Capture stdout e stderr de todo o ciclo, inclusive após o marcador, até o processo sair. Para esta sonda, o marcador precisa aparecer exatamente uma vez no stdout, com contagem 2, e o exit deve ser zero.
- Contraexemplos: o contador chega a 2 mesmo após um erro de script; ou o trabalho termina corretamente, mas o encerramento acusa um objeto não liberado. Ambos devolvem código zero. O oráculo mais forte distingue sucesso do trabalho de sucesso do ciclo completo. Não descarte stderr nem corte o log na linha do marcador.
- Uma indicação de erro no runtime reprova a **prova limpa**, não identifica automaticamente um defeito no produto. Compare a mesma versão/configuração do runtime em uma cena mínima independente e separe encerramento normal de parada forçada. Se um erro também ocorre sem o produto, investigue a bancada/runtime; não atribua causalidade ao aplicativo nem silencie o erro. Avisos desconhecidos, inclusive de driver, exigem leitura e classificação; não falhe só por encontrar a palavra "warning" nem permita todo stderr indiscriminadamente.

Para save/load que relança um processo, teste o filho com o mesmo artefato e modo de carga (por exemplo, `--main-pack` e PCK identificado por hash quando o pai roda um PCK). Confirme o efeito restaurado, capture a conclusão e os logs dos dois processos. Um teste que abre o código-fonte por `--path` no filho não comprova a reabertura pelo pacote exportado.

## Reprodução em bancada

```sh
python -B docs/provas/exemplos/test_prova_runtime.py -v
```

Python 3.11+, stdlib e sem instalação. Os cinco testes sintéticos exercitam o oráculo sobre os dois streams, contagem, CRLF e encerramento. Para repetir os três ensaios reais, defina `ENGSTACK_GODOT` com o caminho absoluto do binário local Godot 4 (em Windows, preferir o executável de console) e execute o mesmo comando. Sem binário indicado, os casos reais são pulados como **NAO_MEDIDO**. Cada execução tem diretório temporário e timeout, sem acesso ao projeto consumidor ou ao seu save. O próprio processo termina normalmente, inclusive nas variantes defeituosas. Não há verificador de produto para runtime Godot neste repositório: `docs/provas/exemplos/test_prova_runtime.py` testa o oráculo com fixtures sintéticas, e o comportamento de um produto só se conclui observando o próprio pacote exportado.

Medido em Godot 4.8.stable.official.6b1d9928d, Windows headless:

| Variante | Exit | Marcador stdout | Diagnóstico stderr | Oráculo |
|---|---:|---:|---|---|
| Controle | 0 | 2 | Nenhum | PASSOU |
| Tipo JSON incompatível em chamada | 0 | 2 | SCRIPT ERROR: Invalid operands | FALHOU |
| Node sem liberação ao sair | 0 | 2 | WARNING de ObjectDB leaked at exit | FALHOU |

*medicao historica, sem recibo guardado: refaca antes de usar como numero*

O teste real exige também que o oráculo fraco aceite ambas contraprovas; se uma versão futura do engine mudar retorno ou diagnóstico, reveja a receita em vez de apagar a discrepância. Os prefixos de log aqui são os da fixture, não um reconhecedor completo de todos os erros ou todos os renderers. Prova de PCK/reabertura, GPU, duração, entrada física e outros runtimes **NAO_MEDIDO** neste ensaio. No produto, observe as saídas completas e os efeitos reais do pacote no alvo.
