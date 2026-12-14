# Day 37 — Housing Affordability Dashboard: Build Plan

**Status:** Planner stage complete, 2026-12-14. This plan is the source of
truth; where it differs from `research_brief.md`, the plan wins and the
difference is noted in §11. No endpoint was re-searched or re-probed —
all URLs, sizes, row counts and anchors below are copied verbatim from
the brief (verified once, 2026-12-14).

**Roadmap entry (verbatim):** "DAY 37 | Housing Affordability Dashboard —
Problem / analysis: Compare house prices, rents, income, and affordability
ratios by region and over time. GitHub deliverable: Affordability map and
comparison report."

**Sector / phase label (FIXED):** the root README planned row is
"37–60 | See the roadmap catalog | — | Planned" (no per-day sector yet),
and its Roadmap phases table puts Days 31–45 in
"Phase 3 | Domain analytics + risk | Climate · Hospitality · Housing ·
Energy · Cybersecurity". The label to publish is therefore sector
**Housing**, phase **Phase 3 — Domain analytics + risk (Days 31–45)**.
The brief's phrase "Real Estate phase starts" is roadmap-catalog wording,
not the root README label; do not publish "Real Estate" as the sector.

## 1. Problem

**Business question:** Across U.S. states (and, for rent, large metros),
how do typical home values, typical rents, and median household income
compare, how have they moved over time, and where is housing most/least
affordable on simple, transparent ratios (price-to-income,
rent-to-income, price-to-rent)?

**Questions the deliverable must answer (descriptive only):**

- Q1. In the latest ACS year (2025), which states have the highest and
  lowest price-to-income and median-rent-to-median-income ratios, and
  how wide is the spread across the 51 states (50 + DC)?
- Q2. From 2021 to 2025, did state ratios rise or fall — i.e. did typical
  home values and gross rents outpace median household income, state by
  state and for the median state?
- Q3. Over the long ZHVI history (2000–2026), how have typical home
  values grown by state, and does the FHFA repeat-sales index agree on
  state price *growth* over matched windows (2021→2025, 2015→2025)?
- Q4. In the 25 largest metros, how has price-to-rent (ZHVI ÷ 12×ZORI)
  moved 2015–2026, and which metros sit highest/lowest at the latest
  month?

### 1.1 What is NOT built (scope guardrails)

- No causal claims (zoning, rates, supply — not in this data), no
  forecast, no buy/rent advice, no individual affordability determination.
- No mortgage-affordability model: no interest rate, down payment,
  taxes, insurance, HOA, PMI or credit terms anywhere. Ratios are
  screening ratios, never "the cost of buying" (brief §1, §4.6).
- No county/ZIP geography, no subgroup (race/age/renter-only) splits,
  no CPI deflation (no verified deflator — brief §4.5), no FRED, no
  CPS H-8 (§11 decisions 4 and 6).
- State ratios and metro price-to-rent are different geographies with
  different rent concepts; they are charted and ranked separately,
  never blended into one ranking.

## 2. Audience / decision-maker

A housing-market analyst, journalist, or policy staffer who needs a
defensible state-by-state affordability comparison and a metro
own-vs-rent price signal, with every ratio's definition and limits
visible before the first chart. Secondary: a portfolio reviewer checking
that public-data provenance, geography honesty and caveat discipline
hold end to end. The one actionable output is an analytical next step
(e.g. which states/metros warrant deeper local study), never advice to
buy, rent, or invest.

## 3. Definitions (FIXED — coder implements exactly these)

Geographies: **51 states** (50 + DC) for all state work; Puerto Rico is
dropped from ACS to match ZHVI's 51, stated wherever ACS is described.
**Metros:** U.S. aggregate + top 25 by ZHVI `SizeRank` (§11 decision 2).

Annual aggregation (FIXED, §11 decision 1): annual ZHVI = **mean of the
12 monthly ZHVI values in that calendar year**, complete years only.
2026 (Jan–Oct at probe vintage) is a partial year: it appears in monthly
trend views and as a labelled partial-year row in the trend CSV, never
in the annual ratio panel. December ZHVI is carried as a sensitivity
column (`zhvi_dec_usd`) in the panel; no headline ratio uses it.

1. **Price-to-income (state, annual, 2021–2025)**
   `price_to_income = zhvi_annual_mean_usd / acs_median_hh_income_usd`.
   Unit: "years of median household income". Typical home value (all
   homes, ZHVI 35th–65th percentile, smoothed SA, model-estimated incl.
   unsold — not a median sale price) over all-household median income
   (ACS B19013, past 12 months, inflation-adjusted to survey year).
2. **Median-rent-to-median-income ratio (state, annual, 2021–2025)**
   `rent_to_income = 12 * acs_median_gross_rent_usd / acs_median_hh_income_usd`
   (published as %). ACS B25064 gross rent = contract rent + utilities
   paid by renter, renter-occupied units paying cash rent (sitting
   tenants incl. long leases). Denominator is **all** households, not
   renter households: this is a burden *proxy*, systematically below
   true renter burden. The 30% "cost-burdened" threshold applies to
   individual households and must **not** be applied to this ratio;
   never label it "% of renters cost-burdened".
3. **Price-to-rent (state, annual)** `= zhvi_annual_mean_usd /
   (12 * acs_median_gross_rent_usd)`. **Price-to-rent (metro, monthly,
   2015-01…2026-10)** `= zhvi_metro_usd / (12 * zori_metro_usd)`, ZORI =
   smoothed typical observed market-rate rent (asking/new-lease
   concept). The two series use different rent concepts and geographies:
   chart separately, never splice, never average ZORI with ACS rent.
   High price-to-rent is a relative own-vs-rent price signal only —
   never "overvalued" without rates/taxes/expected growth.
4. **Growth:** ZHVI % change from monthly values (1-yr, 5-yr, since
   2000-03 / 2015-01) and from annual means (2021→2025); ACS income and
   gross-rent % change 2021→2025 (nominal, separate surveys — real
   change + sampling error); FHFA HPI % change on annual-mean index
   2021→2025 and 2015→2025 (§11 decision 3). ZHVI-vs-FHFA divergence is
   expected (typical value of all homes vs repeat-sales GSE index) and
   is reported, not averaged away. FHFA is an index (base = 100): it
   yields growth only, never a price level or ratio.
5. **Nominal vs real:** headline ratios are same-year nominal ÷ nominal
   (inflation cancels within a year). Multi-year level comparisons are
   nominal and must say so. No deflation anywhere.
6. **Uncertainty:** ACS margins of error (B19013_M001, B25064_M001) are
   carried into processed data and shown in tables. No ratio confidence
   interval is computed (income/rent covariance is unpublished); small
   rank differences — esp. small states and DC — may be noise, so
   ranking language is "among the highest/lowest, at [value]", never
   false-precision league tables.
7. **Median-of-states aggregates:** any "national" trend line built from
   state data is the median across the 51 states for that year/month
   and is labelled "median state (not population-weighted, not a U.S.
   estimate)". The genuine U.S. aggregates are only the ZHVI/ZORI metro
   file U.S. rows, labelled as such.
8. **Vintage/revision:** Zillow files are the current monthly vintage
   (through 2026-10 at probe; history revises, re-based on the neural
   Zestimate from Jan 2023). ACS 1-year is final per vintage. FHFA
   revises recent quarters. `data_source.json` records download date,
   SHA-256, byte size and row count per source file; a changed hash on
   re-fetch is flagged, never silently accepted.

## 4. Data plan

Sources verbatim from brief §2 (no re-verification, no new sources):

| Source | Exact URL / pattern | Probe evidence | Role |
|---|---|---|---|
| Zillow ZHVI state | `https://files.zillowstatic.com/research/public_csvs/zhvi/State_zhvi_uc_sfrcondo_tier_0.33_0.67_sm_sa_month.csv` | 200, 303,775 B, 51 rows, 2000-03…2026-10 (320 mo) | State home values |
| Zillow ZORI metro | `https://files.zillowstatic.com/research/public_csvs/zori/Metro_zori_uc_sfrcondomfr_sm_month.csv` | 200, 1,091,287 B, 754 rows, 2015-01…2026-10 (142 mo) | Metro market rent |
| Zillow ZHVI metro | `https://files.zillowstatic.com/research/public_csvs/zhvi/Metro_zhvi_uc_sfrcondo_tier_0.33_0.67_sm_sa_month.csv` | 200, 4,474,324 B, 895 rows, 2000-03…2026-10 | Metro home values |
| Census ACS 1-yr SF B19013 + B25064, 2021–2025 | `https://www2.census.gov/programs-surveys/acs/summary_file/{year}/table-based-SF/data/1YRData/acsdt1y{year}-b19013.dat` (+ `-b25064.dat`) | 200 no-key ×10 files, ~190–226 KB each, pipe-delimited, 52 state rows incl. PR | State income + gross rent + MOEs |
| FHFA HPI master | `https://www.fhfa.gov/hpi/download/monthly/hpi_master.csv` | 200, 17,265,646 B, long format; state quarterly only, no monthly state | Price-growth cross-check |

There is **no state-level ZORI** (404, verified) — state rent is ACS
gross rent, metro rent is ZORI; this split is a design fact stated in
README, dashboard and `data/README.md`. Census API and FRED API are
key-gated and FRED `fredgraph` timed out (brief §3): none is used.

**Anchors (assert on live fetch, fail loudly, report drift — brief §8):**
ZHVI state 51 rows, months 2000-03-31…2026-10-31, CA 2026-10 ≈ $760,612,
WV ≈ $175,778; ZORI metro 754 rows 2015-01…2026-10, U.S. 2026-10 =
$1,913/mo; ZHVI metro 895 rows, U.S. 2026-10 = $364,288; ACS 52
state-prefix rows (`0400000US` + FIPS) per file, 51 after PR drop, 2024
AL income $66,659 (±780), gross rent $1,077 (±16); FHFA state
purchase-only quarterly 7,293 rows, all-transactions state 10,557 rows,
51 state `place_id`s. Identities: state panel 51 × 5 = 255 rows; tile
map exactly 51 tiles; both rent ratios carry the ×12.

**Pipeline (`src/data_pipeline.py`):**

- *Live mode* (default): `requests` GET each URL above (browser UA, no
  key/cookie), retry with backoff, stop after 3 attempts per file
  (brief §7). Downloads land in `data/raw/` under the exact full-file
  names in §5's `.gitignore` list. Assert anchors; record SHA-256 /
  bytes / rows / download date into `data/data_source.json`
  (`synthetic: false`). Then build the four committed raw/slim extracts
  and all processed CSVs (§5) deterministically: sorted rows, money
  rounded to 2 dp, ratios/indexes to 6 dp, fixed float formatting.
- *Offline mode* (`--offline`): reads **only** the four committed
  raw/slim extracts, rebuilds every processed CSV **byte-identical** to
  the live run, and **does not touch `data/data_source.json`** (no
  timestamp/hash rewrite — tested). No network call in offline mode.
- *Partial failure:* if FHFA alone is unavailable live and no cache
  exists, drop the cross-check panel and state it; never synthesise the
  whole day. Synthetic fallback (seed 42, `synthetic: true`, git-ignored
  `*_synthetic*`, refuses to clobber live outputs, never presented as
  findings) exists only per brief §7 and is not expected to run.
- *Cleanup gate:* the 13 large download files (2 metro CSVs, FHFA
  master, 10 ACS `.dat`) are git-ignored by exact path **and deleted
  from disk before `orchestrator validate` / staging** — see §7 for why
  git-ignoring alone is not enough. A live re-run recreates them; the
  deletion step is part of every validate/stage checklist, and
  `data/README.md` documents the re-download route.

Attribution (in README, `data/README.md`, dashboard): "Source: Zillow
Research (ZHVI/ZORI)" with no implied endorsement (Zillow ToU, not CC);
U.S. Census Bureau ACS 1-year, vintage per year, public domain; "Source:
FHFA House Price Index®; not endorsed/certified by FHFA".

## 5. File tree (exact — build only this)

54 planned files (excluding `.venv/`, caches, and the 13 git-ignored
download files, which must not be present at validate/stage time):

```
day-37-housing-affordability-dashboard/
  research_brief.md  plan.md  README.md  test_report.md
  publisher_handoff.md
  checkpoint-stage1-researcher.md … checkpoint-stage6-publisher.md
  pyproject.toml  requirements.txt  .gitignore  .pre-commit-config.yaml
  LICENSE
  data/README.md  data/data_source.json
  data/raw/zhvi_state_monthly.csv          (committed, 303,775 B at probe)
  data/raw/acs_state_income_rent_2021_2025.csv   (committed slim)
  data/raw/metro_zhvi_zori_slim.csv        (committed slim, U.S. + top 25)
  data/raw/fhfa_state_hpi_slim.csv         (committed slim, 2000Q1+)
  data/processed/state_affordability_annual.csv   (51 × 5 = 255 rows)
  data/processed/state_zhvi_trend_annual.csv       (51 × 2000–2026)
  data/processed/national_trend_indexed.csv        (median-state + U.S.)
  data/processed/metro_price_to_rent_monthly.csv  (26 × 142 months)
  data/processed/metro_price_to_rent_latest.csv   (26 rows, ranked)
  data/processed/fhfa_growth_crosscheck.csv        (51 rows)
  data/processed/join_audit.csv
  docs/affordability_definitions.md
  notebooks/analysis.ipynb
  outputs/charts/01_tile_grid_affordability_map.png
                 02_price_vs_rent_to_income_scatter.png
                 03_indexed_trends_fhfa_crosscheck.png
                 04_metro_price_to_rent.png
                 05_state_ranking_2021_vs_2025.png
  outputs/insights_summary.md
  screenshots/dashboard.png
  src/__init__.py src/data_pipeline.py src/affordability_metrics.py
  src/tile_map.py src/sql_queries.py src/make_charts.py src/app.py
  src/requirements.txt
  tests/conftest.py tests/test_pipeline.py
  tests/test_affordability_metrics.py tests/test_tile_map.py
  tests/test_sql.py tests/test_make_charts.py tests/test_offline.py
  tests/test_smoke.py
```

**Processed CSV schemas (FIXED columns):**

- `state_affordability_annual.csv`: `state, state_abbr, year,
  zhvi_annual_mean_usd, zhvi_dec_usd, acs_median_hh_income_usd,
  acs_income_moe_usd, acs_median_gross_rent_usd, acs_gross_rent_moe_usd,
  price_to_income, rent_to_income_pct, price_to_rent_state`.
- `state_zhvi_trend_annual.csv`: `state, state_abbr, year,
  zhvi_annual_mean_usd, months_in_year, is_partial_year,
  zhvi_index_2000, zhvi_index_2015` (indexes on annual means; 2026 row
  `months_in_year` = months available, `is_partial_year = true`,
  excluded from ratio panel and from index bases).
- `national_trend_indexed.csv`: `year, median_state_zhvi_usd,
  median_state_income_usd, median_state_gross_rent_usd,
  zhvi_index_2021, income_index_2021, rent_index_2021` (2021–2025,
  median-of-51-states, labelled per §3.7) plus U.S. ZHVI/ZORI annual
  means 2015–2025 in clearly named `us_zhvi_*` / `us_zori_*` columns —
  never mixed into the median-state columns.
- `metro_price_to_rent_monthly.csv`: `region_id, metro, size_rank,
  month, zhvi_usd, zori_usd, price_to_rent` (U.S. row `size_rank` blank/
  0 with `metro = "United States"`, labelled aggregate).
- `metro_price_to_rent_latest.csv`: `rank, region_id, metro, size_rank,
  latest_month, zhvi_usd, zori_usd, price_to_rent,
  price_to_rent_2015_01, change_since_2015_pct` (25 metros ranked;
  U.S. row included unranked, flagged).
- `fhfa_growth_crosscheck.csv`: `state, state_abbr, flavour,
  index_basis (SA/NSA as used), fhfa_growth_2021_2025_pct,
  fhfa_growth_2015_2025_pct, zhvi_growth_2021_2025_pct,
  zhvi_growth_2015_2025_pct, gap_2021_2025_pp` — one row per state for
  the primary flavour; all-transactions sensitivity as a second block
  with `flavour` distinguishing (102 rows total), never averaged.
- `join_audit.csv`: one row per join/filter step with `step, rows_in,
  rows_out, rows_dropped, note` (ACS PR drop, metro RegionID join
  unmatched count, top-25 selection, any missing month/state).

**Per-file responsibilities:** `affordability_metrics.py` — annual-mean
aggregation, the three ratios, growth/index math, median-of-states;
pure functions, one shared implementation for pipeline/app/charts/tests.
`tile_map.py` — fixed 51-tile grid coordinates (state abbreviation →
(row, col), original layout in code, no external GeoJSON) + matplotlib
tile-grid drawing used by both chart 01 and the app. `data_pipeline.py`
— fetch + anchor asserts + slim extracts + processed CSVs + audit +
`data_source.json`. `sql_queries.py` — Q1–Q6 (§5.1), stdlib `sqlite3`
in-memory over processed CSVs. `make_charts.py` — 5 PNGs from processed
CSVs, offline. `app.py` — Streamlit dashboard (§6). `src/requirements.txt`
— same pins as root, header says Day 37. Notebook: narrative walkthrough
reading processed CSVs, 0 errors under nbconvert, root resolved from the
notebook file's own location (`_find_root()`), never `Path.cwd()` alone.
`docs/affordability_definitions.md` — §3 definitions in full + caveats
(§8.1). `data/README.md` — provenance, URLs, vintages, row counts,
licences/attribution, hand-validation record, re-download + deletion
instructions. `README.md` — problem/questions first, caveats above the
first chart, headline findings, how to run. `outputs/insights_summary.md`
— 3 findings + 1 recommendation, every number traced to a committed CSV.

**`.gitignore` (exact):** Day 36 list in substance (caches, `.venv/`,
`venv/`, `.env`, `*.key`, `*.log`, `.streamlit/secrets.toml`,
`.ipynb_checkpoints/`, `.coverage`, `.mypy_cache/`, `.ruff_cache/`,
`data/raw/*_synthetic.json`) **plus these 13 exact download paths**, with
a comment that slim extracts ARE committed and downloads are deleted
before validate:

```
data/raw/zhvi_metro_full.csv
data/raw/zori_metro_full.csv
data/raw/fhfa_hpi_master.csv
data/raw/acsdt1y2021-b19013.dat
data/raw/acsdt1y2021-b25064.dat
data/raw/acsdt1y2022-b19013.dat
data/raw/acsdt1y2022-b25064.dat
data/raw/acsdt1y2023-b19013.dat
data/raw/acsdt1y2023-b25064.dat
data/raw/acsdt1y2024-b19013.dat
data/raw/acsdt1y2024-b25064.dat
data/raw/acsdt1y2025-b19013.dat
data/raw/acsdt1y2025-b25064.dat
```

It must NOT exclude `data/` generally (AGENTS.md lesson (d)); no broad
pattern (`data/raw/*`, `data/raw/*.csv`, …) — exact paths only.

### 5.1 SQL Q1–Q6 included; Power BI omitted (FIXED)

SQL is included following the Day 36 pattern: the 255-row state panel
and metro monthly table are naturally relational, and SQL-with-pandas-
parity is a portfolio-standard skill demonstration at low cost.
Stdlib `sqlite3`, in-memory, loaded from the processed CSVs; each query
has a pandas twin via `affordability_metrics.py`, cross-checked in
`tests/test_sql.py` (counts exact, ratios tolerance 1e-6).

| ID | Query |
|---|---|
| Q1 | Latest-year (2025) state ranking by price-to-income with rent-to-income and price-to-rent alongside (`RANK() OVER`) |
| Q2 | 2021 vs 2025 ratio change per state (self-join on state, pp and % change) |
| Q3 | States above the 2025 median on both price-to-income and rent-to-income (quadrant count + list) |
| Q4 | Metro price-to-rent latest month ranking + change since 2015-01 (`LAG`/first-value window) |
| Q5 | Median-state ratio by year 2021–2025 (ordered-offset median in SQL, parity-checked) |
| Q6 | FHFA vs ZHVI growth gap 2021→2025, largest positive/negative gaps (primary flavour only) |

Power BI pack is **omitted**: the roadmap deliverable is an affordability
map + comparison report (dashboard + charts + CSVs deliver it); the
headline measures are ratios of medians/typical values — non-additive,
so a fact-table/DAX pack would either duplicate the processed CSVs or
invite slicer-wrong ratios. That is clutter with a correctness risk,
unlike Day 36 where additive room-night sums made the fact sound. No
`.pbix`, no DAX doc, no `powerbi_*.csv` is built or claimed.

## 6. Charts (5) and dashboard (FIXED)

All PNGs: title, axis units, source note ("Source: Zillow Research
(ZHVI/ZORI); U.S. Census Bureau ACS 1-year; FHFA" as applicable),
caveat caption where a ratio appears, legible at README width.

1. `01_tile_grid_affordability_map.png` — **the affordability map
   deliverable**: two tile-grid panels (51 tiles each, abbreviation +
   value labelled), 2025 price-to-income (years of median HH income)
   and 2025 median-rent-to-median-income (%); sequential colour scale
   with colourbar; caption: screening ratios, not mortgage
   affordability; state = mix of metros/rural areas.
2. `02_price_vs_rent_to_income_scatter.png` — 2025 state scatter,
   x = rent-to-income %, y = price-to-income, median lines, extremes
   labelled by abbreviation, DC flagged as city-state outlier if it is
   one (coder labels what the data shows); no 30% threshold line
   (§3.2 — drawing one would invite the forbidden reading).
3. `03_indexed_trends_fhfa_crosscheck.png` — top panel: indexed
   2021 = 100 median-state ZHVI vs ACS income vs ACS gross rent
   (2021–2025, nominal, median-of-states labelled); bottom panel:
   state FHFA vs ZHVI growth 2021→2025 scatter with 45° line, primary
   flavour + SA/NSA named, extremes labelled.
4. `04_metro_price_to_rent.png` — top panel: monthly price-to-rent
   2015–2026 lines for U.S. + a labelled subset (highest, lowest,
   median metro at latest month; remaining top-25 in light grey);
   bottom panel: latest-month ranking bars for the 25 metros with U.S.
   marker line. Caption: market-rent (ZORI) concept, metro geography —
   not comparable to state ACS price-to-rent.
5. `05_state_ranking_2021_vs_2025.png` — dumbbell/slope ranking of all
   51 states by 2025 price-to-income with 2021 marker, change visible;
   MOE note in caption (small gaps may be sampling noise).

**Dashboard (`src/app.py`, Streamlit):** caveat banner above the first
chart on every tab (screening ratios; not mortgage affordability; state
vs metro geographies; nominal). Tabs — (1) Overview: KPI tiles (median-
state 2025 price-to-income / rent-to-income, highest/lowest state with
values, latest U.S. metro price-to-rent) + tile-grid map (matplotlib,
via `tile_map.py`); (2) States: year selector 2021–2025, sortable table
with MOEs, scatter (plotly), ranking dumbbell; (3) Trends: indexed
trends, ZHVI annual-mean state selector 2000–2026 (partial 2026
flagged), FHFA cross-check table/scatter; (4) Metros: price-to-rent
lines (plotly), latest ranking table, metro selector; (5) Methods &
caveats: §3 definitions + §8.1 caveats in full + attribution. No plotly
choropleth (§11 decision 5); plotly is used only for scatter/line
interactivity, which needs no network at render time.

**Screenshot gate:** tester captures a real full-page screenshot of the
running app to `screenshots/dashboard.png` (fresh port ≥ 8502, HTTP 200
on `/` and `/_stcore/health`, clean log, server killed, port verified
free — AGENTS.md workflow refinement); optimizer/publisher re-verify the
file exists; a composite, if ever used, must be explicitly flagged.

**Headline-findings placeholders (coder fills from committed CSVs; no
number is invented in this plan, and the bracketed tokens must never
reach README/insights verbatim):**

- "In 2025 the median state price-to-income was [fill: value] years of
  median household income; highest [fill: state, value], lowest
  [fill: state, value] (51 states incl. DC)."
- "Median-state rent-to-income (median gross rent × 12 ÷ median HH
  income, all-household denominator — a proxy, not renter burden) was
  [fill: %] in 2025 vs [fill: %] in 2021."
- "2021→2025, annual-mean ZHVI grew [fill: %] for the median state vs
  ACS income [fill: %] and gross rent [fill: %] (nominal); price-to-
  income rose in [fill: n] of 51 states."
- "FHFA purchase-only growth 2021→2025 vs ZHVI growth: median gap
  [fill: pp], largest gaps [fill: states] — divergence expected,
  methods differ."
- "Metro price-to-rent (ZHVI ÷ 12×ZORI), latest month [fill: YYYY-MM]:
  U.S. [fill: value]; highest top-25 metro [fill: metro, value],
  lowest [fill: metro, value]; vs 2015-01 [fill: direction/magnitude]."

## 7. Quality gates

- **Pinned venv** (Python 3.12.3 precedent), Day 36 pins reused verbatim
  — no new dependency (no openpyxl, no sklearn/scipy): pandas==3.1.1,
  numpy==2.5.5, matplotlib==3.11.2, plotly==7.1.0, streamlit==1.67.0,
  requests==2.34.2, pytest==9.2.0, pytest-cov==7.1.0, jupyter==1.1.1,
  nbformat==5.11.1. Coder verifies installed versions in the venv and
  pins those, reporting any drift. Root `requirements.txt` and
  `src/requirements.txt` identical pins, both headers say Day 37.
  Dev tools (ruff 0.17.4, black 26.10.1, mypy) pinned once in
  portfolio-root `requirements-dev.txt`. `pyproject.toml` mirrors
  Day 36 (ruff/black line-length 88, pytest testpaths, coverage source
  `src`, mypy strict-by-default `disallow_untyped_defs = true`).
  `.pre-commit-config.yaml` and `LICENSE` copied from Day 36 (MIT,
  Copyright (c) 2026 Victor).
- **Lint/type:** `black --check` + `ruff check` clean; `mypy src tests`
  run **from inside the day folder** clean (AGENTS.md tooling note).
- **Tests/coverage:** pytest green; gate `pytest tests/ -q --cov=src
  --cov-report=term-missing --cov-fail-under=30` (30 = current CI floor,
  Day 36 plan §7 precedent; floor not raised for one day, but coverage
  materially below the Day 34–36 range — 79.67% / 72.87% / 80.47% —
  must be explained in `test_report.md`, `app.py` smoke-tested-not-
  pytest-covered being the expected largest uncovered share). Coverage
  is recorded as **ONE final figure** everywhere it is quoted. No fixed
  pytest count target; every §8 item that can be a test is a test,
  including: ratio identities (×12, panel = 255, 51 tiles, no duplicate
  tile coordinates), annual-mean vs December column, PR drop, metro
  join unmatched reporting, offline byte-identical + `data_source.json`
  untouched, synthetic refusal to clobber, SQL parity, chart files
  exist/non-trivial, smoke import.
- **Notebook:** `nbconvert --execute` 0 errors.
- **Streamlit smoke:** fresh port ≥ 8502, HTTP 200 on `/` and
  `/_stcore/health`, real screenshot, server killed, port verified free.
- **Hand validation:** tester recomputes one state's 2025
  price-to-income (and rent-to-income) independently from the committed
  raw extracts, records inputs/result/diff in `data/README.md`.
- **Orchestrator validate 11/11, designed to need no exemption.**
  Verified in `agents/orchestrator.py` `validate()`: the data-size check
  walks `data/` with `rglob` **without honouring `.gitignore`**, and
  `data_size_exempt` is hard-coded per day (Days 4, 6, 28, 31, 32 only —
  no Day 37 entry, and none may be requested). Therefore git-ignoring
  the 13 downloads is necessary but **not sufficient**: they must be
  **deleted from disk before validate** (Day 36 `hotels.csv` precedent),
  leaving committed `data/` with every file < 1,000,000 B and total
  ≤ 5,000,000 B. Design margins: largest committed file is ZHVI state
  (303,775 B) or the FHFA slim (51 states × ~107 quarters × 2 flavours,
  minimal columns, index 3 dp — coder asserts < 1 MB, trimming columns
  before years if needed); estimated committed `data/` total ≈ 1.5–2 MB.
  The other 10 checks are designed in: README > 500 B with no
  placeholder token, `data/README.md` > 200 B, ≥ 2 chart PNGs (5
  planned), insights filled with no placeholder token, ≥ 1 test file
  (7 planned), all requirements lines `==`-pinned, `.gitignore` free of
  broad `data/` excludes, no secret-shaped strings, screenshot exists,
  pytest passes in the day venv.
- **Publisher frozen-tree check** immediately before pushing (every file
  README/`data/README.md`/insights reference exists on disk; the 13
  downloads absent) + live GitHub page render check.

## 8. Success checklist

- [ ] 1. Anchors asserted (§4); committed `data/` every file < 1 MB,
      total < 5 MB; 13 download files git-ignored by exact path **and
      deleted before validate**; `data_source.json` records URLs, dates,
      SHA-256, bytes, rows, `synthetic: false`.
- [ ] 2. State panel exactly 255 rows (51 × 2021–2025), PR dropped and
      audited, annual-mean ZHVI headline with December sensitivity
      column, ACS MOEs carried, partial 2026 excluded from panel.
- [ ] 3. Three ratios implemented exactly as §3 (×12 identities tested);
      rent-to-income labelled median-rent-to-median-income proxy
      everywhere, no 30% threshold applied or drawn; state vs metro
      price-to-rent never spliced or jointly ranked.
- [ ] 4. Tile-grid map: exactly 51 tiles, no duplicate coordinates,
      both 2025 ratio panels labelled with values; scatter, indexed
      trends, metro and ranking charts per §6, all with units + source
      notes.
- [ ] 5. Metro set = U.S. + top 25 by ZHVI `SizeRank` present in both
      files, joined on `RegionID`, unmatched count in `join_audit.csv`,
      no fuzzy name matching; monthly price-to-rent 2015-01…latest.
- [ ] 6. FHFA cross-check: purchase-only primary + all-transactions
      sensitivity, SA/NSA basis named and never mixed within a series,
      annual-mean growth 2021→2025 and 2015→2025 vs ZHVI, gaps reported
      not averaged; FHFA never used for levels/ratios.
- [ ] 7. SQL Q1–Q6 parity with pandas (counts exact, ratios tol 1e-6);
      no Power BI artefacts built or claimed.
- [ ] 8. Dashboard tabs + filters + caveat banner per §6; real
      screenshot via smoke gate (port ≥ 8502, HTTP 200 + health, killed,
      port free); notebook nbconvert 0 errors.
- [ ] 9. black/ruff/mypy clean (mypy from day folder); pytest green,
      coverage ≥ 30 gate, one coverage figure quoted consistently;
      offline rebuild byte-identical with `data_source.json` untouched;
      synthetic fallback refuses to clobber live outputs (tested).
- [ ] 10. Caveats (§8.1) present in substance in README (above first
      chart), dashboard banner + methods tab, insights summary and
      `docs/affordability_definitions.md`; Zillow/Census/FHFA
      attribution present; every published number traces to a committed
      CSV; one metric hand-validated and recorded.
- [ ] 11. Orchestrator `validate` 11/11 with no exemption; publisher
      frozen-tree check passes; root README sector label "Housing" /
      Phase 3 wording per §9; live GitHub page renders (publisher).

### 8.1 Caveats wording requirements (must appear, in substance)

1. Screening ratios only — not mortgage affordability (no rate, term,
   down payment, tax, insurance, HOA/PMI, debts, credit modelled);
   never "the cost of buying"; no buy/rent advice.
2. ZHVI is a smoothed, seasonally adjusted typical home value (35th–
   65th percentile, all homes incl. unsold, model-estimated) — not a
   median sale price; history re-based Jan 2023 and revises monthly.
3. Rent concepts differ: ACS median gross rent (sitting tenants,
   incl. utilities) at state level vs ZORI typical market/asking rent
   at metro level; no state ZORI exists; never averaged or spliced.
4. Rent-to-income denominator is all households, not renters — a proxy
   below true renter burden; the 30% cost-burden threshold does not
   apply to this ratio and no "% cost-burdened" is claimed.
5. Geography: state ratios mix metros and rural areas within a state;
   DC is a city-state; metro price-to-rent is a different geography —
   rankings are within-geography only.
6. ACS 2021–2025 are five separate 1-year surveys; changes mix real
   change with sampling error; MOEs shown; small rank gaps may be
   noise. Puerto Rico excluded to match ZHVI's 51 states.
7. Nominal throughout: same-year ratios are inflation-free by
   construction, multi-year level/growth comparisons are nominal and
   labelled so; no CPI adjustment.
8. FHFA HPI is a repeat-sales index (growth only, arbitrary base);
   purchase-only (GSE sales) vs all-transactions (+ appraisals/refis)
   named; divergence from ZHVI growth is expected and reported.
9. Medians/typical values hide distribution — nothing here describes
   any individual household or subgroup; descriptive comparison only,
   no causal claim (zoning/rates/supply not in data), no forecast.
10. Vintage: Zillow through [fill: latest month], ACS 1-year 2021–2025,
    FHFA through [fill: latest quarter]; all revise per §3.8.

## 9. Root docs + staging (publisher, staging only — parent pushes)

Root README: Day 37 row Done with date, sector **Housing**, planned
range updated to 38–60, headline paragraph built from the §6 filled
placeholders; CHANGELOG `## <date> — Day 37` above Day 36, preserve all.
Build from the latest local staged copies after verifying currency
against the remote head. Stage the push folder per task spec; day-log
append: BUILT, VERIFIED, STAGED FOR PUSH (not live) until the parent
confirms the push. Only the publisher role touches GitHub staging; no
role pushes directly.

## 10. Risks

Zillow monthly revision drifting anchors (report, never force; hashes in
`data_source.json`); FHFA slim approaching 1 MB (minimal columns, 3 dp,
assert size, trim columns before years); metro `RegionID` join losses
beyond the 739-name overlap (audit + report, top-25 must be present in
both files or the next `SizeRank` is taken and the substitution
recorded); ACS `.dat` layout drift (anchor asserts on `GEO_ID` prefix
and AL 2024 values); tile-grid layout errors (51-tile + unique-coordinate
tests, visual check of chart 01); ratio over-interpretation in prose
(§8.1 checklist at review, no 30% line, "among the highest" language);
downloads left on disk failing validate (§7 cleanup gate on every
validate/stage checklist); byte-identical offline rebuild (sorted rows,
fixed rounding/formatting, no timestamps in processed CSVs).

## 11. Planner decisions on brief §9 + differences from brief

1. **ZHVI annual aggregation: annual mean** (brief recommendation
   adopted). Matches the ACS past-12-months income concept, smooths
   monthly noise/revision; December carried only as a sensitivity
   column so the choice is auditable, never headlined.
2. **Metro set: top 25 by ZHVI `SizeRank`** among metros present in both
   metro files, plus the U.S. aggregate unranked. Join on `RegionID`
   only; unmatched count reported in `join_audit.csv`; no fuzzy name
   matching. A fixed named list was rejected: `SizeRank` is
   reproducible from the source file itself.
3. **FHFA: purchase-only primary, all-transactions sensitivity**, both
   state quarterly, slim extract from 2000Q1 (ZHVI start; earlier
   all-transactions history back to 1975 is out of scope and would
   bloat the slim file). Basis: `index_sa` where the chosen flavour
   provides it for state rows, else `index_nsa` — coder checks once,
   records the basis in `data_source.json` and every output, and never
   mixes SA/NSA within a series. Windows: annual-mean index growth
   2021→2025 (matches the ratio panel) and 2015→2025 (matches ZORI
   start), compared with annual-mean ZHVI growth over the same windows.
4. **CPS H-8: excluded entirely** (brief recommendation adopted, taken
   further: no separated context chart either). Different survey from
   ACS with splice risk, large state standard errors, and an `openpyxl`
   dependency the Day 36 stack does not carry — cost and confusion risk
   exceed the long-run-context value for a 2021–2025 ratio deliverable.
5. **Map: matplotlib tile-grid only; no plotly choropleth.** The static
   tile-grid is the deliverable (offline, deterministic, testable, no
   GeoJSON licence), and the app reuses the same `tile_map.py` drawing
   so map and dashboard can never disagree. A plotly choropleth's
   topojson may need network at render time — a blank-map failure mode
   in exactly the screenshot that gates the day. Plotly stays in the
   pinned stack for scatter/line interactivity only.
6. **FRED: omitted entirely, no retry.** `fredgraph` timed out at
   15/20/50 s in the researcher's probe and no FRED series is verified;
   the design must not depend on it, and the only context it would add
   (mortgage rate, median sale price) invites the mortgage-affordability
   scope creep §1.1 forbids. Nothing in code, docs or dashboard may
   cite a FRED value.

Differences from brief beyond §9: sector label fixed to root README
"Housing" / Phase 3 (brief said "Real Estate phase"); SQL Q1–Q6 added
per Day 36 pattern with Power BI explicitly omitted (§5.1); December
ZHVI sensitivity column added; FHFA slim trimmed to 2000Q1+. Everything
else follows the brief verbatim.
