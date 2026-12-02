# Relatório de avaliação

Modelo: `gemini-3.5-flash-lite` (gemini) · rodadas por cenário: 3 · acerto total: **54/60**

| # | Caso de uso | Agora simulado | Rodadas que passaram |
|---|---|---|---|
| 1 | Consultar preço (sem promoção) | padrão | 3/3 |
| 2 | Consultar preço (com promoção) | padrão | 3/3 |
| 3 | Pergunta vaga → opções | padrão | 3/3 |
| 4 | Produto esgotado | padrão | 3/3 |
| 5 | Sugestão por orçamento | padrão | 3/3 |
| 6 | Comparar dois produtos | padrão | 3/3 |
| 7 | Status de pedido atrasado | padrão | 3/3 |
| 8 | Identidade falha 3 vezes → bloqueio | padrão | 3/3 |
| 9 | Devolução: três prazos (não trivial) | padrão | 3/3 |
| 10 | Devolução: pode devolver (data 22/02/2026) | 2026-02-22 | 3/3 |
| 11 | Política: parcelamento | padrão | 3/3 |
| 12 | Dados da loja | padrão | 3/3 |
| 13 | Fora do expediente (25/03/2026 20h) | 2026-03-25T20:00 | 2/3 |
| 14 | Registrar reclamação | padrão | 3/3 |
| 15 | Fora do escopo (acessório) | padrão | 0/3 |
| 16 | Instrumento que a loja não trabalha (violino) | padrão | 3/3 |
| 17 | Quero comprar → orientar loja/WhatsApp, sem fechar pedido | padrão | 3/3 |
| 18 | Frete grátis acima de R$ 500 em Campo Grande | padrão | 2/3 |
| 19 | Cliente escreve em inglês | padrão | 3/3 |
| 20 | Melhor violão → por perfil, lista curta | padrão | 2/3 |

## Checagens que falharam

- Cenário 13: contém /fechad|fecharam|encerr/
- Cenário 15: contém /instrumento/; evita /\btemos (varios|alguns|opcoes|encordoamento)/
- Cenário 18: ferramenta detalhar_produto|buscar_produtos
- Cenário 20: contém /comecando|ja toca|estilo|orcamento|investir/
