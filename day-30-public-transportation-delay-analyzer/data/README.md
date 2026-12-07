# Data provenance — Day 30 Public Transportation Delay Analyzer

## Source

- **Provider:** MBTA V3 API (`https://api-v3.mbta.com`), Boston.
- **Auth:** none required — keyless. No API key is used anywhere in this project.
- **Endpoints used:**
  - `GET /predictions?filter[route]=Red,Orange,Blue,Green-B,Green-C,Green-D,Green-E,Mattapan&page[limit]=1000&include=schedule`
    — live predictions joined to the published schedule (main fetch).
  - `GET /stops?filter[route]=Red,Orange,Blue,Green-B,Green-C,Green-D,Green-E,Mattapan&page[limit]=1000`
    — stop names and lat/lon, fetched once and cached.
  - `GET /routes?filter[type]=1&page[limit]=100` — route metadata (not persisted).
- **Access date:** 2026-12-07 (morning, America/New_York).
- **Window:** morning point-in-time sample, ~09:00–12:00 EST. Three snapshots
  ~20 minutes apart, deduped by prediction id.
- **Licence / attribution:** MassDOT Developers License Agreement. Data: MBTA V3
  API (api-v3.mbta.com), © Massachusetts Bay Transportation Authority / MassDOT,
  used under the MassDOT Developers License Agreement. Real-time snapshot taken
  2026-12-07 (morning, America/New_York); not an MBTA publication and not a
  full-day sample.

## Fetch outcome

- **Mode:** live (`synthetic: false` in `data_source.json`).
- **Snapshot times:** 09:08:48, 09:28:53 and 09:53:14 EST
  (2026-12-07T14:08:48Z, 14:28:53Z, 14:53:14Z).
- **Requests:** 3 in the recovery run (snapshot 3 + stops, see below);
  snapshots 1–2 came from the initial run. Polite use throughout (≤ 1
  request per 3 s, well under the 20/min keyless limit); no 429.
- **Transient failure + recovery (recorded honestly):** the initial run
  fetched snapshots 1–2 fine, then snapshot 3 and the stops call both hit
  read timeouts at ~09:48 EST and the pipeline fell back to synthetic
  (its synthetic processed files were written, then discarded). The API
  was healthy again within minutes (200 in < 1 s), so snapshot 3 and the
  stops were re-fetched by a recovery script and the processed files were
  rebuilt from the 3 live snapshots. The synthetic raw file was deleted;
  no synthetic data remains in this build. Known pipeline gap: the
  fallback triggers on a stops-fetch failure even when good snapshots
  already exist — flagged in `checkpoint-stage3-coder.md`.
- **Fetch record:** `data/data_source.json` (measured row counts, join rate,
  snapshot counts, request log summary).

## Row counts and coverage

- **Rows fetched:** 4,383 predictions across 3 snapshots.
- **Rows after dedupe:** 2,593 (dedupe by prediction id).
- **Rows with a computable delay:** 2,231 (join rate 86.04% over deduped
  predictions). Predictions without a joined schedule have no computable
  delay and are excluded from on-time % denominators; the exclusion is
  counted here and in `data_source.json`.
- **Routes:** 8 subway/light-rail routes (Red, Orange, Blue, Green-B/C/D/E,
  Mattapan). No bus, commuter rail, or ferry. Only 4 routes have a
  computable delay: all 249 Green-B/C/D/E predictions are ADDED trips
  with no schedule relationship, so Green lines cannot be scored.
- **Scheduled hours covered:** 08:00–11:00 (America/New_York).
- **Stops with coordinates:** 202 platform stops. Note: the first stops
  fetch (`filter[route]`) returned parent stations (`place-*` ids), but
  predictions reference platform stops (e.g. `70061`), so the stations
  did not match. `stops.json` was rebuilt by fetching the 202 platform
  stop ids actually referenced, via `filter[id]` in batches of 50.

## Raw-file trimming (size rule)

The live `/predictions` response is ~1.7 MB per snapshot (about 1,500
predictions with verbose display fields), which exceeds the portfolio's
< 1 MB per raw file rule. The committed snapshots are therefore **trimmed
JSON:API records**: every field the analysis uses is kept — prediction id,
`arrival_time` / `departure_time`, `direction_id`, and the route / stop /
trip / schedule relationships, plus each included schedule's arrival and
departure times — and display-only fields are dropped (`status`,
`trip_headsign`, arrival/departure uncertainties, `last_trip`, `revenue`,
`schedule_relationship`, `update_type`, `stop_sequence`, the vehicle
relationship, `links`, and schedule `stop_headsign` / `drop_off_type` /
`pickup_type` / `timepoint` / `stop_sequence` / `direction_id`).

The trim is lossless for the pipeline: `parse_predictions` reads only the
kept fields, and each trimmed file carries `"trimmed": true` plus a
`trim_note`. Verified by re-running `python src/data_pipeline.py --offline`
after trimming and confirming the processed outputs are identical.
Trimmed sizes: snapshot 1: 896,952 bytes; snapshot 2: 870,253 bytes;
snapshot 3: 851,700 bytes; stops.json: 29,970 bytes. Total raw folder:
~2.69 MB (under the 5 MB rule).

## Why not NYC TLC (roadmap's suggested data)

NYC TLC trip records are taxi / for-hire-vehicle trip records, not a transit
feed: they have pickup/drop-off datetimes, taxi zones, distance and fare, but
**no route, no stop/station, and no scheduled time**, so
`delay = actual − scheduled` cannot be computed for any route, stop, or time
of day. Confirmed by NYC Open Data catalog search 2026-12-07 (see
`research_brief.md` §0/§1.3). No transit-delay dataset exists on NYC Open
Data either. The MBTA V3 API was chosen instead: live predictions joined to
the published schedule, keyless, verified live 2026-12-07.

## Synthetic fallback (not used for this build)

If the live feed had been unreachable, the pipeline would have used a
labelled-synthetic dataset (seed 42, 1,200 rows, per-route means Red +2.5,
Orange +1.8, Blue +0.8, Green-B +3.5, Green-C +3.0, Green-D +2.2, Green-E
+2.8, Mattapan +1.2 min, sd 3.0, clipped [−5, +25], 5% disruption spike),
written to `data/raw/mbta_predictions_synthetic.json` (git-ignored) with
`synthetic: true` in `data_source.json` and a visible SYNTHETIC banner on
every surface. It was not needed: the live fetch succeeded.

## Processed files

`data/processed/` holds `predictions.csv` (the joined, deduped frame),
`route_scorecard.csv`, `stop_summary.csv`, `hourly_summary.csv`,
`naive_baseline.csv` (same-sample baseline, NOT a forecast), and
`delays.sqlite` (`predictions` + `route_scorecard` tables). Rebuild any time
with `python src/data_pipeline.py --offline` (no network; does not rewrite
`data_source.json`).

## Commit rule for data files

- Small raw data IS committed: files under 1 MB each (under 5 MB per day
  folder) are part of the deliverable — `.gitignore` must NOT exclude
  `data/`. Anything larger must be `.gitignore`d and regenerated by the
  pipeline; record how to re-fetch it here.
- Synthetic fallback output (`data/raw/*_synthetic.json`) is never committed
  and must never overwrite a live fetch.

## Manual validation (one metric, by hand)

Orange on-time % recomputed by hand from `data/processed/predictions.csv`:
892 of the 905 Orange predictions with a computable delay fall in the
on-time window (−1 ≤ delay ≤ +5 min) → 892 / 905 × 100 = **98.56%**,
matching `route_scorecard.csv`. Red mean delay recomputed the same way:
40.087 min (median 40.317) over n=846, also matching the scorecard.

## Versions used for this build

- Python 3.12.3; pandas 3.1.1, numpy 2.5.5, matplotlib 3.11.2, plotly 7.1.0,
  streamlit 1.67.0, requests 2.34.2, pytest 9.2.0, pytest-cov 7.1.0,
  jupyter 1.1.1, nbformat 5.11.1 (see `requirements.txt`).
