"""Tool execution layer of the graph (state handling), tested without calling the model."""
import pytest

from emporio import clock, complaints, guards, models, prompt, routing, store, tools


@pytest.fixture(autouse=True)
def setup(monkeypatch, tmp_path):
    monkeypatch.setenv("EMPORIO_NOW", clock.DEFAULT_NOW)
    monkeypatch.setattr(complaints, "LOG", tmp_path / "reclamacoes.jsonl")


ARGS = {"nome": "Letícia", "problema": "ukulele chegou com a tampa rachada", "numero_pedido": "7"}


def test_complaint_not_recorded_in_the_same_turn():
    r, upd = tools.run_tool("registrar_reclamacao", ARGS, {"turn": 1})
    assert r["registered"] is False and upd["pending_complaint"]["turn"] == 1
    r, _ = tools.run_tool("registrar_reclamacao", ARGS, {"turn": 1, **upd})
    assert r["registered"] is False  # same turn again: still not recorded
    assert not complaints.LOG.exists()


def test_complaint_recorded_after_customer_turn():
    _, upd = tools.run_tool("registrar_reclamacao", ARGS, {"turn": 1})
    r, upd2 = tools.run_tool("registrar_reclamacao", {**ARGS, "problema": "tampa rachada"}, {"turn": 2, **upd})
    assert r["registered"] and r["problem"] == ARGS["problema"]  # the version the customer saw
    assert upd2["pending_complaint"] is None


def test_corrected_complaint_asks_again():
    _, upd = tools.run_tool("registrar_reclamacao", ARGS, {"turn": 1})
    r, _ = tools.run_tool("registrar_reclamacao", {**ARGS, "numero_pedido": "6"}, {"turn": 2, **upd})
    assert r["registered"] is False and r["summary"]["numero_pedido"] == "6"


def test_order_tool_goes_through_identity_gate():
    r, upd = tools.run_tool("consultar_pedido", {"numero_pedido": "7", "email_ou_telefone": "x@x.com"}, {})
    assert r["ok"] is False and upd["gate"]["failed_attempts"] == 1
    r, upd = tools.run_tool("consultar_pedido", {"numero_pedido": "#7", "email_ou_telefone": "leticia.rocha@jmail.com"},
                            {"gate": upd["gate"]})
    assert r["found"] and r["status"] == "delivered" and upd["gate"]["confirmed_customer"] == "14"


def test_prices_get_formatted_text():
    out = tools.with_text_prices({"list_price_brl": 2199.0, "card": {"installment_value_brl": 183.25}})
    assert out["list_price_texto"] == "R$ 2.199,00" and out["card"]["installment_value_texto"] == "R$ 183,25"


def test_tool_call_written_as_text_is_recovered():
    from langchain_core.messages import AIMessage
    msg = AIMessage('Ronaldo\n{"name": "verificar_devolucao", "arguments": {"numero_pedido": "7", "motivo": "defeito"}}')
    fixed = models.recover_text_tool_calls(msg)
    assert fixed.tool_calls[0]["name"] == "verificar_devolucao"
    assert fixed.tool_calls[0]["args"]["numero_pedido"] == "7"


def test_unknown_tool_in_text_is_left_alone():
    from langchain_core.messages import AIMessage
    msg = AIMessage('{"name": "apagar_tudo", "arguments": {}}')
    assert models.recover_text_tool_calls(msg).tool_calls == []


def test_summary_written_by_the_model_counts_once_customer_answered():
    from langchain_core.messages import AIMessage, HumanMessage
    msgs = [HumanMessage("quero reclamar, pedido 7, ukulele com a tampa rachada"),
            AIMessage("Resumo: Letícia, pedido 7, tampa do ukulele rachada. Pode confirmar?"),
            HumanMessage("pode registrar")]
    args = {"nome": "Letícia", "problema": "Tampa do ukulele rachada", "numero_pedido": "7"}
    r, _ = tools.run_tool("registrar_reclamacao", args, {"turn": 2, "messages": msgs})
    assert r["registered"]


def test_summary_not_shown_is_not_recorded():
    from langchain_core.messages import AIMessage, HumanMessage
    msgs = [HumanMessage("oi"), AIMessage("Olá! Como posso ajudar?"), HumanMessage("ukulele rachado, pedido 7")]
    args = {"nome": "Letícia", "problema": "Tampa do ukulele rachada", "numero_pedido": "7"}
    r, _ = tools.run_tool("registrar_reclamacao", args, {"turn": 2, "messages": msgs})
    assert r["registered"] is False


@pytest.mark.parametrize("text,expected", [
    ("Vocês têm encordoamento pra violão?", True),
    ("Preciso de cordas pro meu violão", True),
    ("tem palheta?", True),
    ("Vende amplificador de guitarra?", True),
    ("Quanto custa o violão de 7 cordas da Tagima?", False),
    ("Quero um violino (cordas orquestrais)", False),
    ("Quanto custa o Takamine GD20?", False),
])
def test_accessory_detection(text, expected):
    assert routing.asks_for_accessory(text) is expected


def test_manual_given_to_model_has_resolved_contacts():
    text = prompt.manual_text()
    assert "empóriodamusica" not in text and "WhatsApp (67) 3321-4500" in text


def test_facts_already_given_are_extracted():
    from langchain_core.messages import AIMessage, HumanMessage
    msgs = [HumanMessage("Me arrependi, posso devolver meu pedido 7?"), AIMessage("Me passa o e-mail?"),
            HumanMessage("Meu e-mail é leticia.rocha@jmail.com")]
    assert routing.facts_already_given(msgs) == {"numero_pedido": "7", "email_ou_telefone": "leticia.rocha@jmail.com"}
    assert routing.facts_already_given([HumanMessage("pedido nº 12, telefone (67) 99789-0123")])["email_ou_telefone"]


def test_customer_first_name_note_after_identity():
    notes = prompt.context_notes([], None, {"confirmed_customer": "14"})[0].content
    assert "Letícia" in notes
    assert "se chama" not in prompt.context_notes([], None, None)[0].content


@pytest.mark.parametrize("text,expected", [
    ("Ótimo, Letícia! Vou verificar o seu pedido agora.", True),
    ("Um momento, já vejo isso pra você.", True),
    ("Let me check that for you.", True),
    ("O violão sai por R$ 599,90. Quer comparar com outro?", False),
])
def test_promise_without_action_is_detected(text, expected):
    from langchain_core.messages import AIMessage
    assert guards._promised_without_acting(AIMessage(text)) is expected


def test_forced_call_for_return_with_order_and_contact():
    from langchain_core.messages import AIMessage, HumanMessage
    msgs = [HumanMessage("Quero devolver meu pedido 7, veio com defeito"), AIMessage("Me passa o e-mail?"),
            HumanMessage("Meu e-mail é leticia.rocha@jmail.com")]
    call = routing.forced_tool_call(msgs).tool_calls[0]
    assert call["name"] == "verificar_devolucao"
    assert call["args"] == {"numero_pedido": "7", "email_ou_telefone": "leticia.rocha@jmail.com", "motivo": "defeito"}


def test_forced_call_for_vague_price_question():
    from langchain_core.messages import HumanMessage
    call = routing.forced_tool_call([HumanMessage("Quanto custa o violão?")]).tool_calls[0]
    assert call == {**call, "name": "detalhar_produto", "args": {"nome_ou_id": "violao"}}


def test_no_forced_call_without_enough_data_or_after_a_tool():
    from langchain_core.messages import AIMessage, HumanMessage, ToolMessage
    assert routing.forced_tool_call([HumanMessage("Cadê meu pedido 8?")]) is None  # contact missing: model asks
    assert routing.forced_tool_call([HumanMessage("Oi, tudo bem?")]) is None
    msgs = [HumanMessage("Quanto custa o violão?"), AIMessage("", tool_calls=[{"name": "detalhar_produto", "args": {}, "id": "x"}]),
            ToolMessage("{}", tool_call_id="x", name="detalhar_produto")]
    assert routing.forced_tool_call(msgs) is None


def test_invented_name_is_replaced_or_removed():
    assert guards.fix_names("Olá, Júlia! Tudo certo.", {"Letícia"}, "Letícia") == "Olá, Letícia! Tudo certo."
    assert guards.fix_names("Peço desculpas, Júlia. Vou ver.", set(), None) == "Peço desculpas. Vou ver."
    assert guards.fix_names("Claro, Letícia!", {"Letícia"}, None) == "Claro, Letícia!"


def test_complaint_is_forced_when_name_and_problem_are_known():
    from langchain_core.messages import AIMessage, HumanMessage
    msgs = [HumanMessage("Meu nome é Letícia. O ukulele do pedido 7 chegou rachado, quero fazer uma reclamação."),
            AIMessage("Poderia me informar o número do pedido?"), HumanMessage("Isso mesmo, pode registrar.")]
    call = routing.forced_tool_call(msgs, {}).tool_calls[0]
    assert call["name"] == "registrar_reclamacao" and call["args"]["nome"] == "Letícia"
    assert call["args"]["numero_pedido"] == "7"
    pending = {"nome": "Letícia", "problema": "tampa rachada", "numero_pedido": "7", "turn": 1}
    call = routing.forced_tool_call(msgs, {"pending_complaint": pending}).tool_calls[0]
    assert call["args"] == {"nome": "Letícia", "problema": "tampa rachada", "numero_pedido": "7"}


def test_store_question_forces_store_info_and_return_result_is_the_conclusion_only():
    from langchain_core.messages import HumanMessage
    assert routing.forced_tool_call([HumanMessage("Vocês estão abertos agora?")]).tool_calls[0]["name"] == "dados_da_loja"
    from emporio import returns
    out = tools.for_the_model(returns.eligibility("7", "defeito"))
    assert "30 dias da compra" in out["answer"] and "days_since_receipt" not in out


def test_catalog_question_and_unknown_instrument():
    from langchain_core.messages import HumanMessage
    from emporio import store
    assert routing.forced_tool_call([HumanMessage("Ok, o que você vende aí?")]).tool_calls[0]["name"] == "ver_catalogo"
    call = routing.forced_tool_call([HumanMessage("Queria comprar uma flauta")]).tool_calls[0]
    assert call == {**call, "name": "buscar_produtos", "args": {"consulta": "flauta"}}
    result, _ = tools.run_tool("buscar_produtos", {"consulta": "flauta"}, {"gate": None})
    assert result["encontrado"] is False and "Violões" in str(result["catalogo"])
    overview = store.catalog_overview()
    assert any("Flautas" in d for d in overview["instrumentos_que_a_loja_nao_trabalha"])
    assert "categorias_sem_estoque_agora" not in overview
    assert guards._promised_without_acting(AIMessage("Chamando a ferramenta para detalhar a flauta..."))


def test_env_file_does_not_override_existing_variables(tmp_path, monkeypatch):
    from emporio import env
    f = tmp_path / ".env"
    f.write_text("# comment\nEMPORIO_X=from_file\nEMPORIO_Y='quoted'\n", encoding="utf-8")
    monkeypatch.setenv("EMPORIO_X", "from_shell")
    monkeypatch.delenv("EMPORIO_Y", raising=False)
    env.load(f)
    import os
    assert os.environ["EMPORIO_X"] == "from_shell" and os.environ["EMPORIO_Y"] == "quoted"


def test_no_forced_complaint_after_it_was_recorded():
    from langchain_core.messages import AIMessage, HumanMessage, ToolMessage
    msgs = [HumanMessage("Meu nome é Letícia. O ukulele do pedido 7 chegou rachado, quero fazer uma reclamação."),
            AIMessage("", tool_calls=[{"name": "registrar_reclamacao", "args": {}, "id": "r1"}]),
            ToolMessage('{"registered": true, "protocol": "REC-0001"}', tool_call_id="r1", name="registrar_reclamacao"),
            AIMessage("Registrado: REC-0001."), HumanMessage("Sim, pode registrar.")]
    assert routing.forced_tool_call(msgs, {}) is None


def test_reply_is_split_into_whatsapp_messages_keeping_lists_together():
    from emporio.bubbles import split_messages
    text = "Poxa, que chato!\n\nTemos estas opções:\n\n- A: R$ 1\n- B: R$ 2\n\nQual te interessa?"
    assert split_messages(text) == ["Poxa, que chato!", "Temos estas opções:\n- A: R$ 1\n- B: R$ 2", "Qual te interessa?"]
    assert split_messages("Uma só.") == ["Uma só."]
    assert len(split_messages("\n\n".join(f"m{i}" for i in range(7)))) == 4


def test_price_sentence_is_written_by_code():
    from emporio import store
    v = store.find_product("Tagima Memphis AC-39")["product"]
    assert tools.price_sentence(v) == "R$ 429,90 (R$ 408,40 no PIX), ou até 5x de R$ 85,98 sem juros"
    promo = store.find_product("Crafter HT-100")["product"]
    assert tools.price_sentence(promo).startswith("de R$ 2.399,00 por R$ 1.967,18 na promoção (18% off")


def test_price_lines_without_marker_stay_in_one_message():
    from emporio.bubbles import split_messages
    text = ("Separei algumas opções:\nTagima: R$ 429,90\n\nShelby: R$ 549,00\n\nYamaha: R$ 599,90\n\n"
            "Prefere nylon ou aço?")
    assert split_messages(text) == ["Separei algumas opções:\nTagima: R$ 429,90\nShelby: R$ 549,00\nYamaha: R$ 599,90",
                                    "Prefere nylon ou aço?"]


# ---- D-61: faster answers (direct tool call, manual sections by topic)
from langchain_core.messages import AIMessage, HumanMessage  # noqa: E402

def test_pre_route_calls_order_tool_when_the_last_message_gives_the_contact():
    msgs = [HumanMessage("Meu pedido 8 não chegou"), AIMessage("Me passa o e-mail do cadastro?"),
            HumanMessage("anacarol.ferreira@coldmail.com")]
    assert routing.pre_route(msgs, {}).tool_calls[0]["name"] == "consultar_pedido"


def test_pre_route_leaves_unrelated_follow_ups_to_the_model():
    msgs = [HumanMessage("Pedido 8, anacarol.ferreira@coldmail.com"), AIMessage("Achei seu pedido."),
            HumanMessage("Valeu! E vocês têm guitarra?")]
    assert routing.pre_route(msgs, {}) is None  # order data is old; product search stays with the model


def test_pre_route_keeps_named_products_with_the_model():
    assert routing.pre_route([HumanMessage("Quanto tá o violão Crafter HT-100?")], {}) is None


def test_pre_route_store_info_and_catalog():
    assert routing.pre_route([HumanMessage("Vocês estão abertos agora?")], {}).tool_calls[0]["name"] == "dados_da_loja"
    assert routing.pre_route([HumanMessage("Vocês vendem o quê?")], {}).tool_calls[0]["name"] == "ver_catalogo"
    assert routing.pre_route([HumanMessage("meu telefone é (67) 99123-4567")], {}) is None


def test_manual_for_always_has_service_rules_and_adds_the_topic():
    base = prompt.manual_for([HumanMessage("Oi")])
    assert "7.1 Diretrizes" in base and "4.1 Direito de Arrependimento" not in base
    ret = prompt.manual_for([HumanMessage("Me arrependi, posso devolver?")])
    assert "4.1 Direito de Arrependimento" in ret and "8.1 Garantia Legal" in ret
    assert "5.2 Entregas para Outras Cidades" in prompt.manual_for([HumanMessage("Quanto fica o frete pra Dourados?")])


def test_notice_lines_are_outside_bubbles_and_escaped():
    from emporio import notices
    line = notices.html_line({"kind": "warn", "code": "fallback", "daily": True,
                              "main": "gemini-3.5-flash-lite", "model": "gemini-3.1-flash-lite"})
    assert 'class="teo-notice teo-notice--warn"' in line and "gemini-3.1-flash-lite" in line
    err = notices.html_line({"kind": "error", "code": "model_error", "error": "<x>"}, "en")
    assert "No reply" in err and "&lt;x&gt;" in err


# ---- Page-test corrections (docs/06-teste-na-pagina.md, items 1, 3, 5, 8, 9)

def test_polish_drops_generic_closing_when_another_question_is_asked():
    assert guards.polish("Me passa o e-mail do cadastro?\n\nPosso ajudar em algo mais?") == "Me passa o e-mail do cadastro?"
    done = "Seu pedido foi entregue.\n\nPosso te ajudar com mais alguma coisa?"
    assert guards.polish(done) == done  # topic solved: offering help is fine


def test_polish_never_gives_the_whatsapp_to_the_partner_store():
    out = guards.polish("Nossa equipe indica uma loja parceira pelo WhatsApp (67) 3321-4500.")
    assert "parceira pelo WhatsApp" not in out and "WhatsApp da Empório" in out


def test_advice_without_budget_asks_the_budget_first():
    msgs = [HumanMessage("Oi! Quero começar a tocar violão, o que você me indica?")]
    assert routing.asks_advice_without_budget(msgs) and routing.forced_tool_call(msgs) is None
    assert not routing.asks_advice_without_budget([HumanMessage("Uns 800 reais"), HumanMessage("o que você indica?")])


def test_harmonica_and_accordion_force_a_catalog_search():
    for q in ("Eu queria uma gaita", "Vocês têm acordeão?", "tem sanfona?"):
        assert routing.forced_tool_call([HumanMessage(q)]).tool_calls[0]["name"] == "buscar_produtos"
    out, _ = tools.run_tool("buscar_produtos", {"consulta": "gaita"}, {})
    assert out["encontrado"] is False and "pergunte o que a pessoa procura" in out["instruction"]


def test_late_order_note_asks_for_empathy_first():
    from langchain_core.messages import ToolMessage
    msgs = [HumanMessage("pedido 8, anacarol.ferreira@coldmail.com"),
            AIMessage("", tool_calls=[{"name": "consultar_pedido", "args": {}, "id": "c1", "type": "tool_call"}]),
            ToolMessage('{"late": true}', tool_call_id="c1", name="consultar_pedido")]
    assert "ATRASADO" in prompt.context_notes(msgs)[0].content


def test_polish_removes_robot_excuse_and_detects_team_promises():
    out = guards.polish("Entendo. Como sou um assistente virtual, essa trava é automática.")
    assert "assistente virtual" not in out and "Essa trava é automática." in out
    assert guards._PROMISES_TEAM.search("vou pedir para nossa equipe verificar o que houve")
    assert not guards._PROMISES_TEAM.search("Você pode chamar nossa equipe no WhatsApp.")


def test_price_sentence_words_follow_language_but_money_stays_in_reais():
    from emporio.graph import localize_prices
    s = "Sai por R$ 5.400,00 (R$ 5.130,00 no PIX), ou até 12x de R$ 450,00 sem juros."
    assert localize_prices(s, "en").endswith("(R$ 5.130,00 with PIX), or up to 12x of R$ 450,00 interest-free.")
    assert "sin intereses" in localize_prices(s, "es") and "R$ 450,00" in localize_prices(s, "es")
    assert localize_prices(s, "pt-BR") == s


def test_busy_groq_model_hands_over_instead_of_waiting(monkeypatch):
    """D-67: a per-minute limit on one model goes to the next one at once; a slow model is set aside."""
    from langchain_core.messages import AIMessage
    chain = [("gemini", "g35"), ("gemini", "g31"), ("groq", "big"), ("groq", "small")]
    monkeypatch.setattr(models, "CHAIN", chain)
    monkeypatch.setattr(models, "ACTIVE", {"step": 0})
    monkeypatch.setattr(models, "PAUSED", {})
    models.NOTICES.clear()
    calls = []

    class RateLimitError(Exception):
        pass

    class ReadTimeout(Exception):
        pass

    def fake_call(provider, model, msgs):
        calls.append(model)
        if model == "g35":
            raise RateLimitError("429 RESOURCE_EXHAUSTED GenerateRequestsPerDay")
        if model == "g31":
            raise ReadTimeout("timed out")
        if model == "big":
            raise RateLimitError("Error code: 429 - Rate limit reached ... Please try again in 7.5s")
        return AIMessage("ok")

    monkeypatch.setattr(models, "_call", fake_call)
    monkeypatch.setattr(models.time, "sleep", lambda s: None)
    assert models.ask_model([]).content == "ok"
    assert calls == ["g35", "g31", "big", "small"]
    assert models.ACTIVE["step"] == 1                      # daily quota: stays off for the day
    assert models.PAUSED["g31"][1] == "slow" and models.PAUSED["big"][1] == "busy"
    calls.clear()
    assert models.ask_model([]).content == "ok"            # next call skips the paused ones
    assert calls == ["small"]
    reasons = [n.get("reason") for n in models.NOTICES if n["code"] == "fallback"]
    assert {"daily", "slow", "busy"} <= set(reasons)


def test_retry_after_reads_the_provider_wait():
    assert models._retry_after(Exception("Please try again in 7.5s.")) == 7.5
    assert models._retry_after(Exception("try again in 1m2.5s")) == 62.5
    assert models._retry_after(Exception("no hint")) == 20.0


def test_all_models_busy_waits_for_the_first_back_instead_of_failing(monkeypatch):
    from langchain_core.messages import AIMessage
    monkeypatch.setattr(models, "CHAIN", [("groq", "a"), ("groq", "b")])
    monkeypatch.setattr(models, "ACTIVE", {"step": 0})
    monkeypatch.setattr(models, "PAUSED", {})
    models.NOTICES.clear()
    calls, slept = [], []

    class RateLimitError(Exception):
        pass

    def fake_call(provider, model, msgs):
        calls.append(model)
        if len(calls) <= 2:
            raise RateLimitError(f"429 Rate limit reached. Please try again in {3 if model == 'a' else 9}s")
        return AIMessage(f"ok from {model}")

    monkeypatch.setattr(models, "_call", fake_call)
    monkeypatch.setattr(models.time, "sleep", lambda s: slept.append(s))
    assert models.ask_model([]).content == "ok from a"     # "a" comes back first (3 s)
    assert calls == ["a", "b", "a"] and slept and slept[-1] <= 4
    assert any(n["code"] == "rate_limit" for n in models.NOTICES)


def test_order_number_with_leading_zeros_or_prefix_is_the_same_order():
    from emporio import store
    for raw in ("7", "007", "#7", "#007", "nº 7", "Nº 07", "n. 7", "pedido 007", " 7 "):
        assert store.order_key(raw) == "7", raw
        assert store.order_owner(raw) == store.order_owner("7"), raw
    assert store.order_owner("0") is None and store.order_key("abc") == "abc"
    assert routing.facts_already_given([HumanMessage("meu pedido 007, e-mail leticia.rocha@jmail.com")])["numero_pedido"] == "7"


def test_each_bubble_starts_with_a_capital_letter():
    from emporio.bubbles import split_messages
    assert split_messages("poxa, Ana, sinto muito.\n\nele já foi enviado.") == ["Poxa, Ana, sinto muito.", "Ele já foi enviado."]
    assert split_messages("R$ 429,90 no PIX") == ["R$ 429,90 no PIX"]


# --- Page test 02/12: violin, purchase, defect conditions ---

def test_not_carried_instruments_are_not_an_empty_category():
    overview = store.catalog_overview()
    assert any("Violinos" in d for d in overview["instrumentos_que_a_loja_nao_trabalha"])
    assert "categorias_sem_produtos_no_momento" not in overview
    assert "catálogo vazio" in overview["instruction"]


def test_not_carried_matches_the_instrument_family():
    assert "Violinos" in store.not_carried("violino")
    assert "saxofones" in store.not_carried("saxofone tenor")
    assert store.not_carried("violão") is None
    assert store.not_carried("ukulele") is None


def test_search_for_violin_says_the_store_does_not_carry_it():
    result, _ = tools.run_tool("buscar_produtos", {"consulta": "violino"}, {})
    assert result["encontrado"] is False and "Violinos" in result["a_loja_nao_trabalha_com"]
    assert "categoria" in result["instruction"] and "Não pergunte de som" in result["instruction"]


def test_selling_in_chat_is_detected():
    assert guards.sells_in_chat("me passa seu nome completo, CPF e endereço")
    assert guards.sells_in_chat("Quer que eu reserve esse modelo para você?")
    assert guards.sells_in_chat("Por aqui pelo WhatsApp a gente fecha o pedido com você.")
    assert not guards.sells_in_chat("Pra comprar, é só passar na loja ou chamar a equipe no WhatsApp (67) 3321-4500.")
    assert not guards.sells_in_chat("O Tagima Memphis sai por R$ 429,90.")
    assert not guards.sells_in_chat("Este chat é para tirar dúvidas, a gente não fecha pedido nem faz reservas por aqui.")


def test_defect_gets_defect_conditions_and_next_step():
    from emporio import returns
    from datetime import date
    out = returns.eligibility("7", "defeito", today=date(2026, 3, 25))
    assert "embalagem" not in out["conditions"].lower() and "sinais de uso" not in out["conditions"]
    assert "mau uso" in out["conditions"]
    assert "3321-4500" in out["next_step"]
    regret = returns.eligibility("7", "arrependimento", today=date(2026, 2, 22))
    assert "embalagem original" in regret["conditions"]
    kept = tools.for_the_model(out)
    assert "next_step" in kept and kept["conditions"] == out["conditions"]


def test_regret_conditions_in_a_defect_reply_are_caught():
    assert guards._REGRET_CONDITIONS.search(store._norm("precisa estar na embalagem original, sem sinais de uso"))
    assert not guards._REGRET_CONDITIONS.search(store._norm("a garantia não cobre mau uso nem queda"))


def test_written_language_follows_a_clear_english_or_spanish_message():
    assert routing.written_language("Hi! Do you have any electric guitars under R$ 6,000?") == "en"
    assert routing.written_language("Hola, ¿tienen guitarras? ¿Cuánto cuesta?") == "es"
    assert routing.written_language("Oi, vocês têm guitarra? Quanto custa?") is None
    assert routing.written_language("ok") is None
    assert routing.written_language("Quero devolver meu pedido 7") is None


def test_price_not_returned_by_any_tool_is_caught():
    from langchain_core.messages import ToolMessage
    tool = ToolMessage('{"preco_frase": "R$ 599,90 (R$ 569,90 no PIX)"}', tool_call_id="t1", name="detalhar_produto")
    assert guards.unverified_prices("O C40 sai por R$ 539,91 na promoção.", []) == ["539,91"]
    assert guards.unverified_prices("O C40 sai por R$ 599,90 (R$ 569,90 no PIX).", [tool]) == []
    assert guards.unverified_prices("Frete grátis acima de R$ 500,00 em Campo Grande.", []) == []
