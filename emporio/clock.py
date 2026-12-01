"""Simulated "now" for the agent (decisions D-20, D-35).

The store data is fictional and dated Oct/2025-Mar/2026. Using the real clock would make
every order look late and every return window closed, so the agent lives at a fixed,
configurable moment. Default: Wednesday 2026-03-25 10:00.

Override with the CLI flag `--hoje` or the EMPORIO_NOW environment variable
(ISO format: "2026-02-22" or "2026-03-25T20:00").
"""
from __future__ import annotations

import os
from datetime import date, datetime

DEFAULT_NOW = "2026-03-25T10:00"


def parse(value: str) -> datetime:
    value = value.strip()
    if "T" not in value and " " not in value:
        value += "T10:00"
    return datetime.fromisoformat(value.replace(" ", "T"))


def now() -> datetime:
    return parse(os.environ.get("EMPORIO_NOW", DEFAULT_NOW))


def today() -> date:
    return now().date()


def set_now(value: str) -> None:
    parse(value)  # validate before storing
    os.environ["EMPORIO_NOW"] = value
