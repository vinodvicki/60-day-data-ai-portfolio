# Day 28 — Taxi Demand Hotspot Prediction: Build Plan

**Status:** FROZEN — planner, 2026-12-05.
**Source:** roadmap entry (Transport & Logistics, Phase 2, Days 16–30) +
`research_brief.md`. No extra web searches. Describe only what the
roadmap lists: aggregate pickups by location and hour to predict
high-demand areas for fleet allocation; deliverable is an interactive
hotspot map and hourly forecast. Core skills per the roadmap: GIS,
temporal analytics, SQL, prediction. Suggested data: NYC TLC trip
records; municipal open-data portals (brief §1: Socrata assessed and
rejected on documented grounds — 1,000-row paging, ~3,000 calls,
no verified current-year endpoint — do not re-open). No models,
features, or analyses beyond the roadmap entry and the brief's
definitions (§3).

## 0. Mandatory sanity check (read first)

**Rules fixed by this plan. No hotspot is ever reported without its
count floor. No forecast error is ever reported for a zone too thin
to measure. No map is ever committed over the size limit.**

Researcher's verified facts (brief §1, probes 2026-12-05):
- September 2026 yellow-taxi Parquet — **HTTP 200**,
  67,374,896 bytes, Last-Modified 2026-10-29; `PAR1` magic at both
  ends. October 2026 — **HTTP 403** (not yet published).
- Zone lookup CSV — **HTTP 200**, 12,331 bytes, 265 zones,
  LocationID 1–265. Zone shapefile ZIP — **HTTP 200**,
  1,022,574 bytes. No lat/lon columns in the data — the map is a
  zone choropleth by definition.
- September 2026: Sep 1 = Tuesday, Sep 30 = Wednesday;
  30 days × 24 hours = **720 hours**. Train Sep 1–23 = 552 hours;
  test Sep 24–30 = 168 hours (exactly one week).

| Rule | Applies to | Checked against | Result |
|---|---|---|---|
| H1 z-score hotspot needs `zscore ≥ 2.0` **and** `pickups ≥ 50` (brief §3) | hotspot flagging, per zone-hour | A single-trip spike in a near-zero zone can reach z ≥ 2.0 on a tiny std; the 50-pickup floor blocks exactly that | PASS — both conditions are required, never either alone. The floor is confirmed, not relaxed. |
| H2 per-zone forecast errors reported only where mean hourly pickups ≥ 5 (brief §3) | `metrics.csv` / `metrics` table, per-zone rows | Most of the 265 zones are near-zero hourly; MAE/RMSE on counts of 0–2 is noise, not signal | PASS — thin zones stay in `zone_hour` and in the citywide total, but get no per-zone error row. The top-20 by volume all clear the floor by construction; the coder verifies each one does and records any that does not. |
| H3 zones 264 (Unknown) and 265 (Outside of NYC) excluded from hotspot ranking | aggregation, ranking, map | 263 ranked zones (1–263) | PASS — excluded rows are counted and reported in `data/README.md`, never silently dropped. |
| H4 derived zone GeoJSON must be < 1 MB (data-commit rule) | `data/processed/zone_geo.json` | Raw shapefile ZIP is 1,022,574 bytes; unsimplified GeoJSON would exceed 1 MB | PASS only if simplified — simplification is mandatory (§3.2). Fallback is the centroid bubble map (§12 item 2). The pipeline asserts the size and fails loudly if it is over. |
| H5 one month only, September 2026 frozen | fetch, training, test | October 2026 is 403; August 2026 is the fallback month only | PASS — do not switch months if October appears mid-build (§12 item 5). |

**Check result: every rule is SAFE against the verified facts.**
The only open numbers are the ones the researcher could not verify
(exact row count, dtypes, spillover rows) — the coder records them
at fetch time in `data/README.md` (§3.3). The coder must NOT invent
any other threshold, and must NOT apply H1/H2 to hide a zone that
passes them.

## 1. Problem

Where and when will taxi demand spike next, so a fleet operator can
pre-position cars before the surge instead of reacting to it? The
questions this day answers:

1. Where are the persistent high-demand zones — which zones take the
   most pickups overall, and which zones spike hardest relative to
   their own normal level (the top-10 by volume vs the z-score
   hotspots)?
2. When does demand spike — what does the hour-of-week profile look
   like citywide and per top zone (AM / PM peaks, Friday–Saturday
   late night, Sunday-morning trough), and how much of each top
   zone's month is spent in hotspot status?
3. Can next week's hourly demand be forecast from this month alone —
   does a seasonal-naive (same hour last week) forecast beat a flat
   hourly-mean baseline, and does an hour-of-week zone profile beat
   seasonal naive, on the held-out test week Sep 24–30?
4. What should a dispatcher do with this — which zones and hours
   deserve pre-positioned cars, and where is the forecast too
   uncertain to act on (thin zones, the Labor Day distortion)?

Every hotspot carries its pickup count; every forecast error carries
its n (test hours) and its zone's mean hourly volume; the forecast
is a backtest on one month, not a production prediction.

## 2. Audience / decision-maker

A taxi fleet operator / dispatcher deciding where to pre-position
cars by zone and hour, and a transport analyst checking whether a
one-month, zone-hourly history supports an hourly forecast at all.
This is an analytics prototype on public NYC TLC data for one month
(September 2026, yellow taxi only) — a single-city, single-month
case study, not a claim about other months, other taxi types
(green taxi, FHV), or real-time dispatch. Zone names are shown only
as identifiers from the public lookup file.

## 3. Data

- Source: NYC Taxi & Limousine Commission (TLC) Trip Record Data,
  yellow taxi, September 2026. Publisher page:
  `https://www.nyc.gov/site/tlc/about/tlc-trip-record-data.page`
  (brief §1 — the page itself 403s to a bare `curl` HEAD via
  Akamai but renders in a browser; the CloudFront host below is
  the fetch target, not nyc.gov).
- **Scope — FROZEN: one month only, September 2026, yellow taxi
  only.** 30 days, 720 hours, zones 1–263 ranked. Expected volume
  on the order of ~3M trips (brief §2 — an estimate only; the
  coder records the exact row count after load and never trusts
  the estimate).
- **Files (brief §1, verified 2026-12-05 — reuse, do not re-probe):**

  | File | URL | Size | Status |
  |---|---|---|---|
  | September 2026 yellow trips | `https://d37ci6vzurychx.cloudfront.net/trip-data/yellow_tripdata_2026-09.parquet` | 67,374,896 bytes | HTTP 200, Last-Modified 2026-10-29 |
  | Zone lookup CSV | `https://d37ci6vzurychx.cloudfront.net/misc/taxi_zone_lookup.csv` | 12,331 bytes | HTTP 200 |
  | Zone shapefile ZIP | `https://d37ci6vzurychx.cloudfront.net/misc/taxi_zones.zip` | 1,022,574 bytes | HTTP 200, Last-Modified 2026-02-19 |
  | Fallback month (only if Sep fails after retries) | `.../trip-data/yellow_tripdata_2026-08.parquet` | 59,043,961 bytes | HTTP 200 |
  | October 2026 | `.../trip-data/yellow_tripdata_2026-10.parquet` | — | HTTP 403, not published — do NOT fetch |

  Wrong names that 403 — do not use them:
  `.../misc/taxi_zones.csv`, `.../misc/taxi_zones.parquet`.
- **Fetch plan:** one sequential download of the single 67 MB
  Parquet to `data/raw/` (git-ignored), `requests` streaming with
  a timeout, **max 3 attempts with exponential backoff**, then
  fall back (§3.4). Verify `PAR1` magic bytes at both ends and
  record the HTTP status. Do not parallelise or hammer the host.
  No key, no login, no documented rate limit. Download the zone
  lookup CSV (12 KB, committed) and the shapefile ZIP (1 MB,
  git-ignored) the same way. **Fetch one month only by default;
  never fetch both September and August.**
- **Column-filter at read time** — read only the five needed
  columns from the Parquet (`tpep_pickup_datetime`,
  `PULocationID`, `passenger_count`, `trip_distance`,
  `fare_amount`; the last three for context/validation only).
  Never hold the full 20-column frame longer than the load step,
  and never write a raw full dump to disk. Pipeline supports
  `--live | --offline | --use-cache`: `--live` fetches and
  rebuilds everything; `--use-cache` resumes from the committed
  aggregates without re-fetching (the raw Parquet, once
  downloaded, is the cache — re-aggregation from it needs no
  network); `--offline` rebuilds everything downstream of the
  committed processed files with no network and must not rewrite
  `data_source.json` when a live record exists.
- **Data-commit rule (AGENTS.md):** every committed file under
  1 MB, day folder total under 5 MB. The raw Parquet (~67 MB) is
  git-ignored and regenerated by the pipeline; the shapefile ZIP
  (~1 MB) is git-ignored; the lookup CSV (12 KB), the derived
  zone GeoJSON (< 1 MB after simplification), the aggregate CSVs
  and the SQLite DB are committed. `.gitignore` must NOT exclude
  `data/` as a whole — only the named large/synthetic files (§4).
- **Synthetic fallback (brief §4, seed 42) ONLY to the
  clearly-marked synthetic file, never overwriting real data:**
  trigger is the CloudFront fetch failing after 3 retries or the
  downloaded file failing Parquet validation. File
  `data/raw/yellow_tripdata_2026-09_synthetic.csv` (git-ignored),
  same `zone_hour` schema as §3.1, 265 zones × 720 hours;
  `data_source.json` records `synthetic: true` + `seed: 42`;
  README + dashboard + notebook carry a visible "synthetic
  fallback data" label on every chart. Synthetic parameters
  (brief §4, fixed here): `numpy.random.default_rng(42)`;
  lognormal zone base rates — a few large zones (Manhattan core,
  JFK 132, LaGuardia 138, Times Sq 230, Penn Station 186) with
  high means, long tail of small zones; real zone names/IDs from
  the lookup CSV; hour-of-week profile with weekday AM peak
  (07:00–09:00) and PM peak (17:00–19:00), Friday/Saturday
  late-night peak (22:00–02:00), Sunday-morning trough
  (04:00–06:00); Poisson counts around
  `base_rate(z) × profile(hour_of_week)`. Never mix synthetic and
  live rows.
- **Attribution everywhere:** "Source: NYC Taxi & Limousine
  Commission, TLC Trip Record Data — September 2026 yellow taxi
  trips, https://www.nyc.gov/site/tlc/about/tlc-trip-record-data.page.
  Accessed 2026-12-05." Plus the TLC disclaimer (brief §5): the
  trip data was collected and provided by TPEP technology
  providers, not created by TLC, and TLC makes no representation
  as to its accuracy.
- **Known gaps from the researcher (carried, not repaired here):**
  exact row count, column dtypes on load, download time, and
  spillover rows outside September were not verified — the coder
  records them (§3.3); Socrata rejected on documented grounds —
  do not re-open; no second month is fetched (§12 item 4).

### 3.1 Definitions (copied from brief §3 — the coder implements these exactly)

Unit of analysis: **zone-hour** — one row per (`PULocationID`,
floored pickup hour), at most 263 zones × 720 hours = 189,360 rows
(sparse: zones with zero pickups in an hour are omitted from
`zone_hour.csv` — a missing row means zero, stated in
`data/README.md`). All times America/New_York. "Hour" = pickup
datetime floored to the hour.

**Cleaning rules (apply before aggregating):**
- Keep rows with `tpep_pickup_datetime` inside **2026-09-01 00:00
  – 2026-09-30 23:59 America/New_York**. Rows outside September
  (spillover) are dropped and counted.
- Keep `PULocationID` 1–263. **Exclude 264 (Unknown) and 265
  (Outside of NYC)** from hotspot ranking; count and report how
  many rows were dropped for this reason (rule H3).
- Drop rows with null pickup datetime or null `PULocationID`.
  Report total dropped rows.
- **Schema assertion:** after load, assert the 20 dictionary
  columns exist (brief §1 — the dictionary is dated 2025-03-18
  and TLC warns of minor schema standardisation); fail loudly
  otherwise. The pipeline needs only the five columns in §3.
- **Labor Day — DECISION (plan, §12 item 3): ANNOTATE, do not
  exclude.** Monday 2026-09-07 is Labor Day (US federal holiday)
  and sits in the training window. It is KEPT in the series, in
  the seasonal-naive lags, and in the profile means, and flagged
  `is_holiday = 1` for its 24 hours in `zone_hour`. Rationale:
  it is only 24 of 552 training hours (4.3%); excluding it would
  break the contiguous 720-hour series the lag-168 forecast
  depends on, and would leave the Monday hour-of-week profile
  slots with 2 observations instead of 3 for no proportionate
  gain. The cost is stated, not hidden: Sep 14 (Monday) seasonal-
  naive forecasts inherit the holiday dip, so Sep 14 errors are
  expected to run larger — the notebook reports Sep 14
  separately and the insights summary calls it out. Exclusion
  was considered and rejected; annotation is the decision.

**Core aggregate:**
- **Hourly pickups by zone:** `pickups(z, h) = COUNT(trips with
  PULocationID = z and floor_hour(tpep_pickup_datetime) = h)`,
  for z in 1–263, h in the 720 hours of September 2026. This is
  the single source table (`zone_hour`) everything else derives
  from. Citywide series = sum over zones per hour.

**Hotspot definitions (use both; the map shows the top-10, the
analysis uses the z-score):**
1. **Absolute hotspot (display):** for a selected hour (or
   hour-of-week slot), the **top 10 zones by `pickups`** in that
   hour. The interactive map highlights these.
2. **Relative hotspot (analysis, primary):** for zone z and hour h,
   let `mean_z` and `std_z` be the mean and standard deviation of
   `pickups(z, ·)` over all 720 hours of the month.
   `zscore(z, h) = (pickups(z, h) − mean_z) / std_z`. Zone z is a
   **hotspot at hour h** if `zscore(z, h) ≥ 2.0` **and**
   `pickups(z, h) ≥ 50` (rule H1). Report the share of hours each
   top zone spends in hotspot status, and the single busiest
   zone-hour of the month.

**Hourly forecast (backtest):**
- **Series:** per-zone hourly series `pickups(z, h)` (720 points),
  plus a citywide total series.
- **Split:** train **Sep 1–23** (552 hours), test **Sep 24–30**
  (168 hours = exactly one week, Thu–Wed). The test week contains
  no holiday.
- **Primary — seasonal naive (lag-168):** forecast for hour h in
  the test week = `pickups(z, h − 168h)` (same hour of the previous
  week). Simple, strong baseline for taxi demand; needs no new
  dependency.
- **Secondary — hour-of-week zone profile:** forecast = mean of
  `pickups(z, ·)` for the same hour-of-week slot across the
  training weeks (3 observations per slot; Monday slots include
  Labor Day per the §3.1 decision, flagged in the notebook).
  Reported alongside seasonal naive so the comparison is honest.
- **Holt–Winters NOT included** (brief §3 optional stretch,
  §12 item 1): it would require adding `statsmodels` for one
  stretch method on one month of data; the two-method comparison
  already answers the roadmap's prediction question.
- **Evaluation (test week, per zone and citywide):** **MAE** =
  mean |actual − forecast|, **RMSE** = sqrt(mean (actual −
  forecast)²). Report both for the top-20 zones by volume and for
  the citywide total, for each method. Per-zone MAE/RMSE only for
  zones with mean hourly pickups ≥ 5 (rule H2). Also report
  **forecast bias** (mean(actual − forecast)) to show systematic
  over/under-prediction.
- **Baselines for the success bar:** (a) flat hourly-mean baseline
  — forecast = the zone's (or citywide) training mean for every
  test hour; (b) seasonal naive must beat it on test-week MAE for
  the citywide series, otherwise the "forecast" claim is not
  supported and the brief must say so (§8). The profile method is
  compared against seasonal naive, not against the flat baseline
  alone.

**SQL (roadmap core skill — this day DOES use SQL).**
- The aggregates are loaded into a SQLite database,
  `data/processed/taxi_hotspots.sqlite`, with four tables (§4).
  **Counts are stored as INTEGER pickups; rates as REAL** (no
  integer-scaling trick is needed — counts are small integers and
  the DB stays well under 1 MB; §12 item 9). The notebook runs
  five canonical SQL queries live against this database and the
  pipeline verifies the SQL results match the CSV summaries within
  tolerance (exact for counts, 0.01 for rates/means):
  1. `SELECT borough, COUNT(*) FROM zones GROUP BY borough` —
     zones per borough.
  2. `SELECT location_id, SUM(pickups) FROM zone_hour GROUP BY
     location_id ORDER BY SUM(pickups) DESC LIMIT 10` — top-10
     zones by total monthly pickups.
  3. `SELECT hour_of_day, AVG(pickups) FROM zone_hour GROUP BY
     hour_of_day` — citywide mean hourly profile by hour of day
     (note: this averages zone-hours, so the notebook also runs
     the citywide-total variant and states which one it shows).
  4. `SELECT location_id, method, mae, rmse, bias FROM metrics
     ORDER BY mae` — forecast errors by zone and method.
  5. `SELECT location_id, COUNT(*) FROM zone_hour WHERE
     zscore >= 2.0 AND pickups >= 50 GROUP BY location_id ORDER BY
     COUNT(*) DESC LIMIT 10` — hotspot hours per zone, top 10.
- The DB is committed (must stay under 1 MB). The app reads the
  SQLite DB (plus the small CSVs and the GeoJSON), not the raw
  Parquet. No other storage format is used.

### 3.2 Geometry (GIS — roadmap core skill)

- **Input:** the official shapefile from `taxi_zones.zip`
  (SHP/DBF/PRJ/SHX). Read with `pyshp` (`shapefile` package) —
  a small, single-purpose reader; `geopandas` is NOT added (heavy
  for one shapefile). The coder reads the `.prj` first: if the
  shapefile is projected (the TLC file ships in a New York State
  Plane projection), convert coordinates to WGS84 lon/lat with
  `pyproj`; if it is already geographic, use the coordinates
  as-is. The CRS found and the conversion applied are recorded in
  `data/README.md` — never assumed, never silently skipped.
- **Simplification (mandatory, rule H4):** simplify polygons with
  a Douglas–Peucker implementation in `src/geo.py` (pure
  NumPy, no new geometry dependency), increasing the tolerance
  until `zone_geo.json` is under 1 MB, and record the final
  tolerance in `data/README.md`. Every zone 1–263 must still be
  present as a feature with its `LocationID`; a zone whose
  geometry collapses at the chosen tolerance keeps a point
  (its centroid) instead of disappearing.
- **Fallback — centroid bubble map (§12 item 2):** if
  simplification destroys small-zone shapes (visually unreadable
  or topologically broken on the test render), the map falls back
  to a centroid bubble map — one bubble per zone at its shapefile
  centroid, sized by pickups. The fallback is decided by the
  coder on the rendered map, recorded in `plan` terms in
  `data/README.md`, and the choropleth stays the primary map.
- **Map library — Plotly, not Folium (§12 item 6):** Plotly is
  already pinned, so `plotly.express.choropleth` (not
  `choropleth_mapbox` — no map tile token, no external tile
  dependency) on the derived GeoJSON adds no new dependency and
  keeps the dashboard self-contained. Folium is NOT added.

### 3.3 Coder's fetch record (unverified by the researcher — record at build time)

The coder records in `data/README.md` (and the matching fields in
`data_source.json`): exact row count of the September Parquet on
load; column dtypes of the five used columns; download time and
HTTP status; rows dropped as null datetime / null `PULocationID`;
rows dropped for zones 264/265; rows dropped as outside-September
spillover; rows kept; the CRS found in the shapefile `.prj` and
the conversion applied; the simplification tolerance and final
`zone_geo.json` size; the busiest zone-hour of the month. None of
these numbers is estimated in advance anywhere in this plan.

## 4. File tree (exact)

```
day-28-taxi-demand-hotspot-prediction/
├── README.md  requirements.txt  .gitignore  LICENSE  pyproject.toml
├── .pre-commit-config.yaml
├── research_brief.md  plan.md
├── checkpoint-stage1-researcher.md  checkpoint-stage2-planner.md
├── checkpoint-stage3-coder.md  checkpoint-stage4-tester.md
├── checkpoint-stage5-optimizer.md  checkpoint-stage6-publisher.md
├── coder_handoff.md  test_report.md  optimizer_handoff.md
├── publisher_handoff.md
├── data/
│   ├── README.md
│   ├── data_source.json
│   ├── raw/
│   │   ├── yellow_tripdata_2026-09.parquet  (git-ignored, ~67 MB)
│   │   ├── taxi_zone_lookup.csv            (COMMITTED, 12 KB)
│   │   ├── taxi_zones.zip                  (git-ignored, ~1 MB)
│   │   └── (only if the CloudFront fetch fails:
│   │        yellow_tripdata_2026-09_synthetic.csv,
│   │        git-ignored, seed 42, clearly labelled)
│   └── processed/
│       ├── zones.csv
│       ├── zone_hour.csv
│       ├── zone_geo.json
│       ├── hotspot_summary.csv
│       ├── forecasts.csv
│       ├── metrics.csv
│       └── taxi_hotspots.sqlite
├── notebooks/analysis.ipynb
├── src/
│   ├── __init__.py
│   ├── data_pipeline.py
│   ├── geo.py
│   ├── hotspot.py
│   ├── forecast.py
│   ├── sql_queries.py
│   ├── make_charts.py
│   └── app.py
├── outputs/
│   ├── insights_summary.md
│   └── charts/
│       ├── 01_hotspot_map.png
│       ├── 02_hourly_profile.png
│       ├── 03_top_zones.png
│       └── 04_forecast.png
├── screenshots/dashboard.png
└── tests/
    ├── conftest.py
    ├── test_pipeline.py
    ├── test_geo.py
    ├── test_hotspot.py
    ├── test_forecast.py
    ├── test_sql.py
    ├── test_make_charts.py
    └── test_smoke.py
```

**FROZEN processed-file list:** `zones.csv` + `zone_hour.csv` +
`zone_geo.json` + `hotspot_summary.csv` + `forecasts.csv` +
`metrics.csv` + `taxi_hotspots.sqlite` + `data/data_source.json`
are the complete processed set. No file is added after the first
pipeline run — if a chart or the app needs a number, it reads one
of these files. The pipeline writes the aggregates + the DB +
`data_source.json` on `--live`; `hotspot.py` / `forecast.py` write
their CSVs from `zone_hour.csv` (they need no network, so
`--offline` rebuilds them from the committed aggregates).

- `data/processed/zones.csv` — one row per zone, 265 rows
  (1–265, including 264/265 for reference, flagged
  `ranked = false` for those two). Columns (exact order):
  `location_id, borough, zone, service_zone, ranked`. From the
  lookup CSV verbatim; zone names are never edited.
- `data/processed/zone_hour.csv` — one row per zone-hour with
  pickups > 0 (sparse; a missing row means zero), z in 1–263,
  h in the 720 hours of September 2026. Columns (exact order):
  `location_id, hour, pickups, dow, hour_of_day, is_weekend,
  is_holiday, zscore`. `hour` is ISO text
  (`2026-09-01T00:00:00-04:00`); `dow` is 0=Monday … 6=Sunday;
  `is_weekend` is 1 for Sat/Sun; `is_holiday` is 1 only for
  2026-09-07 (Labor Day); `zscore` is the zone's z-score for
  that hour (computed over all 720 hours, zeros included).
  Expected rows: well under the 189,360 maximum; the coder
  records the actual count. Must stay under 1 MB (the pipeline
  asserts this; if it exceeds it, store `zscore` rounded to 3
  decimals and re-check — do not drop rows to fit).
- `data/processed/zone_geo.json` — derived GeoJSON, one feature
  per zone 1–263, properties `LocationID, borough, zone`.
  Simplified per §3.2. Must stay under 1 MB (the pipeline
  asserts this).
- `data/processed/hotspot_summary.csv` — one row per ranked zone
  (263 rows). Columns (exact order): `location_id, borough,
  zone, total_pickups, mean_hourly_pickups, std_hourly_pickups,
  max_hourly_pickups, busiest_hour, hotspot_hours,
  hotspot_share_pct, rank_total`. `hotspot_hours` = count of
  hours with z-score ≥ 2.0 and pickups ≥ 50; `hotspot_share_pct`
  = `hotspot_hours / 720 × 100`; `busiest_hour` is the ISO hour
  of the zone's max; `rank_total` is 1 = most pickups overall.
  Sorted by `rank_total` with `kind="stable"` (§11 rule 4).
- `data/processed/forecasts.csv` — test-week forecasts for the
  top-20 zones by volume + the citywide total only (21 series ×
  168 hours = 3,528 rows). Columns (exact order):
  `location_id, hour, actual, predicted_seasonal_naive,
  predicted_profile`. `location_id` is `CITYWIDE` for the
  citywide series. The full per-zone test-week forecasts live in
  the SQLite `forecasts` table only (§4, below) — the CSV is the
  readable subset, so it stays small.
- `data/processed/metrics.csv` — one row per (series, method).
  Columns (exact order): `location_id, method, mae, rmse, bias,
  n_test_hours, mean_hourly_pickups`. Series: top-20 zones +
  citywide (21); methods: `seasonal_naive`, `profile`,
  `flat_mean` (the baseline — included so the success bar in §8
  is checkable from the CSV alone). 63 rows. Per-zone rows only
  where mean hourly pickups ≥ 5 (rule H2); the top-20 all clear
  it by construction — the coder verifies this.
- `data/processed/taxi_hotspots.sqlite` — four tables:
  `zones(location_id INTEGER PRIMARY KEY, borough TEXT, zone
  TEXT, service_zone TEXT, ranked INTEGER)` (265 rows);
  `zone_hour(location_id INTEGER, hour TEXT, pickups INTEGER,
  dow INTEGER, hour_of_day INTEGER, is_weekend INTEGER,
  is_holiday INTEGER, zscore REAL)` (same rows as
  `zone_hour.csv`); `forecasts(location_id TEXT, hour TEXT,
  actual INTEGER, predicted_seasonal_naive REAL,
  predicted_profile REAL, method TEXT)` — one row per (zone,
  hour, method) for the test week, all 263 zones + citywide
  (or one row per method — the pipeline fixes one form and
  records it in `data/README.md`; the canonical queries in
  §3.1 assume one row per (zone, hour) with both predictions
  present — if the pipeline chooses one-row-per-method, the
  queries are adapted and the change noted in `data/README.md`);
  `metrics(location_id TEXT, method TEXT, mae REAL, rmse REAL,
  bias REAL, n_test_hours INTEGER)` (same rows as
  `metrics.csv`). Must stay under 1 MB (the pipeline asserts
  this).
- `data/data_source.json` — source, publisher page, the three
  file URLs + sizes + Last-Modified dates, the fallback-month URL,
  the October-403 note, access date 2026-12-05, fetch record
  (§3.3: exact row count, dropped-row counts, download status),
  `synthetic: false` (or `synthetic: true` + `seed: 42` when the
  synthetic fallback is used), simplification tolerance and
  `zone_geo.json` size.

**No serialized model file** is committed: both forecast methods
are arithmetic on the committed aggregates (lag-168 lookup and
hour-of-week means), so the metrics are always reproducible from
the committed data. No model file exists to commit.

## 5. Per-file responsibilities

- `src/data_pipeline.py` — live fetch (one sequential streaming
  download, 3 attempts with exponential backoff, `PAR1` magic
  verification, HTTP status recorded; zone lookup CSV + shapefile
  ZIP the same way); column-filtered Parquet read (five columns,
  §3 — requires `pyarrow`, §5); cleaning rules (§3.1: September
  window, zones 1–263, null drops, schema assertion, dropped-row
  counts); floor to hour and count to `zone_hour`; write
  `zones.csv`, `zone_hour.csv`, `zone_geo.json` (via `geo.py`),
  the SQLite DB (integer counts, §4) + run the 5 canonical SQL
  queries and verify them against the CSV summaries within
  tolerance; write `hotspot_summary.csv` (via `hotspot.py`),
  `forecasts.csv` + `metrics.csv` (via `forecast.py`) +
  `data_source.json`; synthetic fallback writes
  `data/raw/yellow_tripdata_2026-09_synthetic.csv` only, never
  overwriting real data. CLI: `--live | --offline | --use-cache`.
  No network in `--offline`. Offline run must not rewrite
  `data_source.json` when a live record exists and must reproduce
  the downstream processed files from the committed aggregates
  (byte-identical for deterministic CSVs; tolerance-based for
  forecast CSVs and content-based for the SQLite DB — §11).
  `def fetch_file(url: str, dest: Path, attempts: int = 3) -> dict`
  `def load_trips(parquet_path: Path) -> pd.DataFrame`
  `def build_zone_hour(df: pd.DataFrame) -> pd.DataFrame`
  `def build_sqlite(zone_hour: pd.DataFrame, zones: pd.DataFrame, forecasts: pd.DataFrame, metrics: pd.DataFrame, db_path: Path) -> None`
  `def main() -> None` (argparse for the three modes).
- `src/geo.py` — pure functions; no I/O except through explicit
  arguments:
  `def read_zones_shapefile(zip_path: Path) -> tuple[list[dict], str]`
  (polygons + the CRS string read from the `.prj`);
  `def to_wgs84(coords: list, crs: str) -> list`
  (pyproj conversion when the CRS is projected, identity when
  already geographic);
  `def douglas_peucker(points: list, tolerance: float) -> list`
  (pure-NumPy simplification);
  `def simplify_geometry(polygons: list, tolerance: float) -> list`
  `def zone_centroids(polygons: list) -> dict[int, tuple[float, float]]`
  (centroid fallback for the bubble map);
  `def build_geojson(polygons: list, zones: pd.DataFrame) -> dict`
  (one feature per zone 1–263, properties `LocationID, borough,
  zone`). The simplification tolerance is tuned by the pipeline
  until the serialised GeoJSON is under 1 MB (§3.2).
- `src/hotspot.py` — pure functions; no I/O except through
  explicit arguments:
  `def zone_stats(zone_hour: pd.DataFrame) -> pd.DataFrame`
  (per-zone mean/std/max/total over all 720 hours, zeros
  included — the caller supplies the full 263 × 720 grid);
  `def zscore(pickups: pd.Series) -> pd.Series`
  (`(x − mean) / std` per zone; std = 0 → z-score 0, never NaN);
  `def flag_hotspots(zone_hour: pd.DataFrame) -> pd.DataFrame`
  (hotspot where z-score ≥ 2.0 and pickups ≥ 50 — rule H1);
  `def top_zones(summary: pd.DataFrame, n: int = 10) -> pd.DataFrame`
  (top-n by total pickups, stable sort with `location_id`
  tie-breaker);
  `def hotspot_summary(zone_hour: pd.DataFrame) -> pd.DataFrame`
  (the §4 `hotspot_summary.csv` table, 263 rows).
  Every function returns a value on valid input and raises only
  on a genuinely empty frame.
- `src/forecast.py` — pure functions; no I/O except through
  explicit arguments:
  `def split_train_test(zone_hour: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]`
  (train Sep 1–23, test Sep 24–30);
  `def seasonal_naive(train: pd.DataFrame, test_hours: pd.DatetimeIndex) -> pd.DataFrame`
  (lag-168 lookup per zone);
  `def hour_of_week_profile(train: pd.DataFrame) -> pd.DataFrame`
  (mean per (zone, dow, hour_of_day) over training weeks);
  `def flat_mean_baseline(train: pd.DataFrame) -> pd.DataFrame`
  (per-zone training mean, the success-bar baseline);
  `def evaluate(actual: pd.Series, predicted: pd.Series) -> dict`
  (MAE, RMSE, bias, n);
  `def forecast_all(zone_hour: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]`
  (test-week forecasts for all zones + citywide, and the metrics
  table; per-zone metric rows only where mean hourly pickups ≥ 5
  — rule H2). No model file is written; both methods are
  arithmetic on the aggregates.
- `src/sql_queries.py` — the 5 canonical SQL queries from §3.1
  as string constants (`SQL_ZONES_BY_BOROUGH`,
  `SQL_TOP_ZONES`, `SQL_HOURLY_PROFILE`, `SQL_FORECAST_METRICS`,
  `SQL_HOTSPOT_HOURS`) +
  `def run_queries(db_path: Path) -> dict[str, pd.DataFrame]`.
  No other SQL is written anywhere — the notebook and the tests
  import these constants.
- `src/make_charts.py` — draws the 4 charts from processed CSVs
  (+ the GeoJSON for chart 01) only, to scale, legible, 1280 px
  wide. Every rate/count is shown with its n. `def main() -> None`.
- `src/app.py` — Streamlit hotspot dashboard: reads the SQLite DB
  + processed CSVs + `zone_geo.json` only — never the live API,
  never a raw file. Layout (§5.1): header, controls, KPI row,
  interactive hotspot map, hourly forecast panel, top-zones panel,
  methodology and limitations panel (always visible), footer
  attribution; visible "synthetic fallback data" label if
  `data_source.json` says so.
- `notebooks/analysis.ipynb` — reads processed CSVs + the SQLite
  DB (SQL section only) + `zone_geo.json` (map section only);
  reproduces the headline numbers and the 4 charts inline; runs
  the §3.1 consistency checks (zone-hour row counts sum to the
  `data_source.json` kept-row count; SQL results match the CSV
  summaries within tolerance; top-10 recomputed from
  `zone_hour.csv`; forecast metrics recomputed from
  `forecasts.csv` within tolerance; Sep 14 reported separately
  per the Labor Day decision); `_find_root()` from the notebook
  file location (Day 1 lesson); also executable from a copy
  without `data/raw/` (it never touches raw).
- `tests/conftest.py` — sys.path bootstrap (Day 17 fix: adds the
  day folder to `sys.path` so `src.*` imports resolve) + a small
  seeded synthetic fixture (test-only, clearly labelled; never
  written to `data/`).
- `tests/test_pipeline.py` — fetch record (`data_source.json`
  fields present; synthetic flag honest); cleaning (no zone 264/265
  in `zone_hour.csv`; no hour outside September; no null
  `location_id`/`hour`); zone-hour shape (hours exactly the 720 of
  September 2026; `is_holiday` is 1 only on 2026-09-07);
  dropped-row counts in `data/README.md` match
  `data_source.json`; offline rebuild (byte-identical for
  deterministic CSVs; tolerance-based for forecast CSVs;
  content-based for the SQLite DB — §11); `data_source.json` not
  clobbered by an offline run; `zone_geo.json` under 1 MB with
  all 263 zones present.
- `tests/test_geo.py` — simplification reduces the vertex count
  and keeps all 263 zones; a zone whose geometry collapses keeps
  a centroid point; centroids lie inside the NYC lon/lat bounding
  box; Douglas–Peucker on a toy polygon (straight line collapses
  to endpoints; a spike survives at small tolerance); GeoJSON
  properties carry `LocationID, borough, zone`.
- `tests/test_hotspot.py` — z-score on a toy series vs
  hand-computed values (std = 0 → 0, never NaN); hotspot flag
  needs BOTH conditions (z ≥ 2.0 with pickups 49 → not a
  hotspot; z 1.9 with pickups 500 → not a hotspot); top-10 is by
  total pickups with a stable tie-breaker; hotspot share =
  hotspot_hours / 720; busiest zone-hour matches the max row.
- `tests/test_forecast.py` — split is Sep 1–23 train / Sep 24–30
  test (168 test hours, no holiday in test); seasonal naive equals
  the lag-168 value on a toy series; profile forecast equals the
  training hour-of-week mean; flat baseline is constant per zone;
  MAE/RMSE/bias vs hand-computed values; metrics in [0, ∞),
  bias signed; no per-zone metric row for a zone with mean hourly
  pickups < 5; seasonal naive beats flat-mean MAE citywide on the
  real test week (the §8 success bar — if it fails, the test
  records the failure and the insights summary must say the
  forecast claim is not supported, not hide it); deterministic
  re-run (same metrics on repeat, within tolerance).
- `tests/test_sql.py` — DB exists, the four tables have the frozen
  columns and the expected row counts; each canonical query
  returns the expected shape; SQL top-10 matches
  `hotspot_summary.csv` exactly; SQL hotspot hours match
  `hotspot_summary.csv` exactly; SQL forecast metrics match
  `metrics.csv` within 0.01.
- `tests/test_make_charts.py` — charts render from the processed
  CSVs (+ GeoJSON for chart 01) (files exist, non-empty, PNG
  headers valid).
- `tests/test_smoke.py` — README embeds the 4 charts + dashboard
  preview + the attribution line, all referenced files exist,
  no secrets in tree.
- `requirements.txt` — pinned at optimizer time to the
  venv-verified versions (§5). **pyarrow, pyshp and pyproj are new
  this day** — pyarrow is the Parquet reader the roadmap's NYC
  TLC source requires; pyshp + pyproj are the shapefile/CRS
  pair for the roadmap's GIS skill (§12 items 6–7). plotly is
  USED this day (the choropleth, §3.2) — it stays from the
  scaffold's Day 1 list. scikit-learn, scipy and statsmodels are
  NOT used this day (no ML library is needed: both forecast
  methods are arithmetic on aggregates) — they are NOT in the
  requirements.
  `src/requirements.txt` already forwards to it for Streamlit
  Cloud; do not list versions twice.

### 5.1 Streamlit dashboard layout (hotspot dashboard)

- **Header:** title, scope statement ("September 2026, yellow taxi
  only, zones 1–263 — a single-month, single-city case study, not
  a claim about other months or taxi types"), access date, and the
  §3 attribution line.
- **Controls (sidebar):** hour-of-week selector (day of week +
  hour slider, default the busiest hour of the month); borough
  multi-select (default all); top-N selector for the map highlight
  (default 10); forecast method toggle (seasonal naive / profile);
  zone selector for the forecast panel (default the top zone by
  volume).
- **KPI row:** total September pickups (n), ranked zones (263),
  busiest zone-hour (zone + hour + pickups), share of zone-hours
  in hotspot status, citywide test-week MAE for each method.
- **Hotspot map panel:** Plotly choropleth of pickups for the
  selected hour on `zone_geo.json`, top-10 zones highlighted, hover
  showing zone, borough, pickups, z-score and hotspot flag; the
  Labor Day annotation printed beside the hour selector when the
  selected slot is a Monday.
- **Hourly forecast panel:** chart 04 (test-week actual vs both
  forecasts for the selected zone + citywide toggle) with the
  MAE/RMSE/bias table for the top-20 zones and citywide; the
  flat-mean baseline shown beside seasonal naive so the success
  bar is visible.
- **Top-zones panel:** chart 03 (top-10 by total pickups +
  hotspot share) with the busiest zone-hour called out.
- **Methodology and limitations panel:** zone-hour definition,
  the two hotspot rules with both floors, the train/test split,
  the Labor Day decision (§3.1), the one-month limit, the
  no-GPS / choropleth-only note, always visible (not behind a
  collapsed section).
- **Footer:** the §3 attribution line + TLC disclaimer; visible
  "synthetic fallback data" label if `data_source.json` says so.

### 5.2 Notebook structure (`notebooks/analysis.ipynb`)

1. Setup + `_find_root()` (Day 1 lesson) + load the processed
   CSVs + SQLite DB + GeoJSON (never raw, never the live API).
2. Data: the TLC source, the three file URLs, the fetch record
   (§3.3), the cleaning counts, the Socrata rejection, the CRS
   and simplification record.
3. Descriptive: citywide hourly profile, top-10 zones, hotspot
   hours per zone, busiest zone-hour of the month.
4. Hotspots: z-score definition with both floors, hotspot share
   per top zone, map section (choropleth for the busiest hour).
5. SQL: the 5 canonical queries run live against
   `taxi_hotspots.sqlite`, verified against the CSV summaries
   within tolerance.
6. Forecast: train/test split, both methods + flat baseline,
   test-week MAE/RMSE/bias for the top-20 + citywide, Sep 14
   reported separately (Labor Day decision).
7. Findings + limitations + consistency checks.

## 6. Charts (4, all embedded in the day README Visuals section at build time)

1. `01_hotspot_map.png` — zone choropleth of pickups for the
   busiest hour of the month on `zone_geo.json`, top-10 zones
   outlined/highlighted, with the hour, the zone count (263) and
   the busiest zone's pickup count annotated. (If the §3.2
   fallback applies, this chart is the centroid bubble map instead
   and is labelled as such.)
2. `02_hourly_profile.png` — two panels: (a) citywide total
   pickups by hour of day, split weekday vs weekend; (b)
   hour-of-week heatmap (7 days × 24 hours) of citywide mean
   pickups — the AM/PM peaks, the Friday–Saturday late-night peak
   and the Sunday-morning trough visible, with Labor Day (Mon
   Sep 7) annotated.
3. `03_top_zones.png` — horizontal bar of the top-10 zones by
   total September pickups, with each zone's hotspot share (% of
   720 hours in hotspot status) annotated beside its bar and its
   n (total pickups) on the axis.
4. `04_forecast.png` — two panels: (a) test-week (Sep 24–30)
   citywide actual vs seasonal-naive vs profile forecasts, hourly,
   with the flat-mean baseline as a faint line; (b) per-zone MAE
   bars for the top-10 zones by volume, seasonal naive vs profile
   — MAE/RMSE annotated, n = 168 test hours stated.

## 7. Insights brief (outputs/insights_summary.md)

One short brief: the September 2026 / ~3M-trip (coder's exact count)
/ 263-zone / 720-hour counts; the top-10 zones and the busiest
zone-hour; the hotspot-share table for the top zones; the hourly
profile shape (peaks and trough); the forecast results (MAE/RMSE/
bias for both methods, top-20 + citywide, test week, n = 168) and
whether seasonal naive beat the flat-mean baseline; plus
**3 findings** (e.g. where the persistent hotspots are and when they
spike; what the hour-of-week profile says about pre-positioning;
which forecast method wins and by how much) and **1 actionable
recommendation** (e.g. which zones and hour windows a dispatcher
should pre-position cars in first, given what the forecast can and
cannot prove). Every number traceable to `zone_hour.csv` /
`hotspot_summary.csv` / `forecasts.csv` / `metrics.csv` /
`taxi_hotspots.sqlite`. One line notes the Labor Day decision and
the Sep 14 effect, and one line notes the one-month limit.
Limitations disclosed in full: one month only, yellow taxi only,
no GPS (zone choropleth only), thin zones excluded from per-zone
errors, the forecast is a one-week backtest not a live prediction,
Labor Day sits in training, and the TLC accuracy disclaimer.

## 8. Success criteria checklist (from the roadmap — all must pass)

- [ ] Problem statement + audience written (README)
- [ ] Data provenance documented (data/README.md, incl. the three
      file URLs + sizes + Last-Modified dates, the fallback-month
      URL, the October-403 note, the access date, the §3.3 fetch
      record, the dropped-row counts, the CRS + simplification
      record, and the Socrata rejection)
- [ ] 2+ labelled charts produced (4 produced)
- [ ] 3 findings + 1 actionable recommendation
      (outputs/insights_summary.md)
- [ ] README with setup instructions, sample outputs, limitations
- [ ] No credentials in the repo; no huge files committed (every
      file under 1 MB, day total under 5 MB, per plan §3/§4;
      SQLite under 1 MB; raw Parquet and shapefile ZIP
      git-ignored, never committed)
- [ ] One metric manually validated and recorded (tester
      hand-checks one figure — e.g. the total pickups for one
      top zone, or the citywide test-week MAE — from the committed
      CSVs, recomputed by hand and recorded in `test_report.md`)
- [ ] Pipeline runs end-to-end from a clean checkout (`--live`
      fetches and rebuilds; `--offline` replays from the
      committed aggregates, byte-identical for deterministic files)
- [ ] Notebook runs top-to-bottom without errors (reads processed
      CSVs + SQLite + GeoJSON only; also executable from a copy
      without `data/raw/`)
- [ ] SQL queries run against the committed SQLite DB and match
      the CSV summaries within tolerance (5 canonical queries,
      §3.1); forecast reported with MAE/RMSE/bias and n, never an
      error without its zone's mean volume; hotspot rules enforced
      exactly as specified (§0: H1–H5); seasonal naive beats the
      flat-mean baseline on citywide test-week MAE, or the failure
      is stated plainly (§3.1, §7)
- [ ] Interactive hotspot map + hourly forecast delivered (the
      roadmap's GitHub deliverable — Plotly choropleth + forecast
      panel in the Streamlit app, §5.1)
- [ ] Limitations disclosed on every surface (README, insights
      summary, notebook, dashboard — §7)

## 9. Risks & mitigations

- The 67 MB Parquet needs `pyarrow` and it is missing from the
  scaffold `requirements.txt` → the plan adds it pinned (§5);
  the coder verifies the exact version in the build venv and the
  pipeline fails loudly if `read_parquet` is unavailable.
- The TLC page 403s to bare `curl` (Akamai) → the CloudFront host
  is the fetch target, not nyc.gov; a 403 on the Parquet itself
  after 3 retries triggers the synthetic fallback, never a
  re-probe of the publisher page.
- October 2026 may appear mid-build → September is frozen (§0 H5);
  do not switch months.
- Derived GeoJSON could exceed 1 MB → simplification is mandatory
  with a pipeline size assertion (§3.2); the centroid bubble map
  is the fallback, decided on the rendered map.
- The shapefile CRS is not WGS84 until checked → the coder reads
  the `.prj` and converts with `pyproj` (§3.2); the CRS is
  recorded, never assumed. A choropleth drawn in State Plane
  feet would be silently wrong — the test in `test_geo.py` pins
  the NYC lon/lat bounding box.
- Labor Day depresses one training Monday → annotated, kept in
  training, Sep 14 reported separately (§3.1); the distortion is
  stated, not smoothed away.
- Sparse zones would produce meaningless per-zone errors → rule
  H2 (mean ≥ 5) gates the metric rows; the ≥50 hotspot floor
  (rule H1) gates the flags.
- One month gives only 3 training observations per hour-of-week
  slot for the profile method and one test week → that is the
  roadmap's scope; the profile method is reported as the weaker,
  noisier secondary, and no second month is fetched (§12 item 4).
- A forecast that cannot beat a flat mean would be oversold →
  the success bar (§8) is a test, and failure must be stated
  plainly in the insights summary, not hidden.
- Day 27 is fully live (head f934115) — do NOT touch it. The
  Day 25 coverage mismatch (81.02% vs 81.11%) stays open — do
  NOT bundle a fix into Day 28.

## 10. Build order

researcher (done) → planner (this file) → coder (venv, pipeline,
geo, hotspot, forecast, SQL, charts, app, notebook, tests, gates)
→ tester (independent re-verification + smoke + hand-validation)
→ optimizer (gaps only, re-run gates) → publisher (stage PNGs
first, then text push — STAGING ONLY in this run, no GitHub writes).

## 11. Quality gates the coder must pass (before handoff)

- `black --check` + `ruff check` clean (from inside the day folder).
- `mypy src tests` clean — run from inside the day folder,
  strict-by-default (`disallow_untyped_defs = true` in
  `pyproject.toml`); do NOT run mypy from inside `src/` and do NOT set
  `mypy_path = "src"` (AGENTS.md mypy rule).
- `pytest --cov=src` passes with coverage at/above the threshold of
  **30** (CHANGELOG.md "Coverage" section: lowest published day, Day 08,
  measures 34.94%, rounded down to the nearest 5 → 30; a floor, not a
  target). Invoke as `--cov=src --cov-fail-under=30`. Run from the day
  folder **AND** from the repo root (Day 17 lesson: the orchestrator's
  `validate` re-runs pytest from the repo root).
- Notebook runs top-to-bottom with `nbconvert` exit 0, 0 error cells —
  and also from a copy without `data/raw/` (it never touches raw).
- Streamlit smoke: fresh port **8502+** (never 8501), HTTP 200 on `/`
  and on `/_stcore/health`, real full-page screenshot to
  `screenshots/dashboard.png` (Day 10 tall-viewport method —
  `~/workspace/day24_shot.py` pattern, adapted for this day's
  wait text; keep any run script under `~/workspace/`, not /tmp),
  server killed + port verified free.
- Orchestrator `validate` **11/11** from inside the day folder.
- `tests/conftest.py` adds the day folder to `sys.path` (Day 17 fix).
- Chart images must be EMBEDDED in the README Visuals section at build
  time (not linked to an external host).
- `.gitignore` must NOT exclude `data/` — only
  `data/raw/yellow_tripdata_2026-09.parquet`,
  `data/raw/taxi_zones.zip` and
  `data/raw/yellow_tripdata_2026-09_synthetic.csv` are git-ignored
  (adapt the scaffold `.gitignore`, which names
  `*_synthetic.json`); the lookup CSV `data/raw/taxi_zone_lookup.csv`
  IS committed. Diff `.gitignore` against this plan before sign-off
  (Day 1 lesson).
- **Coverage is pinned to ONE figure everywhere in this day's docs**
  (Day 25 lesson: the 81.02% vs 81.11% mismatch is still an open
  separate item — do not bundle it; this day's README, test report
  and insights summary all carry the same single coverage number
  the tester measures).
- **Day 26/27 CI-flake lessons, applied as test rules (not optional):**
  1. **SQLite compared by CONTENT, never md5 bytes** — same
     tables, same schema (column names, declared types, not-null
     and primary-key flags, in order), same row count, same
     per-column value multiset; exact for INTEGER/TEXT columns.
     SQLite stamps the writing library's version at header
     offset 96–99 on every write, and the runner's system
     libsqlite3 cannot be pinned — byte identity across machines
     is not a property the pipeline can promise (Day 26 stage 8:
     committed file stamped 3045001, CI rebuild 3046001, same
     content, different md5).
  2. **Forecast CSVs tolerance-based, never byte-exact** —
     `forecasts.csv` and `metrics.csv` (and any file carrying
     model/forecast output) are compared within tolerance in the
     offline-rebuild test. Deterministic CSVs (`zones.csv`,
     `zone_hour.csv`, `hotspot_summary.csv`) stay byte-exact. Use
     the Day 26 micro-unit rule (integer micro-units, diff ≤ 1)
     for probabilities, not a naive float `abs diff ≤ 1e-6` (two
     6-decimal strings one quantum apart can differ by slightly
     more than 1e-6 as float64s). For MAE/RMSE/bias, tolerance is
     0.01 pickups.
  3. **Version-stamp regression test** — the test that proves
     rule 1 must stamp a SQLite version **DIFFERENT from the
     committed file's own** into header bytes 96–99 (e.g. if the
     committed file stamps 3045001, the test stamps 3046001)
     and assert the content comparison still passes; stamping
     the file's own version would pass vacuously and prove
     nothing. Include a genuine-change rejection test alongside
     it (changed value, dropped row — each must raise).
  4. **Stable sorts with explicit tie-breakers** — any CSV
     whose row order depends on a float sort (forecast outputs,
     hotspot rankings) is sorted with `kind="stable"` plus an
     explicit tie-breaker column (e.g. `location_id`), so row
     order is deterministic across sort implementations (Day 26
     stage 7: quicksort vs mergesort gave different orders on
     tied probabilities).

## 12. Brief-vs-plan differences (plan wins)

1. **Holt–Winters NOT included.** The brief (§3) offers it as an
   optional stretch requiring `statsmodels`. The plan excludes it
   — one month of data does not justify a third method plus a new
   dependency; the two-method comparison answers the roadmap's
   prediction question.
2. **GeoJSON fallback fixed.** The brief (§6) leaves the centroid
   bubble map as a planner decision. The plan fixes it (§3.2): the
   choropleth is primary, the centroid bubble map is the fallback,
   decided by the coder on the rendered map and recorded in
   `data/README.md`.
3. **Labor Day decided: ANNOTATE, do not exclude.** The brief (§2,
   §6) says to call it out and asks the planner to decide. The
   plan decides (§3.1): keep Sep 7 in the series, lags and profile
   means, flag `is_holiday = 1`, report Sep 14 separately.
   Exclusion was rejected because it would break the contiguous
   720-hour series the lag-168 forecast depends on.
4. **Second month NOT fetched.** The brief (§6) notes August 2026
   is available for a longer training window. The plan declines —
   one month is the roadmap's scope; August stays the fallback
   month only (fetch failure), never a second training month.
5. **October freeze stated as a rule.** The brief (§1, §6) says do
   not switch months without a planner note. The plan makes it a
   frozen rule (§0 H5): September 2026 is the window even if
   October 2026 appears mid-build.
6. **Map library fixed: Plotly choropleth.** The brief (§6) asks
   the planner to decide Folium vs Plotly. The plan fixes Plotly
   `choropleth` (not `choropleth_mapbox` — no tile token) on the
   derived GeoJSON (§3.2); Folium is not added.
7. **Geometry libraries fixed: pyshp + pyproj, not geopandas.**
   The brief does not name a shapefile library. The plan fixes
   the minimal pair (§3.2, §5): `pyshp` to read the shapefile,
   `pyproj` for the CRS conversion, hand-rolled Douglas–Peucker
   in `src/geo.py` for simplification. `geopandas` is not added.
8. **Forecast baseline added.** The brief (§3) sets the success bar
   as seasonal naive beating a flat hourly-mean baseline but does
   not fix the baseline as a reported method. The plan fixes it
   (§3.1, §4): `flat_mean` is a third row-set in `metrics.csv`
   so the success bar is checkable from the CSV alone.
9. **SQLite storage form fixed.** The brief does not specify storage
   form. The plan fixes it (§3.1, §4): counts as INTEGER, rates
   as REAL — no integer-scaling trick, because counts are small
   integers and the DB stays well under 1 MB without it (unlike
   Day 27's 11,000-row panel, which needed `*_bp` scaling).
10. **Synthetic fallback file renamed to this day's data.** The
    brief (§4) defines the synthetic output as
    `data/raw/yellow_tripdata_2026-09_synthetic.csv`; the plan
    confirms that name (not the Day 1 `*_synthetic.json` pattern
    the scaffold `.gitignore` names) and requires the
    `.gitignore` adaptation in §11.
11. **Forecasts CSV is a subset; SQLite holds the full set.** The
    brief (§3) defines the `forecasts` table without fixing the
    CSV's scope. The plan fixes it (§4): `forecasts.csv` carries
    the top-20 zones + citywide only (3,528 rows, readable and
    small); the SQLite `forecasts` table carries all 263 zones +
    citywide for the test week.

## 13. Token note

One verification, reused everywhere: the researcher's probe (brief
§1) is the only live data verification this day — the coder
fetches, the tester verifies the coder's run, nobody re-probes.
The planner's counts in §0 are the researcher's probe numbers, not
a second probe. The optimizer and publisher reuse the tester's
verified figures verbatim (row counts, pickup totals, hotspot
shares, forecast MAE/RMSE/bias); nobody recomputes a finding from
scratch — a spot-check from the committed CSVs is the most that is
ever needed. Each handoff carries its own output + the one upstream
file the next role must read (brief + plan for the coder, report for
the optimizer), not the whole history. Minimal edits: fix clear
gaps only; do not refactor working code; do not add dependencies;
do not re-run a live fetch when the data is already verified in the
tree.

## 14. Dependencies (pinned — coder verifies exact versions in the venv)

Versions below are copied from the Day 27 verified set
(2026-12-04) and the Day 28 scaffold for the shared packages; the
three new packages have no prior verified version in this portfolio,
so the coder pins them to the exact `==` version installed in the
build venv that actually ran, and records it — **do not guess a
version number for a package never installed in this portfolio**.
The optimizer pins the final `requirements.txt` to the
venv-verified versions before handoff.

| Package | Version | Note |
|---|---|---|
| pandas | == 3.1.1 | Day 27 verified |
| numpy | == 2.5.5 | Day 27 verified |
| matplotlib | == 3.11.2 | Day 27 verified |
| plotly | == 7.1.0 | Scaffold verified; the choropleth (§3.2) |
| streamlit | == 1.67.0 | Day 27 verified |
| requests | == 2.34.2 | Day 27 verified |
| pytest | == 9.2.0 | Day 27 verified |
| pytest-cov | == 7.1.0 | Day 27 verified |
| jupyter | == 1.1.1 | Day 27 verified |
| nbformat | == 5.11.1 | Day 27 verified |
| pyarrow | coder pins `==` from build venv | NEW — `pandas.read_parquet` cannot read the 67 MB file without it; missing from the scaffold |
| pyshp (`shapefile`) | coder pins `==` from build venv | NEW — shapefile reader (§3.2) |
| pyproj | coder pins `==` from build venv | NEW — CRS conversion to WGS84 (§3.2) |

NOT used this day (do not add): scikit-learn, scipy, statsmodels,
folium, geopandas. No new runtime dependency without a plan change.
Dev tools (ruff, black, mypy) stay pinned once in the portfolio-root
`requirements-dev.txt`.
