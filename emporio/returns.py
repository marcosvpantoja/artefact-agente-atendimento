"""Return / exchange / warranty eligibility (flow 6; decisions D-27, D-28, D-29).

Deadlines exactly as the policy manual defines them:
- 4.1 regret (devolução por arrependimento): 7 days from RECEIPT
- 4.3 exchange by preference (troca por outro modelo): 7 days from receipt
- 4.2 defect exchange at the store: 30 days from PURCHASE
- 8.1 legal warranty (CDC): 90 days from receipt
The data has no receipt date, so the estimated delivery date stands in for it (D-27) and
the answer says so.
"""
from __future__ import annotations

from datetime import date

from . import clock, store

REASONS = ("arrependimento", "defeito", "outro_modelo")
CONDITIONS = ("Produto na embalagem original, sem sinais de uso, com acessórios e manuais; "
              "itens personalizados, de 'venda final' e boquilhas não são aceitos (manual 4.4).")


def eligibility(order_id: str, reason: str | None, today: date | None = None) -> dict:
    """For an ALREADY VERIFIED order. Asks for the reason first when it is missing (D-29)."""
    today = today or clock.today()
    o = store.order_details(order_id)
    if not o.get("found"):
        return {"found": False}
    base = {"order_id": o["order_id"], "status": o["status"], "today": today.isoformat()}
    if o["status"] == "cancelled":
        return {**base, "answer": "Pedido cancelado: não há o que devolver.",
                "cancel_reason": o["cancel_reason"]}
    if o["status"] != "delivered":
        return {**base, "answer": "Ainda não entregue: o prazo conta a partir do recebimento. "
                                  "Antes do envio, o cancelamento pode ser pedido à equipe."}
    if reason not in REASONS:
        return {**base, "needs": "reason",
                "instruction": "Pergunte o motivo: desistiu da compra, veio com defeito ou quer outro modelo?"}

    purchase = date.fromisoformat(o["order_date"])
    receipt = date.fromisoformat(o["estimated_delivery"])
    since_receipt = (today - receipt).days
    since_purchase = (today - purchase).days
    out = {**base, "reason": reason, "purchase_date": purchase.isoformat(),
           "receipt_date_assumed": receipt.isoformat(),
           "assumption": "Data de recebimento considerada = previsão de entrega (diga isso ao cliente).",
           "days_since_receipt": since_receipt, "days_since_purchase": since_purchase,
           "conditions": CONDITIONS}
    prefix = (f"Considerando a previsão de entrega ({receipt:%d/%m/%Y}) como data de recebimento e a compra em "
              f"{purchase:%d/%m/%Y}: ")

    if reason in ("arrependimento", "outro_modelo"):
        ok = since_receipt <= 7
        out["within_7_days_of_receipt"] = ok
        if ok and reason == "arrependimento":
            out["answer"] = ("Pode devolver: reembolso na mesma forma de pagamento em até 10 dias úteis; "
                             "frete de devolução por conta da loja.")
        elif ok:
            out["answer"] = ("Pode trocar, se houver o modelo desejado; diferença de valor cobrada "
                             "ou devolvida.")
        else:
            out["answer"] = ("O prazo de 7 dias após o recebimento já passou. Se houver defeito, "
                             "valem as regras de defeito e garantia.")
        out["answer"] = prefix + out["answer"]
        return out

    # defect
    in_store = since_purchase <= 30
    legal = since_receipt <= 90
    out["within_30_days_of_purchase"] = in_store
    out["within_90_days_legal_warranty"] = legal
    if in_store:
        out["answer"] = "Troca por defeito direto com a loja (até 30 dias da compra)."
    elif legal:
        out["answer"] = ("Passou o prazo de troca direto na loja (30 dias da compra), mas a garantia legal "
                         "de 90 dias cobre: acionar o fabricante, e a loja pode intermediar.")
    else:
        out["answer"] = ("Fora da garantia legal; vale a garantia do fabricante conforme o certificado. "
                         "A equipe orienta.")
    out["answer"] = prefix + out["answer"]
    return out
