# Day 29 — Road Accident Risk Dashboard

> **60-Day Data Analytics + AI Portfolio, Day 29.**
> Where, when, and why do New York City road crashes keep recurring — and
> which locations, times, and contributing factors drive the most severe
> outcomes? Deliverable: a crash hotspot map with incident summaries.

## Problem

A city transport / road-safety analyst needs to know where recurring crash
problems concentrate and which times, streets, and factors to investigate
first. This dashboard answers four questions on one year of public NYPD
crash records: (1) where are the recurring hotspots — which ~0.01° grid
cells take the most crashes, and which spike hardest relative to the
citywide cell distribution; (2) when do crashes peak — hour of day, day of
week, monthly trend; (3) what context drives them — contributing factors,
vehicle types, streets, boroughs, and who gets hurt (pedestrian / cyclist /
motorist); (4) what should an analyst do first, and where is the evidence
too thin to act on.

## Dataset

- **Source:** NYC Open Data — Motor Vehicle Collisions – Crashes (NYPD,
  Socrata dataset `h9gi-nx95`).
  Dataset page: https://data.cityofnewyork.us/d/h9gi-nx95 ·
  API: https://data.cityofnewyork.us/resource/h9gi-nx95.json
- **Secondary source:** Borough Boundaries (`gthc-hcne`) — 5 rows, map
  backdrop only, simplified to `data/processed/borough_geo.json`.
- **Window:** 2025-12-03 → 2026-12-02 — the 12 months ending at the
  build-time verified `max(crash_date)` (2026-12-02). **84,509 crashes**,
  50,388 persons injured, 223 persons killed. Accessed 2026-12-06; no API
  key needed. Full provenance, fetch record, and the hand-validated total
  are in [data/README.md](data/README.md) and `data/data_source.json`.
- **Licence:** NYC Open Data, public open data, City of New York.
  Attribution: "Source: NYC Open Data, NYPD Motor Vehicle Collisions –
  Crashes (data.cityofnewyork.us), accessed 2026-12-06. Data as of
  2026-12-02."
- **TLC data not fetched:** the crash dataset alone covers the roadmap
  problem; NYC TLC trip records were not needed.

## Tools

Python 3.12.3; pandas 3.1.1, numpy 2.5.5, matplotlib 3.11.2, plotly 7.1.0,
streamlit 1.67.0, requests 2.34.2, pytest 9.2.0, pytest-cov 7.1.0,
jupyter 1.1.1, nbformat 5.11.1 (see [requirements.txt](requirements.txt)).
No geopandas, folium, scikit-learn, or scipy — grid cells are arithmetic,
borough simplification is hand-rolled Douglas–Peucker, the hotspot flag is
a z-score rule, not a trained model.

## Method

1. **Fetch** (`src/data_pipeline.py --live`): the 12-month window in 183
   two-day chunks (no `$order`, no `$offset` — see
   [data/README.md](data/README.md) for the evidence: `$order=collision_id`
   times out on this endpoint and unordered `$offset` paging loses rows).
   Completeness is verified: 84,509 unique `collision_id`s equal the
   window count query exactly. Retry-with-backoff, max 3 attempts per call
   (45 retries fired on transient Socrata 503s; fetch took ~20 min).
2. **Clean:** drop out-of-window / duplicate / null-`collision_id` rows
   (0 dropped in every category); blank borough → "Unknown" (2,671 rows);
   `Unspecified` / `Does Not Apply` factor → "unknown" (52,945 rows,
   62.65% — 52,621 `Does Not Apply` + 324 blank `factor_1`; no row
   carries the literal value `Unspecified` as factor 1); coordinates coerced to float, and rows without usable
   coordinates — 595 NULL plus 1,975 `"0"` placeholders — are excluded
   from the map only (2,570 rows, 3.04%).
3. **Aggregate** into nine tables (`data/processed/*.csv` + SQLite
   `crashes.sqlite`): monthly, hourly (weekday/weekend), day-of-week,
   borough, hotspot cells, top streets, factors, vehicles, severity split.
4. **Hotspot rule (plan C1):** bin geocoded crashes into ~0.01° lat/lon
   cells (≈1.1 km); a cell is a hotspot when its crash count is ≥ 2
   standard deviations above the mean populated-cell count (**z ≥ 2.0**)
   **AND** it holds **≥ 5 crashes**. 905 populated cells, 46 hotspots.
5. **SQL:** five canonical queries in `src/sql_queries.py` run against
   `crashes.sqlite` and verified against the CSV summaries (exact for
   counts, 0.01 for rates, 0.001 for z-scores).
6. **Charts + dashboard:** 5 matplotlib charts from the processed CSVs;
   a Streamlit dashboard (`src/app.py`) reading the SQLite DB + CSVs only,
   with a Plotly cell-scatter hotspot map (no tiles, no token) and a top-10
   incident-summaries table.

## Key insights

- **Hotspots cluster on a few corridors.** The top cell (40.755, −73.985,
  W 42 ST, Midtown Manhattan) holds 514 crashes at z = 4.96; 46 of 905
  populated cells clear the hotspot rule. The top street overall is BELT
  PARKWAY (Brooklyn, 976 crashes, 877 injured, 4 killed).
- **Crashes spike in the evening peak and on Fridays.** Peak hour 16:00
  (5,243 crashes); Friday is the worst day (13,036). Worst full month:
  October 2026 (7,829); quietest full month: February 2026 (6,494).
- **Driver Inattention/Distraction dominates — but most factors are
  unknown.** It accounts for 11.31% of crashes (9,558), yet 62.65% of
  crashes carry an "Unspecified" / "Does Not Apply" factor, so no causal
  claim can rest on the factor ranking. Pedestrians bear a
  disproportionate share of the severe outcomes: 102 of 223 people killed
  were pedestrians.
- **Brooklyn carries the most crashes** (26,953, 31.89%); borough shares
  are labels only, not per-capita rates.
- **Recommendation:** investigate the top-10 hotspot cells first —
  starting with (40.755, −73.985, W 42 ST) and BELT PARKWAY — with site
  visits and signal / enforcement reviews timed around the 16:00 peak.
  The evidence supports prioritising places and times, not blaming a
  single cause: the unknown-factor share is too large for a factor-led
  intervention.

Full brief with the top-10 incident summaries:
[outputs/insights_summary.md](outputs/insights_summary.md).

## Visuals

![Crash hotspot map](outputs/charts/01_hotspot_map.png)

![Hourly profile and day of week](outputs/charts/02_hourly_profile.png)

![Monthly trend](outputs/charts/03_monthly_trend.png)

![Contributing factors and vehicle mix](outputs/charts/04_contributing_factors.png)

![Top-10 streets](outputs/charts/05_top_streets.png)

### Dashboard preview

![Streamlit dashboard](screenshots/dashboard.png)

## How to run

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

# Rebuild everything from the live API (~20 min, 183 chunked calls)
python -m src.data_pipeline --live

# ... or rebuild from the saved raw fetch (no network)
python -m src.data_pipeline --use-cache

# ... or rebuild the DB, charts, and insights from the committed aggregates
python -m src.data_pipeline --offline

# Tests (coverage threshold 30)
pytest --cov=src --cov-fail-under=30 -q

# Dashboard
streamlit run src/app.py
```

Test coverage: **56.31%** (`pytest --cov=src`, run from inside the day
folder; 49 tests passed). Lint/format/type checks: `black --check src tests`,
`ruff check src tests`, `mypy src tests` — all clean at handoff.

## Limitations

- One 12-month window only, NYC only; data as of 2026-12-02 (NYPD
  reporting lag ~4 days). December 2026 covers Dec 1–2 only (397 crashes)
  — do not read it as a full month; `monthly_counts.csv` therefore has 13
  rows (the window touches 13 calendar months), not 12.
- No trained prediction: the hotspot z-score is a descriptive flag on one
  year of data, not a forecast.
- Grid cells are ≈1.1 km, not exact addresses; incident summaries name the
  most common street in a cell, not a pinpointed address.
- "Unspecified" factor (62.65%) is unknown, not a cause; borough shares
  are not per-capita rates; NYPD data is as reported.
- 2,570 crashes (3.04%) have no usable coordinates and are excluded from
  the map and hotspot counts but stay in every other metric; 27,037 rows
  (32.00%) have a blank street name and are excluded from the top-10
  streets ranking.
- Staten Island's west shore reaches lon −74.26, outside the plan's
  nominal −74.05 bbox edge; those genuine crashes keep their coordinates
  (see [data/README.md](data/README.md)).

## License

MIT — see [LICENSE](LICENSE). Copyright (c) 2026 Victor.
