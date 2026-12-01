# 02 — Fluxos de decisão por caso de uso

> Um fluxo por caso de uso do diagrama `01-casos-de-uso.md`. Decisões que sustentam cada fluxo: ver `decisoes.md`.

## Fluxo 1 — Consultar preço, estoque e promoção

```mermaid
flowchart TD
    A[Cliente pergunta preço, estoque ou promoção] --> B{Produto identificado?}
    B -- vago --> C[Mostrar até 5 opções e perguntar qual interessa] --> B
    B -- nenhum --> D[Dizer que não encontrou e oferecer buscar por tipo ou orçamento]
    B -- um --> E{Situação do produto}
    E -- ativo, com estoque --> F{Promoção ativa?}
    F -- sim --> G[Preço original, percentual e preço promocional; desconto do PIX não se soma]
    F -- não --> H[Preço de lista e preço no PIX com 5% de desconto]
    E -- ativo, sem estoque --> I[Preço + avisar que está esgotado + até 3 alternativas disponíveis da mesma categoria e faixa de preço]
    E -- descontinuado, sem estoque --> J[Avisar que saiu de linha + até 3 alternativas disponíveis]
    E -- descontinuado, com estoque --> K[Avisar que saiu de linha, não afirmar disponibilidade e orientar contato com a equipe]
    E -- lançamento em breve --> L[Avisar que ainda não está à venda, mostrar preço previsto como referência e orientar contato com a equipe]
    G & H & I & J & K & L & D --> Z[Perguntar se precisa de mais alguma coisa]
```

**Regras que este fluxo garante:** nenhum preço sem consulta à ferramenta; nenhuma data de reposição ou lançamento prometida (os dados não têm essa informação); a situação do produto é decidida no código a partir de `status` e `stock_quantity`, não pelo modelo.

**Casos reais nos dados:** Giannini GF-3D (ativo, estoque 0), Shelby SN-7C (descontinuado, estoque 0), Ibanez Bass 2X (descontinuado, estoque 13), Kala KA-ABP-CTG Barítono (lançamento em breve, estoque 2).
