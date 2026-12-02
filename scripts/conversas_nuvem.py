"""Read the conversations people had on the public page (Cloud Run) for review.

On Cloud Run the disk is temporary, so app.py also writes every customer message to Cloud Logging
(kept 30 days). This script reads them back, groups them by conversation and prints them in order.

    python scripts/conversas_nuvem.py            # conversations from the last 24 h
    python scripts/conversas_nuvem.py --horas 72
    python scripts/conversas_nuvem.py --ultima   # only the most recent conversation
    python scripts/conversas_nuvem.py --salvar   # also save each one to var/conversas-nuvem/<id>.jsonl
"""
from __future__ import annotations

import argparse
import json
import subprocess
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from pathlib import Path

PROJECT, SERVICE = "teo-emporio-1202", "teo"
OUT = Path(__file__).resolve().parent.parent / "var" / "conversas-nuvem"


def fetch(hours: int) -> list[dict]:
    since = (datetime.now(timezone.utc) - timedelta(hours=hours)).strftime("%Y-%m-%dT%H:%M:%SZ")
    query = (f'resource.type="cloud_run_revision" AND resource.labels.service_name="{SERVICE}" '
             f'AND jsonPayload.message="conversa" AND timestamp>="{since}"')
    out = subprocess.run(["gcloud", "logging", "read", query, "--project", PROJECT, "--limit", "5000",
                          "--order", "asc", "--format", "json"], capture_output=True, text=True, check=True).stdout
    return [{**e["jsonPayload"], "_ts": e["timestamp"]} for e in json.loads(out or "[]")]


def local_time(ts: str) -> str:
    dt = datetime.fromisoformat(ts.replace("Z", "+00:00")).astimezone(timezone(timedelta(hours=-3)))
    return dt.strftime("%d/%m %H:%M:%S")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--horas", type=int, default=24)
    ap.add_argument("--ultima", action="store_true")
    ap.add_argument("--salvar", action="store_true")
    args = ap.parse_args()

    convs: dict[str, list[dict]] = defaultdict(list)
    for row in fetch(args.horas):
        convs[row["conversa"]].append(row)
    ids = sorted(convs, key=lambda c: convs[c][0]["_ts"])
    if args.ultima:
        ids = ids[-1:]
    if not ids:
        print(f"Nenhuma conversa nas últimas {args.horas} h.")
        return
    for cid in ids:
        rows = convs[cid]
        print(f"\n=== conversa {cid} · {local_time(rows[0]['_ts'])} (Brasília) · idioma {rows[0].get('idioma')} "
              f"· {len(rows)} mensagens ===")
        for r in rows:
            print(f"\n[{local_time(r['_ts'])}] cliente: {r['cliente']}")
            for c in r.get("ferramentas") or []:
                print(f"    ferramenta: {c.get('name')}({', '.join(str(v) for v in (c.get('args') or {}).values())})")
            for a in r.get("teo") or []:
                print(f"  téo: {a}")
            for n in r.get("avisos") or []:
                print(f"    aviso: {n.get('code')} {n.get('model', '')}")
        if args.salvar:
            OUT.mkdir(parents=True, exist_ok=True)
            with open(OUT / f"{rows[0].get('inicio', '')}-{cid}.jsonl", "w", encoding="utf-8") as f:
                for r in rows:
                    f.write(json.dumps(r, ensure_ascii=False) + "\n")
    if args.salvar:
        print(f"\nSalvas em {OUT}")


if __name__ == "__main__":
    main()
