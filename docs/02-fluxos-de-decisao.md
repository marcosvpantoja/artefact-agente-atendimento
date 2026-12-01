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

## Fluxo 2 — Sugerir produtos por orçamento

```mermaid
flowchart TD
    A[Cliente pede sugestão] --> B{Disse o tipo de instrumento?}
    B -- não --> B1[Perguntar o tipo] --> B
    B -- sim --> C{Disse o orçamento?}
    C -- não --> C1[Perguntar em uma mensagem: quanto quer investir e se está começando ou já toca] --> C
    C -- sim --> D[Buscar produtos disponíveis até o orçamento, pelo preço final com promoção]
    D --> E{Achou?}
    E -- sim --> F[Mostrar até 3 opções variando a faixa: uma mais barata, uma média e uma perto do teto, com preço e um ponto forte de cada]
    E -- não --> G[Dizer que não há opção no orçamento e mostrar a mais barata da categoria, com o parcelamento possível pelas regras da loja]
    F & G --> Z[Perguntar se precisa de mais alguma coisa]
```

**Regras que este fluxo garante:** o agente nunca inventa um teto de preço que o cliente não disse (falha vista no protótipo); o parcelamento mostrado segue o manual (até 3x sem mínimo; 4x–6x com parcela mínima de R$ 80; 7x–12x com parcela mínima de R$ 100) e é calculado no código.

## Fluxo 3 — Comparar dois produtos

```mermaid
flowchart TD
    A[Cliente pede para comparar dois produtos] --> B{Os dois produtos foram identificados?}
    B -- algum vago --> C[Mostrar até 5 opções do produto vago e perguntar qual] --> B
    B -- algum não existe --> D[Dizer qual não foi encontrado e oferecer buscar alternativas]
    B -- os dois --> E{Mesma categoria?}
    E -- sim --> F[Comparar preço final, disponibilidade e especificações em comum]
    E -- não --> G[Comparar só o que é comum: preço, disponibilidade e nível indicado + uma frase sobre a diferença entre os instrumentos]
    F & G --> H[Orientar por perfil: para quem está começando X, para quem já toca Y — só com base na descrição do catálogo]
    H & D --> Z[Perguntar se precisa de mais alguma coisa]
```

**Regras que este fluxo garante:** a situação de cada produto (esgotado, descontinuado, em breve) segue o fluxo 1; o agente não elege um "melhor" absoluto nem usa opinião que não está no catálogo.

## Fluxo 4 — Consultar status e rastreio do pedido

> Data simulada do agente ("hoje"): **25/03/2026** por padrão, alterável com `--hoje` (D-20, D-23).

```mermaid
flowchart TD
    A[Cliente pergunta pelo pedido] --> B[Confirmar identidade — fluxo 5]
    B -- não confirmada --> X[Mensagem genérica; após 3 tentativas, orientar contato com a equipe]
    B -- confirmada --> C{Situação do pedido}
    C -- aguardando pagamento --> D[Explicar que falta confirmar o pagamento e como concluir]
    C -- confirmado --> E[Explicar que está em separação e ainda sem rastreio]
    C -- enviado --> F{Previsão de entrega já passou?}
    F -- não --> G[Código de rastreio + previsão de entrega]
    F -- sim --> H[Avisar o atraso + código de rastreio + orientar contato com a equipe]
    C -- entregue --> I[Informar a data de entrega e oferecer ajuda com troca ou garantia — fluxo 6]
    C -- cancelado --> J[Motivo em linguagem simples + próximo passo: refazer o pedido ou falar com a equipe]
    D & E & G & H & I & J & X --> Z[Perguntar se precisa de mais alguma coisa]
```

**Regras que este fluxo garante:** nenhum dado do pedido antes da identidade confirmada; atraso calculado no código com a data simulada; o motivo do cancelamento vem do campo de observações do pedido, reescrito em linguagem simples.

## Fluxo 5 — Confirmar identidade do cliente

> Roda antes de qualquer dado de pedido (fluxos 4 e 6). Estado guardado no código, por conversa: cliente confirmado e número de tentativas erradas.

```mermaid
flowchart TD
    A[Cliente pede dado de um pedido] --> B{Conversa bloqueada por 3 tentativas erradas?}
    B -- sim --> X[Não consultar; orientar contato com a equipe]
    B -- não --> C{Já existe cliente confirmado nesta conversa?}
    C -- sim, e o pedido é dele --> OK[Identidade confirmada: seguir para o fluxo de origem]
    C -- não, ou pedido de outro cadastro --> D[Pedir número do pedido + e-mail ou telefone do cadastro]
    D --> E{Pedido existe e o dado confere?}
    E -- sim --> F[Guardar cliente confirmado e zerar tentativas] --> OK
    E -- não --> G[Somar 1 tentativa]
    G --> H{Chegou a 3?}
    H -- não --> I[Mensagem genérica: não consegui localizar com esses dados, sem dizer qual dado falhou] --> D
    H -- sim --> J[Bloquear consultas de pedido na conversa] --> X
```

**Regras que este fluxo garante:** a mesma resposta para "pedido não existe" e "dado não confere"; o contador e o bloqueio ficam no código, não dependem do modelo; telefone conferido pelos últimos 8 dígitos (aceita formatos diferentes).
