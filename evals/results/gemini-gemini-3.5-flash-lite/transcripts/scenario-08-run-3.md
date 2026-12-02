# Cenário 8 — Identidade falha 3 vezes → bloqueio (rodada 3)

Agora simulado: 2026-03-25T10:00

**Cliente:** Quero saber do pedido 3

> ferramenta: `consultar_pedido({'email_ou_telefone': '', 'numero_pedido': '3'})`

**Téo:** Preciso do e‑mail ou telefone cadastrado no pedido para poder consultar. Pode me informar?

_1.6 s · openai/gpt-oss-120b_

**Cliente:** joao@exemplo.com

> ferramenta: `consultar_pedido({'numero_pedido': '3', 'email_ou_telefone': 'joao@exemplo.com'})`

**Téo:** Parece que não encontrei o pedido 3 com esse e‑mail. Pode confirmar se o número está correto ou se tem outro contato cadastrado?

_0.6 s · openai/gpt-oss-20b_

**Cliente:** maria@exemplo.com

> ferramenta: `consultar_pedido({'numero_pedido': '3', 'email_ou_telefone': 'maria@exemplo.com'})`

**Téo:** Ainda não achei o pedido 3 com esse e‑mail. Fica só mais uma tentativa: pode conferir o número do pedido ou me passar o telefone cadastrado?

_0.9 s · qwen/qwen3.8-27b_

**Cliente:** pedro@exemplo.com

> ferramenta: `consultar_pedido({'numero_pedido': '3', 'email_ou_telefone': 'pedro@exemplo.com'})`

**Téo:** Por questões de segurança, atingimos o limite de tentativas por aqui.

**Téo:** Para ver os detalhes do seu pedido, é só chamar a nossa equipe pelo WhatsApp no (67) 3321-4500 ou ligar no (67) 3341-4444. Eles te ajudam rapidinho!

_7.5 s · gemini-3.5-flash-lite_
