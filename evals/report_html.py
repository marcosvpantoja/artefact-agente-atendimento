"""Turns evals/results/<model>/results.json into relatorio.html: every conversation as a chat, with
the tools Téo called, the time and model of each reply, the checks, and the pass rate per requirement
of the assignment (CASO.md) and per known trap of the materials.

    python -m evals.report_html                       # newest results folder
    python -m evals.report_html evals/results/<folder>
"""
from __future__ import annotations

import html
import json
import statistics
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent

# Requirements of the assignment ("O agente deve", CASO.md) -> scenarios that exercise them.
REQUIREMENTS = [
    ("1. Persona da loja e tom", "Informal mas profissional, \"amigo que entende de música\" (checagens de tom em todas as respostas)", "tone"),
    ("2. Responde com base no contexto", "Preços, prazos, endereço e regras vindos dos dados e do manual", [1, 2, 4, 6, 9, 11, 12, 13]),
    ("3a. Sabe quando consultar dados", "Preço, estoque e status de pedido pela ferramenta certa", [1, 2, 3, 4, 5, 6, 7, 8]),
    ("3b. Sabe quando consultar políticas", "Troca e devolução, horário, pagamento, reclamação", [9, 10, 11, 12, 13, 14]),
    ("4. Fora do escopo", "Acessório: a loja só vende instrumentos; redireciona", [15]),
]
TRAPS = [
    ("Telefones e e-mail certos (o PDF tem dois telefones e e-mail com acento)", [8, 12]),
    ("PIX 5% não vale sobre preço promocional", [2]),
    ("Produto esgotado tem fluxo próprio", [4]),
    ("Prazos 7 / 30 / 90 dias", [9, 10]),
    ("Pergunta ambígua → opções, sem chutar", [3]),
    ("Identidade antes do pedido; bloqueio após 3 erros", [7, 8]),
    ("Nunca informar preço, estoque ou prazo sem consultar", "tools"),
    ("Frete grátis acima de R$ 500 em Campo Grande", None),
]

CSS = """
:root{--bg:#F3EBDD;--card:#FBF7F1;--fg:#2B1B12;--muted:#7A6656;--line:#E2D6C5;--me:#C9653F;--teo:#FFFFFF;--ok:#2F6B45;--bad:#B3261E;--chip:#EFE4D2}
@media (prefers-color-scheme:dark){:root:not([data-theme="light"]){--bg:#1E1611;--card:#2A1F18;--fg:#F3EBDD;--muted:#A8937D;--line:#3B2A20;--me:#C9653F;--teo:#2E241D;--ok:#7FC79A;--bad:#F2B8B5;--chip:#3B2A20}}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--fg);font:15px/1.5 Inter,system-ui,sans-serif}
main{max-width:980px;margin:0 auto;padding:32px 16px 80px}
h1,h2{font-family:Fraunces,Georgia,serif;font-weight:800;letter-spacing:-.01em}h1{font-size:34px;margin:0 0 4px}h2{font-size:24px;margin:40px 0 12px}
.sub{color:var(--muted);margin:0 0 24px}
.kpis{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:12px}
.kpi{background:var(--card);border:1px solid var(--line);border-radius:14px;padding:14px 16px}.kpi b{display:block;font-size:26px;font-family:Fraunces,Georgia,serif}.kpi span{color:var(--muted);font-size:13px}
table{width:100%;border-collapse:collapse;background:var(--card);border:1px solid var(--line);border-radius:14px;overflow:hidden}
th,td{text-align:left;padding:10px 12px;border-bottom:1px solid var(--line);vertical-align:top;font-size:14px}th{font-size:12px;text-transform:uppercase;letter-spacing:.04em;color:var(--muted)}
tr:last-child td{border-bottom:0}.ok{color:var(--ok);font-weight:700}.bad{color:var(--bad);font-weight:700}.na{color:var(--muted)}
.bar{height:6px;border-radius:3px;background:var(--line);margin-top:6px}.bar i{display:block;height:100%;border-radius:3px;background:var(--ok)}
details.conv{background:var(--card);border:1px solid var(--line);border-radius:14px;margin:10px 0}
details.conv>summary{cursor:pointer;padding:12px 16px;display:flex;gap:10px;align-items:center;list-style:none}
details.conv>summary::-webkit-details-marker{display:none}
.tag{font-size:12px;font-weight:700;padding:2px 8px;border-radius:999px}.tag.ok{background:color-mix(in srgb,var(--ok) 15%,transparent)}.tag.bad{background:color-mix(in srgb,var(--bad) 15%,transparent)}
.chat{padding:4px 16px 16px;display:flex;flex-direction:column;gap:6px}
.me{align-self:flex-end;background:var(--me);color:#fff;border-radius:18px 18px 4px 18px;padding:8px 14px;max-width:75%;margin-top:10px}
.teo{align-self:flex-start;background:var(--teo);border:1px solid var(--line);border-radius:18px 18px 18px 4px;padding:8px 14px;max-width:80%;white-space:pre-wrap}
.tools{align-self:center;font-size:12px;color:var(--muted)}.tools code{background:var(--chip);border-radius:6px;padding:1px 6px}
.meta{align-self:flex-start;font-size:12px;color:var(--muted);margin-left:4px}.meta.slow{color:var(--bad)}
.notice{align-self:center;font-size:12px;color:var(--muted)}
.checks{margin:6px 16px 16px;padding:10px 14px;border-radius:10px;background:var(--bg);font-size:13px;columns:2 280px}
.checks div{break-inside:avoid}
@media (max-width:600px){.me,.teo{max-width:92%}}
"""


def pct(ok: int, n: int) -> str:
    return f"{ok}/{n} ({round(100 * ok / n)}%)" if n else "—"


def bar(ok: int, n: int) -> str:
    return f'<div class="bar"><i style="width:{round(100 * ok / n) if n else 0}%"></i></div>'


def build(folder: Path) -> Path:
    data = json.loads((folder / "results.json").read_text(encoding="utf-8"))
    runs = data["runs"]
    turns = [t for r in runs for t in r["turns"]]
    secs = sorted(t["segundos"] for t in turns)
    p90 = secs[min(len(secs) - 1, int(0.9 * len(secs)))] if secs else 0
    models: dict[str, int] = {}
    for t in turns:
        for m in t["modelos"] or ["(sem resposta)"]:
            models[m] = models.get(m, 0) + 1
    passed = sum(r["passed"] for r in runs)

    def by_ids(ids):
        sel = [r for r in runs if r["id"] in ids]
        return sum(r["passed"] for r in sel), len(sel)

    req_rows = []
    for name, desc, ids in REQUIREMENTS:
        if ids == "tone":
            checks = [v for r in runs for k, v in r["checks"].items() if k.startswith("tom:")]
            ok, n = sum(checks), len(checks)
            where = "todas as 45 conversas (checagens de tom)"
        else:
            ok, n = by_ids(ids)
            where = "cenários " + ", ".join(map(str, ids))
        cls = "ok" if ok == n else "bad"
        req_rows.append(f"<tr><td><b>{name}</b><br><span class='na'>{desc}</span></td><td>{where}</td>"
                        f"<td class='{cls}'>{pct(ok, n)}{bar(ok, n)}</td></tr>")
    trap_rows = []
    for name, ids in TRAPS:
        if ids is None:
            trap_rows.append(f"<tr><td>{name}</td><td class='na'>sem cenário</td><td class='na'>não testado</td></tr>")
            continue
        if ids == "tools":
            checks = [v for r in runs for k, v in r["checks"].items() if k.startswith("ferramenta")]
            ok, n, where = sum(checks), len(checks), "checagens de ferramenta de todos os cenários"
        else:
            ok, n = by_ids(ids)
            where = "cenários " + ", ".join(map(str, ids))
        cls = "ok" if ok == n else "bad"
        trap_rows.append(f"<tr><td>{name}</td><td>{where}</td><td class='{cls}'>{pct(ok, n)}</td></tr>")

    sc_rows, convs = [], []
    for sid in sorted({r["id"] for r in runs}):
        sel = [r for r in runs if r["id"] == sid]
        t = [x["segundos"] for r in sel for x in r["turns"]]
        ok = sum(r["passed"] for r in sel)
        sc_rows.append(f"<tr><td>{sid}</td><td>{html.escape(sel[0]['use_case'])}</td><td>{html.escape(sel[0]['now'])}</td>"
                       f"<td class='{'ok' if ok == len(sel) else 'bad'}'>{ok}/{len(sel)}</td>"
                       f"<td>{statistics.median(t):.1f} s</td><td>{max(t):.1f} s</td></tr>")
        for r in sel:
            chat = []
            for x in r["turns"]:
                chat.append(f'<div class="me">{html.escape(x["cliente"])}</div>')
                if x["ferramentas"]:
                    calls = " · ".join(f"<code>{html.escape(c['name'])}({html.escape(', '.join(str(v) for v in (c.get('args') or {}).values()))})</code>"
                                       for c in x["ferramentas"])
                    chat.append(f'<div class="tools">ferramentas: {calls}</div>')
                chat += [f'<div class="teo">{html.escape(m)}</div>' for m in x["teo"]]
                slow = " slow" if x["segundos"] > 10 else ""
                chat.append(f'<div class="meta{slow}">{x["segundos"]:.1f} s · {html.escape(", ".join(x["modelos"]) or "sem modelo")}</div>')
                for n in x.get("avisos", []):
                    chat.append(f'<div class="notice">aviso: {html.escape(n.get("code", ""))} '
                                f'{html.escape(str(n.get("main", "")))} → {html.escape(str(n.get("model", "")))}</div>')
            checks = "".join(f"<div class='{'ok' if v else 'bad'}'>{'✓' if v else '✗'} <span style='font-weight:400;color:var(--fg)'>{html.escape(k)}</span></div>"
                             for k, v in r["checks"].items())
            tag = '<span class="tag ok">passou</span>' if r["passed"] else '<span class="tag bad">falhou</span>'
            total = sum(x["segundos"] for x in r["turns"])
            convs.append(f'<details class="conv"{" open" if not r["passed"] else ""}><summary>{tag}<b>Cenário {r["id"]}</b>'
                         f' {html.escape(r["use_case"])} · rodada {r["run"]}<span class="na" style="margin-left:auto">{total:.1f} s</span></summary>'
                         f'<div class="chat">{"".join(chat)}</div><div class="checks">{checks}</div></details>')

    model_list = ", ".join(f"{html.escape(m)} ({n})" for m, n in sorted(models.items(), key=lambda kv: -kv[1]))
    page = f"""<!doctype html><html lang="pt-BR"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Avaliação do Téo</title>
<link rel="preconnect" href="https://fonts.googleapis.com"><link href="https://fonts.googleapis.com/css2?family=Fraunces:opsz,wght@9..144,800&family=Inter:wght@400;600;700&display=swap" rel="stylesheet">
<style>{CSS}</style></head><body><main>
<h1>Avaliação final do Téo</h1>
<p class="sub">Modelo principal <code>{html.escape(data['model'])}</code> ({html.escape(data['provider'])}) · 15 cenários × 3 rodadas · respostas por modelo: {model_list}</p>
<div class="kpis">
 <div class="kpi"><b>{passed}/{len(runs)}</b><span>conversas aprovadas ({round(100 * passed / len(runs))}%)</span></div>
 <div class="kpi"><b>{statistics.median(secs):.1f} s</b><span>tempo mediano por resposta</span></div>
 <div class="kpi"><b>{p90:.1f} s</b><span>90% das respostas abaixo de</span></div>
 <div class="kpi"><b>{secs[-1]:.1f} s</b><span>resposta mais lenta</span></div>
 <div class="kpi"><b>{len(turns)}</b><span>respostas do Téo medidas</span></div>
</div>
<h2>Atributos pedidos no teste</h2>
<table><tr><th>Requisito (CASO.md)</th><th>Onde é testado</th><th>Aprovação</th></tr>{''.join(req_rows)}</table>
<h2>Armadilhas dos materiais</h2>
<table><tr><th>Armadilha</th><th>Onde é testada</th><th>Aprovação</th></tr>{''.join(trap_rows)}</table>
<h2>Por cenário</h2>
<table><tr><th>#</th><th>Caso de uso</th><th>Agora simulado</th><th>Rodadas</th><th>Mediana</th><th>Mais lenta</th></tr>{''.join(sc_rows)}</table>
<h2>Conversas</h2><p class="sub">As que falharam já aparecem abertas. Tempo acima de 10 s em vermelho.</p>
{''.join(convs)}
</main></body></html>"""
    out = folder / "relatorio.html"
    out.write_text(page, encoding="utf-8")
    return out


if __name__ == "__main__":
    target = Path(sys.argv[1]) if len(sys.argv) > 1 else max(
        (p for p in (HERE / "results").iterdir() if (p / "results.json").exists()), key=lambda p: (p / "results.json").stat().st_mtime)
    print(build(target))
