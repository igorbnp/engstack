# Perfil: desktop-win

## Quando usar
Aplicações desktop nativas ou híbridas empacotadas para Windows (x64 ou ARM64).

## Pré-requisitos offline
- Toolchain e runtime de empacotamento fixados localmente (Inno/MSI/MSIX/PyInstaller/Tauri/Qt conforme o projeto).
- Máquina ou VM Windows limpa para prova do pacote instalado (ausente = `NAO_MEDIDO`).
- Verificação de dependências dinâmicas (VC++ runtime, WebView2 ou DLLs embarcadas).

## Build
- Gerar instalador ou pacote portátil reproduzível em pasta limpa com arquitetura explícita.
- Conferir permissões mínimas (sem exigir elevação de administrador salvo necessidade comprovada).
- Registrar versão, arquitetura, manifesto de arquivos e SHA-256 do pacote e do executável principal.

## Prova mínima
- Em perfil vazio sem repositório nem rede: instalar, abrir a janela real, inspecionar visualmente e exercitar a ação principal na prática ([prova-pratica-visual.md](../docs/provas/prova-pratica-visual.md)), fechar e reabrir.
- Confirmar gravação de dados apenas em diretório de usuário apropriado (`%LOCALAPPDATA%`/`%APPDATA%` ou pasta portátil explícita) e caminhos com espaços e acentos.
- Testar atualização preservando dados sintéticos e desinstalação limpa sem apagar dados do usuário por engano.
- Validar execução sem janela de console indevida, atalho funcional e encerramento completo do processo e filhos.

## Casos que reprovam
- Executável falha sem rede, sem PATH de desenvolvimento ou sem pastas do repositório.
- Gravação em `Program Files` ou uso de privilégios de administrador sem justificativa.
- Processo órfão após fechar a janela principal ou perda de dados em upgrade/reabertura.
- DLL/runtime ausente em máquina limpa ou assinatura declarada mas não verificada.

## Rollback
- Manter instalador/pacote anterior com hash verificado e backup pré-migração dos dados locais.
- Reinstalar versão anterior e confirmar leitura dos dados sem perda nem corrupção.
