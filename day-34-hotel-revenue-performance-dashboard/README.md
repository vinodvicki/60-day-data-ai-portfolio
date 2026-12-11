# Day 34 — Hotel Revenue Performance Dashboard

Sector: Hospitality & Revenue Management. Part of Victor's 60-day Data
Analytics + AI portfolio.

**Problem.** A revenue manager at two real hotels — a resort hotel in
the Algarve (40,060 bookings) and a city hotel in Lisbon (79,330
bookings), arrivals 2015-07-01–2017-08-31, 119,390 bookings total —
needs to see how occupied room-nights, ADR, rooms-revenue proxy,
cancellations and channel/market mix move by day and week, and where
demand leaks. The catch this project handles honestly: booking data
records rooms **sold**, never rooms **available**, so true occupancy
and true RevPAR are **not observed** (no room inventory in the data).
The deliverable is an executive dashboard whose headline is what is
observed, plus a clearly labelled occupancy index and an explicitly
assumption-driven scenario occupancy/RevPAR, with KPI definitions that
make the distinction impossible to miss.

**Audience.** Primary: a hotel revenue manager / general manager
reviewing weekly trading. Secondary: a data reader checking that
occupancy/RevPAR are not fabricated from booking data and that ADR is
night-weighted with the cleaning rule stated before results are seen.

Data: Antonio, N., de Almeida, A. & Nunes, L. (2019). Hotel booking
demand datasets. *Data in Brief*, 22, 41–49. DOI 10.1016/j.dib.2018.11.126
(CC BY 4.0), via the TidyTuesday mirror (2020-02-11). ADR and revenue
are in currency units as recorded (currency not stated in the source).

## Headline KPIs (full window, bases printed)

| Hotel | Bookings | Occupied room-nights | ADR (eligible nights) | Revenue proxy | Cancellation rate |
|---|---|---|---|---|---|
| Resort Hotel | 40,060 | 119,887 | 97.60 (118,873) | 11,601,914.03 | 27.8% |
| City Hotel | 79,330 | 135,153 | 107.92 (133,386) | 14,394,410.18 | 41.7% |
| Both hotels combined | 119,390 | 255,040 | 103.05 (252,259) | 25,996,324.21 | 37.0% |

Occupancy index reference (95th-percentile day = 100, night-dates
2015-08-01–2017-08-31): Resort 183, City 224 occupied room-nights/day.
Excluded from headline ADR: 2,781 adr ≤ 0 room-nights (still counted
as occupied) and 680 zero-night Check-Out bookings. Full findings:
`outputs/insights_summary.md`.

## Setup and run

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python src/data_pipeline.py            # live download -> slim -> CSVs
rm data/raw/hotels.csv                           # raw cache, deleted before validate
.venv/bin/python src/data_pipeline.py --offline  # rebuild from committed slim parts
.venv/bin/python src/make_charts.py              # the 5 charts
.venv/bin/streamlit run src/app.py               # executive dashboard
.venv/bin/python -m pytest --cov=src --cov-fail-under=30
```

`--use-cache` is an alias of `--offline`. `--synthetic` is the labelled
seed-42 fallback (only if the live fetch fails); it refuses to clobber
live outputs without an explicit `--output-dir`. Offline rebuilds
reproduce every processed CSV byte-identically from the committed slim
gzip parts and never rewrite `data/data_source.json`.

## Visuals

![Executive KPI trend](outputs/charts/01_executive_kpi_trend.png)

![Cancellation leakage](outputs/charts/02_cancellation_leakage.png)

![Channel and segment mix](outputs/charts/03_channel_segment_mix.png)

![Weekday profile](outputs/charts/04_weekday_profile.png)

![Seasonal-naive benchmark](outputs/charts/05_forecast_benchmark.png)

![Dashboard screenshot](screenshots/dashboard.png)

## KPI definitions (summary)

Full definitions: [`docs/kpi_definitions.md`](docs/kpi_definitions.md).

- **Occupied room-nights** (observed headline): Check-Out bookings
  covering the night-date, nights > 0, any adr. Night-date grain.
- **ADR**: rooms-revenue proxy / ADR-eligible room-nights (adr > 0),
  night-weighted. **Rooms-revenue proxy**: Σ adr over eligible
  room-nights (rooms only).
- Occupancy index (95th-percentile day = 100): 100 × occupied
  room-nights / (reference daily × days), reference printed above.
  No combined two-hotel index.
- **Scenario occupancy / scenario RevPAR**: occupied room-nights or
  revenue proxy / (assumed rooms × days), always labelled
  "scenario — assumes R rooms (not in source data)"; impossible
  assumptions (R below the busiest observed day) are flagged in the
  dashboard slider section.
- **Cancellation rate**: mean is_canceled by arrival-cohort grain, Canceled
  and No-Show split in tables; slice rates print n and are
  associations, not causal effects.
- **Channel/segment mix**: booking, room-night and revenue-proxy
  shares for both taxonomies, never merged; top-10 countries + Other.
- **Changes by day/week**: daily and weekly series, week-over-week %
  with base printed, 4-week rolling means (complete ISO weeks),
  weekday profile, year-over-year only in the Jul 2016–Aug 2017
  overlap.
- **Seasonal-naive benchmark**: forecast(t) = actual(t−52) weekly
  occupied room-nights, final-52-complete-week backtest, MAE/MAPE vs
  naive t−1. A benchmark, not a forecasting model.

## SQL and Power BI pack

SQL is the production path for the daily/weekly/cancellation/mix
aggregates: named queries Q1–Q8 in `src/sql_queries.py` (stdlib
sqlite3, in-memory, explicit ORDER BY everywhere), verified against an
independent pandas computation in `tests/test_sql.py` (counts exact,
floats within 1e-6).

Power BI: no .pbix is built or claimed. The pack is import-ready
star-schema CSVs (`powerbi_fact_daily.csv`, `dim_hotel.csv`,
`dim_channel.csv`, `dim_segment.csv`) plus DAX measure definitions in
[`docs/power_bi_measures.md`](docs/power_bi_measures.md), including
scenario measures with the assumed-rooms parameter explicit. It was
not run in Power BI.

## Data and provenance

`data/README.md` documents the source, licence, fetch record
(16,855,599 bytes, SHA-256 in `data/data_source.json`), the slim
extract design, and why the raw file is git-ignored by exact path and
deleted before validation. Committed `data/` totals 1,667,920 bytes
(largest file 655,550 bytes), inside the 1 MB/file and 5 MB caps.

## Limitations

- Occupancy and RevPAR are not observed; only the labelled index and
  scenario forms exist. True values would require daily
  available-room inventory, which this dataset does not contain.
- Partial years (2015 Jul–Dec, 2017 Jan–Aug): no annual totals;
  seasonality rests on at most two observations per calendar month.
- Edge-truncated night-dates (before 2015-08-01, after 2017-08-31)
  are flagged and excluded from headline series and the reference.
- Slice differences are associations. Cancelled-booking attributes
  are as last recorded before arrival; the "Non Refund" deposit
  slice's near-total cancellation rate is best read as a recording
  artefact.
- Currency is not stated in the source; money figures are currency
  units as recorded.

## Quality gates

Coverage threshold is 30 (`--cov-fail-under=30`); measured coverage is
79.67%. Gates: black + ruff clean, mypy strict clean from
inside the day folder, pytest passing, notebook executed with 0 error
cells, Streamlit smoke on a fresh port (8502+) with a real screenshot,
offline rebuild byte-identical, orchestrator validate 11/11 with the
raw file deleted.
