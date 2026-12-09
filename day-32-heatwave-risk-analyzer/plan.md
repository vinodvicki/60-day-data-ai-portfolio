# Day 32 — Heatwave Risk Analyzer: Build Plan

**Status:** PLANNER COMPLETE — 2026-12-09 (Wed, ~06:10 PST).
**Source of truth:** `research_brief.md` (stage 1, verified 2026-12-09) + this plan.
**Rule:** If brief and plan disagree, the plan wins and the difference is noted
(§11). **No extra web searches** — the coder reuses the brief + this plan only.
**Roadmap entry (verbatim):** Day 32 | Heatwave Risk Analyzer — "Problem /
analysis: Combine heat exposure indicators with publicly available
vulnerability measures at an aggregate geographic level. GitHub deliverable:
Heat risk priority map with transparent methodology." **Descriptive scope
ONLY — no predictive ML model.** Composite heat-risk index + transparent
methodology is the analysis.

## 1. Problem

Some US counties are hot, some are socially vulnerable, and the counties
that are both are where a heatwave turns deadly first — but heat and
vulnerability are usually reported separately, so planners cannot see where
they overlap. This project combines, at county level for the contiguous US,
**NOAA summer heat exposure (1995–2024, against a 1961–1990 baseline) with
the CDC/ATSDR Social Vulnerability Index 2022** into one transparent,
auditable Heat Risk Index, and maps it so public-health planners can see
exactly which counties to prioritise for cooling interventions.

Questions the analysis / dashboard answers:

1. **Which counties face the highest combined heat risk, and why?** Ranked
   priority list (top 20) with the index AND both components shown
   separately — exposure score and vulnerability rank — so any ranking can
   be audited, never a single unexplained number.
2. **Where do heat and vulnerability overlap, and where do they not?**
   Exposure-vs-vulnerability scatter: counties that are hot-but-resilient
   vs mild-but-vulnerable, and the high-high quadrant that drives the
   priority map.
3. **How has summer heat changed, and who is most exposed to that change?**
   Summer (Jun–Aug) mean daily-max trend 1995–2024 (°F/decade) and the
   warming anomaly vs the 1961–1990 baseline, nationally and for the
   highest-risk counties; plus which vulnerability themes (socioeconomic,
   household, minority status, housing/transport) dominate in the
   highest-risk tier.

## 2. Audience / decision-maker

- **Primary: public-health planners** (county/state health departments,
  emergency managers) deciding where to put cooling centres, outreach, and
  heat-health messaging first. The priority map + top-20 table are the
  decision surface; the component split is what makes the ranking
  defensible in a meeting.
- **Secondary: a data reader / resident** checking how their own county
  ranks and what drives it (heat, vulnerability, or both).
- **Portfolio audience:** the project demonstrates a transparent composite
  index (normalisation, weighting, tiers — all shown, all reproducible),
  a county choropleth, and honest handling of a proxy metric.

### 2.1 What is NOT built (scope guardrails)

- **No predictive ML model, no forecast.** The roadmap entry is descriptive
  (Day 14 lesson). No model is trained; nothing is predicted. The index is
  a descriptive composite, not a prediction of deaths, hospitalisations,
  or future heat.
- **No true "days ≥ 90 °F" count.** Monthly nClimDiv means cannot yield
  daily counts. The hot-months proxy (§2.2) is used instead and labelled
  as a proxy on every surface. The GHCN-Daily stretch is **rejected**
  (§11.1): station-level, heavier build, mirror ends 2022.
- **No Alaska, Hawaii, or territories on the map.** nClimDiv covers CONUS
  only; the join drops them and the pipeline reports the dropped count
  (§3.5). The map and all rankings are CONUS-only — stated on every
  surface.
- **No EPHT data.** The CDC EPHT extreme-heat-days endpoint is token-gated
  / rate-limited (brief §5); do not retry it in the build.
- **No Census API fetch.** Key-gated (brief §5); SVI already embeds the
  needed ACS variables. Do not block the build on Census.
- **No GeoPandas, no Plotly geo, no CDN basemap.** The choropleth is drawn
  with matplotlib from GeoJSON polygons (Day 17 precedent, §6).

### 2.2 Metric definitions (copied VERBATIM from research_brief.md §2)

**Heat exposure** (from nClimDiv county monthly tmax, °F; missing = −99.90):

- **Summer mean daily max (recent)** = mean of Jun–Aug monthly tmax,
  averaged over **1995–2024** (recent 30 years).
- **Summer mean daily max (baseline)** = same, over **1961–1990**.
- **Summer warming anomaly** = recent − baseline (°F).
- **Hot months (proxy)** = count of May–Sep months in 1995–2024 whose
  monthly mean tmax is **≥ 90 °F**. This is a **monthly-mean proxy, NOT a
  count of days ≥ 90 °F** — label it exactly that way in every chart /
  README / dashboard panel. (True daily counts need GHCN-Daily, brief §1c.)
- **Summer tmax trend** = linear slope of Jun–Aug mean tmax vs year,
  1995–2024 (°F/decade).
- **Annual mean max (context)** = mean of all 12 monthly tmax values,
  1995–2024.

**Vulnerability** (from SVI 2022 county; all `EP_*` are percentages):

- **Overall vulnerability** = `RPL_THEMES` (overall SVI percentile rank,
  0 least – 1 most vulnerable).
- **Theme ranks** = `RPL_THEME1`–`RPL_THEME4`: 1 Socioeconomic status;
  2 Household characteristics; 3 Racial & ethnic minority status;
  4 Housing type / transportation.
- **Component shares (display)** = `EP_AGE65`, `EP_POV150`, `EP_DISABL`,
  `EP_NOVEH`, `EP_MOBILE`, `EP_CROWD`, `EP_MINRTY`, `EP_AGE17` (% of
  population: aged 65+, below 150% of poverty, with a disability, in
  households with no vehicle, in mobile homes, in crowded housing,
  minority, aged ≤ 17).

### 2.3 Plan-fixed metric decisions (planner's additions — §11)

- **Exposure Score (FIXED):** min–max normalise each of the four exposure
  components to 0–1 **across the counties in the joined sample**
  (CONUS counties with both heat and SVI data), then average with **equal
  weights (0.25 each)**: summer mean daily max (recent), warming anomaly,
  hot-months proxy count, summer tmax trend. Components are normalised
  independently; a county's exposure score is the mean of its four
  normalised components. The normalisation is sample-dependent — the
  methodology note states the min/max actually used (recorded in
  `data_source.json` per component).
- **Heat Risk Index (FIXED — confirms the brief's proposal):**
  **HRI = 0.5 × Exposure Score + 0.5 × RPL_THEMES.** Both components are
  shown alongside the index in every table/chart. A county must never
  appear as a single unexplained number.
- **Priority tiers (FIXED):** HRI **quintiles** across the joined sample:
  Very high (top quintile, HRI ≥ 80th percentile), High (60th–80th),
  Moderate (40th–60th), Low (20th–40th), Very low (bottom quintile).
  Quintile cut points are computed from the data and recorded in
  `data_source.json` and `county_risk.csv` metadata — never hard-coded.
- **Top-20 priority counties (FIXED):** the 20 highest-HRI counties, each
  with county + state, FIPS, HRI, exposure score, RPL_THEMES, summer mean
  daily max (recent), and tier — in `top20_priority.csv`, the dashboard,
  and chart 03.
- **Trend slope (FIXED):** ordinary least squares (numpy `polyfit`, degree
  1) of annual Jun–Aug mean tmax vs year, 1995–2024, reported in
  °F/decade. No p-value is required (descriptive scope); do not add scipy
  for this.
- **Hot-months maximum:** 150 (5 months × 30 years). Report the observed
  max alongside the count so the scale is visible.
- **Rounding:** floats in committed CSVs to 2 dp, except percentile ranks
  and the HRI / exposure score to 4 dp (they are the ranked quantities;
  2 dp would create false ties).

### 2.4 Attribution (required in README + dashboard + notebook — verbatim)

- Heat: "NOAA National Centers for Environmental Information (NCEI),
  nClimDiv v1.0.0" (vintage from `procdate.txt`; the coder updates the
  vintage to the actual download date).
- Vulnerability: "Centers for Disease Control and Prevention / Agency for
  Toxic Substances and Disease Registry / Geospatial Research, Analysis,
  and Services Program. CDC/ATSDR Social Vulnerability Index 2022
  Database U.S."

## 3. Data

### 3.1 Source decision — nClimDiv + SVI 2022 CHOSEN; GHCN / EPHT / Census NOT USED

- **Chosen: NOAA NCEI nClimDiv county monthly tmax** (public domain, keyless
  bulk download) + **CDC/ATSDR SVI 2022 county layer** (ArcGIS
  FeatureServer, keyless, paginated). Both verified live 2026-12-09
  (brief §1, §5).
- **GHCN-Daily: not used** — station-level, heavier build, mirror ends
  2022 (§11.1). The hot-months proxy is shipped instead.
- **CDC EPHT Tracking API: not used** — data endpoint returns 429 /
  token-gated (brief §5). Do not retry it.
- **Census API: not used** — key-gated (brief §5). SVI embeds the ACS
  variables.
- **NOAA U.S. Climate Normals / Climate at a Glance CSV: not used** —
  no stable URL (brief §5); nClimDiv covers the need.

### 3.2 Primary source A — NOAA nClimDiv county tmax (verified live 2026-12-09)

| Item | Value (from brief §1a — copy, do not re-verify) |
|---|---|
| Base URL | `https://www.ncei.noaa.gov/pub/data/cirs/climdiv/` |
| Vintage pointer | `https://www.ncei.noaa.gov/pub/data/cirs/climdiv/procdate.txt` — verified contents `20261207` (2026-12-09 probe). **The coder reads this file first and builds filenames from it; do not hard-code the date.** |
| Primary file | `climdiv-tmaxcy-v1.0.0-<procdate>` (no extension) — verified HTTP 200, **40,923,036 bytes**, Last-Modified 2026-12-07 |
| Companion file | `climdiv-tmpccy-v1.0.0-<procdate>` (monthly mean temp, element 02) — same pattern/size. Downloaded as a context check only; the pipeline uses tmax for all metrics. |
| Format | Fixed-width text, one row per county × year. Cols: chars 1–2 state code, 3–5 county FIPS, 6–7 element code (**27 = max temp**), 8–11 year, then 12 monthly values, each 7 chars wide, °F to tenths. Missing = `-99.90`. Parse with `pandas.read_fwf(widths=[11] + [7]*12)`. |
| Coverage | **1895 through latest month available**, updated monthly. Most recent two calendar years are revised monthly. **CONUS only** (state codes 01–48). |
| Documentation | `https://www.ncei.noaa.gov/data/nclimdiv-monthly/doc/county-readme.txt` (HTTP 200) |
| Licence | US federal work — public domain (CC0-1.0) |
| Rate limits | None published. Polite use: two bulk downloads (tmax + tmpc), one request each, retry with backoff, stop after 3 failed attempts. |

**Fetch plan (FIXED):** download `procdate.txt`, then
`climdiv-tmaxcy-v1.0.0-<procdate>` and `climdiv-tmpccy-v1.0.0-<procdate>`
to the `data/raw/` cache (git-ignored, ~41 MB each). Parse tmax only for
metrics; verify tmpc parses (row-count sanity check) but do not use it in
any metric. FIPS key = state code (2 digits, zero-padded) + county code
(3 digits, zero-padded) = 5-digit string. Expected counties: ~3,100 CONUS
counties — **do not hard-code a county count**; the coder measures the
real count and records it in `data_source.json`.

### 3.3 Primary source B — CDC/ATSDR SVI 2022 county layer (verified live 2026-12-09)

| Item | Value (from brief §1b — copy, do not re-verify) |
|---|---|
| Endpoint | `https://onemap.cdc.gov/OneMapServices/rest/services/SVI/CDC_ATSDR_Social_Vulnerability_Index_2022_USA/FeatureServer/1/query` |
| Auth | **None.** Keyless ArcGIS FeatureServer. |
| Verified | `?where=1%3D1&returnCountOnly=true&f=json` → HTTP 200, **count 3,144 counties**. Sample: `ST_ABBR='CA' AND COUNTY='Alameda County'` → 1 feature, FIPS `06001`, RPL_THEMES `0.5129`. Layer has 161 fields, `maxRecordCount: 2000` — **paginate with `resultOffset`** (2 pages). Always send `returnGeometry=false`. |
| Fields fetched | `COUNTY, ST_ABBR, FIPS, RPL_THEMES, RPL_THEME1, RPL_THEME2, RPL_THEME3, RPL_THEME4, EP_AGE65, EP_POV150, EP_DISABL, EP_NOVEH, EP_MOBILE, EP_CROWD, EP_MINRTY, EP_AGE17` |
| Source data | ACS 2018–2022, 16 social factors in 4 themes. `E_*` = count, `EP_*` = %, `RPL_*` = percentile rank (0–1). |
| Docs | `https://www.atsdr.cdc.gov/place-health/php/svi/svi-data-documentation-download.html`; dictionary PDF `https://svi.cdc.gov/map/data/docs/SVI2022Documentation_5.17.2024.pdf` |
| Licence | CDC public data, free to use with citation (§2.4). |
| Rate limits | None published. Polite use: 2 paged queries, seconds apart, retry with backoff, max 3 attempts per page. |

**Fetch plan (FIXED):** two paged queries (`resultOffset=0` and `2000`,
`outFields` as above, `returnGeometry=false`, `f=json`), concatenated
into one frame keyed by 5-digit string `FIPS`. Record the fetched row
count (expect 3,144 — do not hard-code it).

### 3.4 Geometry — Plotly county GeoJSON (planner's addition, Day 17 precedent)

| Item | Value |
|---|---|
| File | `https://raw.githubusercontent.com/plotly/datasets/master/geojson-counties-fips.json` (~3.2 MB, county polygons keyed by 5-digit FIPS `id`) |
| Use | County choropleth (chart 01), drawn with **matplotlib** `Polygon`
  patches — **no GeoPandas, no Plotly geo, no kaleido** (Day 17
  precedent: chart 04 drawn from this same GeoJSON with matplotlib). |
| Fetch | One request at build time, 3 retries with backoff, cached to
  `data/raw/geojson-counties-fips.json` (**git-ignored**, ~3.2 MB).
  The coder verifies HTTP 200 at build time; the URL is portfolio-
  precedented (Day 17), not researcher-verified — if it 404s, that is
  a build defect to report, not something to silently work around. |
| Fallback | If the GeoJSON fetch fails after 3 retries, chart 01 degrades to
  the **state tile-grid cartogram** (§6, chart 01b) built from
  `state_summary.csv` — no invented geometry, layout table in §6. |

### 3.5 Join + coverage rules (FIXED)

- **Join key:** 5-digit string FIPS, zero-padded on both sides.
  Inner join of heat-exposure counties with SVI counties.
- **Coverage mismatch (brief §5, conflict 2):** nClimDiv is CONUS-only;
  SVI has 3,144 counties incl. Alaska, Hawaii, territories. The join
  **drops non-CONUS SVI counties** — the pipeline must report the
  dropped count and list the dropped states/territories, in
  `data_source.json` and `data/README.md`, and the README must state
  the map is CONUS-only. Also report any CONUS heat county with no SVI
  match (and vice versa) — expect zero, but measure it, don't assume it.
- **Missing values:** nClimDiv `-99.90` → NaN before any aggregation.
  A county-year with any missing Jun–Aug month is excluded from that
  year's summer mean (record the exclusion count). SVI rows with null
  `RPL_THEMES` are excluded from the join and counted.
- **Committed data sizes (FIXED):** processed county files (see §3.6)
  must total **< 5 MB per day folder**, each file **< 1 MB** where
  feasible — `summer_tmax_annual.csv` is the one deliberate exception
  (county × year, ~93k rows, budget < 2 MB; if it exceeds 2 MB, round
  to 1 dp and re-measure — do not split the file). Raw nClimDiv files
  (~41 MB each), the tmpc companion, and the GeoJSON (~3.2 MB) are
  **git-ignored** (Day 8/9 precedent) and re-downloaded at build time;
  the committed processed CSVs are the provenance record.

### 3.6 Committed data files and expected sizes (FIXED)

| File | Expected size | Notes |
|---|---|---|
| `data/processed/heat_exposure.csv` | ~0.4 MB | One row per CONUS county: FIPS, county, state, summer mean tmax recent + baseline, anomaly, hot-months proxy, trend °F/decade, annual mean max (§2.2–2.3) |
| `data/processed/vulnerability.csv` | ~0.4 MB | One row per SVI county kept: FIPS, county, state, RPL_THEMES, RPL_THEME1–4, 8 EP_* shares (§2.2) |
| `data/processed/county_risk.csv` | ~0.5 MB | **Master table.** Inner join: all exposure + vulnerability columns + `exposure_score`, `hri`, `tier`. Floats 2 dp, ranks/HRI 4 dp (§2.3) |
| `data/processed/summer_tmax_annual.csv` | < 2 MB | County × year Jun–Aug mean tmax, 1995–2024 (~93k rows): FIPS, year, summer_mean_tmax, n_months. Feeds the trend chart + offline trend recompute |
| `data/processed/top20_priority.csv` | < 5 KB | 20 rows (§2.3) |
| `data/processed/state_summary.csv` | < 5 KB | One row per state: n counties, mean HRI, mean exposure, mean RPL_THEMES, max-county HRI + its county, tier shares |
| `data/processed/county_centroids.csv` | ~0.2 MB | FIPS, lon, lat — polygon centroids computed from the GeoJSON at build time (feeds the scatter fallback + offline map rebuild) |
| **Total committed data** | **< ~4 MB** | Under the 5 MB per-day-folder rule |

### 3.7 Data rules

- **Small data committed:** per §3.6. The processed CSVs ARE committed
  (provenance record). `.gitignore` must NOT exclude `data/` itself
  (Day 1 lesson d) — only the raw cache (`data/raw/*`) and the synthetic
  fallback (§3.8).
- **`data_source.json` is the fetch record:** source, file URLs, procdate
  vintage, access date, windows (recent 1995–2024, baseline 1961–1990),
  rows fetched / parsed / kept per source, join counts (matched, dropped
  non-CONUS with count + states, unmatched both ways), normalisation
  min/max per exposure component, HRI quintile cut points, `synthetic`
  (bool), `seed` (42 or null), attribution, fetch mode/retries/duration.
  It is written by the live/synthetic fetch only — **offline rebuilds
  must NOT clobber it** (§3.9).
- **No credentials anywhere.** No API key is used; none may appear in code,
  data, docs, or tests.

### 3.8 Synthetic fallback (verbatim parameters from brief §4 + planner's geometry fix)

If a live download fails after 3 retries, the coder switches to a
**labelled-synthetic** dataset — never silent, never presented as real:

- **Seed:** 42. **Rows:** 100 synthetic counties. **Schema (identical to
  the joined live frame):** FIPS, county, state, summer mean tmax,
  baseline, anomaly, hot-months, trend, annual mean max, RPL_THEMES,
  RPL_THEME1–4, the 8 EP_* shares, exposure_score, hri, tier.
- **Generation (brief §4 ranges):** summer mean daily max 75–105 °F,
  anomaly −1 to +4 °F, hot-months proxy 0–30, RPL_THEMES uniform 0–1,
  component shares within observed SVI ranges. Trend: uniform −0.5 to
  +1.5 °F/decade. Baseline = recent − anomaly.
- **Geometry (planner's addition):** synthetic counties get lat/lon drawn
  uniform over the CONUS bbox (25–49 °N, −125 to −67 °W) so the map still
  renders; FIPS are `99001`–`99100` (state code 99 — no real county uses
  it), county names `Synthetic County <n>`, state `XX`. The map labels
  them synthetic.
- **Labelling (mandatory):** files `data/raw/*_synthetic.csv`
  (git-ignored); `data_source.json` records `synthetic: true, seed: 42`;
  README, dashboard and notebook all carry a visible "SYNTHETIC — live
  NOAA/CDC feeds unavailable" banner. Synthetic output must never
  overwrite a live raw file.

### 3.9 Offline reproducibility (Day 26 CI-flake lessons — apply from the start)

- `python src/data_pipeline.py --offline` (alias `--use-cache`) rebuilds
  ALL processed files from the committed `data/processed/*.csv` with
  **no network**, and must reproduce the processed files
  **byte-identically, or tolerance-identically where justified**
  (floating-point CSVs: compare with an absolute tolerance, e.g. `1e-6`,
  and document the tolerance in the test; never claim byte-identity for
  a file that cannot be byte-identical). Offline mode does NOT re-download
  nClimDiv / SVI / GeoJSON and does NOT re-parse the raw fixed-width
  files — it reads the committed processed CSVs (which already carry the
  resolved metrics). It DOES recompute the join, exposure score, HRI,
  tiers, top-20 and state summary from `heat_exposure.csv` +
  `vulnerability.csv` (+ `summer_tmax_annual.csv` for the trend check).
  The 1961–1990 baseline is read from `heat_exposure.csv`, not
  re-derived offline — document that limit in `data/README.md`.
- **SQLite is not used this day** (no SQL module — §11.7), so there is no
  SQLite byte-comparison trap.
- **Version-stamp test stamps a DIFFERENT version from the file's own** —
  the test operates on a tmp copy of `data_source.json` and stamps a
  version string different from the file's recorded version, asserting
  the stamp lands; it never rewrites `data/data_source.json` in place.
- Offline mode must not rewrite `data_source.json` (it records the fetch;
  a rebuild is not a fetch). If the pipeline writes it at all in offline
  mode, it must write identical content.

## 4. File tree (exact — mirrors Day 31)

```
day-32-heatwave-risk-analyzer/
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
│   │   ├── climdiv-tmaxcy-v1.0.0-<procdate>
│   │   ├── climdiv-tmpccy-v1.0.0-<procdate>
│   │   └── geojson-counties-fips.json
│   └── processed/
│       ├── heat_exposure.csv
│       ├── vulnerability.csv
│       ├── county_risk.csv
│       ├── summer_tmax_annual.csv
│       ├── top20_priority.csv
│       ├── state_summary.csv
│       └── county_centroids.csv
├── notebooks/
│   └── analysis.ipynb
├── src/
│   ├── __init__.py
│   ├── data_pipeline.py
│   ├── make_charts.py
│   └── app.py
├── outputs/
│   ├── insights_summary.md
│   └── charts/
│       ├── 01_priority_map.png
│       ├── 02_exposure_vs_vulnerability.png
│       ├── 03_top20_priority.png
│       ├── 04_summer_trend.png
│       └── 05_vulnerability_themes.png
├── screenshots/
│   └── dashboard.png
└── tests/
    ├── conftest.py
    ├── test_pipeline.py
    ├── test_make_charts.py
    ├── test_smoke.py
    └── test_offline.py
```

Notes on the tree:

- `src/requirements.txt` is a scaffold artefact (mirrors the root
  `requirements.txt`); keep it, as on Day 31.
- Raw filenames are FIXED by this plan (§11.6) except the procdate, which
  is read live from `procdate.txt` — never hard-coded. The synthetic
  files, if used, are `data/raw/*_synthetic.csv` (git-ignored). Raw files
  are a local build cache only — git-ignored, never pushed (§3.5).
- Exactly **5 charts** (§6). CI accepts 2+; this day ships 5.
- No extra files beyond this tree without a plan change. No `sql_queries.py`
  / `geo.py` / `gis.py` module: map logic lives in `make_charts.py`
  (matplotlib only).

## 5. Per-file responsibilities and function signatures

All `src/` functions are fully type-annotated (mypy strict-by-default,
`disallow_untyped_defs = true`; test functions at least `-> None`, helpers
fully typed). `src/` is a package (`src/__init__.py`); mypy runs from inside
the day folder — `(cd <day> && python -m mypy src tests)` — never from inside
`src/`, never with `mypy_path = "src"` (AGENTS.md tooling note).

### 5.1 `src/data_pipeline.py` — download, parse, fetch, join, index, persist

Owns the procdate read, both nClimDiv downloads + fixed-width parse, the
SVI paged fetch, the GeoJSON fetch + centroid extraction, all exposure /
vulnerability / composite computations, the synthetic fallback, and the
offline rebuild. CLI:
`python src/data_pipeline.py [--offline | --use-cache] [--synthetic]`
(default = live download). `--offline`/`--use-cache` = rebuild from
committed `data/processed/*.csv` with no network (§3.9). `--synthetic` =
force the labelled synthetic fallback (for testing the fallback path only).

```python
BASE_URL: str  # "https://www.ncei.noaa.gov/pub/data/cirs/climdiv"
SVI_URL: str  # FeatureServer query endpoint, brief §1b
GEOJSON_URL: str  # §3.4
TIMEOUT_SECONDS: int  # 60
MAX_ATTEMPTS: int  # 3
RECENT_YEARS: tuple[int, int]  # (1995, 2024)
BASELINE_YEARS: tuple[int, int]  # (1961, 1990)
HOT_MONTHS: tuple[int, ...]  # (5, 6, 7, 8, 9) — May–Sep
HOT_THRESHOLD_F: float  # 90.0
EXPOSURE_COMPONENTS: list[str]  # ["summer_mean_tmax", "anomaly", "hot_months", "trend_per_decade"]
EXPOSURE_WEIGHT: float  # 0.5
VULNERABILITY_WEIGHT: float  # 0.5

def read_procdate(base_url: str = BASE_URL) -> str: ...  # strip() the txt body; validate ^\d{8}$
def download_file(url: str, dest: Path) -> Path: ...  # one request, timeout, 3 attempts, backoff
def parse_nclimdiv(path: Path, element: str = "27") -> pd.DataFrame: ...  # read_fwf widths [11]+[7]*12; -99.90 → NaN; cols fips, year, m01..m12
def fetch_svi() -> pd.DataFrame: ...  # 2 paged queries, resultOffset 0/2000, returnGeometry=false; cols §3.3
def fetch_geojson(dest: Path) -> dict[str, Any]: ...  # §3.4; returns parsed GeoJSON
def build_exposure(tmax: pd.DataFrame) -> pd.DataFrame: ...  # §2.2 metrics → heat_exposure.csv rows
def build_summer_annual(tmax: pd.DataFrame) -> pd.DataFrame: ...  # county × year Jun–Aug mean, 1995–2024
def build_vulnerability(svi: pd.DataFrame) -> pd.DataFrame: ...  # cleaned SVI → vulnerability.csv rows
def compute_exposure_score(exposure: pd.DataFrame) -> pd.DataFrame: ...  # min-max normalise 4 comps, mean → exposure_score; returns normalisation min/max too
def compute_hri(joined: pd.DataFrame) -> pd.DataFrame: ...  # HRI = 0.5*exposure + 0.5*RPL_THEMES; quintile tiers → tier
def build_top20(risk: pd.DataFrame) -> pd.DataFrame: ...  # 20 highest HRI, §2.3 columns
def build_state_summary(risk: pd.DataFrame) -> pd.DataFrame: ...  # per-state aggregates + tier shares
def build_county_centroids(geojson: dict[str, Any]) -> pd.DataFrame: ...  # FIPS, lon, lat from polygon centroids
def generate_synthetic(seed: int = 42) -> pd.DataFrame: ...  # §3.8, 100 counties incl. lat/lon + FIPS 99xxx
def write_data_source(path: Path, record: dict[str, Any]) -> None: ...
def main(argv: list[str] | None = None) -> int: ...
```

Rules: one request at a time; timeout ≥ 60 s; exponential backoff, max 3
attempts per file/page; stop condition §3.2/§3.3 (non-200 after 3 attempts
→ synthetic fallback, §3.8). `parse_nclimdiv` must validate the element
code column is 27 for tmax (02 for tmpc) and drop any other element rows
rather than silently mixing them. `build_exposure` excludes a county-year
from a summer mean if any Jun–Aug month is missing and counts the
exclusions. `compute_exposure_score` records the per-component min/max
used (returned for `data_source.json`); normalisation is over the joined
sample only. `compute_hri` assigns tiers from computed quintile cut
points and returns the cut points for the record. The pipeline logs the
join counts (matched / dropped non-CONUS / unmatched) — see §3.5.

### 5.2 `src/make_charts.py` — the 5 charts (§6)

```python
def chart_priority_map(risk: pd.DataFrame, geojson_path: Path, centroids: pd.DataFrame, out: Path) -> Path: ...
def chart_exposure_vs_vulnerability(risk: pd.DataFrame, out: Path) -> Path: ...
def chart_top20_priority(top20: pd.DataFrame, out: Path) -> Path: ...
def chart_summer_trend(annual: pd.DataFrame, risk: pd.DataFrame, out: Path) -> Path: ...
def chart_vulnerability_themes(risk: pd.DataFrame, out: Path) -> Path: ...
def make_all_charts(processed_dir: Path, charts_dir: Path) -> list[Path]: ...
```

All charts: matplotlib, labelled axes, units in °F / °F-per-decade /
index points, title + source line ("NOAA nClimDiv + CDC/ATSDR SVI 2022,
CONUS only"), legible at README width (≥ 1000 px wide, no clipped
labels). `make_all_charts` reads only `data/processed/*.csv` (+ the
cached GeoJSON path, if present) and writes exactly the 5 files in §6.
**Map rule (Day 7/17 lessons): matplotlib polygons from the GeoJSON
only — no Plotly geo, no CDN topojson, no external basemap fetch at
chart time.** If the GeoJSON cache is missing at chart time,
`chart_priority_map` falls back to the state tile-grid cartogram (§6,
chart 01b) from `state_summary.csv` and labels it as such.

### 5.3 `src/app.py` — Streamlit dashboard

Reads ONLY `data/processed/*.csv` and `outputs/charts/*.png`; never calls
a live NOAA/CDC server. Sections, in order: (1) title + CONUS-only banner
+ attribution (§2.4) (+ synthetic banner if `data_source.json` says
`synthetic: true`); (2) KPI row (counties ranked, top-county HRI, CONUS
mean summer tmax recent, mean warming anomaly, counties in "Very high"
tier); (3) priority map (chart 01) + top-20 table (HRI + both components
+ summer mean max — never a single number alone); (4) exposure-vs-
vulnerability scatter (chart 02) + tier explainer (quintile cut points);
(5) trend chart (chart 04) + vulnerability-theme chart (chart 05);
(6) county explorer: state filter + HRI-tier filter, searchable county
table with all components; (7) methodology + limitations footer
(HRI formula + weights, normalisation min/max, hot-months proxy label
with the "NOT days ≥ 90 °F" wording, CONUS-only + dropped-count note,
GeoJSON source, two windows named). Must render without error on the
smoke gate (§7).

### 5.4 `src/__init__.py` — package marker

Empty (docstring only), as on Day 31. Makes `src.*` imports canonical for
mypy/pytest.

### 5.5 `tests/conftest.py` — sys.path bootstrap + fixtures

Adds the day folder to `sys.path` so `src.*` imports resolve when pytest
runs from the repo root too (Day 17 fix). Provides small seeded synthetic
fixtures (test-only, clearly labelled synthetic, never written to `data/`):
a ~40-row county frame spanning 5 counties with known summer means /
anomalies / hot-months / trends (including a missing-month county-year,
a county with zero hot months, and a quintile-boundary HRI case), plus a
tmp `data_source.json` fixture and a tiny 2-county GeoJSON fixture.
All fixtures typed.

### 5.6 `tests/test_pipeline.py` — parsing + index correctness

Tests: `parse_nclimdiv` on a hand-built fixed-width sample (element 27
kept, other elements dropped, −99.90 → NaN, FIPS zero-padded to 5
digits); `build_exposure` summer means / anomaly / hot-months count /
trend slope against hand-computed values on the fixture frame (incl. the
missing-month exclusion); `compute_exposure_score` min-max normalisation
(0 and 1 land on the sample min/max; equal-weight mean); `compute_hri`
0.5/0.5 weights and quintile tier assignment (boundary case lands in
the documented tier); `build_top20` ordering + 20-row cap; join drops
a non-CONUS fixture county and counts it; synthetic generator
determinism (seed 42 → identical frame twice) and ranges within the
brief's parameters (summer mean 75–105 °F, anomaly −1 to +4 °F,
hot-months 0–30, RPL_THEMES 0–1).

### 5.7 `tests/test_make_charts.py` — charts exist and are real images

Tests: `make_all_charts` on fixture processed CSVs (+ tiny GeoJSON
fixture) produces exactly the 5 files in §6, each a non-empty valid PNG
(header check + size > 10 KB); chart functions handle an empty/low-n
input without crashing; the priority map falls back to the tile-grid
cartogram when the GeoJSON file is absent (and labels it as such).

### 5.8 `tests/test_smoke.py` — README embeds, no secrets, provenance

Tests (mirror Day 31's smoke tests): README Visuals section embeds all 5
chart images (`outputs/charts/<name>`) AND `screenshots/dashboard.png`,
and those files exist; README + dashboard carry both attribution lines
(§2.4), the CONUS-only label, and the hot-months proxy wording ("NOT a
count of days ≥ 90 °F" or equivalent); `data/README.md` documents the
source, windows, join/dropped counts, and fetch record; no secrets
anywhere in the day folder (same secret patterns as Day 31: AWS keys,
`sk-`, `ghp_`, `github_pat_`, `api_key = "..."`, `password = "..."`,
private-key headers) — excluding `.venv`, `__pycache__`.

### 5.9 `tests/test_offline.py` — offline reproducibility (Day 26 lessons)

Tests: `--offline` rebuild from committed `data/processed/*.csv`
reproduces processed CSVs byte-identically or tolerance-identically
(tolerance documented in the test; HRI/tier columns tolerance-based);
offline run does **not** clobber `data_source.json` (hash before/after
identical); the version-stamp test stamps a **DIFFERENT version from
the file's own** on a tmp copy and asserts it lands.

### 5.10 `notebooks/analysis.ipynb` — narrative analysis

Runs top-to-bottom with `nbconvert --execute`, exit 0, 0 error cells.
Resolves the project root from the notebook file's own location
(`_find_root()` checking for `data/processed/county_risk.csv`); never
from `Path.cwd()` alone (Day 1 lesson e). Contents: load the master
table → recompute HRI from the components (independent check of the
pipeline) → top-20 + tier counts → exposure-vs-vulnerability quadrant
analysis → summer trend + anomaly (national series) → vulnerability
themes in the Very-high tier vs all counties → limitations +
attribution. Every finding quoted in `outputs/insights_summary.md` must
be traceable to a cell output.

### 5.11 `data/README.md` — provenance

Source, file URLs used, procdate vintage + fetch date, windows
(1995–2024 recent, 1961–1990 baseline), row counts (measured: nClimDiv
counties parsed, SVI counties fetched, joined counties, dropped
non-CONUS count + states), the GHCN/EPHT/Census non-use notes (one
paragraph each, with the probe evidence), the hot-months proxy label,
the GeoJSON source + fallback, the synthetic-fallback parameters, the
size rule (processed < 5 MB total; raw ~41 MB files + GeoJSON
git-ignored per §3.5), the offline-rebuild limit (§3.9), and both
attribution lines.

### 5.12 `data/data_source.json` — fetch record (written by the pipeline)

Fields: `source` ("NOAA nClimDiv + CDC/ATSDR SVI 2022"), `procdate`,
`tmax_url`, `tmpc_url`, `svi_url`, `geojson_url`, `access_date`,
`window_recent` ("1995–2024"), `window_baseline` ("1961–1990"),
`rows_parsed_tmax`, `counties_heat`, `rows_fetched_svi`,
`counties_joined`, `dropped_non_conus` (count + states list),
`unmatched_heat`, `unmatched_svi`, `normalisation_min_max` (per
exposure component), `hri_quintile_cut_points`, `hot_months_max_observed`,
`synthetic` (bool), `seed` (42 or null), `attribution` (both lines),
`fetch` (mode, requests, retries, duration). Row counts are MEASURED,
never the brief's estimates.

### 5.13 `outputs/insights_summary.md` — findings

3+ findings + 1 actionable recommendation, every number verified against
the committed CSVs (optimizer/publisher re-check; never recompute from
scratch). Structure: headline (highest-risk county + its HRI and what
drives it), finding 1 (priority ranking — top 5 + tier counts),
finding 2 (exposure-vs-vulnerability overlap — high-high quadrant size),
finding 3 (warming trend + anomaly, national and top-tier), finding 4
(vulnerability themes dominating the Very-high tier), recommendation (one
concrete planner action, e.g. which tier/counties to target first for
cooling interventions), limitations (proxy is monthly-mean, not days
≥ 90 °F; CONUS only; descriptive index, not a forecast; normalisation is
sample-dependent), methods note (HRI formula, weights, quintile tiers,
windows).

### 5.14 `README.md` — day README

Title, problem, audience, setup (`python -m venv .venv`, `pip install -r
requirements.txt`), how to run the pipeline (live / `--offline` /
`--synthetic`), how to run the dashboard (`streamlit run src/app.py`),
**Visuals section embedding all 5 chart images** (at build time — the
coder writes the embeds, the smoke test asserts them) + the dashboard
screenshot, sample outputs (top-20 table excerpt), both attribution
lines, the CONUS-only label, the hot-months proxy wording, limitations,
and the coverage figure (30 — §7).

### 5.15 `requirements.txt` — pinned dependencies

Pinned `==` versions, verified in the build venv by the coder (target pins
below, taken from Day 31's verified pins — the coder confirms each in the
Day 32 venv and records the verified set; no new runtime dependency without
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

No `geopandas`, no `scipy`, no `scikit-learn`, no `duckdb`. (Plotly is
pinned for stack consistency with Day 31; no chart imports it — the map
is matplotlib + GeoJSON, §3.4. No kaleido.) Dev tools (ruff, black,
mypy) are pinned once in the portfolio-root `requirements-dev.txt`,
shared by all days.

### 5.16 `pyproject.toml` — strict mypy + coverage threshold 30

Mirror Day 31's config verbatim: ruff line-length 88, target py312; black
line-length 88; pytest `testpaths = ["tests"]`; coverage `source = ["src"]`,
`show_missing = true`; mypy `python_version = "3.12"`,
`ignore_missing_imports = true`, `check_untyped_defs = true`,
`disallow_untyped_defs = true`, `warn_return_any = true`,
`warn_unused_ignores = true`, `show_error_codes = true`.
**Coverage threshold is 30** — stated identically (verbatim "30") in this
plan (§7/§8), the day README, and the test report. ONE measured figure,
pinned verbatim everywhere; CI enforces `--cov-fail-under=30`.

### 5.17 `.gitignore` — standard list (mirror Day 31, plus the nClimDiv cache)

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
# Raw nClimDiv files (~41 MB each) + GeoJSON (~3.2 MB) are a large local
# build cache — re-downloaded, never committed
data/raw/*
# ...except keep the directory itself tracked
!data/raw/.gitkeep
# Synthetic fallback output is never committed; committed data/processed/*.csv IS committed
data/raw/*_synthetic.csv
.coverage
.mypy_cache/
.ruff_cache/
```

Must NOT exclude `data/` (Day 1 lesson d). Diff `.gitignore` against this
list before sign-off. **Note for the publisher:** `data/raw/*` is a
deliberately broad git-ignore of large files; if it trips the
orchestrator validator's data-size rule, the fix is the Day 28/31
precedent — a **named Day 32-only exemption in
`agents/orchestrator.py`** — never weakening the scanner (§9).

### 5.18 `.pre-commit-config.yaml` — scaffold copy

Copied from the orchestrator scaffold (same content as the portfolio root):
ruff v0.17.4, black 26.10.1, local orchestrator-validate hook. Notebooks
excluded from the ruff hook (CI lints `src/` + `tests/` only).

## 6. Charts (exactly 5 — CI accepts 2+)

| # | File | Content |
|---|---|---|
| 1 | `outputs/charts/01_priority_map.png` | **County choropleth of HRI** (CONUS), matplotlib polygons from the Plotly county GeoJSON (§3.4), 5-tier colour scale (Very high → Very low), state outlines, colourbar with quintile cut points, top-5 counties annotated. Title + source line carry the windows and "CONUS only". |
| 1b | (fallback only) | If the GeoJSON cache is missing at chart time, chart 01 is instead a **state tile-grid cartogram** of mean HRI by state from `state_summary.csv`, labelled "Tile-grid cartogram — county geometry unavailable", using the layout below. The fallback is recorded in `data_source.json` (`geometry: "state-tiles"`). |
| 2 | `outputs/charts/02_exposure_vs_vulnerability.png` | Scatter: x = exposure score, y = RPL_THEMES, one dot per county, coloured by tier; high-high quadrant shaded; top-10 counties labelled; marginal note with the quadrant counts |
| 3 | `outputs/charts/03_top20_priority.png` | Horizontal bar, top-20 counties by HRI, each bar split (stacked) into the 0.5×exposure and 0.5×vulnerability contributions so the driver is visible; HRI value annotated |
| 4 | `outputs/charts/04_summer_trend.png` | CONUS mean Jun–Aug tmax by year, 1995–2024, with OLS trend line (°F/decade labelled) and the 1961–1990 baseline mean as a reference line; second panel or second line: Very-high-tier counties' mean vs Very-low-tier mean |
| 5 | `outputs/charts/05_vulnerability_themes.png` | Grouped bars: mean RPL_THEME1–4 for Very-high tier vs all counties (and Very-low tier if legible); plus a small panel of mean EP_* shares for the top-20 vs all counties |

All 5 are embedded in the day README Visuals section at build time (§5.14);
the smoke test asserts every embed (§5.8). Chart titles carry the windows;
axes are labelled with units (°F, °F/decade, index points, %).

**State tile-grid layout (fallback chart 01b only)** — grid positions
(row, col), top row first; `.` = empty cell:

```
row 0: AK  .   .   .   .   .   .   .   .   .   .   ME
row 1: .   .   .   .   .   WI  .   .   .   VT  NH
row 2: WA  ID  MT  ND  MN  IL  MI  NY  MA  .   .
row 3: OR  NV  WY  SD  IA  IN  OH  PA  NJ  CT  RI
row 4: CA  UT  CO  NE  MO  KY  WV  VA  MD  DE  .
row 5: .   AZ  NM  KS  AR  TN  NC  SC  .   DC  .
row 6: .   .   .   OK  LA  MS  AL  GA  .   .   .
row 7: HI  .   .   TX  .   .   .   FL  .   .   .
```

## 7. Quality gates (all must pass before the tester starts)

- **venv:** coder hands off with a working `.venv` with pinned deps
  installed (tester provisions nothing; a missing venv = "blocked: no venv").
- **Lint/format:** `black --check src tests` and `ruff check src tests`
  clean (line length 88).
- **Types:** `python -m mypy src tests` run from INSIDE the day folder,
  strict-by-default, every `src` function annotated, no errors.
- **Tests:** `pytest --cov=src --cov-fail-under=30` passes; **≥ 25 tests
  passing** (Day 31 achieved 29+); coverage **≥ 30** (ONE measured figure,
  pinned verbatim everywhere — §5.16). Record the exact coverage number in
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
  root too (§5.5).
- **Manual validation:** one metric (e.g. one county's summer mean tmax
  or its HRI recomputed from the components) recomputed by hand from
  `data/processed/county_risk.csv` and recorded in `test_report.md`
  with the exact numbers.
- **Frozen-tree check (publisher, immediately before pushing):** re-verify
  every file the READMEs reference exists on disk — charts, screenshots,
  CSVs — **INCLUDING `data/processed/`** (every file tests/pipeline/dashboard
  read: exposure, vulnerability, master risk table, annual series, top-20,
  state summary, centroids, charts, screenshot). The git-ignored raw
  nClimDiv files, tmpc companion, and GeoJSON cache are NOT part of the
  pushed tree and must NOT be listed as required push assets. A missing
  asset blocks the push.

## 8. Success criteria checklist (from the roadmap — all must pass)

- [ ] Problem statement + audience written (README)
- [ ] Data provenance documented (data/README.md)
- [ ] 2+ labelled charts produced (this day: exactly 5, §6)
- [ ] 3 findings + 1 actionable recommendation (outputs/insights_summary.md)
- [ ] README with setup instructions, sample outputs, limitations, CONUS-only label, and hot-months proxy wording (also on dashboard, notebook, insights)
- [ ] No credentials in the repo; no huge files committed (processed total < 5 MB; raw ~41 MB files + GeoJSON + synthetic git-ignored)
- [ ] One metric manually validated and recorded (test_report.md)
- [ ] Pipeline runs end-to-end from a clean checkout (`--offline` from committed processed CSVs)
- [ ] Notebook runs top-to-bottom without errors (nbconvert exit 0, 0 error cells)
- [ ] Heat risk priority map delivered (chart 01, county choropleth, matplotlib + GeoJSON; tile-grid fallback labelled if geometry missing)
- [ ] Composite Heat Risk Index delivered with transparent methodology (HRI formula, weights, normalisation min/max, quintile cut points — all recorded and shown)
- [ ] Exposure-vs-vulnerability analysis delivered (chart 02 + quadrant counts)
- [ ] Top-20 priority counties delivered (top20_priority.csv, chart 03, dashboard)
- [ ] Warming trend + anomaly delivered (chart 04, 1995–2024 vs 1961–1990 baseline)
- [ ] Vulnerability-theme breakdown delivered (chart 05, RPL_THEME1–4 + EP_* shares)
- [ ] Join coverage reported (matched / dropped non-CONUS count + states / unmatched both ways)
- [ ] Coverage ≥ 30 (ONE figure, pinned verbatim everywhere)
- [ ] Streamlit smoke passed on a fresh port 8502+ with real screenshot (screenshots/dashboard.png)
- [ ] Orchestrator validate 11/11 from inside the day folder
- [ ] Frozen-tree check passed immediately before push, including data/processed/ (raw cache excluded — git-ignored)

## 9. Risks & mitigations

| Risk | Mitigation |
|---|---|
| Live nClimDiv / SVI down / non-200 after 3 retries | Labelled-synthetic fallback (§3.8, seed 42, 100 counties) with mandatory banner; never silent |
| procdate moves monthly / hard-coded vintage goes stale | Coder reads `procdate.txt` at build time (§3.2); vintage recorded in `data_source.json`, never hard-coded |
| nClimDiv fixed-width parse error (element mix-up) | Validate element code 27 (tmax) / 02 (tmpc); drop other elements; −99.90 → NaN (§5.1) |
| SVI pagination missed (maxRecordCount 2000) | Two paged queries with `resultOffset` 0/2000; assert fetched rows ≈ 3,144 (§3.3) |
| Join drops AK/HI/territories silently | Report dropped count + states in `data_source.json` + README; CONUS-only label everywhere (§3.5) |
| Hot-months proxy mistaken for daily hot-day counts | "Monthly-mean proxy, NOT days ≥ 90 °F" wording on every surface (§2.2–2.3); GHCN stretch rejected (§11.1) |
| County GeoJSON fetch fails | 3 retries + cache; fallback to labelled state tile-grid cartogram (§6, chart 01b); no invented geometry |
| Committed data over 5 MB | Budget in §3.6 (~4 MB); `summer_tmax_annual.csv` rounds to 1 dp if over 2 MB; never split files |
| Git-ignored large raw files trip the validator's data-size rule | **Day 28/31 precedent:** publisher adds a named Day 32-only exemption in `agents/orchestrator.py` — do not weaken the scanner (§5.17) |
| SQLite byte-comparison flake (Day 26) | No SQLite this day (§11.7) — no trap to hit |
| CSV float-comparison flake (Day 26) | Tolerance-based comparison for processed CSVs (§3.9) |
| Version-stamp test clobbering the real record (Day 26) | Stamp a DIFFERENT version on a tmp copy; never rewrite `data/data_source.json` in place (§3.9) |
| Notebook cwd trap (Day 1 lesson e) | `_find_root()` from the notebook file's location (§5.10) |
| Screenshot/port collision (Day 1 lessons b–c) | Fresh port 8502+, kill server, verify port free (§7) |
| Temptation to add an ML forecast | Forbidden (§2.1): descriptive composite index only, no model, no forecast |

## 10. Build order

1. Coder: venv + pinned deps → `src/data_pipeline.py` (procdate read,
   both nClimDiv downloads, SVI paged fetch, GeoJSON fetch) → verify
   `data/raw/` cache + `data_source.json` + processed CSVs within budget
   (§3.6) → join + HRI + tiers + top-20 + state summary + centroids.
2. `src/make_charts.py` → 5 charts → README Visuals embeds.
3. `notebooks/analysis.ipynb` → `outputs/insights_summary.md` (numbers
   from the committed CSVs only).
4. `src/app.py` → smoke gate (fresh port 8502+, real screenshot).
5. `tests/` (conftest bootstrap first) → black/ruff → mypy from inside
   the day folder → pytest with coverage ≥ 30 (≥ 25 tests) → nbconvert →
   orchestrator validate 11/11 → handoff to tester.
6. Tester → optimizer → publisher (frozen-tree check incl.
   `data/processed/`; raw cache excluded — git-ignored; Day 32-only
   validator exemption if the raw git-ignore trips the data-size rule).

## 11. Plan vs brief — differences (plan wins)

1. **Hot-months proxy CHOSEN; GHCN-Daily stretch REJECTED.** The brief
   offered GHCN as an optional stretch for true days ≥ 90 °F. This plan
   rejects it: station-level aggregation, a materially heavier build, and
   the verified mirror ends at 2022 (§3.1). The monthly-mean proxy ships,
   labelled as a proxy on every surface.
2. **Weights CONFIRMED: HRI = 0.5 × Exposure + 0.5 × RPL_THEMES; exposure
   components equal-weighted (0.25 each).** The brief proposed the 0.5/0.5
   split and equal component weights "unless the planner says otherwise";
   this plan confirms both, and fixes min–max normalisation over the
   joined sample (§2.3).
3. **Priority tiers FIXED as HRI quintiles** (Very high / High / Moderate /
   Low / Very low) with cut points computed from the data and recorded —
   the brief proposed quintiles; the plan makes the cut points measured,
   never hard-coded (§2.3).
4. **Windows FIXED: recent 1995–2024, baseline 1961–1990.** The brief
   defined the metrics with these windows; the plan freezes them and
   records them in `data_source.json` (§3.2, §5.12).
5. **Map approach FIXED: county choropleth from the Plotly county GeoJSON
   drawn with matplotlib — no GeoPandas, no Plotly geo, no kaleido**
   (Day 17 precedent). The brief did not specify a mapping route; the
   task brief raised the shapefile-weight concern. The GeoJSON is a
   ~3.2 MB git-ignored build cache, fetched once; if it fails, chart 01
   degrades to the labelled state tile-grid cartogram in §6 — no invented
   county geometry. GeoPandas is pinned in some prior days (e.g. Day 14,
   1.2.0) but is deliberately NOT added here to keep dependencies small.
6. **Raw filenames FIXED** (except procdate, read live): the tmax/tmpc
   files are `climdiv-tmaxcy-v1.0.0-<procdate>` /
   `climdiv-tmpccy-v1.0.0-<procdate>`; the GeoJSON cache is
   `data/raw/geojson-counties-fips.json`. Raw files are git-ignored
   (`data/raw/*`); the brief's data-size rule assumed a small committed
   raw file, which does not fit ~41 MB downloads (§3.5).
7. **No SQL module.** Day 31 shipped `sql_queries.py` because its roadmap
   listed SQL as a core skill; Day 32's roadmap entry lists no SQL skill,
   so this plan omits it — no `pm25.sqlite` analogue, no DuckDB.
   The join/index logic is pandas-only and is covered by
   `tests/test_pipeline.py`.
8. **Chart count FIXED to exactly 5.** The brief/CI require 2+; this plan
   fixes the 5 named charts in §6 (priority map, exposure-vs-vulnerability
   scatter, top-20 bar, summer trend, vulnerability-theme breakdown).
9. **Processed file set FIXED (§3.6).** The brief named no processed
   filenames; this plan fixes seven (exposure, vulnerability, master risk
   table, county × year summer series, top-20, state summary, centroids)
   with a < ~4 MB total budget, and fixes the offline-rebuild contract
   (§3.9): rebuilds recompute the join/index from committed processed
   CSVs and read the baseline from `heat_exposure.csv`.
10. **Synthetic fallback geometry FIXED.** The brief gave the synthetic
    parameter ranges but no coordinates; this plan adds lat/lon (uniform
    over the CONUS bbox) and FIPS `99001`–`99100` so the map still renders
    in synthetic mode, with state `XX` (§3.8).
11. **Trend slope FIXED as OLS via numpy `polyfit`** (no scipy, no p-value
    — descriptive scope). The brief defined the trend as a linear slope;
    the plan fixes the estimator.
12. **No other differences.** Sources, endpoints, metric definitions
    (except the §2.3 additions above), fallback seed/parameters, and
    attribution are copied verbatim from the brief and are NOT changed by
    this plan.
