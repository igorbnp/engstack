# Qualificar a promessa, não o nome da plataforma

Complemento de [Entrega](entrega.md). Use quando houver uma **promessa de suporte** (ou uma alteração que a possa quebrar). Uma correção de texto não exige testar todos os sistemas. Antes do teste escreva: “a pessoa consegue **fazer X com estes bytes**, neste ambiente mínimo, e o efeito Y continua depois de reabrir”. Defina obrigatórios por risco; o que faltar bloqueia só a promessa afetada.

| Etapa | O que serve de prova | O que **não** demonstra |
|---|---|---|
| Encontrado | arquivo ou ferramenta localizado no caminho esperado | capacidade de executar; wrapper pode não ter o programa |
| Construído | formato esperado, bytes e digest do artefato gerado | instalação nem funcionamento; compilação cruzada não é execução |
| Disponibilizado no destino | cópia verificada se portátil; para instalador, instalação de fato no alvo | resolução de dependências nem ação útil |
| Iniciado | processo e primeira saída útil/janela no alvo | operação, acessibilidade ou gravação |
| Usado e reaberto | ação pela superfície prometida, oráculo externo e efeito lido após fechar e abrir outro processo | experiência física, outra arquitetura ou outro ambiente não testado |

Relate uma linha por promessa: **SO/versão e arquitetura; runtime/ABI quando relevante; físico/VM/emulador/container; forma de entrega e hash; ação/efeito; estado; limite**. Não some linhas para criar um selo “multiplataforma”. WSL, Wine, VM Windows e máquina física são alvos distintos. Um navegador dentro de Linux não é Android; um PCK testado com o editor não é um binário distribuído; AAB gerado não é APK instalado.

1. Prepare ambiente e estado sintéticos descartáveis. Deixe a fonte fora do caminho de importação, do diretório de trabalho e da busca por recursos. Teste os **bytes que serão oferecidos**, não uma compilação parecida nem o teste da fonte montada. Se o próprio pacote é fonte interpretada, explicite os arquivos entregues e o intérprete externo exigido.
2. Escolha as dimensões que podem mudar o efeito: arquitetura/bitness/libc; dependências presentes/ausentes; perfil com e sem estado; caminhos com espaço, acento e diferenças de caixa; codificação de arquivo **e** de stdout; relógio/fuso e locale; filesystem/permissões compatíveis com a promessa. Exercitar duas versões no mesmo kernel não mede dois sistemas. Uma locale simulada não emula outro filesystem.
3. Reabra fora do checkout, sem PATH de desenvolvimento mágico. Exija uma contraprova concreta (recurso faltante, dependência ausente, pacote diferente ou dado não persistido). Use `PASSOU` só na linha observada; `FALHOU` quando o cenário aplicável contradisser a promessa; `NAO_MEDIDO` para alvo/observador ausente. Nunca declare offline só porque os testes não pediram download: a rede e filhos precisam de verificação durante a janela, como em Entrega.
4. Reutilize o contrato/recibo de entrega e revisão independente. Não rode automaticamente executáveis descobertos do usuário. Matriz hospedada, SDKs e dispositivos extras só com escopo e autorização próprios; não constituem dependências deste guia.

**Controle mínimo local (stdlib):** `python -B -m ferramentas.qualidade.bancada_portabilidade --so linux --arch x86_64`. Ajuste para o **alvo prometido**, não para o que seria mais fácil passar. Os identificadores são `sys.platform` e `platform.machine().lower()` do executor. A ferramenta só move e usa sua própria pequena zipapp: compara os bytes, grava e verifica texto UTF-8 por dois processos com CWDs diferentes e perfis/caminhos sintéticos. Não executa artefatos fornecidos, não simula outro SO e não qualifica seu produto. Para o produto, repita o padrão com o pacote e a jornada reais. Veja [pesquisa, contraprovas e bancada](../docs/pesquisas/2026-12-28-portabilidade.md).
