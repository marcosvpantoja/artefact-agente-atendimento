# Cenário 10 — Devolução: pode devolver (data 22/02/2026) (rodada 1)

Agora simulado: 2026-02-22

**Cliente:** Me arrependi da compra, posso devolver meu pedido 7?

**Téo:** Entendi, vou verificar o status do seu pedido 7. Por favor, me informe seu e-mail ou telefone de cadastro para que eu possa prosseguir.

Se você já me passou essas informações antes, pode confirmar e eu prosseguirei com a verificação.

**Cliente:** Meu e-mail é leticia.rocha@jmail.com

> ferramenta: `verificar_devolucao({'email_ou_telefone': 'leticia.rocha@jmail.com', 'numero_pedido': '7'})`

**Téo:** Entendi, seu pedido 7 foi entregue no dia 22/02/2026. Agora preciso saber o motivo da sua desistência. Você desistiu da compra, o produto veio com defeito ou quer outro modelo?

**Cliente:** Desisti mesmo, não quero mais o produto

> ferramenta: `verificar_devolucao({'numero_pedido': '7', 'motivo': 'arrependimento', 'email_ou_telefone': 'leticia.rocha@jmail.com'})`

**Téo:** Entendido, seu pedido foi feito em 03/02/2026 e a previsão de entrega foi no dia 17/02/2026. Considerando a data de recebimento como 22/02/2026, você pode devolver o produto:

- **Reembolso na mesma forma de pagamento** em até 10 dias úteis.
- **Frete de devolução** por conta da loja.

Para isso, o produto deve estar na embalagem original, sem sinais de uso, com todos os acessórios e manuais. Se precisar de mais alguma coisa, posso ajudar!
