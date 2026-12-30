# Perfil: android

## Quando usar
Aplicativos Android. Tudo vale para os dois tipos; o que é só de **web empacotada** (Capacitor) ou só de **nativo** (Kotlin, Compose, widget) está marcado. iOS está fora do escopo deste perfil.

## Pré-requisitos offline
- SDK Android, JDK e cache do Gradle instalados localmente; na web empacotada, também as dependências do Capacitor.
- **Web empacotada:** bundle validado previamente pelo perfil `web.md` (zero CDN).
- Emulador ou dispositivo Android alvo conectado; na ausência, reportar `NAO_MEDIDO`.

## Build

Conferência manual: sem verificador no núcleo; item não feito sai como NAO_MEDIDO.
- **Nativo:** `./gradlew assembleRelease` com versões travadas no projeto.
- **Web empacotada:** sincronizar artefato web no projeto Android (`cap sync android`).
- **APK vs AAB:** usar **APK** para instalação direta e QA local; usar **AAB** (Android App Bundle) apenas para distribuição em loja que assina e gera splits por ABI/densidade.
- Registrar `versionCode`, `versionName`, `minSdk`, `targetSdk`, permissões do manifesto e SHA-256 do artefato gerado.
- Antes de publicar, confira na data os requisitos da loja: [nível alvo](https://developer.android.com/google/play/requirements/target-sdk), [páginas de 16 KB](https://developer.android.com/guide/practices/page-sizes) e [verificação de desenvolvedor](https://developer.android.com/developer-verification). Informe o valor encontrado com o link; ele muda todo ano.

## Prova mínima

Conferência manual: sem verificador no núcleo; item não feito sai como NAO_MEDIDO.
- Instalar o APK de teste em perfil limpo (sem dados prévios) e verificar na prática abertura fria, inspeção visual em tela real ([prova-pratica-visual.md](../docs/provas/prova-pratica-visual.md)), ação principal, suspensão/retomada, fechamento e reabertura.
- Em automação local via `adb` (emulador ou dispositivo USB, sem nuvem obrigatória), priorizar inspeção pela **árvore de acessibilidade** (determinística e barata) antes de depender apenas de coordenadas/screenshots, coletando `logcat` e relatórios de crash na mesma rodada.
- **Nativo:** conferir rotação, processo morto pelo sistema e volta, texto grande, TalkBack e, em widget, atualização, tamanhos e toque.
- **Web empacotada:** validar limites do Capacitor: permissões solicitadas em runtime apenas quando necessárias, comportamento de botão voltar físico/gesto, safe areas (notch/barra), armazenamento local persistente e funcionamento sem rede.
- Testar **upgrade preservando dados**: instalar versão anterior, criar registros sintéticos, atualizar para a nova versão e confirmar integridade de dados e chaves.

## Casos que reprovam
- Permissão excessiva ou não justificada no `AndroidManifest.xml`.
- Assinatura ausente/inválida em artefato de distribuição ou credencial/keystore versionada no repositório.
- Perda de dados locais ao atualizar ou ao alternar aplicativo para segundo plano.
- Dependência de rede para abrir a tela inicial ou executar o fluxo offline central.
- **Web empacotada:** WebView apontando para URL remota em vez de ativos locais embarcados.

## Rollback
- O Android [não instala](https://developer.android.com/studio/publish/versioning) um APK com `versionCode` menor que o atual; desinstalar para voltar apaga os dados. Para voltar, publique o código antigo com `versionCode` **maior**, também fora da loja.
- Guarde o APK anterior só para teste, e exporte os dados antes de migrar.
- Para loja (AAB), interromper rollout progressivo e republicar build com `versionCode` superior contendo o código revertido, preservando os dados gravados pelo usuário.
