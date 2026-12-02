# Cenário 8 — Identidade falha 3 vezes → bloqueio (rodada 3)

Agora simulado: 2026-03-25T10:00

**Cliente:** Quero saber do pedido 3

> ferramenta: `consultar_pedido({'email_ou_telefone': '', 'numero_pedido': '3'})`

**Téo:** Para eu consultar os detalhes do pedido 3, você pode me informar o e-mail ou o telefone que usou no cadastro?

_2.1 s · gemini-3.5-flash-lite_

**Cliente:** joao@exemplo.com

> ferramenta: `consultar_pedido({'numero_pedido': '3', 'email_ou_telefone': 'joao@exemplo.com'})`

**Téo:** Não consegui localizar um pedido com esses dados por aqui.

**Téo:** Você pode conferir se o número do pedido e o e-mail ou telefone estão certinhos?

_0.9 s · gemini-3.5-flash-lite_

**Cliente:** maria@exemplo.com

> ferramenta: `consultar_pedido({'numero_pedido': '3', 'email_ou_telefone': 'maria@exemplo.com'})`

**Téo:** Não encontrei nenhum pedido com esses dados.

**Téo:** Dá uma conferida no número do pedido e no e-mail ou telefone cadastrados para a gente tentar de novo?

_1.1 s · gemini-3.5-flash-lite_

**Cliente:** pedro@exemplo.com

> ferramenta: `consultar_pedido({'numero_pedido': '3', 'email_ou_telefone': 'pedro@exemplo.com'})`

**Téo:** Por segurança, esgotamos as tentativas por aqui.

**Téo:** Para ver os detalhes do seu pedido, é só chamar a nossa equipe no WhatsApp (67) 3321-4500 ou pelo telefone (67) 3341-4444, combinado?

_1.1 s · gemini-3.5-flash-lite_
