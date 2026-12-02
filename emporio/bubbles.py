"""Splits one reply into WhatsApp-style messages (D-55).

The model writes each message separated by a blank line; the split is done here, in code, so
the interface does not depend on the model following a special marker. A list stays in one
message with the sentence that introduces it, and long replies are capped at MAX messages.
"""
from __future__ import annotations

import re

MAX = 4
_LIST_ITEM = re.compile(r"^\s*([-•*]|\d+[.)])\s")


def _price_lines(previous: str, current: str) -> bool:
    """Product lines written without a list marker ("Name: R$ ...") stay together."""
    last = previous.splitlines()[-1]
    return "R$" in last and "R$" in current and "?" not in current and len(current) < 220


def split_messages(text: str) -> list[str]:
    chunks = [c.strip() for c in re.split(r"\n\s*\n", text or "") if c.strip()]
    out: list[str] = []
    for c in chunks:
        if out and (_LIST_ITEM.match(c) or out[-1].rstrip().endswith(":") or _price_lines(out[-1], c)):
            out[-1] += "\n" + c  # keep a list together with its introduction
        else:
            out.append(c)
    if len(out) > MAX:
        out = out[:MAX - 1] + ["\n\n".join(out[MAX - 1:])]
    # Each bubble starts with a capital letter, as a person types it ("poxa, Ana" from a reserve model).
    return [m[0].upper() + m[1:] if m[0].islower() else m for m in out]
