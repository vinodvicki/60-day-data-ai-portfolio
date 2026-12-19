# Day 42 methods and caveats

Frozen in `plan.md` §4 before the live fetch; implemented from
scratch in `src/gap_model.py` (pure logic, no I/O) and
`src/data_pipeline.py` (fetch, slim, build). No geopandas/shapely,
no sklearn models — the GIS and the forecast models are the
implementation, not a library import.

## County assignment (GIS from scratch)

AFDC has no county field, so each station (lon, lat) is assigned
against the 39 committed TIGERweb county geometries by ray-casting
point-in-polygon over Polygon/MultiPolygon rings, holes respected
(inside exterior, outside every hole). Exactly one hit → that
county, `assigned_by_nearest=false`. Multiple hits (shared-border
artefact) → first by GEOID order, counted and disclosed (0 in this
fetch). Zero hits → haversine distance to every polygon **vertex**;
assign to the nearest county only if ≤ 5 km, flagged
`assigned_by_nearest=true` (0 stations); beyond 5 km the county is
left empty, the station is excluded from county metrics but kept in
state port totals, and the count is disclosed (1 station, Bothell,
2 ports). County names (TIGERweb "King County" → "King") are
asserted to match the 39 DOL and OFM county names exactly; any
mismatch is a hard pipeline error, never a silent join drop.

Known weakness, disclosed: the boundaries are generalised
(`maxAllowableOffset=0.01`, King County has 56 vertices), and
nearest distance is to vertices, not edges. The unassigned Bothell
station sits just inside the real King/Snohomish border area, but
the generalised polygon cuts across it and the nearest vertex is
13.5 km away. Border stations elsewhere may be assigned to a
neighbouring county. With 3,262 of 3,263 stations inside a polygon,
county totals are barely affected, but station-level county labels
near borders should not be over-trusted.

## Coverage, benchmark, shortfall

Latest month is the last month in the county file (2026-11). Per
county: `ports_per_1000_ev = 1000 × public_ports / ev_total`
(primary), `ev_per_port` its inverse (empty if ports = 0, never ∞),
`dcfc_ports_per_1000_bev = 1000 × dcfc_ports / bev` (fast charging
serves BEVs; PHEVs rarely DC-charge — stated wherever shown),
`ports_per_100k_pop` on OFM `pop_2026`, `ev_share_pct`, and
`dcfc_share_pct` (empty if 0 ports).

Benchmark (frozen): unweighted **median** of the 39 county
ports-per-1,000-EV values — 49.4382 (Grant County) in this fetch;
King cannot skew a median. Sensitivities published alongside: the
state aggregate ratio (total ports incl. unassigned / state-file EV
total = 30.1740) and the median excluding counties with <1,000 EVs
(39.7282). `shortfall_ports = max(0, ceil(ev_total × benchmark/1000
− public_ports))` — "ports to reach the median county's coverage",
a relative gap, **not** a demand-met claim. The aggregate-benchmark
shortfall is published for sensitivity only. Total shortfall is
6,231 ports (median benchmark) vs 1,235 (aggregate).

## Priority composite (pre-registered, equal weights)

Percentile-rank each county on (a) `shortfall_ports`, (b) inverse
coverage `−ports_per_1000_ev`, (c) 36-month EV CAGR
`(ev_latest / ev_36_months_earlier)^(1/3) − 1` (Nov 2026 vs
Nov 2023), (d) inverse DCFC coverage `−dcfc_ports_per_1000_bev`.
Percentile = `100 × (average_rank − 1) / (n − 1)`, higher = higher
priority on every component; ties get average ranks; a missing
component gets percentile 50 and is flagged (none missing in this
fetch; percentiles are then computed among present values, which
equals the frozen formula). `priority_score = 0.25 × (a+b+c+d)`,
rank 1 = highest, ties broken by county name for determinism. The
full 39-county table publishes every component;
`small_ev_base = ev_total < 1000` flags ratio volatility (16
counties). Sensitivity to dropping component (c) (equal thirds
over a/b/d): Spearman ρ = 0.934 against the main rank, top-10
overlap 8/10. No weight tuning after seeing results — Garfield's
#1 rank (zero ports, CAGR from 3 to 10 EVs) is reported as the
small-base artefact it is, with Mason named the first substantive
priority.

## EV forecast and ports-needed outlook

Series: monthly WA EV total from the state file `d886-d5q2`,
2017-01 → 2026-11, 119 points. Chronological holdout: train
2017-01 → 2023-12 (84), test 2024-01 → 2026-11 (35). No shuffling,
no tuning on test. Four from-scratch numpy models:

- **Naïve:** last train value for every test month.
- **Seasonal naïve:** `ŷ_t = y_{t−12} + mean YoY increment` (mean of
  `y_s − y_{s−12}` over train), recursive — beyond the train end it
  uses its own predictions, never actual test values.
- **Log-linear trend OLS:** `log y ~ 1 + t_years`, `numpy` lstsq,
  exponentiated.
- **Ridge:** target `log y`; features `t_years`, annual Fourier
  K=2, recursive lag-12 log-growth `log(y_{t−12}/y_{t−24})`;
  standardised on train rows only (population std), alpha = 1.0
  frozen, intercept unpenalised, closed-form solve.

Metrics on test (level scale): MAE, RMSE, WAPE, R², bias (mean
predicted − actual) for all four; losers published. Winner =
lowest WAPE (pre-registered; tie within 0.05 pp → simpler model).
Result: ridge 6.88%, log-trend 7.12%, seasonal naïve 27.28%, naïve
32.24%.

Forecast: refit the winner on all 119 points, 24 months
(2026-12 → 2028-11). Interval is approximate and not calibrated:
σ = std-dev (ddof=1) of winner holdout residuals, half-width at
horizon h = `z × σ × sqrt(h/18)`, 80% (z=1.2816) and 95%
(z=1.9600), floored at 0. Mandatory sensitivities: refit excluding
the last 2 months (end-of-series wobble — county sum fell
298,552 → 296,925 Oct→Nov 2026, state 307,315 → 305,661) and refit
on the county-summed series; each forecasts 24 months from its own
series end, so the exclude-last-2 variant ends Sep 2028 and its
−3.29% difference partly reflects the two-month offset. Headline
stays the main forecast: 596,023 EVs at Nov 2028.

Ports needed holds today's **state aggregate** ratio
`r = 9,223 / 305,661` ports per EV (aggregate, not median, because
this is a state-total question): `ports_needed = ceil(forecast ×
r)`, additional = needed − 9,223. At Nov 2028: 17,985 needed,
+8,762 additional, 4,381/yr required. Additions pace is the mean
annual ports opened over the last three complete calendar years
(2023–2025: 1,287 / 1,387 / 1,379, mean 1,351/yr) from AFDC open
dates, survivor-biased; 2026 year-to-date (1,971 ports by November,
2,150 annualised) is shown separately, never blended.

Annual trajectory: each December 2017–2025 plus the latest month,
cumulative currently-open ports with open date ≤ period end
(survivor-biased), state EVs that month, ports per 1,000 EVs.
`ports_opened_in_year_survivor` counts ports opened in the period's
calendar year up to the period end (so the Nov 2026 row is
year-to-date). No station lacks an open date in this fetch; 26
stations (56 ports) opened in Dec 2026, after the Nov EV month, so
cumulative survivor ports at Nov 2026 (9,167) trail the current
total (9,223).

## What this is not for

- **Not proof of unmet demand.** No utilisation, pricing,
  reliability, queueing, home/workplace charging (the majority of
  charging) or corridor through-traffic in any source. A high rural
  ratio may be corridor DCFC serving non-residents (Adams County:
  62 ports, 50 of them DCFC, 151 registered EVs).
- **Not site selection.** Grid capacity, land, access, pricing and
  operator economics are absent. Public ≠ free, public ≠ 24/7.
- **Not a construction forecast.** The ridge winner extrapolates
  log-growth with a recursive lag feature; its +95% two-year fleet
  growth and Jan-2028 kink are model artefacts. Ports-needed is a
  scenario translation, not a build plan.
- AFDC completeness depends on operator reporting/verification
  (`Date Last Confirmed`: median 2026-12-19, 3.62% older than a
  year, earliest 2022-01-10); small non-networked sites are
  under-counted. Registered EVs are garaging-address counts, not
  where charging happens. Population is an April-1 estimate against
  month-end EVs. County and state EV totals differ by 2.86% and are
  never mixed. Rejected sources stay rejected with evidence in
  `research_brief.md` (Census ACS no-key, Overpass, EIA, UK DfT,
  California, Bundesnetzagentur).
