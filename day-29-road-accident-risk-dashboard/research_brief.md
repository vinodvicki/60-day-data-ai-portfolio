# Day 29 — Road Accident Risk Dashboard: Research Brief

**Status:** VERIFIED — researcher stage complete, 2026-12-06 (probes run this day).
**Business question:** Where, when, and why do NYC road crashes keep recurring — and which locations, times, and contributing factors drive the most severe outcomes?
**Roadmap entry (Day 29, roadmap PDF p.5):** "Analyze crashes by time, location, and context to identify recurring safety problems." GitHub deliverable: "Crash hotspot map with incident summaries." Section core skills (Transportation & Mobility block, shared): GIS, temporal analytics, SQL, prediction. Suggested data: NYC TLC trip records; municipal open-data portals.

## 1. Primary data source — VERIFIED

**NYC Open Data — Motor Vehicle Collisions – Crashes** (NYPD, Socrata)

- Dataset page / metadata: `https://data.cityofnewyork.us/d/h9gi-nx95` (metadata API `https://data.cityofnewyork.us/api/views/h9gi-nx95` — **HTTP 200**, probed 2026-12-06)
- API endpoint: `https://data.cityofnewyork.us/resource/h9gi-nx95.json`
- **No API key / app token required.** Socrata public endpoint; an app token is optional and NOT needed. Default page size is 1,000 rows per call; use `$limit` + `$offset` paging.
- **Total rows: 2,310,425** (`$select=count(*)` — probed 2026-12-06)
- **Date coverage: 2012-07-01 → 2026-12-02** (`min(crash_date)` / `max(crash_date)` — probed 2026-12-06). Latest crash_date is 4 days before the probe date, so data lag is ~2–4 days; the dashboard must state its data-as-of date.
- **29 columns.** All columns the dashboard needs are confirmed present (from the metadata column list, probed 2026-12-06):

| Column | Type / notes |
|---|---|
| `crash_date` | date (ISO `YYYY-MM-DDT00:00:00.000`) |
| `crash_time` | time string `HH:MM` |
| `borough` | `MANHATTAN`, `BROOKLYN`, `QUEENS`, `BRONX`, `STATEN ISLAND` (uppercase; may be blank) |
| `zip_code` | string |
| `latitude`, `longitude` | string numerics; **NULL on ~0.7% of rows** (see §5) |
| `location` | nested `{latitude, longitude, human_address}` — use `latitude`/`longitude` instead |
| `on_street_name`, `off_street_name`, `cross_street_name` | street context for incident summaries |
| `contributing_factor_vehicle_1` … `_5` | e.g. `Driver Inattention/Distraction`; `Unspecified` / `Does Not Apply` are common — treat as "unknown", never as a cause |
| `vehicle_type_code1` … `vehicle_type_code_5` | e.g. `4 dr sedan`, `Delivery Truck` |
| `number_of_persons_injured`, `number_of_persons_killed` | totals |
| `number_of_pedestrians_injured/killed`, `number_of_cyclist_injured/killed`, `number_of_motorist_injured/killed` | severity split |
| `collision_id` | unique row key (string hash) |

- Sample row verified (one row, `$limit=1`, probed 2026-12-06): crash 2026-12-02 15:30, QUEENS, zip 11101, lat 40.746082 / lon −73.92855, 43 AVE × 36 ST, 1 person injured (motorist), factor `Driver Inattention/Distraction`, vehicle `Delivery Truck` / `4 dr sedan`.

### Exact query parameters for the coder (copy verbatim)

Base: `https://data.cityofnewyork.us/resource/h9gi-nx95.json`

- **Analysis window (recommended): most recent 12 months, 2025-12-03 → 2026-12-02** — **84,509 rows** (`$select=count(*)` with the `$where` below, probed 2026-12-06). This is the complete recent year up to the latest available date.
- Window count query:
  ```
  ?$select=count(*)&$where=crash_date between '2025-12-03T00:00:00.000' and '2026-12-02T23:59:59.999'
  ```
- Paged fetch (repeat with `$offset` stepping by 1,000 until fewer than 1,000 rows return):
  ```
  ?$limit=1000&$offset=<N>&$where=crash_date between '2025-12-03T00:00:00.000' and '2026-12-02T23:59:59.999'&$order=collision_id
  ```
  Expected pages: 85 (84,509 / 1,000). Fetch only the columns listed in §1 — add `$select=crash_date,crash_time,borough,zip_code,latitude,longitude,on_street_name,cross_street_name,contributing_factor_vehicle_1,contributing_factor_vehicle_2,vehicle_type_code1,vehicle_type_code2,number_of_persons_injured,number_of_persons_killed,number_of_pedestrians_injured,number_of_pedestrians_killed,number_of_cyclist_injured,number_of_cyclist_killed,number_of_motorist_injured,number_of_motorist_killed,collision_id` to keep each page small.
- Latest-date check (run at build time, record in `data_source.json`):
  ```
  ?$select=max(crash_date)
  ```
- Rate limits / polite use: Socrata public (no-token) limit is 1,000 rows per call; no documented requests-per-second cap for this dataset, but keep calls sequential with a short pause (~0.5 s) between pages, retry once after a brief wait on a 5xx / "Service unavailable" response (see caveat below), and stop after 3 failed retries — then use the synthetic fallback (§4). Total fetch is ~85 small calls; do not parallelise aggressively.

## 2. Secondary source — VERIFIED (borough boundaries for the hotspot map)

**NYC Open Data — Borough Boundaries** (dataset `gthc-hcne`)

- Metadata API `https://data.cityofnewyork.us/api/views/gthc-hcne` — **HTTP 200**; endpoint `https://data.cityofnewyork.us/resource/gthc-hcne.json`
- **5 rows** (one per borough), `$select=count(*)` probed 2026-12-06.
- Fields: `borocode`, `boroname` (note spelling — **not** `boro_name`), `shape_area`, `shape_leng`, `the_geom` (MultiPolygon, lon/lat coordinates).
- Fetch once, no paging needed: `?$limit=5`. Use only as a map backdrop / borough join; the crash points themselves carry lat/lon, so this is optional context, not a dependency.
- NOTE: the commonly cited id `7t3b-ywvw` for this dataset is **wrong — HTTP 404, "dataset.missing"** (probed 2026-12-06). Do not use it. Correct id is `gthc-hcne` (found via the Socrata catalog API search for "borough boundaries").

## 3. Metrics to compute (definitions the planner/coder reuse verbatim)

All metrics are computed on the 12-month window (2025-12-03 → 2026-12-02, 84,509 crashes) unless stated otherwise. Counts are of crashes (rows), not vehicles.

- **Crash volume:** total crashes in window; crashes per month; crashes per day-of-week (Mon–Sun); crashes per hour of day (0–23, from `crash_time`).
- **Severity:** `persons_injured = SUM(number_of_persons_injured)`; `persons_killed = SUM(number_of_persons_killed)`; injury rate = injured / crashes; fatality rate = killed / crashes. Severity split: pedestrian / cyclist / motorist injured and killed separately (the six `number_of_*` columns).
- **Hotspot (map):** grid-cell counts, consistent with Day 28's z-score approach but kept simple — bin geocoded crashes into ~0.01° lat/lon cells (≈1.1 km), count crashes per cell, compute the mean and standard deviation of cell counts across populated cells, and flag a cell a **hotspot when count ≥ mean + 2 × SD** (z ≥ 2). Report the top 10 hotspot cells with centre lat/lon, crash count, z-score, and the most common `on_street_name` in the cell. Cells with < 5 crashes are never hotspots (small-number guard). Only rows with non-null lat/lon enter the map (see §5).
- **Street-level summary:** top 10 `on_street_name` values by crash count (with borough), each with crashes, persons injured, persons killed.
- **Contributing factors:** share of crashes by `contributing_factor_vehicle_1` (top 10, excluding `Unspecified` from the ranked list but reporting its share separately as "unknown factor"); also report the share of crashes where factor 1 is `Unspecified`.
- **Vehicle mix:** share of crashes by `vehicle_type_code1` (top 10).
- **Borough comparison:** crashes, crashes per borough share, persons injured/killed per borough; borough is a label only — no per-capita rate (no population denominator is fetched).
- **Temporal pattern:** peak hour(s) and peak day-of-week; month-over-month trend line over the 12 months.
- **Prediction (roadmap skill, descriptive only):** no predictive model is promised beyond the roadmap entry — the hotspot z-score rule above is the extent of "prediction" for this day. Do not add a trained model.

## 4. Licence / attribution

- NYC Open Data (NYPD Motor Vehicle Collisions – Crashes; Borough Boundaries) — public open data, City of New York. Attribution to record in `data/README.md` and the dashboard footer: "Source: NYC Open Data, NYPD Motor Vehicle Collisions – Crashes (data.cityofnewyork.us), accessed 2026-12-06. Data as of 2026-12-02."
- No licence fee, no key, no registration.

## 5. Synthetic-fallback note (labelled, seed 42)

Use ONLY if the live Socrata API is unreachable at build time after the retry rule in §1 (3 failed retries). The generator must produce a file clearly labelled synthetic (`data/raw/crashes_synthetic.json`, `synthetic: true`, `seed: 42` in `data_source.json`, per the portfolio data-commit rule — synthetic output is git-ignored and must never overwrite a live fetch).

- **Row count:** 5,000 rows.
- **Schema:** exactly the live columns listed in §1 (`crash_date`, `crash_time`, `borough`, `zip_code`, `latitude`, `longitude`, `on_street_name`, `cross_street_name`, `contributing_factor_vehicle_1`, `contributing_factor_vehicle_2`, `vehicle_type_code1`, `vehicle_type_code2`, `number_of_persons_injured`, `number_of_persons_killed`, `number_of_pedestrians_injured`, `number_of_pedestrians_killed`, `number_of_cyclist_injured`, `number_of_cyclist_killed`, `number_of_motorist_injured`, `number_of_motorist_killed`, `collision_id`).
- **Value ranges (seed 42, `random.Random(42)` / `numpy.random.default_rng(42)`):**
  - `crash_date`: uniform over 2025-12-03 → 2026-12-02; `crash_time`: uniform `00:00`–`23:59`, with a realistic evening-peak weight (e.g. 2× weight 16:00–19:00).
  - `borough`: weighted Manhattan 0.28, Brooklyn 0.27, Queens 0.24, Bronx 0.14, Staten Island 0.07.
  - `latitude`: 40.55–40.92; `longitude`: −74.05–−73.70 (NYC bounding box); ~0.7% of rows NULL lat/lon to mirror the live gap.
  - `on_street_name` / `cross_street_name`: drawn from a fixed list of ~20 real NYC street names (e.g. Broadway, 5th Ave, Queens Blvd, Atlantic Ave, Fordham Rd) — do not invent plausible-sounding fake streets.
  - `contributing_factor_vehicle_1`: weighted — Driver Inattention/Distraction 0.28, Failure to Yield Right-of-Way 0.12, Following Too Closely 0.08, Backing Unsafely 0.06, Passing or Lane Usage Improper 0.05, Traffic Control Disregarded 0.05, Unspecified 0.25, other 0.11.
  - `vehicle_type_code1`: 4 dr sedan 0.45, Sport utility / station wagon 0.20, Pick-up Truck 0.08, Taxi 0.05, Bus 0.03, other 0.19.
  - Injuries: ~18% of rows have `number_of_persons_injured` ≥ 1 (mostly 1, rarely 2–3); `number_of_persons_killed` = 1 on ~0.3% of rows, else 0. Pedestrian/cyclist/motorist splits must sum to the totals per row.
  - `collision_id`: unique string per row (e.g. `synthetic-<i>`).
- The dashboard must display a visible "SYNTHETIC DATA — live API unreachable at build time" banner when this fallback is used.

## 6. Caveats (verified)

- **Intermittent Socrata "Service unavailable":** during probing, 3 of ~10 queries returned `{"message":"Service unavailable","errorCode":"service-unavailable"}` and the identical query succeeded on retry seconds later (e.g. `$select=min(crash_date)`, `$limit=1` sample, `$order=crash_date DESC`). This is transient, not a dead endpoint. The coder must implement retry-with-backoff (1 retry after ~5 s, then up to 3 attempts total) and treat only repeated failure as a trigger for the §4 fallback.
- **Missing coordinates:** in the recommended window, **594 of 84,509 rows (0.70%) have NULL latitude** — these rows are included in all temporal/factor/severity metrics but excluded from the map and hotspot counts. Report the excluded count in the dashboard.
- **Missing borough:** some rows have a blank `borough`; group those as "Unknown" rather than dropping them.
- **`Unspecified` contributing factor:** a large share of crashes carry `Unspecified` / `Does Not Apply` — report it as unknown, never interpret it as a cause.
- **Data lag:** latest crash_date at probe time was 2026-12-02 (4 days before the probe). The coder must re-check `max(crash_date)` at build time and record the actual as-of date; do not hard-code 2026-12-02 as the window end if newer data exists — shift the 12-month window to end at the verified max date.
- **NYC TLC trip records** (roadmap's other suggested source) were NOT needed: the crash dataset alone covers the roadmap problem ("crashes by time, location, and context"). Do not fetch TLC data for this day.

## 7. Verification status

- [x] Endpoints confirmed against the official source (NYC Open Data / Socrata), probed 2026-12-06 — see §1–§2
- [x] Row counts, date coverage, column list, sample row verified by live probe (not docs alone)
- [x] Secondary source verified; wrong borough-boundaries id (`7t3b-ywvw`, HTTP 404) recorded so no later role re-searches it
- [x] Analysis window and exact query parameters written down (§1)
- [x] Metric definitions fixed (§3); synthetic fallback parameters fixed (§5)
- [ ] Unverified conflict: none open. The only anomaly is the transient "Service unavailable" responses — resolution is the retry rule in §1, to be exercised by the coder at build time.
