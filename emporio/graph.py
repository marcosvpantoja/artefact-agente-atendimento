"""Téo, the customer-service agent, as a lean LangGraph graph (decision D-38).

LangGraph owns only three things: the agent <-> tools loop, the conversation state
(identity gate, pending complaint) and the saved history (SQLite checkpointer).
Everything else is plain Python, tested without the model or the framework:

    models.py   which model answers (free-model chain, pauses, fallbacks)
    prompt.py   system prompt, manual sections and end-of-context notes
    tools.py    tool schemas and their execution (business rules in store, returns, ...)
    routing.py  plain-rule reading of the customer's messages; tool calls made by the code
    guards.py   checks on each reply (rules the models broke, enforced in code)

    START -> agent --(tool calls?)--> tools -> agent ... -> END
"""
from __future__ import annotations

import json
import os
import re
from typing import Annotated, TypedDict

from langchain_core.messages import AnyMessage, HumanMessage, SystemMessage, ToolMessage
from langgraph.graph import END, START, StateGraph
from langgraph.graph.message import add_messages

from .bubbles import split_messages
from .guards import INTERNAL, _promised_without_acting, check_reply
from .models import NOTICES, USED, _rate_limited, ask_model, notice
from .prompt import context_notes, system_prompt
from .routing import _tool_called_this_turn, forced_tool_call, pre_route, written_language
from .tools import run_tool, with_text_prices


class State(TypedDict, total=False):
    messages: Annotated[list[AnyMessage], add_messages]
    gate: dict  # identity.Gate as a plain dict
    pending_complaint: dict | None  # summary waiting for the customer's "yes" (D-36)
    turn: int  # number of customer messages so far
    language: str  # reply language chosen in the web page (default: Brazilian Portuguese)


def agent_node(state: State) -> dict:
    if direct := pre_route(state["messages"], state):
        return {"messages": [direct]}
    msgs = [SystemMessage(system_prompt()), *state["messages"], *context_notes(state["messages"], state.get("language"), state.get("gate"))]
    reply = ask_model(msgs)
    if not reply.tool_calls and not _tool_called_this_turn(state["messages"]):
        # Fallback (D-49): unambiguous request without a tool call -> the code calls the tool itself.
        # Checked first: it costs no extra model call, so it is also the fastest fix.
        if forced := forced_tool_call(state["messages"], state):
            reply = forced
        # Guardrail: a promise to check something must come with the tool call that checks it.
        elif _promised_without_acting(reply):
            fix = HumanMessage(INTERNAL + "Você disse que ia verificar, mas não chamou nenhuma ferramenta. "
                               "Chame a ferramenta agora com os dados que o cliente já informou, ou peça só o dado que falta.")
            reply = ask_model([*msgs, reply, fix])
    reply = check_reply(reply, msgs, state)
    return {"messages": [reply]}


def tools_node(state: State) -> dict:
    last = state["messages"][-1]
    messages, merged = [], {}
    for call in last.tool_calls:
        result, updates = run_tool(call["name"], call.get("args") or {}, {**state, **merged})
        merged.update(updates)
        messages.append(ToolMessage(json.dumps(with_text_prices(result), ensure_ascii=False),
                                    tool_call_id=call["id"], name=call["name"]))
    return {"messages": messages, **merged}


def route(state: State) -> str:
    last = state["messages"][-1]
    return "tools" if getattr(last, "tool_calls", None) else END


def build(checkpointer=None):
    g = StateGraph(State)
    g.add_node("agent", agent_node)
    g.add_node("tools", tools_node)
    g.add_edge(START, "agent")
    g.add_conditional_edges("agent", route, ["tools", END])
    g.add_edge("tools", "agent")
    return g.compile(checkpointer=checkpointer)


MAX_STEPS = 12  # recursion limit per customer message (agent + tools nodes)
FALLBACK = ("Desculpa, me enrolei aqui. Pode repetir? Se preferir, fale com a equipe no "
            "WhatsApp (67) 3321-4500.")


_PRICE_TRANSLATIONS = {
    "en": [(r"\bno PIX\b", "with PIX"), (r",? ou até (\d+)x de (R\$ ?[\d.,]+) sem juros", r", or up to \1x of \2 interest-free"),
           (r"\bsem juros\b", "interest-free")],
    "es": [(r"\bno PIX\b", "con PIX"), (r",? ou até (\d+)x de (R\$ ?[\d.,]+) sem juros", r", o hasta \1x de \2 sin intereses"),
           (r"\bsem juros\b", "sin intereses")],
}


def localize_prices(text: str, language: str = "pt-BR") -> str:
    """The price sentence is written by the code in Portuguese (D-57) and the model copies it; in English
    or Spanish only its words are translated. Values stay in reais (R$), as in the store (D-66)."""
    for pat, rep in _PRICE_TRANSLATIONS.get(language, []):
        text = re.sub(pat, rep, text)
    return text


class Teo:
    """Thin wrapper used by the CLI and the evaluation: one instance per conversation id."""

    def __init__(self, graph, conversation_id: str = "default"):
        self.graph = graph
        self.config = {"configurable": {"thread_id": conversation_id}, "recursion_limit": MAX_STEPS}

    def reply(self, text: str, language: str = "pt-BR") -> str:
        snapshot = self.graph.get_state(self.config)
        turn = (snapshot.values.get("turn") or 0) + 1 if snapshot and snapshot.values else 1
        if language == "pt-BR":  # default page language: follow the customer's language (routing)
            language = written_language(text) or language
        NOTICES.clear()
        USED.clear()
        self.notices = NOTICES
        try:
            out = self.graph.invoke({"messages": [HumanMessage(text)], "turn": turn, "language": language}, self.config)
        except Exception as e:  # recursion limit or model error: never crash the chat
            if os.environ.get("EMPORIO_DEBUG"):
                raise
            notice("error", "quota" if _rate_limited(e) else "model_error", error=type(e).__name__)
            self.notices = list(NOTICES)
            return FALLBACK + f" ({type(e).__name__})"
        self.notices = list(NOTICES)
        self.models_used = list(dict.fromkeys(USED))
        return localize_prices((out["messages"][-1].text or "").strip(), language) or FALLBACK

    def reply_messages(self, text: str, language: str = "pt-BR") -> list[str]:
        """The reply split into WhatsApp-style messages (D-55)."""
        return split_messages(self.reply(text, language))

    def tool_calls(self) -> list[dict]:
        """Tool calls made in the last customer turn (used by the evaluation)."""
        msgs = self.graph.get_state(self.config).values.get("messages", [])
        calls = []
        for m in reversed(msgs):
            if isinstance(m, HumanMessage):
                break
            calls = [*(getattr(m, "tool_calls", None) or []), *calls]
        return [{"name": c["name"], "args": c.get("args", {})} for c in calls]
