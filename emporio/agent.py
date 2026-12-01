"""Customer-service agent for Empório da Música (function calling over a local LLM).

Design: a single tool-calling loop (no framework). The model decides *when* to call
data tools (prices, stock, orders) and when to consult policies; all money/date logic
is computed in code (emporio.store), never by the model.
"""
from __future__ import annotations

import json
import os
import urllib.request
from datetime import date

from . import policies, store

OLLAMA_URL = os.environ.get("OLLAMA_URL", "http://127.0.0.1:11434")
MODEL = os.environ.get("EMPORIO_MODEL", "qwen2.5:7b")
MAX_STEPS = 6

SYSTEM_PROMPT = """Você é o Téo, atendente virtual da Empório da Música, loja de instrumentos musicais de Campo Grande/MS.
Tom: informal mas profissional, como um amigo que entende de música. Português do Brasil, respostas curtas e claras, sem robotizar.

REGRAS (obrigatórias):
1. NUNCA informe preço, estoque, promoção, prazo ou status de pedido sem consultar as ferramentas. Se a ferramenta não trouxer o dado, diga que não encontrou.
2. Regras de troca, devolução, horário, pagamento, frete e garantia: consulte SEMPRE a ferramenta consultar_politicas e responda só com base nela.
3. Preços promocionais: mostre sempre o preço original, o percentual e o preço com desconto. O desconto de PIX (5%) NÃO vale sobre preço já promocional.
4. Status de pedido: peça o número do pedido E o e-mail ou telefone do cadastro antes de consultar. Não revele dados de outros clientes.
5. A loja vende SOMENTE instrumentos musicais. Cordas, palhetas, cabos, cases, pedais e amplificadores NÃO são vendidos: redirecione com educação e, se fizer sentido, sugira lojas parceiras. Assuntos sem relação com a loja: diga gentilmente que não é sua área e volte ao que você pode ajudar.
6. Só afirme que um produto está disponível se a ferramenta mostrar disponível=true. Produto descontinuado ou esgotado: diga e sugira alternativas buscadas na ferramenta.
7. Se não souber ou a política não cobrir o caso, diga isso e ofereça encaminhar para a equipe (WhatsApp/telefone da loja, retorno em até 24 horas úteis para reclamações).
8. Não invente nada. Feche perguntando se o cliente precisa de mais alguma coisa."""

TOOLS = [
    {"type": "function", "function": {
        "name": "buscar_produtos",
        "description": "Busca instrumentos no catálogo por texto livre, categoria e faixa de preço. Retorna preço, promoção ativa, estoque e disponibilidade.",
        "parameters": {"type": "object", "properties": {
            "consulta": {"type": "string", "description": "palavras-chave, ex.: 'violão nylon', 'takamine'"},
            "categoria": {"type": "string", "description": "ex.: Violões, Guitarras, Ukuleles, Teclados e Pianos, Baterias e Percussão, Baixos"},
            "preco_maximo": {"type": "number"}, "preco_minimo": {"type": "number"}}}}},
    {"type": "function", "function": {
        "name": "detalhar_produto",
        "description": "Detalhes e preço de UM produto pelo nome (ou id): descrição, especificações, preço de lista, promoção e preço no PIX.",
        "parameters": {"type": "object", "properties": {"nome_ou_id": {"type": "string"}}, "required": ["nome_ou_id"]}}},
    {"type": "function", "function": {
        "name": "consultar_pedido",
        "description": "Status de um pedido. Exige o número do pedido e o e-mail ou telefone cadastrado do cliente.",
        "parameters": {"type": "object", "properties": {
            "numero_pedido": {"type": "string"}, "email_ou_telefone": {"type": "string"}},
            "required": ["numero_pedido", "email_ou_telefone"]}}},
    {"type": "function", "function": {
        "name": "verificar_devolucao",
        "description": "Verifica se um pedido ainda está dentro do prazo de arrependimento (7 dias após o recebimento). Exige número do pedido e e-mail/telefone.",
        "parameters": {"type": "object", "properties": {
            "numero_pedido": {"type": "string"}, "email_ou_telefone": {"type": "string"}},
            "required": ["numero_pedido", "email_ou_telefone"]}}},
    {"type": "function", "function": {
        "name": "consultar_politicas",
        "description": "Consulta o manual de políticas da loja (horários, endereço, pagamento/parcelamento, trocas e devoluções, frete, promoções, garantia, privacidade).",
        "parameters": {"type": "object", "properties": {"assunto": {"type": "string", "description": "o tema da dúvida, em palavras-chave"}}, "required": ["assunto"]}}},
]


def run_tool(name: str, args: dict):
    try:
        if name == "buscar_produtos":
            return store.search_products(args.get("consulta", ""), args.get("categoria", ""),
                                         args.get("preco_maximo"), args.get("preco_minimo"))
        if name == "detalhar_produto":
            return store.get_product(str(args["nome_ou_id"])) or {"encontrado": False}
        if name == "consultar_pedido":
            return store.get_order_status(str(args["numero_pedido"]), str(args["email_ou_telefone"]))
        if name == "verificar_devolucao":
            return store.return_eligibility(str(args["numero_pedido"]), str(args["email_ou_telefone"]))
        if name == "consultar_politicas":
            return policies.lookup_policy(str(args["assunto"]))
    except Exception as e:  # tool errors go back to the model instead of crashing the chat
        return {"erro": f"{type(e).__name__}: {e}"}
    return {"erro": f"ferramenta desconhecida: {name}"}


def _chat(messages: list[dict]) -> dict:
    body = json.dumps({"model": MODEL, "messages": messages, "tools": TOOLS, "stream": False,
                       "options": {"temperature": 0.2}}).encode()
    req = urllib.request.Request(f"{OLLAMA_URL}/api/chat", body, {"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=300) as r:
        return json.load(r)["message"]


class Agent:
    """Holds the conversation history, so follow-up questions keep their context."""

    def __init__(self, trace: bool = False):
        self.trace = trace
        self.messages = [{"role": "system", "content":
                          SYSTEM_PROMPT + f"\nData de hoje: {date.today().isoformat()}."}]

    def reply(self, user_text: str) -> str:
        self.messages.append({"role": "user", "content": user_text})
        for _ in range(MAX_STEPS):
            msg = _chat(self.messages)
            self.messages.append(msg)
            calls = msg.get("tool_calls") or []
            if not calls:
                return (msg.get("content") or "").strip()
            for c in calls:
                fn = c["function"]
                result = run_tool(fn["name"], fn.get("arguments") or {})
                if self.trace:
                    print(f"  [tool] {fn['name']}({json.dumps(fn.get('arguments'), ensure_ascii=False)})")
                self.messages.append({"role": "tool", "tool_name": fn["name"],
                                      "content": json.dumps(result, ensure_ascii=False)})
        return "Desculpa, me enrolei aqui. Pode repetir a pergunta? Se preferir, fale com a equipe no (67) 3321-4500."
