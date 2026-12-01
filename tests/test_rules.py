"""Identity gate, return deadlines, opening hours and complaint log (pure Python, no model)."""
from datetime import date

import pytest

from emporio import clock, complaints, identity, returns, store_info


@pytest.fixture(autouse=True)
def default_now(monkeypatch, tmp_path):
    monkeypatch.setenv("EMPORIO_NOW", clock.DEFAULT_NOW)
    monkeypatch.setattr(complaints, "LOG", tmp_path / "reclamacoes.jsonl")


# --- identity (D-10, D-24 to D-26) ------------------------------------------

def test_identity_confirmed_then_reused_for_same_customer():
    g = identity.Gate()
    assert g.check("7", "leticia.rocha@jmail.com")["ok"]
    assert g.confirmed_customer == "14"
    assert g.check("7", None)["ok"]  # no need to ask again


def test_identity_required_for_another_customers_order():
    g = identity.Gate()
    g.check("7", "leticia.rocha@jmail.com")
    assert g.check("1", None)["needs"] == "email_or_phone"


def test_three_failures_block_the_whole_conversation():
    g = identity.Gate()
    r1 = g.check("3", "a@x.com")
    r2 = g.check("999", "b@x.com")  # unknown order: same message as wrong contact
    assert r1["message"] == r2["message"] == identity.GENERIC_FAILURE
    assert g.check("5", "c@x.com")["blocked"]
    assert g.check("7", "leticia.rocha@jmail.com")["blocked"]  # even with correct data


def test_gate_round_trips_through_plain_dict():
    g = identity.Gate(confirmed_customer="14", failed_attempts=1)
    assert identity.Gate.from_dict(g.to_dict()) == g


# --- returns (D-27 to D-29) -------------------------------------------------

def test_reason_is_asked_when_missing():
    assert returns.eligibility("7", None)["needs"] == "reason"


def test_order7_defect_three_deadlines_on_default_date():
    r = returns.eligibility("7", "defeito")
    assert r["days_since_purchase"] == 50 and r["days_since_receipt"] == 36
    assert r["within_30_days_of_purchase"] is False
    assert r["within_90_days_legal_warranty"] is True
    assert r["receipt_date_assumed"] == "2026-02-17"


def test_order7_regret_closed_on_default_date():
    assert returns.eligibility("7", "arrependimento")["within_7_days_of_receipt"] is False


def test_order7_regret_open_on_2026_02_22():
    r = returns.eligibility("7", "arrependimento", today=date(2026, 2, 22))
    assert r["within_7_days_of_receipt"] is True and "10 dias úteis" in r["answer"]


def test_defect_window_counts_from_purchase_not_receipt():
    # 2026-03-04: 29 days after purchase (03/02) but only 15 after receipt
    r = returns.eligibility("7", "defeito", today=date(2026, 3, 4))
    assert r["within_30_days_of_purchase"] is True
    r = returns.eligibility("7", "defeito", today=date(2026, 3, 6))  # 31 days after purchase
    assert r["within_30_days_of_purchase"] is False


def test_not_delivered_and_cancelled_orders():
    assert "Ainda não entregue" in returns.eligibility("8", "arrependimento")["answer"]
    assert "cancelado" in returns.eligibility("17", "arrependimento")["answer"]


# --- opening hours (D-34, D-35) ---------------------------------------------

@pytest.mark.parametrize("now,open_now,reopens", [
    ("2026-03-25T10:00", True, None),             # Wednesday morning
    ("2026-03-25T20:00", False, "amanhã às 9h"),  # Wednesday night
    ("2026-03-28T14:00", False, "segunda às 9h"),  # Saturday afternoon
    ("2026-03-29T10:00", False, "amanhã às 9h"),  # Sunday
    ("2026-03-25T07:00", False, "hoje às 9h"),
])
def test_opening_status(now, open_now, reopens):
    s = store_info.opening_status(clock.parse(now))
    assert s["open_now"] is open_now
    assert s.get("reopens") == reopens


def test_store_info_has_full_address_and_both_contacts():
    i = store_info.store_info()
    assert "Rua 14 de Maio, 3200" in i["address"]
    assert i["whatsapp"] == "(67) 3321-4500" and i["phone"] == "(67) 3341-4444"


# --- complaints (D-36) ------------------------------------------------------

def test_complaint_is_recorded_with_protocol():
    r = complaints.record("Letícia", "Ukulele chegou com a tampa rachada", "7")
    assert r["registered"] and r["protocol"] == "REC-0001"
    assert complaints.LOG.read_text(encoding="utf-8").count("\n") == 1
