"""Data layer: loads the store CSVs and exposes the queries the agent's tools need.

All business rules that touch money live here (not in the prompt), so the LLM
never has to do arithmetic or guess prices.
"""
from __future__ import annotations

import csv
import json
import unicodedata
from datetime import date, datetime
from functools import lru_cache
from pathlib import Path

DATA = Path(__file__).resolve().parent.parent / "data"
PIX_DISCOUNT = 0.05  # policy manual, section 3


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


def _price_view(p: dict) -> dict:
    db = _db()
    list_price = float(p["price_brl"])
    promo = db["promos"].get(p["product_id"])
    out = {
        "product_id": int(p["product_id"]),
        "name": p["name"],
        "category": db["categories"][p["category_id"]]["name"],
        "status": p["status"],
        "stock_quantity": int(p["stock_quantity"]),
        "list_price_brl": list_price,
    }
    if promo:
        pct = float(promo["discount_percent"])
        out["promotion"] = {
            "name": promo["description"],
            "discount_percent": pct,
            "price_brl": round(list_price * (1 - pct / 100), 2),
        }
        out["pix_price_brl"] = None  # PIX 5% is not cumulative with promotions
        out["pix_note"] = "PIX discount does not apply to already-promotional prices."
    else:
        out["pix_price_brl"] = round(list_price * (1 - PIX_DISCOUNT), 2)
    if p["status"] != "active" or int(p["stock_quantity"]) == 0:
        out["available"] = False
    else:
        out["available"] = True
    return out


def search_products(query: str = "", category: str = "", max_price: float | None = None,
                    min_price: float | None = None, only_available: bool = True,
                    limit: int = 8) -> list[dict]:
    """Keyword search over name/description/category. Every token must match."""
    db = _db()
    tokens = [t for t in _norm(query).split() if t]
    cat = _norm(category)
    results = []
    for p in db["products"].values():
        cname = db["categories"][p["category_id"]]["name"]
        hay = _norm(" ".join([p["name"], p["description"], cname, p["specs"]]))
        if tokens and not all(t in hay for t in tokens):
            continue
        if cat and cat not in _norm(cname):
            continue
        v = _price_view(p)
        eff = v.get("promotion", {}).get("price_brl", v["list_price_brl"])
        if max_price is not None and eff > max_price:
            continue
        if min_price is not None and eff < min_price:
            continue
        if only_available and not v["available"]:
            continue
        results.append(v)
    results.sort(key=lambda v: v.get("promotion", {}).get("price_brl", v["list_price_brl"]))
    return results[:limit]


def get_product(name_or_id: str) -> dict | list[dict] | None:
    """Exact id, else name match. Returns a list when the name is ambiguous."""
    db = _db()
    key = name_or_id.strip()
    if key in db["products"]:
        p = db["products"][key]
        return {**_price_view(p), "description": p["description"], "specs": json.loads(p["specs"] or "{}")}
    tokens = _norm(key).split()
    hits = [p for p in db["products"].values() if all(t in _norm(p["name"]) for t in tokens)]
    if not hits:
        return None
    if len(hits) == 1:
        p = hits[0]
        return {**_price_view(p), "description": p["description"], "specs": json.loads(p["specs"] or "{}")}
    return [_price_view(p) for p in hits[:6]]


def get_order_status(order_id: str, email_or_phone: str) -> dict:
    """Order lookup. The customer must prove ownership (email or phone) first."""
    db = _db()
    o = db["orders"].get(str(order_id).strip().lstrip("#"))
    if not o:
        return {"found": False, "reason": "order_not_found"}
    c = db["customers"].get(o["customer_id"], {})
    given = _norm(email_or_phone)
    digits = "".join(ch for ch in given if ch.isdigit())
    ok = given == _norm(c.get("email", "")) or (
        len(digits) >= 8 and digits[-8:] == "".join(ch for ch in c.get("phone", "") if ch.isdigit())[-8:])
    if not ok:
        return {"found": False, "reason": "verification_failed"}
    items = [{"product": db["products"][i["product_id"]]["name"], "quantity": int(i["quantity"])}
             for i in db["items"] if i["order_id"] == o["order_id"] and i["product_id"] in db["products"]]
    return {
        "found": True,
        "order_id": int(o["order_id"]),
        "customer_first_name": c.get("name", "").split(" ")[0],
        "status": o["status"],
        "order_date": o["order_date"],
        "total_brl": float(o["total_brl"]),
        "payment_method": o["payment_method"],
        "tracking_code": o["tracking_code"] or None,
        "estimated_delivery": o["estimated_delivery"] or None,
        "notes": o["notes"] or None,
        "items": items,
    }


def return_eligibility(order_id: str, email_or_phone: str, today: str | None = None) -> dict:
    """Applies the 7-day regret window (policy 4.1) to a verified order.

    The window counts from RECEIPT; the data only has estimated_delivery, so we use
    it as a proxy for the receipt date and say so.
    """
    o = get_order_status(order_id, email_or_phone)
    if not o.get("found"):
        return o
    today_d = date.fromisoformat(today) if today else date.today()
    out = {"order_id": o["order_id"], "status": o["status"]}
    if o["status"] in ("cancelled",):
        return {**out, "eligible": False, "reason": "order already cancelled"}
    if o["status"] in ("pending", "confirmed", "shipped"):
        return {**out, "eligible": None,
                "reason": "not delivered yet; the 7-day window starts at receipt. "
                          "Before shipping the customer can ask for cancellation."}
    recv = datetime.strptime(o["estimated_delivery"], "%Y-%m-%d").date()
    days = (today_d - recv).days
    return {**out, "eligible": days <= 7, "days_since_delivery_estimate": days,
            "assumption": "receipt date approximated by estimated_delivery",
            "window_days": 7,
            "defect_window_days": 30, "legal_warranty_days": 90}
