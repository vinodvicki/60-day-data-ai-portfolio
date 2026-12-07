# Day 30 — Public Transportation Delay Analyzer

> **60-Day Data Analytics + AI Portfolio, Day 30.**
> How late are Boston's MBTA subway trains, by route, stop, and time of day —
> and which routes are most reliable?
>
> **Morning point-in-time sample — 2026-12-07, ~09:00–12:00 EST.** This is a
> snapshot of one morning, not a full-day picture.

## Problem

Boston's MBTA subway runs on a published schedule, but riders experience the
live railway, not the timetable. This project quantifies, from one morning's
live MBTA feed, how late the trains actually are — by route, by stop, and by
time of day — and which routes a rider can rely on.

Questions answered:

1. **Which subway routes are most and least reliable this morning?** Ranked
   reliability scorecard (score, on-time %, mean / p90 delay) for the 8
   subway/light-rail routes.
2. **Which stops are the worst for delays?** Worst-10 and best-10 stops by
   mean delay, with observation counts (stops with < 5 observations flagged
   "low-n").
3. **How does delay vary by time of day?** Mean delay and on-time % by
   scheduled hour bin across the sampled morning window.
4. **What delay should a rider naively expect for route R in hour H?** A
   clearly-labelled naive baseline (route × hour mean delay from this same
   snapshot) — a baseline, **not a forecast**, with no accuracy claim.

## Dataset

- **Source:** MBTA V3 API (`https://api-v3.mbta.com`), keyless, no API key used.
- **Endpoints:** `GET /predictions?filter[route]=Red,Orange,Blue,Green-B,Green-C,Green-D,Green-E,Mattapan&page[limit]=1000&include=schedule`
  (main fetch), `GET /stops?filter[route]=…` (stop coordinates), `GET /routes?filter[type]=1`.
- **Access date:** 2026-12-07 (morning, America/New_York).
- **Fetch plan:** exactly 3 snapshots ~20 minutes apart, deduped by prediction id.
- **Rows:** 4,383 predictions fetched, 2,593 after dedupe,
  2,231 with a computable delay (join rate 86.04% over deduped predictions).
- **Scope:** 8 subway/light-rail routes only (Red, Orange, Blue, Green-B/C/D/E,
  Mattapan). No bus, commuter rail, or ferry.
- **Licence:** MassDOT Developers License Agreement. Data: MBTA V3 API (api-v3.mbta.com), © Massachusetts Bay Transportation Authority / MassDOT, used under the MassDOT Developers License Agreement. Real-time snapshot taken 2026-12-07 (morning, America/New_York); not an MBTA publication and not a full-day sample.
- **Why not NYC TLC (the roadmap's suggestion)?** TLC trip records are taxi
  records — no route, no stop, no scheduled time — so delay cannot be computed.
  See `data/README.md` for the evidence.
- **Raw files:** `data/raw/mbta_predictions_snapshot_{1,2,3}.json` + `stops.json`
  (trimmed JSON:API records — display-only fields dropped to meet the < 1 MB
  raw-file rule; see `data/README.md`). Small raw data IS committed.
- **Synthetic:** No — this build uses the live feed (`synthetic: false` in
  `data/data_source.json`). The labelled-synthetic fallback (seed 42) was not needed.

## Tools

- Python 3.12.3; pandas 3.1.1, numpy 2.5.5, matplotlib 3.11.2, plotly 7.1.0,
  streamlit 1.67.0, requests 2.34.2 (see `requirements.txt` for the pinned set).
- Dev tooling (shared, portfolio root `requirements-dev.txt`): ruff 0.17.4,
  black 26.10.1, mypy 2.4.1, pytest-cov 7.1.0.
- SQLite (stdlib) for the SQL scorecard; no extra database dependency.

## Method

- **Delay** = predicted time − scheduled time per prediction, arrival preferred,
  else departure; computed after joining prediction → schedule via
  `relationships.schedule.data.id`.
- **On time** iff −1 ≤ delay ≤ +5 minutes (industry-standard transit window;
  MBTA's own bus standard is 1 min early to 5 min late). The stricter ±3 min
  window is reported as a sensitivity column.
- **On-time %** = on-time predictions ÷ predictions with a computable delay × 100.
- **Reliability score (0–100)** = 0.5 × on-time % + 0.3 × max(0, 100 − 10 × mean
  |delay|) + 0.2 × max(0, 100 − 5 × p90 delay). The scorecard always shows the
  raw components, never the score alone.
- **SQL:** the route scorecard is also produced by a SQL query over the SQLite
  `predictions` table (`src/sql_queries.py`); SQL and pandas agree within
  tolerance (tested in `tests/test_sql.py`).
- **Naive baseline:** expected delay for route R in hour H = this snapshot's mean
  delay for R in H. Same-sample baseline, **not a forecast**, no accuracy claim;
  cells with n < 3 flagged low-n.
- **No trained delay forecast / no ML model:** the live feed is a real-time
  snapshot with no history, so no trained forecast is supportable.

## Key insights

- **Orange is the line to trust:** reliability score 93.8, on-time 98.6%,
  mean delay +0.9 min (n=905). It is the only route that mostly ran to schedule.
- **Red is in a meltdown:** reliability score 1.0, on-time 2.0%, mean delay
  +40.1 min (n=846) — 98.0% of Red predictions were more than 5 minutes late
  and 98.0% more than 10 minutes late. A fresh live check at 09:55 EST showed
  Red still averaging +45.7 min, so this is a sustained line-wide failure,
  not a sampling artefact.
- **Blue is middling-bad:** score 29.1, on-time 36.9%, mean delay +8.1 min
  (n=363); 63.1% of Blue predictions were late.
- **Mattapan runs early:** mean delay −2.2 min (n=117). Only 29.1% count as
  "on-time" under the −1…+5 min window because early beyond −1 min counts
  against it — 65.8% fall inside the stricter ±3 min window.
- **Green lines cannot be scored:** all 249 Green-B/C/D/E predictions are
  ADDED trips with no joined schedule, so no delay is computable for them.
- **Delays improve through the morning:** 08:00 averaged +42.1 min (0%
  on-time, n=270, Red-dominated) → 09:00 +15.5 min (48.2% on-time, n=1,283)
  → 10:00 +9.5 min (66.2%, n=648) → 11:00 +0.6 min (100%, n=30).
- **Worst stops are all Red Line:** Alewife platforms +47.5/+44.9 min (low-n,
  n=3/2), Broadway +42.0 (n=23), JFK/UMass +41.7 (n=13), Andrew +41.5 (n=24),
  South Station +41.5 (n=23). The best stops are all Mattapan, running
  ~2–4 min early.

Full findings: [`outputs/insights_summary.md`](outputs/insights_summary.md).

## Sample outputs

Reliability scorecard (ranked best → worst):

```
route,n,on_time_pct,on_time_pct_strict_3min,mean_delay_min,median_delay_min,p90_delay_min,p95_delay_min,mean_abs_delay_min,pct_late,pct_severely_late,reliability_score
Orange,905,98.56,95.36,0.934,0.667,2.317,2.923,1.056,0.55,0.00,93.80
Mattapan,117,29.06,65.81,-2.187,-2.150,-0.277,0.000,2.228,0.00,0.00,58.12
Blue,363,36.91,10.74,8.101,6.333,15.093,16.148,8.101,63.09,35.81,29.06
Red,846,2.01,0.71,40.087,40.317,47.292,48.629,40.087,97.99,97.99,1.00
```

Green-B/C/D/E are not scored: all 249 of their predictions are ADDED trips
with no joined schedule, so no delay is computable for them.

## Visuals

![Reliability score by route](outputs/charts/01_route_scorecard.png)

![Delay distribution by route](outputs/charts/02_delay_distribution.png)

![Delay by time of day](outputs/charts/03_hourly_profile.png)

![Mean delay by stop](outputs/charts/04_stop_map.png)

![Dashboard](screenshots/dashboard.png)

## How to run

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

# Live fetch (3 snapshots ~20 min apart) — writes data/raw/ + data/processed/
python src/data_pipeline.py

# Rebuild processed files from the committed raw cache (no network)
python src/data_pipeline.py --offline

# Labelled-synthetic fallback (testing only; seed 42)
python src/data_pipeline.py --synthetic

# Dashboard
streamlit run src/app.py

# Tests (coverage threshold 30)
pytest --cov=src --cov-fail-under=30
```

## Limitations

- **Morning point-in-time sample** (2026-12-07, ~09:00–12:00 EST): nothing here
  describes the afternoon, evening, or any other day.
- **Snapshot, not history:** no trained delay forecast is supportable from a
  single snapshot; only the labelled naive baseline is offered.
- Predictions without a joined schedule have no computable delay and are
  excluded from on-time % denominators (counted in `data_source.json`).
- The 8 subway/light-rail routes only — no bus, commuter rail, or ferry.

## Coverage

Test coverage: **60.69%** (threshold 30, enforced by
`pytest --cov=src --cov-fail-under=30`).

## License

MIT — see [LICENSE](LICENSE). Copyright (c) 2026 Victor.
