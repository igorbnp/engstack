# Perfil: cli

## Quando usar
Ferramentas de linha de comando, utilitários de automação e subcomandos executáveis em Windows e Linux.

## Pré-requisitos offline
- Interpretador/runtime fixado ou binário estático construído localmente.
- Dependências vendored ou stdlib pura; execução 100% offline.

## Build
- Empacotar entrypoint reproduzível com `--help` e `--version` funcionando sem rede ou configuração prévia.
- Garantir codificação UTF-8 consistente em `stdin`, `stdout` e `stderr` e fins de linha previsíveis.

## Prova mínima
- Executar em diretório isolado (com espaços e acentos) e validar caminhos feliz, erro de entrada e dependência ausente.
- Conferir códigos de saída determinísticos (`0` sucesso; diferente de `0`, erro; documente cada número, ex.: `1` falha, `2` uso inválido). Programa comum não precisa conhecer `NAO_MEDIDO`.
- Testar idempotência quando aplicável, saída `--json` estruturada (sem logs misturados em `stdout`) e interrupção segura (`SIGINT`/Ctrl+C) sem deixar arquivos temporários ou corrompidos.
- **Comando que muda muitos arquivos:** mostrar antes o que fará, recusar colisão de nomes sem alterar nada e dizer como desfazer.
- Aceitar entrada por canal (`stdin`) quando fizer sentido e não emitir cor quando a saída não é terminal.
- Comprovar que nenhuma variável de ambiente pessoal, caminho fixo ou segredo é impresso em erro ou log.

## Casos que reprovam
- Código de saída `0` em falha ou traceback cru em erro esperado de entrada.
- Colisão que sobrescreve arquivo, ou lote interrompido sem dizer o que já mudou.
- Modificação de arquivos fora do diretório alvo ou gravação não atômica.
- Tentativa de conexão de rede não solicitada ou dependência de shell POSIX no Windows.
- Eco de credenciais, tokens ou variáveis de ambiente na saída padrão/erro.

## Rollback
- Manter versão anterior do binário/pacote (ou tag/wheel anterior) e esquema de arquivos de saída compatível.
- Reverter o entrypoint e confirmar execução do smoke test com os mesmos argumentos e dados.
