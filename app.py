"""Web chat for Téo (Gradio): only the chat, full screen, in the brand colors (docs/brand).

    python app.py                       # provider from .env / EMPORIO_PROVIDER (default gemini, D-54)

Minimal by design (D-56). Scenario settings live in the link instead of the screen:
    ?data=2026-02-22            simulated date (or 2026-03-25T20:00 with time; default 2026-03-25 10h)
    ?idioma=en                  interface and reply language: pt-BR (default), en, es
    ?ferramentas=1              show which tools Téo consulted under each reply (also in the ⚙ settings panel)
Each browser tab is its own conversation; reloading the page starts a new one.
"""
from __future__ import annotations

import base64
import json
import os
import threading
import time
import uuid
from pathlib import Path

import gradio as gr
from langgraph.checkpoint.memory import InMemorySaver

from emporio import clock, notices
from emporio.graph import Teo, build
from emporio.models import MODEL, PROVIDER, active_model

ROOT = Path(__file__).resolve().parent
LOGOS = ROOT / "docs" / "brand" / "logos"
AVATAR = str(LOGOS / "teo-avatar.svg")
MAX_MESSAGES = int(os.environ.get("EMPORIO_MAX_MESSAGES", "30"))  # abuse guard for the public link

GRAPH = build(InMemorySaver())
LOCK = threading.Lock()  # the simulated clock is process-wide: one reply at a time

TYPING = '<span class="teo-typing" role="status" aria-label="…"><i></i><i></i><i></i></span>'  # .teo-typing

T = {
    "pt-BR": {"placeholder": "Escreva sua mensagem…", "typing": TYPING,
              "tools_title": "Ferramentas consultadas", "settings": "Configurações",
              "show_tools": "Mostrar consultas do Téo",
              "show_tools_info": "Mostra, acima de cada resposta, o que ele consultou na loja: produtos, pedidos ou regras.",
              "dark": "Tema escuro", "dark_info": "Fundo escuro na tela. A escolha fica salva neste navegador.",
              "restart": "Nova conversa", "restart_info": "Apaga esta conversa e começa outra do zero.",
              "limit": "Esta conversa chegou ao limite da demonstração. Recarregue a página para começar outra.",
              "empty": "Oi, eu sou o Téo! Como posso ajudar?",
              "lang": "Idioma", "lang_info": "Muda a tela e as respostas do Téo. Preços e pagamentos continuam em reais (R$). A página recarrega."},
    "en": {"placeholder": "Type your message…", "typing": TYPING, "tools_title": "Tools used", "settings": "Settings",
           "show_tools": "Show what Téo checks",
           "show_tools_info": "Shows, above each reply, what he checked in the store: products, orders or rules.",
           "dark": "Dark theme", "dark_info": "Dark background. Your choice is saved in this browser.",
           "restart": "New conversation", "restart_info": "Clears this conversation and starts a new one.",
           "limit": "This conversation reached the demo limit. Reload the page to start another one.",
           "empty": "Hi, I'm Téo! How can I help?",
              "lang": "Language", "lang_info": "Changes the screen and Téo's replies. Prices and payments stay in Brazilian reais (R$). The page reloads."},
    "es": {"placeholder": "Escribe tu mensaje…", "typing": TYPING, "tools_title": "Herramientas consultadas",
           "settings": "Configuración", "show_tools": "Mostrar consultas de Téo",
           "show_tools_info": "Muestra, encima de cada respuesta, lo que consultó en la tienda: productos, pedidos o reglas.",
           "dark": "Tema oscuro", "dark_info": "Fondo oscuro. La elección queda guardada en este navegador.",
           "restart": "Nueva conversación", "restart_info": "Borra esta conversación y empieza otra desde cero.",
           "limit": "Esta conversación llegó al límite de la demo. Recarga la página para empezar otra.",
           "empty": "¡Hola, soy Téo! ¿En qué te ayudo?",
              "lang": "Idioma", "lang_info": "Cambia la pantalla y las respuestas de Téo. Precios y pagos siguen en reales (R$). La página se recarga."},
}


# ------------------------------------------------------------------ chat

def respond(message: str, history: list, session: dict):
    lang, now_value = session["lang"], session["now"]
    t = T[lang]
    message = (message or "").strip()
    if not message:
        yield "", history, session
        return
    if not any(m.get("role") == "user" for m in history if isinstance(m, dict)):
        # Date and time once, on top of the first message: the conversation's simulated now (D-60).
        history = history + [{"role": "assistant", "content": notices.time_line(clock.parse(now_value), lang)}]
    history = history + [{"role": "user", "content": message}]
    if session["count"] >= MAX_MESSAGES:
        history.append({"role": "assistant", "content": t["limit"]})
        yield "", history, session
        return
    typing = {"role": "assistant", "content": t["typing"]}
    yield "", history + [typing], session  # immediate feedback
    with LOCK:
        clock.set_now(now_value)
        teo = Teo(GRAPH, session["id"])
        answers = teo.reply_messages(message, language=lang)
        calls, found = teo.tool_calls(), list(teo.notices)
    # Problems are status lines OUTSIDE the bubbles, placed after Téo finishes answering (D-60).
    # One line per reply: the outcome (which model answered, or the error). Every hop of the model
    # chain still goes to the log; on the screen, 7 lines for one reply were noise (media capture, 02/12).
    shown = [n for n in found if n["kind"] == "error"] or found[-1:]
    status = [notice_msg(n, lang) for n in shown]
    if active_model() != MODEL and not session.get("reserve_told"):
        if not any(n["code"] == "fallback" for n in found):
            status.append(notice_msg({"kind": "warn", "code": "on_reserve", "model": active_model()}, lang))
        session = {**session, "reserve_told": True}
    session = {**session, "count": session["count"] + 1}
    log_turn(session, message, answers, calls, found)
    if any(n["kind"] == "error" for n in found):
        yield "", history + status, session  # no error text inside Téo's bubble
        return
    if calls:  # status-line pattern, on top of Téo's reply; shown or hidden by the settings switch (D-62)
        history.append({"role": "assistant", "content": notices.tools_line(calls, lang)})
    # One message at a time, with "typing…" in between, like a person on WhatsApp (D-55).
    for i, part in enumerate(answers):
        if i:
            yield "", history + [typing], session
            time.sleep(min(0.6 + len(part) / 250, 1.8))
        history = history + [{"role": "assistant", "content": part}]
        yield "", history, session
    if status:
        yield "", history + status, session


LOGS = ROOT / "var" / "conversas"  # git-ignored: lets the developer read test conversations


def log_turn(session: dict, message: str, answers: list[str], calls: list[dict], found: list[dict]) -> None:
    """One JSON line per customer message, one file per conversation (local only, never committed)."""
    try:
        LOGS.mkdir(parents=True, exist_ok=True)
        row = {"hora_real": time.strftime("%Y-%m-%d %H:%M:%S"), "agora_simulado": session["now"],
               "modelo": active_model(), "cliente": message,
               "teo": [] if any(n["kind"] == "error" for n in found) else answers,
               "ferramentas": calls, "avisos": found}
        if os.environ.get("K_SERVICE"):  # on Cloud Run the disk is temporary: also send it to Cloud Logging
            print(json.dumps({"severity": "INFO", "message": "conversa", "conversa": session["id"][:8],
                              "inicio": session["started"], "idioma": session.get("lang"), **row},
                             ensure_ascii=False), flush=True)
        with open(LOGS / f"{session['started']}-{session['id'][:8]}.jsonl", "a", encoding="utf-8") as f:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")
    except OSError:
        pass  # logging must never break the chat


def notice_msg(n: dict, lang: str) -> dict:
    """A status line in the chat flow; GRADIO_MAP strips the bubble around .teo-notice."""
    return {"role": "assistant", "content": notices.html_line(n, lang)}


def new_session() -> dict:
    return {"id": uuid.uuid4().hex, "count": 0, "lang": "pt-BR", "now": clock.DEFAULT_NOW, "tools": False,
            "started": time.strftime("%Y-%m-%d_%H%M%S")}


def from_link(request: gr.Request):
    """Reads ?data=, ?idioma= and ?ferramentas= from the link (D-56)."""
    s = apply_link(new_session(), request)
    t = T[s["lang"]]
    return (s, gr.update(value=s["lang"]), lang_title(t), info(t["lang_info"]),
            gr.update(placeholder=t["empty"]), gr.update(placeholder=t["placeholder"]),
            gr.update(value=s["tools"], label=t["show_tools"]), gr.update(label=t["dark"]),
            gr.update(value=t["restart"]), settings_title(t), info(t["show_tools_info"]), info(t["dark_info"]),
            info(t["restart_info"]))


def apply_link(s: dict, request: gr.Request | None) -> dict:
    """Puts ?idioma=, ?data= and ?ferramentas= into the session. Also called on the first message:
    the state set by the page load did not always reach the chat events (D-66)."""
    q = dict(request.query_params) if request else {}
    s = {**s, "linked": True}
    if q.get("idioma") in T:
        s["lang"] = q["idioma"]
    if q.get("data"):
        try:
            clock.parse(q["data"])
            s["now"] = q["data"]
        except ValueError:
            pass
    s["tools"] = q.get("ferramentas") in ("1", "sim", "true")
    return s


LANG_CHOICES = [("Português", "pt-BR"), ("English", "en"), ("Español", "es")]  # each in its own language


def lang_title(t: dict) -> str:
    return f'<p class="set-label-text">{t["lang"]}</p>'


def settings_title(t: dict) -> str:
    return f'<p class="set-title-text">{t["settings"]}</p>'


def info(text: str) -> str:
    return f'<p class="set-info-text">{text}</p>'


def set_tools(on: bool, session: dict) -> dict:
    return {**session, "tools": bool(on)}


def restart(session: dict):
    """New conversation with the same settings (language, simulated date, tools)."""
    s = {**new_session(), **{k: session[k] for k in ("lang", "now", "tools", "linked") if k in session}}
    return s, []


# ------------------------------------------------------------------ layout (brand: docs/brand)

DS = ROOT / "docs" / "brand" / "design-system"  # Téo design system (D-58): tokens + components

# Gradio's chat markup mapped onto the design-system tokens. Values live in tokens.css only.
GRADIO_MAP = """
html, body, gradio-app, .gradio-container { background: var(--teo-bg) !important; }
.gradio-container { max-width: none !important; padding: 0 !important; margin: 0 !important; font-family: var(--teo-font-text) !important; }
.gradio-container > main, .gradio-container .main { padding: 0 !important; }
#page { height: 100dvh; max-width: var(--teo-content-max); margin: 0 auto; padding: var(--teo-space-3) var(--teo-space-4) var(--teo-space-4); gap: var(--teo-space-3); }
#chat { flex: 1 1 auto; min-height: 0; border: none !important; background: transparent !important; box-shadow: none !important; }
#chat .bubble-wrap, #chat > div { background: transparent !important; }
#chat .message-wrap { gap: 0 !important; }

/* bubble (.teo-bubble): fits its text, up to --teo-bubble-max of the column */
#chat .message-row .flex-wrap { width: max-content !important; max-width: var(--teo-bubble-max) !important; flex: 0 1 auto !important; }
#chat .message { width: fit-content !important; max-width: 100% !important; }
#chat .message .prose, #chat .message .prose * { font-size: var(--teo-text-size) !important; line-height: var(--teo-text-leading) !important; }
#chat .message ul { list-style: disc !important; padding-left: 1.1em !important; }
#chat .message li { margin: 0 !important; padding: 0 !important; }
#chat .message li + li { margin-top: 2px !important; }
#chat .message li::marker { color: currentColor; }
#chat .message { padding: var(--teo-bubble-pad) !important; border-radius: var(--teo-radius-bubble) !important;
  font-size: var(--teo-text-size) !important; line-height: var(--teo-text-leading) !important; }
#chat .message.bot { background: var(--teo-surface) !important; border: 1px solid var(--teo-line) !important; }
#chat .message.user { background: var(--teo-accent) !important; border: 1px solid var(--teo-accent) !important; }
#chat .message.bot * { color: var(--teo-fg) !important; background: transparent !important; }
#chat .message.user * { color: var(--teo-on-accent) !important; background: transparent !important; }
#chat .message p { margin: 0 !important; }
/* typing dots (.teo-typing): exempt from the transparent reset above */
#chat .message.bot .teo-typing { display: inline-flex !important; gap: 4px !important; align-items: center !important; height: 1.45em !important; }
#chat .message.bot .teo-typing i { display: block !important; width: 6px !important; height: 6px !important; border-radius: 50% !important;
  background: var(--teo-muted) !important; animation: teo-dot 1.2s infinite ease-in-out !important; }
#chat .message.bot .teo-typing i:nth-child(2) { animation-delay: .15s !important; }
#chat .message.bot .teo-typing i:nth-child(3) { animation-delay: .3s !important; }
@media (prefers-reduced-motion: reduce) { #chat .message.bot .teo-typing i { animation: none !important; opacity: .6; } }
#chat .message ul, #chat .message ol { margin: var(--teo-space-1) 0 0 !important; }

/* run rhythm (.teo-run): 4px inside a run, 16px when the author changes */
#chat .message-row { margin: 0 !important; padding: 0 !important; align-items: flex-start !important;
  width: 100% !important; max-width: 100% !important; }
#chat .user-row { justify-content: flex-end !important; }
#chat .bot-row { justify-content: flex-start !important; }
#chat .message-row + .message-row { margin-top: var(--teo-gap-turn) !important; }
#chat .bot-row + .bot-row, #chat .user-row + .user-row { margin-top: var(--teo-gap-run) !important; }
#chat .message-row .flex-wrap, #chat .message-row .role { margin: 0 !important; padding: 0 !important; }

/* avatar (.teo-avatar): once per run, top-aligned with the first bubble */
#chat .avatar-container { align-self: flex-start !important; margin: 0 var(--teo-space-2) 0 0 !important; border: 0 !important; padding: 0 !important;
  width: var(--teo-avatar) !important; height: var(--teo-avatar) !important; min-width: var(--teo-avatar) !important; }
#chat .avatar-container img { width: 100% !important; height: 100% !important; padding: 0 !important; border-radius: 50% !important; }
#chat .bot-row + .bot-row .avatar-container { visibility: hidden !important; }

/* tail: the first bubble of a run points to its author */
#chat .message-row:not(.bot-row) + .bot-row .message.bot, #chat .bot-row:first-child .message.bot { border-top-left-radius: var(--teo-radius-tail) !important; }
#chat .message-row:not(.user-row) + .user-row .message.user, #chat .user-row:first-child .message.user { border-top-right-radius: var(--teo-radius-tail) !important; }

/* status line (.teo-notice, D-60): outside the bubbles, centered, no avatar */
#chat .bot-row:has(.teo-notice) { justify-content: center !important; }
#chat .bot-row:has(.teo-notice) .avatar-container { display: none !important; }
#chat .bot-row:has(.teo-notice) .flex-wrap { max-width: 100% !important; width: 100% !important; }
#chat .message.bot:has(.teo-notice), #chat .bot-row:has(.teo-notice) .message-content, #chat .bot-row:has(.teo-notice) .bubble,
#chat .bot-row:has(.teo-notice) .flex-wrap { box-shadow: none !important; border: 0 !important; background: transparent !important; }
#chat .message.bot:has(.teo-notice) { background: transparent !important; border: 0 !important; padding: 2px 0 !important;
  width: 100% !important; max-width: 100% !important; }
#chat .message.bot .teo-notice, #chat .message.bot .teo-notice span { font-size: 13px !important; color: var(--teo-muted) !important; }
#chat .message.bot .teo-notice .teo-notice__text { color: var(--teo-fg) !important; }
#chat .message.bot .teo-notice--warn .teo-notice__icon { color: var(--teo-detail) !important; }
#chat .message.bot .teo-notice--wait .teo-notice__icon { color: var(--teo-muted) !important; }
#chat .message.bot .teo-notice--tools .teo-notice__icon { color: var(--teo-muted) !important; }
#chat .bot-row:has(.teo-notice--tools) + .bot-row { margin-top: var(--teo-space-2) !important; }
body:not(.teo-show-tools) #chat .bot-row:has(.teo-notice--tools) { display: none !important; }
body:not(.teo-show-tools) #chat .bot-row:has(.teo-notice--tools) + .bot-row { margin-top: var(--teo-gap-turn) !important; }
#chat .message.bot .teo-notice--error .teo-notice__icon, #chat .message.bot .teo-notice--error .teo-notice__text { color: var(--teo-danger) !important; }
#chat .message-row + .bot-row:has(.teo-notice), #chat .bot-row:has(.teo-notice) + .message-row { margin-top: var(--teo-gap-turn) !important; }
#chat .bot-row:has(.teo-notice) + .bot-row .avatar-container { visibility: visible !important; }
#chat .bot-row:has(.teo-notice) + .bot-row .message.bot { border-top-left-radius: var(--teo-radius-tail) !important; }

#chat .placeholder { color: var(--teo-muted); text-align: center; max-width: 420px; margin: auto; }
#chat button[aria-label="Limpar conversa"], #chat button[aria-label="Clear"], #chat button[aria-label="Clear chat"] { display: none !important; }

/* composer (.teo-composer + .teo-send) */
#composer { border: 1px solid var(--teo-line) !important; border-radius: var(--teo-radius-pill) !important; background: var(--teo-surface) !important;
  padding: var(--teo-space-1) var(--teo-space-1) var(--teo-space-1) var(--teo-space-4) !important; box-shadow: none !important; min-height: 0 !important; }
#composer .input-wrapper { padding: 0 !important; align-items: center !important; }
#composer textarea { flex: 1 1 auto !important; width: 100% !important; text-align: left !important;
  padding: var(--teo-space-2) 0 !important; line-height: 24px !important; }
#composer:focus-within { border-color: var(--teo-detail) !important; }
#composer .full-container, #composer .input-wrapper, #composer .wrap { border: none !important; background: transparent !important; box-shadow: none !important; }
#composer textarea { background: transparent !important; border: none !important; box-shadow: none !important; color: var(--teo-fg) !important; font-size: 16px !important; }
#composer textarea::placeholder { color: var(--teo-muted) !important; }
#composer .submit-button { background: var(--teo-accent) !important; color: var(--teo-on-accent) !important; border-radius: 50% !important;
  width: 40px !important; height: 40px !important; min-width: 40px !important; padding: 0 !important; }
footer, .built-with, .show-api { display: none !important; }

/* settings (.teo-settings, D-62): gear outside the message box + small panel */
#gear { position: fixed !important; top: var(--teo-space-3) !important; right: var(--teo-space-4) !important; z-index: 50;
  width: 40px !important; min-width: 40px !important; max-width: 40px !important; height: 40px !important; padding: 0 !important;
  border-radius: 50% !important; background: var(--teo-surface) !important; border: 1px solid var(--teo-line) !important;
  color: var(--teo-fg) !important; font-size: 18px !important; box-shadow: none !important; }
#gear:focus-visible { outline: 2px solid var(--teo-detail) !important; outline-offset: 2px; }
#settings { display: none !important; position: fixed !important; top: 60px !important; right: var(--teo-space-4) !important; z-index: 50;
  width: 280px !important; max-width: calc(100vw - 32px) !important; padding: var(--teo-space-4) !important; gap: var(--teo-space-3) !important;
  background: var(--teo-surface) !important; border: 1px solid var(--teo-line) !important; border-radius: 16px !important;
  box-shadow: 0 8px 24px rgba(0, 0, 0, .14) !important; }
#settings.open { display: flex !important; }
#settings .block, #settings .form, #settings fieldset, #settings > div { background: transparent !important; border: 0 !important;
  box-shadow: none !important; padding: 0 !important; margin: 0 !important; }
/* panel content: title, switches with a plain explanation, then the new-conversation button */
.set-title-text { margin: 0 0 var(--teo-space-1) !important; font: 600 15px/1.3 var(--teo-font-text) !important; color: var(--teo-fg) !important; }
#settings .checkbox-container { display: flex !important; flex-direction: row-reverse !important; justify-content: space-between !important;
  align-items: center !important; gap: var(--teo-space-3) !important; cursor: pointer; margin-top: var(--teo-space-2) !important; }
#settings .checkbox-container .label-text { color: var(--teo-fg) !important; font-size: 14px !important; font-weight: 600 !important; }
.set-info-text { margin: 2px 56px 0 0 !important; font-size: 12.5px !important; line-height: 1.4 !important; color: var(--teo-muted) !important; }
.set-info--center .set-info-text { margin: var(--teo-space-1) 0 0 !important; text-align: center; }
/* switch: the checkbox drawn as a pill with a knob (on = terracota) */
#settings input[type="checkbox"] { appearance: none !important; -webkit-appearance: none !important; position: relative; flex: none;
  width: 40px !important; height: 24px !important; margin: 0 !important; border: 0 !important; border-radius: var(--teo-radius-pill) !important;
  background: color-mix(in srgb, var(--teo-muted) 55%, transparent) !important; background-image: none !important;
  box-shadow: inset 0 0 0 1.5px var(--teo-muted) !important; cursor: pointer; transition: background-color .2s; }
#settings input[type="checkbox"]::before { content: ""; position: absolute; top: 3px; left: 3px; width: 18px; height: 18px; border-radius: 50%;
  background: #FFFFFF; box-shadow: 0 1px 3px rgba(0, 0, 0, .3); transition: transform .2s; }
#settings input[type="checkbox"]:checked { background: var(--teo-accent) !important; background-image: none !important;
  box-shadow: none !important; }
#settings input[type="checkbox"]:checked::before { transform: translateX(16px); }
#settings input[type="checkbox"]:focus-visible { outline: 2px solid var(--teo-detail) !important; outline-offset: 2px; }
@media (prefers-reduced-motion: reduce) { #settings input[type="checkbox"], #settings input[type="checkbox"]::before { transition: none; } }
#restart { margin-top: var(--teo-space-3) !important; width: 100% !important; min-height: 40px !important; background: var(--teo-bg) !important;
  color: var(--teo-fg) !important; border: 1px solid var(--teo-line) !important; border-radius: var(--teo-radius-pill) !important;
  box-shadow: none !important; font-weight: 600 !important; font-size: 14px !important; }
#restart:hover { border-color: var(--teo-accent) !important; color: var(--teo-accent) !important; }
#restart:focus-visible { outline: 2px solid var(--teo-detail) !important; outline-offset: 2px; }
#settings > div:has(+ #restart) { border-bottom: 1px solid var(--teo-line) !important; padding-bottom: var(--teo-space-3) !important; }
#settings { width: 300px !important; gap: 0 !important; }
.set-label-text { margin: var(--teo-space-2) 0 var(--teo-space-2) !important; color: var(--teo-fg) !important; font-size: 14px !important; font-weight: 600 !important; }
#lang .wrap { display: flex !important; gap: 4px !important; padding: 3px !important; border-radius: 999px !important;
  background: var(--teo-bg) !important; border: 1px solid var(--teo-line) !important; flex-wrap: nowrap !important; }
#lang label { flex: 1 1 0 !important; justify-content: center !important; margin: 0 !important; padding: 6px 4px !important;
  border: 0 !important; border-radius: 999px !important; background: transparent !important; box-shadow: none !important;
  color: var(--teo-muted) !important; font-size: 13px !important; font-weight: 600 !important; cursor: pointer; }
#lang label:has(input:checked), #lang label.selected { background: var(--teo-accent) !important; color: #fff !important; }
#lang input { position: absolute !important; opacity: 0 !important; width: 1px !important; height: 1px !important; }
#lang label:has(input:focus-visible) { outline: 2px solid var(--teo-detail) !important; outline-offset: 2px; }
#lang label span { color: inherit !important; margin: 0 !important; }
#settings .set-title, #settings .set-info, #settings .set-title *, #settings .set-info * { padding: 0 !important; min-height: 0 !important; }
#settings .set-info-text { padding-bottom: var(--teo-space-2) !important; }
@media (max-width: 860px) { #page { padding-top: 60px !important; } }

/* No visible scrollbars (D-56): the page fits the screen and the chat still scrolls by wheel, touch or keys. */
html, body { overflow: hidden !important; height: 100% !important; }
* { scrollbar-width: none !important; }
*::-webkit-scrollbar { display: none !important; width: 0 !important; height: 0 !important; }
#page { box-sizing: border-box !important; }
"""
# Settings icons drawn as SVG masks (painted with currentColor): same size, centered, fixed gap.
def _svg_mask(paths: str) -> str:
    svg = ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="black" stroke-width="2" '
           f'stroke-linecap="round" stroke-linejoin="round">{paths}</svg>')
    return "url(data:image/svg+xml;base64," + base64.b64encode(svg.encode()).decode() + ")"


GEAR_ICON = _svg_mask('<path d="M12.22 2h-.44a2 2 0 0 0-2 2v.18a2 2 0 0 1-1 1.73l-.43.25a2 2 0 0 1-2 0l-.15-.08a2 2 0 0 0-2.73.73'
                      'l-.22.38a2 2 0 0 0 .73 2.73l.15.1a2 2 0 0 1 1 1.72v.51a2 2 0 0 1-1 1.74l-.15.09a2 2 0 0 0-.73 2.73l.22.38'
                      'a2 2 0 0 0 2.73.73l.15-.08a2 2 0 0 1 2 0l.43.25a2 2 0 0 1 1 1.73V20a2 2 0 0 0 2 2h.44a2 2 0 0 0 2-2v-.18'
                      'a2 2 0 0 1 1-1.73l.43-.25a2 2 0 0 1 2 0l.15.08a2 2 0 0 0 2.73-.73l.22-.39a2 2 0 0 0-.73-2.73l-.15-.08'
                      'a2 2 0 0 1-1-1.74v-.5a2 2 0 0 1 1-1.74l.15-.09a2 2 0 0 0 .73-2.73l-.22-.38a2 2 0 0 0-2.73-.73l-.15.08'
                      'a2 2 0 0 1-2 0l-.43-.25a2 2 0 0 1-1-1.73V4a2 2 0 0 0-2-2z"/><circle cx="12" cy="12" r="3"/>')
RESTART_ICON = _svg_mask('<path d="M3 12a9 9 0 1 0 9-9 9.75 9.75 0 0 0-6.74 2.74L3 8"/><path d="M3 3v5h5"/>')
ICON_CSS = f"""
#gear {{ display: grid !important; place-items: center !important; font-size: 0 !important; }}
#gear::before {{ content: ""; width: 20px; height: 20px; background: currentColor;
  -webkit-mask: {GEAR_ICON} center / contain no-repeat; mask: {GEAR_ICON} center / contain no-repeat; }}
#restart {{ display: inline-flex !important; align-items: center !important; justify-content: center !important; gap: var(--teo-space-2) !important; }}
#restart::before {{ content: ""; flex: none; width: 16px; height: 16px; background: currentColor;
  -webkit-mask: {RESTART_ICON} center / contain no-repeat; mask: {RESTART_ICON} center / contain no-repeat; }}
"""

# Theme and panel run in the browser only (no server round trip). The choice is kept per viewer.
TOGGLE_PANEL = "() => { document.getElementById('settings').classList.toggle('open'); }"
# The tool lines are always in the chat; the switch only shows or hides them, so turning it on
# mid-conversation also reveals the tools of the earlier replies.
SHOW_TOOLS = "(on, s) => { document.body.classList.toggle('teo-show-tools', !!on); return [on, s]; }"
CLOSE_PANEL = "() => { document.getElementById('settings').classList.remove('open'); }"
# Language (D-66): saved in the browser and put in the link (?idioma=), then the page reloads so the
# whole screen and the conversation start over in that language. The brand is the same in every language.
SET_LANG = """(v) => { try { localStorage.setItem('teo-lang', v); } catch (e) {}
  const u = new URL(location.href); u.searchParams.set('idioma', v); location.replace(u.toString()); }"""
# Runs in <head> before the page draws: a saved language without ?idioma= in the link reloads with it;
# a language in the link wins and is saved.
LANG_HEAD = """<script>(function () { try { const u = new URL(location.href), q = u.searchParams.get('idioma');
  if (q) { localStorage.setItem('teo-lang', q); return; }
  const saved = localStorage.getItem('teo-lang');
  if (saved && saved !== 'pt-BR') { u.searchParams.set('idioma', saved); location.replace(u.toString()); }
} catch (e) {} })();</script>"""
# Brand animations (D-65): emporio/static/intro.js plays the "Empório da Música" opening on every page
# load (F5) and the guitar playing on every "Nova conversa". A click skips them.
INTRO_JS = (ROOT / "emporio" / "static" / "intro.js").read_text(encoding="utf-8")
PLAY_GUITAR = "() => { if (window.teoIntro) window.teoIntro.guitar(); }"
SET_THEME = """(on) => { document.body.classList.toggle('dark', !!on);
  try { localStorage.setItem('teo-theme', on ? 'dark' : 'light'); } catch (e) {} }"""
INIT_THEME = """() => { let saved = null; try { saved = localStorage.getItem('teo-theme'); } catch (e) {}
  const dark = saved ? saved === 'dark' : true;  // dark theme by default (D-62)
  document.body.classList.toggle('dark', dark);
  const lang = new URL(location.href).searchParams.get('idioma');
  const label = ({ en: 'Settings', es: 'Configuración' })[lang] || 'Configurações';
  document.documentElement.lang = lang || 'pt-BR';
  const tools = new URL(location.href).searchParams.get('ferramentas');
  document.body.classList.toggle('teo-show-tools', ['1', 'sim', 'true'].includes(tools));
  const g = document.getElementById('gear'); if (g) { g.setAttribute('aria-label', label); g.title = label; }
  return dark; }"""

CSS = (DS / "tokens.css").read_text(encoding="utf-8") + (DS / "components.css").read_text(encoding="utf-8") + GRADIO_MAP + ICON_CSS

THEME = gr.themes.Base(
    primary_hue=gr.themes.Color(c50="#FBF1EC", c100="#F4DCD1", c200="#E9B8A3", c300="#DB8E70", c400="#C9653F",
                                c500="#9C3D22", c600="#87341D", c700="#6E2A17", c800="#552112", c900="#3D170C",
                                c950="#2A1008"),
    neutral_hue=gr.themes.Color(c50="#FBF7F1", c100="#F5EEE3", c200="#E2D6C5", c300="#CBBBA6", c400="#A8937D",
                                c500="#7A6656", c600="#5E4C3F", c700="#4A3A2F", c800="#3B2A20", c900="#2A1F18",
                                c950="#1E1611"),
    font=[gr.themes.GoogleFont("Inter"), "system-ui", "sans-serif"],
    radius_size=gr.themes.sizes.radius_lg,
).set(body_background_fill="#F5EEE3", body_background_fill_dark="#1E1611")

with gr.Blocks(title="Téo · Empório da Música", fill_height=True, fill_width=True) as demo:
    session = gr.State(new_session)
    # Settings (D-62): a gear outside the message box opens a small panel.
    gear = gr.Button("", elem_id="gear", size="sm")  # aria-label set in the browser (INIT_THEME)
    with gr.Column(elem_id="settings"):
        t0 = T["pt-BR"]
        title_html = gr.HTML(settings_title(t0), elem_classes="set-title")
        # Language (D-66): screen + Téo's replies; money stays in reais. Changing it reloads the page.
        lang_title_html = gr.HTML(lang_title(t0), elem_classes="set-title")
        lang_rd = gr.Radio(LANG_CHOICES, value="pt-BR", show_label=False, container=False, elem_id="lang")
        lang_info = gr.HTML(info(t0["lang_info"]), elem_classes="set-info")
        tools_cb = gr.Checkbox(label=t0["show_tools"], value=False, container=False, elem_classes="set-switch")
        tools_info = gr.HTML(info(t0["show_tools_info"]), elem_classes="set-info")
        dark_cb = gr.Checkbox(label=t0["dark"], value=False, container=False, elem_id="dark-toggle", elem_classes="set-switch")
        dark_info = gr.HTML(info(t0["dark_info"]), elem_classes="set-info")
        restart_btn = gr.Button(t0["restart"], elem_id="restart", size="sm")
        restart_info = gr.HTML(info(t0["restart_info"]), elem_classes="set-info set-info--center")
    with gr.Column(elem_id="page"):
        chat = gr.Chatbot(elem_id="chat", show_label=False, layout="bubble", avatar_images=(None, AVATAR),
                          placeholder=T["pt-BR"]["empty"], scale=1, height="100%", buttons=[],
                          group_consecutive_messages=False)
        box = gr.MultimodalTextbox(elem_id="composer", placeholder=T["pt-BR"]["placeholder"], show_label=False,
                                   file_count="none", sources=[], submit_btn=True, autofocus=True, container=False)

    def send(message: dict, history: list, sess: dict, request: gr.Request):
        if not sess.get("linked"):
            sess = apply_link(sess, request)
        for _, h, s in respond((message or {}).get("text", ""), history, sess):
            yield gr.update(value=None), h, s

    box.submit(send, [box, chat, session], [box, chat, session], concurrency_limit=1)
    demo.load(from_link, None, [session, lang_rd, lang_title_html, lang_info, chat, box, tools_cb, dark_cb, restart_btn,
                                title_html, tools_info, dark_info, restart_info])
    gear.click(None, None, None, js=TOGGLE_PANEL)
    # .input (only the viewer's click): .change also fired when the page load set the switch from the link
    # and wrote an old session back, losing ?idioma= (D-66)
    tools_cb.input(set_tools, [tools_cb, session], session, js=SHOW_TOOLS)
    dark_cb.input(None, dark_cb, None, js=SET_THEME)
    lang_rd.input(None, lang_rd, None, js=SET_LANG)
    restart_btn.click(None, None, None, js=PLAY_GUITAR)
    restart_btn.click(restart, session, [session, chat]).then(None, None, None, js=CLOSE_PANEL)
    demo.load(None, None, dark_cb, js=INIT_THEME)


def warm_up() -> None:
    """Loads the model and processes the fixed instructions + manual once, so the first
    visitor's message reuses that work instead of paying for it (local Ollama only)."""
    if PROVIDER != "ollama":
        return
    try:
        from langchain_core.messages import HumanMessage, SystemMessage
        from emporio.models import llm
        from emporio.prompt import system_prompt
        with LOCK:
            llm().invoke([SystemMessage(system_prompt()), HumanMessage("oi")])
    except Exception as e:  # warming up is best effort; the chat still works without it
        print(f"warm-up skipped: {type(e).__name__}: {e}")


if __name__ == "__main__":
    threading.Thread(target=warm_up, daemon=True).start()
    demo.launch(theme=THEME, css=CSS, head=LANG_HEAD + f"<script>{INTRO_JS}</script>", allowed_paths=[str(LOGOS)],
                favicon_path=AVATAR, server_name=os.environ.get("HOST", "127.0.0.1"),
                server_port=int(os.environ.get("PORT", "7860")))
