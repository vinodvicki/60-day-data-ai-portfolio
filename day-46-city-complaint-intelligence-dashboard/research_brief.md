# Research Brief — Day 46: City Complaint Intelligence Dashboard

Role 1 (Researcher), verified 2026-12-23 (one lean probe pass; counts,
aggregates and ≤10-row samples only — no bulk fetch). Later roles: copy
these endpoints/params, do not re-search.

Roadmap scope: analyse 311 issue types, response times, spatial clusters
and service backlogs; deliverable is a 311 issue dashboard with
agency-level findings. Skills: public data APIs, GIS, dashboards, KPI
analysis.

## 1. Verified source

| Item | Verified value |
|---|---|
| Dataset | "311 Service Requests from 2020 to Present", NYC Open Data (Office of Technology and Innovation, OTI) |
| Dataset ID | `erm2-nwe9` |
| Resource endpoint | `https://data.cityofnewyork.us/resource/erm2-nwe9.json` |
| Metadata endpoint | `https://data.cityofnewyork.us/api/views/erm2-nwe9` (HTTP 200; `/api/1/metadatas/erm2-nwe9` is 404 — do not use) |
| Total rows (probe 2026-12-23) | 23,574,881 |
| Coverage | `created_date` 2020-01-01T00:00:00 → 2026-12-22T02:17:03 at probe time (daily updates; metadata `rowsUpdatedAt` = 2026-12-23T02:32:46Z) |
| Update frequency | Daily (metadata custom fields: Automation = Yes) |
| Auth | **No key required** — all probes below were anonymous HTTP 200. Optional free Socrata app token via `X-App-Token` header (env var only, never hard-coded) raises throttling limits |
| Rate limits | Socrata docs (dev.socrata.com/docs/app-tokens.html, /consumers/getting-started.html): anonymous requests share a per-IP throttle pool, HTTP 429 when throttled; app-token requests get their own pool (docs cite up to 1,000 req/rolling hour; another Socrata page says token requests are not throttled unless abusive — treat ~1,000/hr as the safe planning number). Our design needs <15 requests total, so anonymous is fine |
| Licence / terms | Metadata `license` field is **null** — that is expected, not an omission: NYC Local Law 11 of 2012 requires public datasets be available without registration, licence requirement or usage restrictions (NYC Open Data Technical Standards Manual, cityofnewyork.github.io/opendatatsm/publicpolicies.html). Terms ask re-publishers to identify source/version/modifications; City gives no warranty of completeness/accuracy. Action: attribute "Source: NYC Open Data, 311 Service Requests from 2020 to Present (erm2-nwe9), accessed <date>; sample/filtering described in data/README.md" |
| Data dictionary | Attached in metadata: `311_ServiceRequest_2020-present_DataDictionary_Updated_2025.xlsx` |
| PII note (dataset description) | "the data does not reveal any personally identifying information about the customer who made the request" — but exact incident addresses ARE present (see §5 privacy plan) |

Scope caveat from the dataset description: it contains **only service
requests that can be directed to specific agencies** — not all 311
contacts (information-only calls etc. are absent). Expected values change
over time; value lists are not exhaustive.

### SoQL parameters (all verified live in probes)

`$select`, `$where`, `$group`, `$order`, `$limit`, `$offset` all work as
documented. Gotchas:

- **Default `$limit` is 1,000** and SODA 2.x caps a page at **50,000** —
  a query without explicit `$limit` silently truncates. Always set
  `$limit` explicitly and assert returned rows == a preceding
  `count(*)` for the same `$where`.
- Offset pagination without `$order` is unstable. Always
  `$order=created_date ASC, unique_key ASC` (unique_key breaks ties).
- **Null fields are omitted from JSON rows entirely** (observed:
  `due_date`, `city` missing in sample rows). Build records against a
  fixed schema list, never from the first row's keys.
- Cast + modulo works in `$where`: `unique_key::number % 20 = 0`
  (verified, §3). `count(distinct x)` works.
- Timestamps are naive local (NYC wall-clock) `calendar_date` values,
  e.g. `2026-11-01T00:00:16.000`, no timezone suffix.

## 2. Fields (actual names/types from metadata, 2026-12-23)

`unique_key` text · `created_date` calendar_date · `closed_date`
calendar_date · `agency` text · `agency_name` text · `complaint_type`
text (display name now "Problem (formerly Complaint Type)") ·
`descriptor` text ("Problem Detail") · `descriptor_2` text ·
`location_type` text · `incident_zip` text · `incident_address` text ·
`street_name` text · `cross_street_1/2` text ·
`intersection_street_1/2` text · `address_type` text · `city` text ·
`landmark` text · `facility_type` text · `status` text · `due_date`
calendar_date · `resolution_description` text ·
`resolution_action_updated_date` calendar_date · `community_board` text ·
`council_district` text · `police_precinct` text · `bbl` text ·
`borough` text · `x_coordinate_state_plane` number ·
`y_coordinate_state_plane` number · `open_data_channel_type` text ·
`park_facility_name` text · `park_borough` text · `vehicle_type` text ·
`taxi_company_borough` text · `taxi_pick_up_location` text ·
`bridge_highway_name/direction/segment` text · `road_ramp` text ·
`latitude` number · `longitude` number · `location` point ·
plus 4 `:@computed_region_*` numbers (ignore).

## 3. Probe evidence (2026-12-23, anonymous, all HTTP 200)

Base: `https://data.cityofnewyork.us/resource/erm2-nwe9.json`
(URL-encoded in flight; shown decoded).

1. `$select=count(*) as n, min(created_date), max(created_date), max(closed_date)`
   → n=23,574,881; min 2020-01-01; max created 2026-12-22T02:17:03;
   **max closed_date 2033-03-01** (future-dated junk exists somewhere in
   the full table — duration code must sanity-cap, see §6).
2. Month counts (`$where=created_date >= '<m>-01' AND created_date < '<next>-01'`):
   Oct 2026 = 347,786; **Nov 2026 = 332,631**; Dec 1–22 2026 = 232,782.
   Nov 1–7 = 72,771 (~10.4k/day); Nov 1–14 = 155,128. A full month
   row-level pull is far over the data-commit budget; even 7 days is.
3. Deterministic sampling counts, Nov 2026:
   `unique_key::number % 10 = 0` → 33,246 (10.00% of 332,631);
   `% 20 = 0` → **16,621** (5.00%); `unique_key like '%00'` → 3,338.
   Modulo on the numeric key behaves uniformly.
4. Nov 2026 exact group-bys (`$select=<f>,count(*) as n&$group=<f>&$order=n DESC`):
   - borough: BROOKLYN 106,383; QUEENS 76,298; MANHATTAN 71,179;
     BRONX 67,495; STATEN ISLAND 10,926; Unspecified 350.
   - status (as of 2026-12-23): Closed 295,336 (88.8%); Open 23,661;
     In Progress 12,410; Assigned 1,043; Pending 163; Unspecified 18.
   - agency (14 distinct, complete list): NYPD 139,471; HPD 97,225;
     DSNY 22,174; DOT 19,613; DEP 16,363; DOB 9,624; DHS 7,814;
     DPR 7,736; DOHMH 6,924; TLC 3,167; DCWP 1,826; OOS 345; EDC 320;
     OTI 29.
   - complaint_type top: Illegal Parking 57,299; HEAT/HOT WATER 38,635;
     Noise - Residential 31,456; Blocked Driveway 16,848;
     Noise - Street/Sidewalk 10,207; UNSANITARY CONDITION 9,235;
     Noise 6,168; Abandoned Vehicle 6,010; **Heat/Hot Water 5,887**
     (case-variant duplicate of HEAT/HOT WATER — normalisation needed,
     §6); PLUMBING 5,564; Street Condition 5,538; …
     180 distinct complaint types, 243 distinct zips, 332,631 distinct
     unique_keys (= row count, no duplicates in Nov).
   - channel: ONLINE 184,305; MOBILE 62,170; PHONE 59,854;
     UNKNOWN 23,028; OTHER 3,274.
5. Sample rows (`$limit=5/10`, slim `$select`, ordered): fields/types as
   §2; lat/long carry ~14 decimal places (exact-location precision —
   must round before committing, §5); `due_date`/`city` absent when null.
   10-row slim JSON = 4,544 bytes (~454 B/row in JSON with full
   agency_name and full-precision coordinates).
6. Nov 2026 data-quality counts: closed before created = 418 (0.13%);
   status Closed but no closed_date = 1; not-Closed but closed_date
   present = 4,241 (reopened/updated records); null latitude = 4,723
   (1.4%); null incident_zip = 3,113 (0.9%); borough Unspecified = 350,
   null borough = 0; due_date present = 978 (0.29% — too sparse for SLA
   analysis); closed_date present = 299,576; closed_date after
   2026-12-23 = 0 within Nov cohort.

## 4. Recommended design (ONE concrete design)

**Cohort:** all requests **created in November 2026** (Sun 2026-11-01 →
Mon 2026-11-30, a complete recent month; December 2026 is incomplete at
build time). Status/closed_date are as of the coder's fetch date
(record it in `data_source.json`); by 2026-12-23 the cohort already has
23–52 days of follow-up, so backlog/response analysis is meaningful.
Label everything "November 2026 cohort, status as of <fetch date>" —
never "2026" or "citywide annual". November is heating-season onset
(HEAT/HOT WATER is #2) — seasonal mix caveat mandatory.

Two layers, both from the same endpoint:

**A. Exact aggregate tables (full 332,631-row cohort, via SoQL group-by).**
Small CSVs, exact counts — these carry the headline agency / complaint /
borough / backlog-share findings, no sampling error:
- `agency × status`, `agency × complaint_type` (≤14×180 rows),
  `borough × complaint_type`, `borough × status`, daily created counts
  (30 rows), `incident_zip` counts (243 rows), channel counts,
  agency code→name lookup (`$group=agency,agency_name`).
- Each query: `$where=<Nov window>`, `$limit=50000`, `$order` on group
  keys; assert group counts sum to the cohort `count(*)`.

**B. Row-level deterministic 5% sample for distributions**
(response-time percentiles, backlog age, grid hotspots — things
aggregates can't give):
```
$where=created_date >= '2026-11-01T00:00:00'
       AND created_date < '2026-12-01T00:00:00'
       AND unique_key::number % 20 = 0
$order=created_date ASC, unique_key ASC
$limit=50000        (single page; expected 16,621 rows at probe time —
                     re-count at fetch, assert equality; count will
                     drift slightly as Nov records are corrected)
$select=<slim list in §5>
```
- Size estimate: slim CSV ≈ 150–180 B/row → ~2.5–3.0 MB raw CSV,
  **~0.4–0.6 MB gzipped** (`nyc311_nov2026_sample.csv.gz`) — inside
  <1 MB/file and <5 MB/day-folder. Aggregates add <0.5 MB total.
  (Estimate from the 454 B/row JSON probe minus JSON key overhead,
  agency_name and coordinate precision; coder verifies actual size and
  reports it. If gzip somehow exceeds 1 MB, split by half-month —
  do not shrink the sample silently.)
- Representativeness: modulo on unique_key is deterministic and
  reproducible, effectively uniform (exactly 5.00% in probe). It is
  **not** a designed random sample — coder must validate sample shares
  vs Layer-A exact shares (agency, borough, status) and publish the max
  absolute difference; expect <0.5 pp. Rare agencies (OTI n=29 exact →
  ~1–2 sampled) get exact-count treatment only; suppress/flag
  sample-based stats for groups with sampled n < 30.
- Fallback if API is down at coder time: labelled synthetic data per
  portfolio rule (`*_synthetic.json`, git-ignored, `synthetic: true`,
  seed 42) — but the API was healthy and keyless at probe time, so
  synthetic is a last resort, not the plan. Do not switch city silently;
  report a blocker with evidence instead.

## 5. Fields: fetch / commit / exclude (privacy)

Fetch and commit (row-level sample): `unique_key`, `created_date`,
`closed_date`, `agency`, `complaint_type`, `descriptor`,
`location_type`, `incident_zip`, `borough`, `status`, `due_date`,
`open_data_channel_type`, and **derived** `latitude_r3`/`longitude_r3`
(lat/long rounded to 3 decimals ≈ 100 m grid; raw precision dropped
before writing any file). `agency_name` only via the lookup table.

Never fetch (exact-address / identifying / free-text): `incident_address`,
`street_name`, `cross_street_1/2`, `intersection_street_1/2`,
`landmark`, `park_facility_name`, `bbl` (parcel ID), `location` point,
`x/y_coordinate_state_plane` (precise), `taxi_pick_up_location`,
`resolution_description` (long free text), `descriptor_2`. Skip as
redundant/lean: `city`, `address_type`, `facility_type`,
`community_board`, `council_district`, `police_precinct`,
`resolution_action_updated_date`, vehicle/bridge/park fields,
`:@computed_region_*`.

Spatial analysis at borough / ZIP / ~100 m–500 m grid-cell level only
(aggregate rounded coordinates into grid cells; suppress cells with
very small counts in any public map). No address-level mapping.

## 6. Metric definitions, quirks, caveats

- **Volume / mix:** exact Layer-A counts and shares (agency, complaint
  type, borough, ZIP, channel, daily trend within November).
- **Complaint-type normalisation:** case variants exist (HEAT/HOT WATER
  38,635 + Heat/Hot Water 5,887). Normalise by upper-casing/trimming for
  grouping, keep original label in a mapping table, disclose merged
  counts. Check descriptor similarly before grouping.
- **Response time:** `closed_date − created_date`, **only** where
  `status = 'Closed'` and `closed_date >= created_date`. Exclude and
  count separately: closed-before-created (418 exact / ~21 expected in
  sample), Closed-without-closed_date (1), not-Closed-with-closed_date
  (4,241 — status is authoritative; do not treat as resolved). Cap/
  flag absurd durations (full table has closed_date in 2033; Nov cohort
  had none after 2026-12-23, but re-check at fetch).
- **Censoring (must be stated on the dashboard):** still-open requests
  have no response time yet. Median-among-closed is biased downward for
  slow agencies. Always pair it with "% still open at fetch date" and
  backlog age. Threshold shares ("% closed within 1/3/7/14 days",
  denominator = full cohort/sample) are only valid for thresholds fully
  observed for every cohort member: with fetch ≥ 2026-12-14, 1/3/7/14 d
  are fully observed for all of November; **30 d is not** (Nov 30 + 30 d
  = Dec 30) — either omit 30 d or compute it only on the
  created ≤ fetch−30 d subset and label the subset.
- **No official SLA:** `due_date` is present for only 0.29% of the
  cohort and no official SLA was verified. Thresholds are
  **descriptive benchmarks chosen for this dashboard, not NYC SLA
  targets** — label them exactly that way. Do not invent SLA claims.
- **Backlog:** not-Closed at fetch date (Open / In Progress / Assigned /
  Pending / Unspecified — define the set explicitly; Nov exact
  not-Closed = 37,295, 11.2%). Backlog age = fetch date − created_date.
  Report by agency: backlog count, share of agency cohort, median age.
- **Spatial hotspots:** counts/shares by borough, ZIP and grid cell.
  **No population denominator in this design** — a high-count ZIP is not
  necessarily high-rate. Borough per-capita rates would need a sourced
  Census population table (feasible as a small static lookup, but not
  verified in this pass — planner decides; if added, cite source/year
  and do ZIP-level rates only with a ZCTA caveat, ZIP ≠ ZCTA).
  Reporting-propensity bias (who calls 311, channel mix ONLINE 55% /
  PHONE 18%) also shapes the map — state it.
- **Other quirks:** borough `Unspecified` 350 (0.1%), keep as its own
  category, don't drop silently; null lat/long 1.4% and null ZIP 0.9%
  excluded from spatial views with counts disclosed; DST ended
  2026-11-01 — naive-local durations crossing fall-back are off by ≤1 h,
  negligible at day scale, note in methodology; records are corrected
  over time, so a re-fetch will not byte-match — provenance = fetch
  timestamp + query params + row counts in `data_source.json`.
- **Agency findings framing:** NYPD+HPD = 71% of November volume;
  compare agencies on mix, closure share, median response (with
  censoring caveat) and backlog age — not a league table of "best/worst"
  without the complaint-mix context (agencies handle different work).

## 7. Gaps / not verified

- No official NYC 311 SLA verified (and due_date too sparse to use).
- Census/borough population denominators not sourced in this pass.
- Sample-vs-exact share validation and actual gzipped size are coder
  checks (estimates above).
- Whether `unique_key` assignment could correlate with agency/channel
  (modulo bias) — mitigated by the share-validation check in §4B.
- Data-dictionary xlsx not opened; field meanings taken from metadata
  names + dataset description, sufficient for the planned metrics.

## 8. Next role (planner) first step

Freeze in `plan.md`: the Nov-2026 cohort + Layer A/B queries above
verbatim, the §5 field list, metric definitions incl. censoring/SLA
labelling, whether to add sourced borough population rates, exact file
tree, charts/dashboard layout, and the §8 success checklist (incl.
sample-share validation, size limits, privacy field audit).
