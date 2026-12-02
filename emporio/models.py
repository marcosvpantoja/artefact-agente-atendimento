"""The free-model chain (D-54, D-59, D-60, D-67): which provider and model answer, and what
happens when one runs out of quota, is busy or slow. Everything here is about calling a model;
what Téo says is decided elsewhere (prompt, tools, guards)."""
from __future__ import annotations

import json
import os
import re
import time
import uuid
from functools import lru_cache

from langchain_core.messages import AIMessage, AnyMessage
from langchain_ollama import ChatOllama

from . import env
from .tools import TOOLS

env.load()  # .env with EMPORIO_PROVIDER / API keys, if present (git-ignored)

# Provider switch (D-54). Default: Gemini 3.5 Flash Lite (free tier), the evaluated setup.
# "ollama" runs a local model (qwen2.5:7b) with no internet or API key; "groq" uses Groq only.
PROVIDER = os.environ.get("EMPORIO_PROVIDER", "gemini").lower()
OLLAMA_URL = os.environ.get("OLLAMA_URL", "http://127.0.0.1:11434")
DEFAULT_MODELS = {"ollama": "qwen2.5:7b", "gemini": "gemini-3.5-flash-lite", "groq": "openai/gpt-oss-120b"}
API_KEYS = {"gemini": "GEMINI_API_KEY", "groq": "GROQ_API_KEY"}
BASE_URLS = {"groq": "https://api.groq.com/openai/v1"}
MODEL = os.environ.get("EMPORIO_MODEL", DEFAULT_MODELS.get(PROVIDER, DEFAULT_MODELS["gemini"]))
# D-59/D-60: a chain of free models. When one runs out of quota, Téo moves to the next instead of
# failing the customer: main model -> reserve of the same provider -> Groq (only if GROQ_API_KEY is set).
FALLBACK_MODEL = os.environ.get("EMPORIO_FALLBACK_MODEL", {"gemini": "gemini-3.1-flash-lite"}.get(PROVIDER, ""))
GROQ_MODEL = os.environ.get("EMPORIO_GROQ_MODEL", DEFAULT_MODELS["groq"])
# D-67: on Groq's free tier each model has its own tokens-per-minute limit (8,000) and one Téo reply
# uses ~4,000 tokens per call. Instead of waiting up to a minute, a busy model hands over to the next.
GROQ_MODELS = [GROQ_MODEL] + [m for m in os.environ.get(
    "EMPORIO_GROQ_MODELS", "openai/gpt-oss-20b,qwen/qwen3.8-27b").split(",") if m and m != GROQ_MODEL]
# D-61: Gemini 3 "thinks" before answering, at its highest level by default. Téo's hard rules live
# in code, so a low level is enough and answers come back faster. Empty value = model default.
THINKING = os.environ.get("EMPORIO_THINKING", "low")
CHAIN = [(PROVIDER, MODEL)]
if FALLBACK_MODEL:
    CHAIN.append((PROVIDER, FALLBACK_MODEL))
if os.environ.get("GROQ_API_KEY") and PROVIDER != "groq":
    CHAIN.extend(("groq", m) for m in GROQ_MODELS)
elif PROVIDER == "groq":
    CHAIN.extend(("groq", m) for m in GROQ_MODELS[1:])
ACTIVE = {"step": 0}  # position in CHAIN; process-wide, because quotas are per API key
# D-67: models set aside for a while: {model: (until_epoch, reason)}. reason: "daily" (quota gone
# today), "busy" (per-minute limit, until the provider says), "slow" (timeout or server error, 5 min).
PAUSED: dict[str, tuple[float, str]] = {}
USED: list[str] = []  # models that answered during the current reply (evaluation report)
SLOW_PAUSE = 300

# Status lines for the interface (D-60): problems are shown outside the chat bubbles.
# kind: "wait" (calls-per-minute limit, waiting), "warn" (moved to a reserve model),
# "error" (no model could answer). Filled during a reply, read by Teo.reply.
NOTICES: list[dict] = []


def notice(kind: str, code: str, **info) -> None:
    if not any(n["code"] == code and n.get("model") == info.get("model") for n in NOTICES):
        NOTICES.append({"kind": kind, "code": code, **info})


def active_model() -> str:
    return CHAIN[ACTIVE["step"]][1]


def active_provider() -> str:
    return CHAIN[ACTIVE["step"]][0]
NUM_CTX = 16384  # the full manual (~4.5k tokens) + history must fit; Ollama's default would truncate it


@lru_cache(maxsize=1)
def llm(provider: str | None = None, model: str | None = None):
    provider = provider or active_provider()
    model = model or active_model()
    if provider == "gemini":
        # Native client (D-54): Gemini 3 requires its "thought signatures" to be sent back with
        # tool calls, which the generic OpenAI-compatible client drops (HTTP 400 on the 2nd call).
        from langchain_google_genai import ChatGoogleGenerativeAI
        key = os.environ.get("GEMINI_API_KEY")
        if not key:
            raise RuntimeError("EMPORIO_PROVIDER=gemini requires GEMINI_API_KEY (in the environment or .env)")
        extra = {"thinking_level": THINKING} if THINKING else {}
        # No hidden client retries: _call waits (with a notice) or the chain moves on (D-60).
        return ChatGoogleGenerativeAI(model=model, google_api_key=key, temperature=0, timeout=20,
                                      max_retries=0, **extra).bind_tools(TOOLS)
    if provider in API_KEYS:
        from langchain_openai import ChatOpenAI  # optional dependency, only for hosted models
        key = os.environ.get(API_KEYS[provider])
        if not key:
            raise RuntimeError(f"provider {provider} requires {API_KEYS[provider]} (in the environment or .env)")
        extra = {}
        if provider == "groq" and model.startswith("openai/gpt-oss"):
            extra["reasoning_effort"] = "low"  # D-67: ~20% fewer tokens per call, same tool calls
        elif provider == "groq" and model.startswith("qwen/"):
            extra["reasoning_effort"] = "none"  # D-67: it sometimes thought for 9 s before a tool call
        # No hidden client retries: a per-minute wait goes through _call and shows as a notice.
        return ChatOpenAI(model=model, base_url=BASE_URLS[provider], api_key=key, temperature=0,
                          timeout=60, max_retries=0, **extra).bind_tools(TOOLS)
    if provider != "ollama":
        raise RuntimeError(f"unknown EMPORIO_PROVIDER: {provider} (use 'gemini', 'groq' or 'ollama')")
    return ChatOllama(model=model, base_url=OLLAMA_URL, temperature=0, seed=7, num_ctx=NUM_CTX,
                      keep_alive="1h").bind_tools(TOOLS)  # stay loaded: reloading costs seconds


TOOL_NAMES = {t.__name__ for t in TOOLS}
_JSON_CALL = re.compile(r"\{\s*\"name\"\s*:\s*\"(\w+)\"\s*,\s*\"arguments\"\s*:\s*(\{.*?\})\s*\}", re.S)


_DAILY = re.compile(r"PerDay|per day|\bRPD\b|\bTPD\b", re.I)


_TRANSIENT = re.compile(r"\b(429|413|498|500|502|503)\b|RESOURCE_EXHAUSTED|UNAVAILABLE|overloaded|high demand|Deadline", re.I)


def _rate_limited(e: Exception) -> bool:
    """Rate limits and temporary provider errors: waiting or the next model in the chain helps."""
    name = type(e).__name__
    return "RateLimit" in name or "Timeout" in name or bool(_TRANSIENT.search(str(e)[:500]))


def _portable(msgs: list[AnyMessage], provider: str) -> list[AnyMessage]:
    """Gemini keeps replies as lists of parts (with thought signatures). Other providers expect
    plain text, so a conversation that moves off Gemini mid-way is flattened for them."""
    if provider == "gemini":
        return msgs
    return [m.model_copy(update={"content": m.text}) if isinstance(m, AIMessage) and not isinstance(m.content, str)
            else m for m in msgs]


def _retry_after(e: Exception) -> float:
    """Seconds the provider asks to wait ("try again in 7.5s" / "retry in 12s"), else 20."""
    m = re.search(r"(?:try again|retry) in (?:(\d+)m)?([\d.]+)s", str(e)[:800])
    return (int(m.group(1) or 0) * 60 + float(m.group(2))) if m else 20.0


def _call(provider: str, model: str, msgs: list[AnyMessage]) -> AIMessage:
    """One attempt on one model. Waiting and changing models is ask_model's job (D-67)."""
    return llm(provider, model).invoke(_portable(msgs, provider))


def _pause(model: str, e: Exception) -> str:
    """Sets a model aside after a failure and says why: daily, busy or slow (D-67)."""
    text = str(e)
    if _DAILY.search(text):
        reason, secs = "daily", 6 * 3600
    elif "RateLimit" in type(e).__name__ or re.search(r"\b429\b|RESOURCE_EXHAUSTED", text[:500]):
        reason, secs = "busy", _retry_after(e) + 1
    else:
        reason, secs = "slow", SLOW_PAUSE
    PAUSED[model] = (time.time() + secs, reason)
    return reason


def _candidates() -> list[int]:
    """Chain positions to try now: from the active one on, skipping models set aside. If every
    model is set aside, the one that comes back first (it will be waited for)."""
    now = time.time()
    steps = list(range(ACTIVE["step"], len(CHAIN)))
    free = [s for s in steps if PAUSED.get(CHAIN[s][1], (0, ""))[0] <= now]
    return free or [min(steps, key=lambda s: PAUSED[CHAIN[s][1]][0])]


MAX_WAIT = 45  # seconds a reply may spend waiting for a busy model before giving up


def ask_model(msgs: list[AnyMessage]) -> AIMessage:
    """One model call along the free-model chain (D-59, D-60, D-67): one attempt per model; a model
    that fails is set aside (daily / busy / slow) and the next one answers. Only when every model is
    set aside does Téo wait, and only as long as the provider says the first one needs.
    Gemini returns content as a list of parts: a plain-text reply is flattened to a string; a
    tool-call reply is kept as is, because its parts carry the "thought signature" (D-54)."""
    first, waited, reply, last_error = ACTIVE["step"], 0.0, None, None
    for _ in range(2 * len(CHAIN) + 2):
        now = time.time()
        paused_first = PAUSED.get(CHAIN[first][1], (0, ""))
        step = _candidates()[0]
        provider, model = CHAIN[step]
        until = PAUSED.get(model, (0, ""))[0]
        if until > now:  # every model is set aside: wait for the first one back
            if waited + (until - now) > MAX_WAIT:
                break
            notice("wait", "rate_limit", model=model)
            time.sleep(until - now)
            waited += until - now
        elif step != first and paused_first[0] > now and not any(n["code"] == "fallback" for n in NOTICES):
            notice("warn", "fallback", model=model, main=CHAIN[first][1],
                   daily=paused_first[1] == "daily", reason=paused_first[1])
        try:
            reply = _call(provider, model, msgs)
            USED.append(model)
            break
        except Exception as e:  # noqa: BLE001
            if not _rate_limited(e):
                raise
            last_error = e
            why = _pause(model, e)
            nxt = CHAIN[_candidates()[0]][1]
            label = {"daily": "cota diária esgotada", "busy": "limite por minuto", "slow": "sem resposta a tempo"}[why]
            print(f"[téo] {model}: {label} ({type(e).__name__}: {str(e)[:200]}); usando {nxt}", flush=True)
            if nxt != model:
                notice("warn", "fallback", model=nxt, main=model, daily=why == "daily", reason=why)
            if why == "daily" and step == ACTIVE["step"] and step + 1 < len(CHAIN):
                ACTIVE["step"] = step + 1  # the quota does not come back today
    if reply is None:
        raise last_error or RuntimeError("no model available")
    if isinstance(reply.content, str) and "<think>" in reply.content:  # reasoning models on Groq
        reply = reply.model_copy(update={"content": re.sub(r"<think>.*?</think>\s*", "", reply.content, flags=re.S)})
    if not reply.tool_calls and not isinstance(reply.content, str):
        reply = reply.model_copy(update={"content": reply.text})
    return recover_text_tool_calls(reply)


def recover_text_tool_calls(reply: AIMessage) -> AIMessage:
    """Small local models sometimes write the tool call as JSON in the text instead of using the
    tool-call channel. Turn those into real tool calls so the loop still runs the tool."""
    if reply.tool_calls or not reply.content:
        return reply
    calls = []
    for i, m in enumerate(_JSON_CALL.finditer(reply.content)):
        if m.group(1) in TOOL_NAMES:
            try:
                calls.append({"name": m.group(1), "args": json.loads(m.group(2)),
                              "id": f"text_call_{uuid.uuid4().hex[:8]}_{i}", "type": "tool_call"})
            except json.JSONDecodeError:
                pass
    return AIMessage(content="", tool_calls=calls) if calls else reply
