# Day 31 — Air Quality Intelligence Dashboard

> **60-Day Data Analytics + AI Portfolio, Day 31.**
> California's air looks clean on a statewide average and dirty on a bad
> day in the wrong valley — and the monitoring record itself has holes.
> This project compares, from two full years of EPA daily PM2.5 data, how
> fine-particulate pollution and AQI vary across 12 California monitoring
> sites, how they move with the seasons, and how complete the record is at
> each site.

## Problem

Which of the 12 sites breathe the dirtiest air, and by how much? How do
PM2.5 and AQI move with the seasons? How complete is the record at each
site? And what PM2.5 should a reader naively expect at site S in month M?
The dashboard answers all four from 8,062 observed site-days in
2023–2024, with a ranked site scorecard, a seasonal profile, a GIS site
map, and a missingness table.

**Two-year seasonal comparison — 2023–2024 only.** Two observations of
each season: enough to show seasonal patterns, not enough to claim a
climatology or a multi-decade trend.

## Dataset

- **Source:** US EPA AirData pre-generated daily PM2.5 files (parameter
  88101), keyless — `https://aqs.epa.gov/aqsweb/airdata/daily_88101_2023.zip`
  and `daily_88101_2024.zip`. Accessed 2026-12-08. Public-domain US
  federal data.
- **Window:** 2023-01-01 to 2024-12-31 (731 days). **Rows downloaded:**
  847,162 (2023) + 740,924 (2024). **Rows kept:** 8,062 (12 sites, one
  row per site-day).
- **Sites:** San Francisco, Oakland, San Jose, Sacramento, Stockton,
  Fresno, Bakersfield, Los Angeles (Downtown), Long Beach, Riverside
  (Rubidoux monitor — same-county substitution, no PM2.5 site in the
  city of Riverside), San Bernardino, San Diego. Full provenance,
  including EPA site keys, in [`data/README.md`](data/README.md) and
  [`data/data_source.json`](data/data_source.json).
- **Attribution:** "US Environmental Protection Agency. Air Quality System Data Mart [internet database] available via https://www.epa.gov/outdoor-air-quality-data. Accessed December 8, 2026."

## Tools

Python 3.12.3; pandas 3.1.1, numpy 2.5.5, matplotlib 3.11.2, streamlit
1.67.0, requests 2.34.2, pytest 9.2.0, pytest-cov 7.1.0, jupyter 1.1.1 —
all pinned in [`requirements.txt`](requirements.txt) and verified in the
day folder's `.venv`. Dev tools (ruff 0.17.4, black 26.10.1, mypy 2.4.1)
are pinned once in the portfolio-root `requirements-dev.txt`. SQLite
(stdlib) for the SQL scorecard; no DuckDB, no geopandas.

## Method

1. **Fetch** the two yearly EPA ZIPs (one request at a time, 60 s
   timeout, max 3 attempts) into the `data/raw/` build cache
   (git-ignored), then resolve the 12 sites under the deterministic rule
   in `plan.md` §3.3 (most observed days; tie-break lowest Site Num,
   then lowest POC; same-county substitution if a city has no site).
2. **Dedupe to one row per site-day** by merging the file's row types:
   the daily mean and file AQI come from the 24-hour-standard row, the
   daily max and observation completeness from the hourly row (see
   `data/README.md` for the measured justification).
3. **AQI** = the file AQI where populated (7,939 rows); otherwise computed
   from the daily mean using the EPA's **2024 revised** PM2.5 breakpoints
   (Good 0–9.0 µg/m³). Cross-check of computed vs file AQI: **100.0%**
   exact match. The plan's §2.2 table is the pre-2024 table — it matches
   only 1.25% of file AQI values, so the pipeline uses the 2024 revision
   and records both rates in `data_source.json`.
4. **Aggregations:** site scorecard (annual means, AQI-category day
   counts, exceedance days > 12.0 and > 35.0 µg/m³, YoY change, coverage
   %, full-days %, mean Observation Percent), monthly summary (year split
   kept, plus pooled rows), AQI-category summary, naive seasonal baseline
   (site × month mean, labelled as a baseline, not a forecast). The
   scorecard is also produced by SQL over `pm25.sqlite` and agrees with
   pandas within tolerance.
5. **Charts + dashboard:** 4 matplotlib charts (ranking, seasonal,
   AQI-category share, GIS site map) and a Streamlit dashboard reading
   only `data/processed/*.csv` + `pm25.sqlite`.

## Key insights

- **Bakersfield is dirtiest** (annual mean PM2.5 13.34 µg/m³), **Oakland
  cleanest** (6.27 µg/m³) — a gap of 7.07 µg/m³ and 22.7 AQI points.
  2,200 of 8,062 observed days (27.3%) averaged above 12.0 µg/m³;
  84 days above 35.0 µg/m³; 77 days USG-or-worse.
- **December is the worst month in both years** (2023: 15.10 µg/m³;
  2024: 18.74 µg/m³); March is cleanest. Winter (Dec–Feb) beats summer
  (Jun–Aug) by only 1.58 µg/m³ — December does almost all the work.
- **San Bernardino's record has a two-thirds hole:** 232 of 731 days
  (31.74% coverage). Its third-dirtiest ranking rests on far less
  evidence than the others'. 849 of 8,062 observed days (10.5%) are
  partial days.
- **Naive seasonal baseline:** Bakersfield's expected December PM2.5 is
  31.26 µg/m³ vs 14.81 in July — a baseline, not a forecast.

Full findings: [`outputs/insights_summary.md`](outputs/insights_summary.md).
Recomputation: [`notebooks/analysis.ipynb`](notebooks/analysis.ipynb).

## Visuals

![Annual mean PM2.5 by site](outputs/charts/01_site_ranking.png)

![Monthly mean PM2.5, 2023 vs 2024](outputs/charts/02_monthly_seasonal.png)

![Share of observed days by AQI category](outputs/charts/03_aqi_category_share.png)

![Monitoring sites map](outputs/charts/04_site_map.png)

![Dashboard](screenshots/dashboard.png)

## How to run

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python src/data_pipeline.py            # live fetch (cached ZIPs reused)
python src/data_pipeline.py --offline  # rebuild from committed data, no network
python src/data_pipeline.py --synthetic  # labelled-synthetic fallback (testing only)
python -m pytest tests/ -q             # 64 tests, coverage 67.56% (>= 30)
streamlit run src/app.py               # dashboard (fresh port for smoke tests)
```

## Limitations

- **Two-year comparison only (2023–2024)** — not a climatology, not a
  multi-decade trend, not a forecast. The naive seasonal baseline is a
  same-sample mean with no accuracy claim.
- **AQI computed where the file value is missing** (123 of 8,062 rows),
  using the EPA 2024 revised breakpoints; cross-check match rate 100.0%.
- **Riverside's slot is the Rubidoux monitor** (same-county substitution).
- **San Bernardino's record is thin** (31.74% coverage) — weight its
  ranking lightly.
- **Coverage threshold is 30; measured coverage is 67.56%** (64 tests
  passing) — the one measured figure, pinned verbatim in plan.md §7/§8,
  this README, and the test report.

## License

MIT — see [LICENSE](LICENSE). Copyright (c) 2026 Victor.
