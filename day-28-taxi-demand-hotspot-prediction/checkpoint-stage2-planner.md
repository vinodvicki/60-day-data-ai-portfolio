# Checkpoint — Stage 2: Planner (Day 28)

- **Stage:** 2 — Planner
- **Day:** 28 — Taxi Demand Hotspot Prediction
- **Date:** 2026-12-05
- **Gate result:** PASS — plan complete; coder may start.

## Files changed

- `day-28-taxi-demand-hotspot-prediction/plan.md` — scaffold template
  overwritten with the frozen build plan (problem, audience, data,
  exact file tree, per-file responsibilities, methods, SQL schema,
  charts, dashboard layout, dependencies, success checklist §8,
  brief-vs-plan differences §12).
- `day-28-taxi-demand-hotspot-prediction/checkpoint-stage2-planner.md` — this file.

No other files were touched. No push to GitHub. Day 27 untouched.

## Key decisions (plan wins over brief where they differ)

- **Labor Day (Mon Sep 7, 2026): ANNOTATE, do not exclude.** Kept in
  the series, the lag-168 forecasts and the profile means; flagged
  `is_holiday = 1` for its 24 hours in `zone_hour`. Exclusion was
  rejected: it would break the contiguous 720-hour series the
  lag-168 forecast depends on, for only 24 of 552 training hours.
  Cost stated: Sep 14 seasonal-naive forecasts inherit the holiday
  dip, so Sep 14 errors are expected larger — reported separately
  in the notebook and called out in the insights summary.
- **Forecast:** seasonal naive (lag-168) primary; hour-of-week zone
  profile secondary; flat hourly-mean baseline added as a third
  reported method so the success bar is checkable from
  `metrics.csv`. Holt–Winters NOT included (would need
  `statsmodels` for one stretch method on one month of data).
  Split train Sep 1–23 (552 h), test Sep 24–30 (168 h, one week).
  MAE/RMSE + bias, top-20 zones + citywide; per-zone errors only
  where mean hourly pickups ≥ 5.
- **Hotspot:** top-10 zones by pickups per hour (map display) +
  z-score ≥ 2.0 AND pickups ≥ 50 (analysis, both conditions
  required). Zones 264/265 excluded from ranking, counted and
  reported.
- **Map:** Plotly `choropleth` (not `choropleth_mapbox`, no tile
  token) on a simplified derived GeoJSON (< 1 MB, mandatory);
  centroid bubble map is the fallback, decided on the rendered map.
  Folium NOT added; geopandas NOT added.
- **Geometry:** `pyshp` to read the shapefile + `pyproj` for CRS
  conversion (`.prj` read first, never assumed) + hand-rolled
  Douglas–Peucker in `src/geo.py`.
- **Dependencies:** shared packages pinned from the Day 27 verified
  set / scaffold (pandas 3.1.1, numpy 2.5.5, matplotlib 3.11.2,
  plotly 7.1.0, streamlit 1.67.0, requests 2.34.2, pytest 9.2.0,
  pytest-cov 7.1.0, jupyter 1.1.1, nbformat 5.11.1). NEW:
  `pyarrow` (Parquet read — missing from scaffold), `pyshp`,
  `pyproj` — coder pins each to the exact `==` version in the build
  venv that actually ran; no version guessed. NOT used:
  scikit-learn, scipy, statsmodels, folium, geopandas.
- **Window frozen:** September 2026 only; October 2026 (HTTP 403)
  must not be switched to if it appears mid-build. August 2026 is
  the fallback month only.
- **File tree:** mirrors Day 27's shape — `src/` (data_pipeline,
  geo, hotspot, forecast, sql_queries, make_charts, app),
  `notebooks/analysis.ipynb`, `tests/` (8 files incl. conftest),
  `data/processed/` (zones, zone_hour, zone_geo.json,
  hotspot_summary, forecasts, metrics, taxi_hotspots.sqlite),
  4 charts, `screenshots/dashboard.png`. `forecasts.csv` is the
  top-20 + citywide subset (3,528 rows); the SQLite `forecasts`
  table holds all zones. SQLite: counts INTEGER, rates REAL (no
  Day 27-style `*_bp` scaling needed).
- **Data-commit rule:** raw Parquet (~67 MB) + shapefile ZIP
  git-ignored; lookup CSV (12 KB), GeoJSON (< 1 MB), aggregate
  CSVs, SQLite committed; every file < 1 MB, day total < 5 MB.

## Verified numbers (reused verbatim from the researcher's probe, 2026-12-05)

- `yellow_tripdata_2026-09.parquet` — HTTP 200, 67,374,896 bytes,
  Last-Modified 2026-10-29; `PAR1` magic at both ends.
- `yellow_tripdata_2026-08.parquet` — HTTP 200, 59,043,961 bytes
  (fallback month only). `yellow_tripdata_2026-10.parquet` — HTTP 403.
- `taxi_zone_lookup.csv` — HTTP 200, 12,331 bytes, 265 zones.
- `taxi_zones.zip` — HTTP 200, 1,022,574 bytes.
- September 2026 = 720 hours; Sep 7, 2026 is a Monday (verified
  `date -d 2026-09-07`).

## Known gaps / open questions for the coder

1. Exact row count, column dtypes, download time and spillover rows
   were NOT verified by the researcher — record them in
   `data/README.md` + `data_source.json` at fetch time (§3.3).
2. The CRS in the shapefile `.prj` is unverified — read it at build
   time; if the choropleth renders in the wrong place, the
   `test_geo.py` NYC lon/lat bounding-box test must catch it.
3. `pyarrow` / `pyshp` / `pyproj` exact pinned versions are the
   coder's job (pin from the venv that actually ran; do not guess).
4. If `zone_hour.csv` exceeds 1 MB, round `zscore` to 3 decimals
   and re-check — do not drop rows to fit (§4).
5. The `forecasts` table form (one row per zone-hour with both
   predictions vs one row per method) is the pipeline's choice —
   record it in `data/README.md` and adapt the canonical queries
   if needed (§4).
6. If seasonal naive fails to beat the flat-mean baseline on
   citywide test-week MAE, the test must record the failure and the
   insights summary must state plainly that the forecast claim is
   not supported — do not hide it.

## Next role's first step (coder)

Create the venv, install the pinned deps including `pyarrow`,
fetch the September 2026 Parquet + zone lookup CSV + shapefile ZIP
(one sequential streaming download each, 3 retries), and record the
§3.3 fetch record in `data/README.md` before aggregating.
