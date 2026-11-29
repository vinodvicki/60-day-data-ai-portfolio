# Day 22 — GitHub Open-Source Trends Analyzer: Build Plan

**Status:** FROZEN — planner, 2026-11-29. Source of truth for the build.
**Source:** roadmap entry (Technology & Software, Phase 2, Days 16–30) +
`research_brief.md`. No extra web searches. Describe only what the
roadmap lists: assess issue activity, releases, stars, contributors, and
maintenance momentum across projects; deliverable is a developer
ecosystem trends dashboard. No ML model — the maintenance-momentum score
is a fixed-weight formula (brief §3.5), not a trained model.

## 1. Problem

Ten flagship open-source projects all look "popular" by stars alone, but
stars are a point-in-time count with no history endpoint — they say
nothing about whether a project is actively maintained right now. A
maintainer, contributor, or adopter choosing where to invest time needs
issue responsiveness, release cadence, contributor breadth, and recent
push activity read together, from the GitHub API itself. The questions
this day answers:

1. Which of the 10 projects are the most actively maintained right now,
   and where is developer-ecosystem momentum concentrating?
2. How responsive is each project to its issues — closure rate, 90-day
   activity, and median days to close?
3. How do stars, forks, and contributor breadth relate — is popularity
   matched by a broad contributor base, or concentrated in a few hands?

## 2. Audience / decision-maker

A developer, open-source contributor, or engineering lead deciding which
ecosystems to adopt, contribute to, or build on — and any reader who
wants a plain, sourced picture of how the biggest open-source projects
are actually maintained. This is an educational analytics prototype, not
a recommendation to use or avoid any project.

## 3. Data

- Source: GitHub REST API, `https://api.github.com`, no key required
  (brief §1). Optional `GITHUB_TOKEN` env var (personal access token,
  never committed, never written to any file) raises core 60 → 5,000
  req/hr and search 10 → 30 req/min. The fetch must work
  unauthenticated; the token is a fallback only.
- 10 repos, canonical names only (brief §2 — `react/react`, not
  `facebook/react`; the search API returns HTTP 422 on non-canonical
  names): microsoft/vscode, react/react, tensorflow/tensorflow,
  pytorch/pytorch, kubernetes/kubernetes, rust-lang/rust, nodejs/node,
  microsoft/typescript, pandas-dev/pandas, vercel/next.js. All
  coverage-verified 2026-11-29 (metadata + ≥1 release + issue data +
  contributor data). Do NOT re-add the 5 rejected repos (brief §1.4:
  python/cpython, torvalds/linux, golang/go, django/django,
  apache/spark — they publish zero GitHub releases and/or zero GitHub
  issues); their absence is one line in `outputs/insights_summary.md`,
  not a pipeline change.
- Reference date for all windows: **2026-11-29** (fetch date). 90-day
  window start **2026-08-31**; 12-month window start **2025-11-29**.
- Fetch budget (brief §4): 5 core + 5 search calls per repo → 50/60
  core per hour (10 spare), 50 search calls at 10/min unauthenticated
  with ≥7 s pacing (~6 min; ~2 min at 30/min with a token). Core calls
  ~1 s apart. Page 1 only for every endpoint — no page-2 fetches. On
  HTTP 403 with `X-RateLimit-Remaining: 0`, stop and resume after the
  `X-RateLimit-Reset` epoch, picking up from the per-repo cache files —
  never hammer retries. `GET /rate_limit` is free and does not consume
  quota.
- Endpoints (brief §1.1): `GET /repos/{r}` (metadata);
  `GET /repos/{r}/releases?per_page=100` (stable releases only);
  `GET /repos/{r}/contributors?per_page=1&anon=true` (count from the
  `Link` header `rel="last"` page); `GET /repos/{r}/contributors?per_page=100`
  (top-100 contributors); `GET /repos/{r}/issues?state=all&per_page=100`
  (drop items with a `pull_request` key before any metric);
  `GET /search/issues` × 5 per repo (total, `state:open`, `state:closed`,
  `created:>=2026-08-31`, `closed:>=2026-08-31`). **Always use the
  canonical `full_name` from the repo-metadata response in every later
  call** (brief §1.5).
- Unverified items carried from the brief (§6, low risk — coder verifies
  on first use): (a) the search date-qualifier form
  (`created:>=` / `closed:>=`) was not probe-executed — if it 422s,
  fall back to the unfiltered total + the issues-list sample;
  (b) `contributors?per_page=100` shape was not probe-executed
  (per_page=1 form was) — standard contributors array, low risk.
- Metric definitions: copied verbatim into §5.1 below from brief §3
  (issue activity, releases, stars, contributors, maintenance-momentum
  composite 0–100 with fixed weights 0.30 / 0.25 / 0.25 / 0.20).
- Raw files: one raw JSON per repo per endpoint under `data/raw/`
  (6 files × 10 repos = 60 files, named
  `<repo-slug>_<endpoint>.json`, e.g. `react_react_repo.json`,
  `react_react_releases.json`, `react_react_contributors_count.json`,
  `react_react_contributors_top100.json`, `react_react_issues.json`,
  `react_react_search.json`). Raw files are the provenance record and
  ARE committed: each under 1 MB, day total under 5 MB (expected
  ~2–4 MB; the coder checks and records actual sizes in
  `data/README.md`). **`.gitignore` must NOT exclude `data/`** — only
  `data/raw/*_synthetic.json` is git-ignored (already in the scaffold
  `.gitignore`). If the day total ever exceeds 5 MB, the per-repo
  issues lists are git-ignored instead and regenerated by the pipeline;
  the decision is recorded in `data/README.md` either way.
- Pipeline supports `--live | --offline | --use-cache`: live fetches
  once and writes the raw cache; offline rebuilds processed data from
  the committed raw files with no network and must NOT clobber an
  existing `data_source.json` (Days 2/6 lesson).
- Synthetic fallback (brief §4, seed 42) only to clearly-marked
  `data/raw/*_synthetic.json` files, never overwriting real raws;
  `data_source.json` records `synthetic: true` + `seed: 42`, and the
  README + dashboard carry a visible "synthetic fallback data" label.
  Synthetic values must be plausible (stars 10k–250k, contributors
  500–9,000, releases 5–100/yr). The probe proved the API reachable, so
  this is a contingency only.
- Known API limitations, stated in the README (brief §1.3): no
  star-history endpoint (stars are point-in-time; growth proxy is
  stars/year); `open_issues_count` includes open PRs (true counts come
  only from search); the issues list mixes PRs and issues (drop
  `pull_request` items); search `total_count` is the true total despite
  the 1,000-result pagination cap; median time-to-close is a
  recent-window estimate (newest 100 issues), labelled as such;
  release cadence counts stable releases only (`prerelease=false`,
  `draft=false`); contributor counts include bots (note bot presence in
  the top-contributor table, do not strip silently).
- Anomalies, displayed as returned, never overridden: the API returns
  `"language": "Go"` for microsoft/typescript (verified twice) — display
  it as-is and note it. For microsoft/typescript, stable releases must
  also match the compiler-release tag pattern `^v\d` (brief §2, §3.2).
- Attribution everywhere: "Data: GitHub REST API (https://api.github.com),
  fetched 2026-11-29. Repository data © the respective project owners;
  GitHub and the GitHub logo are trademarks of GitHub, Inc."

### 3.1 Metric definitions (copied from brief §3 — the coder implements these exactly)

Reference date **2026-11-29**; 90-day window from **2026-08-31**;
12-month window from **2025-11-29**. All ages in days, computed against
the fetch date.

**Issue activity (§3.1)**
- `open_issues` = search `q=repo:{r}+type:issue+state:open` → `total_count`.
- `closed_issues` = search `q=repo:{r}+type:issue+state:closed` → `total_count`.
- `total_issues` = `open_issues + closed_issues` (verified to equal the
  unfiltered `total_count` for cpython: 6,884 + 72,363 = 79,247).
- `issue_closure_rate` = `closed_issues / total_issues` (0–1, lifetime).
- `opened_last_90d` = search `q=repo:{r}+type:issue+created:>=2026-08-31` → `total_count`.
- `closed_last_90d` = search `q=repo:{r}+type:issue+closed:>=2026-08-31` → `total_count`.
- `median_days_to_close` = median of (`closed_at` − `created_at`) in
  days over closed, non-PR items in the newest 100 issues
  (`/issues?state=all&per_page=100`, drop items with a `pull_request`
  key). Label in every output: "median days to close, most recent 100
  issues". If fewer than 5 closed non-PR items are in the sample, report
  the value with `n=<count>` and flag it as thin.

**Releases (§3.2)**
- `release_count_12mo` = stable releases (`prerelease=false`,
  `draft=false`; microsoft/typescript also requires tag matching `^v\d`)
  with `published_at >= 2025-11-29`, counted from page 1 (100 newest —
  sufficient: 100 releases span ≥ ~20 months for the fastest releaser
  observed, vscode).
- `release_cadence_days` = 365 / `release_count_12mo` (mean days between
  releases over the last 12 months; undefined/0 if count is 0 — cannot
  happen for the final list, all have ≥1).
- `latest_stable_release` = newest stable release tag + `published_at`.
- `latest_release_age_days` = fetch date − latest stable `published_at`,
  in days.

**Stars (§3.3)**
- `stars` = `stargazers_count` (point-in-time only — no star history
  endpoint exists).
- `forks` = `forks_count`.
- `stars_per_year` = `stars / repo_age_years`, where `repo_age_years` =
  (fetch date − `created_at`) / 365.25. This is the growth proxy.
- `stars_per_fork` = `stars / forks` (community breadth vs adoption
  signal; report, do not over-interpret).

**Contributors (§3.4)**
- `contributors_total` = `Link` header `rel="last"` page from
  `GET /contributors?per_page=1&anon=true`.
- `top_10_contributors` = first 10 rows of
  `GET /contributors?per_page=100` (`login`, `contributions`).
- `top_10_share` = sum of top-10 `contributions` / sum of all
  `contributions` on page 1 (top 100). Label as "share of top-100
  contributions" — an approximation, not a whole-repo share, because
  only the first 100 contributors are fetched.

**Maintenance momentum (§3.5) — composite score, no ML**
Score 0–100, weights fixed. Each sub-score is 0–100.

```
momentum = 0.30 * push_recency + 0.25 * release_cadence
         + 0.25 * issue_responsiveness + 0.20 * contributor_breadth
```

- `push_recency` from `pushed_at` age in days: ≤1d → 100; ≤7d → 80;
  ≤30d → 60; ≤90d → 40; ≤180d → 20; >180d → 0.
- `release_cadence` from `release_count_12mo`: ≥12 → 100; ≥6 → 80;
  ≥4 → 60; ≥2 → 40; ≥1 → 20; 0 → 0.
- `issue_responsiveness` = 0.5 × `closure_ratio_90d` × 100 + 0.5 ×
  `close_speed`, where `closure_ratio_90d` =
  `closed_last_90d / max(opened_last_90d, 1)` capped at 1, and
  `close_speed` from `median_days_to_close`: ≤7d → 100; ≤14d → 80;
  ≤30d → 60; ≤60d → 40; ≤90d → 20; >90d or no closed sample → 0.
- `contributor_breadth` = 0.5 × `min(contributors_total / 1000, 1)` × 100
  + 0.5 × `(1 − top_10_share)` × 100.
- Report the composite **with all four sub-scores** in the processed CSV
  — never the composite alone. Round to 1 decimal.

## 4. File tree (exact)

```
day-22-github-open-source-trends-analyzer/
├── README.md  requirements.txt  .gitignore  LICENSE  pyproject.toml
├── .pre-commit-config.yaml
├── research_brief.md  plan.md
├── checkpoint-stage1-researcher.md  checkpoint-stage2-planner.md
├── checkpoint-stage3-coder.md  checkpoint-stage4-tester.md
├── checkpoint-stage5-optimizer.md  checkpoint-stage6-publisher.md
├── coder_handoff.md  test_report.md  optimizer_handoff.md
├── publisher_handoff.md
├── data/
│   ├── README.md
│   ├── raw/
│   │   ├── <repo-slug>_repo.json  (×10)
│   │   ├── <repo-slug>_releases.json  (×10)
│   │   ├── <repo-slug>_contributors_count.json  (×10)
│   │   ├── <repo-slug>_contributors_top100.json  (×10)
│   │   ├── <repo-slug>_issues.json  (×10)
│   │   ├── <repo-slug>_search.json  (×10)
│   │   └── (only if API unreachable: <repo-slug>_synthetic.json,
│   │        git-ignored, seed 42, clearly labelled)
│   └── processed/
│       ├── data_source.json
│       ├── repo_summary.csv
│       ├── issue_activity.csv
│       ├── releases.csv
│       ├── momentum.csv
│       ├── summary_stats.csv
│       └── github_trends.sqlite
├── notebooks/analysis.ipynb
├── src/
│   ├── __init__.py
│   ├── data_pipeline.py
│   ├── analysis.py
│   ├── make_charts.py
│   └── app.py
├── outputs/
│   ├── insights_summary.md
│   └── charts/
│       ├── 01_stars_and_growth.png
│       ├── 02_issue_activity.png
│       ├── 03_release_cadence.png
│       └── 04_maintenance_momentum.png
├── screenshots/dashboard.png
└── tests/
    ├── conftest.py
    ├── test_pipeline.py
    ├── test_analysis.py
    ├── test_make_charts.py
    └── test_smoke.py
```

**FROZEN processed-file list (Day 19 lesson):** the 7 files above are the
complete processed set. No file is added after the first pipeline run —
if a chart or the app needs a number, it reads one of these 7. The
pipeline writes exactly these 7 (+ `data_source.json` is one of the 7)
and nothing else. `github_trends.sqlite` counts as one of the 7.

## 5. Per-file responsibilities

- `src/data_pipeline.py` — live fetch (10 repos × 5 core + 5 search
  calls, paced per §3; canonical `full_name` from the metadata response
  used in every later call; 403-quota stop-and-resume from cache);
  write the 60 per-repo raw JSONs; compute every metric in §3.1 from the
  raw cache; write the 7 frozen processed files + `data_source.json`
  (fetch date, endpoint list, `synthetic: false` — or `synthetic: true`
  + `seed: 42` when the synthetic fallback is used); build the SQLite
  DB (tables `repos`, `issue_activity`, `releases`, `momentum`) from the
  same processed data. CLI: `--live | --offline | --use-cache`. No
  network in `--offline`. Offline run must not rewrite
  `data_source.json` when a live record exists (Days 2/6 lesson).
  Synthetic fallback writes `data/raw/*_synthetic.json` only, never
  overwriting real raws.
- `src/analysis.py` — pure functions reused by pipeline/tests:
  `issue_closure_rate`, `median_days_to_close` (PR-filtered),
  `release_cadence_days`, `stars_per_year`, `stars_per_fork`,
  `top_10_share`, `push_recency_score`, `release_cadence_score`,
  `issue_responsiveness_score`, `contributor_breadth_score`,
  `momentum_score` (+ the four sub-scores, each returning its band).
  No I/O. Every metric returns `None` (not 0) on a missing input.
- `src/make_charts.py` — draws the 4 charts from processed CSVs only,
  to scale, legible, 1280 px wide.
- `src/app.py` — Streamlit developer ecosystem trends dashboard: reads
  processed CSVs + charts only; KPI row (top momentum score, total
  stars across the 10 repos, median days to close, releases in the last
  12 months) for the selected repo; repo selector; momentum ranking
  table with all four sub-scores; issue-activity and release tables;
  top-10 contributor table per repo (with bot note); the API
  limitations from §3 on the page; footer attribution; visible
  "synthetic fallback data" label if `data_source.json` says so.
- `notebooks/analysis.ipynb` — reads processed CSVs + the SQLite DB
  only; reproduces the headline numbers and the 4 charts inline; runs
  ≥3 SQL example queries; `_find_root()` from the notebook file
  location (Day 1 lesson).
- `tests/conftest.py` — sys.path bootstrap (Day 17 fix: adds the day
  folder to `sys.path` so `src.*` imports resolve) + a small seeded
  synthetic fixture (test-only, clearly labelled; never written to
  `data/`).
- `tests/test_pipeline.py` — raw-file shape/constants, processed-file
  existence/shape, offline reproducibility, SQLite tables/row counts,
  momentum sub-scores present alongside the composite.
- `tests/test_analysis.py` — metric formulas vs. hand-computed values
  (closure rate, median days to close with PR items excluded,
  cadence, stars/year, top-10 share, each momentum sub-score band edge
  + the 0.30/0.25/0.25/0.20 weighting), edge cases (missing inputs →
  None, zero releases → cadence 0).
- `tests/test_make_charts.py` — charts render from the processed CSVs
  (files exist, non-empty, PNG headers valid).
- `tests/test_smoke.py` — README embeds the 4 charts + dashboard
  preview, all referenced files exist, no secrets in tree.
- `requirements.txt` — pinned to the venv-verified versions (pandas,
  numpy, matplotlib, streamlit, requests, pytest, pytest-cov, jupyter,
  nbformat — same pins as the scaffold unless the venv proves
  otherwise). No scikit-learn — this day is descriptive + a formula
  score, no trained model.

## 6. Charts (4, all embedded in the day README Visuals section at build time)

1. `01_stars_and_growth.png` — stars (bars) vs stars/year growth proxy
   (dots/line) per repo, repos ranked by stars; note that stars are a
   point-in-time count with no history endpoint.
2. `02_issue_activity.png` — two panels: issues opened vs closed in the
   last 90 days (grouped bars per repo) and median days to close
   (bars, labelled "median days to close, most recent 100 issues").
3. `03_release_cadence.png` — releases in the last 12 months (bars) with
   mean days between releases annotated; latest stable release age
   shown per repo.
4. `04_maintenance_momentum.png` — maintenance-momentum composite
   0–100 ranked bars, stacked or annotated by the four sub-scores
   (push recency, release cadence, issue responsiveness, contributor
   breadth) so the composite is never shown alone.

## 7. Trends brief (outputs/insights_summary.md + README findings)

One short brief per repo (latest fetch): stars, stars/year, issue
closure rate, median days to close, releases in the last 12 months,
momentum score with its four sub-scores, and the single most notable
signal — plus 3 cross-repo findings (where momentum is concentrating,
which ecosystems are broadest vs most concentrated, the
releases-vs-issues pattern) and 1 actionable recommendation (e.g. what
to watch in the next quarter: a repo whose cadence or responsiveness is
slipping). Every number traceable to `repo_summary.csv` /
`issue_activity.csv` / `releases.csv` / `momentum.csv`. One line notes
the 5 rejected repos and why they are absent (brief §1.4).

## 8. Success criteria checklist (from the roadmap — all must pass)

- [ ] Problem statement + audience written (README)
- [ ] Data provenance documented (data/README.md, incl. the 10-repo
      list, fetch budget, and the raw-size decision)
- [ ] 2+ labelled charts produced (4 produced)
- [ ] 3 findings + 1 actionable recommendation
      (outputs/insights_summary.md)
- [ ] README with setup instructions, sample outputs, limitations
- [ ] No credentials in the repo; no huge files committed (raw JSONs
      under 1 MB each, day total under 5 MB, per plan §3)
- [ ] One metric manually validated and recorded (tester hand-checks
      one number from the processed CSVs, e.g. a momentum sub-score
      recomputation or a repo's stars vs the live API)
- [ ] Pipeline runs end-to-end from a clean checkout (`--live`
      re-downloads; `--offline` replays from cache)
- [ ] Notebook runs top-to-bottom without errors (reads processed CSVs
      + SQLite only)
- [ ] SQL database built and queried (≥3 example queries in the
      notebook)
- [ ] Maintenance-momentum composite labelled a fixed-weight formula
      score (not a prediction, not ML) on every surface, always shown
      with its four sub-scores

## 9. Risks & mitigations

- Unauthenticated core quota is 60/hr and the fetch needs 50 → 10
  spare, but any re-run in the same hour 403s → fetch once, cache
  per-repo, resume from cache; never retry in a loop.
- Search is 10/min → 50 search calls take ~6 min with ≥7 s pacing;
  do not shorten the pacing to save time.
- Search date qualifiers (`created:>=` / `closed:>=`) were not
  probe-executed → coder verifies on first use; fallback is the
  unfiltered total + issues-list sample (brief §1.1).
- `open_issues_count` includes open PRs and the issues list mixes PRs
  → every issue metric filters via search `type:issue` or drops
  `pull_request` items; a metric built from the raw metadata count is a
  defect.
- Several flagship projects publish zero GitHub releases / zero GitHub
  issues → the 5 rejected repos stay rejected; do not re-add them.
- `microsoft/typescript` API returns `"language": "Go"` and its latest
  tags include `vscode-typescript/` tags → display the language as
  returned, and filter its releases to stable `^v\d` tags only.
- Live fetch may be killed by a service restart (Day 20 lesson) →
  complete from the verbatim downloads via `--offline` and document it.
- Validate counts `data/` on disk → the 60 raw JSONs are committed, so
  the validator's data-size check reads them directly; note any false
  FAIL, do not weaken the scanner.

## 10. Build order

researcher (done) → planner (this file) → coder (venv, pipeline,
analysis, charts, app, notebook, tests, gates) → tester (independent
re-verification + smoke + hand-validation) → optimizer (gaps only,
re-run gates) → publisher (stage PNGs first, then text push — STAGING
ONLY in this run, no GitHub writes).

## 11. Quality gates the coder must pass (before handoff)

- `black --check` + `ruff check` clean (from inside the day folder).
- `mypy src tests` clean — run from inside the day folder,
  strict-by-default (`disallow_untyped_defs = true` in
  `pyproject.toml`); do NOT run mypy from inside `src/` and do NOT set
  `mypy_path = "src"` (AGENTS.md mypy rule).
- `pytest --cov=src` passes with coverage at/above the threshold of
  **30** (CHANGELOG.md "Coverage" section: lowest published day, Day 08,
  measures 34.94%, rounded down to the nearest 5 → 30; a floor, not a
  target). Invoke as `--cov=src --cov-fail-under=30`.
- Notebook runs top-to-bottom with `nbconvert` exit 0.
- Streamlit smoke: fresh port **8502+** (never 8501), HTTP 200 on `/`
  and on `/_stcore/health`, real screenshot to
  `screenshots/dashboard.png`, server killed + port verified free.
- Orchestrator `validate` **11/11** from inside the day folder.
- `tests/conftest.py` adds the day folder to `sys.path` (Day 17 fix).
- Chart images must be EMBEDDED in the README Visuals section at build
  time (not linked to an external host).

## 12. Brief-vs-plan differences (plan wins)

1. **SQLite DB added.** The brief defines CSVs + `data_source.json`
   only; the plan adds `github_trends.sqlite` (tables `repos`,
   `issue_activity`, `releases`, `momentum`) and ≥3 SQL example queries
   in the notebook, following the Day 21 template and the portfolio
   convention (§8 checklist item). Storage format only — no new
   analysis or metric.
2. **Raw-file naming fixed.** The brief says "one raw JSON per repo per
   endpoint"; the plan fixes the exact 6 filenames per repo (60 files)
   in §4, with the 5 search calls consolidated into one
   `<repo-slug>_search.json` per repo.
3. **Data-size conditional.** The brief states the <1 MB / <5 MB rule;
   the plan adds the explicit fallback (git-ignore the per-repo issues
   lists and regenerate them) if the day total exceeds 5 MB, recorded
   in `data/README.md` either way.
4. **No other differences.** Repo list, metric formulas, momentum
   weights, fetch budget, pacing, synthetic-fallback rules, and
   attribution are copied unchanged from the brief.
