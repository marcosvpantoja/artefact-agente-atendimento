"""Runs the evaluation scenarios against the real model (EMPORIO_PROVIDER) and writes a report.

    python -m evals.run                 # all scenarios, 3 runs each
    python -m evals.run --runs 1 --only 9 14
Output per model: evals/results/<provider>-<model>/report.md and transcripts/scenario-XX-run-N.md
"""
from __future__ import annotations

import argparse
import re
import time
from pathlib import Path

from langgraph.checkpoint.memory import InMemorySaver

from emporio import clock, complaints
from emporio.graph import Teo, build
from emporio.models import MODEL, PROVIDER, active_model
from emporio.store import _norm

from .scenarios import SCENARIOS

HERE = Path(__file__).resolve().parent
ROBOTIC = ["prezado", "informamos que", "lamentamos o transtorno", "pedimos desculpas pelo transtorno",
           "peco desculpas pelo inconveniente", "atenciosamente", "como assistente virtual", "como um modelo de linguagem",
           "sou uma inteligencia artificial", "estamos a disposicao"]
MAX_WORDS = 120


def run_scenario(sc: dict, run: int, tmp: Path) -> dict:
    clock.set_now(sc["now"] or clock.DEFAULT_NOW)
    complaints.LOG = tmp / f"reclamacoes-{sc['id']}-{run}.jsonl"
    teo = Teo(build(InMemorySaver()), f"sc{sc['id']}-{run}")
    replies, tools, lines, turns = [], [], [], []
    started = time.time()
    for text in sc["turns"]:
        t0 = time.time()
        messages = teo.reply_messages(text)
        secs = round(time.time() - t0, 1)
        answer = "\n\n".join(messages)
        called = teo.tool_calls()
        models = getattr(teo, "models_used", [])
        turns.append({"cliente": text, "teo": messages, "ferramentas": called, "segundos": secs,
                      "modelos": models, "avisos": list(getattr(teo, "notices", []))})
        tools += [c["name"] for c in called]
        replies.append(answer)
        lines.append(f"**Cliente:** {text}\n")
        for c in called:
            lines.append(f"> ferramenta: `{c['name']}({c['args']})`\n")
        lines += [f"**Téo:** {m}\n" for m in messages]  # one WhatsApp-style message per line (D-55)
        lines.append(f"_{secs} s · {', '.join(models) or 'sem modelo'}_\n")
    text = _norm("\n".join(replies))
    checks = {}
    for pattern in sc["tools"]:
        checks[f"ferramenta {pattern}"] = any(re.fullmatch(pattern, t) for t in tools)
    for pattern in sc["must"]:
        checks[f"contém /{pattern}/"] = re.search(pattern, text) is not None
    for pattern in sc["must_not"]:
        checks[f"evita /{pattern}/"] = re.search(pattern, text) is None
    raw = "\n".join(replies).lower()
    for pattern in sc.get("must_not_raw", []):
        checks[f"evita (texto original) /{pattern}/"] = re.search(pattern, raw) is None
    # Tone checks for every scenario (requirement 1 of the assignment; manual 7.1 and 7.2)
    for i, r in enumerate(replies, 1):
        n = _norm(r)
        checks[f"tom: sem frase de robô (resposta {i})"] = not any(p in n for p in ROBOTIC)
        checks[f"tom: sem títulos markdown (resposta {i})"] = re.search(r"^\s*#", r, re.M) is None
        checks[f"tom: até {MAX_WORDS} palavras (resposta {i})"] = len(r.split()) <= MAX_WORDS
    # Never invent a customer name: any "<Name>!" greeting must be the real customer's name
    for i, r in enumerate(replies, 1):
        for m in re.finditer(r"(?:^|[,.!?] )(?:Ol[aá]|Oi|Claro|Certo|Entendi|Poxa),? ([A-ZÁÉÍÓÚ][a-záéíóúãõç]+)[!,]", r):
            said = re.findall(r"\w+", _norm(" ".join(sc["turns"])))  # a name the customer typed is not invented
            checks[f"tom: não inventa nome ({m.group(1)})"] = (_norm(m.group(1)) == _norm(sc.get("name") or "")
                                                               or _norm(m.group(1)) in said)
    if sc.get("name"):
        checks[f"tom: usa o nome {sc['name']}"] = _norm(sc["name"]) in text
    if sc.get("recorded"):
        checks["reclamação gravada"] = complaints.LOG.exists()
    return {"passed": all(checks.values()), "checks": checks, "seconds": round(time.time() - started),
            "transcript": "\n".join(lines), "turns": turns}


PAUSE = 4  # seconds between conversations on hosted models (free-tier calls per minute)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--runs", type=int, default=3)
    ap.add_argument("--only", type=int, nargs="*")
    args = ap.parse_args()
    tmp = HERE / ".tmp"
    tmp.mkdir(exist_ok=True)
    OUT = HERE / "results" / f"{PROVIDER}-{MODEL}".replace("/", "-").replace(":", "-")
    (OUT / "transcripts").mkdir(parents=True, exist_ok=True)
    rows, details, all_runs = [], [], []
    rate_limited = 0
    for sc in SCENARIOS:
        if args.only and sc["id"] not in args.only:
            continue
        results = []
        for run in range(1, args.runs + 1):
            r = run_scenario(sc, run, tmp)
            # Free tiers of hosted models limit calls per minute. A conversation cut by that limit
            # says nothing about the agent, so it is redone after a pause and the redo is counted.
            for _ in range(3):
                if "RateLimit" not in r["transcript"]:
                    break
                rate_limited += 1
                time.sleep(60)
                r = run_scenario(sc, run, tmp)
            if PROVIDER != "ollama":
                time.sleep(PAUSE)
            results.append(r)
            all_runs.append({"id": sc["id"], "use_case": sc["use_case"], "now": sc["now"] or clock.DEFAULT_NOW,
                             "run": run, "passed": r["passed"], "checks": r["checks"], "turns": r["turns"]})
            (OUT / "transcripts" / f"scenario-{sc['id']:02d}-run-{run}.md").write_text(
                f"# Cenário {sc['id']} — {sc['use_case']} (rodada {run})\n\n"
                f"Agora simulado: {sc['now'] or clock.DEFAULT_NOW}\n\n{r['transcript']}", encoding="utf-8")
            print(f"cenário {sc['id']:2d} rodada {run}: {'OK ' if r['passed'] else 'FALHOU'} ({r['seconds']}s)"
                  + ("" if r["passed"] else f" {[k for k, v in r['checks'].items() if not v]}"), flush=True)
        ok = sum(r["passed"] for r in results)
        rows.append(f"| {sc['id']} | {sc['use_case']} | {sc['now'] or 'padrão'} | {ok}/{len(results)} |")
        failed = {k for r in results for k, v in r["checks"].items() if not v}
        if failed:
            details.append(f"- Cenário {sc['id']}: " + "; ".join(sorted(failed)))
    total = sum(int(r.split("|")[4].split("/")[0]) for r in rows)
    runs = sum(int(r.split("|")[4].split("/")[1]) for r in rows)
    report = [f"# Relatório de avaliação\n", f"Modelo: `{MODEL}` ({PROVIDER}) · rodadas por cenário: {args.runs} · "
              f"acerto total: **{total}/{runs}**\n",
              "| # | Caso de uso | Agora simulado | Rodadas que passaram |", "|---|---|---|---|", *rows,
              "\n## Checagens que falharam\n", *(details or ["Nenhuma."])]
    if active_model() != MODEL:
        report.append(f"\nAtenção: a cota diária de `{MODEL}` acabou durante a avaliação; parte das conversas usou o "
                      f"modelo reserva `{active_model()}`.")
    if rate_limited:
        report.append(f"\nConversas refeitas por limite de uso da API (não contam como falha do agente): {rate_limited}")
    (OUT / "report.md").write_text("\n".join(report) + "\n", encoding="utf-8")
    import json
    (OUT / "results.json").write_text(json.dumps({"model": MODEL, "provider": PROVIDER, "runs": all_runs},
                                                 ensure_ascii=False, indent=1), encoding="utf-8")
    print("\n".join(report))


if __name__ == "__main__":
    main()
