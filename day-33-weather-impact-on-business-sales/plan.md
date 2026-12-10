# Day 33 — Weather Impact On Business Sales: Build Plan

**Status:** PLANNER COMPLETE — 2026-12-10 (Thu, ~06:10 PST).
**Source of truth:** `research_brief.md` (stage 1, verified 2026-12-10) + this plan.
**Rule:** If brief and plan disagree, the plan wins and the difference is noted
(§11). **No extra web searches** — the coder reuses the brief + this plan only.
**Roadmap entry (verbatim, Phase 3 Days 31–45, Environment, Weather & Climate):**
Day 33 | Weather Impact on Business Sales — "Problem / analysis: Use matched
weather and synthetic/public sales data to evaluate associations with customer
demand. GitHub deliverable: Weather-sales impact notebook and decision chart."
**Descriptive / associational scope ONLY — no causal claims, no invented ML
model.** A labelled seasonal-naive baseline forecast is allowed only as a
benchmark (§2.3).

## 1. Problem

A retailer can see next month's weather coming, but cannot see whether the
weather actually moves its sales — so stock, staffing and promotions are
planned on gut feel. This project matches **monthly NOAA temperature and
rainfall (nClimDiv) with real public retail-sales series (U.S. Census via
FRED)** at two geography-matched grains — national (CONUS) and California —
and measures, transparently, how monthly sales track weather anomalies,
which categories move most, and whether the signal is strong enough to plan
on. The deliverable is a **decision chart**: what a retailer does differently
given the findings, with the association strength printed on it — including
a plain "no weather signal strong enough to plan on" if that is what the
numbers say. A null result is a valid finding.

Questions the analysis / dashboard answers:

1. **How strongly do monthly sales track temperature and rainfall?**
   Pearson and Spearman correlations (with 95% CIs) of tmax and precipitation
   anomalies against the sales measure, same month, for the national pair
   (406 months) and the California pair (92 months) — reported separately,
   never pooled (§2.4).
2. **Do hot, cold, wet or dry months actually sell differently?** Mean sales
   measure in flagged months (tmax anomaly ≥ +2 °F "hot", ≤ −2 °F "cold",
   pcpn anomaly ≥ +1 in "wet", ≤ −1 in "dry") vs unflagged months, with the
   difference of means and its 95% CI — the numbers the decision chart is
   built from.
3. **Does the weather lead sales, or is the co-movement an artefact?**
   Lagged correlations at −2, −1, 0, +1, +2 months, including the placebo
   direction (sales leading weather): a nonzero "sales leads weather" r
   flags a spurious/seasonal artefact.
4. **Which categories move with the weather?** California subsector contrast:
   food & beverage stores (MSRSCA445) and clothing (MSRSCA448) vs total
   retail — the decision-relevant cut for what to stock.
5. **Would a weather-informed rule have beaten doing nothing?** A labelled
   seasonal-naive baseline benchmark (MAE/RMSE) for each sales measure —
   a benchmark only, never presented as a forecasting product.

## 2. Audience / decision-maker

- **Primary: a retail planner / store-operations manager** deciding stock
  levels, staffing and promotions a month ahead. The decision chart (§6,
  chart 01) is the decision surface; the correlation table with CIs is what
  makes each suggested action defensible.
- **Secondary: a data reader** checking whether the "weather moves sales"
  story holds up, and how the national picture differs from California.
- **Portfolio audience:** the project demonstrates a clean two-series
  association study — fixed-width NOAA parsing, anomaly vs 1991–2020
  normals, seasonality handled two different ways for two different sales
  series, lag/placebo checks, and honest handling of a null result.

### 2.1 What is NOT built (scope guardrails)

- **No causal claims.** Nothing in code, charts, README, notebook or
  dashboard may say weather *caused* a sales move. Language is always
  "associated with", "tracked with", "ran higher/lower in months when…".
  The Day 14 lesson applies in full.
- **No ML model, no forecast product.** Nothing is trained; nothing is
  predicted. The only "forecast" is the labelled seasonal-naive baseline
  benchmark (§2.3). Do not add a regression model, a fitted trend model,
  or a weather-sales predictor.
- **No pooled national + California number.** The two pairs answer slightly
  different questions (national: sales level vs weather anomaly;
  California: sales growth vs weather change) and must never be combined
  into one correlation, one chart panel that averages them, or one
  decision-chart row that mixes them (§2.4).
- **No synthetic sales as the primary source.** The brief verified real
  public sales data (§1b–1c); synthetic data is a fallback only (§3.8).
- **No county map / choropleth.** Only two geographies are analysed
  (CONUS national + California). The roadmap's GIS skill is satisfied by
  the area-matched nClimDiv geography (area codes 110 and 004); do not
  build a county map for two areas.
- **No Census API fetch.** Key-gated (brief §5). No population denominator
  is needed: sales are YoY % (California) or SA levels (national) and
  weather is area-averaged.
- **No EPA AirData fetch.** Suggested in the roadmap, not needed: the
  analysis is temperature + precipitation vs sales. Do not add an air-quality
  analysis.
- **No Open-Meteo fetch unless nClimDiv fails** (§3.8 / brief §1d). It is a
  different grain (city point, daily) and would force dropping the national
  pair — a fallback only, never the primary route.

### 2.2 Metric definitions (copied VERBATIM from research_brief.md §2)

**Matching (the join — get this right first)**

| Pair | Weather | Sales | Grain | Overlap (n) |
|---|---|---|---|---|
| National (headline) | nClimDiv code 110, tmax + pcpn, monthly | RSXFS, $ millions, SA, monthly | CONUS × month | 1992-01 – 2026-10, **406 months** |
| California (cross-check) | nClimDiv code 004, tmax + pcpn, monthly | MSRSCATOTAL, YoY % change, NSA, monthly | California × month | 2019-01 – 2026-08, **92 months** |

- Join key: year-month. Drop months where either side is missing (Dec 2026
  weather is `-99.90`/`-9.99`; MSRS ends Aug 2026; RSXFS ends Oct 2026).
  Report the dropped months.
- **Seasonality handling (the key methods decision):**
  - National pair: RSXFS is already seasonally adjusted, so correlate SA
    sales **levels** (or better, month-on-month % change) against
    **weather anomalies** (monthly value minus its 1991–2020 normal for
    that calendar month, from the `climdiv-norm-*st` files) — not raw
    temperature, which would just rediscover the calendar.
  - California pair: MSRS is YoY % change and **not** seasonally adjusted,
    so the matching weather variable is the **year-over-year change in the
    same weather variable** (e.g. this July's mean tmax minus last July's)
    or the anomaly vs normal — both remove the seasonal cycle. State the
    choice in the notebook; do not correlate raw July heat with raw YoY
    sales growth without this step.
  - As a robustness check, also report correlations on **year-over-year
    changes for both pairs** so the two pairs are computed on a
    like-for-like basis.

**Association measures (descriptive only)**

| Metric | Definition |
|---|---|
| Pearson r (tmax anomaly vs sales) | Pearson correlation of monthly tmax anomaly (°F) with the sales measure, same month. Report r, n, and a 95% CI (Fisher z). |
| Pearson r (pcpn anomaly vs sales) | Same, for precipitation anomaly (inches). |
| Spearman ρ | Rank correlation for both weather variables, as a non-linearity/robustness check. |
| Lagged correlations | Same-month r plus lags −2, −1, +1, +2 months (weather leading sales by 1–2 months, and sales leading weather as a placebo — a nonzero "sales leads weather" r flags a spurious/seasonal artefact). |
| Hot / cold / wet month flags | Months with tmax anomaly ≥ +2 °F ("hot"), ≤ −2 °F ("cold"), pcpn anomaly ≥ +1 inch ("wet"), ≤ −1 inch ("dry"). Compare mean sales measure in flagged vs unflagged months (difference of means + 95% CI). |
| Subsector contrast (California only) | Same correlations for MSRSCA445 (food & beverage stores) and MSRSCA448 (clothing) vs total — the decision-relevant cut: which categories move with the weather. |
| Seasonal-naive baseline (labelled benchmark ONLY) | One-step-ahead benchmark for the sales measure: forecast = same month last year (for YoY %: forecast = 0% change; for RSXFS MoM %: forecast = last year's same-month MoM %). Report its MAE/RMSE on the analysis window and label it "naive benchmark, not a model". Use it only to say whether a weather-informed rule would have beaten doing nothing — do not present it as a forecasting product. |
| Extreme-month case table | The 10 hottest, 10 coldest, 10 wettest months in each pair's window with the sales figure alongside — the human-readable evidence behind the correlations. |

### 2.3 Plan-fixed metric decisions (planner's additions — §11)

- **Sales measure, national pair (FIXED):** primary = **month-on-month %
  change of RSXFS** (SA $ millions). Levels are shown for context only;
  no correlation is computed on raw levels (they trend upward over 34
  years and would inflate r). Robustness = YoY % change of RSXFS vs YoY
  change in weather (§2.2).
- **Sales measure, California pair (FIXED):** primary = **MSRSCATOTAL YoY %
  change** as published. Matching weather variable, primary = **YoY change
  in the same weather variable** (this month minus same month last year,
  for tmax °F and pcpn inches); robustness = anomaly vs 1991–2020 normal.
  The notebook states this choice and shows both.
- **Anomaly (FIXED):** monthly value minus the **1991–2020 normal for that
  calendar month**, from the `climdiv-norm-*st` files in the same nClimDiv
  directory. Normals are area-matched (code 110 for national, 004 for
  California). If a normals file is missing at build time, the coder falls
  back to the **analysis-window calendar-month mean** as the reference and
  records that choice in `data_source.json` — never silently.
- **95% CI for Pearson r (FIXED):** Fisher z transform,
  `z = arctanh(r)`, `SE = 1/sqrt(n-3)`, `CI = tanh(z ± 1.96·SE)`.
  Computed with numpy only — **no scipy** (the portfolio pins no scipy
  for this day).
- **95% CI for a difference of means (FIXED):** Welch two-sample
  (unequal variances), `diff ± 1.96·sqrt(s1²/n1 + s2²/n2)`, numpy only.
- **Spearman ρ (FIXED):** rank correlation computed by ranking both series
  (pandas `rank`, average ties) and taking Pearson r of the ranks — no
  scipy.
- **Lag convention (FIXED):** lag k means the weather series shifted by k
  months relative to sales: lag −1 = weather one month BEFORE sales
  (weather leads), lag +1 = weather one month AFTER sales (the placebo
  direction — sales leads weather). Lags tested: −2, −1, 0, +1, +2.
  The lag table reports r and n for every lag, both weather variables,
  both pairs.
- **Decision-chart signal bar (FIXED):** an association is "strong enough
  to plan on" only if **|r| ≥ 0.3 AND the 95% CI excludes 0** for the
  same-month (lag 0) correlation, on the **ex-pandemic window** (§2.4).
  If no association clears the bar in a pair, the decision chart says so
  plainly for that pair ("no weather signal strong enough to plan on").
  The bar itself is printed on the chart so the reader can see the rule.
- **Pandemic-period handling (FIXED — §2.4):** the window
  **2020-01 through 2021-12** is flagged `pandemic = True` in both joined
  pairs. Every headline correlation, lag and flag comparison is reported
  **twice**: full window AND ex-pandemic window (those 24 months excluded).
  The decision chart uses the **ex-pandemic** numbers; the full-window
  numbers appear alongside for transparency. Charts that plot a time
  series shade the pandemic window. The insights summary states which
  numbers the recommendation rests on.
- **Rounding:** floats in committed CSVs to 3 dp for correlations and CIs,
  2 dp for sales measures and anomalies, 1 dp for °F values in the
  extreme-month table. Counts (n) are integers.
- **Seasonal-naive baseline (FIXED):** computed per pair on the analysis
  window, ex-pandemic months excluded from the error average (they would
  dominate MAE/RMSE and are not weather signal). Reported: MAE and RMSE
  for (a) the naive benchmark and (b) a "no-change" reference where
  applicable, so the reader can see the benchmark is itself weak. Labelled
  "naive benchmark, not a model" on every surface that shows it.

### 2.4 Hard rules (planner's additions — §11)

- **No-pooling rule:** national and California pairs are NEVER combined
  into one correlation, one pooled regression, one averaged chart panel,
  or one decision-chart row. `association_summary.csv` carries a `pair`
  column (`national` / `california`); every chart that shows both pairs
  uses separate panels or separate series with the pair named; the
  dashboard has two separate pair sections. The README and insights
  summary state the two pairs answer different questions.
- **Pandemic rule:** no headline finding may rest on the full window alone
  without the ex-pandemic figure beside it (§2.3). Any chart or table
  that omits the pandemic flag must say why.
- **Association language rule:** the words "cause", "caused", "causing",
  "drives", "leads to" (in a causal sense) and "effect of weather on
  sales" must not appear anywhere in the day folder except in a sentence
  that explicitly negates them (e.g. "this does not show that weather
  caused sales to move"). The smoke test greps for the banned causal
  phrasing outside the negation sentence (§5.8).
- **MSRS caveat rule:** every surface that shows a California number
  (README, dashboard, notebook, insights, chart 05) carries the
  "experimental blended Census product, YoY % only, ~3-month lag"
  caveat in short form.

### 2.5 Attribution (required in README + dashboard + notebook — verbatim)

- Weather: "NOAA National Centers for Environmental Information (NCEI),
  nClimDiv v1.0.0" (vintage from `procdate.txt`; the coder updates the
  vintage to the actual download date).
- National sales: "U.S. Census Bureau, Advance Monthly Retail Trade Survey,
  via FRED (Federal Reserve Bank of St. Louis), series RSXFS".
- California sales: "U.S. Census Bureau, Monthly State Retail Sales
  (experimental product), via FRED, series MSRSCATOTAL / MSRSCA445 /
  MSRSCA448".

## 3. Data

### 3.1 Source decision — nClimDiv state files + FRED RSXFS + FRED MSRS CHOSEN; synthetic NOT needed as primary

- **Chosen: NOAA NCEI nClimDiv state monthly tmax + pcpn** (public domain,
  keyless bulk download) + **FRED RSXFS** (national retail sales, SA, $M)
  + **FRED MSRSCATOTAL / MSRSCA445 / MSRSCA448** (California retail sales,
  YoY %). All verified live 2026-12-10 (brief §1, §5).
- **Synthetic sales: NOT used as primary** — the brief verified real public
  sales data; the roadmap's "synthetic/public" permission is not triggered.
  Synthetic is a fallback only (§3.8).
- **Census API: not used** — key-gated (brief §5). No population
  denominator is needed (§2.1).
- **EPA AirData: not used** — not needed for a temperature/precipitation
  vs sales analysis (§2.1).
- **NOAA CDO API / GHCN-Daily / Climate at a Glance CSV: not used** —
  token-gated, wrong grain, or annual slices (brief §5). nClimDiv state
  files are the monthly series at the right grain.

### 3.2 Primary source A — NOAA nClimDiv state monthly tmax + pcpn (verified live 2026-12-10)

| Item | Value (from brief §1a — copy, do not re-verify) |
|---|---|
| Base URL (NEW) | `https://www.ncei.noaa.gov/monitoring-content/data/us/climdiv/monthly/current/` — the Day 32 base `https://www.ncei.noaa.gov/pub/data/cirs/climdiv/` now returns **HTTP 301** to this location. **Follow redirects (`curl -L` / requests default) or use the new base directly.** |
| Vintage pointer | `…/current/procdate.txt` — verified contents `20261207` (2026-12-10 probe). **The coder reads this file first and builds filenames from it; do not hard-code the date.** |
| Primary files | `climdiv-tmaxst-v1.0.0-<procdate>` (monthly mean daily max temp, °F) and `climdiv-pcpnst-v1.0.0-<procdate>` (monthly total precipitation, inches) — each verified HTTP 200, **1,255,380 bytes, 12,810 rows** |
| Optional file | `climdiv-tmpcst-v1.0.0-<procdate>` (monthly mean temp, °F) — same pattern/size. Downloaded as a context check only; the pipeline uses tmax + pcpn for all metrics. |
| Normals files | `climdiv-norm-tmaxst-v1.0.0-<procdate>`, `climdiv-norm-pcpnst-v1.0.0-<procdate>` etc. exist in the same directory (seen in the listing, 2026-12-10) — 1991–2020 normals, same fixed-width layout. **The coder verifies the exact filename from the listing at build time.** |
| Format | Fixed-width text, one row per area × year. **STATE-CODE chars 1–3, DIVISION-NUMBER char 4 (= 0), ELEMENT-CODE chars 5–6, YEAR chars 7–10, then 12 monthly values, each 7 chars wide starting at char 11.** Element codes: **01 = precipitation, 02 = average temperature, 27 = maximum temperature, 28 = minimum temperature.** Parse with `pandas.read_fwf(widths=[4, 2, 4] + [7]*12)` on the raw line, or slice by position — **do NOT reuse the Day 32 county layout** (county files put the element at chars 6–7; state files put it at chars 5–6 with a `0` division digit at char 4). |
| Missing values | Temperature `-99.90`, precipitation `-9.99` → NaN before any computation. |
| Areas used | **`110` = National (CONUS)** — verified row `1100272024 … 1100272026` (Dec 2026 = `-99.90`, i.e. **data run through November 2026**). **`004` = California** — verified row `0040272026: 58.70 61.10 75.20 68.40 77.30 86.60 92.00 93.30 83.20 76.30 62.40 -99.90` (°F, Jan–Nov 2026); precipitation `0040012026: 2.72 4.04 0.15 2.47 0.59 0.06 0.03 0.10 0.38 1.04 3.11 -9.99` (inches). |
| Coverage | **1895 through latest month available**, updated monthly. Most recent two calendar years are revised monthly. |
| Documentation | `https://www.ncei.noaa.gov/data/nclimdiv-monthly/doc/state-readme.txt` (HTTP 200, 18,085 bytes) |
| Licence | US federal work — public domain (CC0-1.0) |
| Rate limits | None published. Polite use: three bulk downloads (tmax + pcpn + tmpc), one request each, retry with backoff, stop after 3 failed attempts. |

**Fetch plan (FIXED):** read `procdate.txt`, then download
`climdiv-tmaxst-v1.0.0-<procdate>`, `climdiv-pcpnst-v1.0.0-<procdate>`,
`climdiv-tmpcst-v1.0.0-<procdate>` and the two normals files to the
`data/raw/` cache (git-ignored, ~1.25 MB each — see the raw-data decision
in §3.5). Parse tmax + pcpn for areas 110 and 004 only; verify tmpc
parses (row-count sanity check) but do not use it in any metric.
**Parse validation:** the parser must assert the element code column is
27 for tmax / 01 for pcpn / 02 for tmpc and drop any other element rows
rather than silently mixing them; it must assert the year column parses
as a 4-digit year (the Day 33 researcher probe mis-parsed the year once
by using the county layout — the state layout in this section is the
confirmed one).

### 3.3 Primary source B — FRED RSXFS, national retail sales (verified live 2026-12-10)

| Item | Value (from brief §1b — copy, do not re-verify) |
|---|---|
| Endpoint | `https://fred.stlouisfed.org/graph/fredgraph.csv?id=RSXFS` — keyless CSV |
| Verified | HTTP 200, **7,547 bytes, 419 lines = header + 418 monthly observations, 1992-01-01 to 2026-10-01** (first row `1992-01-01,142419`; last row `2026-10-01,655299`). No key, no account. |
| Series | Advance Retail Sales: Retail and Food Services, **millions of dollars, seasonally adjusted**, monthly. Source: U.S. Census Bureau, Advance Monthly Retail Trade Survey. |
| Match | National sales (RSXFS) ↔ national weather (nClimDiv area code 110, CONUS). Overlap **1992-01 to 2026-10 = 406 months**. |
| Caveat | Advance estimates get revised in following months (superseded by the larger Monthly Retail Trade Survey). Note the revision caveat in the README. Companion series MRTSSM44000USS is superseded by RSXFS (ends 2026-09) — do not fetch it. |
| Rate limits | None published for the keyless `fredgraph.csv` download. Polite use: 2–3 downloads, seconds apart. |

### 3.4 Primary source C — FRED MSRS, California retail sales (verified live 2026-12-10)

| Item | Value (from brief §1c — copy, do not re-verify) |
|---|---|
| Endpoint | `https://fred.stlouisfed.org/graph/fredgraph.csv?id=MSRSCATOTAL` — keyless CSV |
| Verified | HTTP 200, **93 lines = header + 92 monthly observations, 2019-01-01 to 2026-08-01** (first row `2019-01-01,2.2`; last row `2026-08-01,3.8`). Values are **YoY % changes** (2.2 = +2.2% vs same month a year earlier), not dollar levels. |
| Subsectors | `MSRSCA445` (food & beverage stores, HTTP 200) and `MSRSCA448` (clothing, HTTP 200), both 2019-01 to 2026-08. **At most these two** — the planner picks both (§11.4). |
| What MSRS is | An **experimental** Census Bureau product (first released Sep 2020), publishing YoY % changes back to Jan 2019 for Total Retail Sales excluding Nonstore Retailers and 11 three-digit NAICS subsectors, for every state + DC. **Blended/composite product** — MRTS data + administrative data + third-party point-of-sale data — **not** a direct survey estimate. **Not adjusted for seasonal variation, trading-day differences, moving holidays or price changes**, published **~3 months after month's end** (latest FRED observation Aug 2026). The synthetic-estimator component assumes a strong relationship between retail sales and payroll, so state seasonal patterns are not fully reflected — the README must carry this caveat (§2.4). |
| Match | California sales (MSRSCATOTAL) ↔ California weather (nClimDiv area code 004). Overlap **2019-01 to 2026-08 = 92 months**. |
| Why no state dollar series exists | Census MRTS is national-only by design (firm sampling unit, no geography); MSRS is the Bureau's state product and publishes YoY % changes only. No state monthly retail-sales level series was found on FRED. |
| Docs | Overview `https://www.census.gov/retail/mrts/www/statedata/msrs_overview.pdf` (366,222 bytes); technical documentation `https://www.census.gov/retail/mrts/www/statedata/msrs_technical_documentation.pdf` (464,458 bytes). (The older guessed path `…/retail/marts/www/data/pdf/marts_current.pdf` returns 404 — do not use it.) |
| Rate limits | None published. Polite use: 2–3 downloads, seconds apart. |

### 3.5 Raw-data decision (FIXED — planner's decision, brief §5 conflict 6)

The state files are **1,255,380 bytes each — just over the portfolio's
1 MB-per-file guideline** for committed raw data. Decision, following the
Day 32 precedent (raw cache git-ignored, processed committed) and the
portfolio data-commit rule (small raw committed; anything larger
git-ignored and regenerated):

- **The five nClimDiv state files (tmax, pcpn, tmpc + two normals,
  ~1.25 MB each) are NOT committed.** They live in `data/raw/` as a
  **git-ignored local build cache** (`data/raw/climdiv-*`), re-downloaded
  at build time. This design **avoids needing a named Day-33 exemption
  in `agents/orchestrator.py`** — no exemption is requested.
- **The extracted weather subset IS committed** as
  `data/processed/weather_monthly.csv` — national + California rows only
  (tmax + pcpn, monthly, 1895–2026, ~800 rows, < 100 KB). It is the
  provenance record for the weather side, and the offline rebuild reads
  it instead of the raw files (§3.9).
- **The three FRED CSVs (RSXFS, MSRSCATOTAL, MSRSCA445, MSRSCA448 —
  four files, each < 10 KB) ARE committed** under `data/raw/` as the
  provenance record for the sales side (they are far under the 1 MB
  guideline; total committed raw < 40 KB).
- **Total committed data budget: < 1 MB for the whole day folder**
  (raw FRED CSVs + all processed CSVs). The `.gitignore` must ignore
  `data/raw/climdiv-*` and `data/raw/*_synthetic.json` but must NOT
  exclude `data/` or the committed FRED CSVs (Day 1 lesson d — diff
  `.gitignore` against §5.17 before sign-off).
- The `data_source.json` record notes the raw-file sizes and the
  git-ignore decision, so a reviewer can see why the 1.25 MB files are
  absent from the repo.

### 3.6 Committed data files and expected sizes (FIXED)

| File | Expected size | Notes |
|---|---|---|
| `data/raw/fred_rsxfs.csv` | ~8 KB | Committed. RSXFS, 1992-01 – 2026-10, as downloaded (DATE, RSXFS) |
| `data/raw/fred_msrscatotal.csv` | ~2 KB | Committed. MSRSCATOTAL, 2019-01 – 2026-08 |
| `data/raw/fred_msrsca445.csv` | ~2 KB | Committed. MSRSCA445 (food & beverage), 2019-01 – 2026-08 |
| `data/raw/fred_msrsca448.csv` | ~2 KB | Committed. MSRSCA448 (clothing), 2019-01 – 2026-08 |
| `data/processed/weather_monthly.csv` | < 100 KB | National (110) + California (004) monthly tmax, pcpn, tmax anomaly, pcpn anomaly, YoY change in tmax, YoY change in pcpn; 1895–2026 (~800 rows). The extracted subset (§3.5). |
| `data/processed/sales_monthly.csv` | < 30 KB | RSXFS level + MoM % + YoY % (1992–2026); MSRSCATOTAL / 445 / 448 YoY % (2019–2026). One row per series × month. |
| `data/processed/national_pair.csv` | < 50 KB | Joined national pair, 1992-01 – 2026-10 (406 rows): year-month, tmax anomaly, pcpn anomaly, YoY weather changes, RSXFS MoM %, RSXFS YoY %, pandemic flag, hot/cold/wet/dry flags |
| `data/processed/california_pair.csv` | < 15 KB | Joined California pair, 2019-01 – 2026-08 (92 rows): same columns, sales = MSRSCATOTAL YoY % (+ subsector YoY % columns) |
| `data/processed/association_summary.csv` | < 10 KB | **Master results table.** One row per (pair, weather variable, window, lag): r, 95% CI, n, Spearman ρ; plus flag-comparison rows (flag, n flagged, mean sales flagged vs unflagged, difference, 95% CI) and the decision-chart bar outcome per pair |
| `data/processed/extreme_months.csv` | < 10 KB | 10 hottest + 10 coldest + 10 wettest months per pair with the sales figure alongside (brief §2) |
| `data/processed/subsector_correlations.csv` | < 5 KB | California: same-month r + 95% CI + n for total vs 445 vs 448, for tmax and pcpn (YoY-change weather), full + ex-pandemic windows |
| `data/processed/baseline_benchmark.csv` | < 5 KB | Seasonal-naive benchmark per pair: MAE, RMSE, n, window, labelled "naive benchmark, not a model" |
| **Total committed data** | **< 1 MB** | Well under the 5 MB per-day-folder rule |

### 3.7 Data rules

- **Small data committed:** per §3.6. `.gitignore` must NOT exclude
  `data/` itself (Day 1 lesson d) — only `data/raw/climdiv-*` and the
  synthetic fallback (§3.8).
- **`data_source.json` is the fetch record:** source, file URLs, procdate
  vintage, access date, windows (national 1992-01 – 2026-10; California
  2019-01 – 2026-08), rows fetched / parsed / kept per source, join
  counts (matched, dropped months with the list), normals reference used
  (1991–2020 files, or the fallback calendar-month mean if the normals
  file was missing), pandemic window, no-pooling note, raw-file sizes +
  the §3.5 git-ignore decision, `synthetic` (bool), `seed` (42 or null),
  attribution, fetch mode/retries/duration. It is written by the live /
  synthetic fetch only — **offline rebuilds must NOT clobber it** (§3.9).
- **No credentials anywhere.** No API key is used; none may appear in code,
  data, docs, or tests.

### 3.8 Synthetic fallback (verbatim parameters from brief §4)

If a live download fails after 3 retries, the coder switches to a
**labelled-synthetic** dataset — never silent, never presented as real:

- **Seed:** 42. **Window:** monthly **2019-01 – 2026-08, California only**
  (92 months). **Schema (identical to the joined live frame):**
  year-month, tmax anomaly, pcpn anomaly, sales YoY %.
- **Generation (brief §4 ranges):** tmax anomaly ~ normal(0, 2.5 °F),
  pcpn anomaly ~ normal(0, 1.0 in), sales YoY % =
  2.0 + 0.8 × tmax-anomaly + noise normal(0, 2.0), clipped to −15…+15%.
  The national pair is **not** synthesised — the fallback covers the
  California pair only, and the README/dashboard/notebook must say the
  national analysis is absent in synthetic mode (a synthetic national
  series would be invented data at the headline grain).
- **Labelling (mandatory):** files `data/raw/*_synthetic.json`
  (git-ignored); `data_source.json` records `synthetic: true, seed: 42`;
  README, dashboard and notebook all carry a visible "SYNTHETIC — live
  NOAA/FRED feeds unavailable" banner, and every chart says "synthetic
  sales — illustrative only". Synthetic output must never overwrite a
  live raw file.

### 3.9 Offline reproducibility (Day 26 CI-flake lessons — apply from the start)

- `python src/data_pipeline.py --offline` (alias `--use-cache`) rebuilds
  ALL processed files from the committed `data/raw/fred_*.csv` +
  `data/processed/weather_monthly.csv` with **no network**, and must
  reproduce the processed files **byte-identically, or
  tolerance-identically where justified** (floating-point CSVs: compare
  with an absolute tolerance, e.g. `1e-6`, and document the tolerance in
  the test; never claim byte-identity for a file that cannot be
  byte-identical). Offline mode does NOT re-download nClimDiv / FRED and
  does NOT re-parse the raw fixed-width files — it reads the committed
  weather subset + FRED CSVs (which already carry the resolved metrics).
  It DOES recompute the joins, anomalies (from the committed anomaly
  columns — the 1991–2020 normals are read from
  `weather_monthly.csv`, not re-derived offline), correlations, lags,
  flags, subsector contrasts and the baseline benchmark. Document that
  limit in `data/README.md`.
- **Version-stamp test stamps a DIFFERENT version from the file's own** —
  the test operates on a tmp copy of `data_source.json` and stamps a
  version string different from the file's recorded version, asserting
  the stamp lands; it never rewrites `data/data_source.json` in place.
- Offline mode must not rewrite `data_source.json` (it records the fetch;
  a rebuild is not a fetch). If the pipeline writes it at all in offline
  mode, it must write identical content.

### 3.10 Fallback weather — Open-Meteo (brief §1d, fallback only)

If nClimDiv is unreachable after 3 retries, the coder may use the
Open-Meteo Archive API (keyless, verified HTTP 200, 2026-12-10) for a
**city-level** (Los Angeles) daily series, aggregated to monthly. This
changes the grain: the national pair is dropped, the California pair is
rebuilt at city-monthly level, and the README/dashboard must say the
weather is a single-city proxy, not the state average. Prefer nClimDiv;
this is a fallback only — and it is a **different fallback from the
synthetic route** (§3.8): use Open-Meteo first if it is reachable (real
weather), synthetic only if both live sources fail. Record which route
was taken in `data_source.json`.

## 4. File tree (exact — mirrors Day 32)

```
day-33-weather-impact-on-business-sales/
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
│   │   ├── fred_rsxfs.csv
│   │   ├── fred_msrscatotal.csv
│   │   ├── fred_msrsca445.csv
│   │   ├── fred_msrsca448.csv
│   │   ├── climdiv-tmaxst-v1.0.0-<procdate>      (git-ignored cache)
│   │   ├── climdiv-pcpnst-v1.0.0-<procdate>      (git-ignored cache)
│   │   ├── climdiv-tmpcst-v1.0.0-<procdate>      (git-ignored cache)
│   │   ├── climdiv-norm-tmaxst-v1.0.0-<procdate> (git-ignored cache)
│   │   └── climdiv-norm-pcpnst-v1.0.0-<procdate> (git-ignored cache)
│   └── processed/
│       ├── weather_monthly.csv
│       ├── sales_monthly.csv
│       ├── national_pair.csv
│       ├── california_pair.csv
│       ├── association_summary.csv
│       ├── extreme_months.csv
│       ├── subsector_correlations.csv
│       └── baseline_benchmark.csv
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
│       ├── 01_decision_chart.png
│       ├── 02_anomaly_vs_sales.png
│       ├── 03_lag_correlations.png
│       ├── 04_time_series.png
│       └── 05_subsector_contrast.png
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
  `requirements.txt`); keep it, as on Day 31/32.
- Raw filenames are FIXED by this plan (§11.6) except the procdate, which
  is read live from `procdate.txt` — never hard-coded. The synthetic
  files, if used, are `data/raw/*_synthetic.json` (git-ignored). Raw
  nClimDiv files are a local build cache only — git-ignored, never
  pushed (§3.5). The four FRED CSVs ARE committed.
- Exactly **5 charts** (§6). CI accepts 2+; this day ships 5.
- No extra files beyond this tree without a plan change. No `sql_queries.py`
  module (no SQL skill in the roadmap entry — §11.7); no `geo.py` /
  `gis.py` module (no county map this day — §2.1). The join/association
  logic is pandas-only and is covered by `tests/test_pipeline.py`.

## 5. Per-file responsibilities and function signatures

All `src/` functions are fully type-annotated (mypy strict-by-default,
`disallow_untyped_defs = true`; test functions at least `-> None`, helpers
fully typed). `src/` is a package (`src/__init__.py`); mypy runs from inside
the day folder — `(cd <day> && python -m mypy src tests)` — never from inside
`src/`, never with `mypy_path = "src"` (AGENTS.md tooling note).

### 5.1 `src/data_pipeline.py` — download, parse, fetch, join, associate, persist

Owns the procdate read, the nClimDiv downloads + fixed-width parse (state
layout), the normals read, the FRED downloads, all anomaly / MoM / YoY /
lag / flag / subsector / baseline computations, the synthetic fallback,
and the offline rebuild. CLI:
`python src/data_pipeline.py [--offline | --use-cache] [--synthetic]`
(default = live download). `--offline`/`--use-cache` = rebuild from
committed `data/raw/fred_*.csv` + `data/processed/weather_monthly.csv`
with no network (§3.9). `--synthetic` = force the labelled synthetic
fallback (for testing the fallback path only).

```python
BASE_URL: str  # "https://www.ncei.noaa.gov/monitoring-content/data/us/climdiv/monthly/current/"
FRED_URL: str  # "https://fred.stlouisfed.org/graph/fredgraph.csv?id={series}"
TIMEOUT_SECONDS: int  # 60
MAX_ATTEMPTS: int  # 3
NATIONAL_AREA: str  # "110"
CALIFORNIA_AREA: str  # "004"
ELEMENT_TMAX: str  # "27"
ELEMENT_PCPN: str  # "01"
ELEMENT_TMPC: str  # "02"
MISSING_TEMP: float  # -99.90
MISSING_PCPN: float  # -9.99
PANDEMIC_START: str  # "2020-01"
PANDEMIC_END: str  # "2021-12"
HOT_THRESHOLD_F: float  # 2.0   (anomaly >= +2 °F)
COLD_THRESHOLD_F: float  # -2.0  (anomaly <= -2 °F)
WET_THRESHOLD_IN: float  # 1.0   (anomaly >= +1 in)
DRY_THRESHOLD_IN: float  # -1.0  (anomaly <= -1 in)
LAGS: tuple[int, ...]  # (-2, -1, 0, 1, 2)
SIGNAL_BAR_R: float  # 0.3  (§2.3)

def read_procdate(base_url: str = BASE_URL) -> str: ...  # strip() the txt body; validate ^\d{8}$
def download_file(url: str, dest: Path) -> Path: ...  # one request, timeout, 3 attempts, backoff
def parse_nclimdiv_state(path: Path, element: str) -> pd.DataFrame: ...  # read_fwf widths [4,2,4]+[7]*12; element at chars 5-6, year chars 7-10; missing -> NaN; cols area, year, m01..m12; validates element code, drops other elements
def parse_normals(path: Path, element: str) -> pd.DataFrame: ...  # same layout; 1991-2020 calendar-month normals per area
def extract_areas(frame: pd.DataFrame, areas: list[str]) -> pd.DataFrame: ...  # keep 110 + 004 only; long format year-month rows
def compute_anomalies(monthly: pd.DataFrame, normals: pd.DataFrame) -> pd.DataFrame: ...  # monthly value - calendar-month normal; YoY change columns
def fetch_fred(series: str, dest: Path) -> pd.DataFrame: ...  # keyless fredgraph.csv; cols date, value
def build_sales(sales_frames: dict[str, pd.DataFrame]) -> pd.DataFrame: ...  # RSXFS MoM % + YoY %; MSRS YoY % as published -> sales_monthly.csv rows
def join_pair(weather: pd.DataFrame, sales: pd.DataFrame, area: str) -> pd.DataFrame: ...  # year-month inner join; pandemic flag; hot/cold/wet/dry flags; reports dropped months
def pearson_ci(x: pd.Series, y: pd.Series) -> tuple[float, float, float, int]: ...  # r, CI low, CI high, n (Fisher z, numpy only)
def spearman_rho(x: pd.Series, y: pd.Series) -> float: ...  # rank correlation via pandas rank + Pearson of ranks
def lag_correlations(pair: pd.DataFrame, weather_col: str, sales_col: str) -> pd.DataFrame: ...  # r + CI + n per lag in LAGS, full + ex-pandemic windows
def flag_comparison(pair: pd.DataFrame, flag_col: str, sales_col: str) -> dict[str, float]: ...  # mean flagged vs unflagged, diff, Welch 95% CI, n flagged
def build_association_summary(national: pd.DataFrame, california: pd.DataFrame) -> pd.DataFrame: ...  # all correlations + flag rows -> association_summary.csv
def build_extreme_months(national: pd.DataFrame, california: pd.DataFrame) -> pd.DataFrame: ...  # 10 hottest / coldest / wettest per pair with sales alongside
def build_subsector(sales: pd.DataFrame, weather: pd.DataFrame) -> pd.DataFrame: ...  # CA total vs 445 vs 448 correlations -> subsector_correlations.csv
def seasonal_naive_baseline(pair: pd.DataFrame, sales_col: str) -> dict[str, float]: ...  # MAE/RMSE of the naive benchmark, ex-pandemic months only
def generate_synthetic(seed: int = 42) -> pd.DataFrame: ...  # §3.8, California 2019-01-2026-08 only
def write_data_source(path: Path, record: dict[str, Any]) -> None: ...
def main(argv: list[str] | None = None) -> int: ...
```

Rules: one request at a time; timeout ≥ 60 s; exponential backoff, max 3
attempts per file/series; stop condition §3.2/§3.3 (non-200 after 3 attempts
→ Open-Meteo fallback §3.10, then synthetic fallback §3.8).
`parse_nclimdiv_state` must validate the element code and the 4-digit year
(§3.2) and drop any other element rows rather than silently mixing them.
`join_pair` logs the dropped months (missing either side) — the pipeline
reports them in `data_source.json` and `data/README.md`. `build_association_summary`
computes every row twice (full window + ex-pandemic window) and records
which window each row belongs to. No function may pool the two pairs.

### 5.2 `src/make_charts.py` — the 5 charts (§6)

```python
def chart_decision_chart(summary: pd.DataFrame, out: Path) -> Path: ...
def chart_anomaly_vs_sales(national: pd.DataFrame, california: pd.DataFrame, out: Path) -> Path: ...
def chart_lag_correlations(summary: pd.DataFrame, out: Path) -> Path: ...
def chart_time_series(national: pd.DataFrame, california: pd.DataFrame, out: Path) -> Path: ...
def chart_subsector_contrast(subsector: pd.DataFrame, out: Path) -> Path: ...
def make_all_charts(processed_dir: Path, charts_dir: Path) -> list[Path]: ...
```

All charts: matplotlib, labelled axes, units in °F / inches / % / $M,
title + source line ("NOAA nClimDiv + U.S. Census via FRED"), legible at
README width (≥ 1000 px wide, no clipped labels). Every chart carries the
association wording ("associated with", never causal) and, where a
California number appears, the MSRS experimental-product caveat in short
form. `make_all_charts` reads only `data/processed/*.csv` and writes
exactly the 5 files in §6. **No map, no GeoPandas, no Plotly geo**
(§2.1) — all 5 charts are matplotlib.

### 5.3 `src/app.py` — Streamlit dashboard

Reads ONLY `data/processed/*.csv` and `outputs/charts/*.png`; never calls
a live NOAA/FRED server. Sections, in order: (1) title + attribution
(§2.5) (+ synthetic banner if `data_source.json` says `synthetic: true`;
+ "no national pair in synthetic mode" note if applicable); (2) KPI row
(national r for tmax anomaly vs RSXFS MoM %, California r for tmax YoY
change vs MSRS YoY %, months analysed per pair, decision-chart verdict
per pair); (3) decision chart (chart 01) + the signal bar printed
(|r| ≥ 0.3 and CI excludes 0, ex-pandemic window); (4) anomaly-vs-sales
scatter (chart 02) + lag chart (chart 03), with the two pairs in separate
panels and the placebo direction labelled; (5) time-series chart
(chart 04) with the pandemic window shaded + subsector contrast
(chart 05) with the MSRS caveat; (6) pair explorer: pair selector
(national / California), weather variable selector, lag selector,
showing r, 95% CI, n and Spearman ρ from `association_summary.csv`,
plus the extreme-months table; (7) methodology + limitations footer
(anomaly definition + 1991–2020 normals, seasonality handling per pair,
no-pooling rule, pandemic handling, MSRS experimental caveat, RSXFS
revision caveat, "association, not causation" wording, naive-benchmark
label). Must render without error on the smoke gate (§7).

### 5.4 `src/__init__.py` — package marker

Empty (docstring only), as on Day 31/32. Makes `src.*` imports canonical
for mypy/pytest.

### 5.5 `tests/conftest.py` — sys.path bootstrap + fixtures

Adds the day folder to `sys.path` so `src.*` imports resolve when pytest
runs from the repo root too (Day 17 fix). Provides small seeded synthetic
fixtures (test-only, clearly labelled synthetic, never written to `data/`):
a hand-built fixed-width nClimDiv state sample (areas 110 + 004, elements
27 + 01 + a wrong-element row to be dropped, a `-99.90`/`-9.99` month),
a ~60-row monthly frame with known anomalies and sales values (including
a pandemic-window month and a missing month), a tmp `data_source.json`
fixture, and a tiny known-correlation frame (r computable by hand).
All fixtures typed.

### 5.6 `tests/test_pipeline.py` — parsing + association correctness

Tests: `parse_nclimdiv_state` on the hand-built fixed-width sample
(element 27 kept, other elements dropped, −99.90/−9.99 → NaN, year parsed
from chars 7–10, area codes 110/004 kept); `compute_anomalies` against
hand-computed calendar-month normals; `pearson_ci` against a
hand-computed r and Fisher-z CI on the known-correlation fixture;
`spearman_rho` on a perfectly monotonic fixture (ρ = 1.0);
`lag_correlations` lag convention (lag −1 = weather leads, lag +1 =
placebo) on a fixture where the signal sits at lag −1;
`flag_comparison` difference of means + Welch CI on a hand-computed
fixture; `join_pair` drops a month missing on either side and counts it,
and sets the pandemic flag for 2020-01 – 2021-12; `seasonal_naive_baseline`
MAE/RMSE on a hand-computed series; synthetic generator determinism
(seed 42 → identical frame twice) and ranges within the brief's
parameters (tmax anomaly sd ≈ 2.5, sales clipped to −15…+15%);
**no-pooling test**: `build_association_summary` never emits a row whose
`pair` is anything other than `national` or `california`, and the two
pairs' n values differ as expected (406 vs 92 in live data — the test
asserts the fixture pair n values, not the live counts).

### 5.7 `tests/test_make_charts.py` — charts exist and are real images

Tests: `make_all_charts` on fixture processed CSVs produces exactly the
5 files in §6, each a non-empty valid PNG (header check + size > 10 KB);
chart functions handle an empty/low-n input without crashing; the
decision chart renders the "no signal strong enough to plan on" wording
when the fixture correlations are below the signal bar.

### 5.8 `tests/test_smoke.py` — README embeds, no secrets, provenance, language

Tests (mirror Day 31/32's smoke tests): README Visuals section embeds all
5 chart images (`outputs/charts/<name>`) AND `screenshots/dashboard.png`,
and those files exist; README + dashboard carry all three attribution
lines (§2.5), the "association, not causation" wording, the MSRS
experimental caveat, and the pandemic-handling note;
`data/README.md` documents the source, windows, join/dropped months,
normals reference, the §3.5 raw-data decision, and the offline-rebuild
limit; **causal-language grep**: the words "caused", "causes", "drives
sales", "effect of weather on sales" do not appear anywhere in the day
folder except in a sentence that explicitly negates them (the test
allows the single approved negation sentence in README + insights +
notebook); no secrets anywhere in the day folder (same secret patterns
as Day 31/32: AWS keys, `sk-`, `ghp_`, `github_pat_`, `api_key = "..."`,
`password = "..."`, private-key headers) — excluding `.venv`,
`__pycache__`.

### 5.9 `tests/test_offline.py` — offline reproducibility (Day 26 lessons)

Tests: `--offline` rebuild from committed `data/raw/fred_*.csv` +
`data/processed/weather_monthly.csv` reproduces processed CSVs
byte-identically or tolerance-identically (tolerance documented in the
test; correlation/CI columns tolerance-based); offline run does **not**
clobber `data_source.json` (hash before/after identical); the
version-stamp test stamps a **DIFFERENT version from the file's own**
on a tmp copy and asserts it lands.

### 5.10 `notebooks/analysis.ipynb` — narrative analysis

Runs top-to-bottom with `nbconvert --execute`, exit 0, 0 error cells.
Resolves the project root from the notebook file's own location
(`_find_root()` checking for `data/processed/national_pair.csv`); never
from `Path.cwd()` alone (Day 1 lesson e). Contents: load both joined
pairs → recompute the headline Pearson r + Fisher CI from the pair CSVs
(independent check of the pipeline) → lag table + placebo read → flag
comparisons (hot/cold/wet/dry) → subsector contrast → extreme-month case
table → seasonal-naive baseline read → decision-chart verdict per pair
(including the null-result wording if the bar is not cleared) →
limitations + attribution. Every finding quoted in
`outputs/insights_summary.md` must be traceable to a cell output. The
notebook states the seasonality choice for the California pair (§2.2)
and the no-pooling rule.

### 5.11 `data/README.md` — provenance

Source, file URLs used, procdate vintage + fetch date, windows
(national 1992-01 – 2026-10, 406 months; California 2019-01 – 2026-08,
92 months), row counts (measured: nClimDiv rows parsed, areas kept,
FRED rows per series, joined months per pair, dropped months listed),
the normals reference (1991–2020 files, or the fallback if used), the
seasonality handling per pair, the no-pooling rule, the pandemic window
+ ex-pandemic reporting, the §3.5 raw-data decision (1.25 MB state
files git-ignored, FRED CSVs + extracted weather subset committed,
total committed data < 1 MB), the Census API / EPA AirData / CDO /
GHCN non-use notes (one paragraph each, with the probe evidence), the
MSRS experimental caveat, the RSXFS revision caveat, the synthetic-fallback
parameters, the Open-Meteo fallback note, the offline-rebuild limit
(§3.9), and all three attribution lines.

### 5.12 `data/data_source.json` — fetch record (written by the pipeline)

Fields: `source` ("NOAA nClimDiv + U.S. Census via FRED (RSXFS, MSRS)"),
`procdate`, `tmax_url`, `pcpn_url`, `tmpc_url`, `normals_tmax_url`,
`normals_pcpn_url`, `fred_series` (RSXFS, MSRSCATOTAL, MSRSCA445,
MSRSCA448 with their URLs), `access_date`, `window_national`
("1992-01 – 2026-10"), `window_california` ("2019-01 – 2026-08"),
`normals_reference` ("1991–2020" or the fallback used),
`rows_parsed_tmax`, `rows_parsed_pcpn`, `rows_fetched_fred` (per series),
`months_joined_national`, `months_joined_california`,
`months_dropped` (list per pair), `pandemic_window` ("2020-01 – 2021-12"),
`raw_file_sizes_bytes` (per nClimDiv file, measured),
`raw_data_decision` (§3.5 summary), `synthetic` (bool), `seed` (42 or
null), `fallback_route` ("live" / "open-meteo" / "synthetic"),
`attribution` (all three lines), `fetch` (mode, requests, retries,
duration). Row counts are MEASURED, never the brief's estimates.

### 5.13 `outputs/insights_summary.md` — findings

3+ findings + 1 actionable recommendation, every number verified against
the committed CSVs (optimizer/publisher re-check; never recompute from
scratch). Structure: headline (strongest association found, or the null
result, with r + CI + n per pair), finding 1 (national pair — same-month
and lagged correlations, full vs ex-pandemic), finding 2 (California
pair — sales growth vs weather change, subsector contrast), finding 3
(flag comparisons — what hot/cold/wet/dry months actually looked like,
with the extreme-month cases), finding 4 (seasonal-naive baseline — did
any weather-informed rule beat doing nothing), recommendation (one
concrete retailer action per pair that cleared the signal bar — or, if
neither cleared it, the explicit "no weather signal strong enough to
plan on" recommendation: plan on calendar/season, not on weather
anomalies), limitations (association not causation; MSRS experimental +
~3-month lag; RSXFS revisions; pandemic distortion; two pairs answer
different questions and are not pooled; 92-month California window is
short), methods note (anomaly vs 1991–2020 normals, MoM vs YoY handling,
Fisher-z CIs, lag convention, signal bar).

### 5.14 `README.md` — day README

Title, problem, audience, setup (`python -m venv .venv`, `pip install -r
requirements.txt`), how to run the pipeline (live / `--offline` /
`--synthetic`), how to run the dashboard (`streamlit run src/app.py`),
**Visuals section embedding all 5 chart images** (at build time — the
coder writes the embeds, the smoke test asserts them) + the dashboard
screenshot, sample outputs (association table excerpt), all three
attribution lines, the "association, not causation" wording, the MSRS
experimental caveat, the pandemic-handling note, the no-pooling note,
limitations, and the coverage figure (30 — §7). **Sector label for the
root README row: "Climate & Environment"** (Day 31/32 precedent).

### 5.15 `requirements.txt` — pinned dependencies

Pinned `==` versions, verified in the build venv by the coder (target pins
below, taken from Day 32's verified pins — the coder confirms each in the
Day 33 venv and records the verified set; no new runtime dependency without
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
pinned for stack consistency with Day 31/32; no chart imports it — all
charts are matplotlib, §5.2. No kaleido.) Dev tools (ruff, black, mypy)
are pinned once in the portfolio-root `requirements-dev.txt`, shared by
all days.

### 5.16 `pyproject.toml` — strict mypy + coverage threshold 30

Mirror Day 32's config verbatim: ruff line-length 88, target py312; black
line-length 88; pytest `testpaths = ["tests"]`; coverage `source = ["src"]`,
`show_missing = true`; mypy `python_version = "3.12"`,
`ignore_missing_imports = true`, `check_untyped_defs = true`,
`disallow_untyped_defs = true`, `warn_return_any = true`,
`warn_unused_ignores = true`, `show_error_codes = true`.
**Coverage threshold is 30** — stated identically (verbatim "30") in this
plan (§7/§8), the day README, and the test report. ONE measured figure,
pinned verbatim everywhere; CI enforces `--cov-fail-under=30`.

### 5.17 `.gitignore` — standard list (mirror Day 32, plus the nClimDiv cache)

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
# Raw nClimDiv state files (~1.25 MB each) are a local build cache —
# re-downloaded, never committed (§3.5); the small FRED CSVs ARE committed
data/raw/climdiv-*
# Synthetic fallback output is never committed; committed data/processed/*.csv IS committed
data/raw/*_synthetic.json
.coverage
.mypy_cache/
.ruff_cache/
```

Must NOT exclude `data/` or `data/raw/fred_*.csv` (Day 1 lesson d). Diff
`.gitignore` against this list before sign-off. **Note for the publisher:**
no named Day-33 exemption in `agents/orchestrator.py` is needed — the
§3.5 design keeps every committed file under 1 MB and total committed
data under 1 MB, so the validator's data-size rule passes as written.
If the validator still trips (e.g. a raw file lands in the tree by
mistake), the fix is to remove the file, not to add an exemption.

### 5.18 `.pre-commit-config.yaml` — scaffold copy

Copied from the orchestrator scaffold (same content as the portfolio root):
ruff v0.17.4, black 26.10.1, local orchestrator-validate hook. Notebooks
excluded from the ruff hook (CI lints `src/` + `tests/` only).

## 6. Charts (exactly 5 — CI accepts 2+)

| # | File | Content |
|---|---|---|
| 1 | `outputs/charts/01_decision_chart.png` | **THE decision chart (roadmap deliverable).** One page, two panels (national / California, never pooled): for each weather flag (hot, cold, wet, dry) the mean sales-measure difference vs unflagged months with its 95% CI, the same-month r with CI, and the suggested retailer action — or the plain "no weather signal strong enough to plan on" verdict where the bar (§2.3) is not cleared. The signal bar itself is printed on the chart. Association-based planning guidance, labelled as such. |
| 2 | `outputs/charts/02_anomaly_vs_sales.png` | Scatter: x = tmax anomaly (°F), y = sales measure, one dot per month, two panels (national: RSXFS MoM %; California: MSRS YoY %) with r, 95% CI and n annotated per panel; pandemic months shown in a different colour. A second row (or second figure panel) repeats it for pcpn anomaly if legible. |
| 3 | `outputs/charts/03_lag_correlations.png` | Lag profile: r vs lag (−2…+2) for tmax and pcpn, both pairs (separate series, labelled), with 95% CI whiskers; the placebo direction (lag +1/+2, sales leading weather) shaded and labelled "placebo — a nonzero value here flags an artefact". Ex-pandemic window. |
| 4 | `outputs/charts/04_time_series.png` | Dual-axis time series: national RSXFS MoM % and tmax anomaly, 1992–2026, with the pandemic window (2020-01 – 2021-12) shaded; second panel: California MSRS YoY % and YoY tmax change, 2019–2026, same shading. Shows the raw co-movement the correlations summarise. |
| 5 | `outputs/charts/05_subsector_contrast.png` | Grouped bars: same-month r (with 95% CI whiskers) for California total vs food & beverage (445) vs clothing (448), for tmax YoY change and pcpn YoY change; ex-pandemic window; MSRS experimental-product caveat printed on the chart. |

All 5 are embedded in the day README Visuals section at build time (§5.14);
the smoke test asserts every embed (§5.8). Chart titles carry the windows;
axes are labelled with units (°F, inches, %, $M). No chart pools the two
pairs into one number.

## 7. Quality gates (all must pass before the tester starts)

- **venv:** coder hands off with a working `.venv` with pinned deps
  installed (tester provisions nothing; a missing venv = "blocked: no venv").
- **Lint/format:** `black --check src tests` and `ruff check src tests`
  clean (line length 88).
- **Types:** `python -m mypy src tests` run from INSIDE the day folder,
  strict-by-default, every `src` function annotated, no errors.
- **Tests:** `pytest --cov=src --cov-fail-under=30` passes; **≥ 25 tests
  passing** (Day 32 achieved 29+); coverage **≥ 30** (ONE measured figure,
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
- **Manual validation:** one metric (e.g. one month's tmax anomaly
  recomputed from the normals file, or one pair's Pearson r recomputed
  from `national_pair.csv` by hand) recomputed by hand from the committed
  CSVs and recorded in `test_report.md` with the exact numbers.
- **Frozen-tree check (publisher, immediately before pushing):** re-verify
  every file the READMEs reference exists on disk — charts, screenshots,
  CSVs — **INCLUDING `data/processed/` and the committed
  `data/raw/fred_*.csv`** (every file tests/pipeline/dashboard read).
  The git-ignored raw nClimDiv files and synthetic files are NOT part of
  the pushed tree and must NOT be listed as required push assets. A
  missing asset blocks the push.

## 8. Success criteria checklist (from the roadmap — all must pass)

- [ ] Problem statement + audience written (README)
- [ ] Data provenance documented (data/README.md)
- [ ] 2+ labelled charts produced (this day: exactly 5, §6)
- [ ] 3 findings + 1 actionable recommendation (outputs/insights_summary.md)
- [ ] README with setup instructions, sample outputs, limitations, "association, not causation" wording, MSRS caveat, pandemic note, no-pooling note (also on dashboard, notebook, insights)
- [ ] No credentials in the repo; no huge files committed (total committed data < 1 MB; raw nClimDiv state files + synthetic git-ignored; no Day-33 validator exemption needed)
- [ ] One metric manually validated and recorded (test_report.md)
- [ ] Pipeline runs end-to-end from a clean checkout (`--offline` from committed FRED CSVs + weather subset)
- [ ] Notebook runs top-to-bottom without errors (nbconvert exit 0, 0 error cells)
- [ ] Weather-sales impact notebook delivered (notebooks/analysis.ipynb)
- [ ] Decision chart delivered (chart 01, two panels, signal bar printed, null-result wording where the bar is not cleared)
- [ ] National pair delivered (RSXFS ↔ nClimDiv 110, 406 months, MoM % vs anomaly)
- [ ] California pair delivered (MSRS ↔ nClimDiv 004, 92 months, YoY % vs YoY weather change) with subsector contrast (445 + 448)
- [ ] Lag + placebo analysis delivered (chart 03, lags −2…+2, both pairs)
- [ ] Extreme-month case table delivered (extreme_months.csv, 10 hottest/coldest/wettest per pair)
- [ ] Seasonal-naive baseline benchmark delivered, labelled "naive benchmark, not a model" (baseline_benchmark.csv)
- [ ] Pandemic handling delivered (2020-01 – 2021-12 flagged; every headline figure reported full + ex-pandemic; decision chart uses ex-pandemic)
- [ ] No-pooling rule honoured (no combined national + California number anywhere; smoke test asserts it)
- [ ] Coverage ≥ 30 (ONE figure, pinned verbatim everywhere)
- [ ] Streamlit smoke passed on a fresh port 8502+ with real screenshot (screenshots/dashboard.png)
- [ ] Orchestrator validate 11/11 from inside the day folder
- [ ] Frozen-tree check passed immediately before push, including data/processed/ and committed data/raw/fred_*.csv (raw nClimDiv cache excluded — git-ignored)

## 9. Risks & mitigations

| Risk | Mitigation |
|---|---|
| Live nClimDiv / FRED down / non-200 after 3 retries | Open-Meteo fallback (§3.10, real weather, city grain, national pair dropped + labelled), then labelled-synthetic fallback (§3.8, seed 42, California only) with mandatory banner; never silent |
| procdate moves monthly / hard-coded vintage goes stale | Coder reads `procdate.txt` at build time (§3.2); vintage recorded in `data_source.json`, never hard-coded |
| Old nClimDiv base 301-redirects | Use the new base (§3.2) or follow redirects; do not hard-code the old path |
| State-file fixed-width parse error (element/year mix-up) | State layout fixed in §3.2 (element chars 5–6, year chars 7–10); validate element code + 4-digit year; drop other elements (§5.1) |
| Normals filename differs at build time | Coder verifies the exact filename from the directory listing; fallback to analysis-window calendar-month mean, recorded in `data_source.json` (§2.3) |
| MSRS experimental / modelled series misread as a survey | Caveat on every California surface (§2.4); national pair is the headline for that reason |
| Pandemic window dominates correlations | Every headline figure reported full + ex-pandemic; decision chart uses ex-pandemic (§2.3–2.4) |
| Two pairs pooled into one number by mistake | No-pooling rule (§2.4) + dedicated test (§5.6) + separate chart panels (§6) |
| Causal language slips into a chart/README | Association-language rule (§2.4) + causal-phrase grep in the smoke test (§5.8) |
| Null result treated as a failed day | Signal bar + "no weather signal strong enough to plan on" wording are specified in advance (§2.3, §6 chart 01); a null result is a valid finding |
| Committed data over the size rule | Budget in §3.6 (< 1 MB total); nClimDiv state files git-ignored (§3.5); no validator exemption needed |
| CSV float-comparison flake (Day 26) | Tolerance-based comparison for processed CSVs (§3.9) |
| Version-stamp test clobbering the real record (Day 26) | Stamp a DIFFERENT version on a tmp copy; never rewrite `data/data_source.json` in place (§3.9) |
| Notebook cwd trap (Day 1 lesson e) | `_find_root()` from the notebook file's location (§5.10) |
| Screenshot/port collision (Day 1 lessons b–c) | Fresh port 8502+, kill server, verify port free (§7) |
| Temptation to add an ML forecast / causal model | Forbidden (§2.1): descriptive associations only; seasonal-naive baseline is a labelled benchmark, not a model |

## 10. Build order

1. Coder: venv + pinned deps → `src/data_pipeline.py` (procdate read,
   nClimDiv downloads + state-layout parse, normals read, FRED downloads)
   → verify `data/raw/` cache + committed FRED CSVs + `data_source.json` +
   processed CSVs within budget (§3.6) → joins + anomalies + correlations
   + lags + flags + subsector + baseline.
2. `src/make_charts.py` → 5 charts → README Visuals embeds.
3. `notebooks/analysis.ipynb` → `outputs/insights_summary.md` (numbers
   from the committed CSVs only).
4. `src/app.py` → smoke gate (fresh port 8502+, real screenshot).
5. `tests/` (conftest bootstrap first) → black/ruff → mypy from inside
   the day folder → pytest with coverage ≥ 30 (≥ 25 tests) → nbconvert →
   orchestrator validate 11/11 → handoff to tester.
6. Tester → optimizer → publisher (frozen-tree check incl.
   `data/processed/` and committed `data/raw/fred_*.csv`; raw nClimDiv
   cache excluded — git-ignored; no validator exemption needed, §5.17).

## 11. Plan vs brief — differences (plan wins)

1. **Raw-data decision FIXED (§3.5): the 1.25 MB nClimDiv state files are
   NOT committed** (git-ignored build cache); the committed weather
   provenance is the extracted national + California subset in
   `data/processed/weather_monthly.csv`, and the four small FRED CSVs
   ARE committed under `data/raw/`. Total committed data < 1 MB. This
   design **avoids a named Day-33 exemption** in
   `agents/orchestrator.py` — the Day 31/32 exemption route is available
   as a last resort but is not used. The brief left this decision to the
   planner (§5, conflict 6); this is the decision.
2. **Sales measures FIXED (§2.3):** national primary = RSXFS MoM % change
   (not levels); California primary weather variable = YoY change in the
   weather variable (not the anomaly, which is the robustness check). The
   brief offered both options; the plan picks one primary per pair and
   names the other as robustness, so the notebook and decision chart are
   unambiguous.
3. **Anomaly reference FIXED: 1991–2020 normals** from the
   `climdiv-norm-*st` files, with a documented fallback to the
   analysis-window calendar-month mean if a normals file is missing at
   build time (§2.3). The brief named the normals files; the plan fixes
   the fallback.
4. **Subsectors FIXED: both MSRSCA445 (food & beverage) and MSRSCA448
   (clothing)** (§3.4). The brief said "at most two" and named these as
   the most weather-sensitive candidates; the plan picks both.
5. **Signal bar FIXED: |r| ≥ 0.3 AND 95% CI excludes 0, ex-pandemic
   window** (§2.3). The brief proposed the bar; the plan fixes the window
   it is judged on and requires the bar to be printed on the decision
   chart.
6. **Pandemic handling FIXED (§2.3–2.4):** 2020-01 – 2021-12 flagged in
   both pairs; every headline figure reported full + ex-pandemic; the
   decision chart uses ex-pandemic numbers. The brief said "show
   separately (or flag it)"; the plan fixes the exact mechanism.
7. **No-pooling rule FIXED (§2.4)** with a dedicated test (§5.6). The
   brief warned the pairs answer different questions; the plan makes
   non-pooling a tested, named rule.
8. **Causal-language rule FIXED (§2.4)** with a smoke-test grep (§5.8).
   The brief stated the scope; the plan makes the wording enforceable.
9. **Seasonal-naive baseline FIXED (§2.3):** ex-pandemic months excluded
   from the error average; MAE + RMSE per pair; labelled "naive
   benchmark, not a model" on every surface. The brief defined the
   benchmark; the plan fixes the error window and the reporting.
10. **No SQL module.** Day 31 shipped `sql_queries.py` because its roadmap
    listed SQL as a core skill; Day 33's roadmap entry lists no SQL skill
    (core skills: NOAA data, GIS, forecasting, spatial visualization),
    so this plan omits it. The join/association logic is pandas-only.
11. **No county map / GIS module.** The roadmap lists GIS and spatial
    visualization, but only two geographies are analysed (CONUS + one
    state); the GIS skill is satisfied by the area-matched nClimDiv
    geography (area codes 110/004). No choropleth, no GeoJSON, no
    `geo.py` — building a county map for two areas would be scope creep.
12. **Synthetic fallback scope NARROWED (§3.8):** California pair only
    (2019-01 – 2026-08); the national pair is not synthesised. The brief
    gave the generation parameters; the plan fixes the scope so no
    invented data stands at the headline grain.
13. **Open-Meteo fallback ordered (§3.10):** real-weather fallback first,
    synthetic only if both live sources fail. The brief listed Open-Meteo
    as the weather fallback; the plan fixes the order and the grain
    consequences (national pair dropped, city proxy labelled).
14. **Chart count FIXED to exactly 5.** The brief/CI require 2+; this plan
    fixes the 5 named charts in §6 (decision chart, anomaly-vs-sales
    scatter, lag profile, time series, subsector contrast).
15. **Processed file set FIXED (§3.6).** The brief named no processed
    filenames; this plan fixes eight (weather, sales, two joined pairs,
    association summary, extreme months, subsector correlations, baseline
    benchmark) with a < 1 MB total budget, and fixes the offline-rebuild
    contract (§3.9): rebuilds recompute the joins/associations from the
    committed FRED CSVs + the committed weather subset.
16. **No other differences.** Sources, endpoints, metric definitions
    (except the §2.3 additions above), fallback seed/parameters, and
    attribution are copied verbatim from the brief and are NOT changed by
    this plan.
