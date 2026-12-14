# Day 37 — Housing Affordability Dashboard: Research Brief

**Status:** VERIFIED — researcher stage complete, 2026-12-14. One lean live
probe pass (curl, downloads to `/tmp` only, nothing committed by this stage).
Endpoints/numbers below are verified once and reused verbatim by later roles;
do not re-search.
**Roadmap entry (verbatim):** "DAY 37 | Housing Affordability Dashboard —
Problem / analysis: Compare house prices, rents, income, and affordability
ratios by region and over time. GitHub deliverable: Affordability map and
comparison report." Real Estate phase starts. Nothing beyond this scope.
**No scraping, no API key, no copying others.** All sources are official /
publisher-published downloadable files.

## 1. Business question and scope

**Business question:** Across U.S. states (and, for rent, large metros), how
do typical home values, typical rents, and median household income compare,
how have they moved over time, and where is housing most/least affordable on
simple, transparent ratios (price-to-income, rent-to-income, price-to-rent)?

**Scope rules (binding on planner/coder wording):**

- **Descriptive comparison only.** No causal claims (zoning, rates, supply
  etc. are not in this data), no forecast, no "buy/rent advice" for any
  household, no individual affordability determination.
- **Ratios are screening ratios, not mortgage affordability** (§4): no
  interest rate, down payment, taxes, insurance, HOA, or credit terms are
  modelled. Never call price-to-income "the cost of buying".
- **Geography honesty:** state ratios mix very different metros/rural areas
  within a state; metro price-to-rent is a different geography from state
  price-to-income — never blend them into one ranking without labelling.
- Deliverable: affordability map + comparison report = Streamlit dashboard
  (portfolio standard) + static charts + processed CSVs + insights summary,
  caveats above the first chart.

## 2. Verified sources (probe pass 2026-12-14, no-key evidence)

All probes: plain `curl` with a browser UA, **no key/account/cookie**,
unless stated. Sizes/rows measured on the downloaded bytes in `/tmp`.

### 2.1 PRIMARY — Zillow Research ZHVI, state (home values)

- URL (exact; note `public_csvs`, the older `public-downloads` path 404s):
  `https://files.zillowstatic.com/research/public_csvs/zhvi/State_zhvi_uc_sfrcondo_tier_0.33_0.67_sm_sa_month.csv`
- **HTTP 200, 303,775 bytes, 51 rows** (50 states + DC) × 325 cols
  (`RegionID, SizeRank, RegionName, RegionType, StateName`, then monthly
  columns **2000-03-31 … 2026-10-31, 320 months**), 0 missing in latest
  month. Sanity anchors: California 2026-10 = $760,612; West Virginia =
  $175,778 (coder re-asserts on fetch; values revise monthly, §5).
- What it is: ZHVI = smoothed, seasonally adjusted **typical home value**
  (35th–65th percentile, all homes SFR+condo/coop), model-estimated for all
  homes incl. unsold — **not** a median sale price, not a repeat-sales
  index. Full history was re-based on the neural Zestimate from the
  Jan 2023 release (Zillow data page) — long comparisons inherit that
  methodology revision.
- Licence/terms: Zillow Research data page
  (`https://www.zillow.com/research/data/`); Zillow states research data is
  free for public use by consumers/media/analysts/academics/policymakers
  consistent with its Terms of Use, **with proper, clear attribution to
  Zillow required**. Not CC-licensed: attribute "Source: Zillow Research
  (ZHVI/ZORI)" in README, `data/README.md`, dashboard; do not imply
  endorsement; commit only the small state file / slim extracts (§6).

### 2.2 PRIMARY — Zillow Research ZORI + ZHVI, metro (rents; price-to-rent)

- ZORI metro URL:
  `https://files.zillowstatic.com/research/public_csvs/zori/Metro_zori_uc_sfrcondomfr_sm_month.csv`
  **HTTP 200, 1,091,287 bytes, 754 rows** (U.S. + metros) × 147 cols,
  monthly **2015-01-31 … 2026-10-31 (142 months)**, 0 missing latest.
  U.S. 2026-10 = $1,913/mo.
- ZHVI metro URL:
  `https://files.zillowstatic.com/research/public_csvs/zhvi/Metro_zhvi_uc_sfrcondo_tier_0.33_0.67_sm_sa_month.csv`
  **HTTP 200, 4,474,324 bytes, 895 rows** × 325 cols, 2000-03-31…2026-10-31.
  U.S. 2026-10 = $364,288.
- **There is no state-level ZORI file** — `State_zori_...csv` returns
  **HTTP 404** (`NoSuchKey`), verified. Rent at state level therefore comes
  from ACS median gross rent (§2.3), and ZORI is used only at metro level.
  This geography split is a design fact, not a gap to paper over.
- ZORI definition (Zillow): smoothed **typical observed market-rate rent**,
  repeat-rent index weighted to the rental stock, dollarised from mean
  listed rents in the 35th–65th percentile — closer to *asking/market rent
  for a new lease* than to rent paid by all sitting tenants (contrast ACS
  gross rent, §2.3). Never average ZORI with ACS rent.
- Metro join: 739 region names overlap between the two metro files; coder
  joins on `RegionID` (verify) and reports unmatched count, never fuzzy-
  matches names silently.

### 2.3 PRIMARY — Census ACS 1-year table-based summary files (income + rent, state)

- URL pattern (exact), tables B19013 (median household income) and B25064
  (median gross rent):
  `https://www2.census.gov/programs-surveys/acs/summary_file/{year}/table-based-SF/data/1YRData/acsdt1y{year}-b19013.dat`
  and `...-b25064.dat` (lowercase table id in filename).
- Verified **HTTP 200 no-key** for years **2021, 2022, 2023, 2024, 2025**
  (2025 exists as of this probe). Sizes: b19013 217,231 B (2021) …
  226,482 B (2025); b25064 190,327 B (2021), 198,370 B (2024). Pipe-
  delimited `GEO_ID|B19013_E001|B19013_M001` (estimate + margin of error),
  ~8,156 lines (all geographies). **State rows: `GEO_ID` prefix
  `0400000US` + state FIPS, 52 rows** (50 states + DC + Puerto Rico; PR is
  dropped to match ZHVI's 51 — stated, not silent). Anchors 2024:
  Alabama income $66,659 (±780), median gross rent $1,077 (±16); 2025
  Alabama income $67,663 (±1,147).
- Same pattern **404s for 2015–2020** (verified 2015,16,17,18,19,20):
  table-based SF in this layout starts 2021, and ACS 2020 1-year was not
  released as standard. So ACS state income/rent panel = **2021–2025
  annual (5 points)**. Do not fabricate earlier ACS years from this route.
- Definitions: B19013 = median **household** income, past 12 months,
  inflation-adjusted to the survey year, all households (not per-capita, not
  family, not renter-only). B25064 = median **gross rent** (contract rent +
  utilities paid by renter) for renter-occupied units paying cash rent —
  reflects sitting tenants incl. long leases, unlike ZORI. MOEs are
  published and must be carried into processed data / shown or noted.
- Licence: U.S. Census Bureau, public domain; attribute source + ACS 1-year
  vintage per year.

### 2.4 SUPPORTING — FHFA House Price Index master file (price-growth cross-check)

- URL: `https://www.fhfa.gov/hpi/download/monthly/hpi_master.csv`
  **HTTP 200, 17,265,646 bytes**, long format
  (`hpi_type,hpi_flavor,frequency,level,place_name,place_id,yr,period,index_nsa,index_sa,rstderr,note`).
- Measured composition (rows): traditional purchase-only quarterly State
  **7,293** (= 51 places × 143 quarters, 1991Q1–2026Q3), traditional
  all-transactions quarterly State **10,557** (51 × 207, 1975Q1–2026Q3),
  purchase-only monthly only for U.S./Census divisions (4,290 rows) — **no
  monthly state HPI**. State `place_id` = state abbreviation, 51 places.
- Use: repeat-sales **index** (level is arbitrary, base-period = 100) for
  state price *growth* cross-check vs ZHVI growth over matched windows.
  It cannot produce a price level or a price-to-income ratio. Purchase-only
  (sales prices, GSE mortgages) vs all-transactions (+ appraisals/refis)
  must be named; coder checks `index_sa` availability for the chosen
  flavour and states SA vs NSA.
- Licence: FHFA (federal), free with attribution ("Source: FHFA House
  Price Index®; not endorsed/certified by FHFA" style line).

### 2.5 OPTIONAL long income context — Census CPS Table H-8 (planner decides)

- `https://www2.census.gov/programs-surveys/cps/tables/time-series/historical-income-households/h08.xlsx`
  **HTTP 200, 60,918 bytes**: "Median Household Income by State: 1984 to
  2025", current dollars (+ SEs), CPS ASEC. U.S. 2025 = $87,460.
- Caveats: CPS ASEC ≠ ACS (different survey/mode; levels differ from ACS —
  never splice into one series); state CPS samples are small (large SEs,
  e.g. Alabama 2025 ±$2,830); XLSX parsing needs `openpyxl` (present in some
  prior days at 3.1.5, not in Day 36 pins) or stdlib zip/XML parsing.
  Recommend: **exclude from primary ratios**; include only as a clearly
  separated long-run context chart if planner accepts the dependency.

## 3. Rejected / not-primary sources (with evidence)

| Candidate | Evidence 2026-12-14 | Verdict |
|---|---|---|
| FRED `fredgraph.csv` (MSPUS, CSUSHPINSA, MEHOINUSA672N, CUSR0000SEHA, state income `MEHOINUS{ST}A672N`, metro Case-Shiller) | `https://fred.stlouisfed.org/graph/fredgraph.csv?id=MSPUS` **timed out** (curl exit 124) at 15 s, 20 s and 50 s, incl. `/data/MSPUS.txt`; prior days (20 etc.) used fredgraph successfully, so this may be transient/bot-filtering from this VM | **Not primary.** No series verified this pass — do not cite FRED values. Coder may retry once for national context (median sale price / rent CPI / mortgage rate) and must drop it if it times out again; design must not depend on it |
| FRED API `api.stlouisfed.org` | HTTP 400, "Variable api_key is not set" | Key-gated — rejected (no-key rule) |
| Census API `api.census.gov/data/2023/acs/acs1?...` | **HTTP 302 → `missing_key.html`**, header `X-DataWebAPI-KeyError: 1` | Key-gated (confirms prior days) — rejected; ACS summary files (§2.3) are the no-key route |
| Zillow old path `research/public-downloads/...` | HTTP 404 `NoSuchKey` | Dead path; use `public_csvs` (§2.1) |
| Zillow state ZORI | HTTP 404 `NoSuchKey` | Does not exist; rent geography = metro ZORI + state ACS (§2.2) |
| FHFA old paths (`DataTools/Downloads/Documents/HPI/HPI_master.csv`, `HPI_PO_state.txt`) | HTTP 404 (FHFA 404 page) | Dead; use `hpi/download/monthly/hpi_master.csv` (§2.4) |
| SAIPE state/county file (`est23all.txt`) | HTTP 200, 846,940 B, fixed-width, median HH income embedded | Workable but model-based small-area estimates + fragile fixed-width parse; ACS direct estimates preferred. Rejected as primary |

## 4. Metric definitions (exact) and caveats

Annual state panel (51 states incl. DC; years 2021–2025 unless stated).
ZHVI annual value = **mean of the 12 monthly ZHVI values in that calendar
year** (planner may fix December instead — one rule, stated everywhere;
recommend annual mean to match ACS past-12-months income concept).

1. **Price-to-income (state, annual)** = annual-mean ZHVI ($) ÷ ACS median
   household income ($/yr). Unit: "years of median household income".
   It compares a *typical home value* (all homes) with *all-household*
   median income — not first-time buyers, not mortgage payment share.
2. **Rent-to-income / rent burden proxy (state, annual)** =
   `12 × ACS median gross rent ÷ ACS median household income` (%).
   Denominator is all households, **not renter households**, so this is a
   burden *proxy*, systematically lower than true renter burden; the 30%
   "cost-burdened" threshold applies to individual households and must not
   be applied to this ratio as a headcount. Label "median-rent to
   median-income ratio", never "% of renters cost-burdened".
3. **Price-to-rent (state, annual)** = annual-mean ZHVI ÷
   `(12 × ACS median gross rent)`. **Price-to-rent (metro, monthly)** =
   ZHVI metro ÷ `(12 × ZORI metro)`, 2015-01…2026-10. The two price-to-rent
   series use different rent concepts (gross/sitting vs market/asking) and
   geographies — chart separately, never splice. High price-to-rent ≠
   "overvalued" without rates/taxes/expected growth; it is a relative
   own-vs-rent price signal only.
4. **Growth rates:** ZHVI % change (1-yr, 5-yr, since 2000/2015) from
   monthly ZHVI; FHFA HPI % change over matched quarters as cross-check;
   income/rent % change 2021→2025 (nominal). Divergence ZHVI-vs-FHFA is
   expected (typical value of all homes vs repeat-sales GSE index) and is
   reported, not averaged away.
5. **Nominal vs real:** all headline ratios are same-year nominal ÷ nominal
   (inflation cancels within a year). Multi-year *level* comparisons are
   nominal and must say so; no CPI deflation unless planner adds a verified
   deflator (FRED rent CPI was **not** verified, §3).
6. **What ratios cannot claim:** mortgage affordability (needs rate, term,
   down payment, tax, insurance, PMI/HOA, debts, credit); individual or
   subgroup affordability (medians hide distribution — no race/age/renter
   split in scope); causation; future prices/rents. ACS MOEs mean small
   state rank differences (esp. small states, DC) may be noise — show MOE
   or avoid over-precise ranking language ("among the highest", with
   values, not false-precision league tables).
7. **Vintage/revision:** Zillow files are the current monthly vintage
   (data through 2026-10, published ~16th monthly) and history revises;
   ACS 1-year estimates are final per vintage but each year is a separate
   survey (2021–2025 changes mix real change + sampling error); FHFA HPI
   revises recent quarters. Record download date + SHA-256 + row counts in
   `data_source.json`; flag changed hashes on re-fetch, never silently
   accept (portfolio precedent).

## 5. Recommended scope (for the planner)

- **Regions:** 51 states (50 + DC) for map + state ratios; top metros for
  price-to-rent — recommend the **25 largest metros by ZHVI `SizeRank`**
  present in both metro files (coder reports the list + join losses), plus
  U.S. aggregate line. No county/ZIP (size + scope).
- **Time windows:** state ratios **2021–2025** (ACS-bound); ZHVI state
  trends **2000-03…2026-10** monthly (chart annual means + indexed
  2000=100 / 2015=100 views); metro price-to-rent **2015-01…2026-10**;
  FHFA state growth cross-check matched windows (e.g. 2021Q1→2025Q4,
  2015→latest).
- **Affordability map (deliverable):** recommend **original tile-grid map
  in matplotlib** (one square per state + DC, fixed grid coordinates in
  code) as the static chart — offline, deterministic, no external GeoJSON
  licence/dependency, legible labels, testable. `plotly==7.1.0` is already
  in the Day 36 pinned stack, so a plotly `choropleth`
  (`locationmode="USA-states"`) may be added **in the Streamlit app only**
  if it renders in the smoke screenshot (its topojson may need network at
  render time — if the screenshot shows a blank map, tile-grid only; the
  PNG deliverable never depends on plotly/network).
- **Charts (recommend 5 PNGs):** (1) tile-grid map of latest-year
  price-to-income (2025) with rent-to-income small-multiple or toggle in
  app; (2) state price-to-income vs rent-to-income scatter (2025, labelled
  extremes, median lines); (3) indexed trends 2015=100: ZHVI vs ACS income
  vs ACS rent (U.S.-level aggregates where available / median-of-states,
  method stated) + FHFA cross-check panel; (4) metro price-to-rent lines
  (top metros, 2015–2026) + latest ranking bars; (5) state ranking bars
  price-to-income 2021 vs 2025 (change visible, MOE note).
- **Dashboard (Streamlit):** tabs Overview (KPI tiles + map), States
  (table + scatter + rankings, year selector 2021–2025), Trends (ZHVI /
  income / rent / FHFA), Metros (price-to-rent), Methods & caveats (§4 in
  full). Caveat banner above first chart on every tab.
- **Stack:** Day 36 pins (pandas, numpy, matplotlib, plotly, streamlit,
  requests, pytest…) — no new dependency needed; no sklearn/scipy.
  `openpyxl` only if planner adopts §2.5.

## 6. Data-size plan (committed <1 MB/file, <5 MB/day)

- Commit as-is: ZHVI state CSV (303,775 B < 1 MB).
- Slim extracts committed (deterministic, sorted, floats rounded):
  ACS state rows only (51 × 5 yrs × 2 tables, with MOEs — a few KB) from
  the ten `.dat` downloads; metro slim (U.S. + top-25 metros, monthly
  ZHVI+ZORI 2015+ — well under 1 MB); FHFA state slim (traditional
  purchase-only + all-transactions, state, quarterly — ~18k rows, <1 MB;
  planner may trim years).
- Git-ignore **by exact path** (never `data/` generally) and delete before
  validate: raw ZHVI metro (4,474,324 B), raw ZORI metro (1,091,287 B —
  over the 1 MB/file cap), raw FHFA master (17,265,646 B), raw ACS `.dat`
  files if retained during build. Pipeline re-downloads them; offline mode
  rebuilds byte-identical outputs from committed slim extracts.
- Attribution travels with extracts in `data/README.md` (Zillow / Census /
  FHFA lines, §2).

## 7. Fallback

Primary sources are verified live and keyless, so synthetic data is **not
expected and not justified as primary**. Fetch protocol: retry with
backoff, stop after 3 attempts per file; use locally cached download if
present; only if a source is genuinely unavailable *and* no cache exists,
labelled synthetic fallback (seed 42, `data_source.json` `synthetic: true`,
git-ignored `*_synthetic*` output, refuses to clobber live outputs, never
presented as findings — portfolio precedent). Partial failure (e.g. FHFA
down) → drop that supporting panel and state it, rather than synthesising
the whole day. FRED context (§3) is optional and droppable by design.

## 8. Anchors for the coder (assert, fail loudly, report drift)

- ZHVI state: 51 rows, months 2000-03-31…2026-10-31 (320) at probe vintage;
  CA 2026-10 ≈ $760,612, WV ≈ $175,778 (revisions expected — report, don't
  force). ZORI metro 754 rows 2015-01…2026-10; ZHVI metro 895 rows.
- ACS: 52 state-prefix rows/file incl. PR (51 after PR drop); 2024 AL
  income $66,659, rent $1,077. Years 2021–2025 only via this route.
- FHFA: state purchase-only quarterly 7,293 rows; all-transactions state
  10,557 rows; 51 state place_ids; no monthly state rows.
- Identities: rent-to-income uses ×12; price-to-rent metro uses ×12 ZORI;
  tile map has exactly 51 tiles; state panel 51 × 5 = 255 ratio rows
  (minus any explicitly reported missing).

## 9. Decisions left to the planner

1. ZHVI annual aggregation: annual mean (recommended) vs December.
2. Metro set: top-25 by SizeRank (recommended) vs fixed named list; join key
   confirmation (`RegionID`) + unmatched reporting.
3. FHFA flavour(s) + SA/NSA + windows for cross-check; slim-extract years.
4. CPS H-8 long-income context: include (openpyxl) or exclude (recommended
   exclude from primary; optional separated chart).
5. Plotly choropleth in app vs tile-grid only (screenshot-gated, §5);
   exact chart list, file tree, success checklist per AGENTS.md.
6. One FRED retry for national context (mortgage rate / median sale price)
   or omit entirely (recommended: omit unless it succeeds first try —
   design must not depend on it).
