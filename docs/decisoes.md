# Registro de decisões

Cada decisão: **antes → depois → por quê**, com a fonte. Decisões revistas ganham nota "revisto em", sem apagar a anterior.

| ID | Data | Decisão | Alternativas descartadas | Por quê | Fonte |
|----|------|---------|--------------------------|---------|-------|
| D-01 | 01/12/2026 | O **cliente final conversa direto** com o agente | Atendente humano usa o agente como copiloto; modelo híbrido (humano aprova o que envolve dinheiro) | Os exemplos de conversa do enunciado são falas de cliente, e o manual de políticas prevê "assistente virtual" no WhatsApp; híbrido dobraria o escopo para um prazo de 1 dia | Enunciado do desafio; manual de políticas, seção 7 |
| D-02 | 01/12/2026 | Casos de uso do escopo: **catálogo, status de pedido, políticas da loja e encaminhar à equipe** (recusar fora de escopo sempre incluso) | — (todos os quatro foram aceitos) | Cobrem os exemplos do enunciado e incluem pelo menos um caso não trivial (regra de devolução aplicada a um pedido real) | Escolha do usuário |
| D-03 | 01/12/2026 | Diagramas em **Mermaid dentro de arquivos Markdown** | PlantUML em imagem; FigJam no Figma | O GitHub desenha Mermaid sozinho, o histórico de commits mostra a evolução, e o avaliador abre direto no repositório | Escolha do usuário |
| D-04 | 01/12/2026 | Modelo de linguagem **local via Ollama**, sem chave da Anthropic | API da Anthropic | Decisão do usuário; qwen2.5:7b já está instalado | Escolha do usuário |
| D-05 | 01/12/2026 | "Pedir devolução ou troca" passa a se chamar **"Verificar se pode devolver"** | Manter o nome original | O agente não tem sistema para registrar devolução; só confirma o prazo e orienta. O nome antigo prometia mais do que o agente entrega | Escolha do usuário, após crítica da IA |
| D-06 | 01/12/2026 | "Encaminhar à equipe" passa a se chamar **"Orientar contato com a equipe"** | Manter o nome original | Não há sistema de chamados; o agente passa telefone, WhatsApp e prazo de retorno | Escolha do usuário, após crítica da IA |
| D-07 | 01/12/2026 | Acrescentado o caso de uso **"Comparar dois produtos"** | Não acrescentar (escopo menor) | Aumenta o valor da experiência usando só dados que já temos; custo é escopo extra num prazo de 1 dia | Escolha do usuário |
| D-08 | 01/12/2026 | **"Informar dados da loja (endereço e horário)"** separado de "políticas" | Manter junto com políticas | No teste com o protótipo, o agente respondeu o horário e esqueceu o endereço; um caso próprio facilita testar | Teste do protótipo; escolha do usuário |
