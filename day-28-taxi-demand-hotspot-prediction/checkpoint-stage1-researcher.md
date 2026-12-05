# Checkpoint — Stage 1: Researcher (Day 28)

- **Stage:** 1 — Researcher
- **Day:** 28 — Taxi Demand Hotspot Prediction
- **Date:** 2026-12-05
- **Gate result:** PASS — research brief complete; planner may start.

## Files changed

- `day-28-taxi-demand-hotspot-prediction/research_brief.md` — scaffold template replaced
  with the verified brief (sources, exact URLs, metric definitions, fetch design, fallback).
- `day-28-taxi-demand-hotspot-prediction/checkpoint-stage1-researcher.md` — this file.

No other files were touched. No push to GitHub.

## Verified numbers (one lean probe pass, 2026-12-05)

- `yellow_tripdata_2026-09.parquet` — **HTTP 200**, 67,374,896 bytes, Last-Modified
  2026-10-29; `PAR1` magic at both ends, footer length 12,335 bytes (Range GET probe).
- `yellow_tripdata_2026-08.parquet` (fallback month) — **HTTP 200**, 59,043,961 bytes.
- `yellow_tripdata_2026-10.parquet` — **HTTP 403** (not yet published); September 2026 is
  the latest complete month.
- `taxi_zone_lookup.csv` — **HTTP 200**, 12,331 bytes, columns
  `LocationID, Borough, Zone, service_zone`, 265 zones read in full.
  (`.../misc/taxi_zones.csv` 403s — wrong filename; use `taxi_zone_lookup.csv`.)
- `taxi_zones.zip` (shapefile) — **HTTP 200**, 1,022,574 bytes, Last-Modified 2026-02-19.
  (`taxi_zones.parquet` variant 403s — use the ZIP.)
- Yellow data dictionary PDF (2025-03-18) read — 20 columns confirmed, including
  `cbd_congestion_fee`.
- TLC page itself 403s to bare `curl` HEAD (Akamai) but renders in the browser; the
  CloudFront data host is the fetch target.
- Socrata NYC Open Data assessed and rejected as primary (1,000-row paging, no verified
  current-year endpoint); monthly zone-aggregate dataset noted as cross-check only.

## Key decisions handed to the planner

- **Window:** September 2026 only (30 days, 720 hours); train Sep 1–23, test Sep 24–30.
- **Hotspot:** top-10 zones by pickups per hour (display) + z-score ≥ 2.0 with a
  ≥ 50-pickup floor (analysis).
- **Forecast:** seasonal naive (lag-168) primary; hour-of-week zone profile secondary;
  Holt–Winters only if the planner approves adding `statsmodels`. Evaluate MAE/RMSE on
  the test week, top-20 zones + citywide.
- **SQL:** `data/processed/taxi_hotspots.sqlite` with `zones`, `zone_hour`, `forecasts`,
  `metrics` tables (Day 26/27 pattern).
- **Fallback:** labelled synthetic, seed 42, only after 3 failed fetch retries.

## Known gaps / risks (planner's attention)

1. `pyarrow` is **not** in the scaffold `requirements.txt` — it must be added (pinned)
   or `pandas.read_parquet` cannot read the file.
2. Derived zone GeoJSON must be simplified to <1 MB (data-commit rule); centroid bubble
   map is the fallback if simplification fails.
3. Labor Day (Mon Sep 7, 2026) is inside the training window — planner to decide
   exclude vs. annotate.
4. Exact row count, dtypes, and spillover rows were **not** verified (coder's live fetch).
5. October 2026 data may appear mid-build — do not switch months; September is frozen.

## Next role's first step (planner)

Read `research_brief.md` §6 (risks) first, decide the `pyarrow` + map-library question
(Plotly choropleth vs. Folium) and the Labor Day handling, then write `plan.md`.
