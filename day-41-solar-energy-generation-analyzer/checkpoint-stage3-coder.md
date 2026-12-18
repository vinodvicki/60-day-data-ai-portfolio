# Checkpoint — Stage 3 Coder (Day 41, 2026-12-18)

## What was produced

Built only the plan §5 tree (48 files incl. this checkpoint, `.venv`
excluded; `test_report.md`, checkpoints 4–5 and `publisher_handoff.md`
are later stages). All code/analysis original; configs mirror Day 40.

- Root: `README.md` (7,776 B), `pyproject.toml` (703 B),
  `requirements.txt` + `src/requirements.txt` (430 B each, Day 40 pins
  verbatim), `.gitignore` (203 B; Day 40 list +
  `data/raw/openmeteo_hourly_*.json`, does NOT exclude `data/`),
  `.pre-commit-config.yaml` (1,280 B, Day 40 verbatim), `LICENSE`
  (1,063 B, MIT).
- `src/`: `__init__.py` (51 B), `solar_model.py` (11,022 B; CF proxy,
  yield, correlations, OLS/ridge from scratch, holdout, winner rule),
  `data_pipeline.py` (33,402 B; live fetch + `--offline`/`--use-cache`),
  `make_charts.py` (7,626 B), `app.py` (7,256 B Streamlit).
- `tests/`: conftest + 5 test files (36 tests).
- `data/`: `README.md` (4,009 B), `data_source.json` (5,411 B);
  raw SMARD hourly by Berlin year 2023/2024/2025/2026
  (322,347 / 324,243 / 324,588 / 313,337 B) +
  `openmeteo_city_daily_weather.csv` (274,136 B); processed 9 CSVs
  (`daily_solar` 113,623 B, `city_daily_yield` 420,290 B,
  `monthly_yield_by_city` 12,431 B, `annual_realised_yield` 467 B,
  `hourly_profile` 3,475 B, `correlations` 704 B,
  `regression_coefficients` 537 B, `holdout_metrics` 469 B,
  `holdout_predictions` 11,799 B). Committed data total 2,131,866 B (corrected by optimizer: coder sum was 183 B low);
  largest file 420,290 B — under 1 MB/file and 5 MB/day.
- `outputs/charts/` exactly 5 PNGs (377,128 / 247,337 / 216,748 /
  329,428 / 164,090 B), `outputs/insights_summary.md` (3,250 B),
  `docs/methods_and_caveats.md` (5,098 B),
  `notebooks/analysis.ipynb` (28,562 B, executed),
  `screenshots/dashboard.png` (495,017 B, real capture).
- `.venv` provisioned in the day folder: `/usr/bin/python3 -m venv
  .venv` (Python 3.12.3), then pip install of the pinned
  `requirements.txt` + `../requirements-dev.txt` (plan §8 says
  `../../requirements-dev.txt`; from the day folder the portfolio
  root is one level up, so `../` is the working path — noted, not
  silently changed in the plan).

## Verified numbers (real data, synthetic: false)

- Live fetch once successfully (see defect note): SMARD filter 4068
  hourly 2023-01-01 warm-up → end; Open-Meteo archive hourly, 5
  cities, `timezone=UTC`. Analysis window **2024-01-01 to
  2026-12-17** Europe/Berlin, **1,082 daily rows**; 34,728 committed
  SMARD hourly rows; 5,410 city-daily weather rows. Snapped coords,
  exact URLs and raw-cache SHA-256 in `data_source.json`.
  Cross-check vs SMARD day blocks 2024-06-15 / 2025-06-15 /
  2026-06-15: **0.00% difference** on all three.
- Mean daily feed-in 203.88 GWh; peak day 2026-05-28, 524.95 GWh
  (peak hour 57.67 GW); min 2025-01-05, 9.09 GWh.
- Correlations (daily GWh): pooled radiation r = 0.970, daytime
  cloud −0.636, temperature 0.770 (n = 1,082); per-year radiation
  0.981 / 0.977 / 0.978; per-city radiation Frankfurt 0.947
  (highest) to Munich 0.908 (lowest).
- Modelled city yield, mean kWh/kWp/day at PR 0.80 assumed: Munich
  2.900, Frankfurt 2.773, Berlin 2.671, Cologne 2.669, Hamburg
  2.518; Munich–Hamburg gap 0.382 = +15.2% (≈1,059 vs ≈920
  kWh/kWp annualised). PR 0.75/0.85: Munich 2.719/3.081, Hamburg
  2.360/2.675.
- Realised national yield (GWh per kWh/m²): 54.75 (2024), 59.63
  (2025, +8.9%), 65.92 (2026 partial to 2026-12-17, seasonally
  flattered). Trailing P99 hourly 36.19 → 51.27 GW (+41.7%); mean
  CF proxy 0.189 / 0.194 / 0.206 by year, 0.196 overall.
- Holdout chronological 80/20: train 865 d (2024-01-01–2026-05-14),
  test 217 d (2026-05-15–2026-12-17). Ridge **winner, WAPE 9.17%**
  (MAE 24.36, RMSE 29.49 GWh, R² 0.959, bias −10.69 GWh);
  radiation OLS WAPE 12.78% (bias −29.81); seasonal-naïve lag-364
  WAPE 29.99% (bias −47.89). Ridge coefficients: radiation
  +58.45 GWh per kWh/m² (standardised +120.25), cloud −0.388 GWh/pp
  (standardised −9.21), temperature +0.545 GWh/°C, trend
  +14.44 GWh/day/yr ≈ 7.7% of train mean 188.37 GWh/day.
- Diurnal: summer mean peak 37.43 GW at 13:00 Berlin; winter
  11.71 GW at 12:00.
- Hand validation: ridge WAPE recomputed independently from
  `holdout_predictions.csv` = 9.167615%, diff vs
  `holdout_metrics.csv` = −2.8e-07 pp; Munich mean yield
  recomputed 2.900087 kWh/kWp/day, matches README.

## Gates (all run, exact results)

- `black --check src tests` clean; `ruff check src tests` clean;
  `mypy src tests` inside day folder clean (11 files).
- Day folder: `pytest --cov=src --cov-fail-under=30` — **36 passed,
  coverage 76.17%**.
- Repo root: `day-41-.../.venv/bin/python -m pytest
  day-41-.../tests --cov=day-41-.../src --cov-fail-under=30` —
  **36 passed, coverage 76.17%** (same single figure everywhere).
- Offline: sha256 of all 9 processed CSVs + `data_source.json`
  before/after `python src/data_pipeline.py --offline` — identical
  (byte-identical rebuild, no provenance clobber).
- Notebook: `jupyter nbconvert --to notebook --execute --inplace`
  exit 0, 11 cells, 0 error cells; root resolved from notebook
  location; a copy executed outside the project fails with a clear
  `FileNotFoundError` naming `data/processed/daily_solar.csv`.
- Streamlit smoke: fresh port **8502**, HTTP 200 on `/` and
  `/_stcore/health` ("ok"), clean log, real tall screenshot
  `screenshots/dashboard.png` 495,017 B (<1 MB), server killed and
  port 8502 verified free, no Streamlit process left.
- Orchestrator: from portfolio root,
  `day-41-solar-energy-generation-analyzer/.venv/bin/python
  agents/orchestrator.py --day 41 validate` — **11/11**, exit 0.
- Charts visually checked at full size (all 5 legible, titles,
  units, attribution, caveats on-chart).

## Defects found and fixed in-role

1. First live run failed the window check: Berlin 2024-01-01 begins
   2023-12-31 23:00 UTC, so a 2024-01-01 UTC weather start left it
   one hour short, and the synthetic fallback fired. Fixed: weather
   request starts one UTC day early (aggregation trims back);
   synthetic fallback now triggers only on network `FetchError`,
   never on logic errors; synthetic output discarded and the live
   fetch re-run — the committed dataset is the single successful
   live fetch, `synthetic: false`.
2. `aggregate_weather_daily` returned a column-less empty frame when
   every day was incomplete (test caught it); now returns the full
   schema.
3. Orchestrator data-size check walks `data/` without honouring
   `.gitignore`, so the gitignored hourly weather cache (~4.0 MB)
   pushed `data/` to 6,252 KB and failed 10/11. Cache removed from
   the day tree after hashing (SHA-256 pinned in
   `data_source.json`, regenerable from the recorded URLs; a live
   run recreates it). Re-validated 11/11, data/ = 2,132 KB.
4. First screenshot caught the Streamlit loading skeleton
   (virtual-time budget); recaptured with a real wait for rendered
   content. KPI value truncation ("2.90 kWh/kW…") fixed by moving
   the unit into the label, then recaptured.

## Known gaps

- None blocking. By design: 2026 is a partial year; holdout test
  block is seasonally narrow; CF is a proxy; PR assumed; 5-city mean
  unweighted; feed-in excludes self-consumption — all stated in
  README, insights, methods doc, dashboard banner and chart titles.
- Raw hourly weather cache is not retained in the tree (defect 3);
  hashes + URLs in `data_source.json` are the provenance record.

## Next role's first step

Tester: re-run the gates independently in this venv (do not install
anything), hand-validate one metric from the committed CSVs, and
re-run the fresh-port (≥8502) Streamlit smoke + screenshot check
before writing `test_report.md`.
