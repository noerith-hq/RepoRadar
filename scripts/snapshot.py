#!/usr/bin/env python3
"""Append one row per repo per day to data/snapshots.jsonl.

Needs only the standard library and GITHUB_TOKEN. Repos come from watchlist.txt plus the
top results of queries.txt. Each row also holds release counts and downloads from the GitHub
GraphQL API and, for repos listed in packages.txt, last month's package downloads.
A release or package lookup that fails is stored as null and never stops the snapshot.
"""
import datetime as dt
import http.client
import json
import os
import pathlib
import sys
import time
import urllib.parse
import urllib.request
import zoneinfo

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "data" / "snapshots.jsonl"
PER_QUERY = int(os.environ.get("PER_QUERY", "15"))
BOUGHT_STARS = 50  # a repo with this many stars and fewer than 1 fork per 200 stars most likely bought them
ZONE = zoneinfo.ZoneInfo("Asia/Ho_Chi_Minh")  # a row's day; GitHub starts the scheduled run hours late, across midnight UTC
TOKEN = os.environ.get("GITHUB_TOKEN", "")


# Files are read for the newest 10 releases only: GitHub refuses the query for projects with many files.
RELEASES = """query($owner:String!,$name:String!){repository(owner:$owner,name:$name){
  all:releases(first:100,orderBy:{field:CREATED_AT,direction:DESC}){nodes{publishedAt isDraft}}
  newest:releases(first:10,orderBy:{field:CREATED_AT,direction:DESC}){nodes{isDraft
    releaseAssets(first:100){nodes{downloadCount}}}}}}"""


def get(url, payload=None):
    headers = {"User-Agent": "RepoRadar"}
    if payload:
        headers["Authorization"] = f"Bearer {TOKEN}"
    req = urllib.request.Request(url, json.dumps(payload).encode() if payload else None, headers)
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)


def releases_of(repo):
    owner, name = repo.split("/")
    answer = get("https://api.github.com/graphql", {"query": RELEASES, "variables": {"owner": owner, "name": name}})
    time.sleep(0.5)  # stay under GitHub's limit on bursts
    if answer.get("errors"):
        raise ValueError(answer["errors"][0]["message"])
    return answer["data"]["repository"]


def attempt(what, call):
    try:
        return call()
    except (OSError, http.client.HTTPException, ValueError, KeyError, TypeError) as e:
        print(f"skipped {what}: {e}", file=sys.stderr)
        return None


def release_stats(releases, today):
    """Counts and dates from the newest 100 releases, downloads from the newest 10; drafts left out."""
    published = [r for r in releases["all"]["nodes"] if r["publishedAt"] and not r["isDraft"]]
    since = (dt.date.fromisoformat(today) - dt.timedelta(days=30)).isoformat()
    return {
        "releases_30d": sum(r["publishedAt"][:10] > since for r in published),
        "last_release_at": max((r["publishedAt"] for r in published), default=None),
        "release_downloads": sum(a["downloadCount"] for r in releases["newest"]["nodes"] if not r["isDraft"]
                                 for a in r["releaseAssets"]["nodes"]),
    }


def package_downloads(package):
    """Downloads in the last month, as the registry counts them (CI and bots included)."""
    registry, _, name = package.partition(":")
    if registry == "npm":
        return get("https://api.npmjs.org/downloads/point/last-month/" + name)["downloads"]
    if registry == "pypi":
        return get(f"https://pypistats.org/api/packages/{name.lower()}/recent")["data"]["last_month"]
    raise ValueError(f"unknown registry {registry!r}")


def enrich(r, package):
    repo = r["repo"]
    releases = attempt(f"releases of {repo}", lambda: releases_of(repo))
    r.update(release_stats(releases, r["date"]) if releases is not None else
             {"releases_30d": None, "last_release_at": None, "release_downloads": None})
    r["package"] = package
    r["package_downloads_month"] = attempt(f"downloads of {package}", lambda: package_downloads(package)) if package else None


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


def looks_bought(item):
    return item["stargazers_count"] >= BOUGHT_STARS and item["forks_count"] * 200 < item["stargazers_count"]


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
    day = dt.datetime.now(ZONE).date()
    today = day.isoformat()
    since30 = (day - dt.timedelta(days=30)).isoformat()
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
        # Ask for a full page, so that the repos left out do not use up the query's places.
        kept = [item for item in search(q, 100) if not looks_bought(item)]
        for item in kept[:PER_QUERY]:
            rows.setdefault(item["full_name"].lower(), row(item, today, q))
    new = [r for k, r in sorted(rows.items()) if k not in done]
    packages = {repo.lower(): package for repo, package in (l.split() for l in lines("packages.txt"))}
    for r in new:
        enrich(r, packages.get(r["repo"].lower()))
    OUT.parent.mkdir(exist_ok=True)
    with OUT.open("a") as f:
        for r in new:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    print(f"{today}: {len(new)} rows added ({len(rows)} repos seen)")


if __name__ == "__main__":
    main()
