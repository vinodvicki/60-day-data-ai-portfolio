# Day 30 — Public Transportation Delay Analyzer: Research Brief

**Status:** VERIFIED — one lean probe pass completed 2026-12-07 (Mon, ~06:00 PST / 09:00 EST).
**Business question:** How late are Boston's MBTA subway trains, by route, stop, and time of day — and which routes are most reliable?
**Roadmap entry:** Day 30 | Public Transportation Delay Analyzer — "Quantify delays by routes, stops, and time of day from a public transit feed or archived dataset." GitHub deliverable: reliability scorecard and route comparison. Core skills: GIS, temporal analytics, SQL, prediction.

## 0. Source decision — NYC TLC REJECTED, MBTA V3 API CHOSEN

**NYC TLC trip records (roadmap's suggested data) are REJECTED — with evidence.**
TLC trip records are taxi / for-hire-vehicle trip records, not a transit feed: they have
pickup/drop-off datetimes, taxi zones, distance and fare, but **no route, no stop/station,
and no scheduled time**, so `delay = actual − scheduled` cannot be computed for any route,
stop, or time of day. Confirmed by NYC Open Data catalog search 2026-12-07: the TLC
datasets found are all taxi trip files (e.g. "2021 Yellow Taxi Trip Data", id `m6nq-qud6`;
"2025 High Volume FHV Trip Data", id `nt46-nv3c`). No transit-delay dataset exists on
NYC Open Data either (see §1.3).

**Chosen source: MBTA V3 API (Boston, Massachusetts Bay Transportation Authority),
`https://api-v3.mbta.com`** — a real public-transit feed: live predictions (actual /
predicted arrival & departure) joined to the published schedule (scheduled arrival &
departure) per trip, route and stop. Keyless, JSON:API, verified live 2026-12-07.

## 1. API / data source — verified

### 1.1 Primary source: MBTA V3 API (keyless)

| Item | Verified value |
|---|---|
| Base URL | `https://api-v3.mbta.com` |
| Docs | `https://www.mbta.com/developers/v3-api` (HTTP 200, 2026-12-07); Swagger at `https://api-v3.mbta.com/docs/swagger/index.html` (HTTP 200) |
| Auth | **None required.** Free key (register at `https://api-v3.mbta.com/register`) only raises the rate limit. No key is used for this project. |
| Format | JSON:API (`application/vnd.api+json`), UTF-8, ISO-8601 datetimes with `-05:00` offset |
| Rate limit (keyless) | **20 requests/minute**, per MBTA Best Practices page (`https://www.mbta.com/developers/v3-api/best-practices`) and confirmed live in response headers: `x-ratelimit-limit: 20`, `x-ratelimit-remaining: 19` after 1 call. With a free key: 1,000/min. 429 = stop and back off. |
| Polite-use rule | ≤ 1 request per 3 s; ≤ ~15 requests per fetch run; retry transient failures with exponential backoff (max 3 attempts); stop on 429. Paginate with `page[limit]` (max 1000) + `page[offset]`. |
| Stop condition | If `/predictions` returns non-200 twice in a row, stop and use the labelled-synthetic fallback (§4). |

### 1.2 Endpoints verified live (all HTTP 200, 2026-12-07, keyless)

| Endpoint | Probe result | What it returns |
|---|---|---|
| `GET /routes?filter[type]=1&page[limit]=2` | 200, 1,236 bytes | Route id, `long_name` (e.g. "Red Line"), `short_name`, `color`, `type` (1 = subway), `direction_names`, `direction_destinations`, `fare_class` |
| `GET /predictions?filter[route]=Red&page[limit]=1` | 200, 920 bytes | One live prediction (see fields below) |
| `GET /predictions?filter[route]=Red,Orange,Blue,Green-B,Green-C,Green-D,Green-E,Mattapan&page[limit]=100&include=schedule` | 200 | **100 predictions in one call**; 87/100 carry a `schedule` relationship; routes returned: Red 37, Orange 27, Blue 18, Green-B 6, Mattapan 5, Green-C 4, Green-D 3 |
| `GET /schedules?filter[route]=Red&filter[date]=2026-12-07&page[limit]=1&include=stop` | 200, 1,269 bytes | One scheduled stop-time + included stop record |
| `GET /stops?page[limit]=2` | 200 | Stop id, `name` (e.g. "Orient Heights"), `latitude`, `longitude`, `municipality`, `wheelchair_boarding` |

**Key probe facts (2026-12-07 09:0x EST):** a single `/predictions` call for all 8
subway/light-rail routes returned 100 rows instantly; 87% had a joined schedule, so
`delay = predicted − scheduled` is computable for the large majority. Delay samples
from that probe (minutes): −2.9, −2.2, −0.4, 0.0, 0.0, 0.0, 0.1, 0.3, 0.4, 0.5 …
(110 arrival/departure pairs). Predictions with `arrival_time: null` and only a
`departure_time` are normal (terminal/origin stops) — use whichever of arrival /
departure is present, preferring arrival.

### Exact fields available

**Prediction** (`/predictions`): `arrival_time`, `departure_time` (predicted, ISO-8601),
`arrival_uncertainty`, `departure_uncertainty` (seconds), `direction_id` (0/1),
`stop_sequence`, `status` (e.g. "Stopped 18 stops away"), `schedule_relationship`,
`revenue`, `trip_headsign`; relationships: `route`, `stop`, `trip`, `vehicle`, `schedule`.
**Schedule** (`/schedules`, via `include=schedule`): `arrival_time`, `departure_time`
(scheduled, ISO-8601), `direction_id`, `stop_sequence`, `timepoint`, `pickup_type`,
`drop_off_type`; relationships: `route`, `stop`, `trip`.
**Route** (`/routes`): `id` (e.g. `Red`, `Orange`, `Blue`, `Green-B`, `Green-C`,
`Green-D`, `Green-E`, `Mattapan`), `long_name`, `short_name`, `color`, `type`,
`direction_names`, `direction_destinations`.
**Stop** (`/stops`): `id`, `name`, `latitude`, `longitude`, `municipality`,
`location_type`, `wheelchair_boarding`, `platform_name`.

**Join key:** prediction `relationships.schedule.data.id` → included `schedule` object;
both share `route`, `stop`, `trip`. `delay_minutes = predicted − scheduled` on the
same field (arrival preferred, else departure).

### Date range / row count obtainable

- **Nature of the data: real-time snapshot, not an archive.** The V3 API has no
  historical endpoint. Each fetch is a point-in-time sample of trains currently
  running / due in the next ~1–3 hours. **Date range = the fetch date (2026-12-07,
  the day the coder runs); there is no multi-day archive to download.**
- **Row count:** one `/predictions` call for the 8 subway/light-rail routes returns
  on the order of **~100–1,000 rows per snapshot** (100 returned on the first page
  of the probe; `page[limit]` up to 1000). Expect **≈ 500–1,500 joined
  prediction+schedule rows per snapshot** once paged fully. Recommended fetch plan
  for the coder: 3 snapshots spaced ~20 min apart (3 × 1–2 calls, well under the
  20/min limit) to widen time-of-day coverage, then union them (dedupe by
  prediction id). Total expected analysis frame: **~1,500–4,000 rows**.
- **Scope decision (recorded):** subway + light rail only (8 routes: Red, Orange,
  Blue, Green-B/C/D/E, Mattapan). Bus (~170 routes, tens of thousands of predictions)
  is out of scope for one day — it would blow the keyless budget and the row-count
  budget, and the roadmap's deliverable (scorecard + route comparison) is fully
  served by the 8 subway routes. Commuter rail / ferry excluded for the same reason.
- **Time-of-day coverage (honest limit):** predictions only cover the next few hours
  from fetch time. The coder runs ~06:00 PST = 09:00 EST, so bins will cover roughly
  09:00–12:00 EST (morning peak → midday). The scorecard must label this as a
  **morning point-in-time sample**, not a full-day picture. Do not claim full-day
  coverage.
- **GIS:** stop `latitude`/`longitude` are available via `/stops` (or `include=stop`),
  so a route/stop map is supported. Fetch stop coordinates once and cache them.

### 1.3 Sources probed and REJECTED (evidence)

| Candidate | Probe (2026-12-07) | Verdict |
|---|---|---|
| NYC TLC trip records (roadmap suggestion) | NYC Open Data catalog: only taxi/FHV trip files; fields are pickup/drop-off time, zone, distance, fare — no route, stop, or scheduled time | **Rejected** — cannot support route/stop/time-of-day delay quantification |
| NYC Open Data Socrata, `data.cityofnewyork.us` | Catalog searches `q=MTA`, `q=subway performance` (0 results), `q=bus time`, `q=transit` | **Rejected** — no MTA subway/bus performance dataset with scheduled vs actual times exists there. Only school-bus delays (`ez4e-fazm`, DOE school buses, not public transit), bus lanes, ridership, and GTFS schedule files (Staten Island Ferry GTFS, `b57i-ri22` — schedules only, no actuals). Socrata itself works keyless (HTTP 200, as on Day 29) — the data just isn't there. |
| MTA GTFS-realtime, `https://api-endpoint.mta.info/Dataservice/mtagtfsfeeds/nyct%2Fgtfs` | HTTP 200, `Content-Length: 233243`, `Content-Type: text/plain` (protobuf binary) | **Rejected as primary** — real-time only (no archive), protobuf (needs `gtfs-realtime-bindings`, an extra dependency), and MTA's key requirement is unclear from the bare 200. MBTA's JSON API is strictly easier and fully verified. Kept as a noted alternative only. |
| MBTA `filter[route_type]` on `/predictions` | HTTP 400: `"filter[route_type] must be used in conjunction with another filter[]"` | Not a data problem — use `filter[route]=<comma-separated ids>` instead (verified 200). |

## 2. Metrics to compute

Definitions (all in minutes unless stated; delay > 0 = late):

- **`delay_minutes = predicted_time − scheduled_time`**, per prediction, on arrival
  time if present else departure time. Computed after joining prediction → schedule.
- **On-time threshold:** a trip is **on time iff −1 ≤ delay_minutes ≤ +5**
  (industry-standard transit window; MBTA's own bus standard is 1 min early to
  5 min late). Also report the stricter **±3 min** window as a sensitivity column.
  Early beyond −1 min counts as "early", late beyond +5 min as "late".
- **On-time %** = on-time predictions ÷ predictions with a computable delay, × 100.
- **Mean / median delay** (minutes) per route, per stop, per hour-of-day bin.
- **p90 / p95 delay** (minutes) per route — the tail that passengers actually feel.
- **% late (> 5 min)** and **% severely late (> 10 min)** per route.
- **Reliability score (scorecard, 0–100)** — formula candidate, to be fixed by the
  planner:
  `score = 0.5 × on_time_pct + 0.3 × max(0, 100 − 10 × mean_abs_delay) + 0.2 × max(0, 100 − 5 × p90_delay)`,
  where `mean_abs_delay` is the mean of |delay| and all terms are 0–100. Rationale:
  half the weight on the headline on-time %, the rest split between typical and
  tail lateness. Alternative (simpler, if the planner prefers): `score = on_time_pct`
  alone, with mean/p90 shown as supporting columns. Either way the scorecard must
  show the raw components, never the score alone.
- **Route comparison:** rank the 8 routes by reliability score, on-time %, mean delay,
  p90 delay; best vs worst route with the gap in minutes and percentage points.
- **Stop-level:** worst-10 stops by mean delay (min. 5 observations per stop, else
  flagged "low-n"); best-10 stops likewise. Stop ranking must carry the n.
- **Time-of-day:** mean delay and on-time % by scheduled hour bin (09:00, 10:00,
  11:00, … as covered by the snapshot); note the coverage window explicitly.
- **SQL:** the analysis must include at least one SQL query (e.g. DuckDB/SQLite over
  the fetched frame) producing the route scorecard — the roadmap lists SQL as a core
  skill. GIS: stop lat/lon map of mean delay by stop.
- **"Prediction" skill — honest scope:** the live feed is a real-time snapshot with
  no history, so **no trained delay forecast is supportable**. Do not force an ML
  model. The honest deliverable is descriptive quantification + scorecard. If the
  planner wants a forward-looking element, the only defensible one is a **naive
  baseline**: "expected delay for route R in hour H = the snapshot's mean delay for
  R in H", labelled as a same-sample baseline, not a forecast, with no accuracy claim.
  (A genuine forecast would need days of archived GTFS-RT, which no keyless source
  in this probe provides.)

## 3. Licence / attribution

- **Licence/terms:** use of MBTA data is governed by the **MassDOT Developers
  License Agreement** (linked from `https://www.mbta.com/developers/v3-api`).
  Free for this portfolio use; no key, no fee, no registration required at the
  keyless tier.
- **Attribution (required in README + dashboard + notebook):**
  "Data: MBTA V3 API (api-v3.mbta.com), © Massachusetts Bay Transportation
  Authority / MassDOT, used under the MassDOT Developers License Agreement.
  Real-time snapshot taken 2026-12-07 (morning, America/New_York); not an
  MBTA publication and not a full-day sample."
- No personal data is involved. No credentials, no secrets, no API key.

## 4. Synthetic-fallback note

If `/predictions` is unreachable or returns non-200 twice (after backoff), the
coder switches to a **labelled-synthetic** dataset — never silent, never
presented as real:

- **Seed:** 42. **Rows:** 1,200. **Schema (identical to the live frame):**
  `route` (8 subway routes), `stop_id`, `stop_name`, `direction_id`,
  `scheduled_time`, `predicted_time`, `delay_minutes`, `trip_id`,
  `fetched_at` (all 2026-12-07 morning EST).
- **Generation:** scheduled times on a 09:00–12:00 EST grid; per-route base delay
  drawn from a Normal(mean, sd) with route means Red +2.5, Orange +1.8, Blue +0.8,
  Green-B +3.5, Green-C +3.0, Green-D +2.2, Green-E +2.8, Mattapan +1.2 minutes
  (sd 3.0), clipped to [−5, +25]; 5% of rows get a +10–20 min disruption spike.
  Stop names: generic `"<Route> Station <n>"` with plausible Boston lat/lon jitter
  around 42.35, −71.06 (clearly synthetic coordinates are NOT required — the
  station names themselves mark it synthetic).
- **Labelling (mandatory):** file `data/raw/mbta_predictions_synthetic.json`;
  `data_source.json` records `synthetic: true, seed: 42`; README, dashboard and
  notebook all carry a visible "SYNTHETIC — live MBTA feed unavailable" banner.
  Synthetic output goes to `data/raw/*_synthetic.json` and is git-ignored per the
  portfolio data-commit rule; it must never overwrite a live fetch.

## 5. Verification status

- [x] Endpoints confirmed against the live API 2026-12-07 (see §1.2 table; all HTTP 200 keyless)
- [x] Rate limit confirmed from MBTA's own Best Practices page (20/min keyless, 1,000/min with free key) **and** live response headers (`x-ratelimit-limit: 20`)
- [x] Delay computable: 87/100 probed predictions joined to a schedule; sample delays −2.9…+0.5 min
- [x] Licence/attribution confirmed (MassDOT Developers License Agreement, §3)
- [x] NYC TLC rejection recorded with evidence (§0, §1.3)
- [x] No historical archive exists via this API — snapshot-only nature recorded honestly (§1.2, §2)

### Unverified / conflicts — none blocking

- Exact full-snapshot row count is an estimate (~500–1,500 per snapshot), not a
  measured total: the probe paged only the first 100 rows. The coder measures the
  real count on fetch and records it in `data_source.json`; the plan must not
  hard-code a row count.
- `filter[route_type]` requires a companion filter (HTTP 400 observed) — resolved:
  use `filter[route]=…` (verified 200).
- MTA GTFS-RT returned 200 without a key, which contradicts MTA's documented
  key requirement — unresolved, but irrelevant: MBTA is chosen and MTA is not used.
  Do not re-probe MTA.
- Bus scope excluded by decision (§1.2), not by a failed probe — recorded so a
  later role does not "fix" it by adding 170 bus routes.
