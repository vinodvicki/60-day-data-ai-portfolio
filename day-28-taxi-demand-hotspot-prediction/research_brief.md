# Day 28 — Taxi Demand Hotspot Prediction: Research Brief

**Status:** RESEARCH COMPLETE — verified 2026-12-05 (one lean probe pass).
**Business question:** Where and when will taxi demand spike next, so a fleet operator can
pre-position cars before the surge instead of reacting to it?
**Roadmap entry (Day 28):** "Taxi Demand Hotspot Prediction — Aggregate pickups by location
and hour to predict high-demand areas for fleet allocation. GitHub deliverable: Interactive
hotspot map and hourly forecast." Core skills: GIS, temporal analytics, SQL, prediction.

## 1. Data source — verified

### Primary source: NYC TLC Trip Record Data (yellow taxi, September 2026)

- **Publisher page:** https://www.nyc.gov/site/tlc/about/tlc-trip-record-data.page
  (fetched via browser text read 2026-12-05; the page itself returns HTTP 403 to a bare
  `curl` HEAD — Akamai bot protection — but renders fine in the browser. The data host
  below is the fetch target, not nyc.gov.)
- **Data host:** CloudFront/S3 bucket `d37ci6vzurychx.cloudfront.net`, public, **no API key,
  no login**. Files are monthly Parquet, published with roughly a two-month lag.
- **Primary file (coder fetches this one):**

  | File | URL | Size | Last-Modified | Status |
  |---|---|---|---|---|
  | September 2026 yellow trips | https://d37ci6vzurychx.cloudfront.net/trip-data/yellow_tripdata_2026-09.parquet | 67,374,896 bytes (~67 MB) | 2026-10-29 13:56 UTC | **HTTP 200** (HEAD, 2026-12-05) |

- **Latest complete month:** September 2026 is the newest available month. October 2026 is
  **not yet published** — `yellow_tripdata_2026-10.parquet` returns **HTTP 403** from
  CloudFront (missing key) as of 2026-12-05. Do not switch months mid-build if October
  appears later without a planner note (reproducibility).
- **Fallback month (only if the September fetch fails after retries):**
  `yellow_tripdata_2026-08.parquet` — HTTP 200, 59,043,961 bytes, Last-Modified
  2026-10-01. Fetch **one month only** by default; do not fetch both.
- **Format probe (2026-12-05):** Range GET bytes 0–3 returned `PAR1`; last 8 bytes
  returned footer length `0x0000302f` (12,335 bytes) + `PAR1`. File is a valid Parquet
  file. No full download was done by the researcher — the live fetch is the coder's job.

### Zone lookup (small, committed)

- **URL:** https://d37ci6vzurychx.cloudfront.net/misc/taxi_zone_lookup.csv
- **Verified:** HTTP 200, `Content-Type: text/csv`, **12,331 bytes**.
- **Columns (observed):** `LocationID`, `Borough`, `Zone`, `service_zone`.
- **Rows:** 265 zones, LocationID 1–265 (1 = Newark Airport … 263 = Yorkville West,
  264 = Unknown, 265 = Outside of NYC). Zone names were read in full from the live file
  (e.g. 132 = JFK Airport, 138 = LaGuardia Airport, 230 = Times Sq/Theatre District).
- **Note:** the shorter path `.../misc/taxi_zones.csv` returns **HTTP 403 AccessDenied** —
  use the full `taxi_zone_lookup.csv` name.

### Zone geometry (for the interactive hotspot map)

- **URL:** https://d37ci6vzurychx.cloudfront.net/misc/taxi_zones.zip
- **Verified:** HTTP 200, `Content-Type: application/x-zip-compressed`, **1,022,574 bytes**,
  Last-Modified 2026-02-19. Contains the official taxi-zone shapefile (SHP/DBF/PRJ/SHX).
- The `.../misc/taxi_zones.parquet` variant returns **HTTP 403** — use the ZIP.
- The pipeline must simplify the polygons before committing any derived GeoJSON: the
  data-commit rule is <1 MB per file, <5 MB per day folder (see §4).

### Yellow-taxi schema (official data dictionary)

- **Dictionary:** https://www.nyc.gov/assets/tlc/downloads/pdf/data_dictionary_trip_records_yellow.pdf
  ("Data Dictionary – Yellow Taxi Trip Records", dated **March 18, 2025**; read 2026-12-05).
- **Columns (from the dictionary):** `VendorID`, `tpep_pickup_datetime`,
  `tpep_dropoff_datetime`, `passenger_count`, `trip_distance`, `RatecodeID`,
  `store_and_fwd_flag`, `PULocationID`, `DOLocationID`, `payment_type`, `fare_amount`,
  `extra`, `mta_tax`, `tip_amount`, `tolls_amount`, `improvement_surcharge`,
  `total_amount`, `congestion_surcharge`, `airport_fee`, `cbd_congestion_fee`
  (congestion-pricing fee added for 2025+ data; also noted on the TLC page).
- **Only columns the pipeline needs:** `tpep_pickup_datetime`, `PULocationID`,
  `passenger_count`, `trip_distance`, `fare_amount` (the last three for context/validation
  only). There are **no latitude/longitude columns** in modern yellow-taxi data — locations
  are zone IDs only, so the map must be a **zone choropleth**, not a point map.
- **Schema-drift warning (from the TLC page):** "there may be minor changes in the near
  future to standardize the parquet schema across all years and datasets." The coder must
  assert the expected columns exist after load and fail loudly otherwise.

### Rate limits / polite use

- No documented rate limit and no key on the CloudFront host. Polite-use rule for the
  coder: **one sequential download** of the single 67 MB file, `requests` streaming with a
  timeout, **max 3 attempts with exponential backoff**, then fall back (see §4). Do not
  parallelise or hammer the host. No robots/ToS barrier was found for the data files.

### Smaller alternative sources — assessed, rejected as primary

- **NYC Open Data / Socrata API** (`data.cityofnewyork.us`): per-year yellow-taxi datasets
  exist (e.g. 2012 Yellow Taxi Trip Data, id `kerk-3eby`) with a SoQL API
  (`dev.socrata.com/foundry/data.cityofnewyork.us/pqfs-mqru` is cited in the TLC user
  guide). **Rejected:** default limit is 1,000 rows per call with `$limit`/`$offset`
  pagination and unauthenticated throttling — pulling ~3M rows would need ~3,000 paged
  calls, and no single current-year (2026) endpoint was verified. There is also a
  **monthly zone-aggregate** dataset on NYC Open Data (monthly pickup/drop-off counts by
  zone) — usable only as a rough cross-check, **not** as the fetch source, because it has
  no hourly granularity.
- **TLC sample file:** no official small sample file exists.
- **Decision:** proceed with the single 67 MB September 2026 Parquet + local aggregation.
  Size is handled by git-ignoring the raw file and committing only small derived
  aggregates (see §4). Do not re-open the Socrata question.

## 2. Fetch design (for the coder)

1. Download `yellow_tripdata_2026-09.parquet` (67 MB) to `data/raw/` (git-ignored) with
   streaming + 3 retries. Verify `PAR1` magic bytes and record the HTTP status.
2. Download `taxi_zone_lookup.csv` (12 KB) to `data/raw/` — small enough to commit.
3. Download `taxi_zones.zip` (1 MB) to `data/raw/` (git-ignored); extract shapefile in the
   pipeline, simplify geometry, write a derived zone GeoJSON to `data/processed/`
   (must be <1 MB — simplify until it is).
4. Read the Parquet **column-filtered** to the five needed columns (requires `pyarrow` —
   see risk §6), floor `tpep_pickup_datetime` to the hour, count trips per
   (`PULocationID`, hour). Expected volume: **on the order of ~3M trips** for the month
   (coder to record the exact row count after load; do not trust this estimate).
5. Write derived outputs only: `data/processed/zone_hour.csv` (≤ 265 zones × 720 hours =
   190,800 rows max, sparse), `data/processed/taxi_hotspots.sqlite` (see §3), and small
   summary CSVs. Every committed file <1 MB, day folder total <5 MB.
6. Record provenance in `data/README.md` + `data_source.json` (`synthetic: false` on live
   data; `synthetic: true`, `seed: 42` only on fallback).

### Cleaning rules (apply before aggregating)

- Keep rows with `tpep_pickup_datetime` inside **2026-09-01 00:00 – 2026-09-30 23:59
  America/New_York** (September 2026: Sep 1 = Tuesday, Sep 30 = Wednesday).
- Keep `PULocationID` 1–263. **Exclude 264 (Unknown) and 265 (Outside of NYC)** from
  hotspot ranking; count and report how many rows were dropped for this reason.
- Drop rows with null pickup datetime or null `PULocationID`. Report total dropped rows.
- **Calendar note:** Monday 2026-09-07 is Labor Day (US federal holiday) — it falls in
  the training window; expect depressed weekday demand that day and call it out in the
  analysis rather than treating it as a normal Monday.

## 3. Metric definitions (exact)

All times America/New_York. "Hour" = pickup datetime floored to the hour.

### Core aggregate

- **Hourly pickups by zone:** `pickups(z, h) = COUNT(trips with PULocationID = z and
  floor_hour(tpep_pickup_datetime) = h)`, for z in 1–263, h in the 720 hours of September
  2026. This is the single source table (`zone_hour`) everything else derives from.

### Hotspot definition (use both; the map shows the top-10, the analysis uses the z-score)

1. **Absolute hotspot (display):** for a selected hour (or hour-of-week slot), the **top 10
   zones by `pickups`** in that hour. The interactive map highlights these.
2. **Relative hotspot (analysis, primary):** for zone z and hour h, let `mean_z` and `std_z`
   be the mean and standard deviation of `pickups(z, ·)` over all 720 hours of the month.
   `zscore(z, h) = (pickups(z, h) − mean_z) / std_z`. Zone z is a **hotspot at hour h** if
   `zscore(z, h) ≥ 2.0` **and** `pickups(z, h) ≥ 50` (the count floor stops tiny zones
   from flagging on a single-trip spike). Report the share of hours each top zone spends
   in hotspot status, and the single busiest zone-hour of the month.

### Hourly forecast

- **Series:** per-zone hourly series `pickups(z, h)` (720 points), plus a citywide total
  series (sum over zones).
- **Split (backtest):** train **Sep 1–23** (552 hours), test **Sep 24–30** (168 hours =
  exactly one week, Thu–Wed). The test week contains no holiday.
- **Primary method — seasonal naive (lag-168):** forecast for hour h in the test week =
  `pickups(z, h − 168h)` (same hour of the previous week). Simple, strong baseline for
  taxi demand; needs no new dependency.
- **Secondary method — hour-of-week zone profile:** forecast = mean of `pickups(z, ·)` for
  the same hour-of-week slot across the training weeks (3 observations per slot). Report
  alongside seasonal naive so the comparison is honest.
- **Optional stretch (planner decides, only if time allows):** Holt–Winters triple
  exponential smoothing (seasonal period 168) on the top-20 zones — requires adding
  `statsmodels`; do not add it unless the planner explicitly approves.
- **Evaluation (test week, per zone and citywide):** **MAE** = mean |actual − forecast|,
  **RMSE** = sqrt(mean (actual − forecast)²). Report both for the top-20 zones by volume
  and for the citywide total, for each method. Per-zone MAE/RMSE is only reported for
  zones with mean hourly pickups ≥ 5 (below that, counts are too noisy for a meaningful
  error metric). Also report **forecast bias** (mean(actual − forecast)) to show systematic
  over/under-prediction.
- **Success bar for the forecast (planner to confirm):** seasonal naive must beat a
  flat hourly-mean baseline on test-week MAE for the citywide series; otherwise the
  "forecast" claim is not supported and the brief must say so.

### SQL deliverable (follow the Day 26/27 pattern)

- **File:** `data/processed/taxi_hotspots.sqlite` (cf. Day 26 `students.sqlite`,
  Day 27 `district_panel.sqlite` in `data/processed/`).
- **Tables:**
  - `zones` — `location_id, borough, zone, service_zone` (from the lookup CSV).
  - `zone_hour` — `location_id, hour (ISO text), pickups, dow, hour_of_day, is_weekend`.
  - `forecasts` — `location_id, hour, actual, predicted_seasonal_naive,
    predicted_profile, method` (or one row per method).
  - `metrics` — `location_id, method, mae, rmse, bias, n_test_hours`.
- The Streamlit dashboard reads from this SQLite DB (plus the small CSVs), not from the
  raw Parquet.

## 4. Synthetic-fallback parameters (labelled, seed 42)

Use **only** if the CloudFront fetch fails after 3 retries or the downloaded file fails
Parquet validation. Never mix synthetic and live rows.

- **Seed:** 42 (`numpy.random.default_rng(42)`).
- **Shape:** 265 zones × 720 hours (Sep 2026), same `zone_hour` schema as live data.
- **Zone base rates:** lognormal — a few large zones (Manhattan core, JFK 132, LaGuardia
  138, Times Sq 230, Penn Station 186) with high means, long tail of small zones; use the
  **real zone names/IDs from the lookup CSV** (public reference data).
- **Hour-of-week profile:** weekday AM peak (07:00–09:00) and PM peak (17:00–19:00),
  Friday/Saturday late-night peak (22:00–02:00), Sunday-morning trough (04:00–06:00).
- **Counts:** Poisson draws around `base_rate(z) × profile(hour_of_week)`.
- **Output:** `data/raw/yellow_tripdata_2026-09_synthetic.csv` (git-ignored) +
  `data_source.json` with `synthetic: true`, `seed: 42`, and the README/notebook must
  label every chart "synthetic fallback data" when this path is used.

## 5. Licence / attribution

- Public data, no key, no licence file shipped with the files. Attribution to use in
  `data/README.md` and the dashboard footer: *"Source: NYC Taxi & Limousine Commission,
  TLC Trip Record Data — September 2026 yellow taxi trips,
  https://www.nyc.gov/site/tlc/about/tlc-trip-record-data.page. Accessed 2026-12-05."*
- TLC disclaimer (record it, do not hide it): the trip data was collected and provided by
  TPEP technology providers, not created by TLC, and TLC makes no representation as to
  its accuracy.

## 6. Open questions / risks for the planner

1. **`pyarrow` is NOT in the scaffold `requirements.txt`** (it lists pandas/numpy/
   matplotlib/plotly/streamlit/requests/pytest/jupyter/nbformat only). `pandas.read_parquet`
   cannot read the 67 MB file without it — the planner must add a pinned `pyarrow`
   (and decide on `folium` vs. Plotly `choropleth_mapbox` for the map; Plotly is already
   pinned, so the Plotly route adds no new dependency).
2. **Committed GeoJSON size:** the derived zone GeoJSON must be <1 MB — polygon
   simplification is mandatory, not optional. If simplification destroys small-zone
   shapes, the map falls back to a centroid bubble map (lat/lon from the shapefile
   centroids) — planner to decide the fallback.
3. **Single-month window:** one month gives only 3 training observations per
   hour-of-week slot for the profile method and one test week. That is the roadmap's
   scope; a second month (Aug 2026, 59 MB) is available if the planner wants a longer
   training window, but it doubles download/processing time.
4. **Labor Day (Mon Sep 7)** sits in the training window — the planner should decide
   whether to exclude it from profile means or just annotate it.
5. **Sparse zones:** most of the 265 zones have near-zero hourly pickups; the z-score
   rule's ≥50 count floor and the ≥5 mean-pickups evaluation floor are the guards.
   The planner should confirm both floors.
6. **No GPS coordinates** in the data (zone IDs only) — no point-level map is possible;
   the "interactive hotspot map" is a zone choropleth by definition.
7. **October 2026 data may appear** while the build is running — do not switch months;
   September 2026 is the frozen window for this day.

## 7. Verification status (2026-12-05, one lean probe pass)

- [x] TLC page read (browser text fetch, crawled 2026-12-05 13:57 UTC); monthly Parquet,
  ~2-month lag, 2026 data listed through September.
- [x] `yellow_tripdata_2026-09.parquet` — HTTP 200, 67,374,896 bytes, Last-Modified
  2026-10-29; `PAR1` magic at both ends, footer length 12,335 bytes (Range GET probe).
- [x] `yellow_tripdata_2026-08.parquet` — HTTP 200, 59,043,961 bytes (fallback month).
- [x] `yellow_tripdata_2026-10.parquet` — HTTP 403 (not yet published).
- [x] `taxi_zone_lookup.csv` — HTTP 200, 12,331 bytes, columns
  `LocationID, Borough, Zone, service_zone`, 265 rows read in full.
- [x] `taxi_zones.zip` — HTTP 200, 1,022,574 bytes, Last-Modified 2026-02-19.
- [x] Yellow data dictionary PDF (2025-03-18) read — 20 columns confirmed, including
  `cbd_congestion_fee` for 2025+ data.
- [x] Socrata alternative assessed — per-year datasets + 1,000-row paging; rejected as
  primary (see §1).
- [ ] **Not verified by the researcher (coder's job):** exact row count of the September
  file, actual column dtypes on load, download time, and whether any 2026-09 rows fall
  outside September (spillover pickups). The coder records these in `data/README.md`.
- No example solutions, tutorials, or other repos' code were fetched or copied — all
  methods above are defined from the roadmap entry and the documented data sources.
