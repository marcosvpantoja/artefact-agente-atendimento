"""Web chat for Téo (Gradio): only the chat, full screen, in the brand colors (docs/brand).

    python app.py                       # provider from .env / EMPORIO_PROVIDER (D-43, D-54)

Minimal by design (D-56). Scenario settings live in the link instead of the screen:
    ?data=2026-02-22            simulated date (or 2026-03-25T20:00 with time; default 2026-03-25 10h)
    ?idioma=en                  interface and reply language: pt-BR (default), en, es
    ?ferramentas=1              show which tools Téo consulted under each reply
Each browser tab is its own conversation; reloading the page starts a new one.
"""
from __future__ import annotations

import os
import threading
import time
import uuid
from pathlib import Path

import gradio as gr
from langgraph.checkpoint.memory import InMemorySaver

from emporio import clock, notices
from emporio import graph as teo_graph
from emporio.graph import MODEL, PROVIDER, Teo, active_model, build

ROOT = Path(__file__).resolve().parent
LOGOS = ROOT / "docs" / "brand" / "logos"
AVATAR = str(LOGOS / "teo-avatar.svg")
MAX_MESSAGES = int(os.environ.get("EMPORIO_MAX_MESSAGES", "30"))  # abuse guard for the public link

GRAPH = build(InMemorySaver())
LOCK = threading.Lock()  # the simulated clock is process-wide: one reply at a time

TYPING = '<span class="teo-typing" role="status" aria-label="…"><i></i><i></i><i></i></span>'  # .teo-typing

T = {
    "pt-BR": {"placeholder": "Escreva sua mensagem…", "typing": TYPING,
              "tools_title": "Ferramentas consultadas",
              "limit": "Esta conversa chegou ao limite da demonstração. Recarregue a página para começar outra.",
              "empty": "Oi! Eu sou o Téo, da Empório da Música. Pergunte sobre um instrumento, um pedido ou as regras da loja."},
    "en": {"placeholder": "Type your message…", "typing": TYPING, "tools_title": "Tools used",
           "limit": "This conversation reached the demo limit. Reload the page to start another one.",
           "empty": "Hi! I'm Téo, from Empório da Música. Ask about an instrument, an order or the store rules."},
    "es": {"placeholder": "Escribe tu mensaje…", "typing": TYPING, "tools_title": "Herramientas consultadas",
           "limit": "Esta conversación llegó al límite de la demo. Recarga la página para empezar otra.",
           "empty": "¡Hola! Soy Téo, de Empório da Música. Pregunta por un instrumento, un pedido o las reglas de la tienda."},
}


# ------------------------------------------------------------------ chat

def respond(message: str, history: list, session: dict):
    lang, now_value, show_tools = session["lang"], session["now"], session["tools"]
    t = T[lang]
    message = (message or "").strip()
    if not message:
        yield "", history, session
        return
    history = history + [{"role": "user", "content": message}]
    if session["count"] >= MAX_MESSAGES:
        history.append({"role": "assistant", "content": t["limit"]})
        yield "", history, session
        return
    typing = {"role": "assistant", "content": t["typing"]}
    yield "", history + [typing], session  # immediate feedback
    result: dict = {}

    def work() -> None:
        with LOCK:
            clock.set_now(now_value)
            teo = Teo(GRAPH, session["id"])
            result["answers"] = teo.reply_messages(message, language=lang)
            result["calls"], result["notices"] = teo.tool_calls(), teo.notices

    worker = threading.Thread(target=work, daemon=True)
    worker.start()
    # Problems are status lines OUTSIDE the bubbles (D-60). While Téo waits for a per-minute limit
    # or moves to a reserve model, the line shows up right away, above the typing dots.
    shown: list[dict] = []
    while worker.is_alive():
        worker.join(0.4)
        live = [n for n in list(teo_graph.NOTICES) if n["kind"] != "error" and n not in shown]
        if live:
            shown += live
            history = history + [notice_msg(n, lang) for n in live]
            yield "", history + [typing], session
    found = result.get("notices", [])
    history = history + [notice_msg(n, lang) for n in found if n not in shown]
    if active_model() != MODEL and not session.get("reserve_told"):
        if not any(n["code"] == "fallback" for n in found):
            history.append(notice_msg({"kind": "warn", "code": "on_reserve", "model": active_model()}, lang))
        session = {**session, "reserve_told": True}
    session = {**session, "count": session["count"] + 1}
    if any(n["kind"] == "error" for n in found) or "answers" not in result:
        if "answers" not in result:  # the worker itself crashed
            history.append(notice_msg({"kind": "error", "code": "model_error", "error": "?"}, lang))
        yield "", history, session  # no error text inside Téo's bubble
        return
    answers, calls = result["answers"], result["calls"]
    if show_tools and calls:
        lines = "\n".join(f"- `{c['name']}` {c['args']}" for c in calls)
        history.append({"role": "assistant", "content": lines,
                        "metadata": {"title": f"{t['tools_title']}: " + ", ".join(dict.fromkeys(c['name'] for c in calls)),
                                     "status": "done"}})
    # One message at a time, with "typing…" in between, like a person on WhatsApp (D-55).
    for i, part in enumerate(answers):
        if i:
            yield "", history + [typing], session
            time.sleep(min(0.6 + len(part) / 250, 1.8))
        history = history + [{"role": "assistant", "content": part}]
        yield "", history, session


def notice_msg(n: dict, lang: str) -> dict:
    """A status line in the chat flow; GRADIO_MAP strips the bubble around .teo-notice."""
    return {"role": "assistant", "content": notices.html_line(n, lang)}


def new_session() -> dict:
    return {"id": uuid.uuid4().hex, "count": 0, "lang": "pt-BR", "now": clock.DEFAULT_NOW, "tools": False}


def from_link(request: gr.Request):
    """Reads ?data=, ?idioma= and ?ferramentas= from the link (D-56)."""
    q = dict(request.query_params) if request else {}
    s = new_session()
    if q.get("idioma") in T:
        s["lang"] = q["idioma"]
    if q.get("data"):
        try:
            clock.parse(q["data"])
            s["now"] = q["data"]
        except ValueError:
            pass
    s["tools"] = q.get("ferramentas") in ("1", "sim", "true")
    t = T[s["lang"]]
    return s, gr.update(placeholder=t["empty"]), gr.update(placeholder=t["placeholder"])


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
#chat .message.bot:has(.teo-notice) { background: transparent !important; border: 0 !important; padding: 2px 0 !important;
  width: 100% !important; max-width: 100% !important; }
#chat .message.bot .teo-notice, #chat .message.bot .teo-notice span { font-size: 13px !important; color: var(--teo-muted) !important; }
#chat .message.bot .teo-notice .teo-notice__text { color: var(--teo-fg) !important; }
#chat .message.bot .teo-notice--warn .teo-notice__icon { color: var(--teo-detail) !important; }
#chat .message.bot .teo-notice--wait .teo-notice__icon { color: var(--teo-muted) !important; }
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

/* No visible scrollbars (D-56): the page fits the screen and the chat still scrolls by wheel, touch or keys. */
html, body { overflow: hidden !important; height: 100% !important; }
* { scrollbar-width: none !important; }
*::-webkit-scrollbar { display: none !important; width: 0 !important; height: 0 !important; }
#page { box-sizing: border-box !important; }
"""
CSS = (DS / "tokens.css").read_text(encoding="utf-8") + (DS / "components.css").read_text(encoding="utf-8") + GRADIO_MAP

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
    with gr.Column(elem_id="page"):
        chat = gr.Chatbot(elem_id="chat", show_label=False, layout="bubble", avatar_images=(None, AVATAR),
                          placeholder=T["pt-BR"]["empty"], scale=1, height="100%", buttons=[],
                          group_consecutive_messages=False)
        box = gr.MultimodalTextbox(elem_id="composer", placeholder=T["pt-BR"]["placeholder"], show_label=False,
                                   file_count="none", sources=[], submit_btn=True, autofocus=True, container=False)

    def send(message: dict, history: list, sess: dict):
        for _, h, s in respond((message or {}).get("text", ""), history, sess):
            yield gr.update(value=None), h, s

    box.submit(send, [box, chat, session], [box, chat, session], concurrency_limit=1)
    demo.load(from_link, None, [session, chat, box])


def warm_up() -> None:
    """Loads the model and processes the fixed instructions + manual once, so the first
    visitor's message reuses that work instead of paying for it (local Ollama only)."""
    if PROVIDER != "ollama":
        return
    try:
        from langchain_core.messages import HumanMessage, SystemMessage
        from emporio.graph import llm, system_prompt
        with LOCK:
            llm().invoke([SystemMessage(system_prompt()), HumanMessage("oi")])
    except Exception as e:  # warming up is best effort; the chat still works without it
        print(f"warm-up skipped: {type(e).__name__}: {e}")


if __name__ == "__main__":
    threading.Thread(target=warm_up, daemon=True).start()
    demo.launch(theme=THEME, css=CSS, allowed_paths=[str(LOGOS)],
                favicon_path=AVATAR, server_name=os.environ.get("HOST", "127.0.0.1"),
                server_port=int(os.environ.get("PORT", "7860")))
