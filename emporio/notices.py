"""Status lines shown outside the chat bubbles when something goes wrong (D-60).

graph.py records what happened (kind + code); the interfaces turn it into a short line here,
so the customer sees a clear status and Téo's bubbles only ever carry Téo's words.
Each line = (label, detail), shown as: label · state icon · detail. The conversation's date and
time appear once, at the top, above the first message (time_line).
"""
from __future__ import annotations

import html
from datetime import datetime

TEXT = {
    "pt-BR": {
        "rate_limit": ("Aguardando", "Muitas mensagens por minuto · esperando o limite do modelo {model}"),
        "fallback_daily": ("Modelo reserva ativo", "{main} sem cota hoje · respondendo com {model}"),
        "fallback_minute": ("Modelo reserva", "{main} não respondeu a tempo · esta resposta veio de {model}"),
        "fallback_busy": ("Modelo reserva", "{main} no limite por minuto · esta resposta veio de {model}"),
        "on_reserve": ("Modelo reserva ativo", "Respondendo com {model} · cota principal renova às 5h"),
        "quota": ("Sem resposta", "Cota gratuita de todos os modelos esgotada · fale com a equipe no WhatsApp (67) 3321-4500"),
        "model_error": ("Sem resposta", "Erro no modelo de IA ({error}) · tente de novo em instantes"),
    },
    "en": {
        "rate_limit": ("Waiting", "Too many messages per minute · waiting for the {model} limit"),
        "fallback_daily": ("Reserve model on", "{main} out of quota today · answering with {model}"),
        "fallback_minute": ("Reserve model", "{main} did not answer in time · this reply came from {model}"),
        "fallback_busy": ("Reserve model", "{main} hit its per-minute limit · this reply came from {model}"),
        "on_reserve": ("Reserve model on", "Answering with {model} · main quota resets at 5 a.m."),
        "quota": ("No reply", "Free quota of every model used up · reach the team on WhatsApp (67) 3321-4500"),
        "model_error": ("No reply", "AI model error ({error}) · please try again shortly"),
    },
    "es": {
        "rate_limit": ("Esperando", "Demasiados mensajes por minuto · esperando el límite del modelo {model}"),
        "fallback_daily": ("Modelo de reserva activo", "{main} sin cuota hoy · respondiendo con {model}"),
        "fallback_minute": ("Modelo de reserva", "{main} no respondió a tiempo · esta respuesta vino de {model}"),
        "fallback_busy": ("Modelo de reserva", "{main} llegó a su límite por minuto · esta respuesta vino de {model}"),
        "on_reserve": ("Modelo de reserva activo", "Respondiendo con {model} · la cuota principal se renueva a las 5 h"),
        "quota": ("Sin respuesta", "Cuota gratuita de todos los modelos agotada · habla con el equipo por WhatsApp (67) 3321-4500"),
        "model_error": ("Sin respuesta", "Error del modelo de IA ({error}) · inténtalo de nuevo en un momento"),
    },
}


def parts(n: dict, lang: str = "pt-BR") -> tuple[str, str]:
    code = n["code"]
    if code == "fallback":
        code = ("fallback_daily" if n.get("daily") else
                "fallback_busy" if n.get("reason") == "busy" else "fallback_minute")
    label, detail = TEXT.get(lang, TEXT["pt-BR"])[code]
    return label, detail.format(model=n.get("model", ""), main=n.get("main", ""), error=n.get("error", ""))


def text(n: dict, lang: str = "pt-BR") -> str:
    """Plain line for the command line: "Label · detail"."""
    return " · ".join(parts(n, lang))


def html_line(n: dict, lang: str = "pt-BR") -> str:
    """The .teo-notice component of the design system (docs/brand/design-system)."""
    label, detail = (html.escape(x) for x in parts(n, lang))
    return (f'<div class="teo-notice teo-notice--{n["kind"]}" role="status"><span>{label}</span>'
            f'<i class="teo-notice__icon" aria-hidden="true"></i><span class="teo-notice__text">{detail}</span></div>')


MONTHS = {"pt-BR": "jan. fev. mar. abr. mai. jun. jul. ago. set. out. nov. dez.".split(),
          "en": "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split(),
          "es": "ene. feb. mar. abr. may. jun. jul. ago. sept. oct. nov. dic.".split()}


def when(dt: datetime, lang: str = "pt-BR") -> str:
    """'25 de mar. de 2026, 10:00' in the conversation's (simulated) date and time."""
    m = MONTHS.get(lang, MONTHS["pt-BR"])[dt.month - 1]
    if lang == "en":
        return f"{m} {dt.day}, {dt.year}, {dt:%H:%M}"
    if lang == "es":
        return f"{dt.day} {m} {dt.year}, {dt:%H:%M}"
    return f"{dt.day} de {m} de {dt.year}, {dt:%H:%M}"


def time_line(dt: datetime, lang: str = "pt-BR") -> str:
    """The date and time once, at the top of the conversation (.teo-notice--time)."""
    return f'<div class="teo-notice teo-notice--time"><span>{html.escape(when(dt, lang))}</span></div>'


TOOLS_LABEL = {"pt-BR": "Ferramentas consultadas", "en": "Tools checked", "es": "Herramientas consultadas"}


def _call_text(c: dict) -> str:
    args = ", ".join(str(v) for v in (c.get("args") or {}).values() if v not in ("", None))
    return f"{c['name']}({args})" if args else c["name"]


def tools_line(calls: list[dict], lang: str = "pt-BR") -> str:
    """Tools Téo checked for this reply, in the status-line pattern, above his bubbles (D-62)."""
    detail = html.escape(" · ".join(_call_text(c) for c in calls))
    return (f'<div class="teo-notice teo-notice--tools" role="status"><span>{TOOLS_LABEL.get(lang, TOOLS_LABEL["pt-BR"])}</span>'
            f'<i class="teo-notice__icon" aria-hidden="true"></i><span class="teo-notice__text">{detail}</span></div>')
