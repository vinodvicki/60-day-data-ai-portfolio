# Day 42 — Research brief (Stage 1 Researcher, 2026-12-19)

Roadmap entry (exact): **DAY 42 | EV Charging Infrastructure Gap Analyzer** —
"Map available public charging sites against aggregate EV demand or
population indicators. Deliverable: Charging coverage map and
priority-location analysis. Core skills: Time-series prediction, GIS,
data visualization. Suggested data: EIA Open Data; NREL resources;
alternative-fuel station data."

All work original; endpoints below verified once by small probes on
2026-12-19 (no full fetch — that is the coder's job). Later roles copy
these verbatim, never re-search (AGENTS.md token rule).

## Design chosen (one coherent geography: Washington state, 39 counties)

Public charging **ports** (AFDC) vs registered **EVs** (WA DOL, monthly
by county) vs **population** (WA OFM), all at county level. Charger
geography = denominator geography: AFDC has no county field, so stations
are assigned to counties by point-in-polygon against Census county
boundaries (original ray-casting code, no new dependency). All sources
real, no registration; the only key is the public `DEMO_KEY`.

### 1. AFDC / NLR Alternative Fuel Stations — public EV charging in WA

- **Domain trap, verified live:** `developer.nrel.gov` returned an empty
  reply (curl error 52, HTTP 000). The working host is
  **`developer.nlr.gov`** (NLR rebrand). Use it everywhere.
- Endpoint (copy verbatim; CSV format, paginated):
  `https://developer.nlr.gov/api/alt-fuel-stations/v1.csv?api_key=DEMO_KEY&fuel_type=ELEC&state=WA&access=public&status=E&limit=200&offset={0,200,...,3200}`
- Probe results 2026-12-19:
  - `total_results` **3,263** public, available (status `E`) WA electric
    stations; `station_counts` total **9,223 ports**. All-access total
    3,513 stations / 10,283 ports (private = only 250 stations — public
    scope loses little, and public is the roadmap word). Planned
    (status `P`) = 10 stations — exclude from coverage, may mention.
  - DC-fast subset (`ev_charging_level=dc_fast`): **565 stations /
    2,502 DCFC ports** — the fallback scope if pagination ever fails.
  - `limit=500` and `limit=1000` → **HTTP 422 "Limit cannot exceed
    200"**. So WA needs **17 pages** at limit 200. CSV page 1:
    HTTP 200, 70,791 bytes, 200 rows, 76 columns. (JSON page = 672,702
    bytes — use CSV.) Pages appear ordered by station ID ascending
    (page 1 IDs 33717→116097, open years mostly 2008–2018); dedupe by
    `ID` anyway and assert 3,263 unique IDs.
  - Rate limit: response headers `X-Ratelimit-Limit: 10`,
    `X-Ratelimit-Remaining: 9` on every probe (remaining did not
    decrement across ~10 probe calls; window undocumented in-probe).
    Coder: sequential pages with a short sleep, exponential backoff on
    429/5xx, optional env override `NREL_API_KEY` (free registered key)
    falling back to `DEMO_KEY`, cache pages, `--offline` thereafter.
    Never hard-code a personal key.
  - Fields used (CSV header names verbatim): `ID`, `Station Name`,
    `City`, `ZIP`, `Latitude`, `Longitude`, `Open Date`,
    `EV Level1 EVSE Num`, `EV Level2 EVSE Num`, `EV DC Fast Count`,
    `EV Connector Types`, `EV Network`, `Access Code`, `Status Code`,
    `Date Last Confirmed`. Page 1: 0 blank `Open Date`, 0 blank
    latitude; ports L1/L2/DCFC = 11/462/162 on that page.
  - **No power (kW) in CSV**; JSON `ev_charging_units[].connectors`
    carries `power_kw` but frequently `null` (seen in probe). Do not
    invent kW — capacity is expressed as port counts by level and DCFC
    share. A "port" = one EVSE connector count as reported; stations
    ≠ ports, always state which.
  - **Survivorship trap:** the API lists stations open *today*.
    Cumulative ports by `Open Date` is therefore a lower bound on the
    historical fleet (closed stations are absent) and recent-year
    additions are the most complete. Label every open-date series
    "currently-open stations by open date (survivor-biased)".
  - Licence/terms: U.S. DOE AFDC data via NLR developer API;
    attribution "U.S. Department of Energy, Alternative Fuels Data
    Center (AFDC), via NLR". Code MIT; data keeps its own terms.
    The AFDC website bulk download (`https://afdc.energy.gov/data_download`,
    HTTP 200) requires a contact-info form — not reproducible, do not
    use. There is no working `v1/all.csv` (HTTP 422, "Invalid 'id'").

### 2. WA DOL EV registrations by county, monthly — the demand denominator

- Dataset `3d5d-sdqb` "Electric Vehicle Population Size History By
  County", Socrata, **no key**, licence **ODbL 1.0**, attribution
  Washington State Department of Licensing.
- Aggregate server-side (copy verbatim; returns 119 months × 39
  counties = 4,641 rows):
  `https://data.wa.gov/resource/3d5d-sdqb.json?$select=date,county,sum(battery_electric_vehicles_bevs_) as bev,sum(plug_in_hybrid_electric_vehicles_phevs_) as phev,sum(electric_vehicle_ev_total) as ev_total,sum(total_vehicles) as total_vehicles&$where=state='WA'&$group=date,county&$order=date,county&$limit=50000`
  (URL-encode in code via `requests` params; `vehicle_primary_use` is
  Passenger/Truck — the sums combine both, which is intended.)
- Probe results: HTTP 200; WA rows span **2017-01-31 → 2026-11-30**
  (119 month-ends), **39 counties**. Latest month (2026-11) WA county
  sum = **296,925 EVs** / 5,918,333 total vehicles. Top counties in
  the current snapshot: King 145,883 · Snohomish 38,416 · Pierce
  25,670 · Clark 19,432 (King ≈ half the state fleet — expect it to
  dominate every absolute ranking; ratio metrics must accompany it).
- **Filters that matter:** the raw dataset (37,950 rows) includes
  out-of-state garaging rows (e.g. Franklin County, PA) — always
  `state='WA'`. County-sum total (296,925) does **not** equal the
  state-history total below (305,661): a ~2.9% gap the coder must
  reconcile and disclose, never silently mix. Use the county file for
  county denominators, the state file for the state series.
- **End-of-series wobble:** county EV sum Oct 2026 = 298,552 → Nov =
  296,925, and total vehicles fell 6.09M (Sep) → 5.92M (Nov) —
  registration-expiry churn and/or revision. Flag it; run the forecast
  sensitivity excluding the last 2 months and report both.
- State cross-check series `d886-d5q2` "Electric Vehicle Population
  Size History" (ODbL, no key): 119 rows, 2017-01-31 → 2026-11-30;
  latest BEV 246,636 + PHEV 59,025 = **305,661**. Endpoint:
  `https://data.wa.gov/resource/d886-d5q2.json?$order=date&$limit=500`
- The vehicle-level snapshot `f6w7-q2d2` (305,661 rows, VIN prefixes,
  model year, ZIP) is **not used**: model year is fleet vintage, not
  registration date (survivorship-biased as a time series), and
  aggregate history is cleaner and smaller. Mention as rejected.

### 3. WA OFM county population — secondary denominator

- Dataset `2hia-rqet` "WAOFM - April 1 - Population by State, County
  and City, 1990 to Present", Socrata no key, licence **Public
  Domain**. Columns `pop_1990`…`pop_2026` (April-1 estimates).
- Exact county rows (copy verbatim; probe returned exactly 39):
  `https://data.wa.gov/resource/2hia-rqet.json?$select=county,jurisdiction,pop_2020,pop_2023,pop_2024,pop_2025,pop_2026&$where=jurisdiction=county||' County'&$limit=50`
- **Trap:** `jurisdiction like '% County'` also matches "Incorporated
  King County" (2,174,160 in 2026) alongside "King County"
  (2,424,700). The equality filter above (equivalently backticked
  `` `filter`='1' ``; bare `filter` is a SoQL keyword → HTTP 400)
  avoids double-counting. Probe: King 2,424,700 · Pierce 967,000 ·
  Snohomish 879,700 · Spokane 570,600 (pop_2026).

### 4. Census TIGERweb county boundaries — GIS layer

- Endpoint (copy verbatim):
  `https://tigerweb.geo.census.gov/arcgis/rest/services/TIGERweb/State_County/MapServer/1/query?where=STATE='53'&outFields=NAME,GEOID&returnGeometry=true&f=geojson&maxAllowableOffset=0.01&geometryPrecision=4`
- Probe: HTTP 200, **30,989 bytes, 39 features** (generalised
  polygons, `NAME` like "King County", `GEOID` like "53033"). Small
  enough to commit as-is (<1 MB rule). U.S. Census Bureau public data;
  attribute it. Generalisation (0.01°) means border/coastal stations
  may fall just outside every polygon: report the unassigned count,
  then assign those to the nearest county polygon (min distance to
  polygon vertices, haversine) only if within a stated cap (e.g.
  5 km) and flag them `assigned_by_nearest=true`. Never drop silently.
- Point-in-polygon (ray casting over Polygon/MultiPolygon rings) and
  haversine are implemented from scratch with numpy — no
  geopandas/shapely (not in the pinned set; GIS skill is demonstrated
  by the implementation, not a library import).

## Alternatives checked and rejected

- **Census ACS API** (`api.census.gov/data/2023|2024/acs/acs5`,
  `B01003_001E` by WA county): **HTTP 302 → `/data/missing_key.html`**
  without a key (verified twice). No-key route is dead; OFM replaces
  it for population. Do not re-probe; no income covariate this day.
- **OpenStreetMap Overpass** (`amenity=charging_station`): probes to
  `overpass-api.de` and the kumi mirror hung/timed out from this VM
  with no response. Also volunteer-completeness bias, inconsistent
  `capacity`/power tags, no reliable open date. Rejected.
- **Bundesnetzagentur Ladesäulenregister CSV**: guessed legacy URL →
  HTTP 404; German registry would need a German denominator
  (KBA/Destatis) and a new boundary layer for no gain over WA.
  Rejected without further search (one-verification rule).
- **UK DfT chargepoint statistics**: local-authority quarterly counts
  exist, but no site-level lat/lon + open-date in the headline series
  and a second country's denominators; WA design is strictly richer.
  Not probed beyond this assessment — do not claim UK numbers.
- **California**: Socrata catalog search on `data.ca.gov` for
  "electric vehicle" returned no datasets; CA AFDC volume would also
  multiply DEMO_KEY pagination. Rejected.
- **EIA API v2**: needs a registered key (Day 40: HTTP 403
  `API_KEY_MISSING`); EIA has no station-level charging geography.
  Avoid — do not re-probe.

## Design recommendation (planner: freeze or explicitly override)

- **Coverage/gap metrics (county, latest month):**
  primary `ports_per_1000_ev = 1000 × public_ports / ev_total`
  (and its inverse `ev_per_port` for readability);
  `dcfc_ports_per_1000_bev` (fast charging serves BEVs; PHEVs rarely
  DC-charge — state this); `ports_per_100k_pop` (OFM pop_2026);
  `ev_share_pct = ev_total / total_vehicles`. Benchmark = state
  median county ratio (and state aggregate ratio as sensitivity —
  King skews the aggregate). `shortfall_ports = max(0, ceil(ev_total
  × benchmark_ports_per_ev − ports))`: "ports to reach the median
  county's coverage", a relative gap, **not** a demand-met claim.
- **Priority ranking (transparent composite, pre-registered):**
  percentile-rank each county on (a) shortfall_ports, (b) inverse
  ports_per_1000_ev, (c) 36-month EV CAGR (county history),
  (d) inverse dcfc_ports_per_1000_bev; score = mean of percentiles.
  Publish the top-10 table with every component shown, flag counties
  with <1,000 EVs (ratio volatility), and show rank sensitivity to
  dropping component (c). No black-box score.
- **Maps (roadmap deliverable):** (1) choropleth of
  ports_per_1000_ev by county (plotly, committed GeoJSON) with
  shortfall in hover; (2) station scatter (lat/lon, sized by ports,
  coloured DCFC vs L2-only) over county outlines (matplotlib);
  (3) priority top-10 bar (shortfall ports) + EV growth. Plus
  time-series chart below. ≥2 required; these map 1:1 to the roadmap.
- **Time-series prediction (core skill):** monthly WA EV total,
  2017-01→2026-11 (119 points, state file `d886-d5q2`; county file
  summed as sensitivity). Chronological holdout: train
  2017-01→2023-12 (84), test 2024-01→2026-11 (35). Models from
  scratch (numpy/sklearn already pinned): (a) naïve last-value;
  (b) seasonal naïve (same month, prior year, +mean YoY increment —
  define exactly in plan); (c) log-linear trend OLS; (d) ridge on
  trend + annual Fourier (K=2) + lag-12 growth. Winner by **WAPE**
  on test (pre-registered), MAE/RMSE/R² also published, losers shown.
  Then refit winner on all data, forecast 24 months with a residual-
  based interval, and translate to infrastructure: ports required to
  hold today's state ports-per-1,000-EV at forecast EV levels vs the
  recent (2023–2026) annual port-additions pace from AFDC open dates
  (survivor-bias caveat attached) — "is the gap closing?" answered
  with numbers, not adjectives. Also plot annual ports-per-1,000-EV
  trajectory (Dec EV vs ports opened ≤ Dec) — expect it to fall as
  EV growth outruns charger growth; report what the data says.
- **Data size (<1 MB/file, <5 MB/day):** commit slim CSVs only —
  stations (3,263 rows, ~12 cols, ≈350 KB), county EV history
  (4,641 rows, ≈300 KB), state EV history (119 rows), OFM counties
  (39 rows), county GeoJSON (31 KB), `data_source.json` (exact URLs,
  fetch date, row counts, SHA-256 of raw page caches). Raw AFDC CSV
  pages (17 × ~71 KB) are cache-only (`.gitignore`d, regenerable);
  `--offline` runs from committed CSVs. Total committed ≈1 MB.
- **Dependencies:** Day 41 pins verbatim (pandas 3.1.1, numpy 2.5.5,
  matplotlib 3.11.2, plotly 7.1.0, streamlit 1.67.0, requests 2.34.2,
  pytest 9.2.0, pytest-cov 7.1.0, jupyter 1.1.1, nbformat 5.11.1,
  scikit-learn 1.9.1, scipy 1.18.1; pyproject ruff/black 88, mypy
  strict-by-default). No new dependency.
- **Fallbacks (in order):** (i) AFDC pagination/rate-limit failure →
  DCFC-only scope (565 stations, 3 pages, `ev_charging_level=dc_fast`),
  relabelled "DC fast-charging gap"; (ii) TIGERweb failure → scatter
  map + ZIP-prefix aggregation, county table dropped with disclosure;
  (iii) WA Socrata failure → retry with backoff, then OFM population
  denominator only; (iv) synthetic (seed 42, labelled in
  `data_source.json`) only if everything fails, never overwriting
  real data.

## Caveats (must appear in README/methods, not buried)

- Coverage ≠ demand met: no utilisation, pricing, reliability,
  queueing, home/workplace charging (the majority of charging), or
  through-traffic/corridor demand in any source. A low ratio flags
  where to look, not proof of unmet demand; a high ratio in a rural
  county may reflect corridor DCFC serving non-residents.
- AFDC completeness depends on network/operator reporting and
  verification (`Date Last Confirmed`); small non-networked sites are
  under-counted. Public ≠ free, public ≠ 24/7 (`Access Days Time`).
- Registered EVs are garaged-address counts, not where charging
  happens; PHEVs charge differently from BEVs (hence BEV-only DCFC
  metric). Population is April-1 OFM estimate, EV is month-end DOL —
  small timing mismatch, stated.
- Open-date history is survivor-biased (above); county-vs-state EV
  totals differ ~2.9% (above); generalised boundaries + nearest-
  assignment flags (above); King County dominance — always pair
  absolute shortfall with ratio metrics.

## Handoff to planner

Exact endpoints/params/definitions above; reuse, do not re-search.
First step: freeze the file tree and §8 success checklist in
`plan.md`, deciding explicitly: benchmark (median vs aggregate),
composite weights (equal recommended), holdout split, and committed
CSV layout within the size rule.
