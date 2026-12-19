# Day 42 data — provenance, layout, licences

Geography throughout: **Washington state, 39 counties**. All data is
real (`synthetic: false`), fetched live once on 2026-12-19. Exact
URLs (key redacted), fetch timestamp, row counts, raw-page SHA-256
hashes, assignment counts and the county-vs-state EV reconciliation
are in [`data_source.json`](data_source.json).

## Sources

| Source | Endpoint (verbatim; key redacted) | Licence / attribution |
|---|---|---|
| AFDC public EV stations, WA | `https://developer.nlr.gov/api/alt-fuel-stations/v1.csv?api_key=REDACTED&fuel_type=ELEC&state=WA&access=public&status=E&limit=200&offset={0,200,...,3200}` | U.S. Department of Energy, Alternative Fuels Data Center (AFDC), via NLR |
| WA DOL EV by county, monthly | `https://data.wa.gov/resource/3d5d-sdqb.json` aggregated server-side with `$where=state='WA'`, `$group=date,county` | ODbL 1.0 — Washington State Department of Licensing |
| WA DOL EV state history | `https://data.wa.gov/resource/d886-d5q2.json?$order=date&$limit=500` | ODbL 1.0 — Washington State Department of Licensing |
| WA OFM county population | `https://data.wa.gov/resource/2hia-rqet.json` with exact-county filter `jurisdiction=county\|\|' County'` | Public Domain — Washington State Office of Financial Management |
| Census TIGERweb boundaries | `https://tigerweb.geo.census.gov/arcgis/rest/services/TIGERweb/State_County/MapServer/1/query?where=STATE='53'&outFields=NAME,GEOID&returnGeometry=true&f=geojson&maxAllowableOffset=0.01&geometryPrecision=4` | U.S. Census Bureau public data |

The AFDC host is `developer.nlr.gov` (`developer.nrel.gov` returned
an empty reply when probed). The API key is the public `DEMO_KEY`
unless `NREL_API_KEY` is set in the environment; no personal key is
ever committed. `limit` cannot exceed 200 (HTTP 422), so Washington
needs 17 sequential CSV pages with sleep and exponential backoff on
429/5xx.

## Raw files (committed, slim extracts)

- `raw/afdc_wa_public_stations.csv` — 3,263 rows:
  `station_id,station_name,city,zip,latitude,longitude,open_date,ports_l1,ports_l2,ports_dcfc,ports_total,connector_types,network,access_code,status_code,date_last_confirmed`.
  Ports per station = L1 + L2 + DCFC, blank counts treated as 0.
  Total 9,223 ports. The 17 raw API pages are cache-only
  (`raw/afdc_page_*.csv`, gitignored, SHA-256 per page in
  `data_source.json`); a live run reuses the cache unless
  `--refresh` is passed.
- `raw/wa_dol_ev_by_county_monthly.csv` — 4,641 rows
  (119 months × 39 counties, 2017-01-31 to 2026-11-30):
  `date,county,bev,phev,ev_total,total_vehicles` (month-end dates;
  Passenger + Truck primary use combined, as intended).
- `raw/wa_dol_ev_state_monthly.csv` — 119 rows:
  `date,bev,phev,ev_total`. The source dataset has **no**
  `total_vehicles` column, so it is omitted here (per plan §5.1)
  and left empty in the processed state series.
- `raw/wa_ofm_county_population.csv` — 39 rows:
  `county,pop_2020,pop_2023,pop_2024,pop_2025,pop_2026`
  (April-1 estimates; `pop_2026` is the denominator used). The
  exact-county filter excludes the "Incorporated King County" trap
  row that would double-count King.
- `raw/wa_county_boundaries.geojson` — 39 features, 30,989 bytes,
  as fetched (`NAME`, `GEOID`, generalised geometry).

## Processed files (deterministic; `--offline` rebuilds byte-identically)

- `processed/county_coverage.csv` — 39 counties: stations/ports by
  level, EVs, population, ports per 1,000 EVs, EVs per port, DCFC
  ports per 1,000 BEVs, ports per 100k population, EV share,
  median benchmark, shortfalls (median and aggregate benchmarks),
  `small_ev_base` flag.
- `processed/county_priority_ranking.csv` — 39 counties by priority
  rank with every composite component percentile and the no-CAGR
  sensitivity rank.
- `processed/stations_with_county.csv` — one row per station with
  assigned county (empty = unassigned, 1 station) and
  `assigned_by_nearest` flag (0 stations).
- `processed/state_ev_monthly.csv` — 119 months with the county sum
  and `county_vs_state_gap_pct` (= 100 × (state − county sum) /
  state) carried every month; latest 2.86%.
- `processed/holdout_metrics.csv` / `holdout_predictions.csv` —
  4 models × MAE/RMSE/WAPE/R²/bias on the 35-month chronological
  holdout, winner flagged.
- `processed/ev_forecast_24m.csv` — 24-month winner forecast with
  approximate 80/95% intervals and ports needed to hold today's
  state aggregate ratio.
- `processed/forecast_sensitivity.csv` — main vs
  exclude-last-2-months vs county-sum-series forecasts.
- `processed/annual_ports_trajectory.csv` — December 2017–2025 plus
  Nov 2026: cumulative currently-open ports by open date
  (**survivor-biased** lower bound), ports opened in year, state
  EVs, ports per 1,000 EVs.

Floats use fixed rounding (ratios 4 dp, percentages/scores 2 dp,
forecasts 1 dp); booleans are `true/false`; missing values are empty
fields, never `inf`/`NaN` strings.

## Size rule and regeneration

Every committed file is under 1 MB and committed data totals under
5 MB; `.gitignore` does not exclude `data/` (only the AFDC page
cache pattern and synthetic JSON). Regenerate processed files with
`python src/data_pipeline.py --offline` (no network, never touches
`data_source.json`); refetch live with `python src/data_pipeline.py`
(add `--refresh` to ignore cached AFDC pages).
