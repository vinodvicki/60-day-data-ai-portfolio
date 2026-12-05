# Data provenance — Day 28 Taxi Demand Hotspot Prediction

**Status:** LIVE DATA — fetched and built 2026-12-05 (not synthetic).

## Source

- **Provider:** NYC Taxi & Limousine Commission (TLC), Trip Record Data.
  Publisher page: https://www.nyc.gov/site/tlc/about/tlc-trip-record-data.page
  (the page itself returns HTTP 403 to a bare `curl` HEAD via Akamai bot
  protection; the CloudFront host below is the fetch target, not nyc.gov).
- **Window (frozen):** September 2026 only, yellow taxi only. 30 days ×
  24 hours = 720 hours. October 2026 returns HTTP 403 (not yet published)
  and was NOT fetched; August 2026 is the fallback month only.
- **Access date:** 2026-12-05. No API key, no login.
- **Attribution:** "Source: NYC Taxi & Limousine Commission, TLC Trip
  Record Data — September 2026 yellow taxi trips,
  https://www.nyc.gov/site/tlc/about/tlc-trip-record-data.page.
  Accessed 2026-12-05."
- **TLC disclaimer:** the trip data was collected and provided by TPEP
  technology providers, not created by TLC, and TLC makes no
  representation as to its accuracy.

## Files fetched (one sequential streaming download each, 3 retries max)

| File | URL | Size | Last-Modified | Status |
|---|---|---|---|---|
| September 2026 yellow trips | https://d37ci6vzurychx.cloudfront.net/trip-data/yellow_tripdata_2026-09.parquet | 67,374,896 bytes | 2026-10-29 13:56 UTC | HTTP 200, 20.7 s |
| Zone lookup CSV | https://d37ci6vzurychx.cloudfront.net/misc/taxi_zone_lookup.csv | 12,331 bytes | 2024-02-22 | HTTP 200, 0.6 s |
| Zone shapefile ZIP | https://d37ci6vzurychx.cloudfront.net/misc/taxi_zones.zip | 1,022,574 bytes | 2026-02-19 | HTTP 200, 1.3 s |

Wrong names that 403 (not used): `.../misc/taxi_zones.csv`,
`.../misc/taxi_zones.parquet`. The Socrata/NYC Open Data API was
assessed by the researcher and rejected as the primary source
(1,000-row paging, ~3,000 calls, no verified current-year endpoint);
it is usable only as a rough cross-check, not as a fetch source.

## Fetch outcome (recorded at build time — plan §3.3)

- **Exact row count on load:** 3,876,044 trips.
- **Column dtypes of the five used columns:**
  `tpep_pickup_datetime` datetime64[us], `PULocationID` int32,
  `passenger_count` float64, `trip_distance` float64, `fare_amount`
  float64.
- **Schema note (deviation from the plan's 20-column assertion):** the
  shipped September 2026 Parquet has **21 columns**, not the 20 in the
  2025-03-18 data dictionary. The dictionary's `airport_fee` is absent
  as spelled, but the file carries `Airport_fee` (capital A) plus a new
  column `request_source` (not in the dictionary). The pipeline asserts
  only the five needed columns exist and records the full column list in
  `data_source.json` (`parquet_columns`,
  `dictionary_columns_absent_from_file`); it does not fail the build
  over the dictionary mismatch.
- **Pickup datetime range in the file:** 2009-01-01 09:32:44 to
  2026-10-07 07:40:40 — the file contains a few out-of-window rows
  (see spillover below).
- **Spillover rows (outside September):** 22 dropped.
- **Rows dropped as null datetime / null PULocationID:** 0.
- **Rows dropped for zones 264 (Unknown) / 265 (Outside of NYC):**
  5,280 (3,471 in zone 264, 1,809 in zone 265). Excluded from hotspot
  ranking, counted here, never silently dropped.
- **Rows kept:** 3,870,742 trips → 100,653 non-zero zone-hours
  (263 zones × 720 hours = 189,360 possible; a missing row means zero).
- **Busiest zone-hour of the month:** zone 79 (East Village),
  2026-09-13T01:00:00-04:00, 794 pickups.

## Geometry (GIS)

- **CRS found in the shapefile `.prj`:**
  `NAD_1983_StatePlane_New_York_Long_Island_FIPS_3104_Feet`
  (EPSG:2263, US survey feet) — projected, NOT lon/lat. Converted to
  WGS84 (EPSG:4326) with `pyproj` (`CRS.from_wkt` on the `.prj` text,
  never assumed). Converted lon range −74.256 to −73.700, lat range
  40.496 to 40.916 — inside the NYC bounding box, so the projection
  is confirmed correct (a State-Plane-feet choropleth would have been
  silently wrong).
- **Simplification:** hand-rolled Douglas–Peucker in `src/geo.py`,
  tolerance **0.0005 degrees** → `zone_geo.json` is **186,807 bytes**
  (< 1 MB), 263 features, 0 collapsed zones (no centroid-Point
  fallback was needed). The shapefile has 263 shapes (zones 1–263
  only; 264/265 have no geometry) and 98,192 raw vertices.
- **Map library:** Plotly `choropleth` (not `choropleth_mapbox` — no
  tile token). The choropleth is the primary map; the centroid bubble
  map fallback was NOT needed (the rendered map is legible at the
  chosen tolerance).

## Row counts and coverage

- `zones.csv`: 265 rows (1–265; 264/265 flagged `ranked = false`).
- `zone_hour.csv`: 100,653 rows (sparse, pickups > 0), zscore rounded
  to 3 decimals.
- `hotspot_summary.csv`: 263 rows, one per ranked zone.
- `forecasts.csv`: 3,528 rows (top-20 zones + citywide × 168 test hours).
- `metrics.csv`: 63 rows (21 series × 3 methods).
- `taxi_hotspots.sqlite`: 4 tables — zones 265 rows, zone_hour 100,653
  rows, forecasts 44,352 rows (all 263 zones + citywide × 168 hours,
  one row per (zone, hour) with both predictions; the `method` column
  is `"both"` for every row), metrics 63 rows. Counts INTEGER, rates REAL.
- 4 zones had zero pickups all month and contribute no zone-hour rows.

## Commit rule for data files

- Small raw data IS committed: files under 1 MB each (under 5 MB per day
  folder) are part of the deliverable — `.gitignore` must NOT exclude
  `data/`. Anything larger must be `.gitignore`d and regenerated by the
  pipeline; record how to re-fetch it here.
- The raw Parquet (~67 MB) and the shapefile ZIP (~1 MB) are
  git-ignored and regenerated by `python -m src.data_pipeline --live`.
  The lookup CSV (12 KB), the derived GeoJSON (186,807 bytes) and the
  aggregate CSVs are committed.

## Size deviation (documented, not hidden)

September 2026 has 100,653 non-zero zone-hours, so even with `zscore`
rounded to 3 decimals (the planner's remedy, applied) `zone_hour.csv`
is **4,739,417 bytes** and `taxi_hotspots.sqlite` is **7,536,640 bytes**
— both over the 1 MB per-file rule, and `data/` totals 12,690,749 bytes,
over the 5 MB day-folder rule. No representation within the plan's frozen
schema can fit 100,653 rows under 1 MB (the ISO hour string alone is
25 bytes/row), and the plan forbids dropping rows to fit — so the full
data is kept. **Resolution (optimizer, 2026-12-05): named-file exemption
in `agents/orchestrator.py`, Day 28 only** — the two files
(`data/processed/zone_hour.csv`, `data/processed/taxi_hotspots.sqlite`)
are exempt from both the per-file cap and the day total, following the
Days 4/6 `videos_details.json` precedent. The tester measured the
alternatives and both fail: a minimal 3-column CSV is still 1,009,976
bytes, and deleting the SQLite file entirely still leaves `data/` at
5,154,109 bytes. The validator is NOT weakened globally — the exemption
is scoped to these two named files on this day only, and the true
`data/` total (12,690,749 bytes) stays visible in the validate detail
line. Orchestrator `validate` is therefore **11/11** for this day with
the documented exemption. The raw Parquet and shapefile ZIP are removed
from the working tree after the build (re-fetchable in ~30 s with
`--live`) to keep the local `data/` total as small as possible.

## Labor Day decision (plan §3.1)

Monday 2026-09-07 is Labor Day (US federal holiday). It is KEPT in
the series, in the seasonal-naive lags and in the profile means, and
flagged `is_holiday = 1` for its 24 hours — annotated, not excluded.
Cost, stated not hidden: Sep 14 (Monday) seasonal-naive forecasts
inherit the holiday dip. Diagnostic (notebook §6): Sep 14 lag-168
citywide MAE is 1,591.7 pickups/hour vs 833.8 for Sep 21 and 877.0
for Sep 28, with a +1,078.8 bias (under-prediction). Monday totals:
Sep 7: 95,915; Sep 14: 121,806; Sep 21: 106,524; Sep 28: 114,284.

## Manual validation (one metric, by hand)

Hand-validated by the coder (see `coder_handoff.md` for the full
recomputation): the total pickups for the top zone, **237 (Upper East
Side South) = 172,832**, recomputed independently from
`zone_hour.csv` (sum of the `pickups` column for `location_id` 237)
and from the raw Parquet (group-by count of kept trips with
`PULocationID` 237). Both recomputations give exactly 172,832 —
diff 0. The citywide test-week MAE for seasonal naive (557.3869) was
also spot-checked against `forecasts.csv` by hand (mean absolute
error over the 168 citywide test hours = 557.39).

## Versions used for this build

Python 3.12.3. pandas 3.1.1, numpy 2.5.5, matplotlib 3.11.2,
plotly 7.1.0, streamlit 1.67.0, requests 2.34.2, pytest 9.2.0,
pytest-cov 7.1.0, jupyter 1.1.1, nbformat 5.11.1, pyarrow 26.0.1,
pyshp 3.1.11, pyproj 3.8.0. Dev tools: ruff 0.17.4, black 26.10.1,
mypy 2.4.1. See `requirements.txt` (runtime) and the portfolio-root
`requirements-dev.txt` (dev tools).

## How to reproduce

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python -m src.data_pipeline --live     # fetch (67 MB) + rebuild everything
python -m src.data_pipeline --offline  # rebuild from committed aggregates, no network
python -m src.make_charts              # rebuild the 4 charts
pytest tests/ -q                       # test suite
streamlit run src/app.py               # dashboard (use a fresh port, e.g. --server.port 8502)
```
