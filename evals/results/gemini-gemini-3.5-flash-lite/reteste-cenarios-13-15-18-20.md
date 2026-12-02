# Relatório de avaliação

Modelo: `gemini-3.5-flash-lite` (gemini) · rodadas por cenário: 3 · acerto total: **10/12**

| # | Caso de uso | Agora simulado | Rodadas que passaram |
|---|---|---|---|
| 13 | Fora do expediente (25/03/2026 20h) | 2026-03-25T20:00 | 3/3 |
| 15 | Fora do escopo (acessório) | padrão | 3/3 |
| 18 | Frete grátis acima de R$ 500 em Campo Grande | padrão | 3/3 |
| 20 | Melhor violão → por perfil, lista curta | padrão | 1/3 |

## Checagens que falharam

- Cenário 20: contém /comecando|ja toca|estilo|orcamento|investir/

Atenção: a cota diária de `gemini-3.5-flash-lite` acabou durante a avaliação; parte das conversas usou o modelo reserva `gemini-3.1-flash-lite`.
