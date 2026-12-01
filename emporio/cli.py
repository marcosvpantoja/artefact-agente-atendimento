"""Interactive CLI:  python -m emporio.cli [--trace]"""
import sys

from .agent import Agent


def main() -> None:
    agent = Agent(trace="--trace" in sys.argv)
    print("Empório da Música — atendimento (Ctrl+C para sair)\n")
    while True:
        try:
            text = input("Você: ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            return
        if text:
            print(f"Téo: {agent.reply(text)}\n")


if __name__ == "__main__":
    main()
