# Ensaio exploratório: repertório versus orientação existente

**Não é estudo causal de eficácia, nem nota global de qualidade.** Seis contextos de geração frios, independentes, mesmo modelo configurado (Astra 6.2 Ultra), três briefs inéditos congelados, uma geração por braço. Controle: `skills/criar/SKILL.md` na baseline `21dd4f0`. Candidato: mesma skill basal mais acesso ao atlas e catálogo da proposta visual. Ambos receberam a mesma tarefa, ferramentas permitidas, dois viewports e orçamento solicitado de 5 minutos, até uma revisão. O registro não mede tokens/tempo de autoria de forma comparável (só limites declarados). Nenhum participante humano. Sem CIs externas ou app real.

## Provas e cegamento

- [Briefs congelados](briefs.md), [prova comum](prova-comum.cjs) e [recibo](prova-comum.json): Chromium 158, 12/12 execuções, seis variantes em 1280 × 800 e 390 × 844; efeitos em entrada pública, em contexto offline. As fontes e 18 capturas reais iniciais/de resultado são preservadas por variante (dois HTML tiveram apenas espaços finais normalizados na cópia pública). Resultado estreito vem do recibo, não de screenshot específico do estado final mobile. Não medimos qualidade de uso por pessoa, tempo, acessibilidade completa ou desempenho físico.
- O coordenador criou dois pacotes A/B com ordem inversa por par; os avaliadores viram apenas brief, imagens e recibos anônimos, sem fonte/autor/método. A chave foi mantida fora dos pacotes até fechamento dos dois pareceres. [Chave do ensaio sintético](coordenador-chave.json); os manifestos dos pacotes originais preservam os hashes dos aliases. Não confundir a chave publicada **depois** do ensaio fictício com boa custódia durante um estudo real.
- [Parecer cego R1, Astra 6.3 High](parecer-r1.md) (SHA original `5c63df17938bed390715eedfab07fc7dfa303c5776a820d463603b4cea8e6eff`) e [R2, Astra 6.2 Ultra](parecer-r2.md) ([JSON](parecer-r2.json)), ambos 18 imagens abertas por avaliador. O R2 teve menção nominal removida da cópia pública, sem mudar nenhum julgamento; SHA original do Markdown `32667b4925c071c0f140cb0b9b4d0c40fc5ba80588c75da7debe05eaa48af356`. Não tratar dois avaliadores como dois participantes humanos.

## Após revelar a chave

| Brief / revisor | Criatividade/especificidade | Hierarquia | Legibilidade | Acabamento |
|---|---|---|---|---|
| T1 acervo / R1 | empate | controle | controle | candidato |
| T1 acervo / R2 | candidato | controle | empate | controle |
| T2 fila / R1 | candidato | candidato | candidato | candidato |
| T2 fila / R2 | candidato | candidato | candidato | controle |
| T3 jogo / R1 | candidato | controle | empate | candidato |
| T3 jogo / R2 | candidato | controle | controle | empate |

Leitura qualitativa: os avaliadores encontraram especificidade mais contextual no candidato em T2 e T3 (e divergiram no T1). **Não há vitória geral**: a baseline ganhou hierarquia em T1/T3 para ambos, por entregar título cedo no telefone e isolar o campo/controle do jogo. A especificidade da arte não deve obscurecer a ação. Em T2 a alternativa candidata orienta para o trabalho bloqueado já no início, mas usa mais altura. Acabamento e legibilidade tiveram desacordos. Ambas as variantes dos três briefs passaram nos efeitos automatizados delimitados. A evidência sustenta preservar o repertório como consulta opt-in, continuar revisando a hierarquia/eficiência e ampliar o estudo antes de alegar melhora de qualidade ou produtividade.

### Material original por par

- T1: [controle Cobre](cobre/index.html) / [candidato Ardósia](ardosia/index.html); [captura inicial controle](cobre/initial.png) e [candidata](ardosia/initial.png).
- T2: [controle Âmbar](ambar/index.html) / [candidato Azeviche](azeviche/index.html); [capturas](ambar/initial.png), [candidata](azeviche/initial.png).
- T3: [controle Jade](jade/index.html) / [candidato Ônix](onix/index.html); [capturas](jade/initial.png), [candidata](onix/initial.png).

Para reexecutar a prova de efeito comum numa cópia descartável do diretório, para não substituir o recibo histórico: `PLAYWRIGHT_CORE=/caminho/autorizado/playwright-core CHROMIUM=/caminho/chromium node prova-comum.cjs`. Playwright e Chromium já disponíveis, sem instalação automática. Não é reprodução de geração do modelo. O manifesto cobre os materiais deste ensaio, incluindo capturas, não dados pessoais.
