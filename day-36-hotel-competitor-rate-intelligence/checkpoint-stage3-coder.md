# Day 36 — checkpoint stage 3 (coder)

## What was produced (exact paths, day folder `day-36-hotel-competitor-rate-intelligence/`)

- Config: `pyproject.toml`, `requirements.txt`, `src/requirements.txt` (same
  pins, header says Day 36), `.gitignore` (exact-path `data/raw/hotels.csv` +
  `data/raw/*_synthetic.json`, does NOT exclude `data/`), `.pre-commit-config.yaml`,
  `LICENSE`. `.venv/` with pinned deps installed (Python 3.12.3; pandas 3.1.1,
  numpy 2.5.5, matplotlib 3.11.2, plotly 7.1.0, streamlit 1.67.0, requests
  2.34.2, pytest 9.2.0, pytest-cov 7.1.0, jupyter 1.1.1, nbformat 5.11.1;
  dev black 26.10.1 / ruff 0.17.4 / mypy 2.4.1; playwright 1.66.0 in venv only
  as smoke tool, NOT in requirements.txt). No sklearn/scipy.
- `src/__init__.py`, `src/rate_metrics.py`, `src/forecast.py`,
  `src/sql_queries.py` (Q1–Q8), `src/data_pipeline.py`, `src/make_charts.py`,
  `src/app.py` (Streamlit, 5 tabs, caveat banner every tab, hotel/population/
  month-range filters, booked-selection warning).
- `data/raw/bookings_slim_{2015,2016,2017}.csv.gz` (105,506 / 324,589 /
  238,671 B, gzip mtime=0), `data/data_source.json` (SHA-256
  7c2ae42a7353905ea136e5c2287f17c92c5435826598bfbb8491c6f0c7b1fc06,
  16,855,599 B, 119,390 rows), `data/README.md`. Full raw `hotels.csv`
  deleted after live build; `data/` total ~1.0 MB.
- `data/processed/` exactly the 13 plan CSVs: monthly_adr_index,
  seasonality_profile, room_type_premiums, channel_parity, segment_adr,
  lead_time_curve, booking_conditions, forecast_monthly, forecast_backtest,
  forecast_scores, cleaning_audit, powerbi_fact_rate_monthly,
  powerbi_fact_forecast_monthly.
- `outputs/charts/01_monthly_adr_index.png` … `05_adr_forecast.png` (viewed,
  legible, n printed, small-n hatched, currency-units captions),
  `outputs/insights_summary.md`, `README.md` (caveats §8.1 above first chart,
  chart + dashboard embeds), `docs/rate_definitions.md`,
  `docs/power_bi_measures.md` (DAX, no .pbix claimed),
  `notebooks/analysis.ipynb` (executed, 14 cells, 0 error cells, `_find_root()`),
  `screenshots/dashboard.png` (211,244 B real capture, tall viewport 1400×2200).
- `tests/`: conftest + test_pipeline, test_rate_metrics, test_forecast,
  test_sql, test_make_charts, test_offline, test_smoke (32 tests).

## Verified numbers / gates (commands run from inside day folder)

- Live pipeline: `python src/data_pipeline.py` exit 0; anchors asserted
  (119,390×32; Resort 40,060/City 79,330; Check-Out 75,166; arrivals
  2015-07-01–2017-08-31; 26 months). Base code **A both hotels, no tie**
  (Resort n=16,567, City n=34,529). Meal Undefined 1,169 (all Resort).
- Headline realised ADR: Resort 97.60 (28,270 eligible, 118,873 rn, index
  94.7), City 107.92 (45,149, 133,386 rn, index 104.7), combined 103.05.
  Include-`adr≤0` sensitivity Resort 96.77 / City 106.50.
- Forecast: 9 origins, pooled MAPE Resort drift 6.91% (winner) vs HW 8.64%
  vs plain 10.60%; City drift 10.57% vs HW 10.59% (gap <0.1pp → tie rule,
  drift headline) vs plain 14.11%. Sep–Dec 2017 headline Resort
  108.52/75.94/58.99/84.14, City 144.51/134.90/117.28/117.31 with 80%
  backtest-residual intervals (9 origins); loser published.
- `black --check src tests` clean; `ruff check src tests` clean;
  `python -m mypy src tests` clean (15 files, strict disallow_untyped_defs).
- `pytest tests/ -q --cov=src --cov-fail-under=30`: **32 passed, coverage
  80.38%** (app.py 22% smoke-tested; sql 100%, forecast/make_charts 97%,
  rate_metrics 98%, data_pipeline 77%).
- Offline rebuild byte-identical: sha256 of all 13 processed CSVs unchanged
  after `python src/data_pipeline.py --offline` (also test_offline in tmp copy).
  Synthetic refusal tested (raises without --output-dir; seed 42 labelled).
- Streamlit smoke: fresh port **8502**, HTTP 200 on `/` and `/_stcore/health`
  ("ok"), real screenshot captured and viewed (KPIs 97.60/107.92, indices
  94.7/104.7, caveat banner visible), server killed, port 8502 verified free.
  Note: server log later showed an inotify watch-limit OSError from the file
  watcher in this sandbox after charts were regenerated; app itself rendered
  correctly throughout.
- Hand-validated metric (from `powerbi_fact_rate_monthly.csv` sums, Aug 2017
  Resort): sum_adr_nights 1,084,751.27 / room_nights 5,551 = ADR 195.415469;
  combined 162.811470; index 100×195.415469/162.811470 = **120.025616**,
  matching `monthly_adr_index.csv` exactly.
- Orchestrator: `python agents/orchestrator.py --day 36 validate` from
  portfolio root → **11/11 checks passed** (raw hotels.csv already deleted).

## Known gaps / defects (plan/brief discrepancies — flagged, not silently forced)

1. **Brief/plan anchor wrong:** "`adr ≤ 0` Check-Out = 1,067" — live file
   measures **1,747** (City 1,079 + Resort 668; 2,781 room-nights, which does
   match the brief). Asserted/documented measured value in pipeline comment,
   README, data/README, insights, audit. Eligibility rule unchanged.
2. Exact duplicates measured **31,994** (brief/Day 35 said 35,129; kept/counted).
3. Plan §2.3 says Undefined has no standardised value; Resort Undefined has
   exactly 1 eligible realised booking. Suppressed standardised ADR/parity for
   Undefined per plan intent (months dropped 25 / weight covered 0.045 still
   printed, small_n flagged).
4. City Nov/Dec 2017 headline point forecasts sit above their interval highs
   (drift extrapolates +20.23% YoY; backtest residuals mostly negative) —
   construction-faithful, documented in insights; chart shows it honestly.
5. Room code P has zero eligible realised bookings at both hotels (in CSVs
   flagged small-n; chart caption notes it, no bar).
6. No GitHub/root README/CHANGELOG touched (optimizer/publisher stages).

## Tester's first step

Use the existing `.venv` (do not reinstall): re-run
`pytest tests/ -q --cov=src --cov-report=term-missing --cov-fail-under=30`,
then the mandatory Streamlit smoke on a fresh port ≥8502 (HTTP 200 `/` +
`/_stcore/health`, fresh screenshot to `screenshots/dashboard.png`, kill,
verify port free), hand-validate one metric from committed CSVs, and check
chart legibility — especially chart 05 interval vs point forecast for City.
