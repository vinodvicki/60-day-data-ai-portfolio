# Day 42 — Plan (Stage 2 Planner, 2026-12-19)

Source of truth for Stages 3–6. Endpoints/params/definitions are copied
from `research_brief.md` (verified 2026-12-19) and never re-searched or
re-probed. If brief and plan disagree, this plan wins; the differences
are listed in §4.4. Roadmap entry: **DAY 42 | EV Charging Infrastructure
Gap Analyzer** — "Map available public charging sites against aggregate
EV demand or population indicators. Deliverable: Charging coverage map
and priority-location analysis. Core skills: Time-series prediction,
GIS, data visualization. Suggested data: EIA Open Data; NREL resources;
alternative-fuel station data." Sector: Energy & Sustainability.

## 1. Problem and audience

Where in Washington state does public EV charging provision look thinnest
relative to the EVs actually registered there — and is provision keeping
pace as the fleet grows? Audience: state/local transport and energy
planners, charging-network site teams, and data practitioners who need a
transparent, reproducible county ranking they can audit component by
component, not a black-box score and not a site-selection guarantee.

Three quantities are never conflated: **public charging ports** (AFDC
station reports, a supply count), **registered EVs by garaging county**
(WA DOL, a demand proxy), and **population** (WA OFM April-1 estimate, a
secondary denominator). A low ports-per-EV ratio flags where to look; it
is **not** proof of unmet demand (no utilisation, pricing, reliability,
queueing, home/workplace charging, or corridor through-traffic in any
source — §3.5 caveats are front-centre in every deliverable).

## 2. Questions

1. **Coverage map (roadmap deliverable):** by county (39), what are
   public ports per 1,000 registered EVs (primary), EVs per port, DCFC
   ports per 1,000 BEVs, ports per 100k population, and EV share of all
   vehicles? How wide is the spread, and how much does King County
   (≈half the state fleet) dominate absolute vs ratio rankings?
2. **Priority locations (roadmap deliverable):** which counties have the
   largest shortfall of ports to reach the median county's coverage,
   and which rank highest on the pre-registered equal-weight percentile
   composite (shortfall, inverse coverage, 36-month EV CAGR, inverse
   DCFC coverage) — with every component published and small-county
   volatility flagged?
3. **Is the gap closing? (time-series prediction):** on a chronological
   holdout of monthly WA EV registrations, which of naïve / seasonal
   naïve / log-linear trend / ridge-Fourier forecasts best (winner by
   WAPE, pre-registered)? Refit on all data, what EV fleet is forecast
   24 months ahead, how many ports would holding today's state
   ports-per-1,000-EV require, and how does that compare with the
   recent annual port-additions pace? What does the annual
   ports-per-1,000-EV trajectory say?

## 3. Data (frozen; brief is the verified source)

Geography is one coherent unit throughout: **Washington state, 39
counties**. AFDC has no county field, so stations are assigned to
counties by point-in-polygon (§4.1) so charger geography = denominator
geography. All sources real, no registration; the only key is the public
`DEMO_KEY`.

### 3.1 AFDC / NLR public charging stations

- Host is **`developer.nlr.gov`** (`developer.nrel.gov` returned an
  empty reply — verified trap; never use it). Endpoint verbatim (CSV,
  paginated, `limit=200` max — 500/1000 → HTTP 422):
  `https://developer.nlr.gov/api/alt-fuel-stations/v1.csv?api_key={key}&fuel_type=ELEC&state=WA&access=public&status=E&limit=200&offset={0,200,...,3200}`
  — 17 pages expected; probe totals **3,263 stations / 9,223 ports**
  (all-access 3,513/10,283; planned status `P` = 10, excluded; DC-fast
  subset 565 stations / 2,502 ports is the fallback scope, §3.6).
- Key: env var `NREL_API_KEY` if set, else public `DEMO_KEY`; never
  hard-code a personal key, never commit a key. Sequential pages, short
  sleep between pages, exponential backoff on 429/5xx (probe headers
  `X-Ratelimit-Limit: 10`, window undocumented), descriptive
  User-Agent. Dedupe by `ID`, assert unique IDs and record the actual
  station/port totals in `data_source.json` (probe numbers are
  expectations, not assertions — counts may drift by fetch day).
- Fields used (CSV headers verbatim): `ID`, `Station Name`, `City`,
  `ZIP`, `Latitude`, `Longitude`, `Open Date`, `EV Level1 EVSE Num`,
  `EV Level2 EVSE Num`, `EV DC Fast Count`, `EV Connector Types`,
  `EV Network`, `Access Code`, `Status Code`, `Date Last Confirmed`.
  Ports per station = L1 + L2 + DCFC (blank → 0, recorded); **stations
  ≠ ports — always state which**. No power (kW) in CSV (JSON
  `power_kw` frequently null): capacity is port counts by level and
  DCFC share only; never invent kW.
- **Survivorship trap:** the API lists stations open *today*; cumulative
  ports by `Open Date` is a lower bound on the historical fleet. Every
  open-date series is labelled "currently-open stations by open date
  (survivor-biased)"; recent-year additions are the most complete.
- Licence/attribution: "U.S. Department of Energy, Alternative Fuels
  Data Center (AFDC), via NLR". Code MIT; data keeps its own terms.
  Bulk-download form and `v1/all.csv` (422) are not used.

### 3.2 WA DOL EV registrations (demand denominator)

- County history `3d5d-sdqb` (Socrata, no key, **ODbL 1.0**,
  attribution Washington State Department of Licensing), aggregate
  server-side verbatim (119 months × 39 counties = 4,641 rows;
  URL-encode via `requests` params):
  `https://data.wa.gov/resource/3d5d-sdqb.json?$select=date,county,sum(battery_electric_vehicles_bevs_) as bev,sum(plug_in_hybrid_electric_vehicles_phevs_) as phev,sum(electric_vehicle_ev_total) as ev_total,sum(total_vehicles) as total_vehicles&$where=state='WA'&$group=date,county&$order=date,county&$limit=50000`
  The `state='WA'` filter is mandatory (raw file contains out-of-state
  garaging rows); sums combine Passenger + Truck primary use, intended.
  Span 2017-01-31 → 2026-11-30 (119 month-ends); Nov 2026 county sum
  296,925 EVs (King 145,883 · Snohomish 38,416 · Pierce 25,670 ·
  Clark 19,432 at probe).
- State history `d886-d5q2` (ODbL, no key), verbatim:
  `https://data.wa.gov/resource/d886-d5q2.json?$order=date&$limit=500`
  119 rows, latest BEV 246,636 + PHEV 59,025 = 305,661.
- **Never silently mix the two:** county sum (296,925) is ~2.9% below
  the state total (305,661). County denominators use the county file;
  the state forecast series uses the state file; the gap is reconciled
  and disclosed in README/methods/`data_source.json`, with the
  county-summed series carried as a forecast sensitivity (§4.3).
- **End-of-series wobble:** county sum Oct 2026 298,552 → Nov 296,925
  (registration-expiry churn/revision). Flagged; forecast sensitivity
  excluding the last 2 months is mandatory (§4.3).
- Vehicle-level snapshot `f6w7-q2d2` is **not used** (model year ≠
  registration date); mention as rejected.

### 3.3 WA OFM population (secondary denominator)

- Dataset `2hia-rqet` (Socrata, no key, **Public Domain**), verbatim:
  `https://data.wa.gov/resource/2hia-rqet.json?$select=county,jurisdiction,pop_2020,pop_2023,pop_2024,pop_2025,pop_2026&$where=jurisdiction=county||' County'&$limit=50`
  Exactly 39 county rows expected (probe: King pop_2026 2,424,700).
  The equality filter is mandatory — `jurisdiction like '% County'`
  also matches "Incorporated King County" and double-counts; bare
  `filter` is a SoQL keyword (HTTP 400). Primary denominator is
  `pop_2026` (April-1 estimate vs month-end EV count: small timing
  mismatch, stated).

### 3.4 Census TIGERweb county boundaries (GIS layer)

- Endpoint verbatim:
  `https://tigerweb.geo.census.gov/arcgis/rest/services/TIGERweb/State_County/MapServer/1/query?where=STATE='53'&outFields=NAME,GEOID&returnGeometry=true&f=geojson&maxAllowableOffset=0.01&geometryPrecision=4`
  Probe: 30,989 bytes, 39 features (`NAME` "King County", `GEOID`
  "53033"). Committed as-is (<1 MB). U.S. Census Bureau public data;
  attribute it. Generalisation (0.01°) means border/coastal stations
  may fall outside every polygon — handled by the flagged
  nearest-county rule (§4.1), never dropped silently.
- Point-in-polygon (ray casting over Polygon/MultiPolygon rings,
  holes respected) and haversine are implemented **from scratch with
  numpy** — no geopandas/shapely (not in the pinned set; the GIS skill
  is the implementation, not a library import).

### 3.5 Caveats (must appear in README + methods, not buried)

- Coverage ≠ demand met: no utilisation, pricing, reliability,
  queueing, home/workplace charging (the majority of charging), or
  through-traffic/corridor demand. Low ratio = where to look, not
  proof of unmet demand; high rural ratio may be corridor DCFC serving
  non-residents.
- AFDC completeness depends on operator reporting/verification
  (`Date Last Confirmed` staleness summarised in `data_source.json`);
  small non-networked sites under-counted. Public ≠ free, public ≠
  24/7.
- Registered EVs are garaging-address counts, not where charging
  happens; PHEVs rarely DC-charge (hence BEV-only DCFC metric).
  Population April-1 vs EV month-end timing mismatch.
- Open-date history survivor-biased; county-vs-state EV totals differ
  ~2.9%; generalised boundaries + nearest-assignment flags; King
  County dominance — always pair absolute shortfall with ratio metrics.
- Rejected sources stay rejected, with evidence, and are not
  re-probed: Census ACS no-key (302 `missing_key.html`), Overpass
  (timed out + volunteer bias), Bundesnetzagentur legacy CSV (404),
  California `data.ca.gov` (empty catalog), EIA API v2 (key-required,
  no station geography), UK DfT (assessed only, no UK numbers claimed).

### 3.6 Committed data, cache, fallbacks

- **Size rule:** every committed file <1 MB, day total <5 MB,
  `.gitignore` must NOT exclude `data/`. Commit slim CSVs + the 31 KB
  GeoJSON only (§5; ≈1 MB expected). Raw AFDC CSV pages (17 × ~71 KB)
  are cache-only: gitignored by exact pattern `data/raw/afdc_page_*.csv`,
  regenerable from §3.1, SHA-256 per page recorded in
  `data_source.json`. `--offline`/`--use-cache` rebuilds all processed
  CSVs from committed raw, byte-identical, no network, and must not
  clobber `data_source.json` (tester verifies by hash).
- `data_source.json` records: exact URLs (key redacted), fetch
  timestamp UTC, row counts per source, station/port totals, dedupe
  count, unassigned/nearest-assigned station counts, county-vs-state
  EV reconciliation, `Date Last Confirmed` staleness summary, raw-page
  hashes, `synthetic: false` (or labelled fallback), licences.
- **Fallbacks (brief order, only on real failure):** (i) AFDC
  pagination/rate-limit failure → DCFC-only scope
  (`ev_charging_level=dc_fast`, 565 stations, 3 pages), relabelled
  "DC fast-charging gap" everywhere; (ii) TIGERweb failure → station
  scatter map + ZIP-prefix aggregation, county table dropped with
  disclosure; (iii) WA Socrata failure → retry with backoff, then OFM
  population denominator only; (iv) synthetic seed 42, labelled in
  `data_source.json` (`synthetic: true`, `seed: 42`),
  `data/raw/*_synthetic.json` gitignored, never overwriting real data.
  A stalled fetch hardens (retries/backoff) before any fallback fires.

## 4. Methods (frozen, all original code, numpy/pandas only)

### 4.1 County assignment (GIS, from scratch)

For each station (lon, lat): ray-casting point-in-polygon against all
39 county geometries (Polygon/MultiPolygon, exterior rings minus
holes). Exactly one hit → that county, `assigned_by_nearest=false`.
Zero hits → haversine distance to every polygon vertex; assign to the
nearest county **only if ≤ 5 km**, flagged `assigned_by_nearest=true`;
> 5 km → `county` empty, counted as unassigned, excluded from county
metrics but included in state port totals, count disclosed. Multiple
hits (shared-border artefact) → first by GEOID order, counted and
disclosed. County names normalised by stripping the " County" suffix
and asserted to match the 39 DOL/OFM county names exactly (any
mismatch is a hard pipeline error, not a silent join drop).

### 4.2 Coverage, benchmark, shortfall, priority composite

Latest month = last month in the county file (expected 2026-11; coder
freezes actual in `data_source.json`). Per county:

- `ports_per_1000_ev = 1000 × public_ports / ev_total` (primary);
  `ev_per_port = ev_total / public_ports` (readability inverse;
  null if ports = 0, never ∞ in CSVs).
- `dcfc_ports_per_1000_bev = 1000 × dcfc_ports / bev` (fast charging
  serves BEVs; PHEVs rarely DC-charge — stated wherever shown).
- `ports_per_100k_pop = 100000 × public_ports / pop_2026`.
- `ev_share_pct = 100 × ev_total / total_vehicles`.
- `dcfc_share_pct = 100 × dcfc_ports / public_ports` (null if 0 ports).

**Benchmark (frozen):** `benchmark_ports_per_1000_ev` = unweighted
**median** of the 39 county `ports_per_1000_ev` values (all counties
included; King cannot skew a median). Sensitivities published alongside:
state aggregate ratio (total ports incl. unassigned / state-file EV
total) and median excluding counties with <1,000 EVs.
`shortfall_ports = max(0, ceil(ev_total × benchmark/1000 − public_ports))`
— "ports to reach the median county's coverage", a relative gap,
**not** a demand-met claim. Also `shortfall_ports_aggregate_benchmark`
using the aggregate ratio, for sensitivity only.

**Priority composite (frozen, equal weights, pre-registered):**
percentile-rank each county on (a) `shortfall_ports`, (b) inverse
coverage `−ports_per_1000_ev`, (c) 36-month EV CAGR
`(ev_latest / ev_36_months_earlier)^(1/3) − 1` (latest 2026-11 vs
2023-11), (d) inverse DCFC coverage `−dcfc_ports_per_1000_bev`.
Percentile = `100 × (average_rank − 1) / (39 − 1)`, higher = higher
priority on every component; ties get average ranks; a missing
component (e.g. zero base EVs) gets percentile 50 and is flagged.
`priority_score = 0.25×(a+b+c+d)`; `priority_rank` 1 = highest score.
Publish the full 39-county table with every component, flag
`small_ev_base = ev_total < 1000` (ratio volatility), and publish rank
sensitivity to dropping component (c) (equal thirds over a/b/d):
Spearman ρ vs main rank and top-10 overlap count. No black-box score;
no weight tuning after seeing results.

### 4.3 EV forecast and ports-needed outlook

- **Series:** monthly WA EV total from state file `d886-d5q2`,
  2017-01 → 2026-11, 119 points (coder freezes actual span). Target
  `ev_total`; BEV/PHEV split carried for context, not modelled.
- **Holdout (frozen):** chronological, train 2017-01 → 2023-12
  (84 points), test 2024-01 → 2026-11 (35 points). No shuffling, no
  tuning on test. Models, all from scratch (numpy; no sklearn models —
  pin exists for parity only):
  (a) **Naïve:** last train value for every test month.
  (b) **Seasonal naïve:** `ŷ_t = y_{t−12} + mean YoY increment`, where
  mean YoY increment = mean of `y_s − y_{s−12}` over train months `s`
  with `s−12` in train; recursive — for `t−12` beyond train end use
  the model's own prediction, never actual test values.
  (c) **Log-linear trend OLS:** `log y ~ 1 + t_years`
  (`t_years` = months since series start / 12), `numpy` lstsq,
  predictions exponentiated.
  (d) **Ridge:** target `log y`; features `t_years`, annual Fourier
  K=2 (`sin/cos(2πk·month/12)`, k=1,2), lag-12 log-growth
  `log(y_{t−12}/y_{t−24})` (recursive with own predictions beyond
  train end, same rule as (b)); features standardised on train only;
  **alpha = 1.0 frozen**, intercept unpenalised, closed-form solve.
- **Metrics on test (level scale):** MAE, RMSE, WAPE, R², bias for all
  four models; losers published. **Winner = lowest WAPE**
  (pre-registered); tie within 0.05 pp → simpler model
  (naïve < seasonal naïve < log-trend < ridge).
- **Forecast:** refit winner on all 119 points, forecast **24 months**
  (expected 2026-12 → 2028-11). Approximate residual-based interval,
  labelled approximate/not calibrated: σ = std-dev (ddof=1) of winner
  holdout residuals; half-width at horizon h =
  `z × σ × sqrt(h/18)` (18 ≈ mean test horizon, so width matches
  holdout scale mid-forecast); 80% (z=1.2816) and 95% (z=1.9600)
  bounds, floored at 0.
- **Sensitivities (mandatory, published):** (i) refit winner excluding
  the last 2 months (end-of-series wobble, §3.2); (ii) refit winner on
  the county-summed series. Report 24-month-ahead EV total and % diff
  vs main forecast for each; headline stays the main forecast.
- **Ports needed:** hold today's **state aggregate** ratio
  `r = total public ports (incl. unassigned) / state EV total (latest)`
  — aggregate, not median, because this is a state-total question;
  the distinction is stated. `ports_needed_t = ceil(ev_forecast_t × r)`;
  `additional_ports_needed = ports_needed − current total ports`;
  implied required additions per year over the 24 months.
  **Additions pace:** mean annual ports opened over the last three
  complete calendar years (expected 2023–2025) from AFDC `Open Date`,
  survivor-biased label attached; 2026 year-to-date annualised shown
  separately, never blended. "Is the gap closing?" is answered by
  pace vs required additions with numbers, not adjectives.
- **Annual trajectory:** for each Dec 2017–2025 plus latest month:
  cumulative currently-open ports with `Open Date` ≤ that Dec 31
  (survivor-biased), state EV total that Dec, ports per 1,000 EVs.
  Missing `Open Date` stations counted and disclosed, excluded from
  the cumulative series only. Report what the data says (expect the
  ratio to fall as EV growth outruns charger growth — a hypothesis to
  test, not a conclusion to force).

### 4.4 Plan-vs-brief differences (plan wins)

1. **Chart rendering:** brief suggested a plotly choropleth; plan
   freezes all 5 committed PNGs as **matplotlib only** (choropleth
   drawn from the committed GeoJSON polygons directly), for static,
   reproducible, print-legible artefacts. Plotly remains the dashboard
   library (§7), where the interactive choropleth lives.
2. **Frozen where brief left open:** benchmark = median (aggregate as
   sensitivity), composite weights equal 0.25, percentile/tie/missing
   rules, seasonal-naïve and ridge-lag recursion rules, ridge
   alpha = 1.0, interval construction, additions-pace window
   (3 complete years), committed CSV layout (§5).
Everything else adopts the brief verbatim, including endpoints,
fallbacks, and caveats.

## 5. File tree (build only these; mirrors Day 41 exactly)

```
README.md  research_brief.md  plan.md  test_report.md
checkpoint-stage1-researcher.md  checkpoint-stage2-planner.md
checkpoint-stage3-coder.md  checkpoint-stage4-tester.md
checkpoint-stage5-optimizer.md  publisher_handoff.md
pyproject.toml  requirements.txt  .gitignore  .pre-commit-config.yaml  LICENSE
data/README.md  data/data_source.json
data/raw/afdc_wa_public_stations.csv        (slim, ~3,263 rows)
data/raw/wa_dol_ev_by_county_monthly.csv    (4,641 rows)
data/raw/wa_dol_ev_state_monthly.csv        (119 rows)
data/raw/wa_ofm_county_population.csv       (39 rows)
data/raw/wa_county_boundaries.geojson       (39 features, ~31 KB)
data/processed/{county_coverage,county_priority_ranking,
  stations_with_county,state_ev_monthly,holdout_metrics,
  holdout_predictions,ev_forecast_24m,forecast_sensitivity,
  annual_ports_trajectory}.csv
src/{__init__.py,data_pipeline.py,gap_model.py,make_charts.py,
  app.py,requirements.txt}
notebooks/analysis.ipynb
outputs/insights_summary.md
outputs/charts/01..05_*.png   (exactly 5, §6)
screenshots/dashboard.png     (real capture, <1 MB)
docs/methods_and_caveats.md
tests/{conftest.py,test_gap_model.py,test_pipeline.py,
  test_offline.py,test_make_charts.py,test_smoke.py}
```

Gitignored, never committed: `.venv/`, raw AFDC page cache
(`data/raw/afdc_page_*.csv` exact pattern), synthetic JSON, caches.
`.gitignore` = Day 41 list with its weather-cache pattern replaced by
the AFDC page pattern; it must NOT exclude `data/` or any committed
CSV/GeoJSON. `LICENSE` = Day 41 MIT (code); data licences stated
separately. `.pre-commit-config.yaml` copied verbatim from Day 41.
`pyproject.toml` mirrors Day 41 (ruff + black line-length 88, pytest
testpaths, coverage source `src`, mypy strict-by-default
`disallow_untyped_defs = true`; header updated to Day 42).

### 5.1 Raw CSV schemas (slim committed extracts; exact columns)

- `afdc_wa_public_stations.csv`:
  `station_id,station_name,city,zip,latitude,longitude,open_date,ports_l1,ports_l2,ports_dcfc,ports_total,connector_types,network,access_code,status_code,date_last_confirmed`
- `wa_dol_ev_by_county_monthly.csv`:
  `date,county,bev,phev,ev_total,total_vehicles` (date = month-end)
- `wa_dol_ev_state_monthly.csv`:
  `date,bev,phev,ev_total,total_vehicles` (extra source columns
  dropped; if `total_vehicles` absent in source, column omitted and
  noted in `data/README.md` — coder freezes actual)
- `wa_ofm_county_population.csv`:
  `county,pop_2020,pop_2023,pop_2024,pop_2025,pop_2026`
- `wa_county_boundaries.geojson`: as fetched (NAME, GEOID, geometry).

### 5.2 Processed CSV schemas (exact columns, deterministic sort/format)

- `county_coverage.csv` (39 rows, sort county asc):
  `county,geoid,stations,public_ports,ports_l1,ports_l2,ports_dcfc,dcfc_share_pct,ev_total,bev,phev,total_vehicles,ev_share_pct,population_2026,ports_per_1000_ev,ev_per_port,dcfc_ports_per_1000_bev,ports_per_100k_pop,benchmark_ports_per_1000_ev,shortfall_ports,shortfall_ports_aggregate_benchmark,small_ev_base`
- `county_priority_ranking.csv` (39 rows, sort priority_rank asc):
  `priority_rank,county,priority_score,pct_shortfall,pct_inverse_coverage,pct_ev_cagr_36m,pct_inverse_dcfc_coverage,shortfall_ports,ports_per_1000_ev,ev_cagr_36m_pct,dcfc_ports_per_1000_bev,ev_total,small_ev_base,priority_rank_no_cagr`
- `stations_with_county.csv` (one row per station, sort station_id):
  `station_id,city,latitude,longitude,open_date,ports_total,ports_dcfc,is_dcfc,county,assigned_by_nearest`
  (`county` empty + `assigned_by_nearest=false` = unassigned >5 km)
- `state_ev_monthly.csv` (119 rows, sort date):
  `date,bev,phev,ev_total,total_vehicles,county_sum_ev_total,county_vs_state_gap_pct`
  (county sum + gap carried every month so the ~2.9% discrepancy is
  auditable, not just latest-month)
- `holdout_metrics.csv` (4 rows, sort wape_pct asc):
  `model,mae,rmse,wape_pct,r2,bias,is_winner`
  (`model` ∈ `naive,seasonal_naive,log_trend,ridge_fourier`)
- `holdout_predictions.csv` (35 rows, sort date):
  `date,actual_ev_total,pred_naive,pred_seasonal_naive,pred_log_trend,pred_ridge_fourier`
- `ev_forecast_24m.csv` (24 rows, sort date):
  `date,horizon_months,ev_forecast,ev_lower_80,ev_upper_80,ev_lower_95,ev_upper_95,ports_needed_hold_ratio,additional_ports_needed`
- `forecast_sensitivity.csv` (3 rows: `main,exclude_last_2_months,county_sum_series`):
  `variant,winner_model,forecast_end_date,ev_forecast_end,diff_vs_main_pct,ports_needed_end`
- `annual_ports_trajectory.csv` (Dec 2017–2025 + latest month):
  `period_end,cumulative_ports_open_survivor,ports_opened_in_year_survivor,state_ev_total,ports_per_1000_ev_state`

Floats written with fixed rounding per column (ratios 4 dp, pct 2 dp,
scores/percentiles 2 dp, forecasts 1 dp); integers as integers; booleans
`true/false`; missing = empty field, never `inf`/`NaN` strings.
Offline rebuild byte-identical (§3.6) depends on this determinism.

### 5.3 Per-file responsibilities

- `src/data_pipeline.py` — fetch (17 AFDC pages + 2 DOL + 1 OFM + 1
  TIGERweb call, retry/backoff, sleep, UA, key from env/`DEMO_KEY`),
  cache raw AFDC pages, slim to raw CSVs/GeoJSON, county assignment,
  write processed CSVs + `data_source.json`; `--offline`/`--use-cache`
  rebuild from committed raw, byte-identical, no `data_source.json`
  clobber. Deterministic float formatting/sort.
- `src/gap_model.py` — pure domain logic, no I/O/network:
  point-in-polygon, haversine, nearest-county assignment, coverage
  metrics, benchmark/shortfall, percentile composite + sensitivity,
  CAGR, four forecast models, holdout split, metrics
  (MAE/RMSE/WAPE/R²/bias), winner rule, interval, ports-needed.
  Fully unit-testable.
- `src/make_charts.py` — reads processed CSVs + GeoJSON only, writes
  exactly the 5 PNGs (§6), **matplotlib only**, legible at README
  width, titles/units/attribution/caveat footnotes on maps.
- `src/app.py` — Streamlit dashboard (§7), reads processed CSVs +
  GeoJSON only, no network, no recomputation that can drift from
  committed numbers.
- `src/__init__.py` — package marker (mypy canonical `src.*` names;
  fallback bare imports keep `# type: ignore[no-redef]` per AGENTS.md).
- `notebooks/analysis.ipynb` — executed, 0 errors; first code cell
  resolves root from notebook location (`_find_root()` checking for
  `data/processed/county_coverage.csv`), never `Path.cwd()` alone;
  reproduces headline numbers from committed CSVs.
- `README.md` — problem, questions, headline findings (every number
  verified vs committed CSVs), 5 charts + screenshot embedded, data
  sources/licences/attribution, methods summary, caveats (§3.5) up
  front, run instructions (venv, pipeline live + `--offline`, app,
  tests).
- `data/README.md` — provenance, endpoints, layout/columns/units, size
  rule, cache/regeneration, licences. `docs/methods_and_caveats.md` —
  assignment rule, benchmark/composite definitions, forecast spec,
  survivor bias, county-vs-state gap, what this is not for.
- `outputs/insights_summary.md` — 3–5 findings with numbers,
  implications, limitations, next actions. `test_report.md`,
  checkpoints 3–5, `publisher_handoff.md` — per AGENTS.md handoff
  format (produced / verified numbers / gaps / next first step).

## 6. Charts (exactly 5, matplotlib only; 01 + 02 + 03 are the roadmap deliverable)

1. `01_choropleth_ports_per_1000_ev.png` — **coverage map:** county
   choropleth of `ports_per_1000_ev` from committed GeoJSON polygons
   (sequential scale, colourbar with units, county labels for largest/
   smallest, small-EV-base counties hatched or marked, attribution +
   "coverage ≠ demand met" footnote).
2. `02_station_scatter_map.png` — **station map:** every station
   lat/lon over county outlines, marker size ∝ ports, colour DCFC vs
   L2/L1-only, legend, unassigned stations shown in a distinct marker
   if any.
3. `03_priority_top10_shortfall.png` — **priority-location analysis:**
   top-10 priority counties, horizontal bars = `shortfall_ports`,
   annotated with priority rank/score and 36-month EV CAGR %.
4. `04_ev_holdout_and_forecast.png` — monthly EV history, holdout
   actual vs 4 models (test block shaded, winner + WAPEs annotated),
   then 24-month winner forecast with 80/95% interval band.
5. `05_annual_ports_per_1000_ev_trajectory.png` — annual state ports
   per 1,000 EVs (Dec points + latest) with cumulative survivor ports
   and EV total on secondary panels/axes; survivor-bias label on-chart.

## 7. Dashboard spec (`src/app.py`)

Wide layout, title + caption stating public ports vs registered EVs,
geography and latest month. KPI row: total public stations/ports,
state ports per 1,000 EVs, median county ratio (benchmark), total
shortfall ports, forecast EV total at +24 months + additional ports
needed. Controls: county multiselect (coverage table), metric selector
(ports/1,000 EV · DCFC/1,000 BEV · ports/100k pop) driving the map,
top-N slider for priority table. Plotly panels: interactive county
choropleth (GeoJSON, hover = county, ratio, shortfall, EVs, ports),
station scatter map, priority table with all components, coverage
table, EV history + holdout + forecast chart, annual trajectory.
Caveat banner (`st.warning`): coverage ≠ demand met, no
utilisation/home-charging/corridor data, survivor-biased open dates,
county-vs-state EV gap, small-county volatility. Must render from
committed CSVs/GeoJSON with no network and no indexing on un-reset
frames (Day 1 `idxmin` lesson).

## 8. Success checklist (publisher gate; dependencies/venv frozen here)

Dependencies: Python **3.12** (3.12.3 on this VM). Pins exactly Day 41,
in both `requirements.txt` and `src/requirements.txt` (identical files,
header updated to Day 42): `pandas==3.1.1 numpy==2.5.5
matplotlib==3.11.2 plotly==7.1.0 streamlit==1.67.0 requests==2.34.2
pytest==9.2.0 pytest-cov==7.1.0 jupyter==1.1.1 nbformat==5.11.1
scikit-learn==1.9.1 scipy==1.18.1`. No new dependency (GIS and models
from scratch). Dev tools pinned once in portfolio-root
`requirements-dev.txt` (ruff 0.17.4, black 26.10.1, mypy 2.4.1,
pytest-cov 7.1.0, pre-commit 4.7.0). Venv: `/usr/bin/python3 -m venv
.venv` inside the day folder (`include-system-site-packages = false`),
then `.venv/bin/pip install -r requirements.txt -r
../../requirements-dev.txt`. Coder hands off with this venv working;
tester installs nothing ("blocked: no venv" if missing);
optimizer/publisher reuse it.

- [ ] Live fetch once (17 AFDC CSV pages `developer.nlr.gov` + DOL
      county/state + OFM + TIGERweb, endpoints verbatim §3); committed
      raw slim CSVs/GeoJSON + processed CSVs + `data_source.json`
      provenance (URLs key-redacted, hashes, row counts, actual
      station/port totals, unassigned/nearest counts,
      county-vs-state reconciliation, `synthetic: false` unless a
      §3.6 fallback fired and is labelled).
- [ ] Every committed file <1 MB, day data total <5 MB; raw AFDC pages
      cache-only/gitignored by exact pattern; `.gitignore` does NOT
      exclude `data/`; no secrets/keys anywhere (`DEMO_KEY` public
      fallback named, personal key never committed).
- [ ] Pipeline live run and `--offline` rebuild byte-identical
      (hashes compared), offline does not clobber `data_source.json`.
- [ ] Headlines answer §2: coverage spread + King absolute-vs-ratio
      contrast, benchmark + total/top shortfalls, top-10 priority
      table with all components + no-CAGR sensitivity (Spearman,
      overlap), holdout table 4 models × MAE/RMSE/WAPE/R²/bias with
      winner by pre-registered WAPE, 24-month forecast + interval +
      both sensitivities, ports-needed vs additions pace, annual
      trajectory. Caveats (§3.5) front and centre everywhere.
- [ ] Exactly 5 legible matplotlib charts (§6) embedded in README;
      notebook executed via nbconvert, 0 error cells, root resolved
      from notebook location.
- [ ] `black --check` + `ruff check` clean; `mypy src tests` clean run
      from inside the day folder; pytest passes from repo root AND day
      folder with `--cov=src --cov-fail-under=30`; single pinned
      coverage figure (2 dp) identical in README, test report,
      checkpoints, root README/CHANGELOG.
- [ ] One metric hand-validated independently from committed CSVs
      (e.g. one county's `ports_per_1000_ev` + `shortfall_ports`, or
      winner WAPE), diff ≈ 0, recorded in `test_report.md`.
- [ ] Streamlit smoke on fresh port ≥8502 (never 8501): HTTP 200 on
      `/` and `/_stcore/health`, clean log, real full-page screenshot
      `screenshots/dashboard.png` <1 MB, server killed, port verified
      free; port/statuses/size recorded.
- [ ] README renders; every referenced file exists (frozen-tree
      check); every published number verified vs committed CSVs.
- [ ] `python agents/orchestrator.py --day 42 validate` = **11/11**
      from portfolio root.

## 9. Tests spec

- `tests/conftest.py` — root/path fixtures, tiny synthetic frames and
  toy polygons (in-memory only), committed-CSV loaders.
- `tests/test_gap_model.py` — point-in-polygon (inside/outside/hole/
  multipolygon/border), haversine known distance, nearest-assignment
  5 km cap + flag, coverage metrics incl. zero-port/zero-EV guards,
  median benchmark + shortfall ceil, percentile composite (ties,
  missing → 50, equal weights), CAGR, no-CAGR sensitivity, four
  forecast models on known series (recursion never reads test
  actuals), holdout split 84/35 chronological no overlap, metrics on
  hand-computed values, winner/tie rule, interval widening in h,
  ports-needed ceil.
- `tests/test_pipeline.py` — AFDC page concat/dedupe by ID, port-sum
  blank handling, county-name normalisation + 39-county assert,
  Socrata/OFM parsing fixtures (incl. Incorporated-King trap row
  excluded), schema/columns/units of committed CSVs, 39 coverage rows,
  latest-month bounds, no `inf`/`NaN` strings in processed CSVs.
- `tests/test_offline.py` — `--offline` rebuild into tmp dir is
  byte-identical to committed processed CSVs; `data_source.json` not
  clobbered; no network calls (monkeypatched/blocked).
- `tests/test_make_charts.py` — exactly 5 PNGs, non-trivial size,
  valid PNG signature; chart functions run on fixture data.
- `tests/test_smoke.py` — app imports, processed CSVs + GeoJSON load,
  KPI values finite, 39 GeoJSON features; dashboard data paths resolve
  from day root.
No test hits the network; no test edits code to pass.

## 10. Root README / CHANGELOG spec (optimizer prepares, publisher ships)

- Root `README.md` progress table: replace `| 42–60 | … | Planned |`
  with a Day 42 row — `[42](day-42-ev-charging-infrastructure-gap-analyzer/)`
  | EV Charging Infrastructure Gap Analyzer — WA public ports vs
  registered EVs by county, latest month, headline benchmark/shortfall/
  priority county/forecast winner WAPE, pytest n/n | Energy &
  Sustainability | ✅ Done (2026-12-19) | followed by
  `| 43–60 | See the roadmap catalog | — | Planned |`. Add a "Day 42
  headline findings" paragraph mirroring Day 41's format
  (sources/licences, numbers, caveats, tests/coverage). **Diff against
  live root files first** (Day 40 stale-root warning) — apply only
  Day 42 additions, keep live wording for Days ≤41 if it differs.
- Root `CHANGELOG.md`: new top entry `## 2026-12-19 — Day 42: EV
  Charging Infrastructure Gap Analyzer`, one dense paragraph mirroring
  Day 41: sources/window/rows, methods (point-in-polygon assignment,
  median benchmark, equal-weight composite, holdout), headline
  numbers, caveats, pytest/coverage, black/ruff/mypy, validate 11/11,
  offline byte-identical. Same live-diff rule. No headline number is
  invented before the tester verifies it.

## 11. Staging batches spec (publisher; no push by Stages 2–5)

Parent browser-uploads to `vinodvicki/60-day-data-ai-portfolio` main,
one commit per numbered group in order, repo-relative paths preserved,
binaries first, staged copies sha256-verified byte-identical to the
day folder, `PUSH_PLAN.md` with expected live head + commit messages
(mirror Day 41's 13 groups): 01-charts (5 PNGs) · 02-screenshot ·
03-data-provenance (`data/README.md`, `data_source.json`) ·
04-data-raw (4 CSVs + GeoJSON) · 05-data-processed (9 CSVs) ·
06-day-root (README, brief, plan, test_report, checkpoints 1–5,
publisher_handoff, pyproject, requirements, .gitignore,
.pre-commit-config, LICENSE) · 07-docs · 08-notebook · 09-insights ·
10-src (6 files) · 11-tests (6 files, message carries pytest +
coverage) · 12-root-readme · 13-changelog. Commit messages:
`Day 42: <group description>` as in Day 41 plan. Frozen-tree check
immediately before staging; verify live page renders after push.
Only the publisher role touches GitHub; this plan authorises no push.
