"""Store address, contacts and opening hours (flow 8; decisions D-32 to D-35).

Contact data comes from the policy manual, which contradicts itself: section 1.2 lists
(67) 3341-4444 as "phone / WhatsApp", section 7 says the WhatsApp channel is
(67) 3321-4500. We use the channel-specific section for WhatsApp (D-32). The e-mail
appears with an accent in one place; we use the valid spelling (D-33).
"""
from __future__ import annotations

from datetime import datetime, time, timedelta

from . import clock

ADDRESS = "Rua 14 de Maio, 3200 — Centro, Campo Grande/MS, CEP 79202-333"
PHONE = "(67) 3341-4444"
WHATSAPP = "(67) 3321-4500"
EMAIL = "contato@emporiodamusica.com.br"
HOURS_TEXT = "Segunda a sexta, 9h às 18h; sábado, 9h às 13h; domingo e feriados, fechado."

# weekday() -> (open, close); Sunday closed. Holidays are not in the manual (known limitation).
HOURS = {0: (time(9), time(18)), 1: (time(9), time(18)), 2: (time(9), time(18)),
         3: (time(9), time(18)), 4: (time(9), time(18)), 5: (time(9), time(13))}
WEEKDAYS = ["segunda", "terça", "quarta", "quinta", "sexta", "sábado", "domingo"]


def next_opening(now: datetime) -> datetime:
    for add in range(0, 8):
        day = (now + timedelta(days=add)).date()
        slot = HOURS.get(day.weekday())
        if not slot:
            continue
        start = datetime.combine(day, slot[0])
        if start > now:
            return start
    raise RuntimeError("no opening found")  # unreachable with the table above


def opening_status(now: datetime | None = None) -> dict:
    now = now or clock.now()
    slot = HOURS.get(now.weekday())
    if slot and slot[0] <= now.time() < slot[1]:
        return {"open_now": True, "closes_at": slot[1].strftime("%H:%M")}
    nxt = next_opening(now)
    days = (nxt.date() - now.date()).days
    when = "hoje" if days == 0 else "amanhã" if days == 1 else WEEKDAYS[nxt.weekday()]
    return {"open_now": False, "reopens": f"{when} às {nxt.hour}h"}


def store_info(now: datetime | None = None) -> dict:
    now = now or clock.now()
    return {"address": ADDRESS, "hours": HOURS_TEXT, "phone": PHONE, "whatsapp": WHATSAPP,
            "email": EMAIL, "now": now.strftime("%Y-%m-%d %H:%M"),
            "weekday": WEEKDAYS[now.weekday()], **opening_status(now),
            "note": "O manual não lista feriados: o horário considera só o dia da semana."}
