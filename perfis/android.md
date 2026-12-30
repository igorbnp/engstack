# Perfil: android

## Quando usar
Aplicativos móveis Android baseados em web empacotada com Capacitor (ou shell nativo equivalente).

## Pré-requisitos offline
- SDK Android, JDK, Gradle cache e dependências Capacitor pré-instalados localmente.
- Bundle web validado previamente pelo perfil `web.md` (zero CDN).
- Emulador ou dispositivo Android alvo conectado; na ausência, reportar `NAO_MEDIDO`.

## Build
- Sincronizar artefato web no projeto Android (`cap sync android`).
- **APK vs AAB:** usar **APK** para instalação direta, QA local e rollback manual; usar **AAB** (Android App Bundle) apenas para distribuição em loja que assina e gera splits por ABI/densidade.
- Registrar `versionCode`, `versionName`, `minSdk`, `targetSdk`, permissões do manifesto e SHA-256 do artefato gerado.

## Prova mínima
- Instalar o APK de teste em perfil limpo (sem dados prévios) e verificar na prática abertura fria, inspeção visual em tela real ([prova-pratica-visual.md](../docs/provas/prova-pratica-visual.md)), ação principal, suspensão/retomada, fechamento e reabertura.
- Em automação local via `adb` (emulador ou dispositivo USB, sem nuvem obrigatória), priorizar inspeção pela **árvore de acessibilidade** (determinística e barata) antes de depender apenas de coordenadas/screenshots, coletando `logcat` e relatórios de crash na mesma rodada.
- Validar **limites nativos do Capacitor**: permissões solicitadas em runtime apenas quando necessárias, comportamento de botão voltar físico/gesto, safe areas (notch/barra), armazenamento local persistente e funcionamento sem rede.
- Testar **upgrade preservando dados**: instalar versão anterior, criar registros sintéticos, atualizar para a nova versão e confirmar integridade de dados e chaves.

## Casos que reprovam
- Permissão excessiva ou não justificada no `AndroidManifest.xml`.
- Assinatura ausente/inválida em artefato de distribuição ou credencial/keystore versionada no repositório.
- Perda de dados locais ao atualizar ou ao alternar aplicativo para segundo plano.
- Dependência de rede para abrir a tela inicial ou executar o fluxo offline central.
- WebView apontando para URL remota em vez de ativos locais embarcados.

## Rollback
- Reter o APK anterior assinado e o esquema de dados compatível com downgrade (ou backup local exportável antes da migração).
- Para loja (AAB), interromper rollout progressivo e republicar build com `versionCode` superior contendo o código revertido, preservando os dados gravados pelo usuário.
