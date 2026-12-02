"""Catalog and order rules: loads the store CSVs and answers the questions the tools ask.

Every rule that touches money, stock or dates lives here (not in the prompt), so the
LLM never does arithmetic, never guesses a price and never decides who owns an order.
Pure Python, no framework: tested in tests/test_store.py without a model.
"""
from __future__ import annotations

import csv
import json
import re
import unicodedata
from datetime import date
from functools import lru_cache
from pathlib import Path

from . import clock

DATA = Path(__file__).resolve().parent.parent / "data"
PIX_DISCOUNT = 0.05  # policy manual, section 3

# Installment rules, policy manual section 3.1: (max installments, minimum installment value)
INSTALLMENT_TIERS = [(3, 50.0), (6, 80.0), (12, 100.0)]

SITUATION_LABELS = {
    "available": "disponível",
    "out_of_stock": "esgotado",
    "discontinued": "descontinuado (não faz mais parte do catálogo)",
    "coming_soon": "lançamento em breve (ainda não está à venda)",
}


def _norm(s: str) -> str:
    s = unicodedata.normalize("NFKD", s or "")
    return "".join(c for c in s if not unicodedata.combining(c)).lower().strip()


def _read(name: str) -> list[dict]:
    with open(DATA / f"{name}.csv", newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


@lru_cache(maxsize=1)
def _db() -> dict:
    products = _read("products")
    promos = [p for p in _read("promotions") if p["is_active"] == "1"]
    return {
        "products": {p["product_id"]: p for p in products},
        "categories": {c["category_id"]: c for c in _read("categories")},
        "promos": {p["product_id"]: p for p in promos},  # only ACTIVE promotions
        "orders": {o["order_id"]: o for o in _read("orders")},
        "items": _read("order_items"),
        "customers": {c["customer_id"]: c for c in _read("customers")},
    }


# ---------------------------------------------------------------- catalog

def situation(p: dict) -> str:
    """D-11..D-13: the store's status wins over stock when they contradict each other."""
    if p["status"] == "discontinued":
        return "discontinued"  # D-12 revised: manual 7.3, even with stock left
    if p["status"] == "coming_soon":
        return "coming_soon"  # D-13: not for sale yet, even with stock
    if int(p["stock_quantity"]) <= 0:
        return "out_of_stock"
    return "available"


def max_installments(total: float) -> dict:
    """Largest number of interest-free installments allowed for a total (manual 3.1).

    Reading of the rule "up to 3x, no minimum installment (except below R$ 50)": an
    installment can never be below R$ 50; 4-6x need >= R$ 80; 7-12x need >= R$ 100.
    """
    best = 1
    for n in range(2, 13):
        minimum = next(m for limit, m in INSTALLMENT_TIERS if n <= limit)
        if total / n >= minimum:
            best = n
    return {"installments": best, "installment_value_brl": round(total / best, 2)}


def final_price(view: dict) -> float:
    return view.get("promotion", {}).get("price_brl", view["list_price_brl"])


def _price_view(p: dict) -> dict:
    db = _db()
    list_price = float(p["price_brl"])
    promo = db["promos"].get(p["product_id"])
    sit = situation(p)
    out = {
        "product_id": int(p["product_id"]),
        "name": p["name"],
        "category": db["categories"][p["category_id"]]["name"],
        "situation": sit,
        "situation_label": SITUATION_LABELS[sit],
        "available": sit == "available",
        "list_price_brl": list_price,
    }
    if promo:
        pct = float(promo["discount_percent"])
        out["promotion"] = {
            "name": promo["description"],
            "discount_percent": pct,
            "price_brl": round(list_price * (1 - pct / 100), 2),
        }
        out["pix_price_brl"] = None
        out["pix_note"] = "O desconto de 5% no PIX não vale sobre preço já promocional."
    else:
        out["pix_price_brl"] = round(list_price * (1 - PIX_DISCOUNT), 2)
    if sit == "coming_soon":
        out["price_note"] = "Preço previsto, apenas referência: o produto ainda não está à venda."
    out["card"] = max_installments(final_price(out))
    return out


def _detail(p: dict) -> dict:
    return {**_price_view(p), "description": p["description"], "specs": json.loads(p["specs"] or "{}")}


def _matches(p: dict, tokens: list[str], cat: str) -> bool:
    db = _db()
    cname = db["categories"][p["category_id"]]["name"]
    hay = _norm(" ".join([p["name"], p["description"], cname, p["specs"]]))
    if tokens and not all(t in hay for t in tokens):
        return False
    if cat and cat not in _norm(cname):
        return False
    return True


def search_products(query: str = "", category: str = "", max_price: float | None = None,
                    min_price: float | None = None, only_available: bool = False,
                    limit: int = 5) -> list[dict]:
    """Keyword search. Unavailable products are returned too (with their situation), so an
    out-of-stock item is reported as such and not as "not found" (bug seen in the prototype)."""
    tokens = [t for t in _norm(query).split() if t]
    cat = _norm(category)
    results = []
    for p in _db()["products"].values():
        if not _matches(p, tokens, cat):
            continue
        v = _price_view(p)
        eff = final_price(v)
        if max_price is not None and eff > max_price:
            continue
        if min_price is not None and eff < min_price:
            continue
        if only_available and not v["available"]:
            continue
        results.append(v)
    results.sort(key=lambda v: (not v["available"], final_price(v)))
    return results[:limit]


def catalog_overview() -> dict:
    """What the store sells right now: categories with available products and price range.
    Categories with nothing for sale are listed apart, so the agent never offers them."""
    groups: dict[str, list[float]] = {}
    for p in _db()["products"].values():
        v = _price_view(p)
        if v["available"]:
            groups.setdefault(v["category"], []).append(final_price(v))
    with_items = [{"categoria": c, "produtos_disponiveis": len(prices),
                   "a_partir_de_brl": min(prices), "ate_brl": max(prices)}
                  for c, prices in sorted(groups.items(), key=lambda kv: -len(kv[1]))]
    listed = {p["category_id"] for p in _db()["products"].values()}
    cats = _db()["categories"]
    # A category with NO product in the data is not "out of stock": the store simply does not
    # carry those instruments. Saying "category X is empty right now" made Téo talk about a
    # section that does not exist (page test, violin question).
    not_carried = sorted(c["description"] for k, c in cats.items() if k not in listed)
    sold_out = sorted(c["name"] for k, c in cats.items() if k in listed and c["name"] not in groups)
    out = {"categorias_com_produtos": with_items, "instrumentos_que_a_loja_nao_trabalha": not_carried,
           "instruction": NOT_CARRIED_RULE}
    if sold_out:
        out["categorias_sem_estoque_agora"] = sold_out
    return out


NOT_CARRIED_RULE = ("Instrumentos de instrumentos_que_a_loja_nao_trabalha: diga só que a loja não trabalha com eles "
                    "e cite o que temos (categorias_com_produtos). Nunca fale em categoria, seção ou catálogo vazio, "
                    "nem em \"no momento\" ou \"sem estoque\" para eles.")


def not_carried(query: str) -> str | None:
    """The category description when the customer asks for an instrument the store does not carry
    (e.g. "violino" -> "Violinos, violas, violoncelos e contrabaixos acústicos")."""
    words = set(re.findall(r"[a-z]{4,}", _norm(query)))
    listed = {p["category_id"] for p in _db()["products"].values()}
    for k, c in _db()["categories"].items():
        if k in listed:
            continue
        stems = {w.rstrip("s") for w in re.findall(r"[a-z]{4,}", _norm(c["description"] + " " + c["name"]))}
        stems -= {"outro", "instrumento", "madeira", "metai", "orquestrai", "acustico"}
        if any(w.rstrip("s") in stems for w in words):
            return c["description"]
    return None


def find_product(name_or_id: str) -> dict:
    """One product by id or name. Ambiguous names return up to 5 options to ask about (D-09)."""
    db = _db()
    key = str(name_or_id).strip()
    if key in db["products"]:
        return {"found": True, "product": _detail(db["products"][key])}
    tokens = _norm(key).split()
    hits = [p for p in db["products"].values() if all(t in _norm(p["name"]) for t in tokens)]
    if not hits:
        hits = [p for p in db["products"].values() if _matches(p, tokens, "")]
    if not hits:
        return {"found": False}
    if len(hits) == 1:
        p = hits[0]
        out = {"found": True, "product": _detail(p)}
        if not out["product"]["available"]:
            out["alternatives"] = alternatives(p)
        return out
    options = sorted((_price_view(p) for p in hits), key=lambda v: (not v["available"], final_price(v)))
    return {"found": True, "ambiguous": True, "options": options[:5],
            "instruction": "Mostre as opções e pergunte qual interessa ao cliente."}


def alternatives(p: dict, n: int = 3) -> list[dict]:
    """Up to n available products from the same category, closest in price (D-11, D-12)."""
    price = float(p["price_brl"])
    same = [q for q in _db()["products"].values()
            if q["category_id"] == p["category_id"] and q["product_id"] != p["product_id"]
            and situation(q) == "available"]
    same.sort(key=lambda q: abs(float(q["price_brl"]) - price))
    return [_price_view(q) for q in same[:n]]


def suggest_by_budget(query: str = "", category: str = "", budget: float | None = None) -> dict:
    """D-14..D-16. Never invents a budget; up to 3 options spread across the range; if nothing
    fits, the cheapest option of the category with its installment plan."""
    if budget is None:
        return {"needs": "budget",
                "instruction": "Pergunte em uma mensagem quanto o cliente quer investir e se está "
                               "começando ou já toca. Não invente um teto de preço."}
    pool = search_products(query, category, only_available=True, limit=1000)
    fits = [v for v in pool if final_price(v) <= budget]
    if not fits:
        if not pool:
            return {"fits_budget": False, "options": []}
        return {"fits_budget": False, "cheapest": pool[0],
                "instruction": "Diga que não há opção dentro do orçamento e mostre a mais barata com o parcelamento."}
    if len(fits) <= 3:
        picks = fits
    else:
        picks = [fits[0], fits[len(fits) // 2], fits[-1]]  # cheapest, middle, closest to the ceiling
    return {"fits_budget": True, "total_in_budget": len(fits), "options": picks}


def compare_products(first: str, second: str) -> dict:
    """D-17..D-19: both products resolved first; specs compared only when the category matches."""
    a, b = find_product(first), find_product(second)
    for label, r in (("primeiro", a), ("segundo", b)):
        if not r.get("found") or r.get("ambiguous"):
            return {"resolved": False, "which": label, "result": r}
    pa, pb = a["product"], b["product"]
    same_category = pa["category"] == pb["category"]
    out = {"resolved": True, "same_category": same_category, "products": [pa, pb]}
    if same_category:
        keys = sorted(set(pa["specs"]) & set(pb["specs"]))
        out["spec_differences"] = {k: [pa["specs"][k], pb["specs"][k]] for k in keys
                                   if pa["specs"][k] != pb["specs"][k]}
    out["instruction"] = ("Não eleja um melhor absoluto: oriente por perfil (começando x já toca) "
                          "usando só a descrição do catálogo.")
    return out


# ---------------------------------------------------------------- orders

_ORDER_KEY = re.compile(r"\s*(?:pedido\s*)?(?:n[ºo°.]*\s*)?#?\s*0*(\d+)\s*", re.I)


def order_key(order_id: str) -> str:
    """"007", "#7", "nº 7" and "Pedido 07" are all order 7, as a customer would write it."""
    m = _ORDER_KEY.fullmatch(str(order_id))
    return m.group(1) if m else str(order_id).strip()


def _order_exists(order_id: str, today: date | None = None) -> dict | None:
    """Orders placed after the simulated today do not exist yet (needed for --hoje 2026-02-22)."""
    o = _db()["orders"].get(order_key(order_id))
    if not o:
        return None
    if date.fromisoformat(o["order_date"]) > (today or clock.today()):
        return None
    return o


def _contact_matches(customer: dict, email_or_phone: str) -> bool:
    given = _norm(email_or_phone)
    if given and given == _norm(customer.get("email", "")):
        return True
    digits = "".join(ch for ch in given if ch.isdigit())
    phone = "".join(ch for ch in customer.get("phone", "") if ch.isdigit())
    return len(digits) >= 8 and phone[-8:] == digits[-8:]  # D-24: last 8 digits


def verify_owner(order_id: str, email_or_phone: str) -> str | None:
    """Customer id when the order exists and the contact matches, else None.
    The caller cannot tell "no such order" from "wrong contact" (D-10)."""
    o = _order_exists(order_id)
    if not o:
        return None
    c = _db()["customers"].get(o["customer_id"], {})
    return o["customer_id"] if _contact_matches(c, email_or_phone) else None


def order_owner(order_id: str) -> str | None:
    o = _order_exists(order_id)
    return o["customer_id"] if o else None


CANCEL_NEXT_STEP = "Se ainda quiser o produto, dá para fazer um novo pedido ou falar com a equipe."


def order_details(order_id: str) -> dict:
    """Order status for an ALREADY VERIFIED owner (identity is checked by emporio.identity)."""
    db = _db()
    o = _order_exists(order_id)
    if not o:
        return {"found": False}
    c = db["customers"].get(o["customer_id"], {})
    items = [{"product": db["products"][i["product_id"]]["name"], "quantity": int(i["quantity"])}
             for i in db["items"] if i["order_id"] == o["order_id"] and i["product_id"] in db["products"]]
    out = {
        "found": True,
        "order_id": int(o["order_id"]),
        "customer_first_name": c.get("name", "").split(" ")[0],
        "status": o["status"],
        "order_date": o["order_date"],
        "total_brl": float(o["total_brl"]),
        "payment_method": o["payment_method"],
        "tracking_code": o["tracking_code"] or None,
        "estimated_delivery": o["estimated_delivery"] or None,
        "items": items,
    }
    status = o["status"]
    if status == "pending":
        out["meaning"] = "Aguardando a confirmação do pagamento."
    elif status == "confirmed":
        out["meaning"] = "Pagamento confirmado, pedido em separação; ainda sem código de rastreio."
    elif status == "shipped":
        late = date.fromisoformat(o["estimated_delivery"]) < clock.today()
        out["late"] = late
        out["meaning"] = ("Enviado e com a previsão de entrega vencida: avise o atraso, passe o rastreio "
                          "e oriente contato com a equipe." if late else "Enviado, a caminho.")
    elif status == "delivered":
        out["meaning"] = "Entregue (data de recebimento considerada = previsão de entrega)."
    elif status == "cancelled":
        out["cancel_reason"] = o["notes"] or "Motivo não informado."
        out["next_step"] = CANCEL_NEXT_STEP
    return out
