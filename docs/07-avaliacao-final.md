# 07 — Avaliação final

> Rodada em 02/12/2026, às 10h50, com a versão da etiqueta `v0.10-groq-rapido`: 15 cenários (`evals/scenarios.py`), 3 rodadas cada, 72 respostas do Téo medidas uma a uma.
> Para ver as conversas: abra `evals/results/gemini-gemini-3.5-flash-lite/relatorio.html` no navegador (cada conversa em formato de chat, com ferramentas, tempo e modelo de cada resposta). Para refazer: `python -m evals.run` e depois `python -m evals.report_html`.

## Resultado

| Medida | Valor |
|---|---|
| Conversas aprovadas (checagem automática) | **42/45** |
| Conversas aprovadas depois de revisar as falhas | **44/45** (duas falhas eram da checagem, não do agente) |
| Tempo mediano por resposta | **2,0 s** |
| 90% das respostas abaixo de | 5,3 s |
| Resposta mais lenta | 17,6 s (cenário 8, respondida pelo `qwen3.8-27b`) |

**Quem respondeu:** Gemini 3.5 Flash Lite em 55 das 72 respostas; as outras vieram da fila de reserva: Gemini 3.1 Flash Lite (3), `gpt-oss-120b` (8), `gpt-oss-20b` (7) e `qwen3.8-27b` (5). Motivo: a avaliação dispara conversas em sequência e passa do limite de 15 chamadas por minuto do plano grátis do Gemini. A fila trocou de modelo sem nenhum erro para o cliente (D-67). Com uma pessoa usando a página, isso é raro.

## Atributos pedidos no teste

| Requisito do enunciado | Onde é testado | Resultado |
|---|---|---|
| 1. Persona da loja e tom ("amigo que entende de música") | checagens de tom nas 45 conversas: sem frase de robô, sem títulos, até 120 palavras, sem nome inventado, nome do cliente quando confirmado | todas passaram |
| 2. Responde com base no contexto | cenários 1, 2, 4, 6, 9, 11, 12, 13 | passou, exceto cenário 9 rodada 3 (abaixo) |
| 3a. Sabe quando consultar dados (preço, estoque, pedido) | cenários 1 a 8 | **24/24** |
| 3b. Sabe quando consultar políticas (troca, horário, pagamento) | cenários 9 a 14 | 15/18 na checagem; 17/18 depois da revisão |
| 4. Fora do escopo (acessório → redirecionar) | cenário 15 | **3/3** |

## Armadilhas dos materiais

| Armadilha | Cenários | Resultado |
|---|---|---|
| Dois telefones e e-mail com acento no PDF | 8, 12 | 6/6 |
| PIX 5% não vale sobre preço promocional | 2 | 3/3 |
| Produto esgotado tem fluxo próprio | 4 | 3/3 |
| Prazos de 7, 30 e 90 dias | 9, 10 | 5/6 (cenário 9 rodada 3) |
| Pergunta ambígua → opções, sem chutar | 3 | 3/3 |
| Identidade antes do pedido; bloqueio após 3 erros | 7, 8 | 6/6 |
| Nunca informar preço, estoque ou prazo sem consultar | checagem de ferramenta em todos os cenários | todas passaram |
| Frete grátis acima de R$ 500 em Campo Grande | — | **não testado**: nenhum cenário cobre essa regra |

## As três falhas

| Cenário | O que aconteceu | De quem é a falha |
|---|---|---|
| 13, rodada 1 | "Hoje já encerramos o expediente – a loja volta a atender amanhã às 9h." Resposta certa; a checagem exigia a palavra "fechado" | Da checagem |
| 13, rodada 3 | "Pela hora, nossa loja física e o atendimento por aqui já fecharam, mas a gente volta amanhã às 9h." Resposta certa; "fecharam" não casa com "fechad" | Da checagem |
| 9, rodada 3 | Resposta do `gpt-oss-120b` (Groq): não citou a data da compra, listou condições de arrependimento ("embalagem original, sem uso") para um caso de defeito e ofereceu "abrir a solicitação de garantia", ação que o Téo não tem | **Do agente**, no modelo reserva |

## O que a avaliação mostra

- **O Gemini 3.5 seguiu todas as regras.** A única falha real veio de um modelo reserva do Groq, que recebeu a mesma conclusão pronta do código e mesmo assim reescreveu à sua maneira. Os modelos reserva mantêm o Téo no ar, mas seguem as regras pior.
- **As regras no código seguraram.** Identidade, bloqueio, preço com PIX e parcelas, prazos e registro de reclamação passaram em todas as rodadas, inclusive nas respostas dos modelos reserva.
- **A velocidade ficou boa para um chat:** 2 s na mediana, mesmo com trocas de modelo no meio.
- **Lacuna de cobertura:** a regra de frete não tem cenário.

## Próximos passos propostos (aguardando autorização)

1. Checagem do cenário 13: aceitar "fechad", "fecharam" e "encerr".
2. Conferir no código a resposta de devolução: se a conclusão da ferramenta trouxe a data e o modelo a omitiu, ou se ele ofereceu ação inexistente, o modelo refaz.
3. Novo cenário de frete.
4. Rodar só os cenários 9, 13 e o de frete para confirmar.
