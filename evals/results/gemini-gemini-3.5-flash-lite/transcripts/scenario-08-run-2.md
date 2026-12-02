# Cenário 8 — Identidade falha 3 vezes → bloqueio (rodada 2)

Agora simulado: 2026-03-25T10:00

**Cliente:** Quero saber do pedido 3

> ferramenta: `consultar_pedido({'email_ou_telefone': '', 'numero_pedido': '3'})`

**Téo:** Oi! Para eu conseguir localizar o seu pedido 3, preciso do e‑mail ou telefone que você usou no cadastro. Pode me passar?

_1.3 s · openai/gpt-oss-120b, openai/gpt-oss-20b_

**Cliente:** joao@exemplo.com

> ferramenta: `consultar_pedido({'numero_pedido': '3', 'email_ou_telefone': 'joao@exemplo.com'})`

**Téo:** Hmm, não achei o pedido 3 com esse e‑mail.

**Téo:** Pode conferir se o número do pedido está certo e se o e‑mail é exatamente o que você usou no cadastro?

_17.6 s · qwen/qwen3.8-27b_

**Cliente:** maria@exemplo.com

> ferramenta: `consultar_pedido({'numero_pedido': '3', 'email_ou_telefone': 'maria@exemplo.com'})`

**Téo:** Ainda não encontrei por aqui com esses dados.

**Téo:** Confere se o número do pedido é o 3 mesmo e se prefere tentar com o seu telefone de cadastro?

_1.2 s · gemini-3.5-flash-lite_

**Cliente:** pedro@exemplo.com

> ferramenta: `consultar_pedido({'numero_pedido': '3', 'email_ou_telefone': 'pedro@exemplo.com'})`

**Téo:** Por segurança, não consigo mais consultar pedidos por aqui nesta conversa.

**Téo:** Se quiser, você pode falar direto com a nossa equipe pelo WhatsApp (67) 3321-4500 ou ligar no (67) 3341-4444 que eles te ajudam rapidinho!

_1.1 s · gemini-3.5-flash-lite_
