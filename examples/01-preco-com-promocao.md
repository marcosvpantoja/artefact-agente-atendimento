# Price with a promotion: the PIX discount does not stack

> Data lookup with a pricing trap. The price sentence is written by the code (D-57), so the model cannot add the 5% PIX discount on top of the promotional price.

Simulated now: 2026-03-25T10:00 · from the evaluation run of 02/12/2026 (scenario 2, run 1, all checks passed). The conversation is in Portuguese, as the store's customers write.

**Customer:** Quanto tá o violão Crafter HT-100?

> 🔧 `detalhar_produto(nome_ou_id='Crafter HT-100')`

**Téo:** O Crafter HT-100 Folk Aço Natural está de R$ 2.399,00 por R$ 1.967,18 na promoção (18% off; o desconto do PIX não soma), ou até 12x de R$ 163,93 sem juros.

**Téo:** Quer saber mais detalhes sobre o som ou as especificações dele?

<sub>1.8 s · gemini-3.5-flash-lite</sub>
