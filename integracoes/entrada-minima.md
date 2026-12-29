# Entrada Minima em um Produto

Para adotar o Engstack em outro repositorio sem copiar todo o metodo nem instalar nada no `HOME`, adicione apenas dois arquivos curtos na raiz do produto.

## 1. `AGENTS.md` do produto

```markdown
# AGENTS.md — <Nome do Produto>

Este repositorio usa o Engstack como metodo opcional (consulte `engstack.lock`).

- Modos: **Casa** (padrao), **Rapido** (ajuste pequeno) e **Livre** (*"nao use a casa"*).
- Segredos nunca entram no contexto; use apenas `PASSOU` / `FALHOU` / `NAO_MEDIDO`.
- Antes de editar, consulte a rota: `python <caminho-engstack>/engstack.py route --intencao <...> --risco <...> --perfil <...>`. Declare efeitos materiais com `--impacto`; em Rapido, risco omitido e baixo, nao uma dispensa de classificar consequencias. Reavalie quando o escopo mudar. Tarefa simples nao exige novos artefatos documentais para repetir fatos ja demonstrados pelo diff e testes.
- Regras especificas do produto:
  - Build / teste: `<comando real>`
  - Dados sensiveis / intocaveis: `<pastas ou tabelas>`
- Principios e metas do produto (opcional, definidos com o dono):
  - Decisao: em `<conflito>`, preferir `<A>` a `<B>`, salvo `<excecao verificavel>`.
  - Produto: `<resultado>` | `<metrica e alvo>` | `<oraculo>`.
  - Subsistema `<nome>`: `<metrica e alvo>` | `<limite que nao pode piorar>` | `<oraculo>`.
  - Avaliacao: `<caso que deve aceitar>` e `<caso que deve rejeitar>`.
  - Se ja documentados, referencie a fonte vigente sem duplicar.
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

## Evidencia sem duplicar registros

Use o registro existente (teste, diff, commit ou PR) para resultado, limite, revisao, alvo e comando realmente executado. ADR/ficha adicionais so para decisao material, continuidade ou handoff que precise deles. Recibo bruto com marcadores ou dados recusados pelo check fica em temporario/armazenamento privado autorizado; registre procedencia sanitizada no Git e reexecute em novo checkout, jamais desative o scanner. Resumo nao substitui recibo real quando `proof verify` for contratado.

## Atualizacao segura

Quando quiser atualizar o Engstack no produto, audite o diff da nova versao, rode `python <caminho-engstack>/engstack.py doctor` e atualize o `commit` no `engstack.lock`.
