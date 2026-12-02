"""Web chat for Téo (Gradio). Same graph and rules as the CLI; brand from docs/brand.

    python app.py                                   # local model (Ollama)
    EMPORIO_PROVIDER=openrouter OPENROUTER_API_KEY=... python app.py   # hosted demo (D-43)

Each browser tab is its own conversation. The simulated "now" can be changed per message
from the page, so the evaluator can reproduce date-dependent scenarios (D-20, D-23).
"""
from __future__ import annotations

import os
import threading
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

TOOL_LABELS = {
    "buscar_produtos": "buscou no catálogo", "detalhar_produto": "consultou o produto",
    "sugerir_por_orcamento": "buscou opções no orçamento", "comparar_produtos": "comparou os produtos",
    "consultar_pedido": "consultou o pedido", "verificar_devolucao": "verificou prazos de devolução",
    "dados_da_loja": "consultou endereço e horário", "registrar_reclamacao": "registro de reclamação",
}

EXAMPLES = [
    "Quanto custa o Takamine GD20?",
    "Quais opções de violões disponíveis custando até R$1000?",
    "Qual a diferença entre o Yamaha C40 e o Yamaha C70?",
    "Me arrependi da minha compra, posso devolver meu pedido 7?",
    "Qual o endereço da loja?",
    "Vocês têm encordoamento pra violão?",
]

TEST_DATA = """**Dados de teste (fictícios, do próprio enunciado)**

| Nº | Situação | E-mail do cadastro |
|---|---|---|
| 7 | entregue em 17/02 (ukulele) | `leticia.rocha@jmail.com` |
| 8 | enviado, previsão 28/02 | `anacarol.ferreira@coldmail.com` |
| 3 | entregue | `isabela.moreira@jmail.com` |

**Agora simulado:** os dados vão de out/2025 a mar/2026, então o Téo "vive" em 25/03/2026 às 10h.
Para ver a devolução dentro dos 7 dias, use 2026-02-22. Para a loja fechada, 2026-03-25T20:00."""


def respond(message: str, history: list, session: dict, now_value: str, show_tools: bool):
    message = (message or "").strip()
    if not message:
        return "", history, session
    history = history + [{"role": "user", "content": message}]
    if session["count"] >= MAX_MESSAGES:
        history.append({"role": "assistant", "content": "Esta conversa atingiu o limite da demonstração. "
                                                         "Clique em Nova conversa para recomeçar."})
        return "", history, session
    try:
        clock.parse(now_value)
    except ValueError:
        history.append({"role": "assistant", "content": f"Data simulada inválida: {now_value!r}. "
                                                         "Use o formato 2026-03-25 ou 2026-03-25T20:00."})
        return "", history, session
    with LOCK:
        clock.set_now(now_value)
        teo = Teo(GRAPH, session["id"])
        answer = teo.reply(message)
        calls = teo.tool_calls()
    session = {**session, "count": session["count"] + 1}
    if show_tools and calls:
        lines = "\n".join(f"- `{c['name']}` {c['args']}" for c in calls)
        title = " · ".join(dict.fromkeys(TOOL_LABELS.get(c["name"], c["name"]) for c in calls))
        history.append({"role": "assistant", "content": lines, "metadata": {"title": f"Téo {title}"}})
    history.append({"role": "assistant", "content": answer})
    return "", history, session


def new_session() -> dict:
    return {"id": uuid.uuid4().hex, "count": 0}


def reset():
    return [], new_session()


HEADER = f"""
<div class="emp-header">
  <div class="emp-logo emp-light">{(LOGOS / "emporio-logo-transparente.svg").read_text(encoding="utf-8")}</div>
  <div class="emp-logo emp-dark">{(LOGOS / "emporio-logo-madeira.svg").read_text(encoding="utf-8")}</div>
  <p>Converse com o <b>Téo</b>, o atendente virtual. Ele consulta preços, estoque, pedidos e as políticas da loja.
  <span class="emp-fict">Loja fictícia · demonstração de um teste técnico · modelo: {MODEL} ({PROVIDER})</span></p>
</div>
"""

CSS = """
:root { --terra:#9C3D22; --ipe:#E8A317; --madeira:#3B2A20; --areia:#F5EEE3; }
.gradio-container { max-width: 1080px !important; margin: 0 auto !important; }
.emp-header { display:flex; flex-wrap:wrap; gap:12px 28px; align-items:center; padding:8px 0 4px; }
.emp-logo { width:min(100%, 300px); flex:none; }
.emp-logo svg { width:100%; height:auto; display:block; }
.emp-logo svg > rect { display:none; }
.emp-dark { display:none; }
.dark .emp-light { display:none; }
.dark .emp-dark { display:block; }
.emp-header p { flex:1 1 280px; min-width:0; margin:0; font-size:15px; }
.emp-fict { display:block; margin-top:6px; font-size:12px; opacity:.7; }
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
).set(
    body_background_fill="#F5EEE3", body_background_fill_dark="#1E1611",
    button_primary_background_fill="#9C3D22", button_primary_background_fill_hover="#87341D",
    button_primary_text_color="#F5EEE3",
    button_primary_background_fill_dark="#D2693F", button_primary_text_color_dark="#1E1611",
)

HEAD = ('<link rel="preconnect" href="https://fonts.googleapis.com">'
        '<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Fraunces:opsz,wght@9..144,600&display=swap">')

with gr.Blocks(title="Téo · Empório da Música", fill_height=True) as demo:
    session = gr.State(new_session)
    gr.HTML(HEADER)
    with gr.Row(equal_height=False):
        with gr.Column(scale=3, min_width=320):
            chat = gr.Chatbot(height=520, avatar_images=(None, AVATAR), show_label=False, layout="bubble",
                              placeholder="Pergunte sobre um instrumento, um pedido ou as regras da loja.")
            with gr.Row():
                box = gr.Textbox(placeholder="Escreva sua mensagem…", show_label=False, scale=5, autofocus=True)
                send = gr.Button("Enviar", variant="primary", scale=1, min_width=90)
            gr.Examples(EXAMPLES, inputs=box, label="Experimente")
        with gr.Column(scale=2, min_width=260):
            now_box = gr.Textbox(value=clock.DEFAULT_NOW, label="Agora simulado (data e hora do Téo)")
            show_tools = gr.Checkbox(value=True, label="Mostrar as ferramentas que o Téo consultou")
            new = gr.Button("Nova conversa")
            gr.Markdown(TEST_DATA)

    inputs = [box, chat, session, now_box, show_tools]
    box.submit(respond, inputs, [box, chat, session], concurrency_limit=1)
    send.click(respond, inputs, [box, chat, session], concurrency_limit=1)
    new.click(reset, None, [chat, session])


if __name__ == "__main__":
    demo.launch(theme=THEME, css=CSS, head=HEAD, allowed_paths=[str(LOGOS)],
                favicon_path=AVATAR, server_name=os.environ.get("HOST", "127.0.0.1"),
                server_port=int(os.environ.get("PORT", "7860")))
