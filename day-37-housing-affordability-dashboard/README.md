# Day 37 — Housing Affordability Dashboard

**Sector:** Housing · **Phase 3 — Domain analytics + risk (Days 31–45)**

Compare house prices, rents, income, and affordability ratios by region
and over time: typical home values, typical rents and median household
income across the 51 states (50 + DC, annual ratios 2021–2025, ZHVI
trends 2000–2026) and price-to-rent in the 25 largest metros
(2015–2026). Deliverable: affordability tile-grid map + comparison
report (Streamlit dashboard, five charts, processed CSVs, SQL Q1–Q6).

## Read this first — what these ratios are not

- **Screening ratios only — not mortgage affordability.** No interest
  rate, down payment, taxes, insurance, HOA/PMI, debts or credit terms
  are modelled, and nothing here is buy/rent advice or an individual
  affordability determination. Price-to-income is never "the cost of
  buying".
- **ZHVI is a typical home value, not a median sale price**: smoothed,
  seasonally adjusted, 35th–65th percentile, all homes including
  unsold, model-estimated. History was re-based on the neural
  Zestimate from Jan 2023 and revises monthly.
- **Two different rent concepts.** State rent is ACS median gross rent
  (contract rent + utilities, sitting tenants incl. long leases).
  Metro rent is ZORI, a typical market/asking rent for a new lease.
  There is no state-level ZORI file. The two are never averaged,
  spliced, or ranked together; state and metro geographies stay
  separate.
- **Rent-to-income is a proxy, not renter burden.** Its denominator is
  median income of *all* households, not renter households, so it sits
  systematically below true renter burden. The 30% "cost-burdened"
  threshold applies to individual households and must not be applied
  to this ratio; no "% of renters cost-burdened" is claimed and no 30%
  line is drawn.
- **Geography:** state ratios mix very different metros and rural areas
  within a state; DC is a city-state. Rankings are within-geography
  only, phrased "among the highest/lowest, at [value]".
- **ACS 2021–2025 are five separate 1-year surveys**; changes mix real
  change with sampling error. Margins of error are carried in the
  processed panel and shown in the dashboard; small rank gaps may be
  noise. Puerto Rico is excluded to match ZHVI's 51 states.
- **Nominal throughout:** same-year ratios are inflation-free by
  construction; multi-year level/growth comparisons are nominal and
  labelled so. No CPI adjustment.
- **FHFA HPI is a repeat-sales index** (growth only, arbitrary base):
  purchase-only (GSE sales, seasonally adjusted) is primary,
  all-transactions (+ appraisals/refis, not seasonally adjusted) is
  sensitivity. Divergence from ZHVI growth is expected and reported,
  not averaged away.
- Medians/typical values hide distribution; descriptive comparison
  only — no causal claim (zoning/rates/supply are not in this data),
  no forecast.
- **Vintage:** Zillow through 2026-10, ACS 1-year 2021–2025, FHFA
  through 2026Q3; all revise. Download date, SHA-256, bytes and rows
  per source file are in `data/data_source.json`.

Source: Zillow Research (ZHVI/ZORI) — free for public use with
attribution, not CC-licensed, no endorsement implied. U.S. Census
Bureau ACS 1-year (public domain). Source: FHFA House Price Index;
not endorsed/certified by FHFA.

## Headline findings (all traced to committed CSVs)

- In 2025 the median state price-to-income was **4.10 years** of median
  household income; highest **Hawaii, 7.89**, lowest **West Virginia,
  2.80** (51 states incl. DC). California was among the highest at 7.47.
- Median-state rent-to-income (median gross rent × 12 ÷ median HH
  income, all-household denominator — a proxy, not renter burden) was
  **19.89% in 2025 vs 18.73% in 2021**; Florida was highest in 2025 at
  27.70%, North Dakota lowest at 15.76%.
- 2021→2025, annual-mean ZHVI grew **16.54%** for the median state vs
  ACS income **22.84%** and gross rent **34.65%** (nominal);
  price-to-income rose in **29 of 51** states. Rent, not home values,
  outpaced income most over this window.
- FHFA purchase-only growth 2021→2025 vs ZHVI growth: median gap
  **+6.47 pp** (FHFA higher), largest gap Vermont (+18.42 pp),
  smallest California (−2.46 pp) — divergence expected, methods differ.
- Metro price-to-rent (ZHVI ÷ 12×ZORI), latest month **2026-10**:
  U.S. **15.87**; highest top-25 metro **San Francisco, CA, 27.29**,
  lowest **Chicago, IL, 13.96**; the U.S. value is up 14.28% from
  13.88 in 2015-01.

## Charts

![Tile-grid affordability map](outputs/charts/01_tile_grid_affordability_map.png)

![Price vs rent to income scatter](outputs/charts/02_price_vs_rent_to_income_scatter.png)

![Indexed trends and FHFA cross-check](outputs/charts/03_indexed_trends_fhfa_crosscheck.png)

![Metro price-to-rent](outputs/charts/04_metro_price_to_rent.png)

![State ranking 2021 vs 2025](outputs/charts/05_state_ranking_2021_vs_2025.png)

## Dashboard

![Dashboard](screenshots/dashboard.png)

Five tabs (Overview tile-grid map + KPIs, States, Trends, Metros,
Methods & caveats), caveat banner above the first chart on every tab.
The map is an original matplotlib tile grid (one square per state,
shared `src/tile_map.py` between chart and app; no external GeoJSON);
plotly is used only for scatter/line interactivity.

## Data and methods

- `data/raw/zhvi_state_monthly.csv` — Zillow ZHVI state file as
  downloaded (51 rows, 2000-03…2026-10).
- Slim committed extracts: ACS state income/rent 2021–2025 with MOEs
  (255 rows), metro ZHVI/ZORI (U.S. + top 25 by ZHVI SizeRank joined on
  RegionID, 739 of 895 ZHVI metro IDs also in ZORI), FHFA state HPI
  from 2000Q1 (10,914 rows, basis labelled per flavour).
- Processed: 255-row state panel, ZHVI trend annual (2026 partial year
  flagged, excluded from ratios), median-state indexed trend + U.S.
  ZHVI/ZORI annual means, metro price-to-rent monthly/latest, FHFA
  growth cross-check (102 rows), join audit.
- Annual ZHVI = mean of the 12 monthly values (December carried as a
  sensitivity column, never headlined). Definitions in full:
  `docs/affordability_definitions.md`; provenance and hand validation:
  `data/README.md`; SQL Q1–Q6 with pandas parity in `src/sql_queries.py`.
  No Power BI pack: ratios of medians are non-additive, so a fact/DAX
  pack would invite slicer-wrong ratios (plan §5.1).

## How to run

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python src/data_pipeline.py            # live download + build
.venv/bin/python src/data_pipeline.py --offline  # rebuild from extracts
.venv/bin/python src/make_charts.py
.venv/bin/streamlit run src/app.py --server.port 8502
.venv/bin/python -m pytest tests/ -q --cov=src --cov-fail-under=30
```

Offline rebuild is byte-identical and does not touch
`data/data_source.json`. The 13 large downloads are git-ignored by
exact path and must be deleted before `orchestrator validate` (its
data-size check does not honour `.gitignore`); committed `data/` is
1.38 MB, every file under 1 MB. Coverage: 82.57% (app.py is 100%
pytest-covered via Streamlit AppTest and also smoke-tested; the
largest uncovered share is data_pipeline.py at 61%, the
live-download builders). Python 3.12.3; pins in `requirements.txt`
(Day 36 stack verbatim, no new dependency).
