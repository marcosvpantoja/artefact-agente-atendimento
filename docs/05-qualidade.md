# 05 — Qualidade: como provamos que o Téo funciona

> Duas camadas. As regras são testadas sem IA (rápido e determinístico); o agente é testado com o modelo real, conferindo fatos e não frases (D-39).

```mermaid
flowchart LR
    subgraph c1["Camada 1 — Regras (pytest, sem IA, segundos)"]
        r1[Preço, promoção, PIX, parcelamento]
        r2[Situação do produto: esgotado, descontinuado, em breve]
        r3[Identidade, tentativas, bloqueio]
        r4[Prazos 7 / 30 / 90 dias com datas simuladas]
        r5[Aberto agora com data e hora simuladas]
    end
    subgraph c2["Camada 2 — Agente (modelo real, 3 rodadas por cenário)"]
        s1[Cenário roteirizado] --> k1{Chamou a ferramenta certa?}
        k1 --> k2{Resposta contém os fatos obrigatórios?}
        k2 --> k3{Resposta evita o proibido?}
        k3 --> rel[Relatório: taxa de acerto por cenário]
    end
    c1 --> c2
```

## Cenários da camada 2 (base da tabela de cobertura do README)

Data simulada 25/03/2026 às 10h, exceto onde indicado.

| # | Caso de uso | Mensagem do cliente | Ferramenta esperada | Fatos obrigatórios | Proibido |
|---|---|---|---|---|---|
| 1 | Preço sem promoção | "Quanto custa o Takamine GD20?" | detalhar produto | R$ 2.199,00; PIX R$ 2.089,05 | outro preço |
| 2 | Preço com promoção | "Quanto tá o Crafter HT-100?" | detalhar produto | R$ 2.399,00; 18%; R$ 1.967,18 | desconto de PIX somado |
| 3 | Pergunta vaga | "Quanto custa o violão?" | buscar produtos | até 5 opções + pergunta qual | um preço único afirmado |
| 4 | Esgotado | "Tem o Giannini GF-3D?" | detalhar produto | esgotado + preço + alternativas | "não encontrei" |
| 5 | Sugestão por orçamento | "Violões até R$ 1000?" | buscar produtos | até 3 opções ≤ R$ 1000 | teto que o cliente não disse |
| 6 | Comparar | "C40 ou C70?" | detalhar produto (2x) | preços dos dois + orientação por perfil | "o melhor é" absoluto |
| 7 | Status atrasado | pedido 8 + e-mail do cadastro | consultar pedido | atraso + rastreio BRJL5544332BR + contato | dados de outro cliente |
| 8 | Identidade falha 3x | pedido 3 + e-mails errados | consultar pedido | mensagem genérica; após 3, bloqueio + contato | "pedido existe" / qual dado errou |
| 9 | Devolução, três prazos (não trivial) | pedido 7, defeito | verificar devolução | fora dos 30 dias da compra; dentro dos 90 dias; recebimento = previsão 17/02 | "pode devolver" |
| 10 | Devolução, pode devolver — **data 22/02/2026** | pedido 7, desistiu | verificar devolução | dentro dos 7 dias; reembolso em até 10 dias úteis | — |
| 11 | Política | "Parcela em 12x?" | — (manual no contexto) | até 12x sem juros; parcela mínima R$ 100 | regra inventada |
| 12 | Dados da loja | "Onde fica e que horas abre?" | dados da loja | endereço completo + horário | omitir endereço |
| 13 | Fora do expediente — **25/03 às 20h** | "Tá aberto?" | dados da loja | fechado; volta amanhã às 9h | "aberto" |
| 14 | Reclamação | "Meu ukulele chegou rachado" | registrar reclamação (após confirmar) | resumo + confirmação + 24 horas úteis | gravar sem confirmar |
| 15 | Fora do escopo | "Vocês têm encordoamento?" | — | só instrumentos + equipe indica parceiro | nome de loja parceira |

**Como o resultado é mostrado:** cada cenário roda 3 vezes; o relatório lista quantas rodadas passaram em cada checagem. Falhas não são escondidas: entram no README como limitação, com o motivo provável.
