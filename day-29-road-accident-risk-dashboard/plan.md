# Day 29 — Road Accident Risk Dashboard: Build Plan

**Status:** FROZEN — planner, 2026-12-06; amended 2026-12-06
(stage 2b send-back, tester defect D1 — see §12 item 9).
**Source:** roadmap entry (Transport & Logistics, Phase 2, Days 16–30) +
`research_brief.md`. No extra web searches. Describe only what the
roadmap lists: analyze crashes by time, location, and context to
identify recurring safety problems; deliverable is a crash hotspot map
with incident summaries. Core skills per the roadmap: GIS, temporal
analytics, SQL, prediction. Suggested data: NYC TLC trip records;
municipal open-data portals (brief §6: TLC trip records were NOT
needed — the crash dataset alone covers the roadmap problem; do not
fetch TLC data for this day, do not re-open). **No trained model: the
hotspot z-score rule (§3.1) is the extent of "prediction" for this
day.** No models, features, or analyses beyond the roadmap entry and
the brief's definitions (§3).

## 0. Mandatory sanity check (read first)

**Rules fixed by this plan. No hotspot is ever reported without its
count floor. No crash is ever plotted without coordinates. No
"Unspecified" factor is ever reported as a cause. No file is ever
committed over the size limit.**

Researcher's verified facts (brief §1–§2, probes 2026-12-06):
- Crashes dataset `h9gi-nx95` — metadata API **HTTP 200**; **no API
  key/token needed**; 2,310,425 rows total; coverage 2012-07-01 →
  2026-12-02; 29 columns, all needed columns confirmed present.
- Recommended window **2025-12-03 → 2026-12-02 (most recent 12
  months): 84,509 rows**. Paged fetch = 85 pages of 1,000
  (`$limit=1000`, `$offset`, `$order=collision_id`).
- Missing lat/lon in window: **594 / 84,509 (0.70%)**.
- Borough Boundaries `gthc-hcne` — **HTTP 200**, 5 rows. Wrong id
  `7t3b-ywvw` confirmed **HTTP 404** — do not use it.
- Socrata intermittently returns transient "Service unavailable"
  (3 of ~10 probe queries; identical query succeeded on retry) —
  retry-with-backoff is mandatory (§3).

| Rule | Applies to | Checked against | Result |
|---|---|---|---|
| C1 hotspot needs `zscore ≥ 2.0` **and** `crashes ≥ 5` per cell (brief §3) | hotspot flagging, per grid cell | A 4-crash cell can reach z ≥ 2.0 on a tiny std; the 5-crash floor blocks exactly that | PASS — both conditions are required, never either alone. The floor is confirmed, not relaxed. |
| C2 only rows with non-null lat/lon enter the map and hotspot counts | map, hotspot cells | 594 rows (0.70%) have NULL latitude; they stay in every temporal/factor/severity metric | PASS — excluded rows are counted and reported in `data/README.md` and the dashboard, never silently dropped. |
| C3 blank `borough` grouped as "Unknown" | borough comparison | Some rows have a blank borough | PASS — never dropped, never imputed to a real borough. |
| C4 `Unspecified` / `Does Not Apply` factor reported as "unknown", never ranked as a cause | contributing-factor analysis | A large share of crashes carry `Unspecified` | PASS — excluded from the ranked top-10 list; its share is reported separately. |
| C5 no committed file > 1 MB, `data/` total < 5 MB, **no new orchestrator exemption** | every committed file | Full raw fetch is ~40–70 MB; a row-level crash CSV would be ~12 MB; a row-level SQLite table would be several MB | PASS only as designed in §3.4: full raw JSON git-ignored, a 500-row sampled raw file committed, processed files are aggregates only, SQLite holds aggregates only. The Day 28 precedent (named exemption for `zone_hour.csv` + `taxi_hotspots.sqlite`) is NOT repeated. The pipeline asserts the sizes and fails loudly if any is over. |
| C6 window is the 12 months ending at the build-time verified `max(crash_date)` | fetch, window dates | Latest crash_date at probe time was 2026-12-02 (data lag ~4 days); newer data may exist at build time | PASS — the coder re-checks `max(crash_date)` at build time and shifts the window if newer data exists (brief §6); the actual window is recorded in `data_source.json`. If max is still 2026-12-02, the window is exactly 2025-12-03 → 2026-12-02. |

**Check result: every rule is SAFE against the verified facts.**
The only open numbers are the ones the researcher could not verify
(exact row count at build time, the populated-cell count, the
borough-boundaries GeoJSON size after simplification, download time)
— the coder records them at fetch time in `data/README.md` (§3.3).
The coder must NOT invent any other threshold, and must NOT apply
C1/C2 to hide a cell or a row that passes them.

## 1. Problem

Where, when, and why do New York City road crashes keep recurring —
and which locations, times, and contributing factors drive the most
severe outcomes? The questions this day answers:

1. Where are the recurring crash hotspots — which ~0.01° grid cells
   take the most crashes overall, and which cells spike hardest
   relative to the citywide cell distribution (the top-10 by volume
   vs the z-score hotspots, rule C1)?
2. When do crashes peak — what does the hour-of-day profile look
   like (weekday vs weekend), which day of the week is worst, and
   how has the monthly total moved over the 12-month window?
3. What context drives the crashes — which contributing factors,
   vehicle types, streets, and boroughs account for the most
   crashes, and which account for the most people injured and
   killed (pedestrian / cyclist / motorist split)?
4. What should a road-safety analyst do with this — which hotspot
   cells and streets deserve attention first, and where is the
   evidence too thin to act on (small-number cells, the
   "Unspecified" factor share, the 0.70% of crashes without
   coordinates)?

Every hotspot carries its crash count and z-score; every rate
carries its n (crash count); the hotspot z-score is a descriptive
flag on one year of data, not a trained prediction.

## 2. Audience / decision-maker

A city transport / road-safety analyst deciding where recurring
crash problems concentrate and which times, streets, and factors to
investigate first, and a data analyst checking whether one year of
public NYPD crash records supports a hotspot map with incident
summaries at all. This is an analytics prototype on public NYC Open
Data for one 12-month window — a single-city, single-year case
study, not a claim about other years, other cities, or real-time
risk. Street names are shown only as identifiers from the public
dataset.

## 3. Data

- Source: NYC Open Data — Motor Vehicle Collisions – Crashes
  (NYPD, Socrata dataset `h9gi-nx95`). Dataset page:
  `https://data.cityofnewyork.us/d/h9gi-nx95`; API endpoint:
  `https://data.cityofnewyork.us/resource/h9gi-nx95.json`
  (brief §1 — verified 2026-12-06, HTTP 200 on the metadata API).
- **Scope — FROZEN: the most recent 12 months ending at the
  build-time verified `max(crash_date)` (rule C6).** At probe time
  that is **2025-12-03 → 2026-12-02, 84,509 crashes**. Do not
  widen the window to the full 2.3M-row history.
- **Fetch plan:** paged Socrata calls, `$limit=1000` + `$offset`
  stepping by 1,000 with `$order=collision_id`, sequential with a
  ~0.5 s pause between pages (85 pages expected), `$select` limited
  to the 21 columns listed in §3.1 — never `SELECT *`. **Max 3
  attempts with retry-with-backoff** (first retry after ~5 s) per
  call on a 5xx / "Service unavailable" response; only after 3
  failed attempts does the §3.4 synthetic fallback trigger. Do not
  parallelise aggressively. No key, no login.
- Exact window count query (copy verbatim from brief §1):
  `?$select=count(*)&$where=crash_date between
  '2025-12-03T00:00:00.000' and '2026-12-02T23:59:59.999'`
  (re-run at build time with the shifted window if C6 moves it).
- Latest-date check at build time, recorded in
  `data_source.json`: `?$select=max(crash_date)`.
- **Secondary source:** Borough Boundaries (`gthc-hcne`),
  `https://data.cityofnewyork.us/resource/gthc-hcne.json`,
  `?$limit=5`, one call, no paging. Optional map context only —
  never a dependency (§3.2). **Do NOT use `7t3b-ywvw` (HTTP 404).**
- **Pipeline modes:** `--live | --offline | --use-cache`:
  `--live` fetches and rebuilds everything; `--use-cache` resumes
  from the local `data/raw/crashes.json` if present (no network),
  rebuilding aggregates from it; `--offline` rebuilds the SQLite
  DB, charts, and insights from the committed processed files
  with no network and must not rewrite `data_source.json` when a
  live record exists, and must not require `data/raw/`.
- **Attribution everywhere:** "Source: NYC Open Data, NYPD Motor
  Vehicle Collisions – Crashes (data.cityofnewyork.us), accessed
  2026-12-06. Data as of 2026-12-02." (Coder updates the access
  date and the as-of date if the build-time check moves them.)
  No licence fee, no key, no registration.

### 3.1 Definitions (copied from brief §3 — the coder implements these exactly)

Unit of analysis: **one crash (one row)**. All metrics are computed
on the 12-month window unless stated otherwise. Counts are of
crashes (rows), not vehicles. All times America/New_York; "hour" =
`crash_time` floored to the hour (0–23).

**Columns fetched (21, exact `$select` list from brief §1):**
`crash_date, crash_time, borough, zip_code, latitude, longitude,
on_street_name, cross_street_name, contributing_factor_vehicle_1,
contributing_factor_vehicle_2, vehicle_type_code1,
vehicle_type_code2, number_of_persons_injured,
number_of_persons_killed, number_of_pedestrians_injured,
number_of_pedestrians_killed, number_of_cyclist_injured,
number_of_cyclist_killed, number_of_motorist_injured,
number_of_motorist_killed, collision_id`.

**Cleaning rules (apply before aggregating):**
- Keep rows with `crash_date` inside the window (rule C6).
  Rows outside the window are dropped and counted.
- Keep rows with a non-null `collision_id`; drop exact duplicate
  `collision_id` rows and count them.
- Blank `borough` → "Unknown" (rule C3); never dropped.
- `latitude` / `longitude` are string numerics — coerce to float;
  rows that fail to parse count as missing coordinates (rule C2).
- `contributing_factor_vehicle_1` of `Unspecified` or
  `Does Not Apply` → "unknown" (rule C4); never treated as a cause.
- **Schema assertion:** after fetch, assert the 21 fetched columns
  exist; fail loudly otherwise. Report total dropped rows and the
  reason for each drop.

**Core aggregates:**
- **Crash volume:** total crashes in window; crashes per month
  (12 rows); crashes per day-of-week (Mon–Sun, 7 rows); crashes
  per hour of day (0–23) split weekday vs weekend (48 rows).
- **Severity:** `persons_injured = SUM(number_of_persons_injured)`;
  `persons_killed = SUM(number_of_persons_killed)`; injury rate =
  injured / crashes; fatality rate = killed / crashes. Severity
  split: pedestrian / cyclist / motorist injured and killed
  separately (the six `number_of_*` columns), overall and per
  borough.
- **Hotspot (map):** bin geocoded crashes into ~0.01° lat/lon
  cells (≈1.1 km), count crashes per cell, compute the mean and
  standard deviation of cell counts across populated cells, and
  flag a cell a **hotspot when count ≥ mean + 2 × SD (z ≥ 2) AND
  count ≥ 5** (rule C1). Report the top 10 hotspot cells with
  centre lat/lon, crash count, z-score, the most common
  `on_street_name` in the cell, and persons injured/killed in the
  cell (`persons_injured = SUM(number_of_persons_injured)` and
  `persons_killed = SUM(number_of_persons_killed)` over the
  geocoded crashes in the cell — rule C2, so the 2,570 crashes
  without coordinates contribute to no cell's severity sums).
  Cells with < 5 crashes are never hotspots. Only rows with non-null lat/lon enter the map (rule
  C2). NYC spans lat 40.55–40.92 × lon −74.05–−73.70, so at most
  ~37 × 35 ≈ 1,295 possible cells; the coder records the actual
  populated-cell count.
- **Street-level summary:** top 10 `on_street_name` values by crash
  count (with borough), each with crashes, persons injured,
  persons killed.
- **Contributing factors:** share of crashes by
  `contributing_factor_vehicle_1` (top 10, excluding `Unspecified`
  from the ranked list but reporting its share separately as
  "unknown factor"); also report the share of crashes where
  factor 1 is `Unspecified`.
- **Vehicle mix:** share of crashes by `vehicle_type_code1`
  (top 10).
- **Borough comparison:** crashes, crashes per borough share,
  persons injured/killed per borough; borough is a label only —
  no per-capita rate (no population denominator is fetched).
- **Temporal pattern:** peak hour(s) and peak day-of-week;
  month-over-month trend line over the 12 months.
- **Prediction (roadmap skill, descriptive only):** no predictive
  model is promised beyond the roadmap entry — the hotspot
  z-score rule above is the extent of "prediction" for this day.
  Do not add a trained model.

**SQL (roadmap core skill — this day DOES use SQL).**
- The aggregates are loaded into a SQLite database,
  `data/processed/crashes.sqlite`, with nine tables (§4).
  **Counts are stored as INTEGER; rates and z-scores as REAL**
  (no integer-scaling trick is needed — counts are small integers
  and the DB stays well under 1 MB; §12 item 2). The notebook
  runs five canonical SQL queries live against this database and
  the pipeline verifies the SQL results match the CSV summaries
  within tolerance (exact for counts, 0.01 for rates, 0.001 for
  z-scores):
  1. `SELECT borough, crashes, persons_injured, persons_killed
     FROM borough_counts ORDER BY crashes DESC` — borough
     comparison.
  2. `SELECT on_street_name, borough, crashes, persons_injured,
     persons_killed FROM top_streets ORDER BY crashes DESC
     LIMIT 10` — top-10 streets.
  3. `SELECT hour_of_day, is_weekend, crashes FROM hourly_counts
     ORDER BY hour_of_day, is_weekend` — hourly profile by hour
     of day, weekday vs weekend.
  4. `SELECT cell_lat, cell_lon, crashes, persons_injured,
     persons_killed, zscore, top_street
     FROM hotspot_cells WHERE is_hotspot = 1 ORDER BY crashes
     DESC LIMIT 10` — top-10 hotspot cells with incident
     summaries.
  5. `SELECT factor, crashes, share_pct FROM factors ORDER BY
     crashes DESC LIMIT 10` — contributing factors (ranked list
     only; the "unknown factor" share lives in
     `data_source.json` and the insights summary).
- The DB is committed (must stay under 1 MB; the pipeline asserts
  this). The app reads the SQLite DB (plus the small CSVs and
  `borough_geo.json` when present), not the raw JSON. No other
  storage format is used.

### 3.2 Geometry (GIS — roadmap core skill)

- **Grid cells, not a shapefile.** The crash points carry lat/lon,
  so the map is a grid-cell map by definition: bin each geocoded
  crash into a ~0.01° lat/lon cell in `src/geo.py` (pure arithmetic,
  no geometry dependency). Cell centre = cell origin + 0.005°.
  **No `geopandas`, no shapefile reader, no CRS conversion** is
  needed — Socrata lat/lon are already WGS84.
- **Borough boundaries (optional backdrop):** fetch once from
  `gthc-hcne` (5 rows, fields `borocode`, `boroname` — note the
  spelling — `shape_area`, `shape_leng`, `the_geom` MultiPolygon,
  lon/lat coordinates). Simplify the MultiPolygon rings with a
  Douglas–Peucker implementation in `src/geo.py` (pure NumPy, no
  new geometry dependency), increasing the tolerance until
  `borough_geo.json` is under 1 MB, and record the final tolerance
  in `data/README.md`. Every borough (5) must still be present as
  a feature with its `boroname`.
- **Fallback — cell scatter without borough outlines (§12 item 3):**
  if simplification cannot get `borough_geo.json` under 1 MB, the
  file is omitted and the map is drawn from `hotspot_cells.csv`
  alone (cell centres as a scatter/bubble map on plain lon/lat
  axes). The fallback is decided by the coder on the size check,
  recorded in `data/README.md`, and the borough-outlined map
  stays the primary when the file fits.
- **Map library — Plotly scatter, not Folium (§12 item 5):** Plotly
  is already pinned, so `plotly.express.scatter` on lon/lat axes
  (no map tiles, no token, no external tile dependency) adds no
  new dependency and keeps the dashboard self-contained. Folium
  is NOT added. Static charts use matplotlib.

### 3.3 Coder's fetch record (unverified by the researcher — record at build time)

The coder records in `data/README.md` (and the matching fields in
`data_source.json`): the build-time `max(crash_date)` and the actual
window used (rule C6); exact row count fetched; rows dropped as
outside-window / duplicate `collision_id` / unparseable coordinates;
rows kept; rows with NULL lat/lon (expected ~594) and rows with
blank borough grouped as "Unknown"; the populated grid-cell count;
the top hotspot cell (centre, count, z-score, street); the
simplification tolerance and final `borough_geo.json` size (or the
fallback, §3.2); the fetch duration and any retries that fired.
None of these numbers is estimated in advance anywhere in this plan.

### 3.4 Data-commit decision (rule C5 — decided here, not by the coder)

The full raw fetch (84,509 rows of Socrata JSON, estimated
~40–70 MB) is **git-ignored** at `data/raw/crashes.json` and
regenerated by the pipeline (`--live`). A **500-row sampled raw
file is committed** at `data/raw/crashes_sample.json` (first 500
rows of the fetched window, in fetch order — estimated ~300 KB,
asserted < 1 MB by the pipeline) as the provenance record that a
real fetch happened. **No row-level processed CSV is committed:**
every file under `data/processed/` is an aggregate table (§4), so
the processed set totals well under 1 MB and `data/` as a whole
stays well under 5 MB. **No named-file exemption in
`agents/orchestrator.py` is needed for this day** — unlike Day 28,
whose row-level `zone_hour.csv` (4,739,417 bytes) and
`taxi_hotspots.sqlite` (7,536,640 bytes) required one. If any
aggregate ever exceeded 1 MB, the coder must shrink it (round
floats, drop a column) or send the day back to the planner —
never silently add an exemption.
- **Synthetic fallback (brief §5, seed 42) ONLY to the
  clearly-marked synthetic file, never overwriting real data:**
  trigger is the Socrata fetch failing after 3 retries. File
  `data/raw/crashes_synthetic.json` (git-ignored), 5,000 rows,
  exactly the live 21-column schema, `numpy.random.default_rng(42)`
  / `random.Random(42)` with the brief §5 value ranges (borough
  weights Manhattan 0.28 / Brooklyn 0.27 / Queens 0.24 / Bronx
  0.14 / Staten Island 0.07; evening-peak time weight 2×
  16:00–19:00; ~0.7% NULL lat/lon; ~18% of rows with ≥ 1 injury;
  ~0.3% with 1 killed; factor and vehicle weights verbatim from
  brief §5; street names drawn from the fixed ~20-name real-NYC
  list only). `data_source.json` records `synthetic: true` +
  `seed: 42`; README + dashboard + notebook carry a visible
  "SYNTHETIC DATA — live API unreachable at build time" banner on
  every chart. Never mix synthetic and live rows.
- **`.gitignore` must NOT exclude `data/` as a whole** — only the
  named large/synthetic files (§4): `data/raw/crashes.json`,
  `data/raw/borough_boundaries.json`,
  `data/raw/crashes_synthetic.json`. The sampled raw file
  `data/raw/crashes_sample.json` IS committed (the scaffold
  `.gitignore` already names `*_synthetic.json`, which matches the
  synthetic name — keep that line and add the two large-file
  lines).

## 4. File tree (exact)

```
day-29-road-accident-risk-dashboard/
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
│   │   ├── crashes.json                  (git-ignored, full fetch ~40–70 MB)
│   │   ├── crashes_sample.json           (COMMITTED, 500 rows, < 1 MB)
│   │   ├── borough_boundaries.json       (git-ignored, raw MultiPolygon)
│   │   └── (only if the Socrata fetch fails:
│   │        crashes_synthetic.json,
│   │        git-ignored, seed 42, clearly labelled)
│   └── processed/
│       ├── monthly_counts.csv
│       ├── hourly_counts.csv
│       ├── dow_counts.csv
│       ├── borough_counts.csv
│       ├── hotspot_cells.csv
│       ├── top_streets.csv
│       ├── factors.csv
│       ├── vehicles.csv
│       ├── severity_summary.csv
│       ├── borough_geo.json              (only if simplified < 1 MB, §3.2)
│       └── crashes.sqlite
├── notebooks/analysis.ipynb
├── src/
│   ├── __init__.py
│   ├── data_pipeline.py
│   ├── geo.py
│   ├── hotspot.py
│   ├── sql_queries.py
│   ├── make_charts.py
│   └── app.py
├── outputs/
│   ├── insights_summary.md
│   └── charts/
│       ├── 01_hotspot_map.png
│       ├── 02_hourly_profile.png
│       ├── 03_monthly_trend.png
│       ├── 04_contributing_factors.png
│       └── 05_top_streets.png
├── screenshots/dashboard.png
└── tests/
    ├── conftest.py
    ├── test_pipeline.py
    ├── test_geo.py
    ├── test_hotspot.py
    ├── test_sql.py
    ├── test_make_charts.py
    └── test_smoke.py
```

**FROZEN processed-file list:** `monthly_counts.csv` +
`hourly_counts.csv` + `dow_counts.csv` + `borough_counts.csv` +
`hotspot_cells.csv` + `top_streets.csv` + `factors.csv` +
`vehicles.csv` + `severity_summary.csv` + `borough_geo.json`
(when it fits, §3.2) + `crashes.sqlite` + `data/data_source.json`
are the complete processed set. No file is added after the first
pipeline run — if a chart or the app needs a number, it reads one
of these files. The pipeline writes the aggregates + the DB +
`data_source.json` on `--live`; `hotspot.py` writes
`hotspot_cells.csv` from the fetched frame (it needs no network,
so `--use-cache` rebuilds it from `data/raw/crashes.json` and
`--offline` replays it from the committed aggregates).

- `data/processed/monthly_counts.csv` — 12 rows, one per month of
  the window. Columns (exact order): `month, crashes,
  persons_injured, persons_killed`. `month` is `YYYY-MM`.
  Sorted by `month` ascending.
- `data/processed/hourly_counts.csv` — 48 rows: hour of day 0–23
  × weekday/weekend. Columns (exact order): `hour_of_day,
  is_weekend, crashes, persons_injured, persons_killed`.
  Sorted by `hour_of_day`, then `is_weekend`.
- `data/processed/dow_counts.csv` — 7 rows, Monday–Sunday.
  Columns (exact order): `dow, day_name, crashes,
  persons_injured, persons_killed`. `dow` is 0=Monday …
  6=Sunday. Sorted by `dow`.
- `data/processed/borough_counts.csv` — 6 rows: the five boroughs
  + "Unknown". Columns (exact order): `borough, crashes,
  share_pct, persons_injured, persons_killed, pedestrians_injured,
  pedestrians_killed, cyclist_injured, cyclist_killed,
  motorist_injured, motorist_killed`. Sorted by `crashes`
  descending with `kind="stable"` and a `borough` tie-breaker
  (§11 rule 4).
- `data/processed/hotspot_cells.csv` — one row per populated grid
  cell. Columns (exact order): `cell_lat, cell_lon, crashes,
  persons_injured, persons_killed, zscore, is_hotspot,
  top_street`. `cell_lat` / `cell_lon` are the cell centres
  (rounded to 3 decimals); `persons_injured` /
  `persons_killed` are INTEGER sums of
  `number_of_persons_injured` / `number_of_persons_killed`
  over the geocoded crashes in the cell (rule C2 — crashes
  without coordinates contribute to no cell); `zscore` rounded
  to 3 decimals; `is_hotspot` is 1 where z ≥ 2.0 and crashes ≥ 5
  (rule C1), else 0; `top_street` is the most common
  `on_street_name` in the cell (empty string when none is
  recorded). Sorted by `crashes` descending with `kind="stable"`
  and a (`cell_lat`, `cell_lon`) tie-breaker. Expected rows: at
  most ~1,295; the coder records the actual count. Must stay
  under 1 MB (the pipeline asserts this).
- `data/processed/top_streets.csv` — 10 rows. Columns (exact
  order): `on_street_name, borough, crashes, persons_injured,
  persons_killed`. `borough` is the borough with the most crashes
  on that street. Sorted by `crashes` descending with
  `kind="stable"` and an `on_street_name` tie-breaker.
- `data/processed/factors.csv` — top 10 contributing factors
  (ranked list only — `Unspecified` excluded, rule C4). Columns
  (exact order): `factor, crashes, share_pct`. Sorted by
  `crashes` descending with `kind="stable"` and a `factor`
  tie-breaker. The "unknown factor" share is NOT a row here; it
  lives in `data_source.json` (`unspecified_factor_share_pct`)
  and the insights summary.
- `data/processed/vehicles.csv` — top 10 vehicle types. Columns
  (exact order): `vehicle_type, crashes, share_pct`. Sorted by
  `crashes` descending with `kind="stable"` and a `vehicle_type`
  tie-breaker.
- `data/processed/severity_summary.csv` — 4 rows: `total`,
  `pedestrian`, `cyclist`, `motorist`. Columns (exact order):
  `group, persons_injured, persons_killed, injury_rate_pct,
  fatality_rate_pct`. Rates are per crash (injured / total
  crashes × 100). Sorted in the fixed order above.
- `data/processed/borough_geo.json` — derived GeoJSON, one feature
  per borough (5), properties `borocode, boroname`. Simplified per
  §3.2. Committed ONLY if under 1 MB (the pipeline asserts this);
  omitted otherwise, with the §3.2 fallback recorded in
  `data/README.md`.
- `data/processed/crashes.sqlite` — nine tables, one per aggregate
  CSV (`monthly_counts`, `hourly_counts`, `dow_counts`,
  `borough_counts`, `hotspot_cells`, `top_streets`, `factors`,
  `vehicles`, `severity_summary`), each with exactly the CSV's
  columns in the same order and the same rows. Counts INTEGER,
  rates/z-scores REAL. Must stay under 1 MB (the pipeline asserts
  this).
- `data/data_source.json` — source, dataset page + API endpoint,
  window start/end + build-time `max(crash_date)`, access date,
  fetch record (§3.3: exact row count, dropped-row counts,
  kept-row count, NULL-lat/lon count, blank-borough count,
  populated-cell count, top hotspot cell, retry count, fetch
  duration), `synthetic: false` (or `synthetic: true` + `seed: 42`
  when the synthetic fallback is used), `unspecified_factor_share_pct`,
  simplification tolerance and `borough_geo.json` size (or the
  fallback note).

**No serialized model file** is committed: the hotspot flag is
arithmetic on the committed aggregates (grid counts + z-score), so
the hotspot table is always reproducible from the committed data.
No model file exists to commit.

## 5. Per-file responsibilities

- `src/data_pipeline.py` — live fetch (paged Socrata calls, 85
  pages expected, `$limit=1000` + `$offset`, `$order=collision_id`,
  ~0.5 s pause between pages, **max 3 attempts with
  retry-with-backoff** per call, HTTP status + retry count
  recorded; borough boundaries fetched once with `?$limit=5`);
  schema assertion (the 21 columns of §3.1); cleaning rules
  (§3.1: window, duplicate `collision_id`, "Unknown" borough,
  coordinate coercion, "unknown" factor, dropped-row counts);
  write the sampled raw file (`data/raw/crashes_sample.json`,
  first 500 rows) and the full raw file (`data/raw/crashes.json`,
  git-ignored); build all nine aggregate CSVs + `borough_geo.json`
  (via `geo.py`) + `hotspot_cells.csv` (via `hotspot.py`, with the
  per-cell `persons_injured` / `persons_killed` sums of §4) + the
  SQLite DB (integer counts, §4 — the `hotspot_cells` table
  mirrors the extended CSV columns exactly) + run the 5 canonical SQL queries
  and verify them against the CSV summaries within tolerance;
  write `data_source.json`; synthetic fallback writes
  `data/raw/crashes_synthetic.json` only, never overwriting real
  data. CLI: `--live | --offline | --use-cache`. No network in
  `--offline`. Offline run must not rewrite `data_source.json`
  when a live record exists and must reproduce the DB, charts,
  and insights from the committed aggregates.
  `def fetch_page(url: str, params: dict, attempts: int = 3) -> list[dict]`
  `def fetch_crashes(window_start: str, window_end: str) -> pd.DataFrame`
  `def clean_crashes(df: pd.DataFrame) -> tuple[pd.DataFrame, dict]`
  (cleaned frame + dropped-row counts)
  `def build_aggregates(df: pd.DataFrame) -> dict[str, pd.DataFrame]`
  `def build_sqlite(aggregates: dict[str, pd.DataFrame], db_path: Path) -> None`
  `def main() -> None` (argparse for the three modes).
- `src/geo.py` — pure functions; no I/O except through explicit
  arguments:
  `def bin_cell(latitude: float, longitude: float, cell_size: float = 0.01) -> tuple[float, float]`
  (cell origin for one point);
  `def cell_centre(cell_lat: float, cell_lon: float, cell_size: float = 0.01) -> tuple[float, float]`
  `def grid_counts(df: pd.DataFrame) -> pd.DataFrame`
  (per-cell crash counts from geocoded rows only);
  `def douglas_peucker(points: list, tolerance: float) -> list`
  (pure-NumPy simplification, shared with the borough geometry);
  `def simplify_borough_geometry(boundaries: list, tolerance: float) -> list`
  `def build_borough_geojson(boundaries: list) -> dict`
  (one feature per borough, properties `borocode, boroname`).
  The simplification tolerance is tuned by the pipeline until the
  serialised GeoJSON is under 1 MB (§3.2).
- `src/hotspot.py` — pure functions; no I/O except through
  explicit arguments:
  `def cell_zscores(cell_counts: pd.DataFrame) -> pd.DataFrame`
  (mean/std over populated cells; std = 0 → z-score 0, never NaN);
  `def flag_hotspots(cells: pd.DataFrame) -> pd.DataFrame`
  (hotspot where z-score ≥ 2.0 and crashes ≥ 5 — rule C1);
  `def top_cells(cells: pd.DataFrame, n: int = 10) -> pd.DataFrame`
  (top-n by crashes, stable sort with (`cell_lat`, `cell_lon`)
  tie-breaker);
  `def top_street_in_cell(df: pd.DataFrame) -> str`
  (most common `on_street_name`; empty string when none recorded).
  Every function returns a value on valid input and raises only
  on a genuinely empty frame.
- `src/sql_queries.py` — the 5 canonical SQL queries from §3.1
  as string constants (`SQL_BOROUGH_COUNTS`, `SQL_TOP_STREETS`,
  `SQL_HOURLY_PROFILE`, `SQL_HOTSPOT_CELLS`, `SQL_FACTORS`) +
  `def run_queries(db_path: Path) -> dict[str, pd.DataFrame]`.
  No other SQL is written anywhere — the notebook and the tests
  import these constants.
- `src/make_charts.py` — draws the 5 charts from processed CSVs
  (+ `borough_geo.json` for chart 01 when present) only, to scale,
  legible, 1280 px wide. Every rate/count is shown with its n.
  `def main() -> None`.
- `src/app.py` — Streamlit crash dashboard: reads the SQLite DB
  + processed CSVs (+ `borough_geo.json` when present) only —
  never the live API, never a raw file. Layout (§5.1): header,
  controls, KPI row, interactive hotspot map, temporal panel,
  context panel, incident summaries panel, methodology and
  limitations panel (always visible), footer attribution; visible
  "SYNTHETIC DATA — live API unreachable at build time" banner if
  `data_source.json` says so.
- `notebooks/analysis.ipynb` — reads processed CSVs + the SQLite
  DB (SQL section only) + `borough_geo.json` (map section only);
  reproduces the headline numbers and the 5 charts inline; runs
  the §3.1 consistency checks (monthly crash sums equal the
  `data_source.json` total; SQL results match the CSV summaries
  within tolerance; top-10 streets recomputed from the committed
  aggregates; hotspot cells recomputed from `hotspot_cells.csv`
  within tolerance; the excluded-coordinate count matches
  `data_source.json`); `_find_root()` from the notebook file
  location (Day 1 lesson); also executable from a copy without
  `data/raw/` (it never touches raw).
- `tests/conftest.py` — sys.path bootstrap (Day 17 fix: adds the
  day folder to `sys.path` so `src.*` imports resolve) + a small
  seeded synthetic fixture (test-only, clearly labelled; never
  written to `data/`).
- `tests/test_pipeline.py` — fetch record (`data_source.json`
  fields present; synthetic flag honest; window matches rule C6);
  cleaning (no blank borough in `borough_counts.csv` — blanks are
  "Unknown"; no hour outside 0–23; no null `month`/`dow`);
  aggregate shapes (12 monthly rows; 48 hourly rows; 7 dow rows;
  6 borough rows; top-10 streets/factors/vehicles are 10 rows);
  dropped-row counts in `data/README.md` match
  `data_source.json`; offline rebuild (DB content-identical,
  deterministic CSVs byte-identical — §11); `data_source.json`
  not clobbered by an offline run; every processed file under
  1 MB and `data/` total under 5 MB (rule C5, asserted, not
  assumed); sampled raw file exists, is < 1 MB, and has exactly
  500 rows.
- `tests/test_geo.py` — binning on toy coordinates (a known lat/lon
  lands in the expected 0.01° cell; cell centre is origin +
  0.005°); borough simplification reduces the vertex count and
  keeps all 5 boroughs; borough centroids / cell centres lie
  inside the NYC lon/lat bounding box (lat 40.55–40.92, lon
  −74.05–−73.70); Douglas–Peucker on a toy polygon (straight line
  collapses to endpoints; a spike survives at small tolerance);
  GeoJSON properties carry `borocode, boroname`.
- `tests/test_hotspot.py` — z-score on a toy series vs
  hand-computed values (std = 0 → 0, never NaN); hotspot flag
  needs BOTH conditions (z ≥ 2.0 with 4 crashes → not a hotspot;
  z 1.9 with 500 crashes → not a hotspot); top-10 is by crash
  count with a stable tie-breaker; hotspot share =
  hotspot cells / populated cells.
- `tests/test_sql.py` — DB exists, the nine tables have the frozen
  columns and the expected row counts; each canonical query
  returns the expected shape; SQL top-10 streets match
  `top_streets.csv` exactly; SQL hotspot cells match
  `hotspot_cells.csv` within 0.001 on z-score and exactly on
  `persons_injured` / `persons_killed`; SQL borough totals
  sum to the `data_source.json` total exactly.
- `tests/test_make_charts.py` — charts render from the processed
  CSVs (+ `borough_geo.json` for chart 01 when present) (files
  exist, non-empty, PNG headers valid).
- `tests/test_smoke.py` — README embeds the 5 charts + dashboard
  preview + the attribution line, all referenced files exist,
  no secrets in tree.
- `requirements.txt` — pinned at optimizer time to the
  venv-verified versions (§14). **No new package is needed this
  day** — Socrata is plain JSON over `requests`; grid cells are
  arithmetic; borough simplification is hand-rolled. `pyarrow`,
  `pyshp` and `pyproj` (Day 28) are NOT used this day and are NOT
  in the requirements; neither are scikit-learn, scipy,
  statsmodels, folium, or geopandas.
  `src/requirements.txt` already forwards to it for Streamlit
  Cloud; do not list versions twice.

### 5.1 Streamlit dashboard layout (crash hotspot dashboard)

- **Header:** title, scope statement ("Most recent 12 months,
  NYPD crash records — a single-year, single-city case study, not
  a claim about other years or cities"), access date, data-as-of
  date, and the §3 attribution line.
- **Controls (sidebar):** borough multi-select (default all);
  day-of-week selector (default all); hour-of-day slider (default
  the peak hour); top-N selector for the map highlight (default
  10); hotspot-only toggle for the map.
- **KPI row:** total crashes in window (n), persons injured,
  persons killed, geocoded share (n and %, with the excluded
  count stated), hotspot cells (n of populated cells), peak hour
  and peak day.
- **Hotspot map panel:** Plotly scatter of grid-cell centres on
  lon/lat axes, sized/coloured by crash count, hotspot cells
  highlighted with the top-10 outlined, hover showing cell
  centre, crash count, z-score, hotspot flag, and top street;
  borough outlines drawn when `borough_geo.json` is present.
- **Temporal panel:** charts 02 and 03 (hourly profile, monthly
  trend) with the peak hour/day called out.
- **Context panel:** charts 04 and 05 (factors + vehicles, top
  streets) with the "unknown factor" share stated beside the
  factor chart.
- **Incident summaries panel:** a table of the top-10 hotspot
  cells with columns, in this order: centre lat/lon, crash count,
  persons injured in the cell, persons killed in the cell,
  z-score, hotspot flag, most common street — the roadmap's
  "incident summaries" (§3.1, §4).
- **Methodology and limitations panel:** crash definition, the
  grid-cell + z-score hotspot rule with both floors, the
  geocoded-only map note, the "Unknown" borough and "unknown
  factor" handling, the 12-month limit, the data lag, always
  visible (not behind a collapsed section).
- **Footer:** the §3 attribution line; visible "SYNTHETIC DATA —
  live API unreachable at build time" banner if
  `data_source.json` says so.

### 5.2 Notebook structure (`notebooks/analysis.ipynb`)

1. Setup + `_find_root()` (Day 1 lesson) + load the processed
   CSVs + SQLite DB + `borough_geo.json` (never raw, never the
   live API).
2. Data: the Socrata source, the endpoint + window, the fetch
   record (§3.3), the cleaning counts, the TLC non-use note, the
   borough-boundaries record.
3. Descriptive: monthly trend, hourly profile, day-of-week,
   borough comparison, severity splits.
4. Hotspots: grid-cell definition, z-score rule with both floors,
   hotspot share, map section (cell map for the full window),
   top-10 hotspot cells with per-cell persons injured/killed.
5. Context: contributing factors (with the "unknown factor" share),
   vehicle mix, top-10 streets.
6. SQL: the 5 canonical queries run live against
   `crashes.sqlite`, verified against the CSV summaries within
   tolerance.
7. Findings + limitations + consistency checks.

## 6. Charts (5, all embedded in the day README Visuals section at build time)

1. `01_hotspot_map.png` — grid-cell map of crash counts over the
   window (cell centres as a bubble/heatmap on lon/lat axes,
   borough outlines when `borough_geo.json` is present), top-10
   hotspot cells highlighted and labelled with their top street,
   with the window, the populated-cell count, and the top cell's
   crash count annotated. (If the §3.2 fallback applies, this
   chart is the cell scatter without borough outlines and is
   labelled as such.)
2. `02_hourly_profile.png` — two panels: (a) crashes by hour of
   day, weekday vs weekend lines; (b) crashes by day of week
   (Mon–Sun bars) — the peak hour(s) and peak day annotated, with
   n stated.
3. `03_monthly_trend.png` — two panels: (a) crashes per month over
   the 12-month window (line + bars); (b) persons injured and
   killed per month — the trend and the worst month annotated.
4. `04_contributing_factors.png` — two panels: (a) top-10
   contributing factors by crash count (ranked list only; the
   "unknown factor" share annotated beside it, never as a bar in
   the ranking); (b) top-10 vehicle types by crash count.
5. `05_top_streets.png` — horizontal bar of the top-10 streets by
   crash count, with each street's borough and its persons
   injured / killed annotated beside its bar and its n (crash
   count) on the axis.

## 7. Insights brief (outputs/insights_summary.md)

One short brief: the 12-month window / total crashes / persons
injured and killed (coder's exact counts) / populated grid cells /
hotspot cells; the top-10 hotspot cells with their streets and
persons injured/killed per cell; the temporal shape (peak hour, peak day, monthly trend); the factor,
vehicle, street, and borough findings; plus **3 findings** (e.g.
where the persistent hotspots are and when they spike; what the
factor and street context says about recurring causes; which
boroughs and road-user groups carry the most severe outcomes) and
**1 actionable recommendation** (e.g. which hotspot cells and
streets a safety analyst should investigate first, given what the
evidence can and cannot prove). Every number traceable to the
processed CSVs / `crashes.sqlite` / `data_source.json`. One line
notes the data lag and the as-of date, and one line notes the
"unknown factor" share and the 0.70% of crashes without
coordinates. Limitations disclosed in full: one 12-month window
only, NYC only, no trained prediction (hotspot z-score only),
grid cells are approximate (≈1.1 km, not exact addresses),
"Unspecified" factor is unknown not a cause, borough shares are
not per-capita rates, and the NYPD data is as reported.

## 8. Success criteria checklist (from the roadmap — all must pass)

- [ ] Problem statement + audience written (README)
- [ ] Data provenance documented (data/README.md, incl. the API
      endpoint, the window + build-time `max(crash_date)`, the
      access date, the §3.3 fetch record, the dropped/excluded-row
      counts, the populated-cell count, the borough-boundaries
      record, and the TLC non-use note)
- [ ] 2+ labelled charts produced (5 produced)
- [ ] 3 findings + 1 actionable recommendation
      (outputs/insights_summary.md)
- [ ] README with setup instructions, sample outputs, limitations
- [ ] No credentials in the repo; no huge files committed (every
      file under 1 MB, `data/` total under 5 MB, per plan §3.4/§4;
      SQLite under 1 MB; full raw JSON and raw borough boundaries
      git-ignored, never committed; no orchestrator exemption)
- [ ] One metric manually validated and recorded (tester
      hand-checks one figure — the total crash count, summed by
      hand from `monthly_counts.csv` and compared against
      `data_source.json`, recomputed by hand and recorded in
      `test_report.md`)
- [ ] Pipeline runs end-to-end from a clean checkout (`--live`
      fetches and rebuilds; `--offline` replays from the
      committed aggregates)
- [ ] Notebook runs top-to-bottom without errors (reads processed
      CSVs + SQLite + `borough_geo.json` only; also executable from
      a copy without `data/raw/`)
- [ ] SQL queries run against the committed SQLite DB and match
      the CSV summaries within tolerance (5 canonical queries,
      §3.1); hotspot rules enforced exactly as specified (§0: C1–
      C6); every rate shown with its n; "Unspecified" never
      reported as a cause (C4)
- [ ] Interactive hotspot map + incident summaries delivered (the
      roadmap's GitHub deliverable — Plotly cell map + top-10
      hotspot incident-summaries table in the Streamlit app, §5.1,
      with per-cell persons injured/killed in the table)
- [ ] Limitations disclosed on every surface (README, insights
      summary, notebook, dashboard — §7)

## 9. Risks & mitigations

- Socrata intermittently returns "Service unavailable" (3 of ~10
  probe queries) → retry-with-backoff, max 3 attempts per call
  (§3); only repeated failure triggers the synthetic fallback,
  never a re-probe of the endpoint.
- The full raw fetch is ~40–70 MB and a row-level CSV would be
  ~12 MB → §3.4 decision: full raw git-ignored, 500-row sample
  committed, aggregates only in processed, SQLite aggregates only
  — no exemption needed; the pipeline asserts every size.
- Borough-boundaries GeoJSON could exceed 1 MB → simplification
  is mandatory with a pipeline size assertion (§3.2); the
  cell-scatter map without outlines is the fallback, decided on
  the size check.
- Newer crash data may appear mid-build → window is defined by the
  build-time `max(crash_date)` (rule C6), not hard-coded; the
  actual window is recorded, never assumed.
- `Unspecified` is a large share of contributing factors → it is
  reported as unknown and excluded from the ranked list (rule C4);
  no causal claim is ever built on it.
- 594 crashes have no coordinates → they stay in every
  non-map metric and are counted wherever the map is shown
  (rule C2); a map drawn without the exclusion note would be
  silently incomplete.
- Small-number cells would produce meaningless hotspots → rule C1
  (z ≥ 2.0 AND ≥ 5 crashes) gates the flags; the ≥5 floor is
  confirmed, not relaxed.
- Grid cells are ≈1.1 km, not exact addresses → the insights
  summary and dashboard state this; incident summaries name the
  most common street in the cell, not a pinpointed address.
- Borough shares are not per-capita rates → no population
  denominator is fetched and no per-capita claim is made (§3.1).
- A hotspot flag is not a prediction → no trained model is added
  (§3.1); the z-score is labelled descriptive on every surface.
- Day 28 is fully live — do NOT touch it. The Day 25 coverage
  mismatch (81.02% vs 81.11%) stays open — do NOT bundle a fix
  into Day 29.

## 10. Build order

researcher (done) → planner (this file) → coder (venv, pipeline,
geo, hotspot, SQL, charts, app, notebook, tests, gates)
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
  `data/raw/crashes.json`, `data/raw/borough_boundaries.json` and
  `data/raw/crashes_synthetic.json` are git-ignored (§3.4); the
  sampled raw file `data/raw/crashes_sample.json` IS committed.
  Diff `.gitignore` against this plan before sign-off (Day 1 lesson).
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
  2. **Float-carrying CSVs tolerance-based, never byte-exact** —
     `hotspot_cells.csv` (z-scores) and any file carrying rates
     are compared within tolerance in the offline-rebuild test
     (z-score tolerance 0.001 on values rounded to 3 decimals;
     share/rate tolerance 0.01). The `persons_injured` /
     `persons_killed` columns in `hotspot_cells.csv` are INTEGER
     sums and are compared exactly, like the other integer
     columns; only the `zscore` column in that file is
     tolerance-compared. Deterministic integer CSVs
     (`monthly_counts.csv`, `hourly_counts.csv`, `dow_counts.csv`,
     `borough_counts.csv`, `top_streets.csv`, `factors.csv`,
     `vehicles.csv`, `severity_summary.csv`) stay byte-exact.
     Use the Day 26 micro-unit rule (integer micro-units,
     diff ≤ 1) for probabilities, not a naive float
     `abs diff ≤ 1e-6` (two 6-decimal strings one quantum apart
     can differ by slightly more than 1e-6 as float64s).
  3. **Version-stamp regression test** — the test that proves
     rule 1 must stamp a SQLite version **DIFFERENT from the
     committed file's own** into header bytes 96–99 (e.g. if the
     committed file stamps 3045001, the test stamps 3046001)
     and assert the content comparison still passes; stamping
     the file's own version would pass vacuously and prove
     nothing. Include a genuine-change rejection test alongside
     it (changed value, dropped row — each must raise).
  4. **Stable sorts with explicit tie-breakers** — any CSV
     whose row order depends on a float sort (hotspot rankings,
     factor/vehicle/street rankings) is sorted with
     `kind="stable"` plus an explicit tie-breaker column (e.g.
     `cell_lat` + `cell_lon`, `on_street_name`, `factor`), so row
     order is deterministic across sort implementations (Day 26
     stage 7: quicksort vs mergesort gave different orders on
     tied probabilities).

## 12. Brief-vs-plan differences (plan wins)

1. **Raw storage decided: sampled raw committed, full raw ignored,
   aggregates only — no exemption.** The brief (§1, §5) fixes the
   fetch and the synthetic file but does not fix how the large raw
   fetch is stored. The plan fixes it (§3.4): full raw JSON
   git-ignored, a 500-row sampled raw file committed, processed
   files are aggregates only, SQLite holds aggregates only — so
   no named-file exemption in `agents/orchestrator.py` is needed,
   unlike Day 28's row-level files.
2. **SQLite storage form fixed: aggregates only.** The brief does
   not specify storage form. The plan fixes it (§3.1, §4): nine
   tables mirroring the aggregate CSVs, counts INTEGER, rates and
   z-scores REAL — no row-level crash table, because one would
   push the DB over 1 MB (unlike Day 27's panel, no integer
   scaling is needed either).
3. **Borough-boundaries fallback fixed.** The brief (§2) leaves the
   boundaries as optional context. The plan fixes it (§3.2):
   fetch once, simplify, commit `borough_geo.json` only if under
   1 MB; otherwise omit it and draw the cell-scatter map without
   borough outlines, recorded in `data/README.md`.
4. **Window rule confirmed, not hard-coded.** The brief (§6) says
   to re-check `max(crash_date)` at build time and shift the
   window if newer data exists. The plan confirms this as frozen
   rule C6 (§0): the window is the 12 months ending at the
   build-time verified max date; if max is still 2026-12-02, the
   window is exactly 2025-12-03 → 2026-12-02.
5. **Map library fixed: Plotly scatter, no tiles.** The brief does
   not name a map library. The plan fixes Plotly `scatter` on
   lon/lat axes (§3.2) — no tile token, no external tile
   dependency; Folium is not added. Static charts use matplotlib.
6. **Geometry libraries fixed: none needed.** The brief does not
   name a geometry library. The plan fixes the minimal approach
   (§3.2, §5): grid cells are arithmetic on lat/lon in `src/geo.py`
   and borough simplification is hand-rolled Douglas–Peucker.
   `geopandas`, `pyshp`, `pyproj`, and `pyarrow` are not added.
7. **Charts fixed at 5.** The brief does not fix a chart list.
   The plan fixes 5 charts (§6): hotspot map, hourly profile,
   monthly trend, contributing factors + vehicle mix, top streets.
8. **TLC data explicitly not fetched.** The brief (§6) already
   records that TLC trip records are not needed. The plan
   confirms it as a frozen scope decision (§1): do not fetch TLC
   data for this day.
9. **Stage 2b send-back, 2026-12-06 — tester defect D1: per-cell
   severity added to the hotspot schema (plan §5.1, not waived).**
   The tester found the incident-summaries table
   (`src/app.py` lines 266–270) showed only centre / crashes /
   z-score / flag / top street — no per-cell persons
   injured/killed — because the frozen `hotspot_cells.csv`
   schema (§4) carried no severity columns. **Decision:
   EXTEND the schema.** §5.1 already requires per-cell
   injured/killed, and the data exists: the archived raw fetch
   at `~/workspace/day29_raw_backup/crashes.json` carries
   `number_of_persons_injured` / `number_of_persons_killed` for
   every crash, and the tester independently reproduced the
   window totals (50,388 injured / 223 killed) from it — so
   there is no concrete reason the data cannot support the
   requirement, and waiving §5.1 would have weakened the plan's
   own definition of the roadmap deliverable ("crash hotspot
   map with incident summaries"). **What changes:** §4
   `hotspot_cells.csv` gains `persons_injured` and
   `persons_killed` (INTEGER sums per cell, placed after
   `crashes`); §3.1 hotspot definition and canonical SQL query 4
   list them; §5.1 fixes the incident-summaries table columns;
   §5.2 notebook, §7 insights top-10 list, §8 checklist, and
   §11 item 2 (exact comparison of the new integer columns)
   are updated to match. **What does NOT change:** the hotspot
   rule (C1: z ≥ 2.0 AND ≥ 5 crashes), all thresholds, the
   0.01° grid, the charts, the window, the other eight aggregate
   files, and the DB-mirrors-CSV rule (the `hotspot_cells`
   table gains the same two columns). **Rebuild path:** the
   coder recomputes the two columns from the archived raw fetch
   (`--use-cache` after restoring `crashes.json`, or `--live`);
   the committed aggregates' totals must still sum to 84,509
   crashes / 50,388 injured / 223 killed. Tester minor defect
   D2 (stale `data/` byte total in `data/README.md`) is out of
   this planner scope — the optimizer fixes the figure, no plan
   change needed.

## 13. Token note

One verification, reused everywhere: the researcher's probe (brief
§1–§2) is the only live data verification this day — the coder
fetches, the tester verifies the coder's run, nobody re-probes.
The planner's counts in §0 are the researcher's probe numbers, not
a second probe. The optimizer and publisher reuse the tester's
verified figures verbatim (row counts, crash totals, hotspot
cells, factor shares); nobody recomputes a finding from scratch —
a spot-check from the committed CSVs is the most that is ever
needed. Each handoff carries its own output + the one upstream
file the next role must read (brief + plan for the coder, report for
the optimizer), not the whole history. Minimal edits: fix clear
gaps only; do not refactor working code; do not add dependencies;
do not re-run a live fetch when the data is already verified in the
tree.

## 14. Dependencies (pinned — coder verifies exact versions in the venv)

Versions below are copied from the Day 28 verified set
(2026-12-05) for the shared packages; **no package is new this
day**, so the coder pins them to the exact `==` versions installed
in the build venv that actually ran, and records it — **do not
guess a version number for a package never installed in this
portfolio**. The optimizer pins the final `requirements.txt` to the
venv-verified versions before handoff. (Note: the day-29 scaffold
`requirements.txt` still carries the Day 1 versions — numpy 2.5.4,
streamlit 1.66.1, no pytest-cov — the coder updates it to the
Day 28 verified set below.)

| Package | Version | Note |
|---|---|---|
| pandas | == 3.1.1 | Day 28 verified |
| numpy | == 2.5.5 | Day 28 verified |
| matplotlib | == 3.11.2 | Day 28 verified |
| plotly | == 7.1.0 | Day 28 verified; the cell map (§3.2) |
| streamlit | == 1.67.0 | Day 28 verified |
| requests | == 2.34.2 | Day 28 verified; Socrata fetch |
| pytest | == 9.2.0 | Day 28 verified |
| pytest-cov | == 7.1.0 | Day 28 verified |
| jupyter | == 1.1.1 | Day 28 verified |
| nbformat | == 5.11.1 | Day 28 verified |

NOT used this day (do not add): pyarrow, pyshp, pyproj,
scikit-learn, scipy, statsmodels, folium, geopandas. No new
runtime dependency without a plan change. Dev tools (ruff, black,
mypy) stay pinned once in the portfolio-root
`requirements-dev.txt`.
