# Day 31 — Air Quality Intelligence Dashboard: Build Plan

**Status:** PLANNER COMPLETE — 2026-12-08 (Tue, ~06:00 PST).
**Source of truth:** `research_brief.md` (stage 1, verified 2026-12-08) + this plan.
**Rule:** If brief and plan disagree, the plan wins and the difference is noted
(§11). **No extra web searches** — the coder reuses the brief + this plan only.
**Roadmap entry (verbatim):** Day 31 | Air Quality Intelligence Dashboard —
"Compare PM2.5/AQI trends across monitoring sites, highlighting seasonal
patterns and missingness." GitHub deliverable: Pollution trends dashboard and
map. Core skills: NOAA data, GIS, forecasting, spatial visualization.
**Suggested data (roadmap):** NOAA Climate Data; EPA AirData; Census
population data — **NOAA and Census NOT used (key-gated, brief §1.3); see §3.1.**

## 1. Problem

California's air looks clean on a statewide average and dirty on a bad day in
the wrong valley — and the monitoring record itself has holes. This project
compares, from two full years of EPA daily PM2.5 data, **how fine-particulate
pollution and AQI vary across 12 California monitoring sites, how they move
with the seasons, and how complete the record is at each site.**

Questions the dashboard / analysis answers:

1. **Which of the 12 sites breathe the dirtiest air, and by how much?** Ranked
   site scorecard (annual mean PM2.5, annual mean AQI, days in each AQI
   category, exceedance days), with the best-vs-worst gap in µg/m³ and AQI
   points, every ranking carrying its n (observed days).
2. **How do PM2.5 and AQI move with the seasons?** Monthly mean PM2.5 and AQI
   per site and pooled, both years shown separately (2023 vs 2024), plus the
   winter (Dec–Feb) vs summer (Jun–Aug) gap in µg/m³ and AQI points.
3. **How complete is the record at each site?** Expected vs observed days per
   site (731 expected), coverage %, full-day share (Observation Percent =
   100.0), mean Observation Percent — missing days and partial days reported
   separately, never conflated; worst-5 and best-5 sites by coverage.
4. **What PM2.5 should a reader naively expect at site S in month M?** A
   clearly-labelled naive seasonal baseline (the 2023–2024 mean for S in M) —
   a baseline, **not a forecast**, with no accuracy claim (§2.4).

## 2. Audience / decision-maker

- **Primary: a California resident / public-health reader** comparing air
  quality across places they live, work, or travel in — the scorecard and map
  tell them which sites run dirtiest, when the bad months are, and how much
  to trust each site's record.
- **Secondary: an environmental-data reader** (illustrative) — the
  missingness tables show where the monitoring record itself is thin.
- **Portfolio audience:** the project demonstrates GIS, temporal/seasonal
  analytics, SQL, and honest handling of the "forecasting" skill on
  descriptive data.

### 2.1 What is NOT built (scope guardrails)

- No site outside the fixed 12-site California list (§3.2) — do not "fix"
  coverage by adding sites, states, or the national file.
- No 2025 data: the window is **2023–2024 only** (two complete years). 2025
  coverage is unmeasured (brief §5); do not hard-code it.
- No hourly data: the 66 MB hourly file is explicitly not used (brief §1.2).
- No population context: the Census angle is **dropped** (Census API
  key-gated in the probe, brief §1.3). Do not block the build on Census.
- No NOAA fetch: NOAA CDO is token-gated (brief §1.3). Seasonal patterns
  come from monthly PM2.5 means, not from a weather join.
- **No trained PM2.5 forecast / no ML model.** The roadmap's problem
  statement is descriptive (trends, seasonal patterns, missingness). Do not
  force one.

### 2.2 Metric definitions (copied VERBATIM from research_brief.md §2)

Definitions (PM2.5 in µg/m³ unless stated; AQI is the EPA Air Quality Index,
dimensionless):

- **Daily mean PM2.5** = file `Arithmetic Mean` per site-day (already computed
  by EPA from hourly observations). Use as-is; do not recompute from hourly
  data.
- **AQI** = file `AQI` where populated; otherwise computed from the daily mean
  using the EPA PM2.5 24-hour breakpoints (Good 0–50 for 0.0–12.0 µg/m³;
  Moderate 51–100 for 12.1–35.4; Unhealthy for Sensitive Groups 101–150 for
  35.5–55.4; Unhealthy 151–200 for 55.5–150.4; Very Unhealthy 201–300 for
  150.5–250.4; Hazardous 301–500 for 250.5–500.4). The coder must cross-check
  computed AQI against file AQI on rows where both exist and report the match
  rate; any mismatch is a defect to report, not silently overwrite.
- **AQI category** (from AQI value): Good (0–50), Moderate (51–100), USG
  (101–150), Unhealthy (151–200), Very Unhealthy (201–300), Hazardous
  (301–500).
- **Missingness (the roadmap's explicit ask):** per site, `expected_days` =
  days in the analysis window (731 for 2023–2024), `observed_days` = days
  with a row, `coverage_pct = observed_days / expected_days × 100`; plus
  `full_days_pct` = share of observed days with `Observation Percent` =
  100.0, and mean `Observation Percent` per site. Report the worst-5 and
  best-5 sites by coverage. A site-day with no row is a missing day; a row
  with `Observation Percent` < 100 is a partial day — the two must be
  reported separately, never conflated.
- **Seasonal pattern:** monthly mean PM2.5 and monthly mean AQI per site (and
  pooled across sites), plus monthly share of days by AQI category; winter vs
  summer comparison (Dec–Feb vs Jun–Aug) with the gap in µg/m³ and in AQI
  points. Two years of data = two observations per month — show both years,
  do not average them away without showing the year split.
- **Site comparison:** rank sites by annual mean PM2.5, annual mean AQI,
  days in each AQI category, and coverage %; best vs worst site with the gap.
  Site ranking must carry the n (observed days).
- **Trend:** year-over-year change 2023 → 2024 in annual mean PM2.5 and in
  days USG-or-worse, per site and pooled. This is a two-point comparison, not
  a trend line — label it as such.
- **GIS:** site map (lat/lon) coloured by annual mean PM2.5 or mean AQI,
  sized or annotated by coverage %; a site with low coverage must be visually
  distinguishable (it is a data-quality fact, not a clean-air fact).
- **SQL:** the analysis should include at least one SQL query (e.g.
  DuckDB/SQLite over the filtered frame) producing the site scorecard — the
  roadmap's core skills include spatial/temporal analytics and the portfolio
  standard is to exercise SQL where a day lists it. GIS + SQL are both served
  by the site table + map.

### 2.3 Plan-fixed metric decisions (planner's additions — §11)

- **Exceedance days (FIXED thresholds):** per site and pooled, count days
  with daily mean PM2.5 **> 12.0 µg/m³** (EPA NAAQS annual-standard level)
  and days with daily mean PM2.5 **> 35.0 µg/m³** (EPA NAAQS 24-hour
  standard level). Both counts are reported side by side in the scorecard;
  the dashboard labels both thresholds with their standard names. A day
  counts once per threshold; the two counts are never merged into one
  "exceedance" number.
- **AQI handling (FIXED — brief's hybrid, restated):** use the file `AQI`
  where populated; compute AQI from the daily mean via the §2.2 breakpoints
  where the file value is missing. The processed frame keeps both columns:
  `aqi_file` (file value or null) and `aqi` (final value used everywhere).
  Cross-check: computed vs file AQI on rows where both exist; report the
  match rate (exact-match share) in `data_source.json` and the notebook. A
  match rate below 95% is a defect to report, not silently overwrite.
- **Annual means are observed-day means:** annual mean PM2.5 / AQI = mean
  over observed days only, always shown with `observed_days` / 731 beside
  it. Never impute missing days.
- **Winter / summer:** winter = Dec–Feb, summer = Jun–Aug (calendar months;
  Dec 2023 + Jan–Feb 2024 and Dec 2024 + Jan–Feb 2023 are NOT pooled across
  the year boundary — each winter is the Dec of year Y plus Jan–Feb of year
  Y+1 where available; the pooled winter-vs-summer gap uses all Dec/Jan/Feb
  days vs all Jun/Jul/Aug days in the window, labelled as such).
- **Naive seasonal baseline (INCLUDED — §11.5):** "expected PM2.5 for site S
  in month M = the 2023–2024 mean PM2.5 for S in M", in
  `data/processed/naive_baseline.csv` (site × month, with n per cell) + a
  labelled dashboard panel. Cells with n < 10 observed days are flagged
  "low-n — do not use". Labelled as a same-sample baseline, **not a
  forecast**, with no accuracy claim.

### 2.4 "Forecasting" skill — honest scope (verbatim from brief §2)

The roadmap lists forecasting as a core skill, but the day's problem
statement is descriptive (trends, seasonal patterns, missingness) and **no
ML forecast is specified**. Do not train a model. The only defensible
forward-looking element is a **naive seasonal baseline** — "expected PM2.5
for site S in month M = the 2023–2024 mean for S in M" — labelled as a
same-sample baseline, not a forecast, with no accuracy claim. If the planner
includes it, it must be one clearly-labelled chart/table, not the headline.
(A genuine forecast would need exogenous drivers and a holdout evaluation,
which is out of scope for this day.)

This plan INCLUDES that naive seasonal baseline (§2.3, §11.5).

### 2.5 Attribution (required in README + dashboard + notebook — verbatim)

"US Environmental Protection Agency. Air Quality System Data Mart [internet
database] available via https://www.epa.gov/outdoor-air-quality-data.
Accessed December 8, 2026." (The coder updates the access date to the actual
download date.)

## 3. Data

### 3.1 Source decision — EPA AirData CHOSEN; NOAA / Census NOT USED (brief §0, §1.3)

- **Chosen: EPA AirData pre-generated daily files** (Air Quality System Data
  Mart), keyless, direct ZIP download, verified live 2026-12-08. Daily PM2.5
  (parameter code 88101) with latitude/longitude, daily mean, daily max, AQI,
  and observation completeness per site-day — exactly what the roadmap asks
  for.
- **NOAA Climate Data Online: not used** — token required (HTTP 400 "Token
  parameter is required", brief §1.3). No account is created for this task.
  Seasonal patterns come from monthly PM2.5 means; do not add a NOAA fetch
  to "tick the box".
- **Census population data: not used** — the Census API probe returned HTTP
  302 to `missing_key.html` (brief §1.3). Population context is optional and
  is dropped for this dashboard; site comparison stands on its own. Do not
  block the build on Census.
- **Rejected as primary (evidence in brief §1.3):** OpenAQ v3 (401, key
  required), AirNow (401, key required), EPA AQS Data Mart API (400, key
  required — the pre-generated files carry the same data with no key).

### 3.2 Primary source — EPA AirData daily PM2.5 files (verified live 2026-12-08, keyless)

| Item | Value (from brief §1.1–1.2 — copy, do not re-verify) |
|---|---|
| File index page | `https://aqs.epa.gov/aqsweb/airdata/download_files.html` — HTTP 200, 386,197 bytes, ~11.3 s response (EPA server is slow — allow ≥ 60 s timeouts) |
| Data file URL pattern | `https://aqs.epa.gov/aqsweb/airdata/daily_88101_<YYYY>.zip` (88101 = PM2.5 - Local Conditions) |
| Auth | **None required.** No key, no registration, no login. Public-domain US federal data (brief §3). |
| Format | ZIP containing one CSV (`daily_88101_YYYY.csv`), UTF-8, header row, `Date Local` as `YYYY-MM-DD` |
| Rate limit | **No published rate limit.** Static pre-generated downloads, not an API. Polite use: download each yearly file once, cache locally, one request at a time, retry transient failures with backoff, max 3 attempts. |
| Update cadence | Files are refreshed as AQS data is certified; the 2024 file's `Date of Last Change` values run into March 2025. Treat the file as a snapshot dated by its download date. |
| Stop condition | If a yearly ZIP returns non-200 twice in a row, stop and use the labelled-synthetic fallback (§3.5). |

**Files verified live (all HTTP 200, 2026-12-08):**

| File | Probe result |
|---|---|
| `daily_88101_2024.zip` | 200, **8,405,604 bytes**, downloaded in full and parsed: **740,924 rows**; 1,555 site+POC combos; 53 states/territories; 2024-01-01 → 2024-12-31 (366 days); AQI on 398,048 rows (53.7%); `Observation Percent` = 100.0 on 707,877 rows (95.6%) |
| `daily_88101_2023.zip` | 200, `Content-Length: 9,919,616` (HEAD only — not downloaded) |
| `daily_88101_2025.zip` | 200, `Content-Length: 8,647,326` (HEAD only) — **NOT fetched**; 2025 coverage is unmeasured and the window is 2023–2024 only (§3.2) |
| `hourly_88101_2024.zip` | 200, 66,347,589 bytes (HEAD only) — **not used** (66 MB, far over budget; hourly grain not needed) |

**Sample row (verified):** Fairhope, Alabama (site 01-003-0010, POC 3),
2024-01-02: `Arithmetic Mean` 8.41 µg/m³, `Observation Count` 10 of 24 hours,
`Observation Percent` 42.0, `1st Max Value` 20.7 µg/m³ at hour 23.

**Site key:** (`State Code`, `County Code`, `Site Num`, `POC`) uniquely
identifies a monitor; `Local Site Name` + `City Name` is the human label;
`Latitude`/`Longitude` give the map position (Datum NAD83 — effectively
WGS84 for dashboard mapping at this scale; note the datum in `data/README.md`).

**Fetch plan (FIXED by this plan, §11.4):** download `daily_88101_2023.zip`
and `daily_88101_2024.zip` (2 files, ~9–10 MB each zipped) to the
`data/raw/` cache, then filter to the fixed 12-site list (§3.3) and the
reduced column set (§3.4). Expected analysis frame: **~8,000–9,000 rows**
(12 sites × 731 days, minus missing days). **Do not hard-code a row count**
— the coder measures the real count on fetch and records it in
`data_source.json`.

**Seasonal coverage (honest limit):** two full calendar years (2023–2024)
give two observations of each season — enough to show seasonal patterns,
not enough to claim a climatology. Label it as a two-year seasonal
comparison on every surface. Do not claim multi-decade trends.

**GIS:** `Latitude`/`Longitude` are in the file itself, so the site map
needs no second source. `CBSA Name` gives metro context per site.

### 3.3 Fixed site list — 12 California sites (FIXED by this plan, §11.1)

The brief gives **no EPA site codes for California sites** (its only sample
row is Fairhope, AL) — so this plan fixes the sites **by city + county** and
the coder resolves the EPA site codes from the downloaded data under the
deterministic rule below. The list spans coastal / Bay Area / Central Valley /
LA Basin–Inland Empire, per the brief's recommendation:

| # | City | County | Setting |
|---|---|---|---|
| 1 | San Francisco | San Francisco | Coastal |
| 2 | Oakland | Alameda | Bay Area |
| 3 | San Jose | Santa Clara | Bay Area (south) |
| 4 | Sacramento | Sacramento | Northern valley |
| 5 | Stockton | San Joaquin | Central Valley |
| 6 | Fresno | Fresno | Central Valley |
| 7 | Bakersfield | Kern | Southern valley |
| 8 | Los Angeles (Downtown) | Los Angeles | LA Basin |
| 9 | Long Beach | Los Angeles | Coastal basin |
| 10 | Riverside | Riverside | Inland Empire |
| 11 | San Bernardino | San Bernardino | Inland Empire |
| 12 | San Diego | San Diego | Coastal (south) |

**Site-resolution rule (FIXED — the coder follows it exactly, no
re-interpretation):** for each listed city, take all rows in the downloaded
2023–2024 files with `State Name` = California, matching `County Name` and
`City Name` (case-insensitive; "Los Angeles (Downtown)" matches any Los
Angeles-city site whose `Local Site Name` contains "Downtown" or "Central
Los Angeles" — else the Los Angeles-city site with the most observed days).
Within a city, pick the single site+POC with the **most observed days
across 2023–2024**; tie-break by lowest `Site Num`, then lowest `POC`.
Record the resolved site key (`state_code`, `county_code`, `site_num`,
`poc`), `Local Site Name`, and lat/lon for all 12 sites in
`data/processed/sites.csv` and in `data_source.json`.
**Substitution rule:** if a listed city has no PM2.5 (88101) site in the
downloaded files, substitute the site in the same county with the most
observed days, and record the substitution (city → site used + reason) in
`data_source.json` and `data/README.md`. If fewer than 10 sites resolve
after substitution, proceed with what resolved (minimum 8) and record the
shortfall; do not invent sites. The 12-city list above is the plan; the
resolved 12 (or fewer) site keys are the measured fact.

### 3.4 Reduced column set + committed data sizes (FIXED)

**Reduced column set** (the only columns kept in the committed subset CSV —
15 columns, floats rounded to 2 dp):

`state_code`, `county_code`, `site_num`, `poc`, `site_name` (Local Site Name),
`city`, `state`, `latitude`, `longitude`, `date_local`, `pm25_mean`
(Arithmetic Mean), `pm25_max` (1st Max Value), `aqi_file` (file AQI or null),
`observation_count`, `observation_percent`.

**Committed data files and expected sizes** (measured by the coder on build;
estimates below are the plan's budget, not the recorded figures):

| File | Expected size | Notes |
|---|---|---|
| `data/processed/pm25_daily.csv` | ~0.7–1.0 MB | ~8,000–9,000 rows × 15 cols, floats 2 dp. **Must stay under 1 MB.** If it exceeds 1 MB, drop `pm25_max` and `aqi_file` first (document the drop in `data/README.md`); do not split the file to dodge the rule. |
| `data/processed/sites.csv` | < 5 KB | 12 rows: resolved site keys, names, lat/lon, coverage |
| `data/processed/site_scorecard.csv` | < 10 KB | 12 rows: ranking metrics (§2.2–2.3) |
| `data/processed/monthly_summary.csv` | < 30 KB | site × year-month means + pooled |
| `data/processed/aqi_category_summary.csv` | < 10 KB | site × AQI-category day counts + shares |
| `data/processed/naive_baseline.csv` | < 10 KB | site × month baseline means + n |
| `data/processed/pm25.sqlite` | < 1 MB | `pm25_daily` + `site_scorecard` tables |
| **Total committed data** | **< ~2 MB** | Well under the 5 MB per-day-folder rule |

**Raw ZIPs are large — git-ignored (Day 8/9 precedent):** the two yearly
ZIPs (~9.9 MB + ~8.4 MB zipped, ~150 MB unzipped nationally) are downloaded
to `data/raw/` as a build cache and are **git-ignored** (`data/raw/*.zip` in
`.gitignore`). They are re-downloaded at build time; the committed
`data/processed/pm25_daily.csv` is the provenance record for the analysis
frame. `.gitignore` must NOT exclude `data/` itself (Day 1 lesson d) — only
the ZIP cache and the synthetic fallback (§3.5).

### 3.5 Data rules

- **Small data committed:** files under 1 MB each, under 5 MB per day folder
  (§3.4). The filtered subset CSV IS committed (provenance record).
- **Raw ZIPs git-ignored:** `data/raw/*.zip` never committed; re-downloaded
  by the pipeline (live mode) or rebuilt from the committed subset CSV
  (offline mode, §3.6).
- **Synthetic fallback output is git-ignored:** `data/raw/*_synthetic.csv`
  is never committed and must never overwrite a live fetch.
- **`data_source.json` is the fetch record:** source, file URLs, access date,
  resolved site keys (12, with any substitutions), rows fetched / filtered /
  kept, per-site observed days, AQI cross-check match rate, `synthetic:
  true/false` + `seed` (42 if synthetic, else null), attribution, and the
  measured (not estimated) row counts. It is written by the live/synthetic
  fetch only — **offline rebuilds must NOT clobber it** (see §3.6).
- **No credentials anywhere.** No API key is used; none may appear in code,
  data, docs, or tests.

### 3.6 Offline reproducibility (Day 26 CI-flake lessons — apply from the start)

- `python src/data_pipeline.py --offline` (alias `--use-cache`) rebuilds ALL
  processed files from the committed `data/processed/pm25_daily.csv` with
  **no network**, and must reproduce the processed files **byte-identically,
  or tolerance-identically where justified** (floating-point CSVs: compare
  with an absolute tolerance, e.g. `1e-6`, and document the tolerance in the
  test; never claim byte-identity for a file that cannot be byte-identical).
  Offline mode does NOT re-download the ZIPs and does NOT re-resolve site
  codes — it reads the committed subset CSV (which already carries the
  resolved site keys).
- **SQLite is compared by content, not bytes** — dump/query both databases
  and compare rows; never compare `pm25.sqlite` files byte-for-byte
  (SQLite files embed nondeterministic header/freelist bytes).
- **Tolerance-based comparison for baseline CSVs** — the naive baseline CSV
  (`naive_baseline.csv`) is compared with a numeric tolerance, not exact
  string equality.
- **Version-stamp test stamps a DIFFERENT version from the file's own** —
  the test operates on a tmp copy of `data_source.json` and stamps a version
  string different from the file's recorded version, asserting the stamp
  lands; it never rewrites `data/data_source.json` in place.
- Offline mode must not rewrite `data_source.json` (it records the fetch;
  a rebuild is not a fetch). If the pipeline writes it at all in offline
  mode, it must write identical content.

### 3.7 Synthetic fallback (verbatim parameters from brief §4)

If a yearly ZIP is unreachable or returns non-200 twice (after backoff), the
coder switches to a **labelled-synthetic** dataset — never silent, never
presented as real:

- **Seed:** 42. **Rows:** ~8,000 (10 sites × 731 days + a small number of
  deliberately missing days). **Schema (identical to the filtered live
  frame):** `state_code`, `county_code`, `site_num`, `poc`, `site_name`,
  `city`, `state`, `latitude`, `longitude`, `date_local`, `pm25_mean`,
  `pm25_max`, `aqi`, `observation_count`, `observation_percent`.
- **Generation:** per-site base level drawn from a plausible range (coastal
  sites ~6–9 µg/m³ annual mean, valley/inland sites ~10–14 µg/m³); seasonal
  multiplier peaking in winter (×1.35 Dec–Feb) and dipping in summer (×0.75
  Jun–Aug) plus lognormal noise; AQI computed from the synthetic mean with
  the §2.2 breakpoints; ~4% of site-days omitted entirely (missing days) and
  ~4% of present days given `observation_percent` in [25, 95] (partial days).
  Site names: generic `"<City> — Synthetic Site <n>"` with plausible
  California lat/lon jitter around 36.5, −119.5 (the site names themselves
  mark it synthetic). **Note:** the synthetic generator uses 10 sites (the
  brief's fallback parameter), while the live plan uses 12 — if the fallback
  fires, the 10 synthetic sites are the first 10 cities of §3.3 in listed
  order, and `data_source.json` records that the live 12-site list was not
  used.
- **Labelling (mandatory):** file `data/raw/pm25_daily_synthetic.csv`;
  `data_source.json` records `synthetic: true, seed: 42`; README, dashboard
  and notebook all carry a visible "SYNTHETIC — live EPA AirData feed
  unavailable" banner. Synthetic output goes to `data/raw/*_synthetic.csv`
  and is git-ignored per the portfolio data-commit rule; it must never
  overwrite a live fetch.

## 4. File tree (exact — mirrors Day 30)

```
day-31-air-quality-intelligence-dashboard/
├── README.md
├── requirements.txt
├── pyproject.toml
├── .gitignore
├── .pre-commit-config.yaml
├── LICENSE
├── research_brief.md
├── plan.md
├── checkpoint-stage1-researcher.md
├── checkpoint-stage2-planner.md
├── data/
│   ├── README.md
│   ├── data_source.json
│   ├── raw/
│   │   ├── daily_88101_2023.zip
│   │   └── daily_88101_2024.zip
│   └── processed/
│       ├── pm25_daily.csv
│       ├── sites.csv
│       ├── site_scorecard.csv
│       ├── monthly_summary.csv
│       ├── aqi_category_summary.csv
│       ├── naive_baseline.csv
│       └── pm25.sqlite
├── notebooks/
│   └── analysis.ipynb
├── src/
│   ├── __init__.py
│   ├── data_pipeline.py
│   ├── make_charts.py
│   ├── sql_queries.py
│   ├── app.py
│   └── requirements.txt
├── outputs/
│   ├── insights_summary.md
│   └── charts/
│       ├── 01_site_ranking.png
│       ├── 02_monthly_seasonal.png
│       ├── 03_aqi_category_share.png
│       └── 04_site_map.png
├── screenshots/
│   └── dashboard.png
└── tests/
    ├── conftest.py
    ├── test_pipeline.py
    ├── test_make_charts.py
    ├── test_sql.py
    ├── test_smoke.py
    └── test_offline.py
```

Notes on the tree:

- `src/requirements.txt` is a scaffold artefact (mirrors the root
  `requirements.txt`); keep it, as on Day 30.
- Raw ZIP filenames are FIXED by this plan (§11.6); the synthetic file, if
  used, is `data/raw/pm25_daily_synthetic.csv` (git-ignored). The raw ZIPs
  are a local build cache only — they are git-ignored and never pushed (§3.4).
- `data/processed/pm25.sqlite` holds the `pm25_daily` table (the filtered
  frame) plus a `site_scorecard` table written from the SQL query result.
- Exactly **4 charts** (§6). CI accepts 2+; this day ships 4.
- No extra files beyond this tree without a plan change. No `geo.py` /
  `gis.py` module: map logic lives in `make_charts.py` (matplotlib only),
  SQL in `sql_queries.py`.

## 5. Per-file responsibilities and function signatures

All `src/` functions are fully type-annotated (mypy strict-by-default,
`disallow_untyped_defs = true`; test functions at least `-> None`, helpers
fully typed). `src/` is a package (`src/__init__.py`); mypy runs from inside
the day folder — `(cd <day> && python -m mypy src tests)` — never from inside
`src/`, never with `mypy_path = "src"` (AGENTS.md tooling note).

### 5.1 `src/data_pipeline.py` — download, filter, clean, aggregate, persist

Owns the EPA ZIP download, the site-code resolution (§3.3), the AQI
compute/cross-check (§2.3), all aggregations, the SQLite write, the synthetic
fallback, and offline rebuild. CLI:
`python src/data_pipeline.py [--offline | --use-cache] [--synthetic]`
(default = live download). `--offline`/`--use-cache` = rebuild from committed
`data/processed/pm25_daily.csv` with no network (§3.6). `--synthetic` =
force the labelled synthetic fallback (for testing the fallback path only).

```python
SITES: list[dict[str, str]]  # the 12 fixed cities + counties from §3.3, in listed order
YEARS: list[int]  # [2023, 2024]
BASE_URL: str  # "https://aqs.epa.gov/aqsweb/airdata"
TIMEOUT_SECONDS: int  # 60 (EPA server is slow — brief §1.1)
MAX_ATTEMPTS: int  # 3

def download_year(year: int, raw_dir: Path) -> Path: ...
def resolve_sites(frames: list[pd.DataFrame]) -> pd.DataFrame: ...  # §3.3 rule → sites.csv rows
def filter_to_sites(df: pd.DataFrame, sites: pd.DataFrame) -> pd.DataFrame: ...
def compute_aqi(pm25: float) -> int: ...  # EPA breakpoints, §2.2
def add_aqi(df: pd.DataFrame) -> pd.DataFrame: ...  # aqi_file kept; aqi = file where present else computed
def aqi_cross_check(df: pd.DataFrame) -> float: ...  # exact-match share where both exist
def build_site_scorecard(df: pd.DataFrame, sites: pd.DataFrame) -> pd.DataFrame: ...
def build_monthly_summary(df: pd.DataFrame) -> pd.DataFrame: ...
def build_aqi_category_summary(df: pd.DataFrame) -> pd.DataFrame: ...
def build_naive_baseline(df: pd.DataFrame, min_n: int = 10) -> pd.DataFrame: ...
def generate_synthetic(seed: int = 42) -> pd.DataFrame: ...
def write_sqlite(df: pd.DataFrame, scorecard: pd.DataFrame, path: Path) -> None: ...
def write_data_source(path: Path, record: dict[str, Any]) -> None: ...
def main(argv: list[str] | None = None) -> int: ...
```

Rules: one request at a time; timeout ≥ 60 s; exponential backoff, max 3
attempts per file; stop condition §3.2 (non-200 twice → synthetic). AQI
breakpoints implemented exactly as §2.2 (note the 12.0/12.1 boundary: a mean
of exactly 12.0 is Good, 12.1 starts Moderate — the breakpoint table is
applied by linear interpolation within each band, standard EPA formula).
`build_site_scorecard` implements §2.2–2.3 verbatim (annual mean PM2.5/AQI,
category day counts, exceedance counts > 12.0 and > 35.0, YoY change
2023 → 2024, coverage %, full-days %, mean Observation Percent — every row
carries `observed_days` / 731). `build_monthly_summary` keeps the year split
(site × year × month, plus pooled rows flagged `year = "pooled"`).
`build_naive_baseline` returns site × month mean PM2.5 with `n`, flagging
cells with n < `min_n` as low-n.

### 5.2 `src/sql_queries.py` — SQL scorecard (roadmap SQL skill)

The site scorecard is produced by SQL over the SQLite `pm25_daily` table as
well as in pandas; the two must agree (test asserts equality within
tolerance).

```python
SITE_SCORECARD_SQL: str  # one query: per-site n, mean PM2.5, mean AQI, exceedance counts, coverage inputs
MONTHLY_SUMMARY_SQL: str  # per-site × year-month mean PM2.5 (for the monthly cross-check)

def site_scorecard(conn: sqlite3.Connection) -> pd.DataFrame: ...
def monthly_summary(conn: sqlite3.Connection) -> pd.DataFrame: ...
def build_database(daily: pd.DataFrame, db_path: Path) -> sqlite3.Connection: ...
```

Note: coverage % needs the expected-days constant (731) — pass it as a SQL
parameter, never hard-code it inside the query string. Do not add DuckDB as
a dependency (§11.2).

### 5.3 `src/make_charts.py` — the 4 charts (§6)

```python
def chart_site_ranking(scorecard: pd.DataFrame, out: Path) -> Path: ...
def chart_monthly_seasonal(monthly: pd.DataFrame, out: Path) -> Path: ...
def chart_aqi_category_share(category_summary: pd.DataFrame, out: Path) -> Path: ...
def chart_site_map(sites: pd.DataFrame, scorecard: pd.DataFrame, out: Path) -> Path: ...
def make_all_charts(processed_dir: Path, charts_dir: Path) -> list[Path]: ...
```

All charts: matplotlib, labelled axes, units in µg/m³ / AQI points, title +
source line ("EPA AirData, daily PM2.5 2023–2024"), legible at README width
(≥ 1000 px wide, no clipped labels). `make_all_charts` reads only
`data/processed/*.csv` and writes exactly the 4 files in §6. **Map rule (Day 7
lesson): matplotlib scatter on lat/lon axes only — no Plotly geo, no CDN
topojson, no external basemap fetch.** Low-coverage sites are drawn with a
distinct marker (hollow / hatched edge) and named in the legend.

### 5.4 `src/app.py` — Streamlit dashboard

Reads ONLY `data/processed/*.csv` (+ `pm25.sqlite` for the SQL-backed
scorecard view) and `outputs/charts/*.png`; never calls the live EPA server.
Sections, in order: (1) title + two-year-comparison banner + attribution
(§2.5) (+ synthetic banner if `data_source.json` says `synthetic: true`);
(2) KPI row (sites, observed days / 8,772 expected, pooled mean PM2.5,
pooled mean AQI, worst site); (3) site scorecard table (ranked, with raw
components + n — never a single number alone) + best-vs-worst gap callout;
(4) site ranking chart + AQI-category-share chart; (5) seasonal profile
(monthly chart + table, both years shown, winter-vs-summer gap callout);
(6) site map (chart 04) + missingness table (worst-5 / best-5 coverage,
full-days %, mean Observation Percent); (7) naive-baseline panel — labelled
"Same-sample seasonal baseline, NOT a forecast — no accuracy claim", site ×
month table, low-n cells flagged; (8) methodology + limitations footer
(two-year comparison only, AQI computed where the file value is missing with
the cross-check match rate, exceedance thresholds named, NAD83 datum note).
Site filter (multiselect, default all 12) applies to the tables/charts that
support it. Must render without error on the smoke gate (§7).

### 5.5 `src/__init__.py` — package marker

Empty (docstring only), as on Day 30. Makes `src.*` imports canonical for
mypy/pytest.

### 5.6 `tests/conftest.py` — sys.path bootstrap + fixtures

Adds the day folder to `sys.path` so `src.*` imports resolve when pytest
runs from the repo root too (Day 17 fix). Provides small seeded synthetic
fixtures (test-only, clearly labelled synthetic, never written to `data/`):
a ~60-row daily frame spanning 3 sites × 20 days with known means (including
a missing day, a partial day, an AQI-boundary value at 12.0/12.1 µg/m³, and a
USG-or-worse day), plus a tmp `data_source.json` fixture. All fixtures typed.

### 5.7 `tests/test_pipeline.py` — AQI + aggregation correctness

Tests: `compute_aqi` breakpoint boundaries (12.0 → 50, 12.1 → 51, 35.4 →
100, 35.5 → 101, 55.4 → 150, 150.4 → 200, 250.4 → 300, 500.4 → 500);
`add_aqi` prefers the file value where present and computes where missing;
`a
...[truncated 11083 chars]qi_cross_check` exact-match rate on a fixture with known file/computed
pairs; scorecard annual means / category counts / exceedance counts /
coverage % against hand-computed values on the fixture frame; monthly
means and winter-vs-summer gap; YoY change on a two-year fixture;
`resolve_sites` picks the most-observed site per city with the documented
tie-break; synthetic generator determinism (seed 42 → identical frame twice)
and coastal/valley base-level ranges within tolerance of the brief's
parameters.

### 5.8 `tests/test_make_charts.py` — charts exist and are real images

Tests: `make_all_charts` on fixture processed CSVs produces exactly the 4
files in §6, each a non-empty valid PNG (header check + size > 10 KB);
chart functions handle an empty/low-n input without crashing; the site map
marks a low-coverage site distinctly.

### 5.9 `tests/test_sql.py` — SQL scorecard agrees with pandas

Tests: `site_scorecard(conn)` equals `build_site_scorecard(df)` within
tolerance (mean PM2.5, mean AQI, exceedance counts, coverage %) on the
fixture frame; SQL runs against the committed `pm25.sqlite` schema;
monthly-summary SQL returns year-month means matching pandas.

### 5.10 `tests/test_smoke.py` — README embeds, no secrets, provenance

Tests (mirror Day 30's smoke tests): README Visuals section embeds all 4
chart images (`outputs/charts/<name>`) AND `screenshots/dashboard.png`, and
those files exist; README + dashboard carry the EPA attribution line and
the two-year-comparison label; `data/README.md` documents the source, window,
resolved site list, and fetch record; no secrets anywhere in the day folder
(same secret patterns as Day 30: AWS keys, `sk-`, `ghp_`, `github_pat_`,
`api_key = "..."`, `password = "..."`, private-key headers) — excluding
`.venv`, `__pycache__`.

### 5.11 `tests/test_offline.py` — offline reproducibility (Day 26 lessons)

Tests: `--offline` rebuild from committed `data/processed/pm25_daily.csv`
reproduces processed CSVs byte-identically or tolerance-identically
(tolerance documented in the test; baseline CSV tolerance-based); SQLite
compared **by content, not bytes** (row-for-row query comparison); offline
run does **not** clobber `data_source.json` (hash before/after identical);
the version-stamp test stamps a **DIFFERENT version from the file's own**
on a tmp copy and asserts it lands.

### 5.12 `notebooks/analysis.ipynb` — narrative analysis

Runs top-to-bottom with `nbconvert --execute`, exit 0, 0 error cells.
Resolves the project root from the notebook file's own location (`_find_root()`
checking for `data/processed/pm25_daily.csv`); never from `Path.cwd()` alone
(Day 1 lesson e). Contents: load processed frame → recompute the scorecard
from the CSV (independent check of the pipeline) → site ranking → seasonal
profile (both years shown) → missingness (worst-5 / best-5 coverage) →
naive-baseline table → limitations + attribution. Every finding quoted in
`outputs/insights_summary.md` must be traceable to a cell output.

### 5.13 `data/README.md` — provenance

Source, file URLs used, fetch date, window (2023–2024, 731 days), the
resolved 12-site list with EPA site keys + any substitutions, row counts
(measured), AQI cross-check match rate (measured), the NOAA/Census
non-use note (one paragraph each, with the probe evidence: token/key
required), the synthetic-fallback parameters, the size rule (< 1 MB each /
< 5 MB per folder; raw ZIPs git-ignored per §3.4), the NAD83 datum note,
and the attribution line.

### 5.14 `data/data_source.json` — fetch record (written by the pipeline)

Fields: `source` ("EPA AirData"), `base_url`, `file_urls` (the two ZIP URLs),
`access_date` (actual download date), `window` ("2023-01-01 to 2024-12-31"),
`sites` (the 12 resolved site keys + names + lat/lon, in §3.3 order),
`substitutions` (list, empty if none), `rows_downloaded_2023`,
`rows_downloaded_2024`, `rows_kept`, `per_site_observed_days`,
`aqi_cross_check_match_rate_pct`, `aqi_computed_rows`, `synthetic` (bool),
`seed` (42 or null), `attribution`, `fetch` (mode, requests, retries,
duration). Row counts are MEASURED, never the brief's estimates.

### 5.15 `outputs/insights_summary.md` — findings

3+ findings + 1 actionable recommendation, every number verified against the
committed CSVs (optimizer/publisher re-check; never recompute from scratch).
Structure: headline (dirtiest vs cleanest site + gap), finding 1 (site
ranking), finding 2 (seasonal pattern + winter-vs-summer gap), finding 3
(missingness — worst-5 / best-5 coverage), finding 4 (naive baseline,
labelled as baseline), recommendation (one concrete reader action, e.g.
which months / sites to watch), limitations (two-year comparison only, AQI
computed where the file value is missing, no forecast), methods note
(PM2.5 definition, AQI breakpoints, exceedance thresholds, scorecard
definitions).

### 5.16 `README.md` — day README

Title, problem, audience, setup (`python -m venv .venv`, `pip install -r
requirements.txt`), how to run the pipeline (live / `--offline` /
`--synthetic`), how to run the dashboard (`streamlit run src/app.py`),
**Visuals section embedding all 4 chart images** (at build time — the coder
writes the embeds, the smoke test asserts them) + the dashboard screenshot,
sample outputs (scorecard table excerpt), the attribution line, the
two-year-comparison label, limitations, and the coverage figure (30 — §7).

### 5.17 `requirements.txt` — pinned dependencies

Pinned `==` versions, verified in the build venv by the coder (target pins
below, taken from Day 30's verified pins — the coder confirms each in the
Day 31 venv and records the verified set; no new runtime dependency without
a plan change):

```
pandas==3.1.1
numpy==2.5.5
matplotlib==3.11.2
plotly==7.1.0
streamlit==1.67.0
requests==2.34.2
pytest==9.2.0
pytest-cov==7.1.0
jupyter==1.1.1
nbformat==5.11.1
```

No `duckdb`, no `geopandas`, no new runtime dependency. Dev tools (ruff,
black, mypy) are pinned once in the portfolio-root `requirements-dev.txt`,
shared by all days.

### 5.18 `pyproject.toml` — strict mypy + coverage threshold 30

Mirror Day 30's config verbatim: ruff line-length 88, target py312; black
line-length 88; pytest `testpaths = ["tests"]`; coverage `source = ["src"]`,
`show_missing = true`; mypy `python_version = "3.12"`,
`ignore_missing_imports = true`, `check_untyped_defs = true`,
`disallow_untyped_defs = true`, `warn_return_any = true`,
`warn_unused_ignores = true`, `show_error_codes = true`.
**Coverage threshold is 30** — stated identically (verbatim "30") in this
plan (§7/§8), the day README, and the test report. ONE measured figure,
pinned verbatim everywhere; CI enforces `--cov-fail-under=30`.

### 5.19 `.gitignore` — standard list (mirror Day 30, plus the ZIP cache)

```
__pycache__/
*.pyc
.pytest_cache/
.venv/
venv/
.env
*.key
*.log
.streamlit/secrets.toml
.ipynb_checkpoints/
# Raw EPA ZIPs are a large local build cache — re-downloaded, never committed
data/raw/*.zip
# Synthetic fallback output is never committed; committed data/processed/*.csv IS committed
data/raw/*_synthetic.csv
.coverage
.mypy_cache/
.ruff_cache/
```

Must NOT exclude `data/` (Day 1 lesson d). Diff `.gitignore` against this
list before sign-off.

### 5.20 `.pre-commit-config.yaml` — scaffold copy

Copied from the orchestrator scaffold (same content as the portfolio root):
ruff v0.17.4, black 26.10.1, local orchestrator-validate hook. Notebooks
excluded from the ruff hook (CI lints `src/` + `tests/` only).

## 6. Charts (exactly 4 — CI accepts 2+)

| # | File | Content |
|---|---|---|
| 1 | `outputs/charts/01_site_ranking.png` | Horizontal bar chart of annual mean PM2.5 by site, ranked dirtiest → cleanest, annotated with mean AQI and coverage % per bar |
| 2 | `outputs/charts/02_monthly_seasonal.png` | Monthly mean PM2.5, pooled across sites, 2023 vs 2024 as two lines (year split shown, never averaged away), winter (Dec–Feb) and summer (Jun–Aug) bands shaded; per-site small multiples or a second panel if legible |
| 3 | `outputs/charts/03_aqi_category_share.png` | Stacked horizontal bars: share of observed days in each AQI category per site, ranked by USG-or-worse share; n (observed days) annotated per site |
| 4 | `outputs/charts/04_site_map.png` | GIS scatter map of the 12 sites (longitude × latitude) coloured by annual mean PM2.5, annotated with site city + coverage %; low-coverage sites drawn with a distinct hollow marker and named in the legend; California context via lat/lon axes (no external basemap) |

All 4 are embedded in the day README Visuals section at build time (§5.16);
the smoke test asserts every embed (§5.10). Chart titles carry the 2023–2024
window; axes are labelled with units (µg/m³, AQI points, %).

## 7. Quality gates (all must pass before the tester starts)

- **venv:** coder hands off with a working `.venv` with pinned deps
  installed (tester provisions nothing; a missing venv = "blocked: no venv").
- **Lint/format:** `black --check src tests` and `ruff check src tests`
  clean (line length 88).
- **Types:** `python -m mypy src tests` run from INSIDE the day folder,
  strict-by-default, every `src` function annotated, no errors.
- **Tests:** `pytest --cov=src --cov-fail-under=30` passes; **≥ 25 tests
  passing** (Day 30 achieved 29); coverage **≥ 30** (ONE measured figure,
  pinned verbatim everywhere — §5.18). Record the exact coverage number in
  the handoff and test report.
- **Notebook:** `nbconvert --execute notebooks/analysis.ipynb` exit 0,
  0 error cells.
- **Streamlit smoke (mandatory, tester gate):** `streamlit run src/app.py`
  on a **fresh port 8502+** (never 8501); HTTP 200 on `/` and on
  `/_stcore/health` with a clean server log; real full-page dashboard
  screenshot via tall-viewport capture to `screenshots/dashboard.png`;
  server killed; port verified free afterwards. Port, HTTP statuses and
  screenshot size recorded in `test_report.md`.
- **Orchestrator validate:** `orchestrator validate` **11/11**, run from
  INSIDE the day folder.
- **`tests/conftest.py` sys.path bootstrap** so pytest works from the repo
  root too (§5.6).
- **Manual validation:** one metric (e.g. one site's annual mean PM2.5 or
  coverage %) recomputed by hand from `data/processed/pm25_daily.csv` and
  recorded in `test_report.md` with the exact numbers.
- **Frozen-tree check (publisher, immediately before pushing):** re-verify
  every file the READMEs reference exists on disk — charts, screenshots,
  CSVs — **INCLUDING `data/processed/`** (every file tests/pipeline/dashboard
  read: subset CSV, sites CSV, scorecard, monthly, category, baseline,
  SQLite, charts, screenshot). The git-ignored raw ZIPs are NOT part of the
  pushed tree and must NOT be listed as required push assets. A missing
  asset blocks the push.

## 8. Success criteria checklist (from the roadmap — all must pass)

- [ ] Problem statement + audience written (README)
- [ ] Data provenance documented (data/README.md)
- [ ] 2+ labelled charts produced (this day: exactly 4, §6)
- [ ] 3 findings + 1 actionable recommendation (outputs/insights_summary.md)
- [ ] README with setup instructions, sample outputs, limitations, and the two-year (2023–2024) comparison label (also on dashboard, notebook, insights)
- [ ] No credentials in the repo; no huge files committed (subset CSV < 1 MB, total committed data < 5 MB; raw ZIPs + synthetic git-ignored)
- [ ] One metric manually validated and recorded (test_report.md)
- [ ] Pipeline runs end-to-end from a clean checkout (`--offline` from committed subset CSV)
- [ ] Notebook runs top-to-bottom without errors (nbconvert exit 0, 0 error cells)
- [ ] Site scorecard + site comparison delivered (site_scorecard.csv, dashboard §5.4)
- [ ] SQL scorecard produced and agreeing with pandas within tolerance (test_sql.py)
- [ ] GIS site map delivered (chart 04, matplotlib only, no CDN basemap)
- [ ] Seasonal patterns and missingness delivered: chart 02 with both years shown + winter-vs-summer gap, and coverage % / full-days % / mean Observation Percent per site (scorecard + dashboard §5.4)
- [ ] Naive seasonal baseline delivered, labelled as baseline not forecast (naive_baseline.csv + dashboard panel)
- [ ] Coverage ≥ 30 (ONE figure, pinned verbatim everywhere)
- [ ] Streamlit smoke passed on a fresh port 8502+ with real screenshot (screenshots/dashboard.png)
- [ ] Orchestrator validate 11/11 from inside the day folder
- [ ] Frozen-tree check passed immediately before push, including data/processed/ (raw ZIPs excluded — git-ignored cache)

## 9. Risks & mitigations

| Risk | Mitigation |
|---|---|
| Live EPA ZIP down / non-200 twice at fetch time | Labelled-synthetic fallback (§3.7, seed 42, ~8,000 rows, 10 sites) with mandatory banner; never silent |
| EPA server slow (~11 s/request) | Timeout ≥ 60 s, one request at a time, backoff max 3 attempts (§5.1) |
| A city has no PM2.5 site / multiple sites per city | Deterministic resolution rule + same-county substitution, recorded in `data_source.json` (§3.3) |
| File AQI missing on ~46% of rows | Compute from mean via breakpoints (§2.3); cross-check match rate reported; < 95% is a defect |
| Committed subset CSV over 1 MB | Drop `pm25_max` / `aqi_file` first, document the drop (§3.4); never split the file |
| Only two years of data | Label as a two-year seasonal comparison everywhere; never claim a climatology or multi-decade trend |
| SQLite byte-comparison flake (Day 26) | Compare SQLite by content, not bytes (§3.6, §5.11) |
| CSV float-comparison flake (Day 26) | Tolerance-based comparison for processed/baseline CSVs (§3.6) |
| Version-stamp test clobbering the real record (Day 26) | Stamp a DIFFERENT version on a tmp copy; never rewrite `data/data_source.json` in place (§3.6, §5.11) |
| Notebook cwd trap (Day 1 lesson e) | `_find_root()` from the notebook file's location (§5.12) |
| Screenshot/port collision (Day 1 lessons b–c) | Fresh port 8502+, kill server, verify port free (§7) |
| Plotly geo / CDN topojson failure (Day 7 lesson) | Matplotlib-only map, no external basemap (§5.3, §6 chart 04) |
| Temptation to add an ML forecast | Forbidden (§2.1): naive seasonal baseline only, labelled, no accuracy claim |

## 10. Build order

1. Coder: venv + pinned deps → `src/data_pipeline.py` (live download of
   both ZIPs, site resolution per §3.3) → verify `data/raw/` cache +
   `data_source.json` + subset CSV under 1 MB → processed CSVs + SQLite.
2. `src/sql_queries.py` → SQL scorecard agrees with pandas.
3. `src/make_charts.py` → 4 charts → README Visuals embeds.
4. `notebooks/analysis.ipynb` → `outputs/insights_summary.md` (numbers from
   the committed CSVs only).
5. `src/app.py` → smoke gate (fresh port 8502+, real screenshot).
6. `tests/` (conftest bootstrap first) → black/ruff → mypy from inside the
   day folder → pytest with coverage ≥ 30 (≥ 25 tests) → nbconvert →
   orchestrator validate 11/11 → handoff to tester.
7. Tester → optimizer → publisher (frozen-tree check incl.
   `data/processed/`; raw ZIPs excluded — git-ignored cache).

## 11. Plan vs brief — differences (plan wins)

1. **Site list FIXED to 12 named California cities + counties** (§3.3). The
   brief recommended "10–12 named sites" but named none and gave no
   California site codes; this plan fixes the 12 cities and the deterministic
   code-resolution rule the coder follows.
2. **Window FIXED to 2023–2024** (§3.2). The brief "recommended" 2023–2024;
   the plan makes it fixed and excludes 2025 (coverage unmeasured).
3. **Exceedance thresholds FIXED** (§2.3): > 12.0 µg/m³ (annual-standard
   level) and > 35.0 µg/m³ (24-hour standard level). The brief defined AQI
   breakpoints but set no exceedance thresholds.
4. **Raw ZIPs git-ignored** (§3.4, Day 8/9 precedent). The brief's data-size
   rule assumed a small committed raw file; the yearly ZIPs are ~9–10 MB
   each, so they are a local build cache and the committed provenance record
   is the filtered subset CSV.
5. **Naive seasonal baseline INCLUDED.** The brief said "if the planner
   wants" a forward-looking element. This plan includes it:
   `naive_baseline.csv` (site × month mean PM2.5, low-n n < 10 flagged) +
   a labelled dashboard panel, with no accuracy claim (§2.3, §5.1).
6. **Raw filenames FIXED.** The brief named only the synthetic file. This
   plan fixes live raw names `daily_88101_2023.zip` and
   `daily_88101_2024.zip` (§4).
7. **SQL engine FIXED to SQLite.** The brief said "e.g. DuckDB/SQLite".
   This plan fixes SQLite (stdlib, no extra dependency) (§5.2). No DuckDB
   dependency.
8. **Chart count FIXED to exactly 4.** The brief/CI require 2+; this plan
   fixes the 4 named charts in §6 (ranking, seasonal, AQI-category share,
   site map).
9. **GIS deliverable FIXED as chart 04, matplotlib only** (Day 7 lesson).
   The brief said a map is "supported"; the plan makes it a named chart and
   forbids Plotly geo / CDN topojson.
10. **Population context DROPPED.** The brief left it optional ("use a static
    figure or drop it"); this plan drops it — Census is key-gated in the
    probe and adds nothing to the site comparison (§3.1).
11. **Synthetic fallback sites FIXED to 10** (the brief's parameter) = the
    first 10 cities of §3.3 in listed order, recorded in `data_source.json`
    if the fallback fires (§3.7).
12. **No other differences.** Source, file URLs, metric definitions (except
    the §2.3 additions above), fallback seed/parameters, and attribution are
    copied verbatim from the brief and are NOT changed by this plan.
