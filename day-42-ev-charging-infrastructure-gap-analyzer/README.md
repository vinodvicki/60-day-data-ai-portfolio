# Day 42 — EV Charging Infrastructure Gap Analyzer

Where in Washington state does public EV charging provision look
thinnest relative to the EVs actually registered there — and is
provision keeping pace as the fleet grows?

**Coverage is not demand met, and the three quantities are never
conflated.** Public charging **ports** (AFDC station reports, a supply
count), **registered EVs by garaging county** (WA Dept. of Licensing,
a demand proxy) and **population** (WA OFM April-1 estimate, a
secondary denominator) measure different things. No source here has
utilisation, pricing, reliability, queueing, home/workplace charging
(the majority of charging) or corridor through-traffic, so a low
ports-per-EV ratio flags where to look — it is not proof of unmet
demand, and a high rural ratio may be corridor DC fast charging
serving non-residents. This is a transparent, auditable county
ranking, not a site-selection guarantee.

![Dashboard](screenshots/dashboard.png)

## Data

All real, fetched live once on 2026-12-19 (`synthetic: false`):

- **AFDC public EV stations, Washington** — U.S. Department of Energy,
  Alternative Fuels Data Center (AFDC), via NLR
  (`developer.nlr.gov`, CSV, 17 pages at `limit=200`, public
  `DEMO_KEY` or `NREL_API_KEY` env var). **3,263 stations, 9,223
  public ports** (13 Level 1, 6,708 Level 2, 2,502 DC fast; 565
  stations have DCFC). Stations ≠ ports — always stated. No power
  (kW) is published in the CSV, so capacity is port counts by level
  only. The API lists stations open *today*: every open-date series
  is labelled "currently-open stations by open date
  (survivor-biased)".
- **WA DOL EV registrations** (data.wa.gov Socrata, ODbL 1.0,
  attribution Washington State Department of Licensing): county
  history `3d5d-sdqb`, 4,641 rows (119 months × 39 counties,
  2017-01 to 2026-11), and state history `d886-d5q2`, 119 rows.
  Latest month Nov 2026: county sum **296,925 EVs**, state file
  **305,661 EVs** (246,636 BEV + 59,025 PHEV) — the county sum runs
  **2.86% below** the state total. County denominators use the county
  file, the state forecast uses the state file; they are never
  silently mixed, and the gap is carried monthly in
  `state_ev_monthly.csv`. The state file has no `total_vehicles`
  column, so that column is omitted from the raw extract and left
  empty in the processed state series.
- **WA OFM county population** (`2hia-rqet`, Public Domain), 39
  counties, `pop_2026` April-1 estimate (King 2,424,700; state total
  8,176,300) — a small timing mismatch against month-end EV counts.
- **Census TIGERweb county boundaries** (39 generalised polygons,
  30,989 bytes, committed as fetched). AFDC has no county field, so
  stations are assigned by original ray-casting point-in-polygon
  code (no geopandas/shapely). 3,262 stations fall inside a county;
  0 needed the flagged ≤5 km nearest-county rule; **1 station
  (Bothell, 2 ports) is unassigned** — the generalised King/Snohomish
  border cuts across it and the nearest polygon vertex is 13.5 km
  away. It stays in state totals and is excluded from county metrics.

Provenance, exact URLs (key redacted), raw-page SHA-256 hashes and
reconciliation: [`data/data_source.json`](data/data_source.json);
layout and licences: [`data/README.md`](data/README.md). Raw AFDC
pages are a gitignored cache (`data/raw/afdc_page_*.csv`),
regenerable from the recorded endpoint.

## Headline findings

1. **The median county has 49.44 ports per 1,000 EVs; the state
   aggregate is only 30.17 — King County is the difference.** King
   holds 142,250 EVs (47.9% of the county-file fleet) and 3,971
   ports (43.1%), at 27.92 ports per 1,000 EVs (35.8 EVs per port,
   5.24 DCFC ports per 1,000 BEVs, but 163.8 ports per 100k
   population — the denominator flips the story). The top four EV
   counties (King, Snohomish, Pierce, Clark) hold 75.5% of EVs.
   Median excluding the 16 small-EV-base counties (<1,000 EVs) is
   39.73. Spread is wide: from Garfield 0.00 (0 stations, 10 EVs)
   and Mason 11.59 (19 ports, **zero DCFC**, 86.3 EVs per port) and
   Snohomish 16.12, up to Adams 410.60 (62 ports, 151 EVs — corridor
   DCFC, small-base volatility) and, among counties with ≥1,000 EVs,
   Kittitas 110.22.
2. **Shortfall to the median benchmark totals 6,231 ports, and 90.8%
   of it is five counties.** King 3,062, Snohomish 1,262, Pierce
   597, Clark 430, Kitsap 306. Against the state aggregate ratio
   (30.17) instead, the total shortfall is 1,235 ports — the
   benchmark choice matters more than any single county number, so
   both are published. A shortfall is "ports to reach the median
   county's coverage", a relative gap, not a demand-met claim.
3. **Priority composite: Garfield first on paper, Mason first in
   substance.** The pre-registered equal-weight percentile composite
   (shortfall, inverse coverage, 36-month EV CAGR, inverse DCFC
   coverage) ranks Garfield #1 (score 88.16: zero ports, 49.4%/yr EV
   CAGR — from 3 EVs to 10, exactly the small-base volatility the
   flag exists for; shortfall just 1 port). Mason is #2 (84.54) and
   the first substantive priority, then Snohomish (73.68), Pierce
   (73.03), Clark and Island (69.08), Klickitat (67.11, small base),
   Kitsap (66.45), King (65.79 — largest shortfall,
   second-slowest CAGR at 18.7%/yr) and Cowlitz (65.13). Dropping the CAGR component:
   Spearman ρ = 0.934, top-10 overlap 8/10, Mason becomes #1 and
   Garfield falls to #6. Every component is published in
   `county_priority_ranking.csv`; no weights were tuned after seeing
   results.
4. **Ridge-Fourier wins the holdout (WAPE 6.88%) — and extrapolates
   aggressively, so treat its forecast as a scenario.** Chronological
   holdout, train 2017-01–2023-12 (84 months), test 2024-01–2026-11
   (35): ridge (trend + Fourier K=2 + recursive lag-12 log-growth,
   alpha 1.0) WAPE **6.88%** (MAE 17,360, R² 0.7917, bias −12,658);
   log-linear trend 7.12%; seasonal naïve 27.28%; naïve 32.24%.
   Refit on all 119 months, ridge forecasts **596,023 EVs by
   Nov 2028** (+95.0% in 24 months, 95% interval 563,432–628,613,
   approximate residual-based, not calibrated). Sensitivities:
   excluding the last 2 months (end-of-series wobble: state EVs fell
   307,315 → 305,661 Oct→Nov 2026) gives 576,396 at Sep 2028
   (−3.29%); the county-summed series gives 584,242 (−1.98%). The
   forecast's first step alone (+11.4% in Dec 2026) and its
   lag-recursion kink in Jan 2028 are model artefacts to be honest
   about, not fleet predictions to plan construction on.
5. **At that forecast, holding today's state ratio needs +8,762
   ports in 24 months — 4,381/yr against a recent pace of
   1,351/yr.** Ports needed at Nov 2028: 17,985 vs 9,223 today.
   Survivor-biased additions averaged 1,351 ports/yr over 2023–2025
   (1,287 / 1,387 / 1,379); 2026 year-to-date is already 1,971
   ports opened by Nov (2,150 annualised, most complete because
   recent). Even the faster 2026 pace is about half the required
   rate *if* the ridge forecast holds — the honest answer to "is
   the gap closing?" is: provision roughly kept pace for a decade
   (annual state ratio 24.37 in Dec 2017, 25.49 in Dec 2025, 29.99
   in Nov 2026 on survivor ports), and whether it keeps pace next
   depends entirely on whether EV growth re-accelerates the way the
   winning model assumes.

## Charts

![Coverage choropleth](outputs/charts/01_choropleth_ports_per_1000_ev.png)

![Station scatter map](outputs/charts/02_station_scatter_map.png)

![Priority top 10 shortfall](outputs/charts/03_priority_top10_shortfall.png)

![Holdout and forecast](outputs/charts/04_ev_holdout_and_forecast.png)

![Annual trajectory](outputs/charts/05_annual_ports_per_1000_ev_trajectory.png)

## Methods in brief

- **County assignment:** ray-casting point-in-polygon (holes and
  multipolygons respected) over the committed TIGERweb GeoJSON;
  zero-hit stations go to the nearest county by vertex haversine
  only within 5 km, flagged `assigned_by_nearest`; beyond that they
  stay unassigned and disclosed. County names asserted to match
  across boundaries/DOL/OFM (39/39).
- **Benchmark and shortfall:** unweighted median of the 39 county
  ports-per-1,000-EV ratios (King cannot skew a median);
  `shortfall = max(0, ceil(EVs × benchmark/1000 − ports))`.
  Aggregate-ratio and median-excluding-small-counties sensitivities
  published alongside.
- **Priority composite:** equal 0.25 weights on percentile ranks of
  shortfall, inverse coverage, 36-month EV CAGR (Nov 2023 → Nov
  2026) and inverse DCFC-per-1,000-BEV (PHEVs rarely DC-charge,
  hence BEV-only); ties get average ranks, missing components
  percentile 50 and flagged; drop-CAGR sensitivity published.
- **Forecast:** four from-scratch numpy models (naïve, seasonal
  naïve with recursive mean-YoY increment, log-linear OLS, ridge
  with train-standardised features and unpenalised intercept);
  recursive models use their own predictions, never test actuals;
  winner by pre-registered lowest WAPE (tie within 0.05 pp → simpler
  model); interval `z·σ·sqrt(h/18)` from holdout residuals,
  labelled approximate.
- Full detail: [`docs/methods_and_caveats.md`](docs/methods_and_caveats.md).
  Findings summary: [`outputs/insights_summary.md`](outputs/insights_summary.md).
  Notebook: [`notebooks/analysis.ipynb`](notebooks/analysis.ipynb)
  (executed, reproduces headlines from committed CSVs).

## Caveats

Coverage ≠ demand met (no utilisation, pricing, reliability,
queueing, home/workplace or corridor data) · AFDC completeness
depends on operator reporting (3.62% of stations last confirmed over
a year ago; median confirmation 2026-12-19) and public ≠ free ≠ 24/7
· registered EVs are garaging-address counts · population April-1 vs
EV month-end timing mismatch · open-date history survivor-biased
(26 stations / 56 ports opened in Dec 2026, after the Nov EV month)
· county-vs-state EV totals differ 2.86% · generalised boundaries
misplace border stations (1 unassigned, disclosed) · 16 counties
have <1,000 EVs and volatile ratios · the ridge forecast
extrapolates log-growth and may overshoot badly if fleet growth
stays at its recent ~20%/yr.

## Run it

```bash
/usr/bin/python3 -m venv .venv
.venv/bin/pip install -r requirements.txt -r ../requirements-dev.txt
.venv/bin/python src/data_pipeline.py --offline   # rebuild from committed raw, no network
.venv/bin/python src/data_pipeline.py             # live fetch (AFDC pages cached; --refresh refetches)
.venv/bin/python src/make_charts.py               # 5 charts
.venv/bin/streamlit run src/app.py --server.port 8502
.venv/bin/python -m pytest --cov=src --cov-fail-under=30
```

`--offline` (alias `--use-cache`) rebuilds every processed CSV from
the committed raw files byte-identically and never touches
`data/data_source.json`. Tests: **36 passed**, coverage **78.84%**
of `src/` (Streamlit `app.py` is exercised by the smoke test, not
pytest). Black, ruff and mypy (`mypy src tests` inside this folder)
are clean.

Code is MIT ([`LICENSE`](LICENSE)); data keeps its own terms as
attributed above (AFDC via NLR; WA DOL ODbL 1.0; WA OFM Public
Domain; U.S. Census Bureau boundaries).
