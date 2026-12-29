# RepoRadar

A daily snapshot of GitHub repositories in **AI agents, evals and data tooling**
(semantic layers, text-to-SQL, catalogs, MCP), so you can see which ones are
actually gaining stars this week instead of guessing from a single trending page.

- Every day a GitHub Action runs `scripts/snapshot.py`. It reads `watchlist.txt`
  and the top results of `queries.txt` through the GitHub search API, and appends one
  row per repo to [`data/snapshots.jsonl`](data/snapshots.jsonl): stars, forks,
  open issues, created and last push dates, language, license, topics.
- Each row also records how the project ships and whether it is used: releases in the last
  30 days, date of the last release, downloads of the files of the newest 10 releases and,
  for repos in `packages.txt`, npm or PyPI downloads in the last month. Registries count CI
  and bots too, so compare projects on the same registry only. Rows before these fields
  were added do not have them; `null` means the lookup failed or does not apply.
- Search results with 50 or more stars and fewer than 1 fork per 200 stars are left out: that
  pattern points to bought stars. Repos in `watchlist.txt` are always kept.
- `python scripts/weekly.py 7` ranks repos by stars gained in the last 7 days
  from those snapshots.

No dependencies beyond Python 3.10+. Only public repository metadata is stored.

## Add a repo or a search

Open a pull request that adds a line to `watchlist.txt` (`owner/repo`) or
`queries.txt` (any GitHub repository search; `{since30}` means 30 days ago). To track package
downloads, add `owner/repo registry:name` to `packages.txt`.

## License

MIT. Maintained by [NOERITH](https://github.com/noerith-hq).
