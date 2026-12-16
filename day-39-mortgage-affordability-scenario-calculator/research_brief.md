# Day 39 — Research brief: Mortgage Affordability Scenario Calculator

Roadmap entry (Real Estate phase): "Mortgage Affordability Scenario
Calculator — Problem: Simulate payment changes from interest rate, down
payment, tax, and insurance assumptions. Deliverable: Interactive mortgage
sensitivity calculator. Core skills: Regression, interactive calculators,
economic analysis. Suggested data: Census ACS; FHFA; public housing price
datasets."

## 1. Verified sources (one verification pass, 2026-12-16; reuse verbatim)

### 1.1 Freddie Mac PMMS via FRED (live-verified today)
- Series `MORTGAGE30US` (30-yr fixed, weekly, %) and `MORTGAGE15US`
  (15-yr fixed, weekly, %), Freddie Mac Primary Mortgage Market Survey
  via FRED (Federal Reserve Bank of St. Louis). No API key needed via
  the public graph CSV endpoint:
  `https://fred.stlouisfed.org/graph/fredgraph.csv?id=MORTGAGE30US&cosd=2024-01-01`
  (same pattern for `MORTGAGE15US`).
- Verified 2026-12-16: HTTP 200 for both, 2,494 bytes each, 154 weekly
  observations 2024-01-04 → 2026-12-10. Latest: **30-yr 7.23%**
  (2026-12-10), **15-yr 6.51%** (2026-12-10). First obs 6.62% / 5.89%.
- PMMS is a weekly survey average of offered rates for prime,
  conforming borrowers — it is NOT a quote for any individual, excludes
  points/fees in the headline rate, and lags intra-week moves. Label it
  as the scenario anchor rate, never as "your rate".
- Committed extract: merged slim `data/raw/fred_mortgage_rates_weekly.csv`
  (date, rate_30yr_pct, rate_15yr_pct). Full history back to 1971 exists
  but is not needed; 2024→ window keeps the file tiny and current.

### 1.2 State typical price + income (Day 37 verified inputs, reused)
- Day 37 (`day-37-housing-affordability-dashboard/`, live 2026-12-14)
  already verified and committed: Zillow ZHVI state typical home value
  (smoothed, seasonally adjusted, mid-tier) and Census ACS 1-year
  median household income (B19013), 51 states incl. DC, 2021–2025.
  Day 39 reuses the **2025** slice of Day 37's committed
  `data/processed/state_affordability_annual.csv` as a documented input
  (price = `zhvi_dec_usd`, Dec-2025 typical value; income =
  `acs_median_hh_income_usd`, ACS 2025) instead of re-downloading
  Zillow/Census — one verification, reused (AGENTS.md token rule).
  Original URLs/hashes live in Day 37 `data/data_source.json` and are
  copied into Day 39 `data/data_source.json`.
- Anchors (2025): CA price $759,668.94, income $102,159; HI $825,343.46 /
  $105,013; WV $172,102.21 / $61,340. ZHVI is a typical-value index, not
  a transaction price or listing; ACS income is a survey median with
  MOEs (carried in Day 37 file, noted as caveat, not propagated).
- FHFA (roadmap suggestion) was Day 37's cross-check (HPI growth); it
  adds no payment input here, so it is cited, not re-fetched. No
  duplicates/clutter.

### 1.3 Labelled assumptions (NOT data — no verified state source used)
State effective property-tax and insurance rates were not verified from
a primary source in this pass, so the calculator uses single labelled
assumptions with sensitivity around them, never presented as state facts:
- Property tax 1.10% of price/year; homeowners insurance 0.35%/year;
  HOA $0; PMI 0.50%/year of loan when down payment < 20% (flat labelled
  assumption; real PMI varies with LTV/credit and cancels at 80% LTV —
  the model charges it for the full term in totals, flagged).
- Front-DTI benchmark 28% and back-DTI 36% are the classic underwriting
  guideposts, shown as reference bands only — lenders vary, and this
  project gives NO lending advice or eligibility judgement.

## 2. Metric definitions (original engine, standard formulas)
- Monthly P&I: `P·r/(1−(1+r)^−n)`, r = annual rate/12, n = term months;
  r = 0 edge case = P/n. PITI = P&I + tax/12 + insurance/12 + HOA + PMI.
- Amortisation schedule iterated monthly; final balance exactly 0
  (last payment adjusted). Extra monthly principal shortens term and
  cuts total interest; refinance break-even = closing costs ÷ monthly
  P&I saving (months), labelled arithmetic, not advice.
- Front DTI = PITI ÷ gross monthly income; back DTI adds other debts.
  Income needed (28%) = PITI·12/0.28. Affordability gap = income
  needed − actual median income.
- Max affordable price: bisection solver on price s.t. front DTI hits
  the target given down-payment % (tax/insurance scale with price, PMI
  switches at 20% down) — monotone, bracketed, tolerance $1.
- Regression skill: log-log OLS elasticity of PITI vs price across the
  51 state scenarios and of P&I vs rate across the sensitivity grid —
  mechanical elasticity of the formula, explicitly NOT causal.

## 3. Fallbacks
- If FRED is unreachable at build time: use the committed slim CSV
  (already fetched/verified) and label rates with their observation
  date. If Day 37 files were missing: stop — do not invent prices.
- No synthetic data anywhere in this day.
