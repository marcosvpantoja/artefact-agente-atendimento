# 04 — Arquitetura

> Decisão de fundo: **LangGraph enxuto** (D-38). O framework cuida do ciclo do agente, do estado da conversa e do histórico salvo; toda regra de negócio fica em Python puro, testável sem o framework. Ao longo das avaliações, cada regra que o modelo quebrava passou para o código (D-44, D-49, D-51, D-52, D-57): o modelo entende e escreve; o código decide, calcula e confere.

```mermaid
flowchart LR
    subgraph ui["Interfaces"]
        direction TB
        web["Página web — app.py (Gradio)<br/>só o chat, mensagens uma a uma<br/>configurações: idioma · consultas · tema · nova conversa<br/>abertura da marca e violão (emporio/static/intro.js)<br/>?data= · ?idioma= · ?ferramentas=1"]
        cli["Linha de comando — python -m emporio<br/>(--hoje, --conversa, --trace)"]
    end

    subgraph grafo["Grafo LangGraph — emporio/graph.py (só a montagem)"]
        direction TB
        st[("Estado da conversa<br/>mensagens · cliente confirmado ·<br/>tentativas · bloqueio ·<br/>reclamação pendente · idioma")]
        rt["Roteamento pelo código — routing.py<br/>pedido inequívoco → chama a ferramenta antes ou<br/>no lugar do modelo · idioma da mensagem"]
        ag["Nó agente — prompt.py<br/>instruções fixas + seções do manual do assunto +<br/>avisos do código no fim do contexto"]
        gd["Travas — guards.py<br/>'registrei' falso · promessa sem ação · vender ou reservar ·<br/>condição errada na devolução · nome inventado"]
        tl["Nó ferramentas — tools.py<br/>executa, atualiza o estado e<br/>entrega frases prontas (preço, prazos)"]
        rt --> ag
        ag --> gd
        gd -- pediu ferramenta --> tl
        rt -- ferramenta direta --> tl
        tl -- resultado --> ag
        gd -- resposta pronta --> sp["Divisão em mensagens<br/>emporio/bubbles.py"]
        st -.-> ag
        tl -.-> st
    end

    subgraph regras["Regras de negócio — Python puro, testadas sem framework"]
        direction TB
        store["emporio/store.py<br/>catálogo, preços, promoções, PIX,<br/>parcelamento, pedidos, catálogo por categoria"]
        idt["emporio/identity.py<br/>identidade, 3 tentativas, bloqueio"]
        ret["emporio/returns.py<br/>prazos 7 / 30 / 90 dias"]
        hrs["emporio/store_info.py<br/>endereço, contato, aberto agora"]
        cmp["emporio/complaints.py<br/>registro de reclamações"]
        clk["emporio/clock.py<br/>data e hora simuladas"]
    end

    subgraph modelos["Modelo de IA — models.py, escolhido no .env (EMPORIO_PROVIDER)"]
        direction TB
        gem["Gemini 3.5 Flash Lite<br/>principal (plano gratuito)"]
        res["Gemini 3.1 Flash Lite<br/>reserva automática quando<br/>a cota do dia acaba"]
        gq["Groq (plano gratuito)<br/>gpt-oss-120b → gpt-oss-20b → qwen3.8-27b<br/>cota por minuto separada em cada um"]
        oll["Ollama · qwen2.5:7b<br/>local, sem internet (opcional)"]
        gem -. cota diária esgotada .-> res
        res -. lento ou sem cota .-> gq
    end

    dados[("data/<br/>CSVs + manual em texto")]
    hist[("Histórico salvo<br/>SQLite na linha de comando ·<br/>memória na página")]
    reg[("Registro de reclamações<br/>var/reclamacoes.jsonl")]
    nuvem["Link público — Google Cloud Run<br/>emporiomusica.web.app redireciona ·<br/>conversas no Cloud Logging (30 dias)"]

    web & cli --> grafo
    nuvem -. hospeda .-> web
    ag <--> modelos
    tl --> store & idt & ret & hrs & cmp
    store & ret & hrs & clk --> dados
    cmp --> reg
    grafo <--> hist
```

## Divisão de responsabilidades

| Peça | Faz | Não faz |
|---|---|---|
| Modelo de IA | entende a mensagem, escolhe a ferramenta, redige a resposta no tom do Téo (manual 7.1 e 7.2), em até 3 mensagens curtas | calcular preço, prazo ou parcela; decidir identidade; contar tentativas; escolher o nome do cliente |
| Grafo LangGraph | ciclo agente ↔ ferramentas, estado e histórico | regra de negócio |
| Roteamento (`routing.py`) | consultar quando o pedido é inequívoco e o modelo não consultou, ou antes dele (D-49, D-52, D-53, D-61); seguir o idioma da mensagem | escrever a resposta |
| Travas (`guards.py`) | impedir "registrei" sem registro, "vou verificar" sem ação, promessa de acionar a equipe, venda ou reserva no chat e condição de arrependimento em defeito; trocar nome inventado pelo confirmado (D-42, D-48, D-51, D-63, D-69) | escrever a resposta no lugar do modelo: pedem que ele reescreva |
| Regras de negócio | todas as contas e checagens, a partir dos dados e da data simulada; frases prontas de preço (D-57) e de prazos de devolução (D-52) | depender do framework ou do modelo |
| Fila de modelos (`models.ask_model`) | uma tentativa por modelo; quem falha fica de lado por um tempo (cota do dia, limite por minuto, lentidão) e o próximo responde; só espera quando todos estão ocupados, com aviso na tela (D-59, D-60, D-67) | esconder do cliente que a resposta veio de um modelo reserva |
| Interfaces | mostrar a conversa; a página mostra uma mensagem por vez com "digitando" (D-55, D-56), avisos de status fora dos balões (D-60), painel de configurações (D-62, D-66) e as animações da marca (D-65) | lógica de atendimento |

## Ferramentas que o modelo pode chamar

| Ferramenta | Para quê | Regra principal |
|---|---|---|
| `buscar_produtos` | busca por palavras ou categoria | sem resultado → "a loja não tem" + catálogo (D-53); tipo de instrumento sem nenhum produto → "não trabalhamos com" (D-69) |
| `ver_catalogo` | o que a loja vende hoje | categorias com produto à venda e instrumentos com que a loja não trabalha (D-53, D-69) |
| `detalhar_produto` | preço, PIX, parcelas e situação de um produto | nome vago → opções para o cliente escolher (D-09) |
| `sugerir_por_orcamento` | opções dentro de um teto | nunca inventa orçamento (D-14 a D-16) |
| `comparar_produtos` | diferenças entre dois produtos | sem vencedor absoluto (D-17 a D-19) |
| `consultar_pedido` | status, rastreio, atraso, cancelamento | identidade antes; 3 erros bloqueiam (D-24 a D-26) |
| `verificar_devolucao` | prazos de troca e garantia | conclusão escrita pelo código (D-27 a D-29, D-52) |
| `dados_da_loja` | endereço, contatos, aberto agora | hora simulada (D-34) |
| `registrar_reclamacao` | registrar com confirmação | só grava depois do "sim" do cliente (D-36, D-41) |

## Por que assim

- **Estado entre mensagens:** os fluxos criaram estado que precisa sobreviver entre mensagens (D-25, D-26, D-36) e o enunciado sugere persistir o histórico; o LangGraph entrega os dois prontos. Manter as regras fora dele deixa o framework fino e substituível.
- **Regra quebrada vira código:** cada avaliação mostrou onde o modelo falhava (inventar produto, errar a conta de dias, trocar preço de PIX, inventar nome). Em vez de reforçar o texto do prompt, a regra passou para o código, onde é testada sem IA.
- **Modelo trocável:** o mesmo grafo roda com o Gemini (rápido, plano gratuito com cota diária) ou com o modelo local (sem internet, mais lento). A troca é uma linha no `.env` (D-43, D-54); a reserva automática protege a demonstração da cota diária (D-59).
- **Velocidade:** instruções e manual formam um prefixo fixo; data, lembretes e avisos do código vão no fim do contexto (D-50). No Gemini, cada resposta leva de 1 a 3 segundos.

> `emporio/policies.py` guarda a busca por palavras no manual, desligada desde a D-31 (o manual inteiro cabe no contexto). Fica como alternativa se o manual crescer.
