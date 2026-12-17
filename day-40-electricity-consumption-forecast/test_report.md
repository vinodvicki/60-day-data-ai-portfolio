# Day 40 — Test report (Stage 4 Tester, 2026-12-17)

Verdict: **CONDITIONAL PASS** — one chart defect for the optimizer
(D1); one import defect found and fixed during testing (D2).

## Gates re-run independently in the coder's venv
- `py_compile src/*.py tests/*.py` — OK.
- `pytest --cov=src` (day folder) — **26 passed**, coverage
  **84.58%** (forecast.py 100%, make_charts.py 99.12%,
  data_pipeline.py 85.31%, app.py 0% — smoke-exercised, expected).
- `pytest day-40-.../tests` from repo root — **26 passed** (after D2).
- `black --check src tests` clean; `ruff check src tests` clean;
  `mypy src tests` (inside day folder) clean, 11 files.
- Notebook: 13 cells, 8 code cells executed, 0 error outputs.
- Offline rebuild byte-identical + `data_source.json` untouched
  (test_offline.py, in suite).

## Streamlit smoke (mandatory gate)
Fresh port **8543** (coder used 8541, verified free after kill):
HTTP 200 on `/`, `/_stcore/health` = ok, clean server log.
Playwright/Chromium render probe found "1,081 days", "72.4 GW",
"2027-01-13", "WAPE 3.25%", caveats text. Screenshot recaptured
after the coder's app table fix: `screenshots/dashboard.png`
214,953 B, real capture, legible. Server killed,
port 8543 verified free.

## Hand validation (no src imports, plain csv)
- Seasonal-ridge daily-total WAPE from `backtest_predictions.csv`:
  hand 3.249756% vs `backtest_metrics.csv` 3.249756% (diff 1.2e-07).
- Daily total 2026-12-16 from raw hourly (Berlin day window):
  hand 1,443,683.23 MWh vs `daily_load.csv` 1,443,683.23 (diff 0.0);
  peak 67,368.76 MW both.

## Chart legibility
01 history+forecast (bands visible, Christmas dip clear), 02 heatmap
(weekday plateau / Sunday trough clear), 03 WAPE bars (labels
legible), 05 peak forecast (annotation inside frame). **D1:**
04 day-of-week panel overlays total/peak bars with alpha — muddy,
series hard to separate. Fix: grouped bars.

## Defects
- D1 (optimizer): chart 04 overlapping bars → grouped bars, regen.
- D2 (fixed): pytest from repo root failed collection
  (`src` not importable); `tests/conftest.py` now inserts the day
  root into `sys.path`. Re-verified 26 passed from root.

## Known limitations (documented, not defects)
No weather inputs; movable holidays unmodelled; app.py not
pytest-covered; interval coverage is a calibration check.
