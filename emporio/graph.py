"""Téo, the customer-service agent, as a lean LangGraph graph (decision D-38).

LangGraph owns only three things: the agent <-> tools loop, the conversation state
(identity gate, pending complaint) and the saved history (SQLite checkpointer).
Every business rule lives in plain Python modules (store, identity, returns,
store_info, complaints) and is tested without the model or the framework.

    START -> agent --(tool calls?)--> tools -> agent ... -> END
"""
from __future__ import annotations

import json
import os
import re
import time
import uuid
from functools import lru_cache
from typing import Annotated, Any, TypedDict

from langchain_core.messages import AIMessage, AnyMessage, HumanMessage, SystemMessage, ToolMessage
from langchain_ollama import ChatOllama
from langgraph.graph import END, START, StateGraph
from langgraph.graph.message import add_messages

from . import clock, complaints, env, returns, store, store_info
from .bubbles import split_messages
from .identity import Gate

env.load()  # .env with EMPORIO_PROVIDER / API keys, if present (git-ignored)

# Provider switch (D-43). Default: local Ollama, the setup that was evaluated.
# "openrouter" serves the SAME open model (Qwen2.5 7B Instruct) for the public demo link.
PROVIDER = os.environ.get("EMPORIO_PROVIDER", "ollama").lower()
OLLAMA_URL = os.environ.get("OLLAMA_URL", "http://127.0.0.1:11434")
OPENROUTER_URL = "https://openrouter.ai/api/v1"
DEFAULT_MODELS = {"ollama": "qwen2.5:7b", "openrouter": "qwen/qwen-2.5-7b-instruct", "gemini": "gemini-3.5-flash-lite",
                  "groq": "openai/gpt-oss-120b"}
API_KEYS = {"openrouter": "OPENROUTER_API_KEY", "gemini": "GEMINI_API_KEY", "groq": "GROQ_API_KEY"}
BASE_URLS = {"openrouter": OPENROUTER_URL, "groq": "https://api.groq.com/openai/v1"}
MODEL = os.environ.get("EMPORIO_MODEL", DEFAULT_MODELS.get(PROVIDER, "qwen2.5:7b"))
# D-59/D-60: a chain of free models. When one runs out of quota, Téo moves to the next instead of
# failing the customer: main model -> reserve of the same provider -> Groq (only if GROQ_API_KEY is set).
FALLBACK_MODEL = os.environ.get("EMPORIO_FALLBACK_MODEL", {"gemini": "gemini-3.1-flash-lite"}.get(PROVIDER, ""))
GROQ_MODEL = os.environ.get("EMPORIO_GROQ_MODEL", DEFAULT_MODELS["groq"])
# D-67: on Groq's free tier each model has its own tokens-per-minute limit (8,000) and one Téo reply
# uses ~4,000 tokens per call. Instead of waiting up to a minute, a busy model hands over to the next.
GROQ_MODELS = [GROQ_MODEL] + [m for m in os.environ.get(
    "EMPORIO_GROQ_MODELS", "openai/gpt-oss-20b,qwen/qwen3.8-27b").split(",") if m and m != GROQ_MODEL]
# D-61: Gemini 3 "thinks" before answering, at its highest level by default. Téo's hard rules live
# in code, so a low level is enough and answers come back faster. Empty value = model default.
THINKING = os.environ.get("EMPORIO_THINKING", "low")
# D-61: only the manual sections the conversation needs (always sections 1 and 7). "1" = whole manual (D-31).
FULL_MANUAL = os.environ.get("EMPORIO_FULL_MANUAL", "") == "1"
CHAIN = [(PROVIDER, MODEL)]
if FALLBACK_MODEL:
    CHAIN.append((PROVIDER, FALLBACK_MODEL))
if os.environ.get("GROQ_API_KEY") and PROVIDER != "groq":
    CHAIN.extend(("groq", m) for m in GROQ_MODELS)
elif PROVIDER == "groq":
    CHAIN.extend(("groq", m) for m in GROQ_MODELS[1:])
ACTIVE = {"step": 0}  # position in CHAIN; process-wide, because quotas are per API key
# D-67: models set aside for a while: {model: (until_epoch, reason)}. reason: "daily" (quota gone
# today), "busy" (per-minute limit, until the provider says), "slow" (timeout or server error, 5 min).
PAUSED: dict[str, tuple[float, str]] = {}
USED: list[str] = []  # models that answered during the current reply (evaluation report)
SLOW_PAUSE = 300

# Status lines for the interface (D-60): problems are shown outside the chat bubbles.
# kind: "wait" (calls-per-minute limit, waiting), "warn" (moved to a reserve model),
# "error" (no model could answer). Filled during a reply, read by Teo.reply.
NOTICES: list[dict] = []


def notice(kind: str, code: str, **info) -> None:
    if not any(n["code"] == code and n.get("model") == info.get("model") for n in NOTICES):
        NOTICES.append({"kind": kind, "code": code, **info})


def active_model() -> str:
    return CHAIN[ACTIVE["step"]][1]


def active_provider() -> str:
    return CHAIN[ACTIVE["step"]][0]
NUM_CTX = 16384  # the full manual (~4.5k tokens) + history must fit; Ollama's default would truncate it

WEEKDAYS = ["segunda-feira", "terça-feira", "quarta-feira", "quinta-feira", "sexta-feira", "sábado", "domingo"]


class State(TypedDict, total=False):
    messages: Annotated[list[AnyMessage], add_messages]
    gate: dict  # identity.Gate as a plain dict
    pending_complaint: dict | None  # summary waiting for the customer's "yes" (D-36)
    turn: int  # number of customer messages so far
    language: str  # reply language chosen in the web page (default: Brazilian Portuguese)


# ------------------------------------------------------------------ prompt

@lru_cache(maxsize=1)
def manual_text() -> str:
    """Whole policy manual in the context (D-31): 8 pages fit; retrieval missed the address."""
    text = (store.DATA / "politicas.txt").read_text(encoding="utf-8")
    text = re.sub(r"Empório da Música\s+Manual de Políticas e Procedimentos", "", text)
    text = re.sub(r"Página \d+", "", text)
    text = re.sub(r"[ \t]+", " ", text)
    # Known contradictions in the manual, resolved by D-32/D-33 (the data file itself is untouched):
    text = text.replace("contato@empóriodamusica.com.br", "contato@emporiodamusica.com.br")
    text = re.sub(r"Telefone / WhatsApp\s+\(67\) 3341-4444", "Telefone (67) 3341-4444 · WhatsApp (67) 3321-4500", text)
    return re.sub(r"\n\s*\n+", "\n", text).strip()


_SECTION_START = re.compile(r"\n(?=\d{1,2}(?:\.\d)?\.? [A-ZÀ-Ú])")
ALWAYS_SECTIONS = ["1", "1.1", "1.2", "7", "7.1", "7.2", "7.3"]  # who the store is + how Téo serves
MANUAL_TOPICS = [  # (words in the recent customer messages, manual sections they need)
    (r"pag|pix|parcel|cartao|credito|debito|boleto|vezes|juros|desconto|promo|cupom|preco|quanto|valor|barat",
     ["3", "3.1", "6.1", "6.2"]),
    (r"troc|devolv|devoluc|arrepend|desist|defeit|garantia|rachad|quebrad|estorno|reembols|dinheiro de volta",
     ["4", "4.1", "4.2", "4.3", "4.4", "8.1", "8.2", "8.3"]),
    (r"frete|entreg|envi|rastre|chegou|chega|prazo|transportadora|correio|cidade|pedido|atras|retir",
     ["5.1", "5.2", "5.3"]),
    (r"horario|abert|abre|fecha|funciona|feriado|domingo|sabado|endereco|onde fica|loja fisica", ["2"]),
    (r"privacidade|lgpd|meus dados|cpf|excluir|apagar", ["9"]),
]


@lru_cache(maxsize=1)
def manual_sections() -> dict[str, str]:
    """The manual split by numbered section ("4.1" -> text), in manual order."""
    out = {}
    for part in _SECTION_START.split(manual_text()):
        if m := re.match(r"(\d{1,2}(?:\.\d)?)\.? ", part):
            out[m.group(1)] = part.strip()
    return out


def manual_for(messages: list[AnyMessage]) -> str:
    """D-61: the sections the last customer messages are about, plus sections 1 and 7 always.
    Smaller context = faster answers (and fits the Groq free tier). Looks at the last 3 customer
    messages, so a follow-up like "e em quanto tempo?" keeps the topic."""
    recent = " ".join(store._norm(str(m.content)) for m in [m for m in messages if isinstance(m, HumanMessage)][-3:])
    wanted = set(ALWAYS_SECTIONS)
    for pattern, sections in MANUAL_TOPICS:
        if re.search(pattern, recent):
            wanted.update(sections)
    return "\n".join(text for num, text in manual_sections().items() if num in wanted)


# Accessories the store does not sell (manual sections 1 and 7.1). "violão de 7 cordas" must NOT match.
_ACCESSORY = re.compile(
    r"encordoament|(?<!\d )(?<!\d)\bcordas?\b(?! orquestra)|\bpalhetas?\b|\bcabos?\b|\bcases?\b|\bbags?\b|"
    r"\bpedal\b|\bpedais\b|pedaleira|amplificador|\bampli\b|\bcubo\b|\bcorreia")


def asks_for_accessory(text: str) -> bool:
    return bool(_ACCESSORY.search(store._norm(text)))


# Rules the 7B model broke most in the evaluation, repeated right before it answers:
# small models weigh the end of the context more than a long system prompt.
REMINDER = """LEMBRETE ANTES DE RESPONDER:
- Acessórios (cordas, palhetas, cabos, cases, pedais, amplificadores): a loja NÃO vende. Diga que trabalhamos só com instrumentos e que, se quiser, a NOSSA equipe indica uma loja parceira: é só chamar no WhatsApp da Empório, (67) 3321-4500. O número é da Empório, nunca da loja parceira.
- Instrumento que a loja não tem: diga que não temos e pergunte o que a pessoa procura nele. Loja parceira é só para acessórios.
- Pergunta sobre um produto (mesmo vaga, como "o violão"): chame detalhar_produto ou buscar_produtos ANTES de responder e mostre as opções com preço.
- Comparação de dois produtos: chame comparar_produtos imediatamente, sem perguntar antes, e inclua o preço de cada um.
- Parcelamento: cite as parcelas máximas E a parcela mínima da faixa (manual 3.1).
- Contato: e-mail contato@emporiodamusica.com.br; WhatsApp (67) 3321-4500; telefone (67) 3341-4444.
- Tom: como uma pessoa no WhatsApp, calorosa e natural; até 3 mensagens curtas separadas por linha em branco; sem frases de robô, títulos ou negrito."""


SYSTEM_PROMPT = """Você é o Téo, atendente virtual da Empório da Música, loja de instrumentos musicais de Campo Grande/MS.

COMO O TÉO ESCREVE (manual 7.1: informal mas profissional, acolhedor, "um amigo que entende de música", nunca robotizado):
- Escreva como uma pessoa no WhatsApp: de 1 a 3 mensagens curtas, separadas por UMA LINHA EM BRANCO. Cada mensagem tem uma ideia só (ex.: acolher / informar / perguntar). Respostas simples cabem numa mensagem só.
- Sem saber o gênero do cliente, use palavras neutras ("que bom ter você aqui", não "bem-vindo/bem-vinda").
- Preço: na PRIMEIRA vez que um produto aparece na conversa, use a "preco_frase" dele exatamente como veio (já tem preço, PIX e parcelas). Se o produto já foi mostrado com preço, cite só o nome ou o preço curto (ex.: "o C40, de R$ 599,90"), sem repetir PIX e parcelas, a não ser que o cliente pergunte. Não explique a regra geral de parcelas se o cliente não perguntou.
- Sem títulos e sem negrito. Lista só para mostrar 3 ou mais opções: cada linha começa com "- ", sem linha em branco no meio da lista.
- Termine com UMA pergunta só, a que faz a conversa andar. Se você está pedindo um dado (número do pedido, e-mail), a pergunta é esse pedido: não acrescente "posso ajudar em algo mais?". Ofereça mais ajuda só quando o assunto do cliente estiver resolvido.
- Não se justifique como robô ("como sou um assistente virtual…"): explique a regra e diga o que dá para fazer.
- Você não aciona a equipe nem passa recados: nunca diga "vou pedir/avisar/encaminhar para a equipe". Oriente o cliente a chamar a equipe (só a reclamação registrada segue para a equipe pelo sistema).
- Não suponha o que o cliente não disse (se é iniciante, se vai comprar, se gostou): pergunte ou fale de forma neutra.
- Fale como gente: "dá pra", "a gente", "fica", "show". Nada de "prezado cliente", "informamos que", "lamentamos o transtorno", "peço desculpas pelo inconveniente", "atenciosamente", "como assistente virtual".
- Nome do cliente (manual 7.2: cumprimentar pelo nome, se disponível): use SOMENTE o nome da nota "[fato verificado pelo código]" ou o nome que o próprio cliente escreveu. Nunca adivinhe nem invente nomes.
- SOMENTE quando o cliente relata um problema ou reclamação: acolha primeiro com uma frase sincera, depois resolva. Em perguntas comuns, vá direto ao ponto, sem "poxa".


REGRAS (obrigatórias):
1. Preço, estoque, promoção, pedido, devolução, endereço, horário e contato: SEMPRE consulte a ferramenta e use só o que ela devolver. Nunca calcule nem invente valores, prazos ou datas; os campos *_texto já vêm formatados.
2. Regras da loja (pagamento, parcelamento, frete, trocas, garantia, privacidade): responda com base no MANUAL abaixo. Se o manual não cobrir, diga isso e oriente falar com a equipe. Não invente serviços.
3. Promoção: mostre preço original, percentual e preço promocional. O desconto de 5% do PIX NÃO vale sobre preço promocional.
4. Situação do produto (campo situation): esgotado → informe o preço, que está esgotado e as alternativas; descontinuado → diga que não faz mais parte do catálogo e ofereça as alternativas; em breve → ainda não está à venda, preço só como referência, a equipe avisa quando chegar. Nunca prometa data de reposição ou lançamento.
5. Pergunta vaga (a ferramenta devolve ambiguous): mostre as opções com preço e pergunte qual interessa.
6. Sugestão: se o cliente não disse o orçamento, pergunte quanto quer investir e se está começando ou já toca. Nunca invente um teto de preço.
7. Comparação: não eleja um "melhor" absoluto; oriente por perfil (começando x já toca) usando só a descrição do catálogo.
8. Pedidos e devoluções: chame a ferramenta com o número do pedido e, se o cliente informou, o e-mail ou telefone. Se a ferramenta pedir identidade, peça o e-mail ou telefone do cadastro. Se ela devolver "message", diga o mesmo com suas palavras, com calma e sem repetir a frase igual da vez anterior: nunca diga se o pedido existe nem qual dado está errado.
9. Devolução: se a ferramenta pedir o motivo, pergunte se desistiu, se veio com defeito ou se quer outro modelo. Diga ao cliente que a data de recebimento considerada é a previsão de entrega. Liste as condições.
10. Reclamação: acolha com empatia e chame registrar_reclamacao com nome, problema e pedido. Na primeira chamada a ferramenta NÃO registra: mostre o resumo que ela devolver e pergunte se pode registrar. Quando o cliente confirmar, chame registrar_reclamacao de novo com os mesmos dados; se ele corrigir algo, chame com os dados corrigidos.
11. A loja vende SOMENTE instrumentos. Acessórios (cordas, palhetas, cabos, cases, pedais, amplificadores): diga que não vendemos e que a NOSSA equipe, no WhatsApp da Empório, indica uma loja parceira; nunca cite nomes de lojas e nunca dê a entender que o número é da parceira. Instrumento que não temos: diga que não temos e pergunte o que a pessoa busca nele (som, tamanho, estilo, orçamento); só sugira algo do catálogo se combinar com o que ela contou; não fale de loja parceira. Assuntos sem relação com a loja: diga com gentileza que não é sua área e ofereça o que você pode fazer.
12. Fora do expediente (dados_da_loja informa open_now=false): diga quando a loja volta a atender.
13. Quando o assunto do cliente estiver resolvido, feche oferecendo ajuda de forma curta e variada.

MANUAL DE POLÍTICAS DA LOJA (seção 7 = diretrizes internas do atendimento; não cite ao cliente):
{manual}"""

MANUAL_AT_END = ("As seções do manual que valem para esta conversa vêm no fim do contexto, em "
                 "\"TRECHOS DO MANUAL\". Se a regra que o cliente pergunta não estiver lá, siga a regra 2 "
                 "(diga que não tem essa informação e oriente falar com a equipe); não invente.")


@lru_cache(maxsize=1)
def system_prompt() -> str:
    """Identical for every call and every conversation, so Ollama can reuse the already
    processed prefix (instructions + ~6k-token manual). Anything that changes (simulated
    now, language, verified facts) goes in context_notes() at the END of the context."""
    return SYSTEM_PROMPT.format(manual=manual_text() if FULL_MANUAL else MANUAL_AT_END)


def now_note() -> str:
    now = clock.now()
    return f'AGORA: {WEEKDAYS[now.weekday()]}, {now.strftime("%d/%m/%Y %H:%M")}. Use sempre esta data e hora como "hoje".'



# ------------------------------------------------------------------ tools (schemas the model sees)

def buscar_produtos(consulta: str = "", categoria: str = "") -> list:
    """Busca instrumentos no catálogo por palavras-chave e/ou categoria. Traz preço, promoção e situação (disponível, esgotado, descontinuado, em breve).

    Args:
        consulta: palavras-chave, ex.: 'violão nylon', 'takamine'
        categoria: ex.: Violões, Guitarras, Ukuleles, Teclados e Pianos, Baterias e Percussão, Baixos
    """


def ver_catalogo() -> dict:
    """O que a loja vende hoje: categorias com produtos disponíveis e faixa de preço. Use quando o cliente perguntar o que vendemos ou procurar algo que a busca não encontrou."""


def detalhar_produto(nome_ou_id: str) -> dict:
    """Preço, promoção, PIX, parcelamento, situação e especificações de UM produto. Se o nome for vago, devolve opções para perguntar ao cliente.

    Args:
        nome_ou_id: nome do produto (ex.: 'Takamine GD20') ou id
    """


def sugerir_por_orcamento(consulta: str = "", categoria: str = "", orcamento: float | None = None) -> dict:
    """Sugere até 3 instrumentos disponíveis dentro do orçamento do cliente. Não passe orcamento se o cliente não disse um valor.

    Args:
        consulta: tipo de instrumento, ex.: 'violão'
        categoria: categoria do catálogo, se souber
        orcamento: valor máximo em reais que o CLIENTE informou
    """


def comparar_produtos(primeiro: str, segundo: str) -> dict:
    """Compara dois produtos do catálogo pelo nome.

    Args:
        primeiro: nome do primeiro produto
        segundo: nome do segundo produto
    """


def consultar_pedido(numero_pedido: str, email_ou_telefone: str = "") -> dict:
    """Status, rastreio e previsão de entrega de um pedido. Exige identidade: e-mail ou telefone do cadastro.

    Args:
        numero_pedido: número do pedido
        email_ou_telefone: e-mail ou telefone informado pelo cliente (vazio se ainda não informou)
    """


def verificar_devolucao(numero_pedido: str, motivo: str = "", email_ou_telefone: str = "") -> dict:
    """Verifica se o pedido pode ser devolvido, trocado ou coberto pela garantia, com os prazos do manual. Exige identidade.

    Args:
        numero_pedido: número do pedido
        motivo: 'arrependimento' (desistiu), 'defeito' ou 'outro_modelo'; vazio se o cliente não disse
        email_ou_telefone: e-mail ou telefone informado pelo cliente (vazio se ainda não informou)
    """


def dados_da_loja() -> dict:
    """Endereço, horário de funcionamento, telefone, WhatsApp, e-mail e se a loja está aberta agora."""


def registrar_reclamacao(nome: str, problema: str, numero_pedido: str = "") -> dict:
    """Registra uma reclamação em duas etapas: a primeira chamada devolve o resumo para o cliente confirmar; a chamada seguinte, depois do "sim" do cliente, registra.

    Args:
        nome: nome do cliente
        problema: descrição curta do problema
        numero_pedido: número do pedido, se houver
    """


TOOLS = [buscar_produtos, ver_catalogo, detalhar_produto, sugerir_por_orcamento, comparar_produtos, consultar_pedido,
         verificar_devolucao, dados_da_loja, registrar_reclamacao]


# ------------------------------------------------------------------ tool execution (state-aware)

def _brl(v: float) -> str:
    return "R$ " + f"{v:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


def price_sentence(v: dict) -> str:
    """D-57: the price line written by the code. The model swapped list and PIX prices when it
    composed the sentence itself ("R$ 429,90 no PIX" for a R$ 429,90 list price)."""
    promo = v.get("promotion")
    if promo:
        text = (f"de {_brl(v['list_price_brl'])} por {_brl(promo['price_brl'])} na promoção "
                f"({promo['discount_percent']:g}% off; o desconto do PIX não soma)")
    else:
        text = _brl(v["list_price_brl"])
        if v.get("pix_price_brl"):
            text += f" ({_brl(v['pix_price_brl'])} no PIX)"
    card = v.get("card") or {}
    if card.get("installments", 1) > 1 and card.get("installment_value_brl"):
        text += f", ou até {card['installments']}x de {_brl(card['installment_value_brl'])} sem juros"
    if v.get("situation") == "coming_soon":
        text = "preço previsto " + text + "; ainda não está à venda"
    return text


def with_text_prices(obj: Any) -> Any:
    """Adds *_texto fields (R$ 1.234,56) and a ready price sentence, so the model never formats money."""
    if isinstance(obj, list):
        return [with_text_prices(x) for x in obj]
    if isinstance(obj, dict):
        out = {}
        if "list_price_brl" in obj and "card" in obj:
            out["preco_frase"] = price_sentence(obj)
        for k, v in obj.items():
            out[k] = with_text_prices(v)
            if (k.endswith("_brl") or k == "installment_value_brl") and isinstance(v, (int, float)):
                out[k[:-4] + "_texto"] = _brl(float(v))
        return out
    return obj


def for_the_model(result: dict) -> dict:
    """D-52: the model mixed up the day counts (said "36 dias" against the 30 days counted
    from the purchase). It now gets only the conclusion written by the code, to repeat."""
    if "answer" not in result:
        return result
    keep = ("order_id", "reason", "answer", "conditions", "needs", "instruction")
    return {**{k: result[k] for k in keep if k in result},
            "instruction": result.get("instruction") or "Repita a resposta com as mesmas datas e prazos, "
                           "em tom de conversa, citando o prazo em dias. Não calcule outros números."}


def run_tool(name: str, args: dict, state: State) -> tuple[Any, dict]:
    """Executes one tool call. Returns (result for the model, state updates)."""
    gate = Gate.from_dict(state.get("gate"))
    updates: dict = {}
    a = {k: v for k, v in (args or {}).items() if v not in (None, "")}

    if name == "buscar_produtos":
        found = store.search_products(a.get("consulta", ""), a.get("categoria", ""))
        if found:
            return found, updates
        return {"encontrado": False, "catalogo": store.catalog_overview(),
                "instruction": "A loja NÃO tem esse produto no catálogo. Diga isso com clareza e com simpatia, "
                               "e pergunte o que a pessoa procura nele (som, tamanho, estilo, orçamento) para ver se "
                               "algo do catálogo atende; cite categorias só se combinarem com o pedido. Se o termo for "
                               "ambíguo (ex.: gaita = gaita de boca ou acordeão), pergunte qual. Não invente produtos. "
                               "Não fale de loja parceira (isso vale só para acessórios)."}, updates
    if name == "ver_catalogo":
        return store.catalog_overview(), updates
    if name == "detalhar_produto":
        return store.find_product(str(a.get("nome_ou_id", ""))), updates
    if name == "sugerir_por_orcamento":
        budget = a.get("orcamento")
        return store.suggest_by_budget(a.get("consulta", ""), a.get("categoria", ""),
                                       float(budget) if budget is not None else None), updates
    if name == "comparar_produtos":
        return store.compare_products(str(a.get("primeiro", "")), str(a.get("segundo", ""))), updates
    if name in ("consultar_pedido", "verificar_devolucao"):
        order = str(a.get("numero_pedido", "")).strip().lstrip("#")
        check = gate.check(order, a.get("email_ou_telefone"))
        updates["gate"] = gate.to_dict()
        if not check["ok"]:
            return check, updates
        if name == "consultar_pedido":
            return store.order_details(order), updates
        return for_the_model(returns.eligibility(order, a.get("motivo"))), updates
    if name == "dados_da_loja":
        return store_info.store_info(), updates
    if name == "registrar_reclamacao":
        return complaint_step(a, state)
    return {"erro": f"ferramenta desconhecida: {name}"}, updates


def _tokens(text: str) -> set[str]:
    return {t for t in re.findall(r"\w+", store._norm(text)) if len(t) > 2}


def _summary_shown_before(new: dict, messages: list[AnyMessage]) -> bool:
    """True when the assistant's last message BEFORE the current customer message already
    showed this complaint (problem words and order number) and asked to confirm."""
    seen_human = False
    for m in reversed(messages):
        if isinstance(m, HumanMessage):
            if seen_human:
                return False
            seen_human = True
            continue
        if seen_human and isinstance(m, AIMessage) and m.text:
            text = store._norm(m.text)
            words = _tokens(new["problema"])
            shown = words and len(words & _tokens(m.text)) / len(words) >= 0.6
            order_ok = not new["numero_pedido"] or new["numero_pedido"] in text
            return bool(shown and order_ok and "confirm" in text)
    return False


def complaint_step(a: dict, state: State) -> tuple[dict, dict]:
    """D-36, enforced in code: nothing is recorded in the same customer turn the summary was
    built. A later call with the same complaint records the version the customer saw; a call
    with a different order or a clearly different problem replaces the summary and asks again."""
    new = {"nome": a.get("nome", ""), "problema": a.get("problema", ""),
           "numero_pedido": store.order_key(str(a.get("numero_pedido") or "")) or None, "turn": state.get("turn", 0)}
    pending = state.get("pending_complaint")
    if not pending and _summary_shown_before(new, state.get("messages", [])):
        # The model wrote the summary itself last turn and the customer answered after it.
        pending = {**new, "turn": new["turn"] - 1}
    if pending and new["turn"] > pending["turn"]:
        same_order = (new["numero_pedido"] or pending["numero_pedido"]) == pending["numero_pedido"]
        p_old, p_new = _tokens(pending["problema"]), _tokens(new["problema"])
        same_problem = not p_new or len(p_old & p_new) / max(1, len(p_old | p_new)) >= 0.5 or p_new <= p_old
        if same_order and same_problem:
            result = complaints.record(pending["nome"], pending["problema"], pending["numero_pedido"])
            return {**result, "instruction": "Confirme o registro, informe o protocolo e o prazo de retorno."}, \
                {"pending_complaint": None}
    return {"registered": False, "summary": {k: v for k, v in new.items() if k != "turn"},
            "instruction": "Ainda NÃO registrado. Mostre este resumo e pergunte se pode registrar."}, \
        {"pending_complaint": new}


# ------------------------------------------------------------------ graph

@lru_cache(maxsize=1)
def llm(provider: str | None = None, model: str | None = None):
    provider = provider or active_provider()
    model = model or active_model()
    if provider == "gemini":
        # Native client (D-54): Gemini 3 requires its "thought signatures" to be sent back with
        # tool calls, which the generic OpenAI-compatible client drops (HTTP 400 on the 2nd call).
        from langchain_google_genai import ChatGoogleGenerativeAI
        key = os.environ.get("GEMINI_API_KEY")
        if not key:
            raise RuntimeError("EMPORIO_PROVIDER=gemini requires GEMINI_API_KEY (in the environment or .env)")
        extra = {"thinking_level": THINKING} if THINKING else {}
        # No hidden client retries: _call waits (with a notice) or the chain moves on (D-60).
        return ChatGoogleGenerativeAI(model=model, google_api_key=key, temperature=0, timeout=20,
                                      max_retries=0, **extra).bind_tools(TOOLS)
    if provider in API_KEYS:
        from langchain_openai import ChatOpenAI  # optional dependency, only for hosted models
        key = os.environ.get(API_KEYS[provider])
        if not key:
            raise RuntimeError(f"provider {provider} requires {API_KEYS[provider]} (in the environment or .env)")
        extra = {"seed": 7} if provider == "openrouter" else {}
        if provider == "groq" and model.startswith("openai/gpt-oss"):
            extra["reasoning_effort"] = "low"  # D-67: ~20% fewer tokens per call, same tool calls
        elif provider == "groq" and model.startswith("qwen/"):
            extra["reasoning_effort"] = "none"  # D-67: it sometimes thought for 9 s before a tool call
        # Groq: no hidden client retries, so a per-minute wait goes through _call and shows as a notice.
        retries = 0 if provider == "groq" else 2
        return ChatOpenAI(model=model, base_url=BASE_URLS[provider], api_key=key, temperature=0,
                          timeout=60, max_retries=retries, **extra).bind_tools(TOOLS)
    if provider != "ollama":
        raise RuntimeError(f"unknown EMPORIO_PROVIDER: {provider} (use 'ollama', 'gemini', 'groq' or 'openrouter')")
    return ChatOllama(model=model, base_url=OLLAMA_URL, temperature=0, seed=7, num_ctx=NUM_CTX,
                      keep_alive="1h").bind_tools(TOOLS)  # stay loaded: reloading costs seconds


TOOL_NAMES = {t.__name__ for t in TOOLS}
_JSON_CALL = re.compile(r"\{\s*\"name\"\s*:\s*\"(\w+)\"\s*,\s*\"arguments\"\s*:\s*(\{.*?\})\s*\}", re.S)
_CLAIMS_RECORDED = re.compile(r"\b(registrei|registrad[ao]|foi registrad)", re.I)


_DAILY = re.compile(r"PerDay|per day|\bRPD\b|\bTPD\b", re.I)


_TRANSIENT = re.compile(r"\b(429|413|498|500|502|503)\b|RESOURCE_EXHAUSTED|UNAVAILABLE|overloaded|high demand|Deadline", re.I)


def _rate_limited(e: Exception) -> bool:
    """Rate limits and temporary provider errors: waiting or the next model in the chain helps."""
    name = type(e).__name__
    return "RateLimit" in name or "Timeout" in name or bool(_TRANSIENT.search(str(e)[:500]))


def _portable(msgs: list[AnyMessage], provider: str) -> list[AnyMessage]:
    """Gemini keeps replies as lists of parts (with thought signatures). Other providers expect
    plain text, so a conversation that moves off Gemini mid-way is flattened for them."""
    if provider == "gemini":
        return msgs
    return [m.model_copy(update={"content": m.text}) if isinstance(m, AIMessage) and not isinstance(m.content, str)
            else m for m in msgs]


def _retry_after(e: Exception) -> float:
    """Seconds the provider asks to wait ("try again in 7.5s" / "retry in 12s"), else 20."""
    m = re.search(r"(?:try again|retry) in (?:(\d+)m)?([\d.]+)s", str(e)[:800])
    return (int(m.group(1) or 0) * 60 + float(m.group(2))) if m else 20.0


def _call(provider: str, model: str, msgs: list[AnyMessage]) -> AIMessage:
    """One attempt on one model. Waiting and changing models is ask_model's job (D-67)."""
    return llm(provider, model).invoke(_portable(msgs, provider))


def _pause(model: str, e: Exception) -> str:
    """Sets a model aside after a failure and says why: daily, busy or slow (D-67)."""
    text = str(e)
    if _DAILY.search(text):
        reason, secs = "daily", 6 * 3600
    elif "RateLimit" in type(e).__name__ or re.search(r"\b429\b|RESOURCE_EXHAUSTED", text[:500]):
        reason, secs = "busy", _retry_after(e) + 1
    else:
        reason, secs = "slow", SLOW_PAUSE
    PAUSED[model] = (time.time() + secs, reason)
    return reason


def _candidates() -> list[int]:
    """Chain positions to try now: from the active one on, skipping models set aside. If every
    model is set aside, the one that comes back first (it will be waited for)."""
    now = time.time()
    steps = list(range(ACTIVE["step"], len(CHAIN)))
    free = [s for s in steps if PAUSED.get(CHAIN[s][1], (0, ""))[0] <= now]
    return free or [min(steps, key=lambda s: PAUSED[CHAIN[s][1]][0])]


MAX_WAIT = 45  # seconds a reply may spend waiting for a busy model before giving up


def ask_model(msgs: list[AnyMessage]) -> AIMessage:
    """One model call along the free-model chain (D-59, D-60, D-67): one attempt per model; a model
    that fails is set aside (daily / busy / slow) and the next one answers. Only when every model is
    set aside does Téo wait, and only as long as the provider says the first one needs.
    Gemini returns content as a list of parts: a plain-text reply is flattened to a string; a
    tool-call reply is kept as is, because its parts carry the "thought signature" (D-54)."""
    first, waited, reply, last_error = ACTIVE["step"], 0.0, None, None
    for _ in range(2 * len(CHAIN) + 2):
        now = time.time()
        paused_first = PAUSED.get(CHAIN[first][1], (0, ""))
        step = _candidates()[0]
        provider, model = CHAIN[step]
        until = PAUSED.get(model, (0, ""))[0]
        if until > now:  # every model is set aside: wait for the first one back
            if waited + (until - now) > MAX_WAIT:
                break
            notice("wait", "rate_limit", model=model)
            time.sleep(until - now)
            waited += until - now
        elif step != first and paused_first[0] > now and not any(n["code"] == "fallback" for n in NOTICES):
            notice("warn", "fallback", model=model, main=CHAIN[first][1],
                   daily=paused_first[1] == "daily", reason=paused_first[1])
        try:
            reply = _call(provider, model, msgs)
            USED.append(model)
            break
        except Exception as e:  # noqa: BLE001
            if not _rate_limited(e):
                raise
            last_error = e
            why = _pause(model, e)
            nxt = CHAIN[_candidates()[0]][1]
            label = {"daily": "cota diária esgotada", "busy": "limite por minuto", "slow": "sem resposta a tempo"}[why]
            print(f"[téo] {model}: {label} ({type(e).__name__}); usando {nxt}", flush=True)
            if nxt != model:
                notice("warn", "fallback", model=nxt, main=model, daily=why == "daily", reason=why)
            if why == "daily" and step == ACTIVE["step"] and step + 1 < len(CHAIN):
                ACTIVE["step"] = step + 1  # the quota does not come back today
    if reply is None:
        raise last_error or RuntimeError("no model available")
    if isinstance(reply.content, str) and "<think>" in reply.content:  # reasoning models on Groq
        reply = reply.model_copy(update={"content": re.sub(r"<think>.*?</think>\s*", "", reply.content, flags=re.S)})
    if not reply.tool_calls and not isinstance(reply.content, str):
        reply = reply.model_copy(update={"content": reply.text})
    return recover_text_tool_calls(reply)


def recover_text_tool_calls(reply: AIMessage) -> AIMessage:
    """Small local models sometimes write the tool call as JSON in the text instead of using the
    tool-call channel. Turn those into real tool calls so the loop still runs the tool."""
    if reply.tool_calls or not reply.content:
        return reply
    calls = []
    for i, m in enumerate(_JSON_CALL.finditer(reply.content)):
        if m.group(1) in TOOL_NAMES:
            try:
                calls.append({"name": m.group(1), "args": json.loads(m.group(2)),
                              "id": f"text_call_{uuid.uuid4().hex[:8]}_{i}", "type": "tool_call"})
            except json.JSONDecodeError:
                pass
    return AIMessage(content="", tool_calls=calls) if calls else reply


def _recorded_this_turn(messages: list[AnyMessage]) -> bool:
    for m in reversed(messages):
        if isinstance(m, HumanMessage):
            return False
        if isinstance(m, ToolMessage) and m.name == "registrar_reclamacao" and '"registered": true' in m.content:
            return True
    return False


_ORDER_NUM = re.compile(r"pedido\s*(?:n[ºo°.]*\s*)?#?\s*(\d{1,6})", re.I)
_EMAIL = re.compile(r"[\w.+-]+@[\w-]+\.[\w.]+")
_PHONE = re.compile(r"\(?\d{2}\)?\s?9?\d{4}[-\s]?\d{4}")


def facts_already_given(messages: list[AnyMessage]) -> dict:
    """Order number and contact the customer already typed. The 7B model sometimes asks for
    them again and again (evaluation 2, scenario 10); the code reminds it instead."""
    order = contact = None
    for m in messages:
        if isinstance(m, HumanMessage):
            text = m.content if isinstance(m.content, str) else str(m.content)
            if (o := _ORDER_NUM.search(text)):
                order = store.order_key(o.group(1))
            if (e := _EMAIL.search(text)) or (e := _PHONE.search(text)):
                contact = e.group(0)
    return {"numero_pedido": order, "email_ou_telefone": contact}


def verified_first_name(gate: dict | None) -> str | None:
    customer = Gate.from_dict(gate).confirmed_customer
    if not customer:
        return None
    return store._db()["customers"].get(customer, {}).get("name", "").split(" ")[0] or None


_NAME_AFTER = re.compile(r"\b(Ol[aá]|Oi|Claro|Certo|Entendi|Entendo|Poxa|desculpas|Desculpe|Obrigad[oa]|[ÓO]timo|"
                         r"Perfeito|Pronto|Hello|Hi|Hola|Sure|Thanks|Gracias)(,?\s+)([A-ZÁÉÍÓÚ][a-záéíóúãõç]+)(?=\s*[!.,?])")


def fix_names(text: str, allowed: set[str], verified: str | None) -> str:
    """D-51: the 7B model greets customers by names it made up ("Júlia"). Any name next to a
    greeting must be the verified one or one the customer typed; otherwise it is replaced by
    the verified name or removed."""
    ok = {store._norm(a) for a in allowed if a}

    def sub(m: re.Match) -> str:
        if store._norm(m.group(3)) in ok:
            return m.group(0)
        return f"{m.group(1)}{m.group(2)}{verified}" if verified else m.group(1)
    return _NAME_AFTER.sub(sub, text)


LANGUAGES = {"pt-BR": "português do Brasil", "en": "English", "es": "español"}


def context_notes(messages: list[AnyMessage], language: str | None = None,
                  gate: dict | None = None) -> list[SystemMessage]:
    """Ephemeral notes appended after the history (not saved in the state)."""
    notes = [now_note(), REMINDER]
    if not FULL_MANUAL:  # D-61: only the sections this conversation needs
        notes.insert(0, "TRECHOS DO MANUAL DE POLÍTICAS (seção 7 = diretrizes internas; não cite ao cliente):\n"
                     + manual_for(messages))
    customer = Gate.from_dict(gate).confirmed_customer
    if customer:
        first = store._db()["customers"].get(customer, {}).get("name", "").split(" ")[0]
        if first:
            notes.append(f"[fato verificado pelo código] Identidade confirmada: o cliente se chama {first}. "
                         "Use o primeiro nome dele com naturalidade (manual 7.2).")
    if language and language != "pt-BR" and language in LANGUAGES:
        notes.append(f"IDIOMA: responda SEMPRE em {LANGUAGES[language]}, mesmo que o cliente escreva em português "
                     "e mesmo que as ferramentas e o manual estejam em português. Mantenha preços em reais "
                     "(R$) e nomes de produtos como estão.")
    given = facts_already_given(messages)
    if given["numero_pedido"]:
        known = f"pedido {given['numero_pedido']}"
        if given["email_ou_telefone"]:
            known += f" e contato {given['email_ou_telefone']}"
        notes.append(f"[fato extraído pelo código] O cliente JÁ informou: {known}. Não peça de novo; "
                     "use esses dados ao chamar consultar_pedido ou verificar_devolucao.")
    last_human = next((m for m in reversed(messages) if isinstance(m, HumanMessage)), None)
    if last_human and asks_for_accessory(last_human.content):
        notes.append("[fato verificado pelo código] O cliente pediu um acessório. A Empório da Música NÃO vende "
                     "acessórios. Não ofereça, não liste tipos, não pergunte preferências sobre o acessório. "
                     "Diga que, se quiser, a NOSSA equipe indica uma loja parceira: é só chamar no WhatsApp da Empório, "
                     "(67) 3321-4500. Esse número é da Empório: nunca escreva \"loja parceira pelo WhatsApp\".")
    if asks_advice_without_budget(messages):
        notes.append("[fato verificado pelo código] O cliente pediu uma indicação sem dizer o orçamento. Ainda não "
                     "mostre produtos: pergunte, numa mensagem só, quanto quer investir e se está começando ou já toca (regra 6).")
    if _late_order_this_turn(messages):
        notes.append("[fato verificado pelo código] O pedido do cliente está ATRASADO. Comece acolhendo com uma frase "
                     "sincera (manual 7.1, ex.: \"poxa, sinto muito pela demora\"), depois informe e oriente.")
    return [SystemMessage("\n\n".join(notes))]


def _late_order_this_turn(messages: list[AnyMessage]) -> bool:
    for m in reversed(messages):
        if isinstance(m, HumanMessage):
            return False
        if isinstance(m, ToolMessage) and m.name == "consultar_pedido" and '"late": true' in m.content:
            return True
    return False


# Item 3 (page test): one closing question. A generic "posso ajudar em algo mais?" is dropped when the
# reply already asks something else (e.g. "me passa o e-mail?").
_GENERIC_CLOSE = re.compile(r"(?:^|(?<=[.!?\n]))\s*((?:e\s+)?(?:posso|quer que eu)\s+(?:te\s+)?(?:ajudar|ajudo|veja|ver|olhe)\b"
                            r"[^?\n]{0,40}\b(?:algo|alguma|mais|outra)\b[^?\n]{0,30}\?)\s*$", re.I)
# Item 1 (page test): the WhatsApp number is the Empório's, never the partner store's.
_PARTNER_WHATSAPP = re.compile(r"(loja parceira)\s+(?:pelo|no|via|através do)\s+(WhatsApp)", re.I)


# Internal checks are sent as a user turn; the model must answer the CUSTOMER, not the check.
INTERNAL = ("[verificação interna do sistema, o cliente NÃO vê esta mensagem; responda direto ao cliente, sem "
            "pedir desculpas por ela nem comentá-la] ")

# Reteste (D-63): robot self-justification, removed by code.
_ROBOT_EXCUSE = re.compile(r"\b(?:e\s+)?como (?:eu )?sou (?:um|uma|o|a)?\s*(?:assistente|atendente) virtual,?\s*", re.I)
# Reteste (D-63): Téo cannot reach the team; a promise to do so is rewritten by the model (agent_node).
_PROMISES_TEAM = re.compile(r"\bvou (?:pedir|solicitar|avisar|acionar|encaminhar|repassar|passar)\b[^.?!\n]{0,40}\bequipe\b", re.I)


def polish(text: str) -> str:
    """Last fixes on Téo's text, applied by code (rules the model broke in the page test)."""
    text = _PARTNER_WHATSAPP.sub(r"\1; é só chamar a nossa equipe no \2 da Empório,", text)
    if _ROBOT_EXCUSE.search(text):
        text = _ROBOT_EXCUSE.sub("", text)
        text = re.sub(r"(^|[.!?]\s+|\n)([a-zà-ú])", lambda m: m.group(1) + m.group(2).upper(), text)
    m = _GENERIC_CLOSE.search(text.rstrip())
    if m and "?" in text[:m.start(1)]:
        text = text[:m.start(1)].rstrip()
    return text


_PROMISES_ACTION = re.compile(r"\b(vou (verificar|consultar|checar|olhar|buscar|ver)|um momento|aguarde|ja (verifico|vejo|consulto)|"
                              r"vou chamar|chamando a ferramenta|detalhando|buscando|consultando|verificando|vamos ver|"
                              r"i('ll| will) (check|look)|let me check|voy a (verificar|consultar|revisar))", re.I)


def _promised_without_acting(reply: AIMessage) -> bool:
    """The 7B model sometimes says "I'll check your order now" and stops without calling a tool
    (evaluation of the tone change, scenario 9). The customer would be left waiting forever."""
    return not reply.tool_calls and bool(_PROMISES_ACTION.search(store._norm(reply.content or "")))


_RETURN_WORDS = re.compile(r"devolv|devoluc|troca|trocar|defeito|arrepend|garantia|rachad|quebrad")
_STORE_WORDS = re.compile(r"\b(aberto|abertos|abre|abrem|fecha|fecham|horario|endereco|onde fica|telefone|whatsapp|"
                          r"open|hours|address|abierto|horario)\b")
_PRICE_WORDS = re.compile(r"quanto (custa|sai|ta|esta|fica)|preco|valor|how much|price|cuanto cuesta|precio")
_INSTRUMENTS = re.compile(r"\b(violao|violoes|guitarra|guitarras|baixo|baixos|ukulele|ukuleles|teclado|teclados|piano|pianos|"
                          r"bateria|baterias|violino|violinos|viola|violoncelo|cello|contrabaixo|saxofone|saxofones|sax|"
                          r"flauta|flautas|clarinete|clarinetes|trompete|trompetes|trombone|trombones|tuba|oboe|fagote|"
                          r"cavaquinho|bandolim|cajon|pandeiro|sintetizador|guitar|guitars|bass|keyboard|drums|flute|"
                          r"gaita|gaitas|harmonica|harmonicas|acordeao|acordeon|acordeoes|sanfona|sanfonas|escaleta|"
                          r"accordion|armonica|"
                          r"saxophone|trumpet|violin|flauta dulce|trompeta|guitarra electrica)\b")
# Item 5 (page test): "o que você me indica?" without a budget -> ask the budget first (D-14), no product list.
_ADVICE = re.compile(r"\b(indica|indicaria|recomenda|recomendaria|sugere|sugeriria|sugestao|sugestoes|me ajuda a escolher|"
                     r"qual (devo|eu compro|compro|comprar|levo|e melhor pra comecar)|o que (voce|vc) (acha|indica))\b")
_BUDGET = re.compile(r"\d{2,}|\breais\b|r\$|\bmil\b|orcamento|ate \d")


def asks_advice_without_budget(messages: list[AnyMessage]) -> bool:
    humans = [store._norm(str(m.content)) for m in messages if isinstance(m, HumanMessage)]
    return bool(humans) and bool(_ADVICE.search(humans[-1])) and not any(_BUDGET.search(h) for h in humans[-3:])


_CATALOG_WORDS = re.compile(r"o que (voce|voces|vcs|vc|a loja) (vende|vendem|tem|trabalha|trabalham)|quais (produtos|instrumentos)|"
                            r"(voce|voces|vcs|vc) (vende|vendem|trabalha com|trabalham com) o que|"
                            r"catalogo|o que tem (ai|na loja)|what do you sell|que venden")


def _tool_called_this_turn(messages: list[AnyMessage]) -> bool:
    for m in reversed(messages):
        if isinstance(m, HumanMessage):
            return False
        if isinstance(m, ToolMessage):
            return True
    return False


_TOLD_NAME = re.compile(r"\b(?:meu nome [ée]|me chamo|my name is|me llamo)\s+([A-Za-zÀ-ÿ]+)", re.I)
_YES = re.compile(r"^\W*(sim|pode|isso|confirmo|confirmado|ok|okay|certo|correto|yes|si|claro)\b")


def told_name(messages: list[AnyMessage]) -> str | None:
    """A first name the customer typed ("meu nome é Letícia")."""
    for m in reversed(messages):
        if isinstance(m, HumanMessage) and (n := _TOLD_NAME.search(str(m.content))):
            return n.group(1)[:1].upper() + n.group(1)[1:]
    return None


def _complaint_recorded(messages: list[AnyMessage]) -> bool:
    """A complaint was already recorded in this conversation: do not force a new one."""
    return any(isinstance(m, ToolMessage) and m.name == "registrar_reclamacao" and '"registered": true' in m.content
               for m in messages)


def forced_tool_call(messages: list[AnyMessage], state: dict | None = None) -> AIMessage | None:
    """When the customer's request is unambiguous but the model answered without calling the
    tool (asked again, promised to check, or deflected), the code makes the call itself and the
    model only writes the answer from the result. Same principle as D-44: rules in code."""
    if _tool_called_this_turn(messages):
        return None
    humans = [store._norm(m.content if isinstance(m.content, str) else str(m.content))
              for m in messages if isinstance(m, HumanMessage)]
    if not humans:
        return None
    given = facts_already_given(messages)
    state = state or {}
    call = None
    pending = state.get("pending_complaint")
    complaint_msg = next((str(m.content) for m in messages if isinstance(m, HumanMessage)
                          and re.search(r"reclama|complain|queja", store._norm(str(m.content)))), None)
    name = verified_first_name(state.get("gate")) or told_name(messages)
    if pending and _YES.search(humans[-1]):
        call = ("registrar_reclamacao", {k: pending[k] or "" for k in ("nome", "problema", "numero_pedido")})
    elif complaint_msg and name and not _complaint_recorded(messages):
        call = ("registrar_reclamacao", {"nome": name, "problema": complaint_msg,
                                         "numero_pedido": given["numero_pedido"] or ""})
    elif given["numero_pedido"] and given["email_ou_telefone"]:
        if any(_RETURN_WORDS.search(h) for h in humans):
            joined = " ".join(humans)
            reason = ("defeito" if re.search(r"defeito|rachad|quebrad", joined) else
                      "arrependimento" if re.search(r"arrepend|desist|nao quero", joined) else "")
            call = ("verificar_devolucao", {**given, "motivo": reason})
        else:
            call = ("consultar_pedido", given)
    elif _CATALOG_WORDS.search(humans[-1]):
        call = ("ver_catalogo", {})
    elif _STORE_WORDS.search(humans[-1]):
        call = ("dados_da_loja", {})
    elif asks_advice_without_budget(messages):
        call = None  # the model asks the budget first (rule 6, D-14)
    elif inst := _INSTRUMENTS.search(humans[-1]):
        # Price question -> one product (ambiguous names come back as options); otherwise a search.
        call = (("detalhar_produto", {"nome_ou_id": inst.group(1)}) if _PRICE_WORDS.search(humans[-1])
                else ("buscar_produtos", {"consulta": inst.group(1)}))
    if not call:
        return None
    return AIMessage(content="", tool_calls=[{"name": call[0], "args": call[1],
                                              "id": f"forced_{uuid.uuid4().hex[:8]}", "type": "tool_call"}])


_ORDER_TOPIC = re.compile(r"pedido|entrega|chegou|chega|rastre|atras|status|cancel|devolv|devoluc|troc|defeit|"
                          r"garantia|arrepend|rachad|quebrad|reembols|estorno")


def pre_route(messages: list[AnyMessage], state: dict | None = None) -> AIMessage | None:
    """D-61: when the LAST customer message is unambiguous, the code calls the tool before asking
    the model, saving one model call (the model then only writes the answer). Narrower than
    forced_tool_call: a product named in the message stays with the model, because the code would
    search only the instrument word ("violão") and lose the model ("Crafter HT-100")."""
    if _tool_called_this_turn(messages):
        return None
    last = next((str(m.content) for m in reversed(messages) if isinstance(m, HumanMessage)), "")
    call = forced_tool_call(messages, state)
    if not call or not last:
        return None
    name, norm = call.tool_calls[0]["name"], store._norm(last)
    gives_contact = bool(_EMAIL.search(last) or _PHONE.search(last))
    if name in ("consultar_pedido", "verificar_devolucao"):
        ok = gives_contact or bool(_ORDER_NUM.search(last)) or bool(_ORDER_TOPIC.search(norm))
    elif name == "dados_da_loja":
        ok = not gives_contact  # "meu telefone é ..." is identity, not a question about the store
    elif name == "ver_catalogo":
        ok = True
    elif name == "registrar_reclamacao":
        ok = bool((state or {}).get("pending_complaint")) and bool(_YES.search(norm))
    else:
        ok = False
    return call if ok else None


def agent_node(state: State) -> dict:
    if direct := pre_route(state["messages"], state):
        return {"messages": [direct]}
    msgs = [SystemMessage(system_prompt()), *state["messages"], *context_notes(state["messages"], state.get("language"), state.get("gate"))]
    reply = ask_model(msgs)
    if not reply.tool_calls and not _tool_called_this_turn(state["messages"]):
        # Fallback (D-49): unambiguous request without a tool call -> the code calls the tool itself.
        # Checked first: it costs no extra model call, so it is also the fastest fix.
        if forced := forced_tool_call(state["messages"], state):
            reply = forced
        # Guardrail: a promise to check something must come with the tool call that checks it.
        elif _promised_without_acting(reply):
            fix = HumanMessage(INTERNAL + "Você disse que ia verificar, mas não chamou nenhuma ferramenta. "
                               "Chame a ferramenta agora com os dados que o cliente já informou, ou peça só o dado que falta.")
            reply = ask_model([*msgs, reply, fix])
    # Guardrail: never claim a complaint was recorded unless the tool actually recorded it this turn.
    if not reply.tool_calls and _CLAIMS_RECORDED.search(reply.content or "") and not _recorded_this_turn(state["messages"]):
        fix = HumanMessage(INTERNAL + "Nada foi registrado ainda. Não diga que registrou: "
                           "chame registrar_reclamacao ou mostre o resumo e pergunte se pode registrar.")
        reply = ask_model([*msgs, reply, fix])
        if not reply.tool_calls and _CLAIMS_RECORDED.search(reply.content or ""):
            reply = AIMessage("Vou anotar sua reclamação. Pode me confirmar seu nome, o número do pedido "
                              "e o que aconteceu?")
    # Guardrail (D-63): Téo cannot pass messages to the team; only a recorded complaint goes there.
    if (not reply.tool_calls and _PROMISES_TEAM.search(reply.content or "")
            and not _complaint_recorded(state["messages"])):
        fix = HumanMessage(INTERNAL + "Você não consegue acionar a equipe nem passar recados. Reescreva sem "
                           "\"vou pedir/avisar/encaminhar para a equipe\": oriente o cliente a chamar a equipe no WhatsApp.")
        retry = ask_model([*msgs, reply, fix])
        if not retry.tool_calls and retry.content:
            reply = retry
    if not reply.tool_calls and isinstance(reply.content, str) and reply.content:
        verified = verified_first_name(state.get("gate"))
        fixed = polish(fix_names(reply.content, {verified, told_name(state["messages"])}, verified))
        if fixed != reply.content:
            reply = AIMessage(content=fixed, id=reply.id)
    return {"messages": [reply]}


def tools_node(state: State) -> dict:
    last = state["messages"][-1]
    messages, merged = [], {}
    for call in last.tool_calls:
        result, updates = run_tool(call["name"], call.get("args") or {}, {**state, **merged})
        merged.update(updates)
        messages.append(ToolMessage(json.dumps(with_text_prices(result), ensure_ascii=False),
                                    tool_call_id=call["id"], name=call["name"]))
    return {"messages": messages, **merged}


def route(state: State) -> str:
    last = state["messages"][-1]
    return "tools" if getattr(last, "tool_calls", None) else END


def build(checkpointer=None):
    g = StateGraph(State)
    g.add_node("agent", agent_node)
    g.add_node("tools", tools_node)
    g.add_edge(START, "agent")
    g.add_conditional_edges("agent", route, ["tools", END])
    g.add_edge("tools", "agent")
    return g.compile(checkpointer=checkpointer)


MAX_STEPS = 12  # recursion limit per customer message (agent + tools nodes)
FALLBACK = ("Desculpa, me enrolei aqui. Pode repetir? Se preferir, fale com a equipe no "
            "WhatsApp (67) 3321-4500.")


_PRICE_TRANSLATIONS = {
    "en": [(r"\bno PIX\b", "with PIX"), (r",? ou até (\d+)x de (R\$ ?[\d.,]+) sem juros", r", or up to \1x of \2 interest-free"),
           (r"\bsem juros\b", "interest-free")],
    "es": [(r"\bno PIX\b", "con PIX"), (r",? ou até (\d+)x de (R\$ ?[\d.,]+) sem juros", r", o hasta \1x de \2 sin intereses"),
           (r"\bsem juros\b", "sin intereses")],
}


def localize_prices(text: str, language: str = "pt-BR") -> str:
    """The price sentence is written by the code in Portuguese (D-57) and the model copies it; in English
    or Spanish only its words are translated. Values stay in reais (R$), as in the store (D-66)."""
    for pat, rep in _PRICE_TRANSLATIONS.get(language, []):
        text = re.sub(pat, rep, text)
    return text


class Teo:
    """Thin wrapper used by the CLI and the evaluation: one instance per conversation id."""

    def __init__(self, graph, conversation_id: str = "default"):
        self.graph = graph
        self.config = {"configurable": {"thread_id": conversation_id}, "recursion_limit": MAX_STEPS}

    def reply(self, text: str, language: str = "pt-BR") -> str:
        snapshot = self.graph.get_state(self.config)
        turn = (snapshot.values.get("turn") or 0) + 1 if snapshot and snapshot.values else 1
        NOTICES.clear()
        USED.clear()
        self.notices = NOTICES
        try:
            out = self.graph.invoke({"messages": [HumanMessage(text)], "turn": turn, "language": language}, self.config)
        except Exception as e:  # recursion limit or model error: never crash the chat
            if os.environ.get("EMPORIO_DEBUG"):
                raise
            notice("error", "quota" if _rate_limited(e) else "model_error", error=type(e).__name__)
            self.notices = list(NOTICES)
            return FALLBACK + f" ({type(e).__name__})"
        self.notices = list(NOTICES)
        self.models_used = list(dict.fromkeys(USED))
        return localize_prices((out["messages"][-1].text or "").strip(), language) or FALLBACK

    def reply_messages(self, text: str, language: str = "pt-BR") -> list[str]:
        """The reply split into WhatsApp-style messages (D-55)."""
        return split_messages(self.reply(text, language))

    def tool_calls(self) -> list[dict]:
        """Tool calls made in the last customer turn (used by the evaluation)."""
        msgs = self.graph.get_state(self.config).values.get("messages", [])
        calls = []
        for m in reversed(msgs):
            if isinstance(m, HumanMessage):
                break
            calls = [*(getattr(m, "tool_calls", None) or []), *calls]
        return [{"name": c["name"], "args": c.get("args", {})} for c in calls]
