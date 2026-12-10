# Day 33 — Weather Impact On Business Sales: Research Brief

**Status:** VERIFIED — researcher stage complete, 2026-12-10 (probes run 13:59–14:03 UTC).
**Business question:** How do monthly temperature and rainfall track with retail sales — nationally and in California — so a retailer can plan stock, staffing and promotions around the weather it can already see coming?
**Scope:** Descriptive / associational ONLY (Day 14 lesson). Correlation, lag and seasonal patterns — **no causal claims** ("heat caused sales to rise"), no invented ML model. A labelled seasonal-naive baseline forecast is allowed only as a benchmark (§2). Every chart and number must say what it is: an association between two published series.

## 1. Data sources — verified (one lean pass)

Two geography-matched pairs, both real public data. **No synthetic sales data is needed as the primary source** — see the sales decision in §1c.

### 1a. PRIMARY — Weather: NOAA NCEI nClimDiv, state monthly temperature & precipitation

Same dataset family as Day 32, but the **state files** (`*st`), which also carry the national aggregate row — the grain that matches the sales series.

- **Base URL (NEW — the old path moved):** `https://www.ncei.noaa.gov/monitoring-content/data/us/climdiv/monthly/current/` — the Day 32 base `https://www.ncei.noaa.gov/pub/data/cirs/climdiv/` now returns **HTTP 301** to this location. The coder **must follow redirects (`curl -L`) or use the new base directly**.
- Vintage pointer: `…/current/procdate.txt` — **verified HTTP 200, contents `20261207`** (2026-12-10 probe). The coder must read this file first and build filenames from it; do not hard-code the date.
- Primary files (all **verified HTTP 200, 1,255,380 bytes each, 12,810 rows**):
  - `climdiv-tmaxst-v1.0.0-20261207` — monthly mean daily maximum temperature, °F
  - `climdiv-pcpnst-v1.0.0-20261207` — monthly total precipitation, inches
  - `climdiv-tmpcst-v1.0.0-20261207` — monthly mean temperature, °F (optional context)
  - Filename pattern: `climdiv-<elem>st-v1.0.0-<procdate>` (no extension).
- Format (confirmed from the official state readme, §1a docs): fixed-width text, one row per area × year. **STATE-CODE chars 1–3, DIVISION-NUMBER char 4 (= 0), ELEMENT-CODE chars 5–6, YEAR chars 7–10, then 12 monthly values, each 7 chars wide starting at char 11.** Element codes: **01 = precipitation, 02 = average temperature, 27 = maximum temperature, 28 = minimum temperature, 25 = heating degree days, 26 = cooling degree days** (plus Palmer/SPI indices 05–08, 71–77). Parse with `pandas.read_fwf(widths=[4, 2, 4] + [7]*12)` on the raw line, or slice by position — **do not reuse the Day 32 county layout** (county files put the element at chars 6–7; state files put it at chars 5–6 with a `0` division digit at char 4).
- Missing values: temperature `-99.90`, precipitation `-9.99`.
- Areas in each file: **98 area codes** — 50 states (001–050), 9 NCEI regions (101–109), national and special regions (110–465). The two areas this day uses:
  - **`110` = National (contiguous 48 states)** — verified row `1100272024 … 1100272026` (Dec 2026 = `-99.90`, i.e. **data run through November 2026**).
  - **`004` = California** — verified row `0040272026: 58.70 61.10 75.20 68.40 77.30 86.60 92.00 93.30 83.20 76.30 62.40 -99.90` (°F, Jan–Nov 2026). Precipitation verified: `0040012026: 2.72 4.04 0.15 2.47 0.59 0.06 0.03 0.10 0.38 1.04 3.11 -9.99` (inches).
- Time coverage: **1895 through latest month available**, updated monthly. Values for the most recent two calendar years are revised monthly.
- Normals (for anomalies, §2): `climdiv-norm-tmaxst-v1.0.0-20261207`, `climdiv-norm-pcpnst-v1.0.0-20261207` etc. exist in the same directory (seen in the directory listing, 2026-12-10) — 1991–2020 normals in the same fixed-width layout. The coder verifies the exact filename from the listing at build time.
- Documentation (verified HTTP 200, 18,085 bytes): `https://www.ncei.noaa.gov/data/nclimdiv-monthly/doc/state-readme.txt` — record format, element codes, state-code table.
- Rate limits: none published. Polite use: three bulk downloads (tmax + pcpn + tmpc, or tmax + pcpn only), one request each, retry with backoff, stop after 3 failed attempts.
- Licence: US federal government work — **public domain** (data.gov record lists CC0-1.0). Attribution: "NOAA National Centers for Environmental Information (NCEI), nClimDiv v1.0.0".
- Size note: each state file is ~1.25 MB — small enough to commit under the portfolio data rule (under 1 MB each is the guideline; these are 1.25 MB, so the planner decides: commit the two files, or commit only the small processed monthly subset. The raw county files at ~41 MB must NOT be committed — state files are the reason to prefer the state grain here).

### 1b. PRIMARY — Sales, national pair: U.S. Census Advance Monthly Retail Trade Survey via FRED

- Series: **RSXFS — Advance Retail Sales: Retail and Food Services**, millions of dollars, **seasonally adjusted**, monthly.
- Keyless CSV endpoint (verified): `https://fred.stlouisfed.org/graph/fredgraph.csv?id=RSXFS` — **HTTP 200, 7,547 bytes, 419 lines = header + 418 monthly observations, 1992-01-01 to 2026-10-01** (first row `1992-01-01,142419`; last row `2026-10-01,655299`). No key, no account.
- Source: U.S. Census Bureau, Advance Monthly Retail Trade Survey (the advance estimate; superseded in following months by revised estimates from the larger Monthly Retail Trade Survey). FRED series page confirms "Millions of Dollars, Seasonally Adjusted" and the Census source.
- Match: **national sales (RSXFS) ↔ national weather (nClimDiv area code 110, CONUS)**. Overlap window **1992-01 to 2026-10 = 406 months**.
- Companion series (same values, one month less current — verified): `MRTSSM44000USS` (full Monthly Retail Trade Survey), 418 lines through 2026-09. Use RSXFS; note the revision caveat in the README (advance estimates get revised).
- Rate limits: none published for the keyless `fredgraph.csv` download. Polite use: 2–3 downloads (RSXFS + MSRS series below), seconds apart.
- Licence/terms: FRED data are freely redistributable with attribution to the source agency; cite "U.S. Census Bureau via FRED, Federal Reserve Bank of St. Louis" and the series ID.

### 1c. PRIMARY — Sales, state pair: U.S. Census Monthly State Retail Sales (MSRS) via FRED — the sales-source decision

**Decision: use real public sales data. Synthetic sales are NOT needed.** Two real, geography-matched series were found and verified; the roadmap's "synthetic/public" permission is not triggered.

- Series: **MSRSCATOTAL — Monthly State Retail Sales: Total Retail Sales excluding Nonstore Retailers in California**, **percent change from year ago, not seasonally adjusted**, monthly.
- Keyless CSV endpoint (verified): `https://fred.stlouisfed.org/graph/fredgraph.csv?id=MSRSCATOTAL` — **HTTP 200, 93 lines = header + 92 monthly observations, 2019-01-01 to 2026-08-01** (first row `2019-01-01,2.2`; last row `2026-08-01,3.8`). Values are YoY % changes (e.g. 2.2 = +2.2% vs the same month a year earlier), not dollar levels.
- What MSRS is (Census documentation, verified): an **experimental** Census Bureau product, first released September 2020, publishing **year-over-year percent changes back to January 2019** for Total Retail Sales excluding Nonstore Retailers and **11 three-digit NAICS retail subsectors**, for every state + DC. It is a **blended/composite product** — Monthly Retail Trade Survey data + administrative data + third-party point-of-sale data — **not** a direct survey estimate. It is **not adjusted for seasonal variation, trading-day differences, moving holidays or price changes**, and is published **~3 months after month's end** (latest FRED observation Aug 2026; the Dec 2025 Census report was released Apr 2026). The synthetic-estimator component assumes a strong relationship between retail sales and payroll, so state seasonal patterns are not fully reflected — the README must carry this caveat.
- Match: **California sales (MSRSCATOTAL) ↔ California weather (nClimDiv area code 004)**. Overlap window **2019-01 to 2026-08 = 92 months**.
- Subsectors (same grain, verified in FRED search listing; two spot-checked): `MSRSCA441` (motor vehicle & parts), `442`, `443`, `444`, `445` (food & beverage stores, **HTTP 200**), `446`, `447`, `448` (clothing, **HTTP 200**, 2019-01 to 2026-08), `451`, `452`, `453`. Food & beverage stores (445) and clothing (448) are the most weather-sensitive candidates for the subsector cut; the planner picks at most two.
- Census documentation (verified HTTP 200): overview `https://www.census.gov/retail/mrts/www/statedata/msrs_overview.pdf` (366,222 bytes); technical documentation `https://www.census.gov/retail/mrts/www/statedata/msrs_technical_documentation.pdf` (464,458 bytes). (Note: the older guessed path `https://www.census.gov/retail/marts/www/data/pdf/marts_current.pdf` returns **404** — do not use it. The Census MSRS landing page `https://www.census.gov/retail/msrs.html` also 404s; the `…/mrts/www/statedata/…` PDFs above are the live docs.)
- Why California and not another state: largest state retail market, strong weather signal (heat, drought, rain), and a full MSRS subsector family on FRED. The national pair (§1b) is the headline analysis; California is the state-level cross-check that shows the method works at a finer grain.
- Why no state-level dollar series exists (evidence for the decision): the Census Monthly Retail Trade Survey is designed national-only (its sampling unit is the firm, with no geographic component — per the MSRS technical documentation); the MSRS YoY-% product is the Census Bureau's own answer to state-level retail sales, and it publishes percent changes only, not levels. No state monthly retail-sales level series was found on FRED (search "retail sales california" returns MSRS %‑change series, employment series, and GSP series — no dollar sales levels).

### 1d. FALLBACK weather (only if nClimDiv is unreachable after 3 retries)

- **Open-Meteo Archive API** (used Days 16/17/18, keyless): `https://archive-api.open-meteo.com/v1/archive?latitude=34.05&longitude=-118.25&start_date=2024-01-01&end_date=2024-01-31&daily=temperature_2m_max,precipitation_sum&timezone=America%2FLos_Angeles` — **re-confirmed HTTP 200, 1,058 bytes** (2026-12-10 probe). Daily point data for a city (Los Angeles shown), not area-averaged monthly — a different grain, so the sales match would have to be rebuilt at city-monthly level and the national pair dropped. Prefer nClimDiv; this is a fallback only.

## 2. Metrics to compute

All metrics are descriptive statistics / transparent associations. No model is trained; nothing is presented as a causal effect. The only "forecast" is a labelled seasonal-naive benchmark (see below).

### Matching (the join — get this right first)

| Pair | Weather | Sales | Grain | Overlap (n) |
|---|---|---|---|---|
| National (headline) | nClimDiv code 110, tmax + pcpn, monthly | RSXFS, $ millions, SA, monthly | CONUS × month | 1992-01 – 2026-10, **406 months** |
| California (cross-check) | nClimDiv code 004, tmax + pcpn, monthly | MSRSCATOTAL, YoY % change, NSA, monthly | California × month | 2019-01 – 2026-08, **92 months** |

- Join key: year-month. Drop months where either side is missing (Dec 2026 weather is `-99.90`/`-9.99`; MSRS ends Aug 2026; RSXFS ends Oct 2026). Report the dropped months.
- **Seasonality handling (the key methods decision):**
  - National pair: RSXFS is already seasonally adjusted, so correlate SA sales **levels** (or better, month-on-month % change) against **weather anomalies** (monthly value minus its 1991–2020 normal for that calendar month, from the `climdiv-norm-*st` files) — not raw temperature, which would just rediscover the calendar.
  - California pair: MSRS is YoY % change and **not** seasonally adjusted, so the matching weather variable is the **year-over-year change in the same weather variable** (e.g. this July's mean tmax minus last July's) or the anomaly vs normal — both remove the seasonal cycle. State the choice in the notebook; do not correlate raw July heat with raw YoY sales growth without this step.
  - As a robustness check, also report correlations on **year-over-year changes for both pairs** so the two pairs are computed on a like-for-like basis.

### Association measures (descriptive only)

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

### Decision chart (roadmap deliverable)

A single-page chart/table for a retailer, built **only** from the associations above, with the association strength printed on it: e.g. "In months ≥2 °F hotter than normal, California clothing sales ran +X% YoY on average (n=…, r=…)" → suggested action (pull forward summer stock / staff up) **labelled as association-based planning guidance, not a proven causal lever**. If no association clears a stated bar (|r| ≥ 0.3 and CI excluding 0), the chart must say so plainly ("no weather signal strong enough to plan on") — a null result is a valid finding.

## 3. Licence / attribution

- nClimDiv: US federal work, public domain (CC0-1.0). Cite NOAA NCEI, nClimDiv v1.0.0, vintage from `procdate.txt`.
- RSXFS: U.S. Census Bureau, Advance Monthly Retail Trade Survey, via FRED (Federal Reserve Bank of St. Louis). Cite series ID RSXFS.
- MSRS: U.S. Census Bureau, Monthly State Retail Sales (experimental product). Cite the MSRS overview/technical documentation PDFs and note the experimental, blended, ~3-month-lag status wherever the series is used. FRED series IDs MSRSCATOTAL / MSRSCA445 / MSRSCA448.
- No keys, accounts, or credentials are used anywhere. Nothing to put in `.env`.

## 4. Synthetic-fallback note (if a live source is unreachable)

Labelled synthetic fallback, **seed 42**, only if a live download fails after 3 retries: generate monthly 2019-01–2026-08 California data with plausible ranges (tmax anomaly normal(0, 2.5 °F), pcpn anomaly normal(0, 1.0 in), sales YoY % = 2.0 + 0.8 × tmax-anomaly + noise normal(0, 2.0), clipped to −15…+15%), run the identical pipeline, and record `synthetic: true` + `seed: 42` in `data_source.json`. Synthetic output goes to `data/raw/*_synthetic.json` (git-ignored) and must never overwrite a live raw file. **This fallback is not expected to be used** — both sales series are verified live public data (§1b–1c); it exists so the pipeline still runs end-to-end offline. If the coder uses it, the README and every chart must say "synthetic sales — illustrative only".

## 5. Verification status

- [x] Endpoints confirmed against the official docs (2026-12-10; HTTP statuses recorded above)
- [x] Any unverified conflict recorded, with the test order to resolve it — see below

### Rejected / superseded candidates (with evidence)

| Candidate | Verdict | Evidence (2026-12-10 unless noted) |
|---|---|---|
| Census API (`api.census.gov`, ACS 2023) | **Rejected — key-gated** (re-confirmed) | Keyless `…/data/2023/acs/acs5?get=NAME&for=us:1` → HTTP 302 (same as Day 32). Census population data (roadmap suggestion) is therefore not fetched; it is not needed — sales are YoY % and weather is area-averaged, so no population denominator is required. |
| NOAA CDO API | **Rejected — key/token-gated** | Known from earlier days: 400 without a token. Not re-probed; nClimDiv covers the need keyless. |
| GHCN-Daily documented paths (`by_year/…`, `all/*.dly.gz`) | **Rejected — layout changed** | Day 32 evidence: all 404 on the S3 mirror; yearly files live under `csv.gz/<year>.csv.gz` and end at 2022. Not re-probed; nClimDiv monthly is the right grain for monthly sales anyway. |
| Climate at a Glance national CSV (guessed URL) | **Rejected — wrong grain** | `…/national/time-series/110/tmax/12/7/1895-2025.csv` → HTTP 200 but returns **one value per year** (12-month period ending July), not a monthly series. The national monthly series is the nClimDiv code-110 row (§1a) — use that. |
| Census MRTS current PDF (guessed path) | **Rejected — 404** | `…/retail/marts/www/data/pdf/marts_current.pdf` → HTTP 404. The live Census docs are the MSRS PDFs (§1c). |
| MRTSSM44000USS (full MRTS via FRED) | **Superseded by RSXFS** | Same values as RSXFS, ends 2026-09 vs RSXFS 2026-10. Use RSXFS; keep the revision caveat. |
| State monthly retail-sales **levels** ($ dollars by state) | **Does not exist (public)** | Census MRTS is national-only by design (firm sampling unit, no geography); MSRS is the Bureau's state product and publishes YoY % changes only. FRED search for California retail sales returns MSRS %‑change series, employment and GSP series — no dollar sales levels. Hence the California pair uses YoY % (§1c). |

### Conflicts / uncertainties for the planner

1. **nClimDiv base URL moved (301).** The `pub/data/cirs/climdiv/` path now redirects to `monitoring-content/data/us/climdiv/monthly/current/`. The coder must follow redirects or use the new base; the brief's `20261207` vintage is a snapshot, not a constant — read `procdate.txt` at build time. If the file is missing at build time, fall back to the synthetic route (§4) rather than guessing a date.
2. **State-file layout differs from the county layout.** Element code is at chars 5–6 (with a `0` division digit at char 4), not chars 6–7 as in Day 32 county files. The first probe of this day mis-parsed the year for exactly this reason; the layout in §1a is confirmed against the official state-readme and against the visible rows (`0040272026`, `1100012026`).
3. **MSRS is experimental and modelled, not surveyed.** Its synthetic-estimator component leans on payroll and national MRTS, so state seasonal patterns are muted and the series lags ~3 months. Any California finding must carry the "experimental blended product" caveat, and the national RSXFS pair (direct survey, SA, 406 months) is the headline result for that reason.
4. **MSRS values are YoY % changes, not levels.** The California analysis correlates weather changes/anomalies with sales *growth*, not sales levels. The two pairs therefore answer slightly different questions (national: sales level vs weather anomaly; California: sales growth vs weather change) — the notebook must not pool them into one number.
5. **Association is not causation.** Retail sales move with income, prices, holidays, e-commerce shifts and the pandemic-era level shift (2020–21 in both windows). The analysis must show the 2020–21 period separately (or flag it) and must not claim weather *caused* any sales move. The decision chart is planning guidance from observed co-movement, nothing more.
6. **State files are 1.25 MB each.** Slightly above the portfolio's 1 MB-per-file guideline for committed raw data. Planner decides: commit the two nClimDiv state files, or commit only the processed monthly subset (national + California rows, ~a few KB) and git-ignore the raw downloads.
