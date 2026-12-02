# Data provenance — Day 24 Software Adoption Trend Dashboard

## Source

- **Provider:** GitHub REST API, `https://api.github.com` (docs:
  https://docs.github.com/en/rest). Public repository metadata is public
  data; no API key is required at this volume.
- **Endpoints used:** `GET /rate_limit` (free, before + after);
  `GET /repos/{owner}/{repo}` (17 flagships); `GET
  /repos/{owner}/{repo}/releases?per_page=100` (17 flagships);
  `GET /search/repositories?q={qualifier}+created:{year}-01-01..{year}-12-31&per_page=1`
  (51 calls — 9 languages × 3 years + 8 frameworks × 3 years).
- **Access date:** 2026-12-01 (reference date for all windows). Trend
  windows: full calendar years 2023, 2024, 2025. 2026 is a partial year
  and is excluded.
- **Auth:** unauthenticated (no `GITHUB_TOKEN` was set). The pipeline
  supports an optional `GITHUB_TOKEN` env var as a fallback only; it is
  never written to any file.
- **Licence / attribution:** "Data: GitHub REST API
  (https://api.github.com), fetched 2026-12-01. Repository metadata © the
  respective project owners; GitHub and the GitHub logo are trademarks of
  GitHub, Inc." GitHub API use is governed by the GitHub Terms of Service
  (https://docs.github.com/en/site-policy/github-terms/github-terms-of-service).
  No personal data is fetched beyond public GitHub usernames (`login`
  only); no emails, no private repos.

## Items (frozen scope — 17)

| Item | Group | Search qualifier | Flagship repo | Status |
|---|---|---|---|---|
| JavaScript | language | `language:javascript` | `nodejs/node` | verified |
| Python | language | `language:python` | `python/cpython` | verified |
| TypeScript | language | `language:typescript` | `microsoft/TypeScript` | verified |
| Java | language | `language:java` | `openjdk/jdk` | verified |
| C# | language | `language:c#` | `dotnet/runtime` | verified |
| Go | language | `language:go` | `golang/go` | verified |
| Kotlin | language | `language:kotlin` | `JetBrains/kotlin` | verified |
| Rust | language | `language:rust` | `rust-lang/rust` | verified |
| Swift | language | `language:swift` | `swiftlang/swift` | verified |
| React | framework | `topic:react` | `react/react` | verified |
| Next.js | framework | `topic:nextjs` | `vercel/next.js` | verified |
| Spring Boot | framework | `topic:spring-boot` | `spring-projects/spring-boot` | verified |
| Flask | framework | `topic:flask` | `pallets/flask` | verified |
| Django | framework | `topic:django` | `django/django` | verified |
| Laravel | framework | `topic:laravel` | `laravel/laravel` | verified |
| Angular | framework | `topic:angular` | `angular/angular` | verified |
| Vue | framework | `topic:vue` | `vuejs/vue` | verified |

All 17 flagships were verified on first fetch (HTTP 200, `full_name`
matching the requested repo). **No flagship was unresolved** — the skip
rule (drop health indicators, momentum not computed) was not triggered
for any item. No minimum-support rule applies to items (plan §0): all 17
are retained unconditionally.

## Fetch outcome

- **Quota:** core 60/hr, search 10/min (separate buckets). At fetch
  time: core `remaining 59` before, `remaining 55` after (the hourly
  window rolled over mid-fetch, so the pool refilled); search `remaining
  10` before and after (per-minute bucket). No 403s, no 429s.
- **Pacing:** core calls ~1.5 s apart, search calls ≥ 7 s apart. Total
  live run: ~8 minutes for 34 core + 51 search calls.
- **Counts vs the probe:** fetched counts match the researcher's probed
  counts to within a few dozen (e.g. Python 2025: fetched 6,865,420 vs
  probed 6,865,435; JavaScript 2025: 7,322,546 vs 7,322,585) — the
  expected `total_count` estimate shift, not an error. The committed
  CSVs are the frozen record.
- **Brief's printed total (plan §12 item 5):** the brief printed a
  9-language 2025 total of 23,297,469, but its own listed counts sum to
  23,540,972. Cohort shares here are computed at build time from the
  **fetched** counts (2025 language total 23,540,867; framework total
  152,211); the brief's printed total/shares are not copied.
- **Four flagships publish no GitHub Releases:** Python (`python/cpython`),
  Java (`openjdk/jdk`), Go (`golang/go`), and Django (`django/django`)
  return an empty list from `/releases` (verified live with a direct API
  call after the fetch). Their `releases_365` is 0 and their NLP corpora
  are description + topics only — a real data fact, not a fetch failure.
- **Two lower-bound cadences:** Next.js (12) and Angular (69) returned
  exactly 100 releases with the oldest still inside the 365-day window,
  so their `releases_365` is a lower bound (`releases_365_lower_bound =
  true`); the plan's core budget forbids paging further.
- **Vue flagship caveat:** `vuejs/vue` is the legacy Vue 2 repo — its
  description reads "This is the repo for Vue 2. For Vue 3, go to
  https://github.com/vuejs/core" — last pushed 2024-10-10, i.e. 782 days
  before the 2026-12-01 reference date (recency band "stale", recency
  component 0). Vue's topic count (4,321 in 2025) is additionally a lower
  bound (many Vue repos tag `vuejs`, `vue3`, or no topic). Both caveats
  are carried in the README, the insights summary, the notebook, and the
  dashboard.
- **Synthetic fallback:** not used. `data_source.json` records
  `synthetic: false`. No `*_synthetic.json` files exist.

## Row counts and coverage

| File | Rows | Notes |
|---|---|---|
| `data/raw/<slug>_meta.json` (×17) | 17 files | Trimmed flagship + releases (body ≤ 2,000 chars); largest 215 KB |
| `data/raw/search_counts.json` | 51 records | Every query string, `total_count`, `incomplete_results`, timestamp |
| `data/processed/new_repo_counts.csv` | 51 | 17 items × 3 years |
| `data/processed/indicators.csv` | 17 | YoY, CAGR, cohort shares, momentum + within-group rank |
| `data/processed/flagship_health.csv` | 17 | Stars/forks/issues, recency, cadence, issues per 1k stars |
| `data/processed/clusters.csv` | 17 | Cluster id + label, silhouette 0.2387, 7 z-features |
| `data/processed/nlp_terms.csv` | 174 | Top 10 terms/item (159 rows) + top 15 overall (15 rows) |
| `data/data_source.json` | 1 | Fetch date, endpoints, items, per-item kept counts, quota state |

Per-item kept counts (from `data_source.json` → `per_item`):
JavaScript 100 releases, Python 0, TypeScript 100, Java 0, C# 100, Go 0,
Kotlin 100, Rust 100, Swift 74, React 100, Next.js 100, Spring Boot 100,
Flask 38, Django 0, Laravel 100, Angular 100, Vue 100.

## Fields kept per flagship (trimmed at fetch time)

`full_name`, `description`, `topics`, `stargazers_count`, `forks_count`,
`open_issues_count`, `pushed_at`, `language`, `archived`, `html_url`,
`owner_login` (the full `owner` object is dropped). Per release:
`tag_name`, `name`, `published_at`, `body` (truncated to 2,000 chars),
`draft`, `prerelease`. Draft/prerelease releases are excluded from the
cadence count and the NLP corpus. Everything else (full `owner`/`author`
objects, `assets`, `reactions`) is dropped at fetch time.

## NLP stopwords

English stopwords (scikit-learn `ENGLISH_STOP_WORDS`) **plus** the
project stopword list for changelog boilerplate (frozen in plan §3.1,
also in `src/nlp.py` `PROJECT_STOPWORDS`): `release, version, fix,
fixed, fixes, update, updated, change, changes, add, added, remove,
removed, support, improve, improved, patch, minor, major, breaking,
deps, dependency, dependencies, bump, chore, merge, pull, request,
commit, github, readme, docs, test, tests, ci`.

Note: the pooled top terms are still dominated by URL fragments (`https`
7,034; `com` 6,422; `https com` 5,833) from links inside release bodies.
The tokeniser splits on non-letters, so URLs break into `https` / `com`
fragments that no stopword removes. This is a corpus artefact of the
frozen method, disclosed in the README and insights summary rather than
cleaned away by changing the stopword list after the fact.

## Commit rule for data files

- Small raw data IS committed: files under 1 MB each (under 5 MB per day
  folder) are part of the deliverable — `.gitignore` must NOT exclude
  `data/`. Anything larger must be `.gitignore`d and regenerated by the
  pipeline; record how to re-fetch it here.
- Current sizes: largest raw file 215 KB (`spring-boot_meta.json`);
  `data/` total 1.54 MB. All inside the rule.
- Synthetic fallback output (`data/raw/*_synthetic.json`) is git-ignored
  and must never overwrite real raw files.

## Manual validation (one metric, by hand)

Python YoY growth 2024→2025, recomputed by hand from the committed
`new_repo_counts.csv` counts (Python 2024 = 4,035,331; 2025 = 6,865,420):

(6,865,420 − 4,035,331) / 4,035,331 = 2,830,089 / 4,035,331 = 0.701328
→ **+70.1%**, matching `indicators.csv` `yoy_2025 = 0.701328` and the
dashboard exactly (diff 0.0 pp). Cross-check: JavaScript
(7,322,546 − 6,144,950) / 6,144,950 = 0.191636 → +19.2%, matching
`indicators.csv`; TypeScript (4,500,427 − 2,251,202) / 2,251,202 =
0.999122 → +99.9%, matching `indicators.csv`.

## Versions used for this build

Python 3.12.3; pandas 3.1.1, numpy 2.5.5, scikit-learn 1.9.1,
matplotlib 3.11.2, streamlit 1.67.0, requests 2.34.2, pytest 9.2.0,
pytest-cov 7.1.0, jupyter 1.1.1, nbformat 5.11.1; ruff 0.17.4, black
26.10.1, mypy 2.4.1.
