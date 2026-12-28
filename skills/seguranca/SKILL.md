---
name: seguranca
description: 3 camadas sem garras no HOME, auditoria de skills externas (audit-skill), PII/segredos sem eco e publicacao limpa.
---

# Seguranca

## Quando usar

- Em qualquer alteracao com entrada externa, arquivos sensiveis, dependencias, skills de terceiros ou publicacao de repositorio.

## Quando NAO usar

- Nao se pula seguranca basica (nao vazar segredos/respeitar servidor Git) nem no Modo Rapido ou Livre.

## As 3 camadas (sem garras no HOME)

1. **Higiene local do repositorio**: regras declaradas no proprio projeto (`engstack.py check`, `.gitignore`, allowlist) — sem hooks globais ocultos no `HOME`.
2. **Inspecao de fronteira e skills externas**: antes de adotar qualquer skill, prompt ou script de terceiros, rode `python engstack.py audit-skill <pasta>` para detectar instrucoes maliciosas, exfiltracao ou acesso a segredos.
3. **Publicacao controlada**: exportacao limpa via `python engstack.py publicar --repo . --destino PATH --allowlist PATH`, nunca usando `force-push` nem copiando historico privado.

## Fluxo

1. **Segredos e PII sem eco**: se encontrar chave, arquivo de variaveis de ambiente, token ou dado pessoal, pare imediatamente e informe apenas **onde** (arquivo/linha/tipo) — **nunca** imprima o valor.
2. **Nao contorne controles**: se um check recusar, corrija a causa; nunca desative validacao para passar.
3. **Allowlist na publicacao**: so sai para o destino o que esta listado explicitamente na allowlist. Use caminhos Git relativos literais em UTF-8, com `/` entre componentes, sem barra inicial/final, segmento vazio, `.` ou `..`. Espacos no nome sao significativos; entradas ambiguas ou nao textuais sao recusadas, nunca convertidas. A prova de exportacao preserva a arvore Git original de HEAD (caminhos, blobs e modos selecionados), sem considerar substituicoes locais de objetos. Um nome nao UTF-8 fora do escopo nao impede exportar; se estiver selecionado, recuse sem omitir. A materializacao inicial usa os bytes dos blobs. Regras de checkout/conversao em `.gitattributes` (por exemplo CRLF/LF) podem fazer o worktree divergir do blob ou aparecer modificado; LIMPO na auditoria da arvore nao garante status limpo do worktree. Nao re-adicione ou normalize a copia automaticamente; confira a arvore exportada e decida separadamente como materializa-la no ambiente de destino.
4. **Revise permissoes e subprocessos**: evite shell interpolation, paths nao validados e escrita fora da raiz permitida.
5. **Revalide com `--staged`**: rode `python engstack.py check --staged` antes de commitar.

## Prova de pronto

- `engstack.py check` sem achados criticos e sem valores sensiveis impressos em logs.
- Qualquer skill externa adotada foi escaneada com `audit-skill`.
- Publicacao gerada por allowlist e validada sem `force-push`.
