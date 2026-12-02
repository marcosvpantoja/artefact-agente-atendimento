# 01 — Casos de uso

> Status: **em uso** desde 01/12/2026 (base dos fluxos, da sequência e da avaliação). Decisões que sustentam este diagrama: ver `decisoes.md` (D-01 a D-08; "Registrar reclamação" veio da D-36 e "Ver o que a loja vende" da D-53).

Quem usa o agente e o que consegue fazer com ele. O cliente fala direto com o agente (como no WhatsApp da loja); a equipe só recebe o que o agente não resolve.

```mermaid
flowchart LR
    cliente([Cliente])
    equipe([Equipe da loja])

    subgraph agente["Agente de atendimento — Téo"]
        direction TB
        subgraph cat["Catálogo"]
            uc1(Consultar preço, estoque e promoção)
            uc2(Sugerir produtos por orçamento)
            uc8(Comparar dois produtos)
            uc11(Ver o que a loja vende)
        end
        subgraph ped["Pedidos"]
            uc3(Consultar status e rastreio do pedido)
            uc4(Verificar se pode devolver)
            ucv(Confirmar identidade do cliente)
        end
        subgraph pol["Políticas da loja"]
            uc5(Tirar dúvida sobre pagamento, frete, troca e garantia)
            uc9(Informar dados da loja: endereço e horário)
        end
        subgraph apoio["Apoio"]
            uc6(Orientar contato com a equipe)
            uc10(Registrar reclamação)
            uc7(Recusar educadamente assunto fora do escopo)
        end
    end

    cliente --- uc1
    cliente --- uc2
    cliente --- uc8
    cliente --- uc11
    cliente --- uc3
    cliente --- uc4
    cliente --- uc5
    cliente --- uc9
    cliente --- uc7
    cliente --- uc10
    uc6 --- equipe
    uc10 --- equipe

    uc3 -. inclui .-> ucv
    uc4 -. inclui .-> ucv
    uc4 -. inclui .-> uc5
    uc2 -. estende .-> uc1
    uc8 -. estende .-> uc1
    uc6 -. estende .-> uc4
    uc6 -. estende .-> uc5
```

**Como ler:** linha contínua = o ator participa do caso de uso. Linha pontilhada "inclui" = um caso de uso sempre usa o outro (devolver exige confirmar a identidade e consultar a regra). "Estende" = um caso de uso opcional que pode acontecer no meio de outro (orientar contato com a equipe quando o agente não resolve).

> Nota de formato: o Mermaid não tem diagrama de casos de uso nativo; usamos o desenho de fluxo com caixas arredondadas como casos de uso e "estádios" como atores.

**Limites assumidos:** o agente não registra devoluções (só verifica prazo e orienta); registra apenas reclamações, num arquivo local que faz o papel do sistema da loja (D-36) e não cota frete por CEP (os dados só trazem as regras de frete).
