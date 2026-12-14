# Day 37 — Affordability definitions and caveats

Fixed definitions (plan §3). Geographies: 51 states (50 + DC) for all
state work, Puerto Rico excluded to match ZHVI; U.S. aggregate + top
25 metros by ZHVI SizeRank for metro work. Annual ZHVI = mean of the
12 monthly values in the calendar year, complete years only; 2026
(Jan–Oct) is a partial year, flagged in the trend CSV and excluded
from the annual ratio panel. December ZHVI is a sensitivity column
(`zhvi_dec_usd`), never headlined.

ZHVI coverage starts later for MT (2005), ND (2009), NM and WY
(2002); annual means use the months present, `months_in_year` and
`is_partial_year` record coverage, and the 2000-base index is blank
for those four states. Panel years 2021–2025 are complete.

## Ratios

1. **Price-to-income (state, annual 2021–2025)** =
   `zhvi_annual_mean_usd / acs_median_hh_income_usd`, in years of
   median household income. ZHVI: smoothed, seasonally adjusted
   typical home value (35th–65th percentile, all homes SFR+condo/coop
   incl. unsold, model-estimated) — not a median sale price, not a
   repeat-sales index; history re-based on the neural Zestimate from
   Jan 2023, revises monthly. ACS B19013: median household income,
   past 12 months, inflation-adjusted to survey year, all households.
2. **Median-rent-to-median-income ratio (state, annual)** =
   `12 * acs_median_gross_rent_usd / acs_median_hh_income_usd` (%).
   ACS B25064 gross rent = contract rent + utilities paid by renter,
   renter-occupied units paying cash rent (sitting tenants incl. long
   leases). Denominator is all households, not renter households: a
   burden proxy, systematically below true renter burden. The 30%
   cost-burdened threshold applies to individual households and must
   not be applied to this ratio; never "% of renters cost-burdened".
3. **Price-to-rent (state, annual)** = `zhvi_annual_mean_usd /
   (12 * acs_median_gross_rent_usd)`. **Price-to-rent (metro,
   monthly 2015-01…2026-10)** = `zhvi_metro_usd / (12 * zori_metro_usd)`,
   ZORI = smoothed typical observed market-rate rent (asking/new-lease
   concept). No state-level ZORI exists. Different rent concepts and
   geographies: charted separately, never spliced, never averaged.
   High price-to-rent is a relative own-vs-rent price signal only —
   never "overvalued" without rates/taxes/expected growth.
4. **Growth:** ZHVI % change from annual means (and monthly in trend
   views); ACS income/rent % change 2021→2025 nominal (separate
   surveys: real change + sampling error); FHFA HPI % change on
   annual-mean index 2021→2025 and 2015→2025. FHFA purchase-only
   (GSE sales prices) primary on `index_sa`; all-transactions
   (+ appraisals/refis) sensitivity on `index_nsa` because no SA is
   published for state all-transactions rows; basis labelled per row,
   never mixed within a series. FHFA is an index (base = 100): growth
   only, never a price level or ratio. ZHVI-vs-FHFA divergence is
   expected and reported, not averaged away.
5. **Nominal vs real:** headline ratios are same-year nominal ÷
   nominal (inflation cancels within a year). Multi-year comparisons
   are nominal and labelled so. No CPI deflation.
6. **Uncertainty:** ACS margins of error (B19013_M001, B25064_M001)
   are carried into processed data and shown in tables. No ratio
   confidence interval is computed (income/rent covariance is
   unpublished); small rank differences — esp. small states and DC —
   may be noise. Ranking language: "among the highest/lowest, at
   [value]".
7. **Median-of-states aggregates** are the median across the 51 states
   and labelled "median state (not population-weighted, not a U.S.
   estimate)". Genuine U.S. aggregates are only the ZHVI/ZORI
   metro-file U.S. rows, in `us_*` columns.
8. **Vintage/revision:** Zillow through 2026-10 (monthly vintage,
   history revises); ACS 1-year 2021–2025 final per vintage; FHFA
   through 2026Q3, recent quarters revise. `data/data_source.json`
   records download date, SHA-256, bytes and rows per source file.

## What these ratios cannot claim

Mortgage affordability (needs rate, term, down payment, tax,
insurance, PMI/HOA, debts, credit); individual or subgroup
affordability (medians hide distribution; no race/age/renter split in
scope); causation (zoning, rates, supply are not in this data);
future prices or rents; buy/rent advice for any household.

## Attribution

Source: Zillow Research (ZHVI/ZORI), free for public use with clear
attribution per Zillow Terms of Use (not CC-licensed, no endorsement
implied). U.S. Census Bureau ACS 1-year, vintage per year, public
domain. Source: FHFA House Price Index; not endorsed/certified by
FHFA.
