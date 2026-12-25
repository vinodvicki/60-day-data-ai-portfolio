# Checkpoint — Stage 1 Researcher (Day 48, 2026-12-25)

## What was produced
- `research_brief.md` in this folder (full verified brief per AGENTS.md
  researcher gate) and this checkpoint. No code, no plan.md, no data,
  nothing pushed to GitHub. Probes were metadata + count/group-by
  aggregates + ≤3-row slim samples only; no bulk fetch.

## Verified numbers / facts
- Primary station source: NYC Open Data "Facilities Database" (DCP
  FacDB) `ji82-xba5`, endpoint
  `https://data.cityofnewyork.us/resource/ji82-xba5.json`, anonymous
  HTTP 200 (no key), updated 2026-07-16, every-6-months. 34,446 rows
  total; emergency subset by `factype`: FIREHOUSE 219 (FDNY),
  AMBULANCE STATION 35 (FDNY), EMERGENCY MEDICAL STATION 25 (NYCHHC),
  EMERGENCY MEDICL STN (sic) 6 (FDNY 2 / DOHMH 2 / Non-public 1 /
  DOT 1). Primary design = 219 fire + 35 FDNY EMS as separate layers;
  other 31 excluded with documented rationale (hospital/legacy labels,
  duplicate coordinates — 9 two-row coordinate groups in the 285-row
  superset, incl. "BELVUE HOSP/OCME/EMS STATION 8" under both EMS
  types) and counted in DQ, plus sensitivity footnote.
- Cross-check: "FDNY Firehouse Listing" `hc8x-tcnd` (updated
  2022-04-08, as-needed) independently = 219 firehouses, identical
  borough counts (Bronx 34, Brooklyn 66, Manhattan 48, Queens 51,
  Staten Island 20). Coordinates differ ≈9 m by geocoding vintage —
  use FacDB coordinates only. No standalone FDNY EMS dataset exists
  (catalog searches returned 0).
- Station completeness (285 superset): lat/lon 285/285, `uid` distinct
  285/285 (key; `facname` only 275 distinct), `nta2020`/`zipcode`
  284/285 (missing row = MARINE 1, waterfront, keep + flag).
  **`capacity` = 0 for all 285** — no staffing/apparatus/capacity data
  exists in source; quote as caveat evidence.
- Population areas: "Modified Zip Code Tabulation Areas (MODZCTA)"
  `pri4-ifjk` (DOHMH, updated 2020-05-13) — 178 areas, `pop_est`
  total 8,443,636 (2018 ACS 5-year aggregated, per column
  description; 2010 ZCTA-based polygons), min 0 (1 area), max
  112,425, geometry `the_geom` multipolygon included, **no borough
  field** (borough metrics are station/assignment-based only).
- Dead ends verified, do not retry: Census API
  (`api.census.gov/data/2020/dec/pl?...tract:*...county:061`) returns
  HTTP 200 HTML "Missing Key" — key now required, breaks no-key
  design. 2020 NTAs `9nt8-h7nd` (262 areas, 197 type-0) have geometry
  but no population; NTA population `swpk-hqdp` is 2000/2010 only
  (195 NTAs, 2010 total 8,175,133), unjoinable codes, no centroids.
  SoQL has no `centroid()` (HTTP 400 verified) — centroids computed
  in-pipeline (area-weighted polygon centroid, labelled geometric,
  not population centroid).
- Licence: null on all three datasets by portal design — NYC Local
  Law 11 of 2012 §23-502(d), no registration/licence/usage
  restrictions, attribute source + modifications (as Day 47). Rate
  limits: anonymous per-IP Socrata pool, 429 on throttle, optional
  `X-App-Token`; design needs <10 requests. Exact full-population
  design, no sampling; committed slim CSVs est. <150 KB total, raw
  MODZCTA geometry behind a <1 MB size gate (simplified GeoJSON or
  centroid-bubble fallback for the choropleth).
- Metrics frozen as proposals in brief §5: per-area nearest /
  second-nearest haversine km + stations within 1/2 km, per layer;
  distance bands ≤0.5 / 0.5–1 / 1–1.5 / 1.5–2 / >2 km (project-chosen
  descriptive bands, no FDNY/NFPA standard verified or cited);
  population-weighted mean/median nearest distance; band population
  shares; assigned-population-per-station distribution (centroid
  assignment, explicitly not catchment/workload); citywide stations
  per 100k. No response times, no "uncovered"/unsafe rankings.

## Known gaps / decisions for planner
- Caveat-first framing mandatory: straight-line centroid proxy ≠
  travel/response time; station ≠ staffing/capacity; vintage stack
  (stations Jul 2026 vs population 2018 ACS on 2010 boundaries);
  edge effects (non-NYC stations excluded); EMS definition judgement
  + sensitivity — all defined in brief §6.
- Not verified: FacDB limitations doc / MODZCTA dictionary attachments
  unopened; whether NYCHHC EMS rows are active bases and FDNY EMS
  deployment model (deliberately not asserted); 2020 NTA type codes;
  full geometry payload size (coder gate).
- Fallback order: FacDB down → `hc8x-tcnd` fire-only (EMS dropped +
  disclosed); MODZCTA down → blocker, no silent substitute; labelled
  synthetic last resort only.

## Next role's first step
Planner: freeze station definition, queries, centroid/distance
methods, metrics/bands and caveat placement from `research_brief.md`
into `plan.md` with exact file tree, dashboard layout and success
checklist — do not re-search endpoints.
