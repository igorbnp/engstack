# Partida, origem dos pesos e correção seletiva

Use este roteiro ao trocar de disco, motor ou quantização e ao investigar respostas incorretas. Defina antes da rodada o que precisa continuar funcionando e em que situação voltar à versão anterior.

## Medir a primeira resposta útil

1. Comece com o processo do modelo fechado. Registre quatro instantes em relógio monotônico. Início da conferência dos arquivos, fim da conferência, serviço pronto e primeira resposta válida. Quando houver streaming, marque também o primeiro token. Um pedido que falha entra no custo até o primeiro sucesso.
2. Meça tempo de CPU e tempo decorrido da conferência. Se o segundo for muito maior, investigue leitura, paginação e concorrência. Repita em outro disco com os mesmos arquivos e hashes. Preserve a checagem integral do manifesto, inclusive rejeição de arquivos extras.
3. Alterne as condições e repita. Separe processo recém-aberto, cache de arquivos comprovadamente frio e motor já residente. Sem controle do cache do sistema, declare a limitação. Acordar antes do uso desloca a espera e consome memória. Meça também o efeito nos outros aplicativos. Confirme a mudança no serviço usado pelo cliente. Verifique o destino real dos arquivos, a reserva de RAM e a primeira resposta. Uma partida isolada não comprova a configuração diária.
4. Teste uma atualização em pasta e porta isoladas. Verifique a versão do processo, argumentos efetivos, memória disponível, uso de arquivos mapeados, camada de especulação carregada e rascunhos aceitos. Se as mensagens de inicialização divergirem, confira a execução real.
5. Depois de uma conversa, encerre o processo do ensaio, confira de novo todos os arquivos e faça uma segunda partida. Compare o inventário antes e depois. Inclua os caminhos de visão, tokenizer e especialistas. Deixe estado mutável fora dos pesos.
6. No [Strata 0.2.47](https://github.com/Niko1221/Strata/releases/tag/v0.2.47) com Qwen4, confira onde o controle cria `conversation-spill`. O limite do cache em RAM pode estar zerado e ainda haver persistência no disco. Se o binário anunciar suporte, teste `--conversation-spill-mib 0` em perfil isolado ou direcione o cache para uma pasta própria. Confira o comando efetivo e o reinício. Preservar conversas exige um teste específico de retomada.
7. Verifique ferramentas, contexto longo representativo e visão quando exigidos. Só promova se qualidade, memória, reinício e reversão passarem. Guarde o perfil anterior e respeite os limites físicos do ensaio.


### Contraprova de integridade

Use um arquivo sintético em diretório de teste. Confira o original, altere o conteúdo mantendo o número de bytes e restaure a data de modificação com a precisão do sistema de arquivos. Exija que a mudança seja recusada. Na bancada, tamanho e data coincidiram depois da troca e o SHA-256 a detectou. Preserve essa contraprova ao experimentar qualquer cache. Nunca modifique os pesos reais para simular corrupção.

## Escolher o comparador

- Fixe a variante exigida pelo usuário. Se o requisito for Heretic, compare candidatos Heretic. Registre também o modelo de origem, a revisão e a receita da modificação. O nome do quantizador sozinho não decide a variante.
- Confira origem e SHA-256 de cada parte, inclusive PLE, MTP, projetor e tokenizer. Registre conversões e tipos de tensor. Igualdade em amostras é indício de procedência. Uma parte divergente impede declarar identidade integral. Se mudar a receita junto com o tamanho, atribua o resultado ao conjunto.
- Diferencie espaço dos pesos, cache KV por token e memória total. [LastKV](https://github.com/Zefan-Cai/LastKV) depende da arquitetura e da integração de inferência. [AmaFloat](https://github.com/AmaLS367/AmaFloat) trata pesos BF16. Verifique compatibilidade antes de extrapolar ganhos para outro formato, motor ou placa.

## Descobrir quando rever

1. Congele gabaritos, formatos, limites e gatilhos observáveis antes de rodar. Exemplos de gatilhos são orçamento de raciocínio atingido, tipo inválido e violação de restrição verificável. Confira a contagem efetiva do motor mesmo com término normal. Ausência de contador fica `NAO_MEDIDO`.
2. Sem revelar o gabarito, compare a resposta inicial, a revisão que vê essa resposta e a tentativa independente que só vê a pergunta. Iguale os orçamentos das duas alternativas e alterne sua ordem. Meça o efeito de aumentar o limite separadamente da mudança de instrução.
3. Registre erros iniciais, detecções, falsos alarmes, correções, acertos perdidos, protocolos inválidos e custo acumulado. Reporte também a fração de erros fora do gatilho em uma amostra completa. Uma seleção de falhas antigas serve para diagnosticar. Reserve casos inéditos para decidir a adoção.
4. Quando houver uma verificação exata, teste uma ferramenta limitada. Separe a tradução do pedido, os argumentos, a execução e o resultado. Em filas pequenas, o modelo pode indicar as relações e uma função local enumerar as permutações. Limite entradas e operações, recuse regras desconhecidas e jamais execute código gerado. Confira se a transcrição representa a pergunta, inclusive nos casos em que uma tradução errada produziria o mesmo total.
5. Inclua controles em que a ferramenta deve se abster. Uma escolha indevida bloqueia uso automático. Preserve o resultado original quando a revisão falhar e exponha divergências. Registre por separado ganhos do modelo, do cliente e da ferramenta.

### O que mudou a decisão no Qwen4 Heretic

- Em seis problemas de filas que atingiram o limite inicial, o modelo sinalizou cinco erros e não corrigiu nenhum com a revisão ampliada. Uma tentativa independente acertou dois. Uma indicação de erro sozinha não autoriza substituir a resposta.
- Com a ferramenta de contagem, uma rodada devolveu o total certo mesmo com transcrição divergente. Compare a transcrição com o pedido antes de aceitar a contagem. Distinga divergência textual de mudança efetiva de sentido.
- A primeira instrução da ferramenta falhou nos dois testes de abstenção. Ao repetir, pontue separadamente ausência de chamada, texto de recusa e término. Uma resposta fora do formato não prova que houve ação indevida.
- Um erro em Python ficou abaixo do teto de raciocínio. Meça também os erros que ficam fora do critério de revisão.
