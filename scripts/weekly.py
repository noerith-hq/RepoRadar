#!/usr/bin/env python3
"""Print repos ranked by stars gained in the last N days (default 7)."""
import datetime as dt
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
days = int(sys.argv[1]) if len(sys.argv) > 1 else 7
rows = [json.loads(l) for l in (ROOT / "data" / "snapshots.jsonl").read_text().splitlines()]
by = {}
for r in rows:
    by.setdefault(r["repo"], {})[r["date"]] = r
today = max(r["date"] for r in rows)
start = (dt.date.fromisoformat(today) - dt.timedelta(days=days)).isoformat()
out = []
for repo, snaps in by.items():
    if today not in snaps:
        continue
    now = snaps[today]
    old = [d for d in snaps if d <= start]
    if old:
        gained, basis = now["stars"] - snaps[max(old)]["stars"], "measured"
    else:
        first = min(snaps)
        age = (dt.date.fromisoformat(today) - dt.date.fromisoformat(now["created_at"][:10])).days or 1
        if now["created_at"][:10] >= start:
            gained, basis = now["stars"], "new repo"
        else:
            gained, basis = round(now["stars"] / age * days), "estimate"
    fork = now["forks"] / now["stars"] if now["stars"] else 0
    out.append((gained, repo, now["stars"], fork, basis))
print(f"| Repo | Sao {days} ngày | Tổng sao | Fork % | Cách tính |\n|---|---|---|---|---|")
for gained, repo, stars, fork, basis in sorted(out, reverse=True)[:25]:
    print(f"| [{repo}](https://github.com/{repo}) | {gained} | {stars} | {fork:.1%} | {basis} |")
