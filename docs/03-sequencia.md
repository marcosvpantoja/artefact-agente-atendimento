# 03 — Diagrama de sequência: devolução do pedido 7

> Quem conversa com quem, e em que ordem, numa conversa real. Caso escolhido: o não trivial (fluxos 5 e 6). Data simulada: 25/03/2026 às 10h (D-20, D-35).

**Dados reais usados:** pedido 7, cliente Letícia Gonçalves Rocha (leticia.rocha@jmail.com), ukulele Shelby SU-21S Soprano, comprado em 03/02/2026, entrega prevista em 17/02/2026.

```mermaid
sequenceDiagram
    autonumber
    actor C as Cliente
    participant T as Téo (código)
    participant M as Modelo de IA (Gemini 3.5 Flash Lite)
    participant F as Ferramentas (código)
    participant D as Dados (CSV + manual)

    C->>T: "Quero devolver meu pedido 7, veio com defeito"
    T->>M: mensagem + instruções + manual inteiro + estado da conversa
    M-->>T: pedir número do pedido e e-mail ou telefone
    T-->>C: "Me passa o e-mail ou telefone do cadastro?"
    C->>T: "leticia.rocha@jmail.com"
    T->>M: nova mensagem + histórico
    M->>T: chamar verificar_devolucao(pedido 7, e-mail, motivo = defeito)
    T->>F: executar a ferramenta com a data simulada
    F->>D: ler pedido 7 e cadastro do cliente
    D-->>F: pedido, datas e e-mail cadastrado
    Note over F: Confere identidade (fluxo 5).<br/>Se não conferir: resposta genérica + soma 1 tentativa.
    Note over F: Calcula prazos (D-28):<br/>30 dias da compra → 50 dias: fora<br/>90 dias do recebimento → 36 dias: dentro
    F-->>T: conclusão pronta escrita pelo código (D-52) + nome confirmado: Letícia
    T->>M: resultado da ferramenta
    M-->>T: redige a resposta só com esses fatos, no tom do Téo
    Note over T: Separa em mensagens curtas (D-55)<br/>e confere o nome usado (D-51)
    T-->>C: "Puxa, Letícia, que chato o produto ter vindo com defeito."
    T-->>C: "Já passaram os 30 dias da compra para a troca direto na loja,<br/>mas a garantia legal de 90 dias cobre e a gente te ajuda com o fabricante."
```

**O que este diagrama mostra:**
- O **modelo nunca calcula nem consulta dados**: ele só decide qual ferramenta chamar e redige a resposta com o que a ferramenta devolveu.
- **Identidade, tentativas e prazos ficam no código** (passos 8 a 12), por isso não dependem do modelo acertar.
- A **data simulada entra pelo código**, não pelo modelo; trocar a data muda o resultado sem mexer nas instruções.
- O manual inteiro vai junto da mensagem (passo 2), conforme a D-31.
- O modelo pode ser o Gemini (padrão) ou o local (Ollama); a sequência é a mesma (D-54).
- Se o modelo não chamar a ferramenta mesmo com pedido e e-mail já informados, o código chama no lugar dele (D-49).
