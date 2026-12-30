# Perfil: desktop-linux

## Quando usar
Aplicações desktop nativas ou híbridas empacotadas para Linux (x86_64 ou aarch64).

## Pré-requisitos offline
- Toolchain, bibliotecas de sistema alvo e empacotador (AppImage, `.deb`, `.rpm`, tar.gz ou Flatpak offline) fixados localmente.
- Ambiente Linux limpo (X11 e/ou Wayland conforme suporte declarado); ausente = `NAO_MEDIDO`.

## Build
- Gerar pacote determinístico com arquitetura, bibliotecas embarcadas/declaradas e arquivo `.desktop` + ícone válidos.
- Validar permissões POSIX corretas (executáveis `0755`, dados `0644`, dados privados `0700`/`0600`).
- Registrar versão, distro/libc mínima, arquitetura e SHA-256 do pacote.

## Prova mínima
- Em usuário/perfil limpo sem repositório nem rede: instalar ou extrair, abrir a janela real pelo lançador e pela linha de comando, inspecionar visualmente e executar a ação principal na prática ([prova-pratica-visual.md](../docs/provas/prova-pratica-visual.md)), fechar e reabrir.
- Confirmar aderência a XDG (`$XDG_CONFIG_HOME`, `$XDG_DATA_HOME`, `$XDG_CACHE_HOME`) sem gravar em `/opt` ou `$HOME` solto.
- Testar caminhos com espaços e UTF-8, encerramento limpo (incluindo `SIGTERM`) e preservação de dados após upgrade.

## Casos que reprovam
- Falta de biblioteca compartilhada em sistema limpo ou incompatibilidade de glibc não declarada.
- Quebra silenciosa em Wayland ou X11 quando ambos são anunciados.
- Execução exigindo `sudo` em tempo de uso ou arquivos com permissão `0777`.
- Processos filhos órfãos após fechamento ou perda de dados na atualização.

## Rollback
- Reter pacote anterior com SHA-256 e backup pré-migração do diretório XDG de dados.
- Reverter via gerenciador de pacotes ou troca do AppImage/tar.gz anterior validando abertura e integridade dos dados.
