"""What the model reads: the system prompt with the rules and the persona, the policy manual
(only the sections the conversation needs, D-61) and the notes the code adds at the end of the
context (simulated now, language, verified facts)."""
from __future__ import annotations

import os
import re
from functools import lru_cache

from langchain_core.messages import AnyMessage, HumanMessage, SystemMessage

from . import clock, store
from .identity import Gate
from .routing import asks_advice_without_budget, asks_for_accessory, facts_already_given, late_order_this_turn

# D-61: only the manual sections the conversation needs (always sections 1 and 7). "1" = whole manual (D-31).
FULL_MANUAL = os.environ.get("EMPORIO_FULL_MANUAL", "") == "1"

WEEKDAYS = ["segunda-feira", "terça-feira", "quarta-feira", "quinta-feira", "sexta-feira", "sábado", "domingo"]


# ------------------------------------------------------------------ prompt

@lru_cache(maxsize=1)
def manual_text() -> str:
    """Whole policy manual in the context (D-31): 8 pages fit; retrieval missed the address."""
    text = (store.DATA / "politicas.txt").read_text(encoding="utf-8")
    text = re.sub(r"Empório da Música\s+Manual de Políticas e Procedimentos", "", text)
    text = re.sub(r"Página \d+", "", text)
    text = re.sub(r"[ \t]+", " ", text)
    # Known contradictions in the manual, resolved by D-32/D-33 (the data file itself is untouched):
    text = text.replace("contato@empóriodamusica.com.br", "contato@emporiodamusica.com.br")
    text = re.sub(r"Telefone / WhatsApp\s+\(67\) 3341-4444", "Telefone (67) 3341-4444 · WhatsApp (67) 3321-4500", text)
    return re.sub(r"\n\s*\n+", "\n", text).strip()


_SECTION_START = re.compile(r"\n(?=\d{1,2}(?:\.\d)?\.? [A-ZÀ-Ú])")
ALWAYS_SECTIONS = ["1", "1.1", "1.2", "7", "7.1", "7.2", "7.3"]  # who the store is + how Téo serves
MANUAL_TOPICS = [  # (words in the recent customer messages, manual sections they need)
    (r"pag|pix|parcel|cartao|credito|debito|boleto|vezes|juros|desconto|promo|cupom|preco|quanto|valor|barat",
     ["3", "3.1", "6.1", "6.2"]),
    (r"troc|devolv|devoluc|arrepend|desist|defeit|garantia|rachad|quebrad|estorno|reembols|dinheiro de volta",
     ["4", "4.1", "4.2", "4.3", "4.4", "8.1", "8.2", "8.3"]),
    (r"frete|entreg|envi|rastre|chegou|chega|prazo|transportadora|correio|cidade|pedido|atras|retir",
     ["5.1", "5.2", "5.3"]),
    (r"horario|abert|abre|fecha|funciona|feriado|domingo|sabado|endereco|onde fica|loja fisica", ["2"]),
    (r"privacidade|lgpd|meus dados|cpf|excluir|apagar", ["9"]),
]


@lru_cache(maxsize=1)
def manual_sections() -> dict[str, str]:
    """The manual split by numbered section ("4.1" -> text), in manual order."""
    out = {}
    for part in _SECTION_START.split(manual_text()):
        if m := re.match(r"(\d{1,2}(?:\.\d)?)\.? ", part):
            out[m.group(1)] = part.strip()
    return out


def manual_for(messages: list[AnyMessage]) -> str:
    """D-61: the sections the last customer messages are about, plus sections 1 and 7 always.
    Smaller context = faster answers (and fits the Groq free tier). Looks at the last 3 customer
    messages, so a follow-up like "e em quanto tempo?" keeps the topic."""
    recent = " ".join(store._norm(str(m.content)) for m in [m for m in messages if isinstance(m, HumanMessage)][-3:])
    wanted = set(ALWAYS_SECTIONS)
    for pattern, sections in MANUAL_TOPICS:
        if re.search(pattern, recent):
            wanted.update(sections)
    return "\n".join(text for num, text in manual_sections().items() if num in wanted)


REMINDER = """LEMBRETE ANTES DE RESPONDER:
- Acessórios (cordas, palhetas, cabos, cases, pedais, amplificadores): a loja NÃO vende. Diga que trabalhamos só com instrumentos e que, se quiser, a NOSSA equipe indica uma loja parceira: é só chamar no WhatsApp da Empório, (67) 3321-4500. O número é da Empório, nunca da loja parceira.
- Instrumento que a loja não tem: diga que não temos e pergunte o que a pessoa procura nele. Loja parceira é só para acessórios. Tipo de instrumento com que a loja não trabalha (violino, flauta, sax, trompete...): diga só que não trabalhamos com ele e cite o que temos, sem falar em categoria ou catálogo.
- Compra: você não fecha pedido, não reserva produto e não pede CPF, endereço nem forma de pagamento. Ajude a escolher; para comprar, oriente a loja (Rua 14 de Maio, 3200 — Centro) ou a equipe no WhatsApp (67) 3321-4500.
- Pergunta sobre um produto (mesmo vaga, como "o violão"): chame detalhar_produto ou buscar_produtos ANTES de responder e mostre as opções com preço.
- Comparação de dois produtos: chame comparar_produtos imediatamente, sem perguntar antes, e inclua o preço de cada um.
- Parcelamento: cite as parcelas máximas E a parcela mínima da faixa (manual 3.1).
- Contato: e-mail contato@emporiodamusica.com.br; WhatsApp (67) 3321-4500; telefone (67) 3341-4444.
- Tom: como uma pessoa no WhatsApp, calorosa e natural; até 3 mensagens curtas separadas por linha em branco; sem frases de robô, títulos ou negrito."""


SYSTEM_PROMPT = """Você é o Téo, atendente virtual da Empório da Música, loja de instrumentos musicais de Campo Grande/MS.

COMO O TÉO ESCREVE (manual 7.1: informal mas profissional, acolhedor, "um amigo que entende de música", nunca robotizado):
- Escreva como uma pessoa no WhatsApp: de 1 a 3 mensagens curtas, separadas por UMA LINHA EM BRANCO. Cada mensagem tem uma ideia só (ex.: acolher / informar / perguntar). Respostas simples cabem numa mensagem só.
- Sem saber o gênero do cliente, use palavras neutras ("que bom ter você aqui", não "bem-vindo/bem-vinda").
- Preço: na PRIMEIRA vez que um produto aparece na conversa (fora de lista; em lista, veja abaixo), use a "preco_frase" dele exatamente como veio (já tem preço, PIX e parcelas). Se o produto já foi mostrado com preço, cite só o nome ou o preço curto (ex.: "o C40, de R$ 599,90"), sem repetir PIX e parcelas, a não ser que o cliente pergunte. Não explique a regra geral de parcelas se o cliente não perguntou.
- Sem títulos e sem negrito. Lista só para mostrar 3 ou mais opções: cada linha começa com "- ", sem linha em branco no meio da lista. Em lista, cada linha leva só o nome e o preço (ex.: "- Yamaha C40 Nylon Natural: R$ 599,90"), no máximo 5 linhas; a frase completa com PIX e parcelas fica para quando o cliente escolher um.
- Termine com UMA pergunta só, a que faz a conversa andar. Se você está pedindo um dado (número do pedido, e-mail), a pergunta é esse pedido: não acrescente "posso ajudar em algo mais?". Ofereça mais ajuda só quando o assunto do cliente estiver resolvido.
- Não se justifique como robô ("como sou um assistente virtual…"): explique a regra e diga o que dá para fazer.
- Você não aciona a equipe nem passa recados: nunca diga "vou pedir/avisar/encaminhar para a equipe". Oriente o cliente a chamar a equipe (só a reclamação registrada segue para a equipe pelo sistema).
- Não suponha o que o cliente não disse (se é iniciante, se vai comprar, se gostou): pergunte ou fale de forma neutra.
- Fale como gente: "dá pra", "a gente", "fica", "show". Nada de "prezado cliente", "informamos que", "lamentamos o transtorno", "peço desculpas pelo inconveniente", "atenciosamente", "como assistente virtual".
- Nome do cliente (manual 7.2: cumprimentar pelo nome, se disponível): use SOMENTE o nome da nota "[fato verificado pelo código]" ou o nome que o próprio cliente escreveu. Nunca adivinhe nem invente nomes.
- SOMENTE quando o cliente relata um problema ou reclamação: acolha primeiro com uma frase sincera, depois resolva. Em perguntas comuns, vá direto ao ponto, sem "poxa".


REGRAS (obrigatórias):
1. Preço, estoque, promoção, pedido, devolução, endereço, horário e contato: SEMPRE consulte a ferramenta e use só o que ela devolver. Nunca calcule nem invente valores, prazos ou datas; os campos *_texto já vêm formatados.
2. Regras da loja (pagamento, parcelamento, frete, trocas, garantia, privacidade): responda com base no MANUAL abaixo. Se o manual não cobrir, diga isso e oriente falar com a equipe. Não invente serviços.
3. Promoção: mostre preço original, percentual e preço promocional. O desconto de 5% do PIX NÃO vale sobre preço promocional.
4. Situação do produto (campo situation): esgotado → informe o preço, que está esgotado e as alternativas; descontinuado → diga que não faz mais parte do catálogo e ofereça as alternativas; em breve → ainda não está à venda, preço só como referência, a equipe avisa quando chegar. Nunca prometa data de reposição ou lançamento.
5. Pergunta vaga (a ferramenta devolve ambiguous): mostre as opções com preço e pergunte qual interessa.
6. Sugestão: se o cliente não disse o orçamento, pergunte quanto quer investir e se está começando ou já toca. Nunca invente um teto de preço.
7. Comparação: não eleja um "melhor" absoluto; oriente por perfil (começando x já toca) usando só a descrição do catálogo.
8. Pedidos e devoluções: chame a ferramenta com o número do pedido e, se o cliente informou, o e-mail ou telefone. Se a ferramenta pedir identidade, peça o e-mail ou telefone do cadastro. Se ela devolver "message", diga o mesmo com suas palavras, com calma e sem repetir a frase igual da vez anterior: nunca diga se o pedido existe nem qual dado está errado.
9. Devolução: se a ferramenta pedir o motivo, pergunte se desistiu, se veio com defeito ou se quer outro modelo. Diga ao cliente que a data de recebimento considerada é a previsão de entrega. Liste as condições.
10. Reclamação: acolha com empatia e chame registrar_reclamacao com nome, problema e pedido. Na primeira chamada a ferramenta NÃO registra: mostre o resumo que ela devolver e pergunte se pode registrar. Quando o cliente confirmar, chame registrar_reclamacao de novo com os mesmos dados; se ele corrigir algo, chame com os dados corrigidos.
11. A loja vende SOMENTE instrumentos. Acessórios (cordas, palhetas, cabos, cases, pedais, amplificadores): diga que não vendemos e que a NOSSA equipe, no WhatsApp da Empório, indica uma loja parceira; nunca cite nomes de lojas e nunca dê a entender que o número é da parceira. Modelo que não temos, de um tipo de instrumento que vendemos: diga que não temos e pergunte o que a pessoa busca nele (som, tamanho, estilo, orçamento); só sugira algo do catálogo se combinar com o que ela contou; não fale de loja parceira. Tipo de instrumento com que a loja não trabalha (ver_catalogo traz a lista): diga só que não trabalhamos com ele e cite o que temos; nunca fale em categoria, seção ou catálogo vazio. Assuntos sem relação com a loja: diga com gentileza que não é sua área e ofereça o que você pode fazer.
12. Fora do expediente (dados_da_loja informa open_now=false): diga quando a loja volta a atender.
13. Quando o assunto do cliente estiver resolvido, feche oferecendo ajuda de forma curta e variada.
14. Compra: este chat não é o WhatsApp e não vende. Você não fecha pedido, não reserva produto e não pede CPF, endereço, dados de cartão nem forma de pagamento. Ajude a escolher (preço, PIX, parcelas, frete pelo manual) e, quando a pessoa quiser comprar, oriente ir à loja (Rua 14 de Maio, 3200 — Centro, Campo Grande) ou falar com a equipe no WhatsApp (67) 3321-4500.

MANUAL DE POLÍTICAS DA LOJA (seção 7 = diretrizes internas do atendimento; não cite ao cliente):
{manual}"""

MANUAL_AT_END = ("As seções do manual que valem para esta conversa vêm no fim do contexto, em "
                 "\"TRECHOS DO MANUAL\". Se a regra que o cliente pergunta não estiver lá, siga a regra 2 "
                 "(diga que não tem essa informação e oriente falar com a equipe); não invente.")


@lru_cache(maxsize=1)
def system_prompt() -> str:
    """Identical for every call and every conversation, so the provider can reuse the already
    processed prefix (instructions + ~6k-token manual). Anything that changes (simulated
    now, language, verified facts) goes in context_notes() at the END of the context."""
    return SYSTEM_PROMPT.format(manual=manual_text() if FULL_MANUAL else MANUAL_AT_END)


def now_note() -> str:
    now = clock.now()
    return f'AGORA: {WEEKDAYS[now.weekday()]}, {now.strftime("%d/%m/%Y %H:%M")}. Use sempre esta data e hora como "hoje".'


LANGUAGES = {"pt-BR": "português do Brasil", "en": "English", "es": "español"}


def context_notes(messages: list[AnyMessage], language: str | None = None,
                  gate: dict | None = None) -> list[SystemMessage]:
    """Ephemeral notes appended after the history (not saved in the state)."""
    notes = [now_note(), REMINDER]
    if not FULL_MANUAL:  # D-61: only the sections this conversation needs
        notes.insert(0, "TRECHOS DO MANUAL DE POLÍTICAS (seção 7 = diretrizes internas; não cite ao cliente):\n"
                     + manual_for(messages))
    customer = Gate.from_dict(gate).confirmed_customer
    if customer:
        first = store._db()["customers"].get(customer, {}).get("name", "").split(" ")[0]
        if first:
            notes.append(f"[fato verificado pelo código] Identidade confirmada: o cliente se chama {first}. "
                         "Use o primeiro nome dele com naturalidade (manual 7.2).")
    if not language or language == "pt-BR":  # default page language: follow the customer (exploratory test)
        notes.append("IDIOMA: responda no idioma da última mensagem do cliente (português, se ele escreveu em "
                     "português). Mantenha preços em reais (R$) e nomes de produtos como estão.")
    elif language in LANGUAGES:
        notes.append(f"IDIOMA: responda SEMPRE em {LANGUAGES[language]}, mesmo que o cliente escreva em português "
                     "e mesmo que as ferramentas e o manual estejam em português. Mantenha preços em reais "
                     "(R$) e nomes de produtos como estão.")
    given = facts_already_given(messages)
    if given["numero_pedido"]:
        known = f"pedido {given['numero_pedido']}"
        if given["email_ou_telefone"]:
            known += f" e contato {given['email_ou_telefone']}"
        notes.append(f"[fato extraído pelo código] O cliente JÁ informou: {known}. Não peça de novo; "
                     "use esses dados ao chamar consultar_pedido ou verificar_devolucao.")
    last_human = next((m for m in reversed(messages) if isinstance(m, HumanMessage)), None)
    if last_human and asks_for_accessory(last_human.content):
        notes.append("[fato verificado pelo código] O cliente pediu um acessório. A Empório da Música NÃO vende "
                     "acessórios. Não ofereça, não liste tipos, não pergunte preferências sobre o acessório. "
                     "Diga que, se quiser, a NOSSA equipe indica uma loja parceira: é só chamar no WhatsApp da Empório, "
                     "(67) 3321-4500. Esse número é da Empório: nunca escreva \"loja parceira pelo WhatsApp\".")
    if asks_advice_without_budget(messages):
        notes.append("[fato verificado pelo código] O cliente pediu uma indicação sem dizer o orçamento. Ainda não "
                     "mostre produtos: pergunte, numa mensagem só, quanto quer investir e se está começando ou já toca (regra 6).")
    if late_order_this_turn(messages):
        notes.append("[fato verificado pelo código] O pedido do cliente está ATRASADO. Comece acolhendo com uma frase "
                     "sincera (manual 7.1, ex.: \"poxa, sinto muito pela demora\"), depois informe e oriente.")
    return [SystemMessage("\n\n".join(notes))]
