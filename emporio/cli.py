"""Interactive CLI.

    python -m emporio                          # simulated now: 2026-03-25 10:00
    python -m emporio --hoje 2026-02-22        # another simulated date (or 2026-03-25T20:00)
    python -m emporio --conversa maria         # resume a saved conversation by id
    python -m emporio --trace                  # print the tools the agent called
"""
from __future__ import annotations

import argparse
import json
import sqlite3
import uuid
from pathlib import Path

from langgraph.checkpoint.sqlite import SqliteSaver

from . import clock, notices
from .graph import Teo, build

HISTORY = Path(__file__).resolve().parent.parent / "var" / "historico.sqlite"


def main() -> None:
    ap = argparse.ArgumentParser(description="Téo — atendimento da Empório da Música")
    ap.add_argument("--hoje", help="data/hora simulada, ex.: 2026-02-22 ou 2026-03-25T20:00")
    ap.add_argument("--conversa", help="id da conversa para continuar (histórico salvo)")
    ap.add_argument("--trace", action="store_true", help="mostra as ferramentas chamadas")
    args = ap.parse_args()
    if args.hoje:
        clock.set_now(args.hoje)

    HISTORY.parent.mkdir(parents=True, exist_ok=True)
    conversation = args.conversa or uuid.uuid4().hex[:8]
    with sqlite3.connect(HISTORY, check_same_thread=False) as conn:
        teo = Teo(build(SqliteSaver(conn)), conversation)
        print(f"Empório da Música — atendimento | agora simulado: {clock.now():%d/%m/%Y %H:%M} | "
              f"conversa: {conversation} (Ctrl+C para sair)\n")
        while True:
            try:
                text = input("Você: ").strip()
            except (EOFError, KeyboardInterrupt):
                print(f"\nPara continuar depois: python -m emporio --conversa {conversation}")
                return
            if not text:
                continue
            messages = teo.reply_messages(text)
            if args.trace:
                for c in teo.tool_calls():
                    print(f"  [ferramenta] {c['name']}({json.dumps(c['args'], ensure_ascii=False)})")
            for n in teo.notices:  # problems as status lines, apart from Téo's words (D-60)
                print(f"  [{n['kind']}] {notices.text(n)}")
            if any(n["kind"] == "error" for n in teo.notices):
                print()
                continue
            for m in messages:  # one WhatsApp-style message at a time (D-55)
                print(f"Téo: {m}")
            print()


if __name__ == "__main__":
    main()
