"""Status lines shown outside the chat bubbles when something goes wrong (D-60).

graph.py records what happened (kind + code); the interfaces turn it into a short line here,
so the customer sees a clear status and Téo's bubbles only ever carry Téo's words.
"""
from __future__ import annotations

TEXT = {
    "pt-BR": {
        "rate_limit": "Muitas mensagens por minuto · aguardando o limite do modelo {model}",
        "fallback_daily": "Cota diária de {main} esgotada · respondendo com o modelo reserva {model}",
        "fallback_minute": "{main} no limite por minuto · esta resposta veio do modelo reserva {model}",
        "on_reserve": "Usando o modelo reserva {model} · a cota do modelo principal renova às 5h (Brasília)",
        "quota": "Téo não conseguiu responder · cota gratuita de todos os modelos esgotada. Fale com a equipe no WhatsApp (67) 3321-4500",
        "model_error": "Téo não conseguiu responder · erro no modelo de IA ({error}). Tente de novo em instantes",
    },
    "en": {
        "rate_limit": "Too many messages per minute · waiting for the {model} limit",
        "fallback_daily": "{main} daily quota used up · answering with the reserve model {model}",
        "fallback_minute": "{main} hit its per-minute limit · this reply came from the reserve model {model}",
        "on_reserve": "Using the reserve model {model} · the main model's quota resets at 5 a.m. (Brasília)",
        "quota": "Téo could not answer · the free quota of every model is used up. Reach the team on WhatsApp (67) 3321-4500",
        "model_error": "Téo could not answer · AI model error ({error}). Please try again shortly",
    },
    "es": {
        "rate_limit": "Demasiados mensajes por minuto · esperando el límite del modelo {model}",
        "fallback_daily": "Cuota diaria de {main} agotada · respondiendo con el modelo de reserva {model}",
        "fallback_minute": "{main} en el límite por minuto · esta respuesta vino del modelo de reserva {model}",
        "on_reserve": "Usando el modelo de reserva {model} · la cuota del modelo principal se renueva a las 5 h (Brasilia)",
        "quota": "Téo no pudo responder · la cuota gratuita de todos los modelos se agotó. Habla con el equipo por WhatsApp (67) 3321-4500",
        "model_error": "Téo no pudo responder · error del modelo de IA ({error}). Inténtalo de nuevo en un momento",
    },
}


def text(n: dict, lang: str = "pt-BR") -> str:
    code = n["code"]
    if code == "fallback":
        code = "fallback_daily" if n.get("daily") else "fallback_minute"
    return TEXT.get(lang, TEXT["pt-BR"])[code].format(model=n.get("model", ""), main=n.get("main", ""),
                                                       error=n.get("error", ""))
