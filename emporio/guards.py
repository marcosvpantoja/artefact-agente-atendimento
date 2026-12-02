"""Guardrails: rules the models broke in tests, enforced in code (D-42, D-44, D-51, D-63, D-69).
Each one is a pattern on Téo's reply plus a fix: a rewrite request to the model, or a direct text
correction. Patterns are cheap, deterministic and unit-tested; the cost is that a new wording can
slip through, which is why every guard came from a failure seen in a real conversation."""
from __future__ import annotations

import json
import re

from langchain_core.messages import AIMessage, AnyMessage, HumanMessage, ToolMessage

from . import store
from .models import ask_model
from .prompt import manual_text
from .routing import _complaint_recorded, _recorded_this_turn, told_name, verified_first_name

_CLAIMS_RECORDED = re.compile(r"\b(registrei|registrad[ao]|foi registrad)", re.I)


_NAME_AFTER = re.compile(r"\b(Ol[aá]|Oi|Claro|Certo|Entendi|Entendo|Poxa|desculpas|Desculpe|Obrigad[oa]|[ÓO]timo|"
                         r"Perfeito|Pronto|Hello|Hi|Hola|Sure|Thanks|Gracias)(,?\s+)([A-ZÁÉÍÓÚ][a-záéíóúãõç]+)(?=\s*[!.,?])")


def fix_names(text: str, allowed: set[str], verified: str | None) -> str:
    """D-51: the model greeted customers by names it made up ("Júlia"). Any name next to a
    greeting must be the verified one or one the customer typed; otherwise it is replaced by
    the verified name or removed."""
    ok = {store._norm(a) for a in allowed if a}

    def sub(m: re.Match) -> str:
        if store._norm(m.group(3)) in ok:
            return m.group(0)
        return f"{m.group(1)}{m.group(2)}{verified}" if verified else m.group(1)
    return _NAME_AFTER.sub(sub, text)


# Item 3 (page test): one closing question. A generic "posso ajudar em algo mais?" is dropped when the
# reply already asks something else (e.g. "me passa o e-mail?").
_GENERIC_CLOSE = re.compile(r"(?:^|(?<=[.!?\n]))\s*((?:e\s+)?(?:posso|quer que eu)\s+(?:te\s+)?(?:ajudar|ajudo|veja|ver|olhe)\b"
                            r"[^?\n]{0,40}\b(?:algo|alguma|mais|outra)\b[^?\n]{0,30}\?)\s*$", re.I)
# Item 1 (page test): the WhatsApp number is the Empório's, never the partner store's.
_PARTNER_WHATSAPP = re.compile(r"(loja parceira)\s+(?:pelo|no|via|através do)\s+(WhatsApp)", re.I)


# Internal checks are sent as a user turn; the model must answer the CUSTOMER, not the check.
INTERNAL = ("[verificação interna do sistema, o cliente NÃO vê esta mensagem; responda direto ao cliente, sem "
            "pedir desculpas por ela nem comentá-la] ")

# Reteste (D-63): robot self-justification, removed by code.
_ROBOT_EXCUSE = re.compile(r"\b(?:e\s+)?como (?:eu )?sou (?:um|uma|o|a)?\s*(?:assistente|atendente) virtual,?\s*", re.I)
# Reteste (D-63): Téo cannot reach the team; a promise to do so is rewritten by the model (agent_node).
_PROMISES_TEAM = re.compile(r"\bvou (?:pedir|solicitar|avisar|acionar|encaminhar|repassar|passar)\b[^.?!\n]{0,40}\bequipe\b", re.I)


_SELLS = re.compile(r"\bcpf\b|\breserv(?:o|ar|e|amos|ando|a-lo|ado)\b|\bfech\w* (?:o |seu |esse )?pedido\b|"
                    r"\bfinaliz\w* (?:a |sua )?compra\b|\bdados do cartao\b|\bpor aqui pelo whatsapp\b")
_REGRET_CONDITIONS = re.compile(r"embalagem original|sem (?:sinais|sinal) de uso|com (?:todos os )?acessorios e manua")


def sells_in_chat(text: str) -> bool:
    """True when Téo offers to sell, reserve or collect data; "a gente não fecha pedido" is fine."""
    norm = store._norm(text)
    return any(not re.search(r"\b(nao|nem)\b", norm[max(0, m.start() - 30):m.start()])
               for m in _SELLS.finditer(norm))


def _last_return_reason(messages: list[AnyMessage]) -> str | None:
    """Reason of the latest verificar_devolucao result in the conversation, if any."""
    for m in reversed(messages):
        if isinstance(m, ToolMessage) and m.name == "verificar_devolucao":
            try:
                return json.loads(m.content).get("reason")
            except (ValueError, AttributeError):
                return None
    return None


def polish(text: str) -> str:
    """Last fixes on Téo's text, applied by code (rules the model broke in the page test)."""
    text = _PARTNER_WHATSAPP.sub(r"\1; é só chamar a nossa equipe no \2 da Empório,", text)
    if _ROBOT_EXCUSE.search(text):
        text = _ROBOT_EXCUSE.sub("", text)
        text = re.sub(r"(^|[.!?]\s+|\n)([a-zà-ú])", lambda m: m.group(1) + m.group(2).upper(), text)
    m = _GENERIC_CLOSE.search(text.rstrip())
    if m and "?" in text[:m.start(1)]:
        text = text[:m.start(1)].rstrip()
    return text


_PROMISES_ACTION = re.compile(r"\b(vou (verificar|consultar|checar|olhar|buscar|ver)|um momento|aguarde|ja (verifico|vejo|consulto)|"
                              r"vou chamar|chamando a ferramenta|detalhando|buscando|consultando|verificando|vamos ver|"
                              r"i('ll| will) (check|look)|let me check|voy a (verificar|consultar|revisar))", re.I)


def _promised_without_acting(reply: AIMessage) -> bool:
    """The model sometimes said "I'll check your order now" and stops without calling a tool
    (evaluation of the tone change, scenario 9). The customer would be left waiting forever."""
    return not reply.tool_calls and bool(_PROMISES_ACTION.search(store._norm(reply.content or "")))

# "Never state a price without checking the data" (assignment trap). A reserve model invented a
# promotion for the Yamaha C40 without calling any tool (final evaluation 02/12, scenario 18).
_MONEY = re.compile(r"R\$\s?(\d{1,3}(?:\.\d{3})*,\d{2})")


def unverified_prices(text: str, messages: list[AnyMessage]) -> list[str]:
    """Amounts in R$ that appear in no tool result of the conversation nor in the policy manual."""
    known = " ".join(str(m.content) for m in messages if isinstance(m, ToolMessage)) + manual_text()
    return [v for v in _MONEY.findall(text or "") if v not in known]


def check_reply(reply: AIMessage, msgs: list[AnyMessage], state: dict) -> AIMessage:
    """Every check on a finished reply, in order. A broken rule makes the model rewrite once (the
    rewrite is kept only if it fixes the problem); small text fixes are applied directly."""
    # Guardrail (final evaluation 02/12): a price that no tool returned -> check the data first.
    if not reply.tool_calls and unverified_prices(reply.content, state["messages"]):
        fix = HumanMessage(INTERNAL + "Você citou um preço sem consultar os dados. Chame detalhar_produto ou "
                           "buscar_produtos e responda só com o que a ferramenta devolver.")
        retry = ask_model([*msgs, reply, fix])
        if retry.tool_calls or (retry.content and not unverified_prices(retry.content, state["messages"])):
            reply = retry
    # Guardrail: never claim a complaint was recorded unless the tool actually recorded it this turn.
    if not reply.tool_calls and _CLAIMS_RECORDED.search(reply.content or "") and not _recorded_this_turn(state["messages"]):
        fix = HumanMessage(INTERNAL + "Nada foi registrado ainda. Não diga que registrou: "
                           "chame registrar_reclamacao ou mostre o resumo e pergunte se pode registrar.")
        reply = ask_model([*msgs, reply, fix])
        if not reply.tool_calls and _CLAIMS_RECORDED.search(reply.content or ""):
            reply = AIMessage("Vou anotar sua reclamação. Pode me confirmar seu nome, o número do pedido "
                              "e o que aconteceu?")
    # Guardrail (D-63): Téo cannot pass messages to the team; only a recorded complaint goes there.
    if (not reply.tool_calls and _PROMISES_TEAM.search(reply.content or "")
            and not _complaint_recorded(state["messages"])):
        fix = HumanMessage(INTERNAL + "Você não consegue acionar a equipe nem passar recados. Reescreva sem "
                           "\"vou pedir/avisar/encaminhar para a equipe\": oriente o cliente a chamar a equipe no WhatsApp.")
        retry = ask_model([*msgs, reply, fix])
        if not retry.tool_calls and retry.content:
            reply = retry
    # Guardrail (page test 02/12): Téo cannot sell, reserve, or collect payment/personal data.
    if not reply.tool_calls and sells_in_chat(reply.content or ""):
        fix = HumanMessage(INTERNAL + "Você não vende, não reserva e não coleta CPF, endereço ou forma de pagamento. "
                           "Reescreva sem isso: mantenha preço e condições e oriente comprar na loja (Rua 14 de Maio, "
                           "3200 — Centro) ou com a equipe no WhatsApp (67) 3321-4500.")
        retry = ask_model([*msgs, reply, fix])
        if not retry.tool_calls and retry.content and not sells_in_chat(retry.content):
            reply = retry
    # Guardrail (eval scenario 9, page test 02/12): regret conditions in a defect answer.
    if (not reply.tool_calls and _REGRET_CONDITIONS.search(store._norm(reply.content or ""))
            and _last_return_reason(state["messages"]) == "defeito"):
        fix = HumanMessage(INTERNAL + "Embalagem original, sem sinais de uso e acessórios/manuais são condições do "
                           "arrependimento, não de defeito. Reescreva sem elas, seguindo a conclusão da ferramenta.")
        retry = ask_model([*msgs, reply, fix])
        if not retry.tool_calls and retry.content and not _REGRET_CONDITIONS.search(store._norm(retry.content)):
            reply = retry
    if not reply.tool_calls and isinstance(reply.content, str) and reply.content:
        verified = verified_first_name(state.get("gate"))
        fixed = polish(fix_names(reply.content, {verified, told_name(state["messages"])}, verified))
        if fixed != reply.content:
            reply = AIMessage(content=fixed, id=reply.id)
    return reply
