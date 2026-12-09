# RepoRadar

A daily snapshot of GitHub repositories in **AI agents, evals and data tooling**
(semantic layers, text-to-SQL, catalogs, MCP), so you can see which ones are
actually gaining stars this week instead of guessing from a single trending page.

- Every day a GitHub Action runs `scripts/snapshot.py`. It reads `watchlist.txt`
  and the top results of `queries.txt` through the GitHub search API, and appends one
  row per repo to [`data/snapshots.jsonl`](data/snapshots.jsonl): stars, forks,
  open issues, created and last push dates, language, license, topics.
- `python scripts/weekly.py 7` ranks repos by stars gained in the last 7 days
  from those snapshots.

No dependencies beyond Python 3.10+. Only public repository metadata is stored.

## Add a repo or a search

Open a pull request that adds a line to `watchlist.txt` (`owner/repo`) or
`queries.txt` (any GitHub repository search; `{since30}` means 30 days ago).

## License

MIT. Maintained by [NOERITH](https://github.com/noerith-hq).
