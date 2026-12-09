# Day 32 — Heatwave Risk Analyzer: Research Brief

**Status:** VERIFIED — researcher stage complete, 2026-12-09 (probes run 13:59–14:05 UTC).
**Business question:** Which US counties face the highest combined heat risk — hot summers *and* socially vulnerable populations — so public-health planners can prioritise cooling interventions?
**Scope:** Descriptive ONLY (Day 14 lesson). No predictive ML model. The analysis is a transparent composite heat-risk index + county priority map, with every component shown separately so the ranking can be audited.

## 1. Data sources — verified (one lean pass)

Geographic level for everything: **US county** (5-digit FIPS join key). Scope is the **contiguous US (CONUS)** for the heat source; see coverage note in §5.

### 1a. PRIMARY — Heat exposure: NOAA NCEI nClimDiv, county monthly maximum temperature

nClimDiv is the same county dataset behind NOAA's Climate at a Glance county pages. County values are area-weighted averages of a 5 km grid interpolated from GHCN-Daily station data.

- Base URL: `https://www.ncei.noaa.gov/pub/data/cirs/climdiv/`
- Vintage pointer: `https://www.ncei.noaa.gov/pub/data/cirs/climdiv/procdate.txt` — **verified HTTP 200, contents `20261207`** (2026-12-09 probe). The coder must read this file first and build filenames from it; do not hard-code the date.
- Primary file: `https://www.ncei.noaa.gov/pub/data/cirs/climdiv/climdiv-tmaxcy-v1.0.0-20261207` — **verified HTTP 200, 40,923,036 bytes, Last-Modified 2026-12-07 14:14:13 GMT**. Filename pattern: `climdiv-tmaxcy-v1.0.0-<procdate>` (no extension).
- Companion file (same pattern, same size): `climdiv-tmpccy-v1.0.0-20261207` (monthly mean temperature, element 02). Optional: `climdiv-tmincy-v1.0.0-<procdate>`.
- Format: fixed-width text, one row per county × year. Columns: chars 1–2 state code, 3–5 county FIPS, 6–7 element code (**27 = max temp**, 02 = mean temp), 8–11 year, then 12 monthly values, each 7 chars wide, °F to tenths (e.g. `01001271895  53.70  48.70 …` = Autauga County, AL, tmax, 1895). Missing values are `-99.90`. Parse with `pandas.read_fwf(widths=[11] + [7]*12)`.
- Time coverage: **1895 through latest month available**, updated monthly. Values for the most recent two calendar years are revised monthly.
- Documentation (verified HTTP 200, 7,616 bytes): `https://www.ncei.noaa.gov/data/nclimdiv-monthly/doc/county-readme.txt` — record format, element codes, state-code table.
- Cross-check: Climate at a Glance county pages render from this data — `https://www.ncei.noaa.gov/access/monitoring/climate-at-a-glance/county/time-series/TX-029/pdsi/1/0/2020-2026` and `…/CA-001/tmax/12/7/1895-2024` both **HTTP 200**. (My first probe used county code `CA-006`, which does not exist in California — 404 was a bad code, not a dead source.)
- Rate limits: none published. Polite use: two bulk downloads (tmax + tmpc), one request each, retry with backoff, stop after 3 failed attempts.
- Licence: US federal government work — **public domain** (data.gov record lists CC0-1.0). Attribution: "NOAA National Centers for Environmental Information (NCEI), nClimDiv v1.0.0".
- Size note: each county file is ~41 MB — **do NOT commit the raw file**. Per the portfolio data rule, git-ignore the raw download and commit only the small processed county × year subset the pipeline produces.

### 1b. PRIMARY — Vulnerability: CDC/ATSDR Social Vulnerability Index (SVI) 2022, county layer

- Machine-readable endpoint (ArcGIS FeatureServer, keyless, verified): `https://onemap.cdc.gov/OneMapServices/rest/services/SVI/CDC_ATSDR_Social_Vulnerability_Index_2022_USA/FeatureServer/1/query`
- Verified 2026-12-09: `?where=1%3D1&returnCountOnly=true&f=json` → **HTTP 200, count 3,144 counties**. Sample query `where=ST_ABBR='CA' AND COUNTY='Alameda County'` → **HTTP 200, 1 feature: FIPS `06001`, RPL_THEMES `0.5129`**. Layer has **161 fields**, `maxRecordCount: 2000` — paginate with `resultOffset` (2 pages for all counties). Always send `returnGeometry=false`.
- Example full query: `…/1/query?where=1%3D1&outFields=COUNTY,ST_ABBR,FIPS,RPL_THEMES,RPL_THEME1,RPL_THEME2,RPL_THEME3,RPL_THEME4,EP_AGE65,EP_POV150,EP_DISABL,EP_NOVEH,EP_MOBILE,EP_CROWD,EP_MINRTY,EP_AGE17&returnGeometry=false&resultOffset=0&f=json`
- Source data: ACS 2018–2022, 16 social factors in 4 themes. Field prefixes: `E_*` = estimate (count), `EP_*` = percentage, `EPL_*`/`RPL_*` = percentile rank (0–1), `SPL_*` = sum of percentile ranks.
- Documentation / download page: `https://www.atsdr.cdc.gov/place-health/php/svi/svi-data-documentation-download.html` (HTTP 200) and data dictionary PDF `https://svi.cdc.gov/map/data/docs/SVI2022Documentation_5.17.2024.pdf`. Note: the download page is JS-driven — no stable direct county-CSV URL was found (a guessed `…/2022_SVI_Data/CSV/SVI2022_US_county.csv` path returned **404**). The FeatureServer above is the verified machine-readable route.
- Rate limits: none published; ArcGIS paginates at 2,000 records. Polite use: 2 paged queries, seconds apart.
- Licence: CDC public data, free to use with citation. Suggested citation: "Centers for Disease Control and Prevention / Agency for Toxic Substances and Disease Registry / Geospatial Research, Analysis, and Services Program. CDC/ATSDR Social Vulnerability Index 2022 Database U.S."

### 1c. OPTIONAL stretch only — true daily hot-day counts: NOAA GHCN-Daily (S3 open-data bucket)

Only if the planner wants genuine "days ≥90 °F" instead of the monthly-mean proxy (§2). It is station-level, so the coder would have to select stations, filter to TMAX, and aggregate stations → county. Heavier; not the primary route.

- Bucket: `https://noaa-ghcn-pds.s3.amazonaws.com/` — `ghcnd-stations.txt` **HTTP 200** (station metadata, last modified 2026-12-05), `readme.txt` **HTTP 200**.
- Yearly station files live under `csv.gz/<year>.csv.gz` (found via S3 `list-type=2` listing). Verified: `csv.gz/2022.csv.gz` **HTTP 200, 97,608,893 bytes, Last-Modified 2022-09-09**. Caveat: **the series ends at 2022 in this mirror — `2023.csv.gz` and `2024.csv.gz` return 404**, and the paths in the bucket's own readme (`by_year/…`, `all/<station>.dly.gz`, `ghcnd_all.tar.gz`) all return **404**. Treat as a stale mirror: usable through 2022 only.
- Format: GHCN-Daily CSV (station id, date, element TMAX/TMIN, value in tenths of °C, quality flags). TMAX ≥ 32.2 °C ⇔ ≥ 90 °F.

## 2. Metrics to compute

All metrics are descriptive statistics / a transparent composite index. No model is trained and nothing is forecast.

### Heat exposure (from nClimDiv county tmax, monthly °F)

| Metric | Definition |
|---|---|
| Summer mean daily max (recent) | Mean of Jun–Aug monthly tmax, averaged over **1995–2024** (recent 30 years) |
| Summer mean daily max (baseline) | Same, over **1961–1990** |
| Summer warming anomaly | Recent − baseline (°F) |
| Hot months (proxy) | Count of May–Sep months in 1995–2024 whose monthly mean tmax is **≥ 90 °F**. This is a **monthly-mean proxy, NOT a count of days ≥ 90 °F** — label it exactly that way in every chart/README. (True daily counts need GHCN-Daily, §1c.) |
| Summer tmax trend | Linear slope of Jun–Aug mean tmax vs year, 1995–2024 (°F/decade) |
| Annual mean max (context) | Mean of all 12 monthly tmax values, 1995–2024 |

### Vulnerability (from SVI 2022 county)

| Metric | Field | Definition |
|---|---|---|
| Overall vulnerability | `RPL_THEMES` | Overall SVI percentile rank, 0 (least) – 1 (most vulnerable) |
| Theme ranks | `RPL_THEME1`–`RPL_THEME4` | 1 Socioeconomic status; 2 Household characteristics; 3 Racial & ethnic minority status; 4 Housing type / transportation |
| Component shares (display) | `EP_AGE65`, `EP_POV150`, `EP_DISABL`, `EP_NOVEH`, `EP_MOBILE`, `EP_CROWD`, `EP_MINRTY`, `EP_AGE17` | % of population: aged 65+, below 150% of poverty, with a disability, in households with no vehicle, in mobile homes, in crowded housing, minority, aged ≤ 17. (All `EP_*` are percentages; `E_*` are the underlying counts.) |

### Composite — Heat Risk Index (proposed default; planner to confirm weights)

- Normalise each exposure metric to 0–1 by min–max across counties in the sample; average them into an **Exposure Score** (components: summer mean daily max, warming anomaly, hot-months proxy, trend — equal weights unless the planner says otherwise).
- **Heat Risk Index = 0.5 × Exposure Score + 0.5 × RPL_THEMES.** Show both components alongside the index in every table/chart so the ranking is auditable — a county must never appear as a single unexplained number.
- Priority tiers by index quintile: Very high / High / Moderate / Low / Very low. Report the top-20 counties with county + state, FIPS, index, exposure, vulnerability, and summer mean max.

## 3. Licence / attribution

- nClimDiv: US federal work, public domain (CC0-1.0). Cite NOAA NCEI, nClimDiv v1.0.0, vintage from `procdate.txt`.
- SVI 2022: CDC/ATSDR public data; cite as in §1b.
- No keys, accounts, or credentials are used anywhere. Nothing to put in `.env`.

## 4. Synthetic-fallback note (if a live source is unreachable)

Labelled synthetic fallback, **seed 42**, only if a live download fails after 3 retries: generate 100 synthetic counties with plausible ranges (summer mean daily max 75–105 °F, anomaly −1 to +4 °F, hot-months proxy 0–30, RPL_THEMES uniform 0–1, component shares within observed SVI ranges), run the identical pipeline, and record `synthetic: true` + `seed: 42` in `data_source.json`. Synthetic output goes to `data/raw/*_synthetic.json` (git-ignored) and must never overwrite a live raw file. Prefer live data; the fallback exists so the pipeline still runs end-to-end offline.

## 5. Verification status

- [x] Endpoints confirmed against the official docs (2026-12-09; HTTP statuses recorded above)
- [x] Any unverified conflict recorded, with the test order to resolve it — see below

### Rejected candidates (with evidence)

| Candidate | Verdict | Evidence (2026-12-09) |
|---|---|---|
| Census API (`api.census.gov`, ACS 2023 & 2022) | **Rejected — now key-gated** | Keyless `…/data/2023/acs/acs5?get=NAME&for=us:1` → HTTP 302 → `https://api.census.gov/data/missing_key.html` ("Missing Key" page). Same for 2022 ACS. Do not use; SVI already embeds the needed ACS variables. |
| CDC EPHT Tracking API, data endpoint `getCoreHolder` (measure 423, annual extreme-heat days — the ideal true hot-day metric) | **Rejected as primary — anonymous rate limit exhausted / token-gated** | Catalog endpoints work: `contentareas/json` HTTP 200 (content area **35 = Heat & Heat-related Illness (HRI)**), `indicators/35` HTTP 200 (indicator **173 = Historical Temperature & Heat Index**), `measures/173` HTTP 200 (7 measures incl. **423 = Annual Number of Extreme Heat Days May–Sep**, **357 = Daily Maximum Temperature**, **358 = Daily Maximum Heat Index**). But `getCoreHolder/423/2/ALL/ALL/2023/0/0` returned HTTP 200 with body `code: 429, "Request limit exceeded. To increase your limit, request an API token"` (help: `ephtracking.cdc.gov/apihelp`; token via email to CDC). No account will be created for this day. Revisit only if Victor requests a token. |
| GHCN-Daily `by_year/` yearly files, `/all/` station `.dly.gz`, `ghcnd_all.tar.gz` | **Rejected as documented paths — layout changed** | All return 404 on the S3 bucket. Yearly files actually live under `csv.gz/<year>.csv.gz` and end at 2022 (see §1c). |
| NOAA U.S. Climate Normals 1991–2020 (guessed path) | **Not pursued** | `…/data/us-climate-normals/access/1991-2020/station-inventory.csv` → 404; nClimDiv covers the need with a longer record. |
| Climate at a Glance per-county CSV download | **No stable URL found** | County pages are HTTP 200 but the download link is JS-filled (GCS); my guessed `.csv`-suffix URL → 404. Use the nClimDiv files instead — same underlying data. |

### Conflicts / uncertainties for the planner

1. **Monthly means cannot yield true days ≥ 90 °F.** The primary heat metrics are monthly-mean based; the hot-months count is a proxy and must be labelled as such. If the planner wants true daily counts, the only verified route is GHCN-Daily (§1c), capped at 2022 and station-level — a materially bigger build. Recommended: ship the proxy, note the limitation.
2. **Coverage mismatch on join.** nClimDiv county files cover CONUS state codes 01–48 only; SVI has 3,144 counties including Alaska, Hawaii, and territories. The join will drop non-CONUS counties — the pipeline must report the dropped count and list them, and the README must state the map is CONUS-only.
3. **Raw file size.** Each nClimDiv county file is ~41 MB (tmax verified 40,923,036 bytes). Raw downloads must be git-ignored; only the processed county-level subset is committed.
4. **EPHT 429 may be transient.** The 429 could be a shared-IP quota rather than a permanent block, but the documented remedy is a token, so it is treated as rejected for this day. Do not retry it in the build.
5. **nClimDiv vintage moves monthly.** The coder reads `procdate.txt` at build time; the brief's `20261207` vintage is a snapshot, not a constant. If the file is missing at build time, fall back to the synthetic route (§4) rather than guessing a date.
