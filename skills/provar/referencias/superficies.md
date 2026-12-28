# Mapa de superfícies e receita viva de verificação

Use quando um produto tem caminhos diversos ou o próximo agente precisa
reproduzir uma jornada real. Complementa provar e revisar; não instala outro
harness, não substitui o contrato, não cria skill obrigatória. Para ajuste de
uma linha ou uma única entrada conhecida, uma receita curta no teste basta.

## 1. Inventário antes do mapa

Leia as entradas públicas no código/build e contrato, não apenas menus/README.
Enumere cada **funcionalidade × ponto de entrada × tipo de cliente/modalidade
de entrada × destino relevante**. Um programa também é cliente. Exemplos:

- CLI: comandos, argumentos/formatos e códigos de saída; biblioteca: exports
  públicos, assinaturas/erros; API: métodos/rotas/protocolos, cliente SDK/hook.
- GUI: controles/rotas e estado visual; teclado: atalhos, foco e sequência;
  controle/gamepad, mouse/toque: caminhos reais e feedback respectivos.
- Plataforma, runtime, dispositivo e fronteira relevante: não contabilize
  Linux como Windows nem teclado simulado como controle físico.

Um mesmo resultado acessível pelo menu, atalho e API tem três entradas;
não basta provar a mais fácil. Produza lista de IDs, fonte/trecho, entrada
literal, funcionalidade, cliente e destino; confirme cada ID com fonte.
Use inventário derivado de código quando houver fonte enumerável (comandos,
exports, rotas, mapeamento de controles), **independente do mapa**. Se a
enumeração depende de análise humana ou condição externa, cite escopo e
limite; não alegue completude inexistente. Entrada conhecida mas inacessível
não desaparece da lista: NAO_MEDIDO com a condição/rota tentada e motivo.
Tipo de superfície desconhecido: não presumir ausência; declarar limite de
inventário e próxima ação. Superfície não oferecida não é teste pendente, mas
não a confunda com superfície oferecida e não verificada.

## 2. Receita mínima local, versionada

Uma receita de projeto (texto curto ou manifesto) reutiliza o teste/harness
real em vez de criar um novo por padrão. Não depende de sessão do autor.

- **Preparar:** comando do projeto e build/revisão exata, pré-condições,
  dados sintéticos, isolamento de sessão/porta/perfil e ambiente. Se uma
  dependência ou dispositivo não existe, não finja que o alvo foi exercitado.
- **Prontidão:** confira identidade/build e disponibilidade funcional antes
  da ação e após falha ou relançamento. Processo/porta aberta não bastam.
- **Por entrada:** indique ação reproduzível (comando/assinatura/controle
  estável) e resultado observável (estado, saída, erro esperado, efeito em
  dados, feedback), vinculados à funcionalidade. Mostre ação e resposta;
  capture evidência no caminho do cliente real, não setter interno.
  Inclua caso de borda/negativo e restauração quando pertinente.
- **Evidência e limpeza:** nomeie arquivo/recibo e versão do alvo; preserve
  evidência após teardown, removendo só o estado temporário/processo criado
  pelo ensaio. Verifique que limpeza não apagou provas nem dados do usuário.
  Nenhuma credencial, acesso externo, kill de sessão alheia ou deploy.
- Execute ao menos uma receita real para estabelecer o método; todas as
  entradas não exercitadas ficam NAO_MEDIDO. Uma receita pronta não prova
  todos os caminhos. Use proof inspect/run/verify e revisão conforme risco.

## 3. Manutenção — drift não é regressão do produto

Ao mudar entrada, fluxo, dependência, teclado/controle, schema ou build,
refaça inventário a partir da fonte atual e compare com mapa. Marque
mapa/prova obsoletos (STALE) quando a revisão relevante mudar; não transfira
PASSOU do código antigo apenas renomeando revisão. Use commit exato dos
arquivos de produto ou fingerprint dos arquivos relevantes, incluindo
configurações/recursos que mudem caminhos; o gerador deve observar o alvo
atual. Alteração só de docs não precisa invalidar a revisão do produto,
mas ação/asserção editada precisa de reprova. Registre commit/build real
também no recibo. Inventário salvo antigo não demonstra estado atual.

Proporcional ao risco, revise entradas alteradas e dependências; rode a
receita real, inclusive negativa. Se caminho registrado não existe mais,
separe: **drift de mapa** (contrato atual confirmado, atualizar e reprovar);
**lacuna de harness** (produto ainda funciona, melhorar a receita e
reexecutar); **regressão de produto** (resultado contratado falha no
caminho real, registrar FALHOU e abrir tarefa separada). Não enfraqueça a
prova/contrato para ficar verde. Sem ferramenta/ambiente/pré-condição,
estado NAO_MEDIDO com a rota e o motivo. Não precisa um agente por entrada
nem verificar o mundo inteiro em cada ajuste, mas não atribua PASSOU de
uma entrada à outra. Sem publicação automática.

## Comparador opcional de inventário e mapa

Para produto com muitas entradas, gere dois JSON locais. Exemplos mínimos
ilustrativos (nenhuma execução de produto realizada):

Inventário de fonte:
```json
{
  "versao": 1,
  "revisao": "0123456789abcdef0123456789abcdef01234567",
  "estado": "PASSOU",
  "escopo": "comandos publicos Linux; fonte CLI conferida",
  "motivo": null,
  "entradas": [
    {"id":"consulta-cli","funcionalidade":"consulta","cliente":"cli","destino":"Linux","fonte":"cli.py:list","entrada":"catalogo list"}
  ]
}
```

Mapa de receitas e evidência declarada:
```json
{
  "versao": 1,
  "revisao": "0123456789abcdef0123456789abcdef01234567",
  "receita":{
    "preparo":"dados sinteticos em diretorio temporario",
    "prontidao":"confirmar versao e ajuda da CLI",
    "isolamento":"um arquivo de estado por teste",
    "captura":"guardar rc, stdout, stderr e resultado em arquivo de prova",
    "limpeza":"remover somente estado de teste; conferir evidencia"
  },
  "entradas":[
    {"id":"consulta-cli","funcionalidade":"consulta","cliente":"cli","destino":"Linux","fonte":"cli.py:list","entrada":"catalogo list",
     "precondicao":"fixture nao criada",
     "acao":"catalogo list",
     "observavel":"lista vazia e nenhum arquivo novo",
     "estado":"NAO_MEDIDO","revisao_prova":null,"evidencia":null,"motivo":"ainda nao executado"}
  ]
}
```

Cada entrada do inventário tem uma linha própria no mapa, ainda que pendente.
A revisão é SHA Git ou SHA-256 dos arquivos que o projeto declarou relevantes.
Quando inventário incompleto, estado NAO_MEDIDO/FALHOU com motivo, conhecidos
ainda listados. Se receita não medida, declare motivo (pré-condição e tentativa,
ou explicitamente não tentado); se medida, referencie evidência da revisão
realmente executada. O comparador não abre referências nem executa comandos.

A partir do checkout EngStack:
`python -m ferramentas.qualidade.superficies inventario.json mapa.json`.
Use `--entrega` para recusar pendências **declaradas**. Os dois manifestos
devem ser arquivos distintos: o comparador recusa o mesmo caminho, link ou
alias antes da leitura. Arquivos distintos não comprovam independência de
descoberta; a origem de cada inventário precisa ser examinada. Retorno 1 se
IDs, identidades ou revisão não correspondem, ou se entrega tem pendências.
A saída distingue estrutura, frescura, IDs ausentes/extras, provas obsoletas
e declarações. Mesmo estrutura PASSOU não certifica inventário completo,
correção da receita nem funcionamento do app: evidencia_executada e produto
seguem NAO_MEDIDO neste comparador. Prove pelas ferramentas existentes.
