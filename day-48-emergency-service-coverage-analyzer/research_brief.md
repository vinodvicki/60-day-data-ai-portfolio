# Research Brief — Day 48: Emergency Service Coverage Analyzer

Role 1 (Researcher), verified 2026-12-25 (one lean probe pass; metadata,
count/group-by aggregates and ≤3-row slim samples only — no bulk fetch).
Later roles: copy these endpoints/params, do not re-search.

Roadmap scope: map station/clinic locations against population or
travel-access proxies, noting proxies are not real response times.
Deliverable: geographic coverage gaps map. Skills: public data APIs,
GIS, dashboards, KPI analysis. Suggested: NYC 311; local government
open data; Census.

**Headline caveat (must appear on the dashboard, not buried):** every
distance in this project is a **straight-line (haversine) distance from
a population area's geometric centroid to the nearest listed station
point**. It is not a travel distance, not a response time, and not a
measure of service quality or safety. A station point says nothing
about staffing, apparatus/ambulances available, call volume, or
whether a unit is in quarters. This project must never publish an
"unsafe / worst-served neighbourhood" ranking; areas are described
only as having a longer or shorter centroid-to-station straight-line
proxy, with the caveats in §6 attached wherever areas are listed.

## 1. Verified sources (all NYC Open Data / Socrata, no key)

| # | Dataset | ID | Role in design |
|---|---|---|---|
| S1 | "Facilities Database" (DCP City Planning Facilities Database, FacDB) | `ji82-xba5` | **Primary station source** — firehouses + FDNY ambulance stations, with coordinates and `nta2020` |
| S2 | "Modified Zip Code Tabulation Areas (MODZCTA)" (DOHMH) | `pri4-ifjk` | **Population areas** — 178 areas, population estimate + polygon geometry in one dataset |
| S3 | "FDNY Firehouse Listing" (FDNY) | `hc8x-tcnd` | **Cross-check only** — independent firehouse count/borough validation |

Endpoints (all probed anonymous, HTTP 200, no key/token):
`https://data.cityofnewyork.us/resource/<id>.json` and metadata
`https://data.cityofnewyork.us/api/views/<id>`.

| Item | S1 FacDB `ji82-xba5` | S2 MODZCTA `pri4-ifjk` | S3 FDNY `hc8x-tcnd` |
|---|---|---|---|
| Attribution | Dept. of City Planning (DCP) | DOHMH | FDNY |
| Category | — (facilities, 34,446 rows total) | Health | Public Safety |
| `rowsUpdatedAt` at probe | 2026-07-16T17:33:28Z | 2020-05-13T23:28:12Z | 2022-04-08T18:08:37Z |
| Update frequency (metadata) | Every 6 months, automation Yes | As needed, automation No | As needed, automation No |
| Date made public | — | 5/19/2020 | 7/30/2011 |
| Licence field | null | null | null |

Licence/terms: metadata `license` is null on all three — expected on
this portal, not an omission: NYC Local Law 11 of 2012 (Admin Code
§23-502(d)) requires public datasets be available without registration,
licence requirement or usage restrictions; re-publishers may be
required to identify source, version and modifications; City gives no
warranty of completeness/accuracy (verified Day 47; NYC Open Data
Technical Standards Manual,
https://cityofnewyork.github.io/opendatatsm/publicpolicies.html).
Action: attribute each dataset by name + ID + access date and describe
filtering/derivation in `data/README.md`.

Auth/rate limits: **no key required** — every probe was anonymous
HTTP 200. Same Socrata platform as Days 46–47: anonymous requests share
a per-IP throttle pool (HTTP 429 when throttled); optional free app
token via `X-App-Token` header (env var only, never hard-coded). This
design needs <10 requests total, so anonymous is fine. Default
`$limit` is 1,000, page cap 50,000 — always set `$limit` explicitly
and assert returned rows == a preceding `count(*)` for the same
`$where` (Day 46 rule). Null fields are omitted from JSON rows —
build records against a fixed schema list.

### Why not Census / NTA population (verified dead ends, do not retry)

- **Census API now requires a key**: probe
  `https://api.census.gov/data/2020/dec/pl?get=NAME,P1_001N&for=tract:*&in=state:36 county:061`
  returned HTTP 200 `text/html` titled "Missing Key" (8,764 bytes),
  not JSON. A keyed source breaks the no-key design; do not build on it.
- **2020 NTAs** (`9nt8-h7nd`, DCP, quarterly, rowsUpdatedAt
  2026-11-02): 262 areas (197 `ntatype=0` residential; 40 type 9, 14
  type 7, 8 type 6, 2 type 8, 1 type 5 — type meanings not verified,
  do not label them), fields `borocode/boroname/countyfips/nta2020/
  ntaname/ntaabbrev/ntatype/cdta2020/cdtaname/shape_leng/shape_area/
  the_geom` (multipolygon). **No population field**, and no verified
  no-key 2020-NTA population table was found in the catalog. Geometry
  is heavy (one sample row with `the_geom` = 18,632 bytes).
- **Population by NTA** (`swpk-hqdp`, DCP): only 2000 and 2010
  decennial counts, 195 NTAs each (2010 total 8,175,133; 2000 total
  8,008,278), 2010-vintage NTA codes (e.g. `BK09`) that do not join to
  2020 NTA codes, and no geometry/centroids. Too stale and unjoinable
  for the primary design; kept only as a degraded fallback (§7).
- Socrata SoQL has **no `centroid()` function** (verified: HTTP 400
  `query.soql.no-such-function`). Centroids are computed in the
  pipeline from polygon coordinates (§4).
- No standalone "FDNY EMS station locations" dataset exists in the
  catalog (searches "FDNY EMS station" / "EMS station" returned 0).
  EMS stations are only available via FacDB facility types (§2).

## 2. Station definition (the critical filtering decision)

FacDB is a 34,446-row all-facilities database; the emergency subset is
defined by `factype`. Verified group-by (2026-12-25):

| `factype` | `facsubgrp` | Rows | Operator (`opabbrev`) | Coordinates |
|---|---|---|---|---|
| `FIREHOUSE` | FIRE SERVICES | **219** | FDNY (all) | 219/219 |
| `AMBULANCE STATION` | OTHER EMERGENCY SERVICES | **35** | FDNY (all) | 35/35 |
| `EMERGENCY MEDICAL STATION` | OTHER EMERGENCY SERVICES | 25 | NYCHHC (all 25) | 25/25 |
| `EMERGENCY MEDICL STN` (sic) | OTHER EMERGENCY SERVICES | 6 | FDNY 2, NYCDOHMH 2, Non-public 1, NYCDOT 1 | 6/6 |

**Primary station set = `FIREHOUSE` (219) + `AMBULANCE STATION` (35)
= 254 FDNY-operated stations, analysed as two separate layers, never
pooled into one "emergency station" count.** Rationale, to be stated
in the README: the other 31 rows are excluded because (a) the 25
NYCHHC `EMERGENCY MEDICAL STATION` rows are hospital-corporation
facilities whose role as ambulance response bases is not documented
in the metadata, and at least some duplicate an FDNY ambulance-station
row at identical coordinates/name (sample: "BELVUE HOSP/OCME/EMS
STATION 8" appears under both types at 40.738747, −73.975343 —
9 coordinate groups in the 285-row superset contain 2 rows each);
(b) the 6 misspelled `EMERGENCY MEDICL STN` rows mix four operators
and include FDNY headquarters ("9 METROTECH CENTER", Brooklyn) — a
legacy/administrative label, not a station type. Excluded counts are
reported in the data-quality panel, not silently dropped. A
sensitivity count (EMS layer = 35 vs 35+25 deduplicated by rounded
coordinates) may be shown as a footnote; headline metrics use 35.

Cross-validation: S3 FDNY Firehouse Listing independently gives
**219 firehouses** with identical borough counts (Bronx 34, Brooklyn
66, Manhattan 48, Queens 51, Staten Island 20) — exact match with
FacDB `FIREHOUSE` by borough (FacDB `boro` values are upper-case:
`BRONX` etc.). Coordinates differ slightly between sources
(geocoding vintage; sample Battalion 10/Engine 22/Ladder 13:
40.778622,−73.955311 in S3 vs 40.778703,−73.955228 in S1, ≈9 m) —
immaterial at centroid-distance scale, but pick S1 coordinates only;
never mix coordinate sources within a layer.

Other verified station facts:

- 285-row superset: latitude/longitude present 285/285; `uid` distinct
  285/285 (use as station key); `facname` distinct only 275/285
  (name is **not** a key); `nta2020` present 284/285 and `zipcode`
  284/285 — the one missing row is "MARINE 1" (FIREHOUSE, Manhattan,
  40.740904,−74.011407, no ZIP/NTA: a marine unit on the waterfront —
  keep it, flag it; it is a real listed facility, and excluding it
  would be an undocumented edit).
- EMS borough counts (66-row superset): Bronx 15, Brooklyn 21,
  Manhattan 16, Queens 12, Staten Island 2. Coder recomputes for the
  35-row primary layer at fetch; do not publish superset counts as
  the EMS layer.
- **`capacity` is `0` for all 285 rows** (`captype` likewise empty of
  meaning): the source contains no staffing, apparatus, ambulance or
  capacity information whatsoever. This is evidence for the headline
  caveat, quote it.
- S3 `facilityname` encodes companies: name contains "Engine" 196,
  "Ladder" 143, "Battalion" 49, "Squad" 8, "Rescue" 5, "EMS"/
  "Ambulance" 0 (of 219). Company mix may be described (count of
  listed companies per firehouse name) but must be labelled a
  name-parsing descriptive, **not** capacity or staffing.
- S3 fields: `facilityname, facilityaddress, borough, postcode,
  latitude, longitude, community_board, community_council,
  census_tract, bin, bbl, nta` (2010 NTA **name**, 146 distinct —
  does not join to 2020 codes; do not use as a join key). All fields
  complete 219/219; no duplicate names or coordinate pairs; lat range
  40.512739–40.893028, lon −74.238950–−73.716081 (plausible NYC bbox —
  reuse as a coordinate sanity gate).
- FacDB fields to use: `uid, facname, factype, facsubgrp, boro,
  zipcode, latitude, longitude, nta2020, opabbrev, opname`.
  Do not fetch/commit street address (`address/addressnum/streetname`)
  — public facility data, but the analysis does not need it (Day 47
  policy). `geometry` text field is not needed; lat/lon suffice.

## 3. Population areas (MODZCTA)

`pri4-ifjk`: **178 areas**, fields `modzcta` (text), `label`
(comma-delimited populated ZIPs in the area), `zcta` (Census ZCTAs
combined), `pop_est` (number), `the_geom` (multipolygon). Verified:

- `pop_est` = "DOHMH population estimate for each MODZCTA, aggregated
  from the **2018 ACS 5-year** population estimates for each ZCTA"
  (column description). Total **8,443,636**; present 178/178; min 0
  (exactly 1 area with `pop_est=0` — keep it in the map/table, exclude
  from population-weighted denominators, count it in DQ); max 112,425;
  72 areas have `pop_est ≥ 50,000` holding 5,402,487 people.
- Geometry based on the **2010 Census ZCTA shapefile** (dataset
  description); MODZCTAs merge small ZIPs (sample: MODZCTA 10001 =
  ZCTAs 10001, 10119, 10199, label "10001, 10118"). One sample row
  with geometry = 3,354 bytes (sizes vary; full-geometry size is a
  coder check, §4).
- **No borough field.** Do not invent one from ZIP prefixes. Borough
  breakdowns are by *station* borough and by assigned population
  (§5); area-level borough would require a spatial join against NTA
  polygons (heavy geometry, §1) and is out of scope unless the
  planner explicitly adds it with the size gate.
- Vintage mismatch is inherent and must be disclosed wherever numbers
  appear: stations as listed Jul 2026 (FacDB) vs population 2018 ACS
  5-year (centred ~2016) on 2010 ZCTA boundaries. Population is a
  **residential** estimate — no daytime/commuter/tourist population,
  no demand/call-volume weighting.

## 4. Recommended design (ONE concrete design)

Exact, full-population design — no sampling anywhere. Three fetches,
each asserted against a preceding count query:

```
S1 stations:  GET /resource/ji82-xba5.json
  $where=factype in('FIREHOUSE','AMBULANCE STATION',
                    'EMERGENCY MEDICAL STATION','EMERGENCY MEDICL STN')
  $select=uid,facname,factype,facsubgrp,boro,zipcode,latitude,
          longitude,nta2020,opabbrev,opname
  $order=uid ASC   $limit=50000     (expected 285 rows at probe;
                                     primary layers 219 + 35 derived
                                     in-pipeline, excluded 31 counted)
S2 areas:     GET /resource/pri4-ifjk.json
  $select=modzcta,label,zcta,pop_est,the_geom
  $order=modzcta ASC   $limit=50000 (expected 178 rows)
S3 validation:GET /resource/hc8x-tcnd.json
  $select=borough,count(*) as n  $group=borough  (expected total 219)
  + count(*) total. Aggregates only; S3 rows are not committed.
```

- **Centroid**: computed in-pipeline per MODZCTA as the area-weighted
  centroid of the multipolygon (shoelace formula per ring, holes
  subtracted, parts weighted by absolute area; longitude scaled by
  cos(mean latitude) or computed in a local equirectangular projection
  — planner freezes one and documents it). Label it **geometric
  centroid**, never population centroid: residents are not uniformly
  distributed, and for large/irregular/waterfront areas the centroid
  can sit far from where people live (or in water). Sanity gate:
  centroid inside the NYC bbox above; report any area whose centroid
  falls outside its own polygon (possible for concave/multipart
  areas) in the DQ panel.
- **Distance**: haversine (great-circle, R = 6,371 km) from area
  centroid to every station in a layer; nearest, second-nearest, and
  counts within radii derived per area. 178 × 254 pairs is trivial;
  no spatial index or GIS dependency needed (stdlib math). If a GIS
  library is proposed, it must justify itself against this — small,
  pinned dependencies rule.
- **Committed data** (<1 MB/file, <5 MB/day): stations slim CSV
  (285 rows, ≈60 KB), MODZCTA slim CSV without geometry (178 rows,
  ≈15 KB), derived area table with centroid + metrics (≈30 KB),
  station assigned-population table. Raw MODZCTA geometry: coder
  measures the fetched JSON; commit it only if <1 MB, otherwise
  git-ignore it, record endpoint + row count + SHA-256 + fetch
  timestamp in `data_source.json`, and commit a coordinate-rounded
  (4 dp) simplified GeoJSON for the choropleth if that is <1 MB —
  if neither fits, the map falls back to centroid bubbles sized by
  population (planner freezes the decision rule, coder reports which
  branch happened; never silently drop the map).
- **Map deliverable**: MODZCTA choropleth (or centroid bubbles per
  above) coloured by nearest-firehouse distance **band** (§5), station
  points overlaid, fire/EMS layer toggle or two panels. Banded colour,
  not a continuous red "danger" scale; legend wording is
  "straight-line distance from area centroid to nearest listed
  firehouse (proxy — not response time)".
- Fallback if an endpoint is down at coder time: §7. Synthetic data
  only as labelled last resort per portfolio rule (`*_synthetic.json`,
  git-ignored, `synthetic: true`, seed 42). APIs were healthy and
  keyless at probe; do not switch city/dataset silently.

## 5. Metric definitions (exact; planner freezes these)

Per area (178 MODZCTAs), separately for fire (219) and EMS (35):

- `nearest_km`: haversine centroid → nearest station in layer;
  `nearest_station_uid/name` recorded for traceability.
- `second_nearest_km` and `stations_within_1km` / `within_2km`
  (redundancy proxies — a second nearby station is not backup
  capacity, label as proximity counts only).
- **Coverage proxy bands** (distance bands, not service standards —
  no FDNY/NFPA standard is verified in this brief, so do not cite
  one): ≤0.5 km, >0.5–1.0, >1.0–1.5, >1.5–2.0, >2.0 km. Report per
  band: area count, population, population share. (Planner may adjust
  cut points once, before seeing results is impossible — so freeze
  these and disclose they are project-chosen descriptive bands.)

Citywide / layer summaries:

- **Population-weighted mean and median `nearest_km`** (weights =
  `pop_est`, zero-pop area excluded, denominator stated) beside the
  unweighted area median — the gap between them is itself a finding
  about where people vs land area sit relative to stations.
- **Share of population in each band**, fire vs EMS side by side
  (EMS layer has ~1/6 the stations; longer EMS proxy distances are
  arithmetic, not a performance judgement — ambulances are not
  necessarily dispatched from, or waiting at, these stations, and
  that deployment model is not in the data).
- **Assigned population per station**: each area's `pop_est` assigned
  to its nearest station in the layer; distribution (median, IQR,
  max) of assigned population across stations, and summed by station
  borough. Label exactly: "residential population of areas whose
  centroid is nearest to this station" — **not** a catchment,
  service area, or workload (no call volume, no boundaries, areas
  assigned whole by centroid).
- **Stations per 100,000 residents** citywide only
  (219 / 8,443,636 and 35 / 8,443,636 at probe values; recompute at
  fetch): a density ratio with mismatched vintages, labelled as such.
  No borough version (no borough population denominator, §3).
- **Borough table**: station counts by borough and layer (exact),
  assigned population by station borough, population-weighted
  `nearest_km` for areas assigned to stations in that borough
  (assignment-based, not area-location-based — label it).

Explicitly **not** computed: response/travel times, road-network
distance, coverage "gaps" as unserved population (a >2 km band is
"longer straight-line proxy", never "uncovered"), per-area safety
scores/rankings, demand or risk adjustment (no incident data in
scope), station capacity/workload.

## 6. Caveats / quirks (required in README + dashboard + insights)

1. Straight-line ≠ travel: rivers, bridges, one-way systems, traffic
   and station turnout are all absent. Waterfront/island areas
   (Staten Island, Rockaways, City Island-type geographies) are where
   the proxy is weakest — say so near the map.
2. Centroid ≠ residents: geometric centroid of a 2010-ZCTA-based
   polygon; within-area population distribution unknown.
3. Station point ≠ service: `capacity` is 0 for every row; no
   staffing, apparatus, ambulance count, availability, or call
   volume. A firehouse listing companies in its name is not a
   capacity measure.
4. Boundary/edge effects: only NYC-listed stations; areas near the
   city line may in reality be nearer a station outside NYC (and
   mutual aid is not modelled). Nearest-station assignment crosses
   borough lines freely — that is correct for a proximity proxy and
   must not be "fixed" by restricting to same-borough stations.
5. Vintage stack: FacDB Jul 2026 / FDNY listing Apr 2022 (validation
   only) / population 2018 ACS 5-year / boundaries 2010 ZCTA.
   Neighbourhoods that grew after 2018 are under-weighted.
6. EMS definition is a documented judgement (§2): 35 FDNY ambulance
   stations primary; 25 NYCHHC + 6 legacy rows excluded and counted.
   Any EMS conclusion must survive the sensitivity footnote or be
   softened.
7. MARINE 1 and any coordinate-identical duplicates are kept and
   flagged, not deleted. Duplicate coordinates within a primary layer
   (coder checks) would make two stations equidistant — nearest-station
   tie-breaking must be deterministic (lowest `uid`) and disclosed.
8. `pop_est=0` area (1) and any centroid-outside-polygon areas are
   DQ-panel items with counts, not silent exclusions.
9. FacDB is a compiled planning database (DCP aggregates agency
   sources; metadata urges reading its analytical-limitations
   documentation — not opened in this pass). Treat station presence
   as "listed in FacDB as of Jul 2026", not ground truth; the exact
   219/219 FDNY cross-check supports the fire layer, no equivalent
   cross-check exists for the EMS layer.

## 7. Gaps / not verified / fallback

- FacDB analytical-limitations documentation and MODZCTA dictionary
  xlsx / user-guide docx attachments not opened; field meanings above
  are from metadata column descriptions + dataset descriptions,
  sufficient for planned metrics.
- Whether NYCHHC `EMERGENCY MEDICAL STATION` rows are active ambulance
  bases, and FDNY EMS deployment practice (station-based vs posted
  units): not verified, deliberately not asserted — hence the
  FDNY-only primary layer + sensitivity footnote.
- 2020 NTA type-code meanings, any FDNY/NFPA response-time standard,
  and incident/call-volume data: not verified, out of scope; do not
  cite from memory.
- Full MODZCTA geometry payload size (only a 1-row sample measured):
  coder size gate in §4 decides raw-geometry commit vs simplified
  GeoJSON vs centroid bubbles.
- **Fallbacks, in order:** (a) FacDB down → S3 `hc8x-tcnd` fire-only
  design (219, same borough counts; EMS layer dropped and the drop
  disclosed, not replaced with invented EMS points); (b) MODZCTA
  down → report blocker with evidence; degraded `swpk-hqdp` 2010 NTA
  population has no centroids and cannot support distances, so it is
  not a silent substitute; (c) labelled synthetic, last resort only.

## 8. Next role (planner) first step

Freeze in `plan.md`: the §2 station definition (219 + 35, excluded-31
disclosure), §4 queries/centroid/distance methods and geometry size
gate, §5 metrics and band cut points, §6 caveat wording placement
(dashboard headline, map legend, insights), exact file tree,
charts/dashboard layout, and the §8 success checklist (incl. count
assertions 285/178/219, centroid sanity gates, tie-breaking rule,
privacy field audit — no street addresses committed).
