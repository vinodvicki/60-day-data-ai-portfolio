# Day 30 — Public Transportation Delay Analyzer: Insights

**Morning point-in-time sample — 2026-12-07, ~09:00–12:00 EST** (snapshots at
09:08, 09:28 and 09:53 EST). 4,383 predictions fetched, 2,593 after dedupe,
2,231 with a computable delay (join rate 86.04%). All numbers below are from
the committed `data/processed/*.csv` files. Overall: on-time 48.27%, mean
delay +16.78 min.

## Headline

The morning split the subway in two: **Orange ran to schedule (score 93.8,
on-time 98.6%) while Red collapsed (score 1.0, on-time 2.0%, mean delay
+40.1 min)** — a 92.8-point score gap and a 96.5-percentage-point on-time gap
between the best and worst scored routes, with a 39.2-minute mean-delay gap.

## Finding 1 — Route ranking: Orange reliable, Red in meltdown

| Route | n | On-time % | Mean delay (min) | p90 (min) | Reliability score |
|---|---:|---:|---:|---:|---:|
| Orange | 905 | 98.56 | +0.93 | 2.32 | 93.80 |
| Mattapan | 117 | 29.06 | −2.19 | −0.28 | 58.12 |
| Blue | 363 | 36.91 | +8.10 | 15.09 | 29.06 |
| Red | 846 | 2.01 | +40.09 | 47.29 | 1.00 |

Red is not merely the worst route — it is off the scale: 98.0% of its
predictions were more than 5 minutes late and 98.0% more than 10 minutes
late, with a median delay of +40.3 min. A fresh live check at 09:55 EST
showed Red still averaging +45.7 min, so this is a sustained line-wide
failure, not a sampling artefact. Blue is middling-bad (63.1% late,
35.8% severely late). Orange is the only route that mostly ran to schedule
(0.55% late, 0.00% severely late). Green-B/C/D/E cannot be scored at all:
all 249 of their predictions are ADDED trips with no joined schedule, so no
delay is computable for them.

## Finding 2 — Worst stops are all Red Line; best stops run early

Worst 10 stops by mean delay (all Red Line): Alewife platforms +47.5 min
(n=3, low-n) and +44.9 min (n=2, low-n), Broadway +42.0 (n=23), JFK/UMass
+41.7 (n=13), Andrew +41.5 (n=24), South Station +41.5 (n=23), Davis +41.1
(n=32), Park Street +41.0 (n=22), Central +40.9 (n=29), Porter +40.9 (n=31).
No Red stop averaged under +40 min — the lateness is line-wide, not a
single bad station. The best 10 stops are all Mattapan, running 1.5–3.8 min
early (e.g. Mattapan station −3.8, n=8; Valley Road −3.5, n=8; Capen Street
−3.4, n=8) — early enough that most Mattapan trips miss the on-time window
on the early side (only 29.1% on-time, but 65.8% inside the stricter ±3 min
window).

## Finding 3 — Delays improve through the morning

| Scheduled hour | n | Mean delay (min) | On-time % |
|---:|---:|---:|---:|
| 08:00 | 270 | +42.10 | 0.00 |
| 09:00 | 1,283 | +15.52 | 48.17 |
| 10:00 | 648 | +9.50 | 66.20 |
| 11:00 | 30 | +0.56 | 100.00 |

The 08:00 bin is Red-dominated (269 of 270 rows are Red) and averaged
+42.1 min with zero on-time trips. By 10:00 the mean delay had fallen to
+9.5 min and on-time risen to 66.2%. The 11:00 bin (n=30) looks clean, but
it is a thin tail of the sample — treat it as indicative, not conclusive.

## Finding 4 — Naive baseline (labelled, NOT a forecast)

Expected delay for route R in hour H = this snapshot's mean delay for R in
H (`data/processed/naive_baseline.csv`, 12 cells, 1 low-n). The usable cells:
Red 08:00 +42.2 (n=269), Red 09:00 +40.4 (n=434), Red 10:00 +36.1 (n=139);
Orange 09:00 +1.3 (n=461), Orange 10:00 +0.5 (n=418); Blue 09:00 +6.7
(n=297), Blue 10:00 +14.6 (n=65); Mattapan 09:00 −2.3 (n=91), Mattapan
10:00 −1.8 (n=26). Blue 08:00 (+8.5, n=1) is flagged low-n — do not use.
This is a same-sample baseline with **no accuracy claim**: it describes this
morning only and must not be read as a prediction for another day.

## Recommendation

**A rider travelling this morning should take the Orange Line wherever it
serves the trip, and avoid the Red Line entirely** — Orange was on time
98.6% of the time at +0.9 min mean delay, while Red averaged +40 min late
with only 2% of trips on time, at every stop on the line. If the Red Line
is unavoidable, travel after 10:00, when the line-wide mean delay had
already fallen from +42 min (08:00) toward +36 min (10:00) — and check the
live feed first, because a one-morning snapshot cannot say whether the
disruption has cleared.

## Limitations

- **Morning point-in-time sample** (2026-12-07, ~09:00–12:00 EST): nothing
  here describes the afternoon, evening, or any other day.
- **Snapshot, not history:** the live feed has no archive, so no trained
  delay forecast is supportable; only the labelled naive baseline is offered.
- **Green lines unscored:** all 249 Green-B/C/D/E predictions are ADDED trips
  with no schedule, so no delay is computable for them (14% of deduped rows
  have no computable delay overall).
- **Red Line +40 min is what the feed reports:** predicted vs scheduled
  times from the MBTA's own feed, confirmed by a fresh live check at 09:55
  EST (+45.7 min). Whether that reflects a real service meltdown or a
  schedule that the line cannot meet is not determinable from the feed alone.
- **Thin 11:00 bin** (n=30) and low-n stops/cells are flagged where they occur.

## Methods note

Delay = predicted time − scheduled time per prediction (arrival preferred,
else departure), after joining prediction → schedule. On time iff
−1 ≤ delay ≤ +5 min; the stricter ±3 min window is a sensitivity column.
Reliability score = 0.5 × on-time % + 0.3 × max(0, 100 − 10 × mean |delay|)
+ 0.2 × max(0, 100 − 5 × p90 delay). The SQL scorecard
(`src/sql_queries.py`) agrees with the pandas scorecard within tolerance
(tested in `tests/test_sql.py`). Test coverage: 60.69% (threshold 30). Data: MBTA V3 API (api-v3.mbta.com),
© Massachusetts Bay Transportation Authority / MassDOT, used under the
MassDOT Developers License Agreement. Real-time snapshot taken 2026-12-07
(morning, America/New_York); not an MBTA publication and not a full-day
sample.
