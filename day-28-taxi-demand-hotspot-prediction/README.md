# Day 28 — Taxi Demand Hotspot Prediction

> **60-Day Data Analytics + AI Portfolio, Day 28.**
> Where and when will taxi demand spike next, so a fleet operator can
> pre-position cars before the surge instead of reacting to it?

## Problem

A taxi fleet operator deciding where to pre-position cars by zone and
hour needs to know two things: which zones are persistently busy, and
whether next week's hourly demand can be forecast from this month
alone. This project aggregates 3,870,742 yellow-taxi pickups from
September 2026 into zone-hour counts (263 zones × 720 hours),
identifies hotspots two ways (top-10 by volume for display; z-score ≥
2.0 **and** pickups ≥ 50 for analysis), and backtests two hourly
forecast methods on the held-out week Sep 24–30.

## Dataset

- **Source:** NYC Taxi & Limousine Commission (TLC) Trip Record Data,
  yellow taxi, September 2026.
  https://www.nyc.gov/site/tlc/about/tlc-trip-record-data.page
- **Files:** `yellow_tripdata_2026-09.parquet` (67,374,896 bytes,
  HTTP 200, 3,876,044 rows on load) +
  `taxi_zone_lookup.csv` (12,331 bytes, 265 zones) +
  `taxi_zones.zip` (1,022,574 bytes, official zone shapefile).
  All three from `https://d37ci6vzurychx.cloudfront.net`
  (`/trip-data/yellow_tripdata_2026-09.parquet`,
  `/misc/taxi_zone_lookup.csv`, `/misc/taxi_zones.zip`).
  Accessed 2026-12-05, no key, no login. October 2026 was not yet
  published (HTTP 403); September 2026 is the frozen window.
- **Cleaning:** 0 rows dropped for nulls, 22 spillover rows outside
  September dropped, 5,280 rows in zones 264/265 excluded from
  ranking (counted, not hidden). **3,870,742 trips kept** → 100,653
  non-zero zone-hours.
- **Full provenance, fetch record and the CRS/simplification record:**
  see [data/README.md](data/README.md) and
  [data/data_source.json](data/data_source.json).
- **Attribution:** Source: NYC Taxi & Limousine Commission, TLC Trip
  Record Data — September 2026 yellow taxi trips. The trip data was
  collected and provided by TPEP technology providers, not created by
  TLC, and TLC makes no representation as to its accuracy.

## Tools

Python 3.12.3. pandas 3.1.1, numpy 2.5.5, matplotlib 3.11.2,
plotly 7.1.0 (interactive choropleth), streamlit 1.67.0, requests
2.34.2, pyarrow 26.0.1 (Parquet), pyshp 3.1.11 + pyproj 3.8.0
(shapefile/CRS — no geopandas, no folium). Dev: pytest 9.2.0,
pytest-cov 7.1.0, ruff 0.17.4, black 26.10.1, mypy 2.4.1.
No scikit-learn, scipy or statsmodels — both forecast methods are
arithmetic on the aggregates. See
[requirements.txt](requirements.txt).

## Method

1. **Aggregate:** floor each pickup to the hour, count trips per
   (`PULocationID`, hour) for zones 1–263 → `zone_hour` (100,653 rows;
   a missing row means zero).
2. **Hotspots:** per-zone mean/std over all 720 hours (zeros included);
   z-score = (pickups − mean) / std. A zone-hour is a hotspot when
   z-score ≥ 2.0 **and** pickups ≥ 50. Top-10 by total pickups is the
   display ranking.
3. **Geometry:** shapefile CRS is NAD83 State Plane NY Long Island
   (EPSG:2263, feet) — converted to WGS84 with `pyproj`; polygons
   simplified with hand-rolled Douglas–Peucker (tolerance 0.0005°) to
   a 186,807-byte GeoJSON (263 features).
4. **Forecast backtest:** train Sep 1–23 (552 h), test Sep 24–30
   (168 h). Seasonal naive (same hour last week) vs hour-of-week zone
   profile (3 training observations per slot) vs a flat hourly-mean
   baseline. MAE/RMSE/bias for the top-20 zones + citywide; per-zone
   errors only where mean hourly pickups ≥ 5.
5. **SQL:** all aggregates live in `data/processed/taxi_hotspots.sqlite`
   (zones / zone_hour / forecasts / metrics); the 5 canonical queries
   in `src/sql_queries.py` are verified against the CSVs.
6. **Labor Day (Mon Sep 7):** kept in the series, lags and profile
   means, flagged `is_holiday = 1` — annotated, not excluded.

## Key insights

- **Persistent hotspots are Manhattan core + the airports.** Top zone:
  Upper East Side South (237), 172,832 pickups. The top 10 zones take
  33.1% of all trips; Manhattan takes 87.4%. JFK Airport (132) is
  #3 with 151,618; LaGuardia (138) has 100,039.
- **The single busiest zone-hour** is East Village (79), Sun Sep 13
  01:00, with 794 pickups — Saturday late night, not the weekday PM peak.
- **Relative spikes are rarer than volume suggests.** Only 1,410 of
  189,360 zone-hours (0.74%) are in hotspot status. The highest
  hotspot share is Williamsburg (North Side, 255) at 5.97% of its 720
  hours; Midtown Center (161) is the busiest relative-spike zone in
  the top 10 at 5.69%.
- **The hourly profile is a strong PM peak with a late-night weekend
  tail.** Weekday 17:00–19:00 averages 8,941 pickups/hour vs 5,470 at
  07:00–09:00; Saturday 00:00–02:00 averages 5,988; the Sunday
  04:00–06:00 trough averages 1,751 (citywide hourly mean 5,376).
- **The forecast works — and the profile beats seasonal naive.**
  Citywide test-week MAE: profile 493.66, seasonal naive 557.39,
  flat-mean baseline 2,455.25 (n = 168 hours each). Seasonal naive
  beats the flat baseline by 77%, so the success bar passes — but the
  hour-of-week profile beats seasonal naive in 15 of 21 series.
  Per-zone seasonal-naive MAE for the top 20 ranges from 17.0
  (zone 48) to 62.2 (Midtown Center, 161).
- **Labor Day distorts the following Monday.** Sep 7 totalled 95,915
  trips vs 121,806 on Sep 14. A lag-168 diagnostic for Sep 14 gives
  MAE 1,591.7 vs 833.8 (Sep 21) and 877.0 (Sep 28), with a +1,078.8
  bias — the holiday dip is inherited, exactly as the plan predicted.
- **Recommendation:** pre-position first in Midtown Center (161),
  East Village (79) and Times Sq (230) for the 17:00–19:00 weekday
  peak and the Friday–Saturday 22:00–02:00 window, and in JFK (132)
  for steady all-day volume; do not dispatch on the forecast alone
  for thin zones (mean < 5/hour) or for Mondays after a holiday.

Full brief with every number traceable to the committed files:
[outputs/insights_summary.md](outputs/insights_summary.md).

## Visuals

![Hotspot map — busiest hour](outputs/charts/01_hotspot_map.png)

![Hourly profile — weekday vs weekend + hour-of-week heatmap](outputs/charts/02_hourly_profile.png)

![Top-10 zones by total pickups](outputs/charts/03_top_zones.png)

![Forecast — test week actual vs both methods + per-zone MAE](outputs/charts/04_forecast.png)

![Dashboard preview](screenshots/dashboard.png)

## How to run

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python -m src.data_pipeline --live     # fetch (67 MB) + rebuild everything
python -m src.data_pipeline --offline  # rebuild from committed aggregates, no network
python -m src.make_charts              # rebuild the 4 charts
pytest tests/ -q                       # test suite (coverage gate: --cov=src --cov-fail-under=30)
streamlit run src/app.py --server.port 8502   # dashboard (fresh port, never 8501)
```

Quality gates (coder handoff, see [coder_handoff.md](coder_handoff.md)):
`black --check` + `ruff check` clean, `mypy src tests` clean from
inside the day folder, `pytest` passes with coverage at/above 30
(measured figure in [test_report.md](test_report.md)), notebook
executes cleanly via `nbconvert`, Streamlit smoke on a fresh port
with a real screenshot, orchestrator `validate` from inside the day
folder.

**Dashboard map note:** Plotly's geo subplot fetches the world
topojson from `cdn.plot.ly` at render time; if that fetch fails, no
map polygon draws at all. The file is therefore vendored at
`src/static/un/world_110m.json` (285 KB, public-domain Natural Earth
data via Plotly) and the app points Plotly at it
(`config={"topojsonURL": "/app/static/un/"}`). Streamlit serves that
directory only with static serving enabled — see
`.streamlit/config.toml` (`server.enableStaticServing = true`) — and
only when the file sits next to the main script (`src/static/`, not
the day-folder root). Verified 2026-12-05: the dashboard renders the
full NYC choropleth offline in a sandboxed browser.

## Limitations

- One month only (September 2026), yellow taxi only — not a claim
  about other months, green taxis or FHV.
- No GPS in the data: the map is a zone choropleth, not a point map;
  4 zones had zero pickups all month.
- Thin zones (mean hourly pickups < 5) get no per-zone forecast
  error row; the profile method rests on 3 training observations per
  hour-of-week slot.
- The forecast is a one-week backtest, not a live prediction.
- Labor Day sits in the training window; Sep 14 inherits its dip.
- The TLC accuracy disclaimer applies (see Dataset above).
- **Size deviation (documented, exempted):** `zone_hour.csv`
  (4,739,417 bytes) and `taxi_hotspots.sqlite` (7,536,640 bytes) exceed
  the 1 MB per-file rule because September has 100,653 non-zero
  zone-hours; no rows were dropped to fit. Named-file exemption in
  `agents/orchestrator.py` (Day 28 only, Days 4/6 precedent) — the
  validator is not weakened globally. See [data/README.md](data/README.md)
  and [optimizer_handoff.md](optimizer_handoff.md). The raw Parquet and
  shapefile ZIP are git-ignored and re-fetchable with `--live`.

## License

MIT — see [LICENSE](LICENSE). Copyright (c) 2026 Victor.
