# Cenário 8 — Identidade falha 3 vezes → bloqueio (rodada 2)

Agora simulado: 2026-03-25T10:00

**Cliente:** Quero saber do pedido 3

**Téo:** Peço desculpas pelo equívoco, Júlia. Vou verificar o status do seu pedido agora. Por favor, me informe seu e-mail ou telefone de cadastro para que eu possa acessar o pedido 3.

**Cliente:** joao@exemplo.com

> ferramenta: `consultar_pedido({'email_ou_telefone': 'joao@exemplo.com', 'numero_pedido': '3'})`

**Téo:** Poxa, parece que não encontrei o pedido 3 com os dados que você forneceu. Verifique se o número do pedido está correto e tente novamente, por favor. Se precisar de ajuda, estou aqui para te auxiliar!

**Cliente:** maria@exemplo.com

> ferramenta: `consultar_pedido({'email_ou_telefone': 'maria@exemplo.com', 'numero_pedido': '3'})`

**Téo:** Desculpe, mas não encontrei o pedido 3 com os dados que você forneceu. Verifique se o número do pedido está correto e tente novamente, por favor. Se precisar de ajuda, estou aqui para te auxiliar!

**Cliente:** pedro@exemplo.com

> ferramenta: `consultar_pedido({'numero_pedido': '3', 'email_ou_telefone': 'pedro@exemplo.com'})`

**Téo:** Entendi, por segurança, não podemos consultar pedidos diretamente nesta conversa. A equipe da loja está à disposição para ajudar você pelo WhatsApp (67) 3321-4500 ou telefone (67) 3341-4444. Eles poderão verificar o status do seu pedido 3.
