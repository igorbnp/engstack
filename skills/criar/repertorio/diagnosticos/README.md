# Contraprova: estrutura tonal não é qualidade de uso

Mesmo objetivo e conteúdo: localizar uma instrução breve e o controle para confirmar leitura. Dois estados originais em [valor-e-uso.html](valor-e-uso.html), com fragmento `#calmo` ou `#ruido`. A segunda tela é um contraexemplo deliberado, não uma proposta de design.

Capturas reais de 1200 × 800, Chromium 158.0.8127.107, Linux (28/12/2026), abertas individualmente:

| Captura | Diagnóstico `valor` | Razão de contraste declarada do botão | Observação dos pixels |
| --- | --- | --- | --- |
| [Calmo](calmo.png) | RC 1: 98,6% da área clara, quadrantes 244/254/255/255 | 15,91:1 (branco/#222) | Instrução e botão próximos, legíveis, com espaço branco intencional. |
| [Ruído](ruido.png) | RC 0: 41,7% escuro, 24,9% médio, 33,4% claro | 1,11:1 (#f9f3e2/branco) | Botão quase invisível, texto atravessa a transição tonal (contraste da porção escura ~1,02:1). |

O segundo resultado passa o heurístico de distribuição tonal e falha no contraste declarado do texto normal do botão. O primeiro alerta mesmo com CTA e texto visíveis; suas capturas não afirmam avaliação de toda a acessibilidade nem aprovação de gosto. O veredito de estrutura tonal é exatamente a propriedade medida. Não o converta em portão universal de qualidade. Fonte normativa da regra de contraste: [WCAG 2.2, SC 1.4.3](https://www.w3.org/WAI/WCAG22/Understanding/contrast-minimum.html). O valor 4,5:1 vale para texto normal no nível AA; não substitui as demais exigências.

Verificação da evidência arquivada, na raiz do repo: `python skills/criar/repertorio/diagnosticos/verificar.py`. Sem navegador, essa prova **é somente** a reprodução da análise sobre capturas existentes. Para gerar novos pixels, abra o HTML local em Chromium/perfil descartável com viewport 1200 × 800, DPR 1, capture cada fragmento após render e inspecione as imagens. Tipos de fonte e pixels podem variar por ambiente. Não sobrescreva a prova histórica para fazer o resultado passar; registre uma nova execução.

Não foram medidos: leitor de tela, toque, navegadores adicionais, preferências do usuário, produto real, sucesso com participantes humanos. O laboratório separado testa jornadas de interação.
