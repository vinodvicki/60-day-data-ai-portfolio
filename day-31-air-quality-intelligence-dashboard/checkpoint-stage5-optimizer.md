# Checkpoint — Stage 5 (Optimizer), Day 31: Air Quality Intelligence Dashboard

**Date:** 2026-12-08. **Stage:** 5 of 6 (optimizer). **Status:** complete —
release-ready; handing off to the publisher.

## Files changed (this stage)

- Edited: `outputs/insights_summary.md` — D-1 and D-2 only (two one-word
  edits, lines 29–30; see below). No code, data, chart, or other doc
  was changed.
- Created: this checkpoint (`checkpoint-stage5-optimizer.md`).

## Defects fixed

- **D-1:** `outputs/insights_summary.md:29` — Sacramento mean AQI
  **41.50 → 41.49**. Recomputed by the optimizer from
  `data/processed/pm25_daily.csv`: sum 29,917.00 / n=721 = 41.4938 →
  41.49. Agrees with `site_scorecard.csv` (41.49).
- **D-2:** `outputs/insights_summary.md:30` — San Francisco mean AQI
  **33.39 → 33.38**. Recomputed by the optimizer from
  `data/processed/pm25_daily.csv`: sum 22,835.00 / n=684 = 33.3845 →
  33.38. Agrees with `site_scorecard.csv` (33.38).
- **D-3:** no action (tester observation, non-blocking): watchdog
  inotify OSError in the server-log tail during shutdown teardown —
  environment watch-limit issue, not an app defect.

## Verification performed (this stage)

- **Published-number spot-check:** after the fix, all 12 rows of the
  Finding 1 table in `outputs/insights_summary.md` (mean PM2.5, mean
  AQI, n, days > 12.0, days > 35.0, USG-or-worse) were compared cell by
  cell against `data/processed/site_scorecard.csv` — **0 mismatches**.
  The only remaining "41.50 / 33.39" strings in the folder are inside
  `test_report.md` and `checkpoint-stage4-tester.md`, which are the
  historical record of the defect as found — intentionally left as-is.
- **Coverage figure (the ONE figure):** **67.56%** identical in
  `README.md` (two mentions), `test_report.md`, and the stage 3/4
  checkpoints; threshold 30 pinned verbatim in `plan.md` §7/§8, the
  README, and the test report. (The plan predates measurement, so it
  carries the threshold 30, not the measured figure — correct as-is.)
- **Other published numbers:** README and `data/README.md` figures
  (847,162 + 740,924 rows downloaded, 8,062 kept, file AQI on 7,939
  rows / computed on 123, cross-check 100.0% vs pre-2024 1.25%,
  Rubidoux substitution) all agree with `data/data_source.json`; no
  other mismatches found. No other doc was rewritten.
- **Pinned requirements:** `requirements.txt` pins exact `==` versions
  (pandas 3.1.1, numpy 2.5.5, matplotlib 3.11.2, plotly 7.1.0,
  streamlit 1.67.0, requests 2.34.2, pytest 9.2.0, pytest-cov 7.1.0,
  jupyter 1.1.1, nbformat 5.11.1); the versions present in the day
  `.venv` were confirmed to match (pandas 3.1.1, numpy 2.5.5,
  matplotlib 3.11.2, streamlit 1.67.0, requests 2.34.2, pytest 9.2.0).
- **`.gitignore`:** matches plan §5.19 — does NOT exclude `data/`;
  excludes only `data/raw/*.zip` and `data/raw/*_synthetic.csv` plus
  standard caches.
- **Screenshot:** `screenshots/dashboard.png` present, 992,460 bytes,
  md5 `a1150e33e629ba6064e486c40036f5b3` — the tester's real capture.
- **Frozen-tree prerequisites:** every file the READMEs reference
  exists on disk (4 charts, dashboard screenshot, all 7
  `data/processed/` files, `data/data_source.json`, `data/README.md`,
  `requirements.txt`, `pyproject.toml`, `.gitignore`, `LICENSE`).

## Gate results (all re-run by the optimizer after the fix)

| Gate | Result |
|---|---|
| `black --check src tests` | PASS — 11 files unchanged |
| `ruff check src tests` | PASS — all checks passed |
| `(cd day folder && python -m mypy src tests)` | PASS — no issues in 11 source files |
| `pytest --cov=src --cov-fail-under=30` | **PASS — 64 passed in 14.82 s, coverage 67.56%** (threshold 30) |
| Orchestrator validate (from inside the day folder) | **PASS — 11/11** (README 6,798 B; provenance; 4 charts; insights 3 findings + 1 recommendation; 5 test files; pinned requirements; no credentials; data counted 1,838 KB; dashboard.png 992,460 B; pytest 64 passed in 6.33 s) |
| Streamlit smoke | **Not re-run — text-only doc fix.** The change touches two
  numbers in `outputs/insights_summary.md`, which the dashboard does
  not render; the tester's port-8503 smoke (HTTP 200 on `/` and
  `/_stcore/health`, real 1440×7000 screenshot, md5 `a1150e33…`)
  still stands. |

## Hand-validated metric (this stage)

Sacramento mean AQI recomputed from `data/processed/pm25_daily.csv`:
sum 29,917.00 / n=721 = **41.4938 → 41.49, diff 0.00** vs
`site_scorecard.csv`. San Francisco: sum 22,835.00 / n=684 = **33.3845
→ 33.38, diff 0.00**. (Tester's hand-validated metrics — Oakland 6.27,
Bakersfield 13.34, San Bernardino coverage 31.74%, all diff 0.00 —
stand unchanged.)

## Known gaps carried (confirmed, not defects — unchanged from tester)

Documented plan deviations (2024 AQI breakpoints 100.0% vs 1.25%;
per-site-day row-type merge; 16-column subset CSV; Riverside→Rubidoux
substitution); `monthly_summary.csv` year reads back as strings; San
Bernardino/Long Beach full-days % = 100.0 by construction; wide tables
need horizontal scroll at 1440 px; Playwright is a local smoke tool
only (not in `requirements.txt`); Day 31 ZIP exemption in
`agents/orchestrator.py`.

## Publisher's first step

Run the frozen-tree check immediately before pushing: re-verify every
file the READMEs reference exists on disk (charts, screenshot, all 7
`data/processed/` files) — the git-ignored raw ZIPs are NOT part of the
pushed tree — then push the day folder to
`vinodvicki/60-day-data-ai-portfolio` and verify the live GitHub page
renders.
