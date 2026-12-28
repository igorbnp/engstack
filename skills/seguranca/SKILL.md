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
3. **Allowlist na publicacao**: so sai para o destino o que esta listado explicitamente na allowlist.
4. **Revise permissoes e subprocessos**: evite shell interpolation, paths nao validados e escrita fora da raiz permitida.
5. **Revalide com `--staged`**: rode `python engstack.py check --staged` antes de commitar.

## Cadeia de fornecimento proporcional ao risco
- Sem dependencia nova: declare runtime/versao e ativos locais; nao invente SBOM ou instale scanner.
- Adicao/atualizacao de dependencia, skill, fonte, modelo, imagem, engine ou binario: antes de executar, confirme fonte primaria, identidade/versao/hash esperados por canal confiavel, licenca no artefato e obrigacoes, diretas/transitivas/build/runtime, scripts/efeitos e necessidade real. Reutilize o lock do ecossistema; nao atualize ou rode instalador/automacao externa sem autoridade.
- Para pacote exportado pequeno: inventario declarado e manifesto SHA-256 fora da pasta de saida, revisados em Git; valide conjunto exato e bytes (exclua dados privados). Opcional: python -m ferramentas.seguranca.inventario --root DIST --manifest inventario.json. NAO regenere checksums para esconder divergencia. 0 demonstra conformidade declarada, nao prova CVEs, autenticidade, grafo instalado, licenca ou build reproduzivel.
- Risco alto/distribuicao: confronte lock e inventario do artefato real, transitivas, avisos/licencas e proveniencia autenticada quando disponivel; duas builds limpas independentes para alegar reproducibilidade. Scanner local opcional so pinado e com cobertura/data do banco registradas; ausente/incerto = NAO_MEDIDO. Nao envie inventario privado a servicos.
- Veja [cadeia-local](referencias/cadeia-local.md) para formato, fixture e limites. Se origem/licenca/hash/autoridade estiverem incertos, nao promova.

## Prova de pronto

- `engstack.py check` sem achados criticos e sem valores sensiveis impressos em logs.
- Qualquer skill externa adotada foi escaneada com `audit-skill`.
- Publicacao gerada por allowlist e validada sem `force-push`.
