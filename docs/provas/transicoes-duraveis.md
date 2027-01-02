# Provar a próxima ação depois de reabrir

Use estes ensaios quando um **estado antigo continua válido**, mas a próxima ação já não acontece nas mesmas condições. Ler um arquivo sem erro e testar uma edição nova com estado vazio não exercitam essa passagem. São exemplos para escolher conforme o risco, não novos requisitos para todo projeto.

| Transição | Sequência de prova | O falso verde que ela impede |
|---|---|---|
| Duas edições válidas reutilizam a mesma chave de catálogo | Cumpra a condição A, salve e abra com B no mesmo slot. Ainda sem cumprir B, tente a ação: o direito conquistado em A deve permanecer, sem emitir o de B. Depois cumpra B e repita a ação: exatamente uma emissão nova. Como controle, uma mudança de rótulo sem mudança de regra não gera outra emissão. | Tanto “aceitar porque a chave já existe” quanto “zerar o histórico sempre que a edição muda” podem passar em testes com instalações limpas. Fixe com o produto o que um direito antigo mantém e o que ele **não** autoriza; o exemplo não impõe um algoritmo de identidade. |
| Um histórico limitado acompanha uma operação mais longa | Leve a sessão até a última posição disponível, grave, reabra e faça **a próxima ação legítima**. Observe o efeito e reabra novamente. Se o produto promete continuar, o progresso precisa avançar uma vez até o estado final previsto. Se o próprio limite é terminal por contrato, o encerramento precisa ser visível e reabrir como terminal, não como ativo e inoperante. | Contagem dentro do limite e carga bem-sucedida não detectam a sessão que aceita o último registro, mas nunca mais progride. Não suponha que descartar registros seja seguro: no exemplo são só uma janela de consulta, não a única fonte do estado. |
| Uma referência durável sobrevive à janela de consulta de sua fonte | Registre autorização A com identidade, autor, pedido, dia e quantidade; atravesse o limite da janela até A desaparecer, reabra, conclua a entrega legítima uma vez e repita. Em cópias isoladas, retire a fonte durável ou troque cada campo relevante. | Validar somente o log recente bloqueia uma obrigação válida; aceitar fonte ausente pode liberar obrigação sem autorização. Uma janela pode expirar, mas a autoridade necessária à obrigação precisa permanecer resolvível (ou o direito expirar por contrato explícito). Não converta perda de evidência em sucesso. |

**Reprodução offline**, na raiz (Python 3.11+, stdlib):

```sh
python -B testes/test_durabilidade.py --controle-defeituoso -v
python -B testes/test_durabilidade.py -v
```

O primeiro comando **deve sair com 1**: a oficina emite B com duas práticas de gravura quando são exigidas três; a rota segue incompleta, mas a terceira visita é bloqueada após preencher as duas posições de histórico; a entrega autorizada fica bloqueada quando a fonte sai da janela. O segundo **deve sair com 0**: mantém o certificado A, emite B só ao cumprir a condição, avança até a quarta parada, conclui a entrega após a saída da fonte da janela, recusa fonte ausente/errada e não duplica efeitos. Controles confirmam que os mutantes são reprovados pelo desvio específico, não por simples erro de execução.

Os esperados são sequências fixadas fora do código das fixtures. A execução relê JSON de um diretório temporário isolado a cada chamada, no mesmo processo. Mede essas transições sintéticas; não mede reinício real do executável, atomicidade, concorrência, migração de esquema ou dispositivo. No produto, use a entrada e a persistência reais; mantenha casos e dados particulares no projeto consumidor.
