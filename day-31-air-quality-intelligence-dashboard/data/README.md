# Data provenance — Day 31 Air Quality Intelligence Dashboard

## Source

- **Provider:** US Environmental Protection Agency, Air Quality System
  Data Mart (EPA AirData pre-generated daily files).
- **Files fetched (keyless, no registration, no API key):**
  - `https://aqs.epa.gov/aqsweb/airdata/daily_88101_2023.zip`
  - `https://aqs.epa.gov/aqsweb/airdata/daily_88101_2024.zip`
  - Parameter code 88101 = PM2.5 – Local Conditions.
- **Access date:** 2026-12-08. **Window:** 2023-01-01 to 2024-12-31
  (731 days: 365 + 366).
- **Licence:** public domain (US federal government work). No key, no fee,
  no registration for the pre-generated files.
- **Attribution:** "US Environmental Protection Agency. Air Quality System
  Data Mart [internet database] available via
  https://www.epa.gov/outdoor-air-quality-data. Accessed December 8, 2026."

## Fetch outcome

- Live fetch succeeded on 2026-12-08 (2 requests, 0 retries, ~7 s of
  download time inside the pipeline; the EPA server itself is slow).
- Rows downloaded: **847,162** (2023) + **740,924** (2024) = 1,588,086.
- Rows kept after filtering to the 12 resolved sites and deduping to one
  row per site-day: **8,062**.
- `data_source.json` is the fetch record (source, URLs, access date,
  resolved site keys, substitutions, measured row counts, AQI cross-check
  rates, `synthetic: false`, `seed: null`).

## Resolved sites (plan.md §3.3 rule, measured)

For each listed city, the site+POC with the most observed days (distinct
dates) across 2023–2024; tie-break lowest Site Num, then lowest POC.
"Los Angeles (Downtown)" uses the Los Angeles-city site with the most
observed days (no LA site name contains "Downtown" or "Central Los
Angeles").

| City (plan) | EPA site name | Site key (state-county-site-POC) | Lat / Lon | Observed days | Coverage |
|---|---|---|---|---|---|
| San Francisco | San Francisco | 6-75-5-3 | 37.76595, -122.39904 | 684 | 93.57% |
| Oakland | Oakland | 6-1-9-3 | 37.74307, -122.16993 | 726 | 99.32% |
| San Jose | San Jose - Jackson | 6-85-5-3 | 37.34850, -121.89490 | 720 | 98.50% |
| Sacramento | Sacramento-Bercut Drive | 6-67-15-3 | 38.59332, -121.50379 | 721 | 98.63% |
| Stockton | Stockton - University Park | 6-77-1003-3 | 37.96158, -121.28141 | 705 | 96.44% |
| Fresno | Fresno - Garland | 6-19-11-3 | 36.78538, -119.77321 | 727 | 99.45% |
| Bakersfield | Bakersfield-Golden / M St | 6-29-10-3 | 35.38557, -119.01501 | 720 | 98.50% |
| Los Angeles (Downtown) | Los Angeles-North Main Street | 6-37-1103-3 | 34.06659, -118.22688 | 726 | 99.32% |
| Long Beach | Long Beach-Route 710 Near Road | 6-37-4008-1 | 33.85966, -118.20071 | 687 | 93.98% |
| Riverside | Rubidoux (substitution, see below) | 6-65-8001-3 | 33.99958, -117.41601 | 726 | 99.32% |
| San Bernardino | San Bernardino | 6-71-9004-1 | 34.10668, -117.27406 | 232 | 31.74% |
| San Diego | San Diego - Sherman Elementary School | 6-73-1026-3 | 32.71018, -117.14266 | 688 | 94.12% |

**Substitution (1):** the city of Riverside has no PM2.5 (88101) site in
the downloaded files, so the Riverside slot uses the same-county site
with the most observed days — Rubidoux (Riverside County, 65-8001, POC 3,
726 days) — per plan.md §3.3. Recorded in `data_source.json`
(`substitutions`) and in `sites.csv` (`substituted: true`).

**Coordinates:** Latitude/Longitude from the EPA file, datum **NAD83**
(effectively WGS84 for dashboard mapping at this scale).

## Row counts and coverage

- `data/processed/pm25_daily.csv`: 8,062 rows × 16 columns, 889,530 bytes
  (under the 1 MB limit). Columns: `state_code`, `county_code`,
  `site_num`, `poc`, `site_name`, `city` (EPA City Name), `state`,
  `latitude`, `longitude`, `date_local`, `pm25_mean`, `pm25_max`,
  `aqi_file`, `aqi`, `observation_count`, `observation_percent`. Floats
  rounded to 2 dp; lat/lon to 5 dp. Note the 16th column `aqi` (final AQI
  used everywhere) alongside `aqi_file` — required by plan.md §2.3 ("the
  processed frame keeps both columns"); §3.4's 15-column list omits it.
- Other processed files: `sites.csv` (12 rows), `site_scorecard.csv`
  (12 rows), `monthly_summary.csv` (432 rows: site × year × month plus
  pooled-across-years rows flagged `year = "pooled"`),
  `aqi_category_summary.csv` (72 rows), `naive_baseline.csv` (144 rows),
  `pm25.sqlite` (892,928 bytes; tables `pm25_daily` + `site_scorecard`).
- Total committed data: ~1.8 MB (under the ~2 MB budget and the 5 MB
  per-day-folder rule).
- **Coverage:** expected 731 days per site. Worst: San Bernardino 232
  (31.74%); best: Fresno 727 (99.45%). Full-day share (Observation
  Percent = 100.0) ranges 81.29% (San Francisco) to 100.00% (San
  Bernardino, Long Beach); mean Observation Percent 97.12%–100.00%.
  Missing days (no row) and partial days (Observation Percent < 100)
  are reported separately — 849 of 8,062 observed days (10.5%) are partial.

## How one row per site-day is built (measured, 2026-12-08)

The EPA daily file carries several rows per monitor-day (Sample Duration
"1 HOUR", "24-HR BLK AVG", "24 HOUR"). One row per site-day is built by
merging them:

- `pm25_mean` and `aqi_file` come from the **"24-HR BLK AVG"** row when
  present — the 24-hour-standard daily value the file AQI was computed
  from, so the kept mean and the file AQI are mutually consistent.
  Fallback: "1 HOUR", then "24 HOUR".
- `pm25_max`, `observation_count`, `observation_percent` come from the
  **"1 HOUR"** row when present — the hourly-completeness record.
  This matters: on 726 of the 7,020 days with both row types (10.3%),
  the 1 HOUR row shows a partial day (Observation Percent < 100) while
  the BLK AVG row shows 100.0 (one 24-hour block sample, complete by
  construction). Taking completeness from the BLK AVG row would hide
  those partial days and make `pm25_max` equal the mean.
- The BLK AVG mean and the 1 HOUR mean differ only by the 0.1 rounding
  (mean |diff| 0.046 µg/m³, max 0.096).

## AQI — measured deviation from plan.md §2.2 (documented, not silent)

The plan's breakpoint table is the **pre-2024** EPA table (Good up to
12.0 µg/m³). The downloaded files' AQI values match the EPA's **2024
revised** breakpoints (Good up to 9.0 µg/m³; USG 35.5–55.4; Unhealthy
55.5–125.4; Very Unhealthy 125.5–225.4; Hazardous 225.5–325.4):

- Cross-check (computed vs file AQI, exact match, rows where both exist):
  **100.0%** with the 2024 revised table, **1.25%** with the plan's
  pre-2024 table — measured 2026-12-08 over all 83,268 California
  24-HR BLK AVG rows with a file AQI (100.00% in 2023, 99.99% in 2024;
  the 4 mismatches in 2024 are extreme-event rows, e.g. Big Bear
  2024-09-11 at 372.1 µg/m³ carries file AQI 593 — the EPA extrapolates
  the top band linearly above 500, and this pipeline does the same).
- The pipeline therefore implements the 2024 revised breakpoints, so the
  `aqi` column is internally consistent (file values and computed values
  on the same scale). Both match rates are recorded in
  `data_source.json` (`aqi_cross_check_match_rate_pct` = 100.0,
  `aqi_cross_check_pre_2024_table_match_rate_pct` = 1.25).
- Concentrations are truncated to 1 decimal place before the breakpoint
  formula, per EPA practice — the tables have 0.1-wide gaps between
  bands (9.0 → 9.1), and an untruncated 2-decimal mean such as 9.02
  would otherwise fall through every band (it once produced AQI −130;
  now correctly 50).
- File AQI is present on 7,939 of 8,062 rows; AQI is computed from the
  daily mean on the remaining 123 rows. The file value is never
  overwritten.

## Sources NOT used

- **NOAA Climate Data Online: not used.** The probe (2026-12-08)
  returned HTTP 400 "Token parameter is required" — a token (free signup)
  is required and no account was created for this task. Seasonal patterns
  come from monthly PM2.5 means, not from a weather join.
- **Census population data: not used.** The probe (2026-12-08) returned
  HTTP 302 to `missing_key.html` (`X-DataWebAPI-KeyError: 1`) — a key
  appears to be required. Population context is optional and is dropped;
  the site comparison stands on its own.

## Synthetic fallback (not used — live fetch succeeded)

If a yearly ZIP is unreachable or returns non-200 twice (after backoff),
the pipeline switches to a labelled-synthetic dataset (seed 42, first 10
cities of plan.md §3.3, ~8,000 rows, coastal base ~6–9 µg/m³,
valley/inland ~10–14 µg/m³, winter ×1.35 / summer ×0.75 seasonal
multiplier, lognormal noise, ~4% missing days, ~4% partial days).
Synthetic output goes to `data/raw/pm25_daily_synthetic.csv`
(git-ignored) and `data_source.json` records `synthetic: true, seed: 42`;
README, dashboard and notebook all carry a "SYNTHETIC" banner. The
fallback did **not** fire for this build (`synthetic: false`).

## Commit rule for data files

- Small data IS committed: files under 1 MB each (under 5 MB per day
  folder) are part of the deliverable — `.gitignore` must NOT exclude
  `data/`. Anything larger must be `.gitignore`d and regenerated by the
  pipeline; record how to re-fetch it here.
- The two yearly ZIPs (~9.9 MB + ~8.4 MB) are a local build cache in
  `data/raw/` and are **git-ignored** (`data/raw/*.zip`); they are
  re-downloaded by `python src/data_pipeline.py`, and the committed
  `data/processed/pm25_daily.csv` is the provenance record.
- `python src/data_pipeline.py --offline` rebuilds all processed files
  from the committed subset CSV with no network (verified byte-identical
  for all 6 CSVs, SQLite identical by content) and does not rewrite
  `data_source.json`.

## Manual validation (one metric, by hand)

Hand-validated by the tester (see `test_report.md`): one site's annual
mean PM2.5 recomputed by hand from `data/processed/pm25_daily.csv`.

## Versions used for this build

- Python 3.12.3; pandas 3.1.1; numpy 2.5.5; matplotlib 3.11.2;
  plotly 7.1.0; streamlit 1.67.0; requests 2.34.2; pytest 9.2.0;
  pytest-cov 7.1.0; jupyter 1.1.1; nbformat 5.11.1 (all pinned in
  `requirements.txt`, verified in the day folder's `.venv`).
- Dev tools (portfolio-root `requirements-dev.txt`): ruff 0.17.4,
  black 26.10.1, mypy 2.4.1.
