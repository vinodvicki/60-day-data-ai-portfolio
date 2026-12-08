# Day 31 — Air Quality Intelligence Dashboard: Research Brief

**Status:** VERIFIED — one lean probe pass completed 2026-12-08 (Tue, ~06:00 PST / 14:00 UTC).
**Business question:** How do PM2.5 concentrations and AQI vary across monitoring sites, across seasons, and how complete is the record at each site?
**Roadmap entry:** Day 31 | Air Quality Intelligence Dashboard — "Compare PM2.5/AQI trends across monitoring sites, highlighting seasonal patterns and missingness." GitHub deliverable: Pollution trends dashboard and map. Core skills: NOAA data, GIS, forecasting, spatial visualization. Suggested data: NOAA Climate Data; EPA AirData; Census population data.
**Scope note (roadmap only):** the roadmap lists no ML forecast and no predictive model for this day. The deliverable is descriptive: trends, seasonal patterns, missingness, map. Do not promise a forecast model. ("Forecasting" as a listed core skill is served honestly by a clearly-labelled naive seasonal baseline at most — see §2; the planner decides, and it must never be presented as a trained forecast.)

## 0. Source decision — EPA AirData CHOSEN; key-gated APIs REJECTED as primary

**Chosen source: EPA AirData pre-generated daily files (Air Quality System Data Mart), `https://aqs.epa.gov/aqsweb/airdata/`** — keyless, direct ZIP download, verified live 2026-12-08. Daily PM2.5 (parameter code 88101) for every US monitoring site: 2024 file holds **740,924 rows, 1,555 site+POC combinations, 53 states/territories, all 366 days**, with latitude/longitude, daily mean PM2.5, daily max, AQI, and observation completeness per site-day. That is exactly what the roadmap asks for: multi-site trends, seasonal patterns, and missingness (expected vs observed days per site, via `Observation Percent` / `Observation Count`).

## 1. API / data source — verified

### 1.1 Primary source: EPA AirData pre-generated daily files (keyless)

| Item | Verified value |
|---|---|
| File index page | `https://aqs.epa.gov/aqsweb/airdata/download_files.html` — HTTP 200, 386,197 bytes, 2026-12-08 ~05:57 PST (11.3 s response; the EPA server is slow — allow generous timeouts, ≥ 60 s) |
| Data file URL pattern | `https://aqs.epa.gov/aqsweb/airdata/daily_88101_<YYYY>.zip` (88101 = PM2.5 - Local Conditions) |
| Auth | **None required.** No key, no registration, no login. Public-domain US federal data (see §3). |
| Format | ZIP containing one CSV (`daily_88101_YYYY.csv`), UTF-8, header row, `Date Local` as `YYYY-MM-DD` |
| Rate limit | **No published rate limit.** The files are static pre-generated downloads, not an API. Polite use: download each yearly file once, cache locally, do not hammer the server (it is slow; one request at a time, retry transient failures with backoff, max 3 attempts). |
| Update cadence | Files are refreshed as AQS data is certified; the 2024 file's `Date of Last Change` values run into March 2025. Treat the file as a snapshot dated by its download date. |
| Stop condition | If a yearly ZIP returns non-200 twice in a row, stop and use the labelled-synthetic fallback (§4). |

### 1.2 Files verified live (all HTTP 200, 2026-12-08)

| File | Probe result | What it holds |
|---|---|---|
| `daily_88101_2024.zip` | 200, **8,405,604 bytes**, downloaded in full and parsed | **740,924 rows**; 1,555 distinct site+POC combos; 53 states/territories; dates 2024-01-01 → 2024-12-31 (366 distinct dates); AQI populated on 398,048 rows (53.7%); `Observation Percent` = 100.0 on 707,877 rows (95.6%) |
| `daily_88101_2023.zip` | 200, `Content-Length: 9,919,616` (HEAD only — not downloaded) | Same layout, one year earlier — enables a two-year seasonal comparison |
| `daily_88101_2025.zip` | 200, `Content-Length: 8,647,326` (HEAD only — not downloaded) | Most recent full/partial year; the coder must measure its actual date coverage on download (2025 data may be partial or uncertified) |
| `hourly_88101_2024.zip` | 200, `Content-Length: 66,347,589` (HEAD only) | Hourly grain exists but is **not used** — 66 MB is far over the data-commit budget and hourly grain is not needed for daily trends / seasonal patterns |
| `annual_conc_by_monitor_2024.zip` | 200, `Content-Length: 3,979,542` (HEAD only) | Annual mean per monitor — optional site-selection aid for the planner/coder, not a primary input |

**Key probe facts (2026-12-08, from the fully parsed 2024 file):** sample row — Fairhope, Alabama (site 01-003-0010, POC 3), 2024-01-02: `Arithmetic Mean` 8.41 µg/m³, `Observation Count` 10 of 24 hours, `Observation Percent` 42.0, `1st Max Value` 20.7 µg/m³ at hour 23; next day 24/24 hours, mean 7.42 µg/m³. Missingness is directly measurable per site-day from `Observation Percent` / `Observation Count` (expected 24 hourly observations per day for a 1-hour sample-duration monitor). AQI is populated only on rows whose `Sample Duration` / standard supports it — 53.7% of 2024 rows — so the coder must compute AQI from `Arithmetic Mean` (EPA breakpoints, §2) for the remainder, and cross-check computed vs file AQI where both exist.

**California scope check (measured, same probe):** California 2024 = **90,366 rows, 167 site+POC combos, 366 dates, AQI on 47,663 rows**. Top states by row count: California 90,366; Pennsylvania 40,693; Texas 38,015; Ohio 31,859; Utah 25,378; Indiana 22,898. The national file is far too large to commit raw (see data-size rule below), so the coder must subset to a fixed site list.

### Exact fields available (daily file, 29 columns)

`State Code`, `County Code`, `Site Num`, `Parameter Code` (88101), `POC`, `Latitude`, `Longitude`, `Datum` (NAD83), `Parameter Name` ("PM2.5 - Local Conditions"), `Sample Duration` ("1 HOUR" / "24 HOUR"), `Pollutant Standard`, `Date Local`, `Units of Measure` ("Micrograms/cubic meter (LC)"), `Event Type` ("None" / e.g. wildfire-exceptional-event flags where present), `Observation Count`, `Observation Percent`, `Arithmetic Mean`, `1st Max Value`, `1st Max Hour`, `AQI`, `Method Code`, `Method Name`, `Local Site Name`, `Address`, `State Name`, `County Name`, `City Name`, `CBSA Name`, `Date of Last Change`.

**Site key:** (`State Code`, `County Code`, `Site Num`, `POC`) uniquely identifies a monitor; `Local Site Name` + `City Name` is the human label; `Latitude`/`Longitude` give the map position (NAD83 datum — effectively WGS84 for dashboard mapping at this scale; note the datum in the data README).

### Date range / row count obtainable

- **Nature of the data: archived daily summaries, not a live feed.** Full calendar years are available back to at least 2023 (and the index page lists earlier years; the coder need only verify 2023–2024, and 2025 coverage on download).
- **Recommended fetch plan for the coder:** download `daily_88101_2023.zip` and `daily_88101_2024.zip` (2 files, ~9–10 MB each zipped), then filter to the planner's fixed site list (recommended: **10–12 named sites**, e.g. a California-led set spanning coastal / inland / valley sites, or a multi-state set — the planner fixes the list) and a **reduced column set** (site key, name, city, state, lat/lon, date, mean, max, AQI, observation count/percent). Expected analysis frame: **~8,000–9,000 rows** (10–12 sites × 731 days), small enough to commit under the data-size rule once columns are trimmed.
- **Data-size rule (portfolio standard):** raw files under 1 MB each, under 5 MB per day folder; `.gitignore` must NOT exclude `data/`. The full national CSVs (~150 MB unzipped) must never be committed — the pipeline downloads the ZIPs to a cache, filters to the site list, and commits only the filtered subset CSV. If even the filtered subset exceeds 1 MB, trim columns further or shorten the site list; do not split the raw file to dodge the rule.
- **GIS:** `Latitude`/`Longitude` are in the file itself, so the site map needs no second source. CBSA (`CBSA Name`) gives metro context per site.
- **Seasonal coverage (honest limit):** two full calendar years (2023–2024) give two observations of each season — enough to show seasonal patterns, not enough to claim a climatology. Label it as a two-year seasonal comparison. Do not claim multi-decade trends.

### 1.3 Sources probed and REJECTED / NOT USED (evidence)

| Candidate | Probe (2026-12-08) | Verdict |
|---|---|---|
| OpenAQ API v3, `https://api.openaq.org/v3/locations?limit=1` | HTTP **401**: `{"message": "Unauthorized. A valid API key must be provided in the X-API-Key header."}` | **Rejected as primary** — v3 requires an API key; no key is available and no account is to be created for this task. (OpenAQ v2 is deprecated.) |
| AirNow API, `https://www.airnowapi.org/aq/observation/zipCode/current/?format=application/json&zipCode=90210&distance=25&API_KEY=` | HTTP **401**: `{"WebServiceError":[{"Message":"Request not authenticated."}]}` | **Rejected** — key required; no key available. Also current-conditions only, no multi-year archive. |
| EPA AQS Data Mart API (`Query AirData`), `https://aqs.epa.gov/data/api/dailyData/byState?...&key=` (empty key) | HTTP **400**, body: `"error": ["variable is missing or the value is empty: key"]` | **Rejected as primary** — requires a free registered email + key. The pre-generated files carry the same data with no key, so the API adds nothing. Noted only as an alternative access route. |
| NOAA Climate Data Online API v2, `https://www.ncei.noaa.gov/cdo-web/api/v2/datasets?limit=2` | HTTP **400**: `{"status": "400", "message": "Token parameter is required."}` | **Not used** — token required (free signup, but no account creation in this task). NOAA is listed in the roadmap as a suggested source / core skill, but the deliverable (pollution trends dashboard + map) is fully served by EPA AirData: seasonal patterns are visible directly in monthly PM2.5 means. Do not add a NOAA fetch to "tick the box" — if the planner wants temperature context, it must come from a keyless path verified at plan time, and it is optional, not required. |
| Census API (ACS 2023 5-yr county population), `https://api.census.gov/data/2023/acs/acs5?get=NAME,B01003_001E&for=county:*&in=state:06` | HTTP **302** to `https://api.census.gov/data/missing_key.html`, header `X-DataWebAPI-KeyError: 1` (same for the 2022 ACS endpoint) | **Not used** — a key appears to be required in this probe. Population context is optional for this dashboard (site comparison stands on its own); if the planner wants it, use a static population figure cited to its source, or drop the population angle entirely. Do not block the build on Census. |

## 2. Metrics to compute

Definitions (PM2.5 in µg/m³ unless stated; AQI is the EPA Air Quality Index, dimensionless):

- **Daily mean PM2.5** = file `Arithmetic Mean` per site-day (already computed by EPA from hourly observations). Use as-is; do not recompute from hourly data.
- **AQI** = file `AQI` where populated; otherwise computed from the daily mean using the EPA PM2.5 24-hour breakpoints (Good 0–50 for 0.0–12.0 µg/m³; Moderate 51–100 for 12.1–35.4; Unhealthy for Sensitive Groups 101–150 for 35.5–55.4; Unhealthy 151–200 for 55.5–150.4; Very Unhealthy 201–300 for 150.5–250.4; Hazardous 301–500 for 250.5–500.4). The coder must cross-check computed AQI against file AQI on rows where both exist and report the match rate; any mismatch is a defect to report, not silently overwrite.
- **AQI category** (from AQI value): Good (0–50), Moderate (51–100), USG (101–150), Unhealthy (151–200), Very Unhealthy (201–300), Hazardous (301–500).
- **Missingness (the roadmap's explicit ask):** per site, `expected_days` = days in the analysis window (731 for 2023–2024), `observed_days` = days with a row, `coverage_pct = observed_days / expected_days × 100`; plus `full_days_pct` = share of observed days with `Observation Percent` = 100.0, and mean `Observation Percent` per site. Report the worst-5 and best-5 sites by coverage. A site-day with no row is a missing day; a row with `Observation Percent` < 100 is a partial day — the two must be reported separately, never conflated.
- **Seasonal pattern:** monthly mean PM2.5 and monthly mean AQI per site (and pooled across sites), plus monthly share of days by AQI category; winter vs summer comparison (Dec–Feb vs Jun–Aug) with the gap in µg/m³ and in AQI points. Two years of data = two observations per month — show both years, do not average them away without showing the year split.
- **Site comparison:** rank sites by annual mean PM2.5, annual mean AQI, days in each AQI category, and coverage %; best vs worst site with the gap. Site ranking must carry the n (observed days).
- **Trend:** year-over-year change 2023 → 2024 in annual mean PM2.5 and in days USG-or-worse, per site and pooled. This is a two-point comparison, not a trend line — label it as such.
- **GIS:** site map (lat/lon) coloured by annual mean PM2.5 or mean AQI, sized or annotated by coverage %; a site with low coverage must be visually distinguishable (it is a data-quality fact, not a clean-air fact).
- **"Forecasting" skill — honest scope:** the roadmap lists forecasting as a core skill, but the day's problem statement is descriptive (trends, seasonal patterns, missingness) and **no ML forecast is specified**. Do not train a model. The only defensible forward-looking element is a **naive seasonal baseline** — "expected PM2.5 for site S in month M = the 2023–2024 mean for S in M" — labelled as a same-sample baseline, not a forecast, with no accuracy claim. If the planner includes it, it must be one clearly-labelled chart/table, not the headline. (A genuine forecast would need exogenous drivers and a holdout evaluation, which is out of scope for this day.)
- **SQL:** the analysis should include at least one SQL query (e.g. DuckDB/SQLite over the filtered frame) producing the site scorecard — the roadmap's core skills include spatial/temporal analytics and the portfolio standard is to exercise SQL where a day lists it. GIS + SQL are both served by the site table + map.

## 3. Licence / attribution

- **Licence/terms:** EPA Air Quality System data is **public domain** (US federal government work; see EPA AirData FAQ — "the ambient monitoring data in AQS are public domain"; no permission or request is needed to use it). No key, no fee, no registration for the pre-generated files.
- **Attribution (required in README + dashboard + notebook)** — EPA's own citation format:
  "US Environmental Protection Agency. Air Quality System Data Mart [internet database] available via https://www.epa.gov/outdoor-air-quality-data. Accessed December 8, 2026."
  (The planner/coder updates the access date to the actual download date.)
- No personal data is involved. No credentials, no secrets, no API key.

## 4. Synthetic-fallback note

If a yearly ZIP is unreachable or returns non-200 twice (after backoff), the coder switches to a **labelled-synthetic** dataset — never silent, never presented as real:

- **Seed:** 42. **Rows:** ~8,000 (10 sites × 731 days + a small number of deliberately missing days). **Schema (identical to the filtered live frame):** `state_code`, `county_code`, `site_num`, `poc`, `site_name`, `city`, `state`, `latitude`, `longitude`, `date_local`, `pm25_mean`, `pm25_max`, `aqi`, `observation_count`, `observation_percent`.
- **Generation:** per-site base level drawn from a plausible range (coastal sites ~6–9 µg/m³ annual mean, valley/inland sites ~10–14 µg/m³); seasonal multiplier peaking in winter (×1.35 Dec–Feb) and dipping in summer (×0.75 Jun–Aug) plus lognormal noise; AQI computed from the synthetic mean with the §2 breakpoints; ~4% of site-days omitted entirely (missing days) and ~4% of present days given `observation_percent` in [25, 95] (partial days). Site names: generic `"<City> — Synthetic Site <n>"` with plausible California lat/lon jitter around 36.5, −119.5 (the site names themselves mark it synthetic).
- **Labelling (mandatory):** file `data/raw/pm25_daily_synthetic.csv`; `data_source.json` records `synthetic: true, seed: 42`; README, dashboard and notebook all carry a visible "SYNTHETIC — live EPA AirData feed unavailable" banner. Synthetic output goes to `data/raw/*_synthetic.csv` and is git-ignored per the portfolio data-commit rule; it must never overwrite a live fetch.

## 5. Verification status

- [x] Primary source confirmed against the live EPA server 2026-12-08 (see §1.2 table; all HTTP 200 keyless; 2024 ZIP downloaded in full and parsed: 740,924 rows, 1,555 sites, 366 days)
- [x] Exact fields confirmed from the parsed file header + sample rows (§1.2)
- [x] AQI availability measured: populated on 398,048/740,924 rows (53.7%) — compute-from-mean path documented (§2)
- [x] Missingness measurable: `Observation Count` / `Observation Percent` per site-day; full-day share 95.6% in 2024 (§1.2)
- [x] Multi-year files confirmed: 2023 and 2025 ZIPs return HTTP 200 with Content-Length (§1.2)
- [x] Licence/attribution confirmed (public domain; EPA citation format, §3)
- [x] Rejections recorded with evidence: OpenAQ 401, AirNow 401, AQS API key-required 400, NOAA CDO token-required 400, Census API key-required 302 (§1.3)
- [x] California scope measured: 90,366 rows / 167 sites in 2024 — subsetting to a fixed site list is required by the data-size rule (§1.2)

### Unverified / conflicts — none blocking

- Exact 2025 date coverage is unmeasured (HEAD only, not downloaded): the coder measures it on download and records it in `data_source.json`; the plan must not hard-code 2025 coverage. Recommended window is 2023–2024 (two complete years); 2025 is optional.
- The EPA server is slow (~11 s per request, 2026-12-08): the pipeline must use generous timeouts (≥ 60 s), one request at a time, max 3 attempts with backoff. This is a performance note, not a data problem.
- Census API returning a key-error redirect is a change from its historically keyless behaviour — recorded as observed in this probe (2026-12-08); irrelevant to the build since population context is optional and droppable.
- The probe ZIP was downloaded to /tmp for parsing only and is not part of the deliverable; the coder re-downloads the files into the day folder's data cache.
