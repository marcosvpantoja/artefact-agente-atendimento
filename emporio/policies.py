"""Policy retrieval over the store manual (data/politicas.txt, extracted from the PDF).

The manual is ~8 pages, so retrieval is section-level keyword scoring: transparent,
dependency-free and easy to audit. Swap for embeddings if the manual grows.
"""
from __future__ import annotations

import re
from functools import lru_cache

from .store import DATA, _norm

_STOP = set("de da do das dos a o as os e em um uma para por com que na no nas nos se ao ou meu minha".split())


@lru_cache(maxsize=1)
def _sections() -> list[tuple[str, str]]:
    text = (DATA / "politicas.txt").read_text(encoding="utf-8")
    text = re.sub(r"Empório da Música\s+Manual de Políticas e Procedimentos", "", text)
    text = re.sub(r"Página \d+", "", text)
    parts = re.split(r"\n\s*(?=\d{1,2}(?:\.\d)?\.?\s+[A-ZÀ-Ú])", text)
    out = []
    for p in parts:
        p = p.strip()
        m = re.match(r"(\d{1,2}(?:\.\d)?)\.?\s+(.+)", p)
        if m and len(p) > 40:
            out.append((f"{m.group(1)} {m.group(2).splitlines()[0].strip()}", re.sub(r"[ \t]+", " ", p)))
    return out


def lookup_policy(topic: str, k: int = 3) -> list[dict]:
    q = [t for t in re.findall(r"\w+", _norm(topic)) if t not in _STOP]
    scored = []
    for title, body in _sections():
        hay = _norm(title + " " + body)
        score = sum(hay.count(t) for t in q) + 3 * sum(t in _norm(title) for t in q)
        if score:
            scored.append((score, title, body))
    scored.sort(reverse=True)
    return [{"section": t, "text": b[:1800]} for _, t, b in scored[:k]]
