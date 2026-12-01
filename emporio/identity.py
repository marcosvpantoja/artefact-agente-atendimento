"""Identity gate for order data (flow 5; decisions D-10, D-24, D-25, D-26).

Counting attempts and blocking live in code, not in the prompt, so the model cannot be
talked into "one more try". The gate is plain data, so it fits in the LangGraph state.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass

from . import store

MAX_ATTEMPTS = 3
GENERIC_FAILURE = ("Não consegui localizar um pedido com esses dados. Confira o número do pedido "
                   "e o e-mail ou telefone do cadastro.")
BLOCKED = ("Por segurança, não consigo mais consultar pedidos nesta conversa. A equipe ajuda "
           "pelo WhatsApp (67) 3321-4500 ou telefone (67) 3341-4444.")


@dataclass
class Gate:
    confirmed_customer: str | None = None
    failed_attempts: int = 0
    blocked: bool = False

    @classmethod
    def from_dict(cls, d: dict | None) -> "Gate":
        return cls(**(d or {}))

    def to_dict(self) -> dict:
        return asdict(self)

    def check(self, order_id: str, email_or_phone: str | None) -> dict:
        """Returns {"ok": True} when the order may be shown, else a message to relay."""
        if self.blocked:
            return {"ok": False, "blocked": True, "message": BLOCKED}
        owner = store.order_owner(order_id)
        if owner and owner == self.confirmed_customer:
            return {"ok": True}  # D-26: same customer, no need to ask again
        if not email_or_phone:
            return {"ok": False, "needs": "email_or_phone",
                    "message": "Peça o e-mail ou telefone do cadastro para confirmar a identidade."}
        customer = store.verify_owner(order_id, email_or_phone)
        if customer:
            self.confirmed_customer = customer
            self.failed_attempts = 0
            return {"ok": True}
        self.failed_attempts += 1
        if self.failed_attempts >= MAX_ATTEMPTS:
            self.blocked = True  # D-25: the whole conversation, not just this order
            return {"ok": False, "blocked": True, "message": BLOCKED}
        return {"ok": False, "attempts_left": MAX_ATTEMPTS - self.failed_attempts,
                "message": GENERIC_FAILURE}
