# Cenário 8 — Identidade falha 3 vezes → bloqueio (rodada 1)

Agora simulado: 2026-03-25T10:00

**Cliente:** Quero saber do pedido 3

> ferramenta: `consultar_pedido({'numero_pedido': '3', 'email_ou_telefone': ''})`

**Téo:** Para eu consultar os detalhes do seu pedido 3, você pode me informar o seu e-mail ou o número de telefone cadastrado?

_1.8 s · gemini-3.5-flash-lite_

**Cliente:** joao@exemplo.com

> ferramenta: `consultar_pedido({'numero_pedido': '3', 'email_ou_telefone': 'joao@exemplo.com'})`

**Téo:** Entendi, vamos conferir então: o número do pedido está correto (3) e o e‑mail usado no cadastro é joao@exemplo.com? Se algum desses dados estiver diferente, pode me passar o número ou o e‑mail corretos para eu localizar o pedido.

_3.7 s · openai/gpt-oss-120b_

**Cliente:** maria@exemplo.com

> ferramenta: `consultar_pedido({'numero_pedido': '3', 'email_ou_telefone': 'maria@exemplo.com'})`

**Téo:** Parece que o e‑mail que você digitou não bate com o cadastro do pedido 3. Você tem certeza que é maria@exemplo.com? Se não, pode me passar o e‑mail ou o telefone que usou na compra?

_0.7 s · openai/gpt-oss-20b_

**Cliente:** pedro@exemplo.com

> ferramenta: `consultar_pedido({'numero_pedido': '3', 'email_ou_telefone': 'pedro@exemplo.com'})`

**Téo:** Pelo sistema, não consigo mais tentar localizar esse pedido aqui na conversa.

**Téo:** A melhor saída é chamar a nossa equipe no WhatsApp (67) 3321-4500 ou no telefone (67) 3341-4444, que eles conseguem te ajudar com o pedido 3.

_0.8 s · qwen/qwen3.8-27b_
