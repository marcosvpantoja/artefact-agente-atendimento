"""The tools Téo can call: the schemas the model sees (docstrings in Portuguese, the model's language)
and their execution, which applies the business rules in plain Python (store, identity, returns,
store_info, complaints). Prices are formatted here so the model never writes money itself (D-57)."""
from __future__ import annotations

import re
from typing import Any

from langchain_core.messages import AIMessage, AnyMessage, HumanMessage

from . import complaints, returns, store, store_info
from .identity import Gate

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
    keep = ("order_id", "reason", "answer", "conditions", "next_step", "needs", "instruction")
    return {**{k: result[k] for k in keep if k in result},
            "instruction": result.get("instruction") or "Repita a resposta com as mesmas datas e prazos, "
                           "em tom de conversa, citando o prazo em dias. Não calcule outros números."}


def run_tool(name: str, args: dict, state: dict) -> tuple[Any, dict]:
    """Executes one tool call. Returns (result for the model, state updates)."""
    gate = Gate.from_dict(state.get("gate"))
    updates: dict = {}
    a = {k: v for k, v in (args or {}).items() if v not in (None, "")}

    if name == "buscar_produtos":
        found = store.search_products(a.get("consulta", ""), a.get("categoria", ""))
        if found:
            return found, updates
        if family := store.not_carried(a.get("consulta", "") + " " + a.get("categoria", "")):
            return {"encontrado": False, "a_loja_nao_trabalha_com": family,
                    "catalogo": store.catalog_overview()["categorias_com_produtos"],
                    "instruction": "A loja não trabalha com esse tipo de instrumento. Diga isso de forma simples "
                                   "(ex.: \"violino a gente não trabalha\") e cite o que temos. Não fale em categoria, "
                                   "seção ou catálogo, nem em \"no momento\" ou \"sem estoque\". Não pergunte de som "
                                   "ou estilo para sugerir outro instrumento: ofereça ajuda com o que temos."}, updates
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


def complaint_step(a: dict, state: dict) -> tuple[dict, dict]:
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
