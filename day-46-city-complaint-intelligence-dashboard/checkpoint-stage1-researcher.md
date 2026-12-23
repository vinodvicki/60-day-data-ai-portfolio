# Checkpoint — Stage 1 Researcher (Day 46, 2026-12-23)

## What was produced
- `research_brief.md` in this folder (full verified brief per AGENTS.md
  researcher gate) and this checkpoint. No code, no plan.md, no data yet.

## Verified numbers / facts
- NYC 311 Socrata endpoint live, anonymous (no key):
  `https://data.cityofnewyork.us/resource/erm2-nwe9.json`
  ("311 Service Requests from 2020 to Present", OTI, daily updates).
  Metadata: `/api/views/erm2-nwe9` HTTP 200 (48 fields, names/types in
  brief §2); `/api/1/metadatas/...` 404s.
- Total 23,574,881 rows; created 2020-01-01 → 2026-12-22 at probe;
  max closed_date 2033-03-01 (junk durations exist — cap/flag).
- Nov 2026 cohort = 332,631 rows (Oct 347,786; Nov 1–7 alone 72,771),
  so a full-month row pull busts the <1 MB/file, <5 MB/day rule.
  `unique_key::number % 20 = 0` → 16,621 rows (exactly 5.00%);
  `% 10` → 33,246. Modulo sampling verified live.
- Design: exact SoQL group-by aggregates for the full Nov 2026 cohort
  (agency/borough/complaint/status/ZIP/daily/channel) + deterministic
  5% row sample (16,621 rows, single page `$limit=50000`,
  `$order=created_date,unique_key`) for response-time/backlog/grid
  distributions. Est. ~0.4–0.6 MB gzipped slim CSV.
- Nov exact: Closed 88.8% as of 2026-12-23, not-Closed 37,295;
  NYPD 139,471 + HPD 97,225 = 71% of volume; 14 agencies, 180
  complaint types, 243 ZIPs; boroughs BROOKLYN 106,383 … STATEN ISLAND
  10,926, Unspecified 350.
- Quirks counted: closed-before-created 418; Closed w/o closed_date 1;
  not-Closed with closed_date 4,241; null lat 1.4%; null ZIP 0.9%;
  due_date present only 0.29% (no SLA analysis possible; thresholds
  descriptive only); complaint case-duplicates (HEAT/HOT WATER vs
  Heat/Hot Water).
- Licence: metadata licence null by design — NYC Local Law 11 of 2012
  (no registration/licence/usage restrictions); attribute source +
  modifications. Rate limits: anonymous per-IP pool, 429 on throttle;
  optional `X-App-Token`; design needs <15 requests.
- Privacy: never fetch incident_address/streets/landmark/bbl/precise
  coords/resolution free text; commit lat/long rounded to 3 dp only;
  spatial at borough/ZIP/grid level (brief §5).

## Known gaps / decisions for planner
- Censoring: median-among-closed biased; pair with % still open +
  backlog age. 30-day closure share not fully observed until Dec 30 —
  omit or subset-label. November seasonality (heating) caveat.
- No population denominator verified — hotspot counts ≠ rates; planner
  decides on sourced Census borough rates (ZIP rates need ZCTA caveat).
- Coder must validate sample shares vs exact aggregates (publish max
  diff), verify actual gzip size, assert fetched rows == count query.

## Next role's first step
Planner: freeze cohort/queries/fields/metrics from `research_brief.md`
into `plan.md` with exact file tree, dashboard layout and success
checklist — do not re-search endpoints.
