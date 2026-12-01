"""Rule tests: pure Python, no model, no framework (camada 1 de docs/05-qualidade.md)."""
from datetime import date

import pytest

from emporio import clock, policies, store


@pytest.fixture(autouse=True)
def default_now(monkeypatch):
    monkeypatch.setenv("EMPORIO_NOW", clock.DEFAULT_NOW)


# --- prices and promotions -------------------------------------------------

def test_takamine_price_pix_and_installments():
    p = store.find_product("Takamine GD20")["product"]
    assert p["list_price_brl"] == 2199.0
    assert p["pix_price_brl"] == 2089.05  # 5% off, no active promotion
    assert p["card"] == {"installments": 12, "installment_value_brl": 183.25}


def test_pix_not_cumulative_with_active_promotion():
    p = store.find_product("Crafter HT-100")["product"]
    assert p["promotion"]["discount_percent"] == 18
    assert p["promotion"]["price_brl"] == 1967.18
    assert p["pix_price_brl"] is None


def test_inactive_promotions_are_ignored():
    assert "promotion" not in store.find_product("102")["product"]


@pytest.mark.parametrize("total,expected", [(40, 1), (150, 3), (400, 5), (1200, 12)])
def test_installment_tiers(total, expected):
    assert store.max_installments(total)["installments"] == expected


# --- product situation (D-11 to D-13) ---------------------------------------

def test_out_of_stock_is_reported_with_price_and_alternatives():
    r = store.find_product("Giannini GF-3D")
    assert r["product"]["situation"] == "out_of_stock"
    assert r["product"]["list_price_brl"] > 0
    assert 1 <= len(r["alternatives"]) <= 3
    assert all(a["available"] for a in r["alternatives"])


def test_discontinued_with_stock_is_not_for_sale():
    p = store.find_product("Ibanez Bass 2X")["product"]
    assert p["situation"] == "discontinued" and not p["available"]


def test_coming_soon_with_stock_is_not_for_sale():
    p = store.find_product("Kala KA-ABP-CTG")["product"]
    assert p["situation"] == "coming_soon" and not p["available"]
    assert "price_note" in p


def test_vague_question_returns_up_to_five_options():
    r = store.find_product("violão")
    assert r["ambiguous"] and 2 <= len(r["options"]) <= 5


def test_search_includes_unavailable_products():
    names = [r["name"] for r in store.search_products("Giannini GF-3D")]
    assert any("GF-3D" in n for n in names)


# --- budget suggestions (D-14 to D-16) --------------------------------------

def test_no_budget_means_ask_instead_of_inventing_one():
    assert store.suggest_by_budget("violão")["needs"] == "budget"


def test_budget_gives_three_spread_options_within_budget():
    r = store.suggest_by_budget("violão", budget=1000)
    prices = [store.final_price(o) for o in r["options"]]
    assert r["fits_budget"] and len(prices) == 3
    assert prices == sorted(prices) and max(prices) <= 1000 and len(set(prices)) == 3


def test_nothing_fits_returns_cheapest_with_installments():
    r = store.suggest_by_budget("guitarra", budget=300)
    assert not r["fits_budget"] and r["cheapest"]["card"]["installments"] > 1


# --- comparison (D-17 to D-19) ----------------------------------------------

def test_compare_same_category_lists_spec_differences():
    r = store.compare_products("Yamaha C40", "Yamaha C70")
    assert r["resolved"] and r["same_category"] and "top" in r["spec_differences"]


def test_compare_vague_product_is_not_resolved():
    assert not store.compare_products("Yamaha", "Yamaha C70")["resolved"]


# --- orders -----------------------------------------------------------------

def test_wrong_contact_and_missing_order_look_the_same():
    assert store.verify_owner("1", "wrong@x.com") is None
    assert store.verify_owner("999", "wrong@x.com") is None


def test_phone_matches_by_last_eight_digits():
    assert store.verify_owner("7", "67 99789-0123") == "14"


def test_late_shipment_is_flagged():
    assert store.order_details("8")["late"] is True


def test_not_late_before_estimated_delivery(monkeypatch):
    monkeypatch.setenv("EMPORIO_NOW", "2026-02-22")
    assert store.order_details("8")["late"] is False


def test_orders_after_simulated_today_do_not_exist(monkeypatch):
    monkeypatch.setenv("EMPORIO_NOW", "2026-02-22")
    assert store.order_owner("12") is None  # placed on 2026-03-10


def test_cancelled_order_shows_reason_and_next_step():
    o = store.order_details("20")
    assert "Endereço" in o["cancel_reason"] and o["next_step"]


# --- policy retrieval (kept as a disabled alternative, D-31) ----------------

def test_policy_retrieval_finds_return_rules():
    titles = [s["section"] for s in policies.lookup_policy("arrependimento devolução")]
    assert any("Arrependimento" in t for t in titles)
