# Checkpoint — Stage 3 (Coder) — Day 28: Taxi Demand Hotspot Prediction

**Date:** 2026-12-05. **Role:** Coder (3 of 6). **Day folder:** `~/workspace/goals/60-day-data-ai-portfolio/day-28-taxi-demand-hotspot-prediction/`

## Built

Full project per `plan.md`: 7 source modules (`geo`, `hotspot`, `forecast`, `sql_queries`, `data_pipeline`, `make_charts`, `app`), 8 test files, 17-cell notebook, 4 charts, processed data + SQLite, README / data README / insights summary, pinned `requirements.txt`, strict-by-default `pyproject.toml`, `.gitignore` (does not exclude `data/`), working `.venv` (Python 3.12.3, pinned deps incl. pyarrow 26.0.1, pyshp 3.1.11, pyproj 3.8.0).

## Gates — all pass except the expected data-size check

- pytest: **50 passed**, coverage **41.54%** (threshold 30), from inside the day folder and from the portfolio root.
- `black --check` + `ruff check` clean (16 files); `mypy src tests` clean.
- Notebook executes via nbconvert: 17 cells, 0 errors, "ALL CONSISTENCY CHECKS PASSED"; also from a copy without `data/raw/`.
- Streamlit smoke on port 8502: HTTP 200 on `/` and `/_stcore/health`; real full-page screenshot `screenshots/dashboard.png` (533,665 bytes, md5 `de7094acc0e48685428278e12a2eae10`); server killed, port 8502 verified free.
- Orchestrator validate from inside the day folder: **10/11** — only the data-size check fails (see below).
- Hand validation: zone 237 total = 172,832 recomputed three ways, diff 0; citywide seasonal-naive MAE 557.3869 recomputed by hand, matches metrics.csv exactly.

## Key findings

- 3,870,742 September 2026 yellow-taxi pickups kept (3,876,044 loaded); 100,653 non-zero zone-hours; 259 zones with pickups.
- Top zone 237 Upper East Side South (172,832); top 10 share 33.1%; Manhattan 87.4%. Busiest zone-hour: zone 79 East Village, 2026-09-13T01:00, 794 pickups.
- Hotspot (z ≥ 2.0 AND pickups ≥ 50): 1,410 of 189,360 zone-hours (0.74%).
- Forecast test week Sep 24–30 (n = 168 h, citywide): seasonal naive MAE 557.3869, profile MAE 493.6558, flat mean MAE 2455.2484 — success bar passes (77% better than baseline). Profile beats seasonal naive in 15 of 21 series.
- Labor Day annotated, not excluded; Sep 14 lag-168 diagnostic MAE 1,591.7 (bias +1,078.8).

## Deviations / defects (all documented in `coder_handoff.md` §4)

1. **Size deviation (major):** `zone_hour.csv` 4,739,417 bytes and `taxi_hotspots.sqlite` 7,536,640 bytes exceed the 1 MB rule; `data/` = 12,691 KB exceeds 5 MB. Cannot be met without dropping rows (forbidden), so full data is kept. Validate = 10/11, not 11/11.
2. **Schema deviation:** shipped Parquet has 21 columns (`Airport_fee` capital A + `request_source`; lowercase `airport_fee` absent). Pipeline asserts only the 5 needed columns.
3. **Forecasts table form:** one row per (zone, hour), both predictions present, `method = "both"`.
4. **Sep 14:** reported as a lag-168 diagnostic, not test-week errors.
5. **Blank Plotly map — FIXED:** Plotly geo fetches world topojson from cdn.plot.ly at render time; the sandbox browser blocks it, killing all geo polygons. Fix: topojson vendored at `src/static/un/world_110m.json` + `config={"topojsonURL": "/app/static/un/"}` + `.streamlit/config.toml` (`enableStaticServing = true`). Two traps: base must end in `un/`; static files are served only from `src/static/`, not the day root. Final screenshot shows the full NYC choropleth rendering.
6. **KPI truncation — fixed** (one cosmetic label truncation remains).
7. Bugs found and fixed: synthetic-fallback swallow (asserted 20 dict columns), tz-aware hours in `--offline` rebuild, metrics sorted by location_id instead of volume rank.
8. `/tmp` 512 MB tmpfs filled during the notebook copy test; cleaned, test re-run under `~/workspace`.

## Raw data

Raw Parquet (67,374,896 bytes) and shapefile ZIP (1,022,574 bytes) removed from the working tree after the build; both git-ignored, re-fetchable with `--live`. `data/raw/` keeps only the committed `taxi_zone_lookup.csv`.

## Next role (Tester) — first step

Use the coder's `.venv` (do not reinstall). Run `pytest --cov=src --cov-fail-under=30` inside the day folder (expect 50 passed, coverage ≥ 30), then the mandatory smoke gate on a fresh port (8502+): HTTP 200 on `/` and `/_stcore/health`, real screenshot, kill server, verify port free. Record the coverage number in `test_report.md`. Do not touch the Day 25 coverage mismatch or the validator's last-line-only pytest output (separate follow-ups).
