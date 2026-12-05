# Coder handoff — Day 28: Taxi Demand Hotspot Prediction

**Role:** Coder (role 3 of 6). **Date:** 2026-12-05. **Status:** complete, all coder gates pass except the expected data-size validate check (10/11 — see §4).

## 1. What was produced

Day folder: `~/workspace/goals/60-day-data-ai-portfolio/day-28-taxi-demand-hotspot-prediction/`

- `src/__init__.py`
- `src/geo.py` — shapefile read, EPSG:2263 → EPSG:4326 via `.prj`, hand-rolled Douglas–Peucker, GeoJSON builder
- `src/hotspot.py` — per-zone z-scores, hotspot flag (z ≥ 2.0 AND pickups ≥ 50), top-zones, hotspot summary
- `src/forecast.py` — train/test split, seasonal naive (lag-168), hour-of-week profile, flat-mean baseline, MAE/RMSE/bias
- `src/sql_queries.py` — 5 canonical SQL queries + runner
- `src/data_pipeline.py` — fetch, clean, aggregate, GeoJSON, SQLite, CSVs, synthetic fallback (seed 42)
- `src/make_charts.py` — 4 charts (all 1280 px wide)
- `src/app.py` — Streamlit dashboard
- `src/static/un/world_110m.json` — vendored Plotly world topojson (285,045 bytes; see §4)
- `.streamlit/config.toml` — `server.enableStaticServing = true` (see §4)
- `tests/conftest.py`, `tests/test_pipeline.py`, `tests/test_geo.py`, `tests/test_hotspot.py`, `tests/test_forecast.py`, `tests/test_sql.py`, `tests/test_make_charts.py`, `tests/test_smoke.py`
- `notebooks/analysis.ipynb` — 17 cells, executed, 0 errors, "ALL CONSISTENCY CHECKS PASSED"
- `data/processed/zones.csv` (265 rows), `zone_hour.csv` (100,653 rows), `zone_geo.json` (263 features, 186,807 bytes), `hotspot_summary.csv` (263 rows), `forecasts.csv` (3,528 rows), `metrics.csv` (63 rows), `taxi_hotspots.sqlite` (zones / zone_hour / forecasts / metrics tables)
- `data/raw/taxi_zone_lookup.csv` (12,331 bytes, committed). The raw Parquet (67,374,896 bytes) and shapefile ZIP (1,022,574 bytes) were fetched, used, then **removed from the working tree** after the build — both are git-ignored and re-fetchable in ~30 s with `--live`.
- `data/data_source.json`, `data/README.md`, `README.md`, `outputs/insights_summary.md`, `outputs/charts/01_hotspot_map.png` (1280x720), `02_hourly_profile.png` (1280x900), `03_top_zones.png` (1280x640), `04_forecast.png` (1280x900)
- `screenshots/dashboard.png` — real full-page capture, 533,665 bytes, md5 `de7094acc0e48685428278e12a2eae10`
- `requirements.txt` (exact `==` pins from the build venv), `pyproject.toml` (strict-by-default mypy, coverage threshold 30), `.gitignore` (does NOT exclude `data/`), `.pre-commit-config.yaml`, `LICENSE`
- Venv: `.venv` (Python 3.12.3) with pandas 3.1.1, numpy 2.5.5, matplotlib 3.11.2, plotly 7.1.0, streamlit 1.67.0, requests 2.34.2, pytest 9.2.0, pytest-cov 7.1.0, jupyter 1.1.1, nbformat 5.11.1, pyarrow 26.0.1, pyshp 3.1.11, pyproj 3.8.0 (Playwright 1.65.3 is a screenshot tool only, NOT in requirements.txt)

Nothing in earlier days was touched. `research_brief.md` and `plan.md` were not edited.

## 2. Verified numbers (all commands run 2026-12-05, from inside the day folder unless stated)

- **pytest:** `50 passed` in 38.14 s, coverage **41.54%** (threshold 30), run as `pytest --cov=src --cov-fail-under=30`. Also run from the portfolio root: `50 passed` in 25.62 s. Coverage by module: forecast.py 97%, make_charts.py 88%, geo.py 71%, hotspot.py 48%, sql_queries.py 100%, data_pipeline.py 0% (exercised only via subprocess in test_pipeline), app.py 0% (exercised by the smoke test, not pytest — expected).
- **Lint/type:** `black --check src tests` clean (16 files unchanged); `ruff check src tests` clean; `mypy src tests` clean ("Success: no issues found in 16 source files").
- **Orchestrator validate** (`python agents/orchestrator.py --day 28 validate`, run from inside the day folder): **10/11**. Only the data-size check fails — see §4.
- **Notebook:** `nbconvert --execute` — 17 cells, 0 error outputs, "ALL CONSISTENCY CHECKS PASSED". Also executed from a copy at `~/workspace/day28_copy` with `data/raw/` removed: 0 error outputs (Day 1 lesson). Copy deleted after the test.
- **Streamlit smoke:** server on port **8502** (never 8501); HTTP **200** on `/` and HTTP **200** on `/_stcore/health` ("ok"); full-page screenshot via tall-viewport method to `screenshots/dashboard.png` (533,665 bytes, md5 `de7094acc0e48685428278e12a2eae10`); server killed afterwards and port 8502 verified free (curl 000). The screenshot shows the full NYC choropleth rendering, KPIs, forecast panel, metrics table, top-zones chart and methodology.
- **Hand validation (recorded):** Zone 237 total pickups = **172,832** recomputed three independent ways (zone_hour.csv sum, raw Parquet group-by count, hotspot_summary.csv) — all exactly 172,832, diff 0. Citywide seasonal-naive MAE recomputed by hand from forecasts.csv = **557.3869**, matching metrics.csv exactly; profile MAE 493.6558 also matches.
- **Charts:** all 4 drawn to scale and visually inspected; legible. Two chart bugs found and fixed during the build (chart 02 heatmap title clipped; chart 04 panel b originally ordered by location_id instead of volume rank).

## 3. Key findings (exact numbers)

- 3,876,044 trips loaded; 3,870,742 kept after cleaning (22 outside-September spillover rows dropped; 5,280 in zones 264/265 dropped). 720 hours, 259 zones with pickups, 4 zones with zero pickups all month. 100,653 non-zero zone-hours.
- Top zone: 237 Upper East Side South, 172,832 pickups. Top 10 share 33.1% of trips; Manhattan 87.4%.
- Busiest zone-hour: zone 79 East Village, 2026-09-13T01:00:00–04:00, 794 pickups.
- Hotspot status (z ≥ 2.0 AND pickups ≥ 50): 1,410 of 189,360 zone-hours (0.74%). Highest hotspot share: zone 255 Williamsburg (North Side) 5.97% (43 h).
- Forecast, test week Sep 24–30 (n = 168 h, citywide): seasonal naive MAE 557.3869, RMSE 740.9112, bias −50.8988; profile MAE 493.6558, RMSE 741.4489, bias +250.7927; flat mean MAE 2455.2484. **Success bar passes** — seasonal naive beats flat mean by 77%. Profile beats seasonal naive in 15 of 21 series.
- Labor Day (Mon Sep 7, annotated not excluded): 95,915 trips; Sep 14: 121,806; Sep 21: 106,524; Sep 28: 114,284. Sep 14 lag-168 diagnostic MAE 1,591.7 (bias +1,078.8) vs 833.8 (Sep 21) and 877.0 (Sep 28).
- Hourly profile: citywide hourly mean 5,376.0; peak hour Sep 17 19:00, 11,747 pickups; trough hour-of-day 04:00 (mean ~1,074); weekday 17:00–19:00 mean 8,941/hour vs 07:00–09:00 5,470/hour.

## 4. Known gaps / defects / deviations from the plan

1. **Data-size deviation (major, expected validate failure):** September 2026 has 100,653 non-zero zone-hours, so `zone_hour.csv` is 4,739,417 bytes and `taxi_hotspots.sqlite` is 7,536,640 bytes — both over the 1 MB per-file rule; `data/` totals 12,691 KB, over the 5 MB day-folder rule. No representation within the frozen schema can fit 100,653 rows under 1 MB (the ISO hour string alone is 25 bytes/row); the plan forbids dropping rows, so full data is kept. Consequence: orchestrator validate data-size check FAILS — 10/11, not 11/11. Documented in `data/README.md`, `README.md`, `outputs/insights_summary.md`, `data_source.json`. The pipeline prints a WARNING and records the oversize instead of failing or dropping data.
2. **Schema deviation:** the shipped Parquet has 21 columns, not the dictionary's 20 — `Airport_fee` (capital A) + new `request_source`; the dictionary's lowercase `airport_fee` is absent. The pipeline asserts only the 5 needed columns and records the full list in `data_source.json`; it does not fail the build.
3. **Forecasts table form (planner's open question, decided):** one row per (zone, hour) with both predictions present; `method` column is `"both"` for every row. Recorded in `data/README.md`.
4. **Sep 14 reporting (planner's open question, resolved):** Sep 14 is in the training window, not the test week, so there are no Sep 14 test-week errors. Reported instead as a lag-168 diagnostic (forecast = Sep 7 Labor Day actuals): MAE 1,591.7, bias +1,078.8. Documented as a diagnostic, not part of the backtest, in notebook §6, insights summary and `data/README.md`.
5. **Blank Plotly map — found, diagnosed, FIXED (2026-12-05):** the dashboard's hotspot map rendered blank in the sandbox browser. Root cause: Plotly's geo subplot fetches the world topojson from `https://cdn.plot.ly/un/world_110m.json` at render time; the sandboxed headless Chromium fails with `ERR_TUNNEL_CONNECTION_FAILED`, and then NO geo polygon draws at all — even though the custom GeoJSON and trace data were correct (verified: zone 237 geometry, `fitbounds`, explicit lon/lat ranges, base layers off, trivial 2-square GeoJSON — all still blank). Fix: the topojson is vendored at `src/static/un/world_110m.json` (285,045 bytes, downloaded from cdn.plot.ly via requests, HTTP 200) and the app passes `config={"topojsonURL": "/app/static/un/"}` to `st.plotly_chart`. Two traps found while fixing it: (a) Plotly appends `world_110m.json` to the base, so the base must end in `un/`; (b) Streamlit serves that directory only with static serving enabled (`.streamlit/config.toml`, `server.enableStaticServing = true`) and only from `src/static/` (next to the main script) — a `static/` at the day-folder root returns 404, and with serving disabled the URL returns Streamlit's index.html (200, text/html), which Plotly fails to parse. Both files are new additions not in the plan's tree; the fix keeps the plan-mandated `px.choropleth` trace and makes the dashboard genuinely self-contained, which is the reason the plan chose choropleth over choropleth_mapbox. Verified: final screenshot shows the full NYC choropleth with Manhattan hotspots and top-10 markers.
6. **KPI truncation — fixed:** the "Busiest zone-hour" KPI truncated ("794 pic…") and the "Citywide test-week MAE (SN / profile)" label truncated. Shortened to value "794" with delta "East Village (zone 79)" and label "Test-week MAE", value "557 / 494". One cosmetic remainder: the "Zone-hours in hotspot s…" label still truncates slightly in the screenshot — cosmetic only.
7. **Bugs found and fixed during the build:** (a) first `--live` run silently fell into the synthetic fallback because `load_trips` asserted all 20 dictionary columns and the real file lacks lowercase `airport_fee`; the broad `except Exception` swallowed the ValueError. Fixed: assert only the 5 needed columns; `run_live` now falls back to synthetic only on fetch failure (RuntimeError) or Parquet magic failure; other errors fail loudly. The stray synthetic CSV from that aborted run was deleted. (b) Timezone bug in `--offline` rebuild: `pd.to_datetime` on ISO strings with −04:00 produced tz-aware hours that didn't match the naive grid, yielding all-zero aggregates. Fixed: `build_full_grid` and `forecast._as_datetime_hour` strip tz via `.dt.tz_localize(None)`. Offline rebuild then reproduced live numbers exactly. (c) Metrics ordering bug: metrics.csv was sorted by numeric location_id, not volume rank, so chart 04 panel b showed the wrong top-10. Fixed: `forecast_all` sorts metrics by volume rank (citywide last).
8. **`/tmp` disk-full incident (cleaned):** `/tmp` is a 512 MB tmpfs; the notebook copy test filled it (the copy included the 1.2 GB venv before exclusion) and a tool-output spill failed with "No space left on device". Cleaned `/tmp` (447 MB free now) and re-ran the copy test under `~/workspace` instead. No deliverable was affected.

## 5. Next role's first step (Tester)

Use the coder's venv — do NOT reinstall dependencies. First run `pytest --cov=src --cov-fail-under=30` from inside the day folder and confirm 50 passed with coverage ≥ 30 (coder measured 41.54%), then run the mandatory smoke gate on a fresh port (8502+, never 8501): HTTP 200 on `/` and `/_stcore/health`, real screenshot to `screenshots/dashboard.png`, kill the server, verify the port is free. Then manually validate one metric from the committed CSVs and check chart legibility. Record the coverage number in `test_report.md` (the README points there for the figure; do not pin a second figure elsewhere). Known open items NOT to touch: the Day 25 coverage mismatch and the validator's last-line-only pytest output — both are separate follow-ups.
