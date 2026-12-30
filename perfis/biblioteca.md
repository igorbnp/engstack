# Perfil: biblioteca

## Quando usar
Pacotes reutilizáveis, SDKs internos e módulos importados por outras ferramentas ou aplicações.

## Pré-requisitos offline
- Dependências com faixa no manifesto e versão exata só no arquivo de trava, disponíveis em cache local ou vendored (ou stdlib pura).
- Suíte de testes unitários e de contrato executável sem rede.

## Build

Conferência manual: sem verificador no núcleo; item não feito sai como NAO_MEDIDO.
- Gerar artefato de distribuição (wheel/sdist, tarball ou pacote compilado) em ambiente limpo.
- Conferir lista explícita de exports públicos (`__all__`/tipos/headers), metadados e licença.
- Registrar versão semântica e SHA-256 do pacote construído.

## Prova mínima

Conferência manual: sem verificador no núcleo; item não feito sai como NAO_MEDIDO.
- Instalar o artefato construído em ambiente virtual/isolado vazio (fora da árvore-fonte) e importar os módulos públicos.
- Confirmar ausência de efeitos colaterais no `import` (zero I/O de rede, zero escrita em disco, zero leitura de segredo).
- Rodar testes de contrato cobrindo tipos, valores de borda, exceções documentadas e compatibilidade retroativa da versão menor.

## Casos que reprovam
- Quebra silenciosa de assinatura pública ou mudança incompatível sem salto de versão maior.
- Dependência oculta não declarada no manifesto ou import que falha fora da pasta do repositório.
- Estado global mutável sem isolamento entre chamadas concorrentes ou vaza detalhes internos na API.
- Erro de empacotamento omitindo arquivos necessários em runtime.

## Rollback
- Manter artefato da versão anterior publicado/arquivado com SHA-256.
- Fixar consumidores na versão anterior e validar suíte de integração sem alterações de dados.
