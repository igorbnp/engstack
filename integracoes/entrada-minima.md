# Entrada Minima em um Produto

Para adotar o Engstack em outro repositorio sem copiar todo o metodo nem instalar nada no `HOME`, adicione apenas dois arquivos curtos na raiz do produto.

## 1. `AGENTS.md` do produto

```markdown
# AGENTS.md — <Nome do Produto>

Este repositorio usa o Engstack como metodo opcional (consulte `engstack.lock`).

- Modos: **Casa** (padrao), **Rapido** (ajuste pequeno) e **Livre** (*"nao use a casa"*).
- Segredos nunca entram no contexto; use apenas `PASSOU` / `FALHOU` / `NAO_MEDIDO`.
- Antes de editar, consulte a rota: `python <caminho-engstack>/engstack.py route --intencao <...> --risco <...> --perfil <...>`.
- Regras especificas do produto:
  - Build / teste: `<comando real>`
  - Dados sensiveis / intocaveis: `<pastas ou tabelas>`
```

## 2. `engstack.lock`

Registre a versao exata adotada para manter reproducibilidade entre colegas e maquinas:

```json
{
  "engstack_versao": "1.0.0",
  "commit": "<sha-da-revisao-engstack>",
  "modo_padrao": "casa",
  "perfil_padrao": "cli",
  "memoria_espacos": [
    "identidade",
    "projeto",
    "episodios",
    "privado"
  ],
  "politica_home": "nenhuma-instalacao-global"
}
```

## Atualizacao segura

Quando quiser atualizar o Engstack no produto, audite o diff da nova versao, rode `python <caminho-engstack>/engstack.py doctor` e atualize o `commit` no `engstack.lock`.
