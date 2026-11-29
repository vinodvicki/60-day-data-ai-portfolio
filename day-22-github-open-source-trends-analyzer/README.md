# Day 22 — GitHub Open-Source Trends Analyzer

> **60-Day Data Analytics + AI Portfolio, Day 22.**
> Which major open-source projects are the healthiest and most actively
> maintained right now — and where is developer-ecosystem momentum
> concentrating?

## Problem

Ten flagship open-source projects all look "popular" by stars alone,
but stars are a point-in-time count with no history endpoint — they say
nothing about whether a project is actively maintained right now. A
maintainer, contributor, or adopter choosing where to invest time needs
issue responsiveness, release cadence, contributor breadth, and recent
push activity read together, from the GitHub API itself. The business
question: which of the 10 projects are the most actively maintained
right now, how responsive is each to its issues, and is popularity
matched by a broad contributor base or concentrated in a few hands?

## Dataset

- **Source:** GitHub REST API (`https://api.github.com`), fetched
  **2026-11-29**, unauthenticated (no key; optional `GITHUB_TOKEN` env
  var raises the quotas). Endpoints: repo metadata, releases
  (`per_page=100`), contributors count (from the `Link` header
  `rel="last"` page) and top 100, issues list (`state=all`,
  `per_page=100`), and 5 search-issue totals per repo (total, open,
  closed, created ≥ 2026-08-31, closed ≥ 2026-08-31). **100 calls in
  total (50 core + 50 search), all HTTP 200** in one ~6-minute pass.
- **Repos (10, canonical names):** microsoft/vscode, react/react,
  tensorflow/tensorflow, pytorch/pytorch, kubernetes/kubernetes,
  rust-lang/rust, nodejs/node, microsoft/typescript, pandas-dev/pandas,
  vercel/next.js. Reference date 2026-11-29; 90-day window from
  2026-08-31; 12-month window from 2025-11-29.
- **Windows and row counts:** 10 rows in each processed table
  (`repo_summary.csv`, `issue_activity.csv`, `releases.csv`,
  `momentum.csv`); 60 raw JSONs under `data/raw/`; SQLite DB
  `github_trends.sqlite` with 4 tables × 10 rows. Total stars across
  the 10 repos: **1,438,725**. Total stable releases in the last 12
  months: **258**.
- **Licence / attribution:** "Data: GitHub REST API
  (https://api.github.com), fetched 2026-11-29. Repository data © the
  respective project owners; GitHub and the GitHub logo are trademarks
  of GitHub, Inc." Full provenance, including the raw-file trimming
  decision, is in [data/README.md](data/README.md).

## Tools

Python 3.12.3; pandas 3.1.1, numpy 2.5.4, matplotlib 3.11.2,
streamlit 1.66.1, requests 2.34.2, pytest 9.2.0, pytest-cov 7.1.0,
jupyter 1.1.1, nbformat 5.11.1 (see
[requirements.txt](requirements.txt)). No scikit-learn — this day is
descriptive plus a fixed-weight formula score, no trained model.

## Method

1. **Fetch** (`src/data_pipeline.py --live`): 5 core + 5 search calls
   per repo, paced (core ~1 s, search ≥ 7 s), page 1 only, canonical
   `full_name` from the metadata response used in every later call.
   Raw JSONs are cached per repo under `data/raw/`; `--offline` /
   `--use-cache` rebuilds the processed data from the cache with no
   network and never rewrites an existing `data_source.json`.
2. **Metrics** (`src/analysis.py`, pure functions): lifetime issue
   closure rate, 90-day opened/closed counts, median days to close
   from the newest 100 issues with pull requests dropped first,
   stable-release count and cadence over 12 months, stars per year of
   repo age (the growth proxy — no star-history endpoint exists),
   top-10 share of top-100 contributions, and the maintenance-momentum
   composite: `0.30 × push recency + 0.25 × release cadence + 0.25 ×
   issue responsiveness + 0.20 × contributor breadth`, each sub-score
   0–100, composite rounded to 1 decimal and **always shown with all
   four sub-scores**. The composite is a fixed-weight formula — **not
   a prediction, not a machine-learning model**.
3. **Charts** (`src/make_charts.py`): 4 charts from the processed CSVs
   only, 1280 px wide. **Dashboard** (`src/app.py`): Streamlit app
   reading the processed CSVs + charts only.
4. **Notebook** (`notebooks/analysis.ipynb`): reproduces the headline
   numbers, runs 3 SQL queries against the SQLite DB, shows the 4
   charts. Root resolved from the notebook file's own location.

## Key insights

- **Momentum leaders:** rust-lang/rust **95.3**, nodejs/node **95.1**,
  vercel/next.js **94.4** — all pushed within the last day, all with
  12+ stable releases in the last 12 months.
- **Stars ≠ maintenance:** react/react has the most stars (**252,931**)
  but ranks 9th on momentum (**73.0**); tensorflow/tensorflow is 2nd
  on stars (**201,827**) and last on momentum (**61.2**) with just 1
  stable release in 12 months (v2.21.0, 268 days ago).
- **Release extremes:** vscode shipped **70** stable releases in 12
  months (one every ~5 days) and opened 8,214 issues in 90 days;
  nodejs shipped 63.
- **Contributor breadth:** pytorch is the broadest (top-10 share
  35.6% of top-100 contributions); rust has the largest base (9,087
  contributors). Bot accounts top several contributor tables
  (`tensorflower-gardener`, `k8s-ci-robot`, `bors`,
  `pytorchmergebot`) — shown as returned, not stripped.
- **Median time-to-close is thin-sampled:** the newest 100 issues are
  mostly pull requests, so only 0–8 closed non-PR issues per repo feed
  the median; react and tensorflow have none (n=0).
- Full briefs per repo, 3 findings and 1 recommendation:
  [outputs/insights_summary.md](outputs/insights_summary.md).

## Visuals

![Stars and growth](outputs/charts/01_stars_and_growth.png)

*Stars (bars) vs stars-per-year growth proxy (dots/line), ranked by
stars. Stars are a point-in-time count with no history endpoint.*

![Issue activity](outputs/charts/02_issue_activity.png)

*Issues opened vs closed in the last 90 days (left) and median days to
close, most recent 100 issues (right).*

![Release cadence](outputs/charts/03_release_cadence.png)

*Stable releases in the last 12 months, with mean days between
releases and latest-stable-release age annotated.*

![Maintenance momentum](outputs/charts/04_maintenance_momentum.png)

*Maintenance-momentum composite 0–100, ranked, annotated by the four
sub-scores — the composite is never shown alone.*

![Dashboard](screenshots/dashboard.png)

*Streamlit dashboard (live capture).*

## How to run

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python -m src.data_pipeline --live      # fetch once (50 core + 50 search calls)
python -m src.data_pipeline --offline   # rebuild processed data from the raw cache
python -m src.make_charts               # redraw the 4 charts
pytest tests/ -q                         # tests (coverage: pytest --cov=src --cov-fail-under=30)
streamlit run src/app.py                # dashboard (use a fresh port, e.g. --server.port 8502)
```

## Limitations

- **No star-history endpoint exists.** Stars are a point-in-time
  count; growth is proxied by stars per year of repo age.
- **`open_issues_count` in repo metadata includes open pull
  requests.** True open/closed counts come only from the search API
  (`type:issue`).
- **The issues list mixes PRs and issues.** Items with a
  `pull_request` key are dropped before any metric.
- **Median time-to-close is a recent-window estimate** from the newest
  100 issues, labelled as such — sample sizes are 0–8 closed non-PR
  issues per repo.
- **Release cadence counts stable releases only**
  (`prerelease=false`, `draft=false`). Node's latest "stable" release
  is the tag `v27.0.0-alpha.0.2.0` because GitHub marks it
  `prerelease: false`.
- **Contributor counts include bots** — noted, not stripped.
- **microsoft/typescript's API-returned language is "Go"** — displayed
  as-is, not overridden.
- **Five flagship projects are absent by design:** python/cpython,
  torvalds/linux, golang/go, django/django and apache/spark publish
  zero GitHub releases and/or zero GitHub issues, so they fail the
  coverage gate.
- The maintenance-momentum score is a fixed-weight formula, not a
  prediction and not a machine-learning model. This is an educational
  analytics prototype, not a recommendation to use or avoid any
  project.

## License

MIT — see [LICENSE](LICENSE). Copyright (c) 2026 Victor.
