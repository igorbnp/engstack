# Publicar uma copia limpa

Leia ao usar `python engstack.py publicar`. O comando exporta de `HEAD`, audita e **nunca envia**.

## Lista do que sai

```json
{"permitidos": ["README.md", "src", "docs/guia.md"]}
```

```sh
python engstack.py publicar --repo . --destino ../copia --allowlist publicar.json --pii-config nomes-locais.txt
```

- Pasta inclui tudo o que ha nela em `HEAD`. Caminho inexistente recusa a exportacao.
- Caminhos relativos em UTF-8, com `/`, sem barra inicial ou final, `.` ou `..`. Espaco no nome conta. Entrada ambigua e recusada, nunca convertida.
- `nomes-locais.txt` tem um nome por linha e fica fora do Git.

## Arquivo que a auditoria nao abre

PDF, DOCX, ZIP e imagem param a exportacao com `NAO_MEDIDO`, pois publicar nao tem volta. Abra cada um, confira texto, autor e localizacao nos metadados, e repita com `--aceitar-nao-lido <caminho>`, uma vez por arquivo.

## Quando bloqueia

A copia isolada `.nao-publicar-<uuid>` e apagada. Para inspeciona-la, use `--manter-copia` (ou `manter_copia=True` em `publicar.exportar_copia_limpa`) e apague depois: ela pode conter o que foi recusado.

## Casos raros

- A copia preserva a arvore de `HEAD` (caminhos, bytes e modos), sem substituicoes locais de objetos.
- Nome que nao e UTF-8 fora da lista nao impede exportar; dentro dela, recusa.
- Regras de `.gitattributes` (CRLF/LF) podem fazer a pasta parecer modificada depois. Nao normalize a copia automaticamente.

Arquivo solto na pasta `vivo/` da raiz (dados de uso, fora do Git) nao impede a exportacao: ela sai de `HEAD` e nunca leva essa pasta sem commit.
