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

from emporio import clock
from emporio.graph import MODEL, PROVIDER, Teo, build

ROOT = Path(__file__).resolve().parent
LOGOS = ROOT / "docs" / "brand" / "logos"
AVATAR = str(LOGOS / "teo-avatar.svg")
MAX_MESSAGES = int(os.environ.get("EMPORIO_MAX_MESSAGES", "30"))  # abuse guard for the public link

GRAPH = build(InMemorySaver())
LOCK = threading.Lock()  # the simulated clock is process-wide: one reply at a time

T = {
    "pt-BR": {"placeholder": "Escreva sua mensagem…", "typing": "_digitando…_",
              "tools_title": "Ferramentas consultadas",
              "limit": "Esta conversa chegou ao limite da demonstração. Recarregue a página para começar outra.",
              "empty": "Oi! Eu sou o Téo, da Empório da Música. Pergunte sobre um instrumento, um pedido ou as regras da loja."},
    "en": {"placeholder": "Type your message…", "typing": "_typing…_", "tools_title": "Tools used",
           "limit": "This conversation reached the demo limit. Reload the page to start another one.",
           "empty": "Hi! I'm Téo, from Empório da Música. Ask about an instrument, an order or the store rules."},
    "es": {"placeholder": "Escribe tu mensaje…", "typing": "_escribiendo…_", "tools_title": "Herramientas consultadas",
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
    yield "", history + [{"role": "assistant", "content": t["typing"]}], session  # immediate feedback
    with LOCK:
        clock.set_now(now_value)
        teo = Teo(GRAPH, session["id"])
        answers = teo.reply_messages(message, language=lang)
        calls = teo.tool_calls()
    session = {**session, "count": session["count"] + 1}
    if show_tools and calls:
        lines = "\n".join(f"- `{c['name']}` {c['args']}" for c in calls)
        history.append({"role": "assistant", "content": lines,
                        "metadata": {"title": f"{t['tools_title']}: " + ", ".join(dict.fromkeys(c['name'] for c in calls)),
                                     "status": "done"}})
    # One message at a time, with "typing…" in between, like a person on WhatsApp (D-55).
    for i, part in enumerate(answers):
        if i:
            yield "", history + [{"role": "assistant", "content": t["typing"]}], session
            time.sleep(min(0.6 + len(part) / 250, 1.8))
        history = history + [{"role": "assistant", "content": part}]
        yield "", history, session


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

CSS = """
:root { --terra:#9C3D22; --areia:#F5EEE3; --madeira:#3B2A20; --branco:#FFFFFF; --linha:#E2D6C5; }
.dark { --terra:#D2693F; --areia:#1E1611; --madeira:#F2E9DC; --branco:#2F241C; --linha:#3A2C22; }
html, body, gradio-app, .gradio-container { background: var(--areia) !important; }
.gradio-container { max-width: none !important; padding: 0 !important; margin: 0 !important; }
.gradio-container > main, .gradio-container .main { padding: 0 !important; }
#page { height: 100dvh; max-width: 860px; margin: 0 auto; padding: 12px 16px 16px; gap: 10px; }
#chat { flex: 1 1 auto; min-height: 0; border: none !important; background: transparent !important; box-shadow: none !important; }
#chat .bubble-wrap, #chat > div { background: transparent !important; }
#chat .message.user { background: var(--terra) !important; border: none !important; padding: 8px 14px !important;
  border-radius: 18px !important; }
#chat .message.bot { background: var(--branco) !important; border: 1px solid var(--linha) !important; padding: 8px 14px !important;
  border-radius: 18px !important; }
#chat .message.user * { color: var(--areia) !important; background: transparent !important; }
#chat .message.bot * { color: var(--madeira) !important; background: transparent !important; }
#chat .message p { margin: 0 !important; }
/* The bubble "leaves" the avatar at the top corner (D-56): avatar and bubble share the same top line. */
#chat .message-row { align-items: flex-start !important; }
#chat .avatar-container { align-self: flex-start !important; margin-top: 0 !important; width: 32px !important; height: 32px !important; }
#chat .message-row .flex-wrap, #chat .message-row .role { margin-top: 0 !important; padding-top: 0 !important; }
/* WhatsApp-style sequence: only the first bubble of a run has the avatar and the pointed corner. */
#chat .message-row:not(.bot-row) + .bot-row .message.bot, #chat .bot-row:first-child .message.bot { border-top-left-radius: 2px !important; }
#chat .message-row:not(.user-row) + .user-row .message.user, #chat .user-row:first-child .message.user { border-top-right-radius: 2px !important; }
#chat .bot-row + .bot-row .avatar-container { visibility: hidden !important; }
#chat .bot-row + .bot-row, #chat .user-row + .user-row { margin-top: -4px !important; }
#chat .message-row:not(.bot-row) + .bot-row, #chat .message-row:not(.user-row) + .user-row { margin-top: 10px !important; }
#chat button[aria-label="Limpar conversa"], #chat button[aria-label="Clear"], #chat button[aria-label="Clear chat"] { display: none !important; }
#chat .message-row { margin: 2px 0 !important; }
#chat .placeholder { color: var(--madeira); opacity: .7; text-align: center; max-width: 420px; margin: auto; }
#composer { border: 1px solid var(--linha) !important; border-radius: 999px !important; background: var(--branco) !important;
  padding: 4px 6px 4px 12px !important; box-shadow: none !important; }
#composer .full-container, #composer .input-wrapper, #composer .wrap { border: none !important; background: transparent !important;
  box-shadow: none !important; }
#composer textarea { background: transparent !important; border: none !important; box-shadow: none !important;
  color: var(--madeira) !important; font-size: 16px !important; }
#composer textarea::placeholder { color: var(--madeira) !important; opacity: .5; }
#composer .submit-button { background: var(--terra) !important; color: var(--areia) !important; border-radius: 999px !important; }
footer, .built-with, .show-api { display: none !important; }
"""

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
