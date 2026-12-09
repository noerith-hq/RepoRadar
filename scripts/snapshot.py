#!/usr/bin/env python3
"""Append one row per repo per day to data/snapshots.jsonl.

Uses only the GitHub search API (no extra packages). Needs GITHUB_TOKEN.
Repos come from watchlist.txt plus the top results of queries.txt.
"""
import datetime as dt
import json
import os
import pathlib
import time
import urllib.parse
import urllib.request

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "data" / "snapshots.jsonl"
PER_QUERY = int(os.environ.get("PER_QUERY", "15"))
TOKEN = os.environ.get("GITHUB_TOKEN", "")


def search(q, per_page):
    url = "https://api.github.com/search/repositories?" + urllib.parse.urlencode(
        {"q": q, "sort": "stars", "order": "desc", "per_page": per_page}
    )
    req = urllib.request.Request(url, headers={
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
        "User-Agent": "RepoRadar",
        **({"Authorization": f"Bearer {TOKEN}"} if TOKEN else {}),
    })
    with urllib.request.urlopen(req, timeout=30) as r:
        data = json.load(r)
    time.sleep(2.5)  # search API allows 30 requests a minute with a token
    return data.get("items", [])


def lines(name):
    p = ROOT / name
    return [l.strip() for l in p.read_text().splitlines() if l.strip() and not l.startswith("#")]


def row(item, today, source):
    return {
        "date": today,
        "repo": item["full_name"],
        "stars": item["stargazers_count"],
        "forks": item["forks_count"],
        "open_issues": item["open_issues_count"],
        "created_at": item["created_at"],
        "pushed_at": item["pushed_at"],
        "language": item.get("language"),
        "license": (item.get("license") or {}).get("spdx_id"),
        "topics": item.get("topics", []),
        "description": (item.get("description") or "")[:300],
        "source": source,
    }


def main():
    today = dt.date.today().isoformat()
    since30 = (dt.date.today() - dt.timedelta(days=30)).isoformat()
    done = set()
    if OUT.exists():
        for l in OUT.read_text().splitlines():
            r = json.loads(l)
            if r["date"] == today:
                done.add(r["repo"].lower())
    rows = {}
    for repo in lines("watchlist.txt"):
        for item in search(f"repo:{repo}", 1):
            rows.setdefault(item["full_name"].lower(), row(item, today, "watchlist"))
    for q in lines("queries.txt"):
        q = q.replace("{since30}", since30)
        for item in search(q, PER_QUERY):
            rows.setdefault(item["full_name"].lower(), row(item, today, q))
    new = [r for k, r in sorted(rows.items()) if k not in done]
    OUT.parent.mkdir(exist_ok=True)
    with OUT.open("a") as f:
        for r in new:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    print(f"{today}: {len(new)} rows added ({len(rows)} repos seen)")


if __name__ == "__main__":
    main()
