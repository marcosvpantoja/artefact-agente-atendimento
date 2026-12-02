"""Status lines shown outside the chat bubbles when something goes wrong (D-60).

graph.py records what happened (kind + code); the interfaces turn it into a short line here,
so the customer sees a clear status and Téo's bubbles only ever carry Téo's words.
Each line = (label, detail), shown as: label · state icon · detail · time.
"""
from __future__ import annotations

import html
import time

TEXT = {
    "pt-BR": {
        "rate_limit": ("Aguardando", "Muitas mensagens por minuto · esperando o limite do modelo {model}"),
        "fallback_daily": ("Modelo reserva ativo", "{main} sem cota hoje · respondendo com {model}"),
        "fallback_minute": ("Modelo reserva", "{main} no limite por minuto · esta resposta veio de {model}"),
        "on_reserve": ("Modelo reserva ativo", "Respondendo com {model} · a cota do modelo principal renova às 5h (Brasília)"),
        "quota": ("Sem resposta", "Cota gratuita de todos os modelos esgotada · fale com a equipe no WhatsApp (67) 3321-4500"),
        "model_error": ("Sem resposta", "Erro no modelo de IA ({error}) · tente de novo em instantes"),
    },
    "en": {
        "rate_limit": ("Waiting", "Too many messages per minute · waiting for the {model} limit"),
        "fallback_daily": ("Reserve model on", "{main} out of quota today · answering with {model}"),
        "fallback_minute": ("Reserve model", "{main} hit its per-minute limit · this reply came from {model}"),
        "on_reserve": ("Reserve model on", "Answering with {model} · the main model's quota resets at 5 a.m. (Brasília)"),
        "quota": ("No reply", "Free quota of every model used up · reach the team on WhatsApp (67) 3321-4500"),
        "model_error": ("No reply", "AI model error ({error}) · please try again shortly"),
    },
    "es": {
        "rate_limit": ("Esperando", "Demasiados mensajes por minuto · esperando el límite del modelo {model}"),
        "fallback_daily": ("Modelo de reserva activo", "{main} sin cuota hoy · respondiendo con {model}"),
        "fallback_minute": ("Modelo de reserva", "{main} en el límite por minuto · esta respuesta vino de {model}"),
        "on_reserve": ("Modelo de reserva activo", "Respondiendo con {model} · la cuota del modelo principal se renueva a las 5 h (Brasilia)"),
        "quota": ("Sin respuesta", "Cuota gratuita de todos los modelos agotada · habla con el equipo por WhatsApp (67) 3321-4500"),
        "model_error": ("Sin respuesta", "Error del modelo de IA ({error}) · inténtalo de nuevo en un momento"),
    },
}


def parts(n: dict, lang: str = "pt-BR") -> tuple[str, str]:
    code = n["code"]
    if code == "fallback":
        code = "fallback_daily" if n.get("daily") else "fallback_minute"
    label, detail = TEXT.get(lang, TEXT["pt-BR"])[code]
    return label, detail.format(model=n.get("model", ""), main=n.get("main", ""), error=n.get("error", ""))


def text(n: dict, lang: str = "pt-BR") -> str:
    """Plain line for the command line: "Label · detail"."""
    return " · ".join(parts(n, lang))


def html_line(n: dict, lang: str = "pt-BR") -> str:
    """The .teo-notice component of the design system (docs/brand/design-system)."""
    label, detail = (html.escape(x) for x in parts(n, lang))
    return (f'<div class="teo-notice teo-notice--{n["kind"]}" role="status"><span>{label}</span>'
            f'<i class="teo-notice__icon" aria-hidden="true"></i><span class="teo-notice__text">{detail}</span>'
            f'<span>{time.strftime("%H:%M")}</span></div>')
