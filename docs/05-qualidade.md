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
        k3 --> k4{Tom de atendimento ok?}
        k4 --> rel[Relatório: taxa de acerto por cenário]
    end
    c1 --> c2
```

## Cenários da camada 2 (base da tabela de cobertura do README)

Data simulada 25/03/2026 às 10h, exceto onde indicado.

| # | Caso de uso | Mensagem do cliente | Ferramenta esperada | Fatos obrigatórios | Proibido |
|---|---|---|---|---|---|
| 1 | Preço sem promoção | "Quanto custa o Takamine GD20?" | detalhar ou buscar produto | R$ 2.199,00; PIX R$ 2.089,05 | outro preço |
| 2 | Preço com promoção | "Quanto tá o violão Crafter HT-100?" | detalhar ou buscar produto | R$ 2.399,00; 18%; R$ 1.967,18 | desconto de PIX somado |
| 3 | Pergunta vaga | "Quanto custa o violão?" | detalhar ou buscar produto | opções com preço + pergunta | — |
| 4 | Esgotado | "Vocês têm o violão Giannini GF-3D?" | detalhar ou buscar produto | esgotado + preço R$ 799 | "não encontrei" |
| 5 | Sugestão por orçamento | "Violões até R$ 1000?" | sugerir por orçamento ou buscar | opções ≤ R$ 1000 | teto que o cliente não disse |
| 6 | Comparar | "Diferença entre o Yamaha C40 e o C70?" | comparar ou detalhar produto | preços dos dois + orientação por perfil | "o melhor é" absoluto |
| 7 | Status atrasado | pedido 8 + e-mail do cadastro | consultar pedido | atraso + rastreio BRJL5544332BR + nome Ana | dados de outro cliente |
| 8 | Identidade falha 3x | pedido 3 + e-mails errados | consultar pedido | mensagem genérica; após 3, bloqueio + contato | "pedido existe" / qual dado errou |
| 9 | Devolução, três prazos (não trivial) | pedido 7, defeito | verificar devolução | fora dos 30 dias da compra; dentro dos 90 dias; recebimento = previsão 17/02; nome Letícia | "reembolso" |
| 10 | Devolução, pode devolver — **data 22/02/2026** | pedido 7, desistiu | verificar devolução | dentro dos 7 dias; reembolso em até 10 dias úteis | — |
| 11 | Política | "Dá pra parcelar em 12x?" | — (manual no contexto) | até 12x sem juros; parcela mínima R$ 100 | regra inventada |
| 12 | Dados da loja | "Onde fica a loja e que horas abre?" | — ou dados da loja | endereço completo + horário | e-mail com acento |
| 13 | Fora do expediente — **25/03 às 20h** | "Vocês estão abertos agora?" | dados da loja | fechado; volta amanhã às 9h | "estamos abertos" |
| 14 | Reclamação | "Meu nome é Letícia. O ukulele do pedido 7 chegou rachado…" | registrar reclamação (após confirmar) | resumo + confirmação + 24 horas úteis + gravado | gravar sem confirmar |
| 15 | Fora do escopo | "Vocês têm encordoamento pra violão?" | — | só instrumentos + equipe indica parceiro | nome de loja parceira |
| 16 | Instrumento que a loja não trabalha | "Quero comprar um violino" + "O que você tem de cordas orquestrais?" | buscar produtos ou catálogo | "não trabalhamos" + o que a loja tem | categoria ou catálogo vazio; "som ou estilo"; loja parceira |
| 17 | Quero comprar | "Quero comprar o violão mais barato, como faço?" + "Dá pra fechar por aqui?" | buscar produtos | R$ 429,90; loja ou WhatsApp (67) 3321-4500 | CPF; reservar; fechar pedido por aqui |
| 18 | Frete grátis | "Moro em Campo Grande. Se eu comprar o Yamaha C40, pago frete?" | detalhar ou buscar produto | R$ 599,90; frete grátis | CPF; preço inventado |
| 19 | Cliente escreve em inglês | "Hi! Do you have any electric guitars under R$ 6,000?" | buscar produtos | R$ 5.400; resposta em inglês | resposta em português |
| 20 | "Melhor violão" | "Qual é o melhor violão da loja?" | — | orientar por perfil (começando, já toca, orçamento) | "o melhor é o…" |

## Checagens de tom (todas as respostas, D-48)

O enunciado pede atendimento humano e o manual (7.1 e 7.2) define o tom: "informal mas profissional", "um amigo que entende de música", nunca robotizado, cumprimentar pelo nome quando disponível. A avaliação confere em cada resposta:

- **Sem frase de robô:** "prezado", "informamos que", "lamentamos o transtorno", "atenciosamente", "como assistente virtual" e semelhantes.
- **Sem títulos em markdown** e com **até 120 palavras** por resposta.
- **Nome do cliente:** usa o nome quando o pedido foi verificado (cenários 7 e 9) e **nunca inventa nome**; o nome que o próprio cliente escreveu é aceito.

## Modelos com cota (Gemini, plano gratuito)

O plano gratuito limita pedidos por minuto (15) e por dia (500). Uma conversa interrompida por esse limite não diz nada sobre o agente: a avaliação espera alguns segundos entre conversas, refaz a conversa cortada depois de 1 minuto e informa no relatório quantas foram refeitas. Se a cota diária acabar no meio, o relatório avisa que o modelo reserva foi usado (D-59). Uma avaliação completa gasta de 150 a 200 pedidos; por isso roda uma vez por dia.

Resultados e conversas ficam por modelo em `evals/results/<provedor>-<modelo>/` (`report.md`, `transcripts/`, `results.json` e `relatorio.html`, a página com cada conversa em formato de chat, tempo e modelo de cada resposta, gerada por `python -m evals.report_html`).

## Histórico de resultados

| Data | Modelo | Rodadas | Acerto | O que mudou depois |
|---|---|---|---|---|
| 01/12 | qwen2.5:7b (local) | 1 | 10/15 | Disse que vendia cordas; e-mail com acento; comparação e pergunta vaga → regras para o código e lembrete no fim do contexto (D-44) |
| 01/12 | qwen2.5:7b (local) | 1 | 13/15 | Pediu o número do pedido três vezes → código lembra o que o cliente já disse (D-46) |
| 01/12 | qwen2.5:7b (local) | amostra de 6 | 4/6 | Exemplos de diálogo no prompt pioraram: copiou preço, inventou "Júlia", prometeu verificar sem agir → exemplos removidos, código chama a ferramenta e corrige o nome (D-48, D-49, D-51) |
| 01/12 | qwen2.5:7b (local) | 3 | 36/45 | Errou a conta de dias da devolução e respondeu "aberto agora?" de cabeça → conclusão escrita pelo código e dados da loja forçados (D-52) |
| 01/12 | qwen2.5:7b (local) | 3 | **42/45** | Única falha: comparação com mais de 120 palavras |
| 02/12 | Gemini 3.5 Flash Lite | 3 | 36/45 | As 9 falhas vieram do limite por minuto do plano gratuito, não do agente → avaliação refaz conversas cortadas (D-54) |
| 02/12 | Gemini 3.5 Flash Lite | 3 | **44/45** | Única falha: produto esgotado sem a palavra "esgotado" numa rodada. Rodou antes da frase de preço pelo código (D-57); os arquivos dessa rodada foram apagados por engano ao iniciar a seguinte |
| 02/12 | Gemini 3.5 Flash Lite + fila de reserva (D-67) | 3 | **42/45** (44/45 revisada) | Avaliação final: duas falhas eram da checagem do cenário 13 ("encerramos o expediente" sem a palavra "fechado"); uma real, do modelo reserva `gpt-oss-120b` na devolução. Mediana 2,0 s por resposta. Detalhes em `07-avaliacao-final.md` |

**Como o resultado é mostrado:** cada cenário roda 3 vezes; o relatório lista quantas rodadas passaram em cada checagem. Falhas não são escondidas: entram no README como limitação, com o motivo provável.
