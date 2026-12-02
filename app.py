"""Web chat for Téo (Gradio). Same graph and rules as the CLI; brand from docs/brand.

    python app.py                                                       # local model (Ollama)
    EMPORIO_PROVIDER=openrouter OPENROUTER_API_KEY=... python app.py    # hosted demo (D-43)

Header: simulated date (preset scenarios, D-23) and interface language, which is also the
language Téo answers in. Sidebar: the test orders, recomputed for the chosen date.
Each browser tab is its own conversation; changing the date starts a new one.
"""
from __future__ import annotations

import html
import os
import threading
import time
import uuid
from datetime import date
from pathlib import Path

import gradio as gr
from langgraph.checkpoint.memory import InMemorySaver

from emporio import clock, store
from emporio.graph import MODEL, PROVIDER, Teo, build

ROOT = Path(__file__).resolve().parent
LOGOS = ROOT / "docs" / "brand" / "logos"
AVATAR = str(LOGOS / "teo-avatar.svg")
MAX_MESSAGES = int(os.environ.get("EMPORIO_MAX_MESSAGES", "30"))  # abuse guard for the public link

GRAPH = build(InMemorySaver())
LOCK = threading.Lock()  # the simulated clock is process-wide: one reply at a time

# ------------------------------------------------------------------ scenarios and texts

DATES = [  # (value, pt, en, es)
    ("2026-03-25T10:00", "25/03 qua 10h · padrão", "Mar 25 Wed 10am · default", "25/03 mié 10h · predeterminada"),
    ("2026-03-25T20:00", "25/03 qua 20h · loja fechada", "Mar 25 Wed 8pm · store closed", "25/03 mié 20h · cerrada"),
    ("2026-03-28T14:00", "28/03 sáb 14h · fechada até seg.", "Mar 28 Sat 2pm · closed till Mon", "28/03 sáb 14h · cerrada hasta lun."),
    ("2026-02-22T10:00", "22/02 · prazo de 7 dias aberto", "Feb 22 · 7-day return window open", "22/02 · plazo de 7 días abierto"),
]
LANGS = [("pt-BR", "Português"), ("en", "English"), ("es", "Español")]
IDX = {"pt-BR": 1, "en": 2, "es": 3}

T = {
    "pt-BR": {
        "tagline": "Converse com o <b>Téo</b>, o atendente virtual. Ele consulta preços, estoque, pedidos e as políticas da loja.",
        "fict": "Loja fictícia · demonstração de um teste técnico",
        "date": "Data simulada", "lang": "Idioma", "tools": "Mostrar ferramentas consultadas", "new": "Nova conversa",
        "placeholder": "Escreva sua mensagem…", "send": "Enviar", "try_label": "Experimente",
        "empty": "Pergunte sobre um instrumento, um pedido ou as regras da loja.",
        "orders": "Pedidos de teste", "orders_intro": "Dados fictícios do enunciado. A situação é calculada para a data simulada.",
        "customer": "Cliente", "contact": "Contato", "item": "Item", "bought": "Compra", "total": "Total",
        "tracking": "Rastreio", "eta": "Previsão", "reason": "Motivo", "ask": "Pergunte",
        "not_yet": "Ainda não existe nesta data (pedido feito em {d}).",
        "st": {"pending": "Aguardando pagamento", "confirmed": "Em separação", "shipped": "A caminho",
               "late": "Atrasado", "delivered": "Entregue", "cancelled": "Cancelado", "future": "Fora da data"},
        "typing": "_Téo está digitando…_", "tools_title": "Ferramentas consultadas", "limit": "Esta conversa atingiu o limite da demonstração. Clique em Nova conversa.",
        "examples": ["Quanto custa o Takamine GD20?", "Quais violões até R$1000?", "Qual a diferença entre o Yamaha C40 e o C70?",
                     "Qual o endereço da loja?", "Vocês estão abertos agora?", "Vocês têm encordoamento pra violão?"],
        "asks": {"7": "Me arrependi, posso devolver meu pedido 7?", "8": "Cadê meu pedido 8?",
                 "3": "Quero saber do pedido 3 (erre o e-mail 3 vezes para ver o bloqueio)",
                 "13": "Qual a situação do pedido 13?", "20": "Por que meu pedido 20 foi cancelado?"},
        "model": "modelo",
    },
    "en": {
        "tagline": "Chat with <b>Téo</b>, the virtual assistant. He checks prices, stock, orders and the store policies.",
        "fict": "Fictional store · demo of a technical assignment",
        "date": "Simulated date", "lang": "Language", "tools": "Show tools used", "new": "New conversation",
        "placeholder": "Type your message…", "send": "Send", "try_label": "Try",
        "empty": "Ask about an instrument, an order or the store rules.",
        "orders": "Test orders", "orders_intro": "Fictional data from the assignment. Status is computed for the simulated date.",
        "customer": "Customer", "contact": "Contact", "item": "Item", "bought": "Purchased", "total": "Total",
        "tracking": "Tracking", "eta": "Expected", "reason": "Reason", "ask": "Ask",
        "not_yet": "Does not exist yet on this date (placed on {d}).",
        "st": {"pending": "Awaiting payment", "confirmed": "Being prepared", "shipped": "On the way",
               "late": "Late", "delivered": "Delivered", "cancelled": "Cancelled", "future": "Out of range"},
        "typing": "_Téo is typing…_", "tools_title": "Tools used", "limit": "This conversation reached the demo limit. Click New conversation.",
        "examples": ["How much is the Takamine GD20?", "Which guitars under R$1000?", "What's the difference between the Yamaha C40 and C70?",
                     "Where is the store?", "Are you open now?", "Do you sell guitar strings?"],
        "asks": {"7": "I regret my purchase, can I return order 7?", "8": "Where is my order 8?",
                 "3": "I want to check order 3 (get the e-mail wrong 3 times to see the lock)",
                 "13": "What's the status of order 13?", "20": "Why was my order 20 cancelled?"},
        "model": "model",
    },
    "es": {
        "tagline": "Habla con <b>Téo</b>, el asistente virtual. Consulta precios, stock, pedidos y las políticas de la tienda.",
        "fict": "Tienda ficticia · demostración de una prueba técnica",
        "date": "Fecha simulada", "lang": "Idioma", "tools": "Mostrar herramientas consultadas", "new": "Nueva conversación",
        "placeholder": "Escribe tu mensaje…", "send": "Enviar", "try_label": "Prueba",
        "empty": "Pregunta por un instrumento, un pedido o las reglas de la tienda.",
        "orders": "Pedidos de prueba", "orders_intro": "Datos ficticios del enunciado. El estado se calcula para la fecha simulada.",
        "customer": "Cliente", "contact": "Contacto", "item": "Artículo", "bought": "Compra", "total": "Total",
        "tracking": "Seguimiento", "eta": "Previsión", "reason": "Motivo", "ask": "Pregunta",
        "not_yet": "Todavía no existe en esta fecha (pedido del {d}).",
        "st": {"pending": "Esperando pago", "confirmed": "En preparación", "shipped": "En camino",
               "late": "Atrasado", "delivered": "Entregado", "cancelled": "Cancelado", "future": "Fuera de fecha"},
        "typing": "_Téo está escribiendo…_", "tools_title": "Herramientas consultadas", "limit": "Esta conversación llegó al límite de la demo. Haz clic en Nueva conversación.",
        "examples": ["¿Cuánto cuesta el Takamine GD20?", "¿Qué guitarras hay por menos de R$1000?", "¿Qué diferencia hay entre el Yamaha C40 y el C70?",
                     "¿Dónde queda la tienda?", "¿Están abiertos ahora?", "¿Venden cuerdas para guitarra?"],
        "asks": {"7": "Me arrepentí, ¿puedo devolver mi pedido 7?", "8": "¿Dónde está mi pedido 8?",
                 "3": "Quiero consultar el pedido 3 (equivoca el e-mail 3 veces para ver el bloqueo)",
                 "13": "¿Cuál es el estado del pedido 13?", "20": "¿Por qué se canceló mi pedido 20?"},
        "model": "modelo",
    },
}
TEST_ORDERS = ["7", "8", "3", "13", "20"]
CANCEL_REASONS = {"en": {"Endereço de entrega inválido informado pelo cliente": "Invalid delivery address given by the customer"},
                  "es": {"Endereço de entrega inválido informado pelo cliente": "Dirección de entrega inválida informada por el cliente"}}


def date_choices(lang: str) -> list[tuple[str, str]]:
    return [(d[IDX[lang]], d[0]) for d in DATES]


def fmt_date(iso: str | None, lang: str) -> str:
    if not iso:
        return "—"
    d = date.fromisoformat(iso)
    return d.strftime("%m/%d/%Y") if lang == "en" else d.strftime("%d/%m/%Y")


def fmt_brl(v: float) -> str:
    return "R$ " + f"{v:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


# ------------------------------------------------------------------ order cards

def order_cards(now_value: str, lang: str) -> str:
    t = T[lang]
    db = store._db()
    cards = []
    with LOCK:
        clock.set_now(now_value)
        today = clock.today()
        for oid in TEST_ORDERS:
            raw = db["orders"][oid]
            c = db["customers"][raw["customer_id"]]
            items = ", ".join(db["products"][i["product_id"]]["name"] for i in db["items"]
                              if i["order_id"] == oid and i["product_id"] in db["products"])
            exists = date.fromisoformat(raw["order_date"]) <= today
            o = store.order_details(oid) if exists else None
            key = "future" if not exists else ("late" if o.get("late") else o["status"])
            rows = [(t["customer"], html.escape(c["name"])),
                    (t["contact"], f"<code>{html.escape(c['email'])}</code><br><span class='muted'>{html.escape(c['phone'])}</span>"),
                    (t["item"], html.escape(items)),
                    (t["bought"], f"{fmt_date(raw['order_date'], lang)} · {t['total']} {fmt_brl(float(raw['total_brl']))}")]
            if raw["tracking_code"]:
                rows.append((t["tracking"], f"<code>{raw['tracking_code']}</code>"))
            if raw["estimated_delivery"]:
                rows.append((t["eta"], fmt_date(raw["estimated_delivery"], lang)))
            if raw["status"] == "cancelled" and raw["notes"]:
                rows.append((t["reason"], html.escape(CANCEL_REASONS.get(lang, {}).get(raw["notes"], raw["notes"]))))
            body = "".join(f"<dt>{k}</dt><dd>{v}</dd>" for k, v in rows)
            note = (f"<p class='card-note'>{t['not_yet'].format(d=fmt_date(raw['order_date'], lang))}</p>"
                    if not exists else f"<p class='card-ask'><span>{t['ask']}</span> “{html.escape(t['asks'][oid])}”</p>")
            cards.append(f"<article class='order{' is-future' if not exists else ''}'>"
                         f"<header><b>#{oid}</b><span class='badge st-{key}'>{t['st'][key]}</span></header>"
                         f"<dl>{body}</dl>{note}</article>")
    return (f"<div class='orders'><h3>{t['orders']}</h3><p class='muted'>{t['orders_intro']}</p>"
            + "".join(cards) + "</div>")


# ------------------------------------------------------------------ chat

def respond(message: str, history: list, session: dict, now_value: str, lang: str, show_tools: bool):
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
    return {"id": uuid.uuid4().hex, "count": 0}


def header_html(lang: str) -> str:
    t = T[lang]
    return (f"<div class='emp-brand'>"
            f"<div class='emp-logo emp-light'>{(LOGOS / 'emporio-logo-transparente.svg').read_text(encoding='utf-8')}</div>"
            f"<div class='emp-logo emp-dark'>{(LOGOS / 'emporio-logo-madeira.svg').read_text(encoding='utf-8')}</div>"
            f"<p>{t['tagline']}<span class='emp-fict'>{t['fict']} · {t['model']}: {MODEL} ({PROVIDER})</span></p></div>")


def on_language(lang: str, now_value: str):
    t = T[lang]
    return (header_html(lang),
            gr.update(choices=date_choices(lang), value=now_value, label=t["date"]),
            gr.update(label=t["lang"]),
            gr.update(label=t["tools"]),
            gr.update(value=t["new"]),
            gr.update(placeholder=t["placeholder"]),
            gr.update(value=t["send"]),
            gr.update(value=f"<span class='try-label'>{t['try_label']}</span>"),
            *[gr.update(value=e) for e in t["examples"]],
            gr.update(placeholder=t["empty"]),
            order_cards(now_value, lang))


def on_date(now_value: str, lang: str):
    return [], new_session(), order_cards(now_value, lang)


# ------------------------------------------------------------------ layout

CSS = """
:root { --terra:#9C3D22; --ipe:#E8A317; --madeira:#3B2A20; --areia:#F5EEE3; }
.gradio-container { max-width: 1180px !important; margin: 0 auto !important; }
#topbar { align-items: center; gap: 16px; padding: 4px 0 12px; border-bottom: 1px solid var(--border-color-primary); }
.emp-brand { display:flex; flex-wrap:wrap; gap:8px 24px; align-items:center; }
.emp-logo { width:min(100%, 260px); flex:none; }
.emp-logo svg { width:100%; height:auto; display:block; }
.emp-logo svg > rect { display:none; }
.emp-dark { display:none; } .dark .emp-light { display:none; } .dark .emp-dark { display:block; }
.emp-brand p { flex:1 1 260px; min-width:0; margin:0; font-size:14px; line-height:1.5; }
.emp-fict { display:block; margin-top:4px; font-size:12px; opacity:.65; }
#controls { gap: 10px; }
#chatbar { align-items: center; gap: 12px; }
#chatbar button { flex: none; }
#sidebar .orders { max-height: 690px; overflow-y: auto; padding-right: 6px; }
#try-row { gap: 6px; margin-top: -6px; }
.try-label { font-size: 12px; text-transform: uppercase; letter-spacing: .08em; opacity: .7; }
#examples { flex-wrap: wrap; gap: 6px; }
#examples button { flex: 0 1 auto; min-width: 0; font-size: 13px; padding: 4px 12px; }
.orders { display:grid; gap:12px; }
.orders h3 { margin:0; font-family:"Fraunces", Georgia, serif; font-size:20px; }
.orders .muted, .order .muted { opacity:.65; font-size:12px; margin:0; }
.order { border:1px solid var(--border-color-primary); border-radius:10px; padding:12px 14px; background:var(--background-fill-secondary); display:grid; gap:8px; }
.order header { display:flex; justify-content:space-between; align-items:center; gap:8px; }
.order header b { font-family:"Fraunces", Georgia, serif; font-size:18px; font-variant-numeric: tabular-nums; }
.order dl { display:grid; grid-template-columns: 78px 1fr; gap:4px 10px; margin:0; font-size:13px; }
.order dt { opacity:.6; } .order dd { margin:0; min-width:0; overflow-wrap:anywhere; }
.order code { font-size:12px; background:none; padding:0; }
.order.is-future { opacity:.55; }
.card-ask { margin:0; font-size:13px; border-top:1px dashed var(--border-color-primary); padding-top:8px; }
.card-ask span { font-size:11px; text-transform:uppercase; letter-spacing:.08em; opacity:.6; margin-right:4px; }
.card-note { margin:0; font-size:12px; font-style:italic; }
.badge { font-size:11px; font-weight:600; padding:2px 8px; border-radius:999px; white-space:nowrap; }
.st-delivered { background:#E3EFDF; color:#2F5E2A; }
.st-shipped, .st-confirmed { background:#F7E7C2; color:#6B4A06; }
.st-pending { background:#EFE6D8; color:#5E4C3F; }
.st-late, .st-cancelled { background:#F4DCD1; color:#7A2A15; }
.st-future { background:transparent; border:1px solid currentColor; opacity:.7; }
footer { display:none !important; }
"""

THEME = gr.themes.Base(
    primary_hue=gr.themes.Color(c50="#FBF1EC", c100="#F4DCD1", c200="#E9B8A3", c300="#DB8E70", c400="#C9653F",
                                c500="#9C3D22", c600="#87341D", c700="#6E2A17", c800="#552112", c900="#3D170C",
                                c950="#2A1008"),
    neutral_hue=gr.themes.Color(c50="#FBF7F1", c100="#F5EEE3", c200="#E2D6C5", c300="#CBBBA6", c400="#A8937D",
                                c500="#7A6656", c600="#5E4C3F", c700="#4A3A2F", c800="#3B2A20", c900="#2A1F18",
                                c950="#1E1611"),
    font=[gr.themes.GoogleFont("Inter"), "system-ui", "sans-serif"],
    font_mono=["ui-monospace", "Menlo", "monospace"],
    radius_size=gr.themes.sizes.radius_md,
).set(
    body_background_fill="#F5EEE3", body_background_fill_dark="#1E1611",
    background_fill_secondary="#FBF7F1", background_fill_secondary_dark="#2A1F18",
    button_primary_background_fill="#9C3D22", button_primary_background_fill_hover="#87341D",
    button_primary_text_color="#F5EEE3",
    button_primary_background_fill_dark="#D2693F", button_primary_text_color_dark="#1E1611",
)

HEAD = ('<link rel="preconnect" href="https://fonts.googleapis.com">'
        '<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Fraunces:opsz,wght@9..144,600&display=swap">')

L0 = "pt-BR"
with gr.Blocks(title="Téo · Empório da Música", fill_height=True) as demo:
    session = gr.State(new_session)
    with gr.Row(elem_id="topbar", equal_height=True):
        with gr.Column(scale=3, min_width=300):
            brand = gr.HTML(header_html(L0))
        with gr.Column(scale=2, min_width=300, elem_id="controls"):
            with gr.Row():
                date_dd = gr.Dropdown(date_choices(L0), value=DATES[0][0], label=T[L0]["date"], scale=3)
                lang_dd = gr.Dropdown([(n, v) for v, n in LANGS], value=L0, label=T[L0]["lang"], scale=2)
    with gr.Row(equal_height=False):
        with gr.Column(scale=7, min_width=340):
            with gr.Row(elem_id="chatbar", equal_height=True):
                show_tools = gr.Checkbox(value=True, label=T[L0]["tools"], container=False, scale=4)
                new = gr.Button(T[L0]["new"], size="sm", variant="secondary", scale=1, min_width=150)
            chat = gr.Chatbot(height=560, avatar_images=(None, AVATAR), show_label=False, layout="bubble",
                              placeholder=T[L0]["empty"])
            with gr.Row():
                box = gr.Textbox(placeholder=T[L0]["placeholder"], show_label=False, scale=6, autofocus=True)
                send = gr.Button(T[L0]["send"], variant="primary", scale=1, min_width=90)
            try_label = gr.HTML(f"<span class='try-label'>{T[L0]['try_label']}</span>", padding=False)
            with gr.Row(elem_id="examples"):
                example_btns = [gr.Button(e, size="sm", variant="secondary") for e in T[L0]["examples"]]
        with gr.Column(scale=4, min_width=280, elem_id="sidebar"):
            orders = gr.HTML(order_cards(DATES[0][0], L0))

    inputs = [box, chat, session, date_dd, lang_dd, show_tools]
    box.submit(respond, inputs, [box, chat, session], concurrency_limit=1)
    send.click(respond, inputs, [box, chat, session], concurrency_limit=1)
    for b in example_btns:
        b.click(lambda v: v, b, box)
    new.click(lambda: ([], new_session()), None, [chat, session])
    date_dd.change(on_date, [date_dd, lang_dd], [chat, session, orders])
    lang_dd.change(on_language, [lang_dd, date_dd],
                   [brand, date_dd, lang_dd, show_tools, new, box, send, try_label, *example_btns, chat, orders])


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
    demo.launch(theme=THEME, css=CSS, head=HEAD, allowed_paths=[str(LOGOS)],
                favicon_path=AVATAR, server_name=os.environ.get("HOST", "127.0.0.1"),
                server_port=int(os.environ.get("PORT", "7860")))
