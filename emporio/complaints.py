"""Complaint log (flow 9; decision D-36). Manual 7.3: listen, register, forward; reply in 24 business hours.

The store has no ticketing system in the data, so complaints go to a local JSON Lines file
that stands in for it. In production this module is the integration point (CRM/helpdesk).
Recording only happens after the customer confirms the summary; that rule is enforced in
the graph (pending complaint in the state), not left to the model.
"""
from __future__ import annotations

import json
import os
from pathlib import Path

from . import clock

LOG = Path(os.environ.get("EMPORIO_COMPLAINTS", Path(__file__).resolve().parent.parent / "var" / "reclamacoes.jsonl"))
RETURN_TIME = "até 24 horas úteis"


def record(name: str, problem: str, order_id: str | None = None) -> dict:
    entry = {"registered_at": clock.now().isoformat(timespec="minutes"), "name": name.strip(),
             "order_id": (order_id or "").strip() or None, "problem": problem.strip()}
    LOG.parent.mkdir(parents=True, exist_ok=True)
    with open(LOG, "a", encoding="utf-8") as f:
        f.write(json.dumps(entry, ensure_ascii=False) + "\n")
    with open(LOG, encoding="utf-8") as f:
        protocol = sum(1 for _ in f)
    return {"registered": True, "protocol": f"REC-{protocol:04d}", "return_time": RETURN_TIME, **entry}
