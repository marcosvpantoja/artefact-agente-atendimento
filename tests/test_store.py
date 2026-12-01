from emporio import policies, store


def test_takamine_price_and_pix():
    p = store.get_product("Takamine GD20")
    assert p["list_price_brl"] == 2199.0
    assert p["pix_price_brl"] == 2089.05  # 5% off, no active promotion


def test_pix_not_cumulative_with_active_promotion():
    # product 127 has an ACTIVE promotion (promotion_id 12)
    p = store.get_product("127")
    assert "promotion" in p and p["pix_price_brl"] is None


def test_inactive_promotions_are_ignored():
    p = store.get_product("102")  # only an inactive Black Friday promo
    assert "promotion" not in p


def test_search_respects_budget_and_availability():
    for r in store.search_products("violao", max_price=1000):
        assert r["available"]
        assert r.get("promotion", {}).get("price_brl", r["list_price_brl"]) <= 1000


def test_order_requires_verification():
    assert store.get_order_status("1", "wrong@x.com")["reason"] == "verification_failed"
    assert store.get_order_status("999", "x")["reason"] == "order_not_found"


def test_policy_retrieval_finds_return_rules():
    titles = [s["section"] for s in policies.lookup_policy("arrependimento devolução")]
    assert any("Arrependimento" in t for t in titles)
