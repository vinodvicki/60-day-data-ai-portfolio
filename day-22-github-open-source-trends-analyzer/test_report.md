# Test report — Day 22 GitHub Open-Source Trends Analyzer

**Tester (stage 4), 2026-11-29. Verdict: PASS — all gates verified independently. Defects: NONE.**

Every coder claim was re-run in the coder's venv (`.venv/`, present — no
deps installed from scratch). Nothing was edited to make a test pass.

## 1. py_compile

- `python -m py_compile src/*.py tests/*.py` — **OK**, exit 0.

## 2. pytest + coverage

- From inside the day folder: `pytest --cov=src --cov-fail-under=30` —
  **25 passed, coverage 64.10%** (threshold 30). Per-module: analysis.py
  96%, make_charts.py 95%, data_pipeline.py 50%, app.py 0% (smoke-tested,
  as expected), `__init__.py` 100%. Total 688 stmts / 247 missed.
- From the repo root (`python -m pytest day-22-... --cov=day-22-.../src
  --cov-fail-under=30`): **25 passed, coverage 64.10%** — identical.
- Matches the coder's claim exactly (25 passed, 64.10%).

## 3. Lint / type check (from inside the day folder)

- `black --check src tests` — clean, 10 files would be left unchanged.
- `ruff check src tests` — clean, 0 errors.
- `mypy src tests` — clean, "Success: no issues found in 10 source files".

## 4. Notebook

- `jupyter nbconvert --to notebook --execute notebooks/analysis.ipynb`
  (output written to `~/workspace/runs/day22-tester-notebook.ipynb`) —
  **exit 0, 9 cells, 0 error cells**.
- Copy without `data/raw/` (`~/workspace/runs/day22-nbcopy/`, raw dir
  deleted): nbconvert **exit 0, 9 cells, 0 error cells** — the notebook
  reads processed CSVs + SQLite only, as planned. **Passes** without the
  raw cache.
- Committed notebook as stored: 9 cells, 0 stored error cells; 4 cells
  mention SQL/SELECT (≥3 SQL example queries, plan §8 met).

## 5. Streamlit smoke (fresh port 8503 — coder used 8502)

- Server: `.venv/bin/python -m streamlit run src/app.py --server.port 8503
  --server.headless true`, log `~/workspace/runs/day22-tester-streamlit.log`.
- `GET /` → **HTTP 200**; `GET /_stcore/health` → **HTTP 200** (`ok`).
- Screenshot (own Playwright script
  `~/workspace/runs/day22-tester-screenshot.py`, wait for title text +
  4 s settle, full page, 1280×900 viewport): **82,375 bytes**,
  md5 **fd6c3602b0e5a4abff515ed9700bdf89** — **byte-identical to the
  coder's `screenshots/dashboard.png`** (same size, same md5). The file
  on disk is therefore verified as a real capture of the running app;
  viewed and rendering correctly (title, formula disclaimer, repo
  selector, KPI row, momentum ranking table with all four sub-scores).
- Server killed afterwards; **port 8503 verified free** (curl connection
  refused, `ss` shows nothing listening on 8503).
- Log note (observation, not a defect): the server log contains a
  watchdog `inotify` traceback (`OSError: [Errno 28] inotify watch limit
  reached`) from Streamlit's file watcher — an environment watch limit,
  also present in the coder's own `day22-streamlit.log`. The app served
  HTTP 200 and rendered correctly in both runs.

## 6. Orchestrator validate

- `python3 ../agents/orchestrator.py --day 22 validate` from the day
  folder — **11/11 checks passed** (README, data/README, 4 charts,
  insights 3 findings + 1 recommendation, 4 test files, pinned
  requirements, `.gitignore` does not exclude `data/`, no credentials,
  data 421 KB, screenshot 82,375 bytes, pytest 25 passed).
- Note: the `../../agents/` path in the task text does not exist from the
  day folder; `../agents/` is correct, as the coder stated.

## 7. Offline pipeline

- Documented invocation `python -m src.data_pipeline --offline` —
  **exit 0**, "Offline rebuild complete; existing data_source.json left
  untouched."
- All 7 processed files byte-identical to the pre-run snapshot
  (`md5sum -c` → 7/7 OK): `data_source.json`, `github_trends.sqlite`,
  `issue_activity.csv`, `momentum.csv`, `releases.csv`,
  `repo_summary.csv`, `summary_stats.csv`.
- `data_source.json` still `"source": "live"`, `"synthetic": false` —
  **not clobbered**.
- Invocation note (observation, not a gate failure): the literal command
  `python3 src/data_pipeline.py --offline` fails with
  `ModuleNotFoundError: No module named 'src'` because
  `data_pipeline.py` uses absolute `from src.analysis import ...`. The
  documented interface is the module form (`python -m src.data_pipeline
  --offline`, README line 137 and the module docstring), which works.
  Plan §5 specifies only the CLI flags; the README documents the module
  form. Left for the optimizer to decide (e.g. a sys.path bootstrap) —
  not a defect against any plan gate.

## 8. Hand-validation (tester-owned script, no src imports)

Script: `~/workspace/runs/day22-tester-hand-validation.py` — written
fresh by the tester (different metric and different code structure from
the coder's script). Plain stdlib arithmetic from the raw JSONs.

- **nodejs/node momentum: hand 95.1, published 95.1 — diff 0**, all four
  sub-scores match: push_recency 100 (push age 0d), release_cadence 100
  (63 releases/12mo), issue_responsiveness 100.0 (opened90 480,
  closed90 492, ratio capped 1.0, median 0.0438d, n=3), contributor_breadth
  75.6 (4,580 contributors, top-10 share 0.487993).
- **Total stars: hand 1,438,725, published 1,438,725
  (`total_stars_10_repos`) — diff 0.**
- **react/react median days to close: hand n=0, no median; published
  empty with `median_close_thin=True` — consistent** (confirms the
  coder's known gap, not a mismatch).
- `summary_stats.csv` spot-check: top momentum rust-lang/rust 95.3,
  total releases 12mo 258, mean closure rate 0.9179 — all match the
  coder's headline numbers.

## 9. Chart legibility (all 4 PNGs viewed)

All 1280×720, axes to scale, titles and labels legible, no clipped or
mangled text:

- `01_stars_and_growth.png` (62,778 B) — bars (Stars, bottom axis) +
  stars/year line (top axis), both labelled; ranked by stars. Legible.
- `02_issue_activity.png` (78,654 B) — opened vs closed 90d grouped
  bars (vscode dominates, to scale); median panel annotates every bar
  with value + n, and "no closed issue in sample (n=0)" for
  react/tensorflow. Legible.
- `03_release_cadence.png` (63,526 B) — releases/12mo with "every Nd ·
  latest Nd ago" per repo; tensorflow 1 release, every 365d, latest
  268d ago. Legible.
- `04_maintenance_momentum.png` (72,124 B) — composite 0–100 ranked
  bars, each annotated with all four sub-scores (push · rel · issues ·
  contrib). Legible; composite never shown alone.

Coder's known gaps confirmed as displayed-as-returned (not defects):
react/tensorflow median n=0; Node's latest stable release tag
**`v27.0.0-alpha.0.2.0`** verified present in both `releases.csv` and
`data/raw/nodejs_node_releases.json` (GitHub marks it
`prerelease: false`); median samples thin (n=0–8).

## 10. Data sizes

- 60 raw JSONs (6 × 10 repos), day `data/` total **420,926 bytes**,
  largest raw file **13,182 bytes**
  (`vercel_next.js_releases.json`) — every raw file < 1 MB, day total
  < 5 MB. Matches the coder's claim (420,926 bytes).
- Processed CSV row counts: `issue_activity.csv`, `momentum.csv`,
  `releases.csv`, `repo_summary.csv` — 11 lines each (header + 10
  repos); `summary_stats.csv` — 9 lines (header + 8 metrics).

## 11. Plan §8 spot-checks

- README embeds all 4 charts (4 `outputs/charts` references); "fixed-weight
  formula" appears 3× in README, 1× in `outputs/insights_summary.md`.
- Dashboard screenshot shows the fixed-weight formula disclaimer and the
  momentum table with all four sub-scores.

## Defects found

**NONE.** No gate failed; no file/line defect to send back.

## Observations (not defects, no action required to pass)

1. `python3 src/data_pipeline.py --offline` (script form) raises
   `ModuleNotFoundError: No module named 'src'`; the documented module
   form `python -m src.data_pipeline --offline` works and reproduces
   byte-identical output. See §7.
2. Streamlit log carries a watchdog inotify ENOSPC traceback (environment
   watch limit, also in the coder's log); the app served and rendered
   correctly. See §5.
3. Dashboard KPI shows "Median days to close 0.0" for the selected repo
   without the thin-sample caveat the chart/CSV carry (e.g. kubernetes
   n=1). Cosmetic only; the plan does not require the flag in the KPI.
