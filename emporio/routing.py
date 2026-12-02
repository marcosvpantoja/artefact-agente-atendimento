"""Reading the customer's messages with plain rules: what they already told (order, contact,
name) and which tool an unambiguous request needs. When the model skips a tool, the code calls it
(D-49); when the last message is unambiguous, the code calls it before the model (D-61)."""
from __future__ import annotations

import re
import uuid

from langchain_core.messages import AIMessage, AnyMessage, HumanMessage, ToolMessage

from . import store
from .identity import Gate

# Accessories the store does not sell (manual sections 1 and 7.1). "violão de 7 cordas" must NOT match.
_ACCESSORY = re.compile(
    r"encordoament|(?<!\d )(?<!\d)\bcordas?\b(?! orquestra)|\bpalhetas?\b|\bcabos?\b|\bcases?\b|\bbags?\b|"
    r"\bpedal\b|\bpedais\b|pedaleira|amplificador|\bampli\b|\bcubo\b|\bcorreia")


def asks_for_accessory(text: str) -> bool:
    return bool(_ACCESSORY.search(store._norm(text)))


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
    """Order number and contact the customer already typed. The model sometimes asked for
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


def late_order_this_turn(messages: list[AnyMessage]) -> bool:
    for m in reversed(messages):
        if isinstance(m, HumanMessage):
            return False
        if isinstance(m, ToolMessage) and m.name == "consultar_pedido" and '"late": true' in m.content:
            return True
    return False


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


# Exploratory test 02/12: an English question got a reply half in Portuguese. The page language
# (default pt-BR) yields to the language the customer clearly writes in.
_LANG_WORDS = {
    "en": set("the you do does have any what how much is are can i my your under hi hello please want "
              "would like price guitar guitars store open order thanks".split()),
    "es": set("hola tienen tiene quiero cuanto cuesta usted gracias buenos necesito puedo precio "
              "guitarras tienda abierto pedido mi".split()),
    "pt": set("voce voces quero tem temos nao obrigado ola oi quanto custa preco loja aberta pedido meu "
              "minha qual quais vcs da do de".split()),
}


def written_language(text: str) -> str | None:
    """'en' or 'es' when the message is clearly in that language; None otherwise (Portuguese,
    too short or mixed). Plain word counts: cheap and good enough for the store's questions."""
    words = re.findall(r"[a-z]+", store._norm(text))
    score = {lang: sum(w in vocab for w in words) for lang, vocab in _LANG_WORDS.items()}
    best = max(("en", "es"), key=score.get)
    return best if score[best] >= 2 and score[best] > score["pt"] else None
