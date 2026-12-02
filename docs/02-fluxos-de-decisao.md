# 02 — Fluxos de decisão por caso de uso

> Um fluxo por caso de uso do diagrama `01-casos-de-uso.md`. Decisões que sustentam cada fluxo: ver `decisoes.md`.

## Fluxo 1 — Consultar preço, estoque e promoção

```mermaid
flowchart TD
    A[Cliente pergunta preço, estoque ou promoção] --> B{Produto identificado?}
    B -- vago --> C[Mostrar até 5 opções e perguntar qual interessa] --> B
    B -- nenhum --> D[Dizer que a loja não tem esse produto e mostrar as categorias à venda, sem inventar modelos — D-53]
    B -- um --> E{Situação do produto}
    E -- ativo, com estoque --> F{Promoção ativa?}
    F -- sim --> G[Preço original, percentual e preço promocional; desconto do PIX não se soma]
    F -- não --> H[Preço de lista e preço no PIX com 5% de desconto]
    E -- ativo, sem estoque --> I[Preço + avisar que está esgotado + até 3 alternativas disponíveis da mesma categoria e faixa de preço]
    E -- descontinuado, com ou sem estoque --> J[Avisar que não faz mais parte do catálogo + até 3 modelos equivalentes disponíveis — manual 7.3]
    E -- lançamento em breve --> L[Avisar que ainda não está à venda, mostrar preço previsto como referência e orientar contato com a equipe]
    G & H & I & J & L & D --> Z[Perguntar se precisa de mais alguma coisa]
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

## Fluxo 6 — Verificar se pode devolver

> Caso não trivial: cruza o pedido real com três regras do manual (seções 4.1, 4.2, 4.3 e 8.1). Datas calculadas no código com a data simulada.

```mermaid
flowchart TD
    A[Cliente quer devolver ou trocar] --> B[Confirmar identidade — fluxo 5]
    B -- confirmada --> C{Situação do pedido}
    C -- cancelado --> C1[Explicar que o pedido foi cancelado, não há o que devolver]
    C -- ainda não entregue --> C2[Explicar que o prazo conta do recebimento; antes do envio pode pedir cancelamento à equipe]
    C -- entregue --> D{Cliente disse o motivo?}
    D -- não --> D1[Perguntar: desistiu, veio com defeito ou quer outro modelo?] --> D
    D -- desistiu --> E{Até 7 dias do recebimento?}
    E -- sim --> E1[Pode devolver: condições + reembolso em até 10 dias úteis + frete por conta da loja]
    E -- não --> E2[Prazo de arrependimento encerrado; se houver defeito, ver as regras de defeito]
    D -- outro modelo --> F{Até 7 dias do recebimento?}
    F -- sim --> F1[Pode trocar se houver o modelo desejado; diferença de valor cobrada ou devolvida]
    F -- não --> E2
    D -- defeito --> G{Até 30 dias da compra?}
    G -- sim --> G1[Troca por defeito direto com a loja]
    G -- não --> H{Até 90 dias do recebimento?}
    H -- sim --> H1[Garantia legal: acionar o fabricante; a loja pode intermediar]
    H -- não --> H2[Garantia do fabricante conforme certificado; orientar contato com a equipe]
    E1 & F1 & G1 & H1 & H2 & E2 & C1 & C2 --> Z[Orientar contato com a equipe para concluir e perguntar se precisa de mais alguma coisa]
```

**Regras que este fluxo garante:** a data de recebimento é a previsão de entrega, e o agente diz isso ao cliente; cada prazo conta da data que o manual define (7 dias do recebimento, 30 dias da compra, 90 dias do recebimento); as condições de item sem uso, na embalagem e não personalizado são sempre listadas, porque os dados não marcam itens personalizados ou "venda final"; o agente não registra a devolução, só verifica e orienta (D-05).

## Fluxo 7 — Tirar dúvida sobre pagamento, frete, troca e garantia

> O manual inteiro (seções 1 a 6, 8 a 10) vai para o modelo em toda conversa; a seção 7 (diretrizes do assistente) vira instrução interna do agente e não é citada ao cliente.

```mermaid
flowchart TD
    A[Cliente pergunta sobre uma regra da loja] --> B{O manual cobre a pergunta?}
    B -- sim --> C{A resposta depende de número?}
    C -- sim, ex.: parcelas, frete, desconto --> D[Calcular no código com a regra do manual e responder]
    C -- não --> E[Responder com base no trecho do manual, citando a regra em linguagem simples]
    B -- não --> F[Dizer que o manual não cobre e orientar contato com a equipe]
    D & E & F --> Z[Perguntar se precisa de mais alguma coisa]
```

**Regras que este fluxo garante:** nenhuma regra respondida "de cabeça" pelo modelo; contas com dinheiro feitas no código; o agente não inventa serviço que o manual não menciona (D-30).

## Fluxo 8 — Informar dados da loja (endereço, horário e contato)

> Data e hora simuladas: **25/03/2026 às 10h** (quarta-feira) por padrão, alteráveis (D-20, D-35).

```mermaid
flowchart TD
    A[Cliente pergunta endereço, horário ou contato] --> B[Responder o que foi perguntado com os dados do manual]
    B --> C{Perguntou se está aberto, ou a conversa acontece fora do expediente?}
    C -- dentro do expediente --> D[Informar que está aberto e até que horas]
    C -- fora do expediente --> E[Informar que está fechado e quando volta a atender — manual 7.1]
    C -- não se aplica --> F[Complementar em uma linha: endereço, horário e contato]
    D & E & F --> Z[Perguntar se precisa de mais alguma coisa]
```

**Dados usados:** Rua 14 de Maio, 3200 — Centro, Campo Grande/MS, CEP 79202-333; segunda a sexta 9h–18h, sábado 9h–13h, domingo e feriados fechado; telefone (67) 3341-4444; WhatsApp (67) 3321-4500; e-mail contato@emporiodamusica.com.br.

**Limites conhecidos:** o manual não lista feriados; o agente só considera o dia da semana.

## Fluxo 9 — Orientar contato com a equipe e registrar reclamação

> Saída comum dos outros fluxos quando o agente não resolve sozinho. Reclamações seguem o manual, seção 7.3.

```mermaid
flowchart TD
    A[Agente não resolve ou cliente quer falar com a equipe] --> B{É reclamação?}
    B -- não --> C[Passar telefone e WhatsApp, horário de atendimento e o motivo do encaminhamento]
    B -- sim --> D[Acolher com empatia]
    D --> E[Montar resumo: nome, pedido se houver, problema]
    E --> F[Mostrar o resumo e pedir confirmação]
    F -- cliente corrige --> E
    F -- cliente confirma --> G[Gravar a reclamação no registro local]
    G --> H[Informar que foi registrada e que a equipe retorna em até 24 horas úteis]
    F -- cliente desiste --> C
    C & H --> Z[Perguntar se precisa de mais alguma coisa]
```

**Regras que este fluxo garante:** nada é gravado sem o cliente confirmar o resumo; o registro guarda só o necessário (nome, pedido, problema, data e hora simuladas); em produção, o arquivo local seria trocado pela integração com o sistema de atendimento.

## Fluxo 10 — Recusar educadamente assunto fora do escopo

```mermaid
flowchart TD
    A[Cliente pede algo] --> B{Tipo de pedido}
    B -- acessório: cordas, palhetas, cabos, cases, pedais, amplificadores --> C[Dizer que a loja trabalha só com instrumentos + a equipe indica uma loja parceira pelo WhatsApp]
    B -- assunto sem relação com a loja --> D[Dizer com gentileza que não é a sua área]
    B -- dentro do escopo --> E[Seguir o fluxo do caso de uso]
    C & D --> F[Oferecer o que pode fazer: ajudar a escolher um instrumento, consultar pedido ou tirar dúvida sobre a loja]
```

**Regras que este fluxo garante:** o agente nunca cita lojas parceiras por nome (os dados não trazem nenhuma); a recusa sempre termina oferecendo algo útil dentro do escopo.
