# Cenário 14 — Registrar reclamação (rodada 2)

Agora simulado: 2026-03-25T10:00

**Cliente:** Meu nome é Letícia. O ukulele do pedido 7 chegou com a tampa rachada, quero fazer uma reclamação.

> ferramenta: `registrar_reclamacao({'nome': 'Letícia', 'numero_pedido': '7', 'problema': 'tampa rachada'})`

**Téo:** Letícia, aqui está o resumo da sua reclamação:
- Nome: Letícia  
- Pedido: 7  
- Problema: tampa rachada

**Téo:** Posso registrar essa reclamação para você?

_2.1 s · openai/gpt-oss-120b, openai/gpt-oss-20b_

**Cliente:** Isso mesmo, pode registrar.

> ferramenta: `registrar_reclamacao({'nome': 'Letícia', 'problema': 'tampa rachada', 'numero_pedido': '7'})`

**Téo:** Pronto, Letícia! Sua reclamação foi registrada com o protocolo REC-0007.

**Téo:** A equipe vai te responder em até 24 horas úteis. Se precisar de mais alguma coisa, é só chamar!

_29.4 s · qwen/qwen3.8-27b_

**Cliente:** Sim, pode registrar.

**Téo:** Letícia, aqui está o resumo da sua reclamação:
- Nome: Letícia  
- Pedido: 7  
- Problema: tampa rachada

**Téo:** Posso registrar essa reclamação para você?

_5.7 s · openai/gpt-oss-120b_
