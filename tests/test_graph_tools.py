"""Tool execution layer of the graph (state handling), tested without calling the model."""
import pytest

from emporio import clock, complaints, graph


@pytest.fixture(autouse=True)
def setup(monkeypatch, tmp_path):
    monkeypatch.setenv("EMPORIO_NOW", clock.DEFAULT_NOW)
    monkeypatch.setattr(complaints, "LOG", tmp_path / "reclamacoes.jsonl")


ARGS = {"nome": "Letícia", "problema": "ukulele chegou com a tampa rachada", "numero_pedido": "7"}


def test_complaint_not_recorded_in_the_same_turn():
    r, upd = graph.run_tool("registrar_reclamacao", ARGS, {"turn": 1})
    assert r["registered"] is False and upd["pending_complaint"]["turn"] == 1
    r, _ = graph.run_tool("registrar_reclamacao", ARGS, {"turn": 1, **upd})
    assert r["registered"] is False  # same turn again: still not recorded
    assert not complaints.LOG.exists()


def test_complaint_recorded_after_customer_turn():
    _, upd = graph.run_tool("registrar_reclamacao", ARGS, {"turn": 1})
    r, upd2 = graph.run_tool("registrar_reclamacao", {**ARGS, "problema": "tampa rachada"}, {"turn": 2, **upd})
    assert r["registered"] and r["problem"] == ARGS["problema"]  # the version the customer saw
    assert upd2["pending_complaint"] is None


def test_corrected_complaint_asks_again():
    _, upd = graph.run_tool("registrar_reclamacao", ARGS, {"turn": 1})
    r, _ = graph.run_tool("registrar_reclamacao", {**ARGS, "numero_pedido": "6"}, {"turn": 2, **upd})
    assert r["registered"] is False and r["summary"]["numero_pedido"] == "6"


def test_order_tool_goes_through_identity_gate():
    r, upd = graph.run_tool("consultar_pedido", {"numero_pedido": "7", "email_ou_telefone": "x@x.com"}, {})
    assert r["ok"] is False and upd["gate"]["failed_attempts"] == 1
    r, upd = graph.run_tool("consultar_pedido", {"numero_pedido": "#7", "email_ou_telefone": "leticia.rocha@jmail.com"},
                            {"gate": upd["gate"]})
    assert r["found"] and r["status"] == "delivered" and upd["gate"]["confirmed_customer"] == "14"


def test_prices_get_formatted_text():
    out = graph.with_text_prices({"list_price_brl": 2199.0, "card": {"installment_value_brl": 183.25}})
    assert out["list_price_texto"] == "R$ 2.199,00" and out["card"]["installment_value_texto"] == "R$ 183,25"


def test_tool_call_written_as_text_is_recovered():
    from langchain_core.messages import AIMessage
    msg = AIMessage('Ronaldo\n{"name": "verificar_devolucao", "arguments": {"numero_pedido": "7", "motivo": "defeito"}}')
    fixed = graph.recover_text_tool_calls(msg)
    assert fixed.tool_calls[0]["name"] == "verificar_devolucao"
    assert fixed.tool_calls[0]["args"]["numero_pedido"] == "7"


def test_unknown_tool_in_text_is_left_alone():
    from langchain_core.messages import AIMessage
    msg = AIMessage('{"name": "apagar_tudo", "arguments": {}}')
    assert graph.recover_text_tool_calls(msg).tool_calls == []


def test_summary_written_by_the_model_counts_once_customer_answered():
    from langchain_core.messages import AIMessage, HumanMessage
    msgs = [HumanMessage("quero reclamar, pedido 7, ukulele com a tampa rachada"),
            AIMessage("Resumo: Letícia, pedido 7, tampa do ukulele rachada. Pode confirmar?"),
            HumanMessage("pode registrar")]
    args = {"nome": "Letícia", "problema": "Tampa do ukulele rachada", "numero_pedido": "7"}
    r, _ = graph.run_tool("registrar_reclamacao", args, {"turn": 2, "messages": msgs})
    assert r["registered"]


def test_summary_not_shown_is_not_recorded():
    from langchain_core.messages import AIMessage, HumanMessage
    msgs = [HumanMessage("oi"), AIMessage("Olá! Como posso ajudar?"), HumanMessage("ukulele rachado, pedido 7")]
    args = {"nome": "Letícia", "problema": "Tampa do ukulele rachada", "numero_pedido": "7"}
    r, _ = graph.run_tool("registrar_reclamacao", args, {"turn": 2, "messages": msgs})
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
    assert graph.asks_for_accessory(text) is expected


def test_manual_given_to_model_has_resolved_contacts():
    text = graph.manual_text()
    assert "empóriodamusica" not in text and "WhatsApp (67) 3321-4500" in text


def test_facts_already_given_are_extracted():
    from langchain_core.messages import AIMessage, HumanMessage
    msgs = [HumanMessage("Me arrependi, posso devolver meu pedido 7?"), AIMessage("Me passa o e-mail?"),
            HumanMessage("Meu e-mail é leticia.rocha@jmail.com")]
    assert graph.facts_already_given(msgs) == {"numero_pedido": "7", "email_ou_telefone": "leticia.rocha@jmail.com"}
    assert graph.facts_already_given([HumanMessage("pedido nº 12, telefone (67) 99789-0123")])["email_ou_telefone"]


def test_customer_first_name_note_after_identity():
    notes = graph.context_notes([], None, {"confirmed_customer": "14"})[0].content
    assert "Letícia" in notes
    assert "se chama" not in graph.context_notes([], None, None)[0].content


@pytest.mark.parametrize("text,expected", [
    ("Ótimo, Letícia! Vou verificar o seu pedido agora.", True),
    ("Um momento, já vejo isso pra você.", True),
    ("Let me check that for you.", True),
    ("O violão sai por R$ 599,90. Quer comparar com outro?", False),
])
def test_promise_without_action_is_detected(text, expected):
    from langchain_core.messages import AIMessage
    assert graph._promised_without_acting(AIMessage(text)) is expected


def test_forced_call_for_return_with_order_and_contact():
    from langchain_core.messages import AIMessage, HumanMessage
    msgs = [HumanMessage("Quero devolver meu pedido 7, veio com defeito"), AIMessage("Me passa o e-mail?"),
            HumanMessage("Meu e-mail é leticia.rocha@jmail.com")]
    call = graph.forced_tool_call(msgs).tool_calls[0]
    assert call["name"] == "verificar_devolucao"
    assert call["args"] == {"numero_pedido": "7", "email_ou_telefone": "leticia.rocha@jmail.com", "motivo": "defeito"}


def test_forced_call_for_vague_price_question():
    from langchain_core.messages import HumanMessage
    call = graph.forced_tool_call([HumanMessage("Quanto custa o violão?")]).tool_calls[0]
    assert call == {**call, "name": "detalhar_produto", "args": {"nome_ou_id": "violao"}}


def test_no_forced_call_without_enough_data_or_after_a_tool():
    from langchain_core.messages import AIMessage, HumanMessage, ToolMessage
    assert graph.forced_tool_call([HumanMessage("Cadê meu pedido 8?")]) is None  # contact missing: model asks
    assert graph.forced_tool_call([HumanMessage("Oi, tudo bem?")]) is None
    msgs = [HumanMessage("Quanto custa o violão?"), AIMessage("", tool_calls=[{"name": "detalhar_produto", "args": {}, "id": "x"}]),
            ToolMessage("{}", tool_call_id="x", name="detalhar_produto")]
    assert graph.forced_tool_call(msgs) is None


def test_invented_name_is_replaced_or_removed():
    assert graph.fix_names("Olá, Júlia! Tudo certo.", {"Letícia"}, "Letícia") == "Olá, Letícia! Tudo certo."
    assert graph.fix_names("Peço desculpas, Júlia. Vou ver.", set(), None) == "Peço desculpas. Vou ver."
    assert graph.fix_names("Claro, Letícia!", {"Letícia"}, None) == "Claro, Letícia!"


def test_complaint_is_forced_when_name_and_problem_are_known():
    from langchain_core.messages import AIMessage, HumanMessage
    msgs = [HumanMessage("Meu nome é Letícia. O ukulele do pedido 7 chegou rachado, quero fazer uma reclamação."),
            AIMessage("Poderia me informar o número do pedido?"), HumanMessage("Isso mesmo, pode registrar.")]
    call = graph.forced_tool_call(msgs, {}).tool_calls[0]
    assert call["name"] == "registrar_reclamacao" and call["args"]["nome"] == "Letícia"
    assert call["args"]["numero_pedido"] == "7"
    pending = {"nome": "Letícia", "problema": "tampa rachada", "numero_pedido": "7", "turn": 1}
    call = graph.forced_tool_call(msgs, {"pending_complaint": pending}).tool_calls[0]
    assert call["args"] == {"nome": "Letícia", "problema": "tampa rachada", "numero_pedido": "7"}


def test_store_question_forces_store_info_and_return_result_is_the_conclusion_only():
    from langchain_core.messages import HumanMessage
    assert graph.forced_tool_call([HumanMessage("Vocês estão abertos agora?")]).tool_calls[0]["name"] == "dados_da_loja"
    from emporio import returns
    out = graph.for_the_model(returns.eligibility("7", "defeito"))
    assert "30 dias da compra" in out["answer"] and "days_since_receipt" not in out


def test_catalog_question_and_unknown_instrument():
    from langchain_core.messages import HumanMessage
    from emporio import store
    assert graph.forced_tool_call([HumanMessage("Ok, o que você vende aí?")]).tool_calls[0]["name"] == "ver_catalogo"
    call = graph.forced_tool_call([HumanMessage("Queria comprar uma flauta")]).tool_calls[0]
    assert call == {**call, "name": "buscar_produtos", "args": {"consulta": "flauta"}}
    result, _ = graph.run_tool("buscar_produtos", {"consulta": "flauta"}, {"gate": None})
    assert result["encontrado"] is False and "Violões" in str(result["catalogo"])
    overview = store.catalog_overview()
    assert "Instrumentos de Sopro (Madeiras)" in overview["categorias_sem_produtos_no_momento"]
    assert graph._promised_without_acting(graph.AIMessage("Chamando a ferramenta para detalhar a flauta..."))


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
    assert graph.forced_tool_call(msgs, {}) is None


def test_reply_is_split_into_whatsapp_messages_keeping_lists_together():
    from emporio.bubbles import split_messages
    text = "Poxa, que chato!\n\nTemos estas opções:\n\n- A: R$ 1\n- B: R$ 2\n\nQual te interessa?"
    assert split_messages(text) == ["Poxa, que chato!", "Temos estas opções:\n- A: R$ 1\n- B: R$ 2", "Qual te interessa?"]
    assert split_messages("Uma só.") == ["Uma só."]
    assert len(split_messages("\n\n".join(f"m{i}" for i in range(7)))) == 4


def test_price_sentence_is_written_by_code():
    from emporio import store
    v = store.find_product("Tagima Memphis AC-39")["product"]
    assert graph.price_sentence(v) == "R$ 429,90 (R$ 408,40 no PIX), ou até 5x de R$ 85,98 sem juros"
    promo = store.find_product("Crafter HT-100")["product"]
    assert graph.price_sentence(promo).startswith("de R$ 2.399,00 por R$ 1.967,18 na promoção (18% off")


def test_price_lines_without_marker_stay_in_one_message():
    from emporio.bubbles import split_messages
    text = ("Separei algumas opções:\nTagima: R$ 429,90\n\nShelby: R$ 549,00\n\nYamaha: R$ 599,90\n\n"
            "Prefere nylon ou aço?")
    assert split_messages(text) == ["Separei algumas opções:\nTagima: R$ 429,90\nShelby: R$ 549,00\nYamaha: R$ 599,90",
                                    "Prefere nylon ou aço?"]
