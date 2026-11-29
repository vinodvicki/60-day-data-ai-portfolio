# Data provenance — Day 22 GitHub Open-Source Trends Analyzer

## Source

- **Primary: GitHub REST API, `https://api.github.com`, fetched 2026-11-29
  (Sunday), unauthenticated.** No key required at this volume; the
  optional `GITHUB_TOKEN` env var was not used. Endpoints, per repo
  (canonical names only — the search API returns HTTP 422 on
  non-canonical names, e.g. `facebook/react`):
  `GET /repos/{repo}` (metadata),
  `GET /repos/{repo}/releases?per_page=100`,
  `GET /repos/{repo}/contributors?per_page=1&anon=true` (count from the
  `Link` header `rel="last"` page),
  `GET /repos/{repo}/contributors?per_page=100` (top-100 contributors),
  `GET /repos/{repo}/issues?state=all&per_page=100`,
  `GET /search/issues` × 5 (total, `state:open`, `state:closed`,
  `created:>=2026-08-31`, `closed:>=2026-08-31`).
- **Reference date for all windows: 2026-11-29.** 90-day window from
  2026-08-31; 12-month window from 2025-11-29.
- **Attribution:** "Data: GitHub REST API (https://api.github.com),
  fetched 2026-11-29. Repository data © the respective project owners;
  GitHub and the GitHub logo are trademarks of GitHub, Inc."
- **Terms:** public repo metadata is public data; no key required at
  this volume. Rate limits: core 60 req/hr unauthenticated (5,000/hr
  with a token); search 10 req/min unauthenticated (30/min with a
  token). No personal data is fetched (no user emails, no private
  repos). Contributor logins are public GitHub usernames.

## Fetch outcome

- **All 100 calls returned HTTP 200 on 2026-11-29 (50 core + 50 search),
  in a single pass of ~6 minutes** (search paced ≥ 7 s apart, core ~1 s
  apart). No 403/429, no quota stop. `data_source.json` records
  `"source": "live"`, `"synthetic": false`, the endpoint list and the
  call counts. No synthetic data anywhere in the build.
- **Both unverified items from the brief (§6) verified on first use:**
  the search date qualifiers (`created:>=` / `closed:>=`) returned 200
  for all 10 repos (`date_qualifier_verified: true` in
  `data_source.json` — no fallback was needed), and
  `contributors?per_page=100` returned the standard array of
  `login` + `contributions` objects
  (`contributors_top100_verified: true`).
- **10 repos, all coverage-verified** (metadata + ≥1 release + issue
  data + contributor data): microsoft/vscode, react/react,
  tensorflow/tensorflow, pytorch/pytorch, kubernetes/kubernetes,
  rust-lang/rust, nodejs/node, microsoft/typescript, pandas-dev/pandas,
  vercel/next.js. No repo is archived; all had a push within the last
  3 days of the fetch.
- **5 candidates rejected, not re-tried** (brief §1.4 — their absence is
  a finding, not a gap): python/cpython, torvalds/linux, golang/go,
  django/django, apache/spark publish zero GitHub releases and/or zero
  GitHub issues (they ship releases and track issues elsewhere).

## Row counts and coverage

| File | Rows | Notes |
|---|---|---|
| `data/raw/<slug>_repo.json` (×10) | 10 | Full repo metadata |
| `data/raw/<slug>_releases.json` (×10) | 100 each (71 for pytorch) | Trimmed — see below |
| `data/raw/<slug>_contributors_count.json` (×10) | 10 | Count + `Link` header + top contributor |
| `data/raw/<slug>_contributors_top100.json` (×10) | 100 each | Trimmed — see below |
| `data/raw/<slug>_issues.json` (×10) | 100 each | Trimmed — see below |
| `data/raw/<slug>_search.json` (×10) | 10 | 5 search totals each |
| `data/processed/repo_summary.csv` | 10 | One row per repo |
| `data/processed/issue_activity.csv` | 10 | One row per repo |
| `data/processed/releases.csv` | 10 | One row per repo |
| `data/processed/momentum.csv` | 10 | Composite + all four sub-scores |
| `data/processed/summary_stats.csv` | 8 metrics | Headline numbers |
| `data/processed/github_trends.sqlite` | 4 tables × 10 rows | repos / issue_activity / releases / momentum |

## Raw-file trimming (size decision, plan §3)

The full API payloads are far larger than the 1 MB-per-file / 5 MB-per-day
commit rule allows: full release bodies alone total ~10.7 MB, full issue
bodies ~7.2 MB, and the untrimmed day total was **19.06 MB with 3 files
over 1 MB** (pytorch releases 3.2 MB, nodejs releases 2.4 MB, tensorflow
releases 1.1 MB). The plan's stated fallback (git-ignore the per-repo
issues lists) would only have removed ~7.2 MB, leaving ~11.9 MB — still
over the limit — so the raw files instead store **only the fields the
metrics consume**, trimmed at fetch time by `src/data_pipeline.py`
(`trim_releases` / `trim_issues` / `trim_contributors`):

- releases: `tag_name`, `published_at`, `prerelease`, `draft` only;
- issues: `number`, `created_at`, `closed_at`, plus the `pull_request`
  marker only;
- contributors (top 100): `login`, `contributions` only;
- repo metadata and search totals are stored whole.

The trimmed files are the complete provenance record for every published
number — no published metric reads a field that was dropped. A full
payload is one `python -m src.data_pipeline --live` re-fetch away.
After trimming, **data/ totals 420,926 bytes and the largest file is
`data/processed/github_trends.sqlite` (20,480 bytes)** — every raw file
is under 1 MB and the day total is under 5 MB.

## Per-repo coverage and anomalies (verified from the fetch)

- **microsoft/typescript language is "Go" as returned by the API**
  (verified twice by the researcher, again in this fetch) — displayed
  as-is, never overridden. Its stable releases are additionally filtered
  to compiler-release tags matching `^v\d` (its latest tags include
  `vscode-typescript/` tags).
- **nodejs/node latest "stable" release is `v27.0.0-alpha.0.2.0`** —
  GitHub marks that tag `prerelease: false`, so by the brief's flag rule
  (`prerelease=false`, `draft=false`) it counts as stable. It is shown
  as returned, not reclassified.
- **tensorflow/tensorflow has 1 stable release in the last 12 months**
  (v2.21.0, 2026-03-06; 268 days ago). v2.20.0/v2.19.1 were published
  2025-08-13, before the 12-month window start.
- **Median time-to-close is a thin-sample estimate.** The newest 100
  issues are mostly pull requests, so after dropping PR items only 0–8
  closed non-PR issues per repo feed the median: react/react and
  tensorflow/tensorflow have **n=0 (no median)**, kubernetes n=1,
  pytorch n=2, rust n=3, nodejs n=3, pandas n=3, vscode n=6, next.js
  n=7, typescript n=8. Repos with n<5 are flagged `median_close_thin`
  in `issue_activity.csv`. Medians use full timestamp precision
  (fractional days), so same-day closes read ~0.00–0.05 days, not
  exactly 0.
- **Contributor counts include bots** — e.g. tensorflow's top
  contributor is `tensorflower-gardener` (60,620 contributions),
  kubernetes' is `k8s-ci-robot` (27,325), rust's is `bors` (49,317),
  pytorch's is `pytorchmergebot` (5,891). Bots are shown as returned,
  not stripped; they inflate the top-10 share.
- **90-day closure ratios are capped at 1.0** — closed-last-90d counts
  issues opened before the window, so several repos close more than
  they opened (pandas 1,267 closed vs 221 opened).

## Manual validation (one metric, by hand)

Independent recomputation from the raw JSONs with plain arithmetic only
(no `src` imports), script at
`~/workspace/runs/day22-hand-validation.py`:

- **rust-lang/rust momentum 95.3, diff 0** — push age 0d → 100; 16
  stable releases in 12 months → 100; opened-90d 1,163, closed-90d
  1,239 → ratio capped 1.0, median 0.3008d (n=3) → issue
  responsiveness 100.0; 9,087 contributors, top-10 share 0.472209 →
  contributor breadth 76.4; 0.30×100 + 0.25×100 + 0.25×100.0 +
  0.20×76.4 = **95.3**, matching `momentum.csv` exactly, including all
  four sub-scores.
- **react/react lifetime closure rate, diff 0.0** — 13,983 closed /
  (890 open + 13,983 closed) = 0.940160021515498, matching
  `issue_activity.csv` exactly.

## Versions used for this build

- Python 3.12.3; pandas 3.1.1, numpy 2.5.4, matplotlib 3.11.2,
  streamlit 1.66.1, requests 2.34.2, pytest 9.2.0, pytest-cov 7.1.0,
  jupyter 1.1.1, nbformat 5.11.1 (see `requirements.txt`).
- Dev tools: ruff 0.17.4, black 26.10.1, mypy 2.4.1.
