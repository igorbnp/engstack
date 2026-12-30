# Documento real: render não encerra a verificação

O contrato já separa construção, verificação, destino e efeito. O repertório de documentação cobre clareza, precisão e fontes. Este ajuste focal explicita uma contraprova quando o artefato final tem representações diferentes para consumidores distintos. Não cria um novo perfil, motor ou ferramenta obrigatória.

- Inspecione as páginas renderizadas do arquivo entregue: hierarquia, margens, recortes, legibilidade, equivalentes textuais e ausência de sobreposições conforme domínio.
- Separe conteúdo, sequência de leitura, estrutura e relações (por exemplo, cabeçalho/célula, rótulo/valor) do layout percebido. Abra/extraia os próprios bytes do artefato por consumidor pertinente. Compare ao oráculo externo e exercite precisamente a camada que pode falhar mesmo com a imagem intacta.
- Para PDF com estrutura acessível prometida, confira tags, sequência lógica, tabelas e relações conforme os critérios e leitor alvo; teste ordem de navegação e tecnologia assistiva quando forem parte da promessa. Um texto extraível ou presença de tags, por si, não prova acessibilidade. Para outros formatos, use seus leitores/regras, não uma ferramenta PDF como substituta.

## Contraprova opcional reproduzível

```sh
python -B -m unittest discover -s docs/provas/exemplos -p test_documento_estrutura.py -v
```

Fixture original, mínima, PDF 1.4 sem tags, criada em diretório temporário só com stdlib; três trechos ASCII em posições fixas. O oráculo literal requer “Amostra ficticia”, “Item Azul: 7” e “Item Ouro: 9” nessa ordem. O defeito de reordenar operadores mantém as coordenadas e o PPM renderizado por `pdftoppm` byte a byte idêntico, mas `pdftotext -raw` lê em ordem distinta. O controle de valor (7→8) quebra render e extração. O correto satisfaz ambos. O modo raw é intencional: outros modos podem inferir a mesma ordem pelo layout; nenhum destes substitui leitura por tags. A prova não usa documento real de terceiros nem representa conformidade PDF/UA, WCAG ou tecnologia assistiva. Sem Poppler, skip explícito `NAO_MEDIDO`; não instalar automaticamente para qualificar a suíte core.

## Fontes consultadas em 2026-12-29
- W3C WAI [PDF3 — ordem de leitura e navegação](https://www.w3.org/WAI/WCAG22/Techniques/pdf/PDF3.html): documento com tags tem ordem lógica majoritariamente determinada por elas; conversão pode quebrar ordem mesmo com layout plausível.
- W3C WAI [PDF6 — elementos de tabela](https://www.w3.org/WAI/WCAG22/Techniques/pdf/PDF6.html): linhas/cabeçalhos/dados e suas relações precisam ser recuperáveis sem depender da visão. Técnicas orientativas; não certificação automática.
- [Poppler, projeto oficial](https://poppler.freedesktop.org/), opções observadas nos utilitários locais `pdftoppm` e `pdftotext` 26.11.0. Não pressupor disponibilidade ou comportamento idêntico em outro ambiente.
