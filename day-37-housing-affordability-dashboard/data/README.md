# Day 37 — Data provenance

Source: Zillow Research (ZHVI/ZORI); U.S. Census Bureau ACS 1-year
2021–2025; Source: FHFA House Price Index; not endorsed/certified by
FHFA. No API key, no scraping: publisher-published downloadable files
only. Download date, exact URLs, SHA-256, byte sizes and row counts
for all 14 source files are in `data_source.json` (synthetic: false).

## Committed extracts (data/raw/)

| File | Rows | What it is |
|---|---:|---|
| `zhvi_state_monthly.csv` (303,775 B) | 51 | Zillow ZHVI state file as downloaded: typical home value (35th–65th percentile, smoothed SA, all homes incl. unsold — not a median sale price), monthly 2000-03…2026-10 |
| `acs_state_income_rent_2021_2025.csv` | 255 | ACS 1-year B19013 median household income + B25064 median gross rent, state rows with margins of error; Puerto Rico dropped (stated) to match ZHVI's 51 |
| `metro_zhvi_zori_slim.csv` | 3,692 | U.S. + top-25 metros by ZHVI SizeRank present in both metro files, joined on RegionID, monthly ZHVI + ZORI 2015-01…2026-10 |
| `fhfa_state_hpi_slim.csv` | 10,914 | FHFA traditional state quarterly HPI from 2000Q1, purchase-only (index_sa) + all-transactions (index_nsa; no SA published for state rows), basis labelled per row |

Slim extracts carry a one-line `# audit:` comment header with the
live-join counts they were built from (PR drop, metro RegionID
unmatched counts, FHFA row counts), so the offline rebuild — which
reads only these extracts — reproduces `join_audit.csv`
byte-identically. Read them with `pandas.read_csv(..., comment="#")`.

There is **no state-level ZORI** (verified 404): state rent is ACS
median gross rent (sitting tenants, incl. utilities); metro rent is
ZORI typical market/asking rent. Never averaged or spliced.

## Downloads deleted after build (re-download route)

`python src/data_pipeline.py` re-downloads: ZHVI metro full
(4,474,324 B, 895 rows), ZORI metro full (1,091,287 B, 754 rows),
FHFA HPI master (17,265,646 B), and the ten ACS `.dat` files
(~190–226 KB each, pipe-delimited, 52 state-prefix rows incl. PR).
They are git-ignored by exact path in `.gitignore` and **deleted
before validate/staging** because the orchestrator data-size check
walks `data/` without honouring `.gitignore`. Committed `data/`
totals 1.38 MB; every file is under 1 MB.

ZHVI coverage starts later for Montana (2005), North Dakota (2009),
New Mexico and Wyoming (2002): their early annual means are blank or
over fewer months (`months_in_year` / `is_partial_year` in the trend
CSV) and their 2000-base index is blank. Panel years 2021–2025 have
all 12 months for every state.

Anchors asserted on live fetch (fail loudly, drift reported):
ZHVI state 51 rows, 320 months 2000-03-31…2026-10-31, CA 2026-10
$760,612, WV $175,778 (5% drift tolerance, values revise); ZORI metro
754 rows, U.S. 2026-10 $1,913/mo; ZHVI metro 895 rows, U.S. $364,288;
ACS 52 state rows/file, 2024 Alabama income $66,659 (±780), gross
rent $1,077 (±16) asserted exactly; FHFA state purchase-only 7,293
rows, all-transactions 10,557 rows, 51 state place_ids. Metro join:
739 RegionIDs in both files, 156 ZHVI-only, 15 ZORI-only; top-25
selection needed no substitution (max SizeRank 25).

## Hand validation (independent recomputation)

California, 2025, from the committed extracts only:

- ZHVI monthly 2025 values in `zhvi_state_monthly.csv` average
  **$762,850.08** (annual mean of the 12 months; December alone is
  $759,668.94, carried only as a sensitivity column).
- ACS slim extract: median HH income **$102,159** (±$390), median
  gross rent **$2,160** (±$9).
- Price-to-income = 762,850.08 / 102,159 = **7.467282** — matches
  `state_affordability_annual.csv` (7.467282), diff 0.000000 at 6 dp.
- Rent-to-income = 12 × 2,160 / 102,159 × 100 = **25.372214%** —
  matches the panel (25.372214), diff 0.000000 at 6 dp.
- State price-to-rent = 762,850.08 / (12 × 2,160) = **29.430945** —
  matches the panel (29.430945), diff 0.000000 at 6 dp.

## Licences

Zillow Research data: free for public use consistent with Zillow's
Terms of Use with proper, clear attribution (not CC-licensed; only
the small state file and slim extracts are committed). Census ACS:
public domain, attribute source + vintage per year. FHFA: federal,
free with attribution and not-endorsed line.
