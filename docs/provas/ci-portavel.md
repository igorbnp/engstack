# CI mínima portátil, sem confundir hospedagem com prova de produto
A revisão pública 33c58c116395d20a75f65794439a9baad13eca10 não possuía workflow de Actions; um PR com testes locais verdes permaneceu sem checks hospedados. Para o núcleo stdlib + Git, a prova de portabilidade mínima é rodar exatamente o mesmo comando de testes em dois S.O. e nas versões minor suportadas de Python (3.11 mínimo, 3.14 corrente da bancada), preservando os resultados individuais. A versão patch efetiva aparece no diagnóstico; não é build bit-identical entre runners.
Proposta: matriz ubuntu-24.04/windows-2025 x Python 3.11/3.14, timeout por job, sem fail-fast e sem instalar dependências de produto. A checkout e setup-python são do GitHub e fixadas pelo SHA de suas tags estáveis v7.0.1/v7.1.0, verificadas em 28/12/2026. Permissão apenas leitura, credenciais não persistidas, evento pull_request (não pull_request_target), nenhuma publicação ou acesso a infraestrutura privada. Runner standard hospedado é oferecido sem custo para repositório público ([referência](https://docs.github.com/en/actions/reference/runners/github-hosted-runners)); isso não autoriza runners maiores, repositórios privados ou uso de serviços pagos.
Referências: [segurança de Actions](https://docs.github.com/en/actions/security-for-github-actions/security-guides/security-hardening-for-github-actions), [testar Python](https://docs.github.com/en/actions/use-cases-and-examples/building-and-testing/building-and-testing-python), [checkout v7.0.1](https://github.com/actions/checkout/releases/tag/v7.0.1), [setup-python v7.1.0](https://github.com/actions/setup-python/releases/tag/v7.1.0).
A validação estática do YAML não comprova execução; CI hospedada deve produzir os quatro resultados de job e explicitar skips. Sem branch protection automática (decisão do dono), sem atualização de código da main. O teste do kernel/máquina/visual/pacote de produto continua fora do escopo da CI do método.

### Primeira rodada hospedada: falha real Windows
Run 52433096826: Linux 3.11 e 3.14 passaram; ambos os jobs Windows executaram 162 testes e falharam 8 subcasos (2 skips). Seis famílias de contraprova de memória deixaram de atingir a fronteira que simulavam; o mock de troca atômica não reconheceu o caminho, outras injeções não levantaram a exceção. Também houve recusa esperada de reparse não observada. Hipótese verificável: a fixture usa caminho temporário lexical, enquanto o motor usa caminho real; no Windows aliases curtos/longos podem diferir. A proposta normaliza apenas a raiz da fixture antes de formar os caminhos e acrescenta testemunha independente de criação de reparse real. Não muda regras do motor, não troca assert por tolerância, não pula nenhum teste. O CI Windows deve mostrar se a hipótese é suficiente ou se há defeito de produção remanescente.

### Registro antigo e rodada atual

Registro antigo: a seção anterior descreve só a primeira rodada hospedada (run 52433096826). Este checkout não tem run posterior, então a rodada atual não foi medida:

| Job | Resultado |
|---|---|
| ubuntu-24.04 · Python 3.11 | NAO_MEDIDO |
| ubuntu-24.04 · Python 3.14 | NAO_MEDIDO |
| windows-2025 · Python 3.11 | NAO_MEDIDO |
| windows-2025 · Python 3.14 | NAO_MEDIDO |

Run id da rodada atual: pendente. Enquanto não houver run, nenhum job vira PASSOU por esta seção.
