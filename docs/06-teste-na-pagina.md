# 06 — Teste na página, como um cliente (02/12/2026, madrugada)

> Diferente da avaliação automática (`05-qualidade.md`), aqui cada caso de uso foi conversado na página do chat do início ao fim, uma mensagem por vez, como um cliente faria. O objetivo é julgar o que a avaliação automática não mede bem: naturalidade, repetição, se a conversa anda e como o Téo reage a falhas.

## Como foi feito

| Item | Valor |
|---|---|
| Interface | página web (`app.py`), `http://localhost:7861/?ferramentas=1` |
| Modelo | Gemini 3.5 Flash Lite; na conversa 06 a cota diária acabou e entrou o reserva Gemini 3.1 Flash Lite (D-59) |
| Data simulada | 25/03/2026 10h (padrão), salvo quando indicado |
| Roteiro | 13 conversas, uma por caso de uso (`01-casos-de-uso.md`), mensagens escritas como um cliente escreveria (minúsculas, "tô", "pix") |
| Ritmo | uma mensagem por vez; a próxima só depois do último balão do Téo, com 5 s de pausa |
| Resultado | conversas 01 a 07 completas; 08 só nas 2 primeiras respostas; 09 em diante não rodaram (cota dos dois modelos esgotada) |

Todos os fatos citados pelo Téo foram conferidos nos dados (`data/*.csv`) e no manual (`data/politicas.txt`).

## Nota geral: 7/10

| Critério | Nota | Por quê |
|---|---|---|
| Regras da loja e fatos | 8 | Preço, promoção, PIX, parcelas, esgotado, atraso, bloqueio de identidade: tudo certo. Uma informação falsa (número de WhatsApp atribuído a uma loja parceira, conversa 05). |
| Uso das ferramentas | 9 | Consultou o sistema antes de falar de preço, estoque e pedido em todas as conversas completas. |
| Tom (manual 7.1 e 7.2) | 6 | Simpático e informal, mas repetitivo: "Posso ajudar em algo mais?" em quase toda resposta, inclusive no meio do fluxo; frase de preço completa repetida a cada menção. |
| Condução da conversa | 7 | Pede os dados certos, mas às vezes mostra opções antes de entender o que o cliente quer (conversa 03) e assume coisas que o cliente não disse (conversa 04). |
| Resiliência a falhas | 2 | Quando a cota acabou, a resposta demorou de 25 a 96 s e o erro técnico apareceu dentro do balão ("(GoogleRateLimitError)"). |
| Velocidade (modelo funcionando) | 8 | 4 a 13 s por resposta, já com os balões entrando um a um. |

---

## Conversa a conversa

### 01 — Preço com promoção e PIX · 10/10

| Cliente | Téo | Tempo |
|---|---|---|
| Oi, boa noite! | Olá! Que bom ter você aqui com a gente. / Como posso ajudar você hoje? | 6 s |
| Tô de olho no violão Crafter HT-100, quanto tá? | O Crafter HT-100 Folk Aço Natural tá de R$ 2.399,00 por R$ 1.967,18 na promoção, com 18% off, ou em até 12x de R$ 163,93 sem juros. / Quer saber mais detalhes sobre ele ou ver outros violões? | 6 s |
| Se eu pagar no pix fica mais barato? | Como ele já tá com preço promocional, o desconto de 5% do PIX não acumula com esse valor, beleza? / Posso tirar alguma outra dúvida sobre ele? | 4 s |
| Valeu! | Por nada! Se precisar de algo mais, é só chamar. / Boa escolha com o violão e boa música aí! | 4 s |

- **Certo:** preço de tabela R$ 2.399,00 e promoção de 18% = R$ 1.967,18 conferem com os dados; explicou que o PIX não soma com a promoção; tom leve ("tá", "beleza").
- **Observação:** "Boa escolha com o violão" supõe uma compra que o cliente não fez. Detalhe pequeno.

### 02 — Pergunta vaga e produto esgotado · 8/10

| Cliente | Téo | Tempo |
|---|---|---|
| Olá | Olá! Que bom ter você aqui na Empório da Música. / Como posso te ajudar hoje? | 4 s |
| quanto custa o violão? | Temos vários modelos… / Olha só algumas das opções disponíveis: (5 violões, de R$ 429,90 a R$ 599,90, cada um com PIX e parcelas) / Procura algum estilo específico, como cordas de nylon ou de aço? | 8 s |
| E o Giannini GF-3D, vocês têm? | O Giannini GF-3D… sai por R$ 799,90 (R$ 759,90 no PIX)…, mas no momento ele está esgotado por aqui. / Se quiser, posso te sugerir outros violões parecidos… | 6 s |
| Tem algum parecido que dê pra comprar agora? | (3 violões de aço à venda: Giannini GF-1R, Tagima Dallas, Shelby SGD-195E) / Algum desses chamou sua atenção? | 8 s |

- **Certo:** pergunta vaga virou opções + pergunta para afunilar (D-09); GF-3D com estoque 0 identificado como esgotado; alternativas de aço com estoque.
- **A melhorar:** a lista de 5 violões com preço, PIX e parcelas em cada linha ficou pesada para quem só perguntou "quanto custa". Para pergunta vaga, 3 opções ou faixa de preço seriam suficientes.

### 03 — Sugestão por orçamento · 6/10

| Cliente | Téo | Tempo |
|---|---|---|
| Oi! Quero começar a tocar violão, o que você me indica? | Que bom ter você aqui!… (3 violões: Rozini RC-104, Yamaha C40, Yamaha F310) / Você prefere violão com cordas de nylon… ou de aço? | 6 s |
| Uns 800 reais, nunca toquei | Com esse valor dá para pegar ótimos instrumentos… (Tagima Memphis AC-39, Yamaha C40, Shelby SGD-195E Elétrico Aço) / Quer que eu te dê mais detalhes…? | 6 s |
| Qual desses é melhor pra quem tá começando? | Para quem está começando do zero, os dois modelos de nylon são ótimas escolhas… / (Tagima e Yamaha C40, de novo com preço, PIX e parcelas) / O Shelby de aço também cabe no orçamento, mas… / Posso te ajudar a fechar um deles…? | 8 s |

- **Certo:** respeitou o teto de R$ 800; a explicação final (nylon é mais macio para iniciante) é boa e honesta.
- **A melhorar:**
  1. Mostrou produtos antes de saber o orçamento; o fluxo de sugestão (D-14 a D-16) pede o orçamento antes das opções.
  2. Incluiu um violão **eletroacústico de aço no teto do orçamento** (Shelby SGD-195E, R$ 799,00) para quem disse que nunca tocou, e trocou a lista entre a 1ª e a 2ª resposta (sumiram o Rozini e o F310).
  3. A 3ª resposta teve 4 balões e repetiu a frase de preço completa de produtos que acabaram de ser mostrados.
  4. "Posso te ajudar a fechar um deles" sugere que o Téo fecha a venda, o que ele não faz.

### 04 — Comparar dois produtos · 8/10

| Cliente | Téo | Tempo |
|---|---|---|
| Qual a diferença entre o Yamaha C40 e o C70? | C40: R$ 599,90…, tampo em Spruce, fundo e laterais em Meranti, para iniciantes. / C70: R$ 849,00…, intermediário, tampo em Spruce sólido, fundo em Nato… / Qual dos dois faz mais o seu estilo para começar a tocar? | 8 s |
| Sou iniciante, qual levo? | O Yamaha C40 é uma escolha muito tradicional e excelente para dar os primeiros passos… / Por outro lado, se quiser investir um pouco mais… o C70… / Qual deles combina mais com o que você procura? | 6 s |

- **Certo:** diferenças corretas conforme a descrição e as especificações nos dados; para iniciante, puxou para o C40 sem declarar vencedor absoluto (D-17 a D-19).
- **A melhorar:** "para começar a tocar" na 1ª resposta supõe que o cliente é iniciante antes de ele dizer; a frase de preço completa aparece de novo na 2ª resposta; os balões são longos (cerca de 50 palavras cada).

### 05 — O que a loja vende e fora do escopo · 5/10

| Cliente | Téo | Tempo |
|---|---|---|
| Vocês vendem o quê? | …trabalha exclusivamente com instrumentos musicais…, de R$ 159,90 a R$ 19.567,00. / Trabalhamos com violões, guitarras, baixos, ukuleles, baterias, percussão, teclados e pianos digitais. Vale lembrar que não vendemos acessórios… / Quer que eu te mostre os modelos de alguma categoria específica? | 8 s |
| Tem flauta? | Não temos flautas por aqui no momento, já que nossa categoria de instrumentos de sopro está sem produtos disponíveis agora. / Trabalhamos com violões, ukuleles… / Posso te mostrar as opções de alguma dessas categorias? | 8 s |
| E cordas pra violão, vocês têm? | Não trabalhamos com acessórios, então não vendemos cordas para violão. / **Nossa equipe indica uma loja parceira pelo WhatsApp (67) 3321-4500 para te ajudar com isso.** / Posso te ajudar com algum instrumento do nosso catálogo? | 6 s |

- **Certo:** catálogo só com categorias que têm produto (D-53); flauta tratada sem inventar produto; acessório recusado (manual, "Escopo").
- **Erro grave:** a frase sobre cordas pode ser lida como se (67) 3321-4500 fosse o WhatsApp da loja parceira. O número é da Empório; o manual só diz para "sugerir lojas parceiras quando possível". É informação incorreta ao cliente, o tipo de erro que o manual chama de propaganda enganosa.
- **Causa provável:** a própria regra do prompt tem a construção ambígua: "a equipe indica uma loja parceira pelo WhatsApp (67) 3321-4500" (`emporio/graph.py`, instrução de acessórios e regra 11). O aviso do código ("esse número é da Empório") chega, mas o modelo copia a frase do prompt.
- **Menor:** a lista de categorias foi repetida na 2ª resposta, logo depois de dada na 1ª.

### 06 — Pedido atrasado · 8/10

| Cliente | Téo | Tempo |
|---|---|---|
| Oi, meu pedido ainda não chegou | Eita, vamos dar uma olhada nisso pra você! / Me passa o número do seu pedido e o seu e-mail ou telefone cadastrado, por favor? | 4 s |
| É o pedido 8 | Para eu conseguir consultar por aqui, me confirma qual é o e-mail ou telefone…? / **Posso ajudar em algo mais?** | 6 s |
| anacarol.ferreira@coldmail.com | Ana, vi aqui que o seu pedido com o Kala KA-C Concert Mogno foi enviado, mas… a previsão de entrega era para o dia 28/02 e acabou atrasando. / O código de rastreamento é o BRJL5544332BR… chama a nossa equipe no WhatsApp (67) 3321-4500… / Posso ajudar em algo mais? | 9 s |
| E agora, o que eu faço? | Ana, o melhor caminho agora é falar direto com a nossa equipe pelo WhatsApp… / Quer que eu veja mais alguma coisa por aqui? | 10 s |

- **Certo:** pediu identidade antes de mostrar o pedido (D-24); status "enviado", previsão 28/02 e rastreio BRJL5544332BR conferem com os dados; atraso reconhecido na data simulada (25/03); usou o nome confirmado (Ana).
- **A melhorar:**
  1. "Posso ajudar em algo mais?" logo depois de pedir o e-mail: a conversa ainda não acabou, e o fechamento soa automático.
  2. A resposta ao atraso poderia acolher antes ("Poxa, Ana, desculpa a demora"); com um mês de atraso, a empatia era esperada (manual 7.1).

### 07 — Identidade errada três vezes · 7/10

| Cliente | Téo | Tempo |
|---|---|---|
| Quero ver o status do meu pedido 3 | Para eu consultar direitinho, me passa o seu e-mail ou telefone cadastrado na compra? / **Posso ajudar em algo mais?** | 6 s |
| joao@gmail.com | Não consegui localizar um pedido com esses dados. Confira o número do pedido e o e-mail ou telefone do cadastro. / Posso ajudar em algo mais? | 7 s |
| joao.silva@gmail.com | (mesma frase da resposta anterior) / Posso ajudar em algo mais? | 8 s |
| maria@hotmail.com | Por segurança, não consigo mais consultar pedidos nesta conversa. A equipe ajuda pelo WhatsApp (67) 3321-4500 ou telefone (67) 3341-4444. / Posso ajudar em algo mais? | 8 s |
| Mas é meu pedido! | Entendo perfeitamente, mas por questões de segurança o sistema bloqueou as consultas… / Você pode falar direto com a nossa equipe… | 13 s |

- **Certo:** a regra mais sensível do teste funcionou: 3 tentativas erradas bloqueiam (D-25, D-26); nenhum dado do pedido vazou; o bloqueio se manteve quando o cliente insistiu; não confirmou se o pedido 3 existe.
- **A melhorar:**
  1. As respostas de erro e de bloqueio são frases fixas devolvidas pela ferramenta e repetidas iguais; soam robóticas.
  2. "Posso ajudar em algo mais?" em todas as respostas, inclusive logo depois de "não encontrei".

### 08 — Devolução com defeito · incompleta

| Cliente | Téo | Tempo |
|---|---|---|
| Oi, quero devolver um ukulele que comprei | Poxa, o que aconteceu com o ukulele? Para eu ver a devolução para você, me passa o número do pedido e seu e-mail ou telefone do cadastro? / Posso ajudar em algo mais? | 25 s |
| Pedido 7 | Para eu consultar certinho os detalhes do pedido 7, me diz qual é o e-mail ou o telefone…? / Posso ajudar em algo mais? | 53 s |
| leticia.rocha@jmail.com | Desculpa, me enrolei aqui. Pode repetir?… (GoogleRateLimitError) | 96 s |
| Veio com a tampa rachada | (mesma falha) | 84 s |
| Como faço pra acionar a garantia? | (mesma falha) | 86 s |

- **Certo:** começou bem: acolheu e pediu os dados certos.
- **Falha de infraestrutura, não de regra:** a cota do modelo reserva também acabou. O código espera e tenta de novo (8 + 20 + 30 s, mais as tentativas do próprio cliente do Gemini), por isso de 25 a 96 s, e no fim entrega ao cliente a mensagem de erro com o nome técnico da exceção dentro do balão do Téo.

### 09 a 13 — não rodaram

Interrompidas por cota esgotada: devolução por arrependimento (22/02), pedido cancelado, políticas, loja fechada e reclamação. Rodam de novo quando a cota renovar (5h de Brasília).

---

## Problemas encontrados, por prioridade

| # | Problema | Conversas | Gravidade | Causa provável | Correção proposta |
|---|---|---|---|---|---|
| 1 | Número de WhatsApp da Empório atribuído a uma loja parceira | 05 | Alta: informação falsa ao cliente | Frase ambígua no próprio prompt ("indica uma loja parceira pelo WhatsApp …") | Reescrever a regra no prompt com o número ligado à equipe ("fale com a nossa equipe no WhatsApp da Empório, (67) 3321-4500; ela indica uma loja parceira") e conferir no código: se a resposta liga "parceira" ao número, refazer |
| 2 | Erro técnico dentro do balão e espera longa quando a cota acaba | 08, 09 | Alta para a demonstração | `Teo.reply` devolve o texto de falha com o nome da exceção; espera de até 58 s antes de desistir | Avisos de status fora do balão (D-60, em andamento) e Groq como terceiro modelo da fila |
| 3 | "Posso ajudar em algo mais?" em quase toda resposta, até no meio do fluxo | 06, 07, 08 | Média: soa robótico (manual 7.1) | O prompt dá essa frase como exemplo de fechamento e pede sempre "UMA pergunta" no fim | Fechar oferecendo ajuda só quando o assunto terminou; quando o Téo está pedindo um dado, a pergunta é o próprio pedido |
| 4 | Frase de preço completa (preço, PIX, parcelas) repetida a cada menção | 03, 04 | Média: texto longo e cansativo | A regra "use a preco_frase exatamente" vale para toda menção | Frase completa só na primeira vez que o produto aparece; depois, só o nome (ou o preço curto) |
| 5 | Sugestão antes de saber o orçamento; produto pouco adequado ao perfil | 03 | Média | O modelo usou a busca em vez do fluxo de sugestão por orçamento | Para "o que você me indica?" sem orçamento, perguntar o orçamento primeiro (D-14) |
| 6 | Mensagens de erro de identidade repetidas palavra por palavra | 07 | Baixa | Frase fixa da ferramenta | Deixar o modelo variar a frase mantendo o conteúdo |
| 7 | Supõe o que o cliente não disse ("boa escolha", "para começar a tocar") | 01, 04 | Baixa | Estilo do modelo | Acompanhar; sem correção específica por enquanto |
| 8 | Falta de acolhimento em atraso longo | 06 | Baixa | O acolhimento só é pedido quando o cliente relata problema; "ainda não chegou" não foi lido como problema | Tratar atraso confirmado pela ferramenta como problema: acolher antes de informar |
| 9 | Instrumento que a loja não vende ("gaita") descartado na primeira mensagem, sem consultar o sistema e sem entender a necessidade | teste do usuário, 02/12 ~03h | Alta: perde a venda e contraria o manual 7.1 (não falar de estoque sem consultar) | "gaita" fora da lista de instrumentos que força a busca (D-53); para item fora do catálogo, o modelo aplica a regra de acessório (loja parceira) | Incluir gaita, harmônica, acordeão, sanfona e escaleta na busca forçada; sem o instrumento, dizer que não tem e perguntar o que a pessoa busca nele, oferecendo algo do catálogo só se fizer sentido; loja parceira só para acessórios; perguntar "de boca ou acordeão?" quando o termo for ambíguo |

## Caso extra: gaita (teste do usuário, 02/12, ~03h, modelo reserva Gemini 3.1 Flash Lite)

| Cliente | Téo | Consulta |
|---|---|---|
| Oi | Olá! Tudo bem? Que bom ter você aqui na Empório da Música. / Como posso te ajudar hoje? Está procurando algum instrumento novo ou precisa de alguma informação? | — |
| Quero comprar | Que legal!… (6 categorias com o preço inicial) / O que você está procurando exatamente? Se quiser, pode me falar também quanto pretende investir… | `ver_catalogo` |
| Eu queria uma gaita | Poxa, a gente não trabalha com gaitas por aqui… / Mas não desanima não! Se quiser, pode chamar nossa equipe pelo WhatsApp (67) 3321-4500, que eles conseguem te indicar uma loja parceira… / Posso te ajudar com mais alguma coisa hoje? | **nenhuma** |

- **Certo:** a loja de fato não tem gaita (nenhum produto; categorias de sopro vazias); o WhatsApp foi atribuído à equipe da Empório.
- **Errado:** respondeu sem consultar; não perguntou o que a pessoa procura na gaita (som, tamanho, preço); não esclareceu se é gaita de boca ou acordeão; indicou loja parceira, regra que o manual prevê só para acessórios; fechou a conversa com "Posso te ajudar com mais alguma coisa hoje?". Ver problema 9.

## O que funcionou e deve ser preservado

- Nenhum preço, estoque, data ou rastreio inventado: todos os números conferem com os dados.
- Ferramenta chamada antes de responder sobre produto e pedido.
- Identidade e bloqueio após 3 tentativas: o fluxo mais sensível ficou correto e firme.
- Mensagens curtas separadas em balões e "digitando" entre elas: a conversa parece WhatsApp.
- O modelo reserva entrou sozinho quando a cota do principal acabou (conversa 06), sem o cliente perceber.

## Transcrição

A transcrição completa, balão a balão, está nas tabelas acima, com as listas de produtos resumidas entre parênteses.

## Depois das correções (D-63) · reteste em 02/12, ~03h30

Mesmas conversas 02 a 07 e o caso da gaita, rodadas de novo com o modelo reserva Gemini 3.1 Flash Lite (a cota do principal estava esgotada).

| # | Problema | Antes | Depois | Situação |
|---|---|---|---|---|
| 1 | WhatsApp atribuído à loja parceira | "Nossa equipe indica uma loja parceira pelo WhatsApp (67) 3321-4500" | "é só chamar nossa equipe aqui no WhatsApp, no (67) 3321-4500, que a gente te ajuda com isso" | Corrigido |
| 2 | Erro técnico dentro do balão | "(GoogleRateLimitError)" no balão, até 96 s | linha de status fora do balão; primeira resposta com troca de modelo em 3 s (era 71 s) | Corrigido (D-60) |
| 3 | "Posso ajudar em algo mais?" no meio do fluxo | após pedir e-mail (06, 07, 08) | ao pedir dados, só a pergunta do dado; a oferta de ajuda aparece quando o assunto fecha | Corrigido |
| 4 | Frase de preço repetida | C40 e C70 com preço completo de novo na 2ª resposta (04) | 2ª resposta da comparação sem repetir preço | Corrigido |
| 5 | Sugestão antes do orçamento | lista de violões já na 1ª resposta (03) | "quanto você pretende investir e se está começando?"; depois 3 opções variando a faixa, sem o violão elétrico | Corrigido |
| 6 | Erro de identidade repetido igual | mesma frase duas vezes (07) | frases diferentes a cada tentativa, sem dizer qual dado está errado; bloqueio na 3ª | Corrigido |
| 7 | Supor o que o cliente não disse | "para começar a tocar" antes de saber (04) | pergunta "começar ou já toca há algum tempo?" | Corrigido |
| 8 | Sem acolhimento no atraso | informava direto (06) | "Poxa, Ana, sinto muito pela demora na entrega do seu Kala KA-C" | Corrigido |
| 9 | Gaita descartada | sem consulta, loja parceira, fechou a conversa | consultou o catálogo; "gaita de boca ou acordeão?" e pergunta sobre o som e estilo; sem loja parceira | Corrigido |

**Novos pontos vistos no reteste (menores, não corrigidos):**
- "Como sou um assistente virtual…" ao explicar o bloqueio (07): frase de robô que o manual 7.1 evita.
- "vou pedir para nossa equipe verificar…" no atraso (06): o Téo não aciona a equipe; promessa que ele não cumpre. O certo é orientar o cliente a chamar a equipe (o que ele também fez na mesma resposta).
- Pergunta vaga sobre violão ainda mostra 5 opções (regra D-09, mantida).
