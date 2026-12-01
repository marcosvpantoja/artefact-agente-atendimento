# 04 — Arquitetura

> Decisão de fundo: **LangGraph enxuto** (D-38). O framework cuida do ciclo do agente, do estado da conversa e do histórico salvo; toda regra de negócio fica em Python puro, testável sem o framework.

```mermaid
flowchart LR
    cli["Interface de linha de comando<br/>(--hoje, --conversa)"]

    subgraph grafo["Grafo LangGraph — emporio/graph.py"]
        direction TB
        st[("Estado da conversa<br/>mensagens · cliente confirmado ·<br/>tentativas · bloqueio ·<br/>reclamação pendente · data/hora simuladas")]
        ag["Nó agente<br/>chama o modelo com instruções + manual inteiro"]
        tl["Nó ferramentas<br/>executa e atualiza o estado"]
        ag -- pediu ferramenta --> tl
        tl -- resultado --> ag
        ag -- resposta pronta --> fim((fim do turno))
        st -.-> ag
        tl -.-> st
    end

    subgraph regras["Regras de negócio — Python puro, testadas sem framework"]
        direction TB
        store["emporio/store.py<br/>catálogo, preços, promoções, PIX,<br/>parcelamento, pedidos, identidade"]
        ret["emporio/returns.py<br/>prazos 7 / 30 / 90 dias"]
        hrs["emporio/store_info.py<br/>endereço, contato, aberto agora"]
        cmp["emporio/complaints.py<br/>registro de reclamações"]
    end

    llm["Modelo local<br/>Ollama · qwen2.5:7b"]
    dados[("data/<br/>CSVs + manual em texto")]
    hist[("Histórico salvo<br/>SQLite do LangGraph")]
    reg[("Registro de reclamações<br/>arquivo local")]

    cli --> grafo
    ag <--> llm
    tl --> store & ret & hrs & cmp
    store & ret & hrs --> dados
    cmp --> reg
    grafo <--> hist
```

**Divisão de responsabilidades:**

| Peça | Faz | Não faz |
|---|---|---|
| Modelo de IA | entende a mensagem, escolhe a ferramenta, redige a resposta no tom do Téo | calcular preço ou prazo, decidir identidade, contar tentativas |
| Grafo LangGraph | ciclo agente ↔ ferramentas, guarda o estado e o histórico | regra de negócio |
| Regras de negócio | todas as contas e checagens, a partir dos dados e da data simulada | depender do framework ou do modelo |

**Por que assim:** os fluxos criaram estado que precisa sobreviver entre mensagens (D-25, D-26, D-36) e o enunciado sugere persistir o histórico; o LangGraph entrega os dois prontos. Manter as regras fora dele deixa o framework fino e substituível, e os testes das regras rodam sem modelo nem framework.

> Nomes de arquivos novos (`graph.py`, `returns.py`, `store_info.py`, `complaints.py`) são a proposta para a etapa de correção do código.
