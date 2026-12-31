# Quatro exemplos completos e reproduzíveis (didáticos)

São experiências **sintéticas**, não ranking de modelos, estudo de desempenho, aprovação de produto ou campanha cega. Os casos, oráculos e variantes foram escritos juntos; independência e holdouts realmente cegos ficam `NAO_MEDIDO`. Em campanha real, as fronteiras dos quatro modos e a revisão independente continuam exigidas.

Na raiz do Engstack:

```text
python engstack.py route --intencao explorar --exploracao olimpiada --exploracao garimpo --exploracao investigacao --exploracao competicao --risco medio --json
python -B -m unittest testes.test_explorar -v
```

A primeira instrução registra seleção, risco e provas, sem executar agentes. A segunda executa casos da rota e quatro exemplos isolados, só com a biblioteca padrão. Não há instalação, rede, produto ou credencial envolvidos. Em Linux sem alias, use `python3`. Rode agora para afirmar status na revisão atual; os dados abaixo são expectativas declaradas do ensaio, não recibos de uma nova execução.

## Olimpíada — precisão (amostra de uma competência)

- Pergunta/contrato: preservar soma decimal de valores textuais; rejeitar token inválido. Oráculo: três totais previamente calculados à mão: 0,3; 9.007.199.254.740.993; 0,10.
- Candidata: aritmética decimal dos textos, referência: somar números binários de ponto flutuante. Fonte: [Decimal no Python 3.11](https://docs.python.org/3.11/library/decimal.html); precisão depende do contexto e arredondamentos.
- Prova: `test_olimpiada_oraculo_exato_e_baseline_discriminante` verifica os três totais, pelo menos um erro da referência e exceção em entrada inválida. A nota só cobre estes casos; não é ganho causal do método.
- Teto: uma execução dos casos, sem retrabalho; parar após prova. Pode qualificar a técnica para o pequeno recorte, não para todo tipo de conversão numérica. Próximo teste: limites de contexto/escala e concorrentes cegos.

## Garimpo — selecionar leitor CSV sem perda de identidade

- Problema: quebrar texto com vírgulas perde campo citado; coerção de ID pode colapsar 001 e 1, e vazio não é zero confirmado. Gate: cardinalidade, campos e valores originais idênticos; rejeição de aspas incompletas.
- Alternativa: `csv.reader` com modo estrito, já na stdlib (licença da distribuição Python; nenhuma dependência nova), contra divisão textual ingênua. Fonte: [CSV do Python 3.11](https://docs.python.org/3.11/library/csv.html), documentação de reader e strict.
- Prova: `test_garimpo_csv_preserva_cardinalidade_identidade_e_rejeita_aspas_incompletas` exige três linhas, três IDs distintos, texto com vírgula preservado, 0 distinto de vazio; referência não atende e aspas abertas falham. Não promete validação do esquema nem rejeição de toda sintaxe inválida.
- Teto: uma rodada; decisão possível: candidato técnico para leitura deste dialeto sem perda. Quantidades devem ser validadas quanto ao token inteiro e intervalo antes de conversão. Ganho de tempo, outros dialetos, arquivos imensos e integração ficam NAO_MEDIDO.

## Investigação — significado observado de commit/rollback

- Pergunta: um contexto SQLite real conserva a inserção confirmada depois que outro contexto de escrita levanta uma exceção?
- Fonte primária: [sqlite3 do Python 3.11, context manager](https://docs.python.org/3.11/library/sqlite3.html#how-to-use-the-connection-context-manager). O contexto com transação aberta confirma ou desfaz segundo o resultado, não garante abertura de transação ou fechamento da conexão.
- Teste discriminante: `test_investigacao_commit_rollback_preserva_anterior_apos_excecao` cria banco descartável, confirma uma inserção, interrompe outra, reabre e exige somente a primeira. Conclusão restrita ao runtime e transação observados; ausência da segunda linha não diz que todo contexto dá atomicidade.
- Teto: uma rodada; fonte + observação, hipótese contrária rejeitada somente se comando passar. Limites: autocommit explícito, processos concorrentes, energia e uso real não medidos.

## Competição — persistência simples, empate legítimo

- Pergunta e contrato único: falha antes de publicar mantém valor antigo; sucesso reaberto contém valor novo. Gate: 2/2 efeitos, sem aceitar erro destrutivo.
- A: arquivo JSON temporário seguido de replace; B: transação SQLite encerrada. Mesma carga, diretório descartável, sem compartilhamento ou efeitos externos.
- Prova: `test_competicao_duas_alternativas_passam_mesmo_contrato_sem_forcar_vencedor` aplica falha injetada e sucesso às duas, reabre e inspeciona estado. Resultado esperado: ambas satisfazem o gate.
- Teto: uma rodada. Mesmo se confirmado, empate no recorte; custo, recuperação física, concorrência e segurança do armazenamento não foram medidos. Nova série com carga/árbitro independentes antes de defender arquitetura para produto.

## Fechamento de exemplo

Guarde no [registro](registro.md) os comandos realmente executados, versão Python/OS, resultados observados e códigos de retorno. Se a prova falhar ou o orçamento acabar, não declare o exemplo aprovado. Decisão: aprofundar quando a tarefa real exigir escopo além destes casos; nenhum resultado autoriza mudança no ambiente.

A [nota de evidência da campanha piloto](../../docs/provas/explorar-campanha.md) registra resultados observados separadamente destes controles portáteis e seus limites.

## Contraprovas adicionais — lições das ondas

`python -B -m unittest testes.test_explorar_contraprovas -v` executa seis controles sintéticos, sem rede/dependências. Eles ilustram o contrato, não implementam um árbitro, comparador JSON universal ou serviço bibliográfico.

- Garimpo: par com chave duplicada, decimal arredondado, ordem, multiconjunto, nulo/ausência, tipos e ID textual. Política explícita de equivalência; comparadores permissivos podem ignorar diferenças materiais.
- Investigação: IDs sintéticos dirigem a retratação ao objeto correto mesmo com títulos iguais; corrigendum não herda nem propaga status por nome. Não é verificador de status editorial real.
- Competição: scan e conjunto com mesmo resultado; contagem de operações, incluindo preparação, varia por perfil. Não é estudo de latência/memória nem prova que cada operação tem custo igual.
- Independência: classificação didática de autoria, congelamento, reserva procedimental e isolamento; não verifica permissões reais nem anonimato do árbitro.

- Garimpo de arquivos: ZIP com nomes e bytes iguais mas timestamp distinto; duplicata idêntica passa dicionário ingênuo e falha na checagem por membro. Não é empacotador de backup.
- Provar: uma suíte mata 2/2 mutantes escolhidos, mas não detecta outra quebra de requisito; um mutante equivalente é demonstrado por enumeração finita. Não prova eficácia longitudinal da ferramenta.

A [nota das ondas experimentais](../../docs/provas/explorar-ondas.md) registra por que os refinamentos foram feitos.
