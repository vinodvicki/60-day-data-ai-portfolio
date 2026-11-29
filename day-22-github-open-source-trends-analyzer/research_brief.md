# Day 22 — GitHub Open-Source Trends Analyzer: Research Brief

**Status:** VERIFIED — researcher probe complete 2026-11-29 (Sunday).
**Sector:** Technology & Software, Phase 2 (Days 16–30).
**Roadmap entry (verbatim, build only this):** "DAY 22 | GitHub Open-Source Trends Analyzer — Problem / analysis: Assess issue activity, releases, stars, contributors, and maintenance momentum across projects. GitHub deliverable: Developer ecosystem trends dashboard."
**Business question:** Which major open-source projects are the healthiest and most actively maintained right now — and where is developer-ecosystem momentum concentrating?

## 1. Data source — verified by probe

- **Source:** GitHub REST API, base URL `https://api.github.com`.
- **Docs / attribution:** https://docs.github.com/en/rest — "GitHub REST API". No API key required for the unauthenticated tier used here. Attribute in README and `data/README.md` as: "Data: GitHub REST API (https://api.github.com), fetched 2026-11-29, unauthenticated."
- **Auth:** none. Optional override: `GITHUB_TOKEN` env var (personal access token, never committed, never written to any file) raises core limit 60 → 5,000 req/hr and search 10 → 30 req/min. The coder's fetch must work unauthenticated; the token is a fallback only.
- **Probe:** one lean pass, 2026-11-29, unauthenticated, `Accept: application/vnd.github+json`, `User-Agent: day22-research-probe`. Pass 1: 46 HTTP requests (32 core + 12 search + 2 free `rate_limit` calls). Follow-up passes (replacement verification): 24 requests. Total probe: 70 requests, 50 core, 18 search. The "~40 requests" aim was exceeded only because 5 of 13 candidate repos failed coverage and replacements had to be verified — that is the coverage gate working, not waste.

### 1.1 Endpoints verified (all HTTP 200 unless noted)

| Endpoint | Purpose | Verified behaviour |
|---|---|---|
| `GET /repos/{owner}/{repo}` | Repo metadata | Returns `stargazers_count`, `forks_count`, `open_issues_count`, `pushed_at`, `created_at`, `license.spdx_id`, `language`, `archived`, `default_branch`. **Caveat:** `open_issues_count` counts open pull requests too (cpython: 9,386 vs 6,884 true open issues — §2.1). |
| `GET /repos/{owner}/{repo}/releases?per_page=100` | Releases, newest first | 100 per page; `tag_name`, `published_at`, `prerelease`, `draft` present. `Link: rel="next"` signals more pages. **Some major repos publish zero GitHub releases** (see §1.4 rejections). |
| `GET /repos/{owner}/{repo}/contributors?per_page=1&anon=true` | Contributor count | `Link` header `rel="last"` page number = total contributor count (incl. anonymous). Observed up to 9,087 (rust-lang/rust) — no cap hit. First item is the top contributor. |
| `GET /repos/{owner}/{repo}/contributors?per_page=100` | Top contributors | Same endpoint, first page = top 100 by contributions (descending). Gives `login` + `contributions` per contributor — the source for top-10 share. Not probed with per_page=100 (count method used per_page=1); shape is the standard contributors array, same as the probe's 1-item page. |
| `GET /search/issues?q=repo:{owner}/{repo}+type:issue` | Issue totals | Returns `total_count` (true total, not capped at the 1,000-result pagination cap) and `incomplete_results: false`. `type:issue` excludes pull requests. **State filter verified:** `+state:open` / `+state:closed` on python/cpython returned 6,884 / 72,363, summing exactly to the unfiltered total 79,247. |
| `GET /search/issues?q=repo:{owner}/{repo}+type:issue+created:>=2026-08-31` (and `closed:>=2026-08-31`) | 90-day window counts | Date-qualifier form **not** probe-executed (only the base + state forms were); syntax is the documented search qualifier form and the coder must use it — see §4. If it 422s, fall back to the unfiltered total + the issues-list sample. |
| `GET /repos/{owner}/{repo}/issues?state=all&per_page=100` | Recent issue activity + median time-to-close | Returns newest 100 issues/PRs mixed. **Must filter out items with a `pull_request` key** (cpython page 1: 74/100 were PRs; react page 1: 72/100). Closed items carry `closed_at`. Newest item created 2026-11-29 on both sampled repos — data is current. |
| `GET /rate_limit` | Quota check | Free — does not consume quota. |

### 1.2 Rate limits — observed, not assumed

- **Core:** 60 req/hr unauthenticated. Probe start: `limit 60, remaining 45, used 15` (used 15 = this probe's earlier failed run); mid-probe the window reset and the end check read `remaining 60, used 0`. A fresh hour gives the full 60.
- **Search:** separate bucket, **10 req/min unauthenticated** — confirmed in the `X-RateLimit-Limit: 10` response header and in `/rate_limit` (`search.limit 10`). After each search call the header read `remaining 9` within the minute window. Search calls do **not** consume the 60/hr core quota.
- **Rule for the coder:** pace search calls ≥ 7 s apart (10/min = 1 per 6 s; 7 s leaves margin). Pace core calls ~1 s apart. On HTTP 403 with `X-RateLimit-Remaining: 0`, stop and resume after the `X-RateLimit-Reset` epoch, picking up from the per-repo cache files — never hammer retries.
- **Token override:** `GITHUB_TOKEN` env var → core 5,000/hr, search 30/min. Optional, never required, never committed.

### 1.3 Known API limitations (recorded, to be stated in the README)

1. **No star-history endpoint exists.** Stars are a point-in-time count only (`stargazers_count`). Growth proxy defined in §2.3 (stars per year of repo age + stars/forks ratio). Do not attempt to page `/stargazers` for history — out of scope.
2. **`open_issues_count` includes open PRs.** True open-issue counts come only from the search API (`type:issue+state:open`).
3. **The issues list mixes PRs and issues.** Any metric from `/issues` must drop items with a `pull_request` key first.
4. **Search returns at most 1,000 results for pagination, but `total_count` is the true total.** The coder needs counts only, never pages beyond the first, for search.
5. **Median time-to-close is a recent-window estimate, not a lifetime figure.** It comes from the newest 100 issues (state=all), closed ones only, PRs excluded. Report it labelled "median days to close, most recent 100 issues".
6. **Release cadence uses stable releases only** (`prerelease=false`, `draft=false`). Latest tags observed include pre-releases (`v2.22.0-rc1` tensorflow, `v27.0.0-alpha.0.2.0` nodejs, `v16.5.0-rc.0` next.js) — counting those would inflate cadence.
7. **Contributor counts include bots** (first contributor observed: `pytorchmergebot`, `k8s-ci-robot`, `tensorflower-gardener`, `bors`). Do not strip them silently; note bot presence in the top-contributor table.

### 1.4 Rejected repos (coverage gate — tag presence ≠ coverage)

Five candidates failed per-repo coverage (repo metadata + ≥1 release + issue data + contributor data must ALL be present). All were rejected, none re-tried:

| Repo | Reason (observed 2026-11-29) |
|---|---|
| `python/cpython` | **0 GitHub releases** (`/releases` returned empty list). CPython ships releases via python.org, not GitHub Releases. Otherwise healthy (78,414★, 4,196 contributors, 79,247 issues). |
| `torvalds/linux` | **0 GitHub releases, 0 GitHub issues** (search `total_count: 0`; Linux uses mailing lists + kernel.org). Contributors endpoint returned **HTTP 403**. Rejected on three grounds. |
| `golang/go` | **0 GitHub releases** (Go ships via go.dev). Otherwise healthy (139,924★, 3,066 contributors, 74,898 issues). |
| `django/django` | **0 GitHub releases and 0 GitHub issues** (Django uses Trac for issues, djangoproject.com for releases). |
| `apache/spark` | **0 GitHub releases; only 135 GitHub issues** (Spark uses JIRA for issues, apache.org for releases). Issue activity is effectively absent. |

Lesson for the coder: do not re-add these five. Their absence is a finding in itself (several flagship projects do not use GitHub Releases/Issues) — one line in `insights_summary.md`, not a pipeline change.

### 1.5 Canonical-name rule (observed 422)

`GET /repos/facebook/react` follows the rename and returns `full_name: "react/react"` — but the **search API does not follow renames**: `q=repo:facebook/react+type:issue` returned **HTTP 422**. The canonical name `react/react` returned 200 with `total_count: 14,873`. **Rule: always use the canonical `full_name` from the repo-metadata response in every later call (releases, contributors, search).** Same applies to any future rename.

### 1.6 Observed anomaly (recorded, not corrected)

`microsoft/typescript` repo metadata returned `"language": "Go"` on two separate calls (probe + recheck, both HTTP 200, `full_name: "microsoft/TypeScript"`, 111,944★). That is what the API returns — plausibly the Go-based native port now being the largest language by bytes in the repo. **Display the API-returned language as-is and note it; do not override it with "TypeScript".**

## 2. Final repo list — 10 repos, all coverage-verified 2026-11-29

Probe date: Sunday 2026-11-29 (America/Los_Angeles). All values below are the observed probe values.

| # | Repo (canonical) | Language* | Stars | Forks | Open issues† | Releases (p.1) | Latest release | Contributors | Total issues‡ |
|---|---|---|---|---|---|---|---|---|---|
| 1 | microsoft/vscode | TypeScript | 195,836 | 45,727 | 21,958 | 100+ | 1.148.0 — 2026-11-25 | 3,333 | 260,079 |
| 2 | react/react | JavaScript | 252,930 | 51,901 | 1,646 | 100+ | v19.3.1 — 2026-10-14 | 2,028 | 14,873 |
| 3 | tensorflow/tensorflow | C++ | 201,825 | 77,298 | 3,435 | 100+ | v2.22.0-rc1 — 2026-11-17§ | 5,460 | 41,982 |
| 4 | pytorch/pytorch | Python | 105,732 | 30,629 | 18,729 | 71 | v2.15.0 — 2026-10-28 | 7,380 | 63,134 |
| 5 | kubernetes/kubernetes | Go | 129,351 | 45,017 | 3,252 | 100+ | v1.37.3 — 2026-11-25 | 6,037 | 50,091 |
| 6 | rust-lang/rust | Rust | 122,575 | 16,583 | 12,630 | 100+ | 1.100.1 — 2026-11-27 | 9,087 | 64,855 |
| 7 | nodejs/node | JavaScript | 124,025 | 37,932 | 1,268 | 100+ | v27.0.0-alpha.0.2.0 — 2026-11-26§ | 4,580 | 21,262 |
| 8 | microsoft/typescript | Go (API-returned, §1.6) | 111,944 | 14,519 | 5,326 | 100+ | vscode-typescript/v1.0.2 — 2026-11-06§ | 1,103 | 43,910 |
| 9 | pandas-dev/pandas | Python | 50,662 | 20,734 | 1,832 | 100+ | v3.1.1 — 2026-11-04 | 4,403 | 28,710 |
| 10 | vercel/next.js | JavaScript | 143,829 | 32,650 | 4,156 | 100+ | v16.5.0-rc.0 — 2026-11-28§ | 4,196 | 25,810 |

\* `language` = API-returned primary language. † `open_issues_count` from repo metadata — includes open PRs, do not use as the issue count (§1.3.2). ‡ Search `type:issue` `total_count` — true issue total (open + closed). § Latest tag is a pre-release (or, for TypeScript, a `vscode-typescript/` tag) — latest *stable* release and cadence must filter `prerelease=false, draft=false` (§1.3.6). For TypeScript, filter tags to the compiler-release pattern `^v\d` as well.

Coverage check per repo (all passed): repo metadata 200 + ≥1 release (71–100+ on page 1) + issue data (total_count > 0) + contributor data (Link-header count present). No repo in the final list is archived; all had a push within the last 3 days of the probe (`pushed_at` 2026-11-26 to 2026-11-29).

Diversity: languages TypeScript, JavaScript, C++, Python, Go, Rust; ecosystems editors, frontend frameworks, ML frameworks, infra/orchestration, runtimes, data tooling. No additional repos may be added without a fresh probe of the same four coverage checks.

## 3. Metric definitions (roadmap entry only — no ML model)

Reference date for all windows: **2026-11-29** (probe/fetch date). 90-day window start **2026-08-31**; 12-month window start **2025-11-29**. All ages in days, computed against the fetch date, recorded in the data.

### 3.1 Issue activity
- `open_issues` = search `q=repo:{r}+type:issue+state:open` → `total_count`.
- `closed_issues` = search `q=repo:{r}+type:issue+state:closed` → `total_count`.
- `total_issues` = `open_issues + closed_issues` (verified to equal the unfiltered `total_count` for cpython: 6,884 + 72,363 = 79,247).
- `issue_closure_rate` = `closed_issues / total_issues` (0–1, lifetime).
- `opened_last_90d` = search `q=repo:{r}+type:issue+created:>=2026-08-31` → `total_count`.
- `closed_last_90d` = search `q=repo:{r}+type:issue+closed:>=2026-08-31` → `total_count`.
- `median_days_to_close` = median of (`closed_at` − `created_at`) in days over closed, non-PR items in the newest 100 issues (`/issues?state=all&per_page=100`, drop items with a `pull_request` key). Label in every output: "median days to close, most recent 100 issues". If fewer than 5 closed non-PR items are in the sample, report the value with `n=<count>` and flag it as thin.

### 3.2 Releases
- `release_count_12mo` = stable releases (`prerelease=false`, `draft=false`; TypeScript also requires tag matching `^v\d`) with `published_at >= 2025-11-29`, counted from page 1 (100 newest — sufficient: 100 releases span ≥ ~20 months for the fastest releaser observed, vscode).
- `release_cadence_days` = 365 / `release_count_12mo` (mean days between releases over the last 12 months; undefined/0 if count is 0 — cannot happen for the final list, all have ≥1).
- `latest_stable_release` = newest stable release tag + `published_at`.
- `latest_release_age_days` = fetch date − latest stable `published_at`, in days.

### 3.3 Stars
- `stars` = `stargazers_count` (point-in-time only — no star history endpoint exists, §1.3.1).
- `forks` = `forks_count`.
- `stars_per_year` = `stars / repo_age_years`, where `repo_age_years` = (fetch date − `created_at`) / 365.25. This is the growth proxy.
- `stars_per_fork` = `stars / forks` (community breadth vs adoption signal; report, do not over-interpret).

### 3.4 Contributors
- `contributors_total` = `Link` header `rel="last"` page from `GET /contributors?per_page=1&anon=true`.
- `top_10_contributors` = first 10 rows of `GET /contributors?per_page=100` (`login`, `contributions`).
- `top_10_share` = sum of top-10 `contributions` / sum of all `contributions` on page 1 (top 100). Label as "share of top-100 contributions" — it is an approximation, not a whole-repo share, because only the first 100 contributors are fetched.

### 3.5 Maintenance momentum (composite score, no ML)
Score 0–100, weights fixed below. Each sub-score is 0–100.

```
momentum = 0.30 * push_recency + 0.25 * release_cadence + 0.25 * issue_responsiveness + 0.20 * contributor_breadth
```

- `push_recency` from `pushed_at` age in days: ≤1d → 100; ≤7d → 80; ≤30d → 60; ≤90d → 40; ≤180d → 20; >180d → 0.
- `release_cadence` from `release_count_12mo`: ≥12 → 100; ≥6 → 80; ≥4 → 60; ≥2 → 40; ≥1 → 20; 0 → 0.
- `issue_responsiveness` = 0.5 × `closure_ratio_90d` × 100 + 0.5 × `close_speed`, where `closure_ratio_90d` = `closed_last_90d / max(opened_last_90d, 1)` capped at 1, and `close_speed` from `median_days_to_close`: ≤7d → 100; ≤14d → 80; ≤30d → 60; ≤60d → 40; ≤90d → 20; >90d or no closed sample → 0.
- `contributor_breadth` = 0.5 × `min(contributors_total / 1000, 1)` × 100 + 0.5 × `(1 − top_10_share)` × 100.
- Report the composite **with all four sub-scores** in the processed CSV — never the composite alone. Round to 1 decimal.

## 4. Fetch budget for the coder (fits unauthenticated)

Per repo, one fetch pass:
| Call | Count/repo | Bucket |
|---|---|---|
| `GET /repos/{r}` | 1 | core |
| `GET /repos/{r}/releases?per_page=100` | 1 | core |
| `GET /repos/{r}/contributors?per_page=1&anon=true` | 1 | core |
| `GET /repos/{r}/contributors?per_page=100` | 1 | core |
| `GET /repos/{r}/issues?state=all&per_page=100` | 1 | core |
| Search: total + open + closed + created≥90d + closed≥90d | 5 | search |
| **Total** | **5 core + 5 search** | |

- **Core: 50 / 60 per hour — fits unauthenticated, with 10 spare.** No page-2 fetches: page 1 (100 items) is sufficient for every metric defined in §3. If any call 403s on quota, stop, wait for `X-RateLimit-Reset`, resume from cache — do not retry in a loop.
- **Search: 50 calls at 10/min unauthenticated → ~6 minutes with ≥7 s pacing** (or ~2 min at 30/min with `GITHUB_TOKEN`). Search is a separate bucket; it does not touch the 60/hr core quota.
- **Pagination strategy:** none beyond page 1 for any endpoint. The only multi-page signal is the releases `Link: rel="next"` (repos with 100+ releases) — page 2 is **not** fetched; 12-month cadence is computed from page 1 only, and the brief states that limit.
- **Cache / offline fallback:** fetch once, write one raw JSON per repo per endpoint to `data/raw/<repo-slug>_<endpoint>.json` (small files, committed per the portfolio data rule: <1 MB each, <5 MB per day folder). Pipeline supports `--offline` / `--use-cache` to rebuild processed data from committed raw files with no network. `data_source.json` records fetch date, endpoint list, and `synthetic: false`.
- **Synthetic fallback (only if the API is unreachable at build time):** labelled-synthetic data in `data/raw/*_synthetic.json`, seed 42, same schema as the real raw files, `data_source.json` records `synthetic: true` + `seed: 42`, and the README + dashboard carry a visible "synthetic fallback data" label. Synthetic values must be plausible (stars 10k–250k, contributors 500–9,000, releases 5–100/yr) and must never overwrite real raw files. The probe proved the API reachable, so this is a contingency only.

## 5. Data terms / attribution

- GitHub REST API: https://docs.github.com/en/rest — public repo metadata is public data; no key required at this volume. Rate limits: core 60 req/hr unauthenticated (5,000/hr with token); search 10 req/min unauthenticated (30/min with token). Quotas confirmed live 2026-11-29 (§1.2).
- Attribution line (README + `data/README.md` + dashboard footer): "Data: GitHub REST API (https://api.github.com), fetched 2026-11-29. Repository data © the respective project owners; GitHub and the GitHub logo are trademarks of GitHub, Inc."
- No personal data is fetched (no user emails, no private repos). Contributor logins are public GitHub usernames.

## 6. Verification status

- [x] Endpoints confirmed against live API 2026-11-29 (probe output: 70 requests, all statuses recorded; only expected non-200s were the 403 on torvalds/linux contributors and the 422 on the non-canonical facebook/react search — both explained in §1.4/§1.5).
- [x] Rate limits confirmed from live headers + `/rate_limit` (core 60/hr, search 10/min, separate buckets).
- [x] Per-repo coverage verified for all 10 final repos (metadata + ≥1 release + issue data + contributor data); 5 candidates rejected with reasons (§1.4).
- [x] Search state filter verified arithmetically (6,884 + 72,363 = 79,247 for cpython).
- [ ] Date-qualifier search form (`created:>=` / `closed:>=`) **not** probe-executed — coder to verify on first use; fallback in §1.1 if it fails.
- [ ] `contributors?per_page=100` top-100 shape **not** probe-executed (per_page=1 form was); shape is the standard contributors array and the risk is low.
