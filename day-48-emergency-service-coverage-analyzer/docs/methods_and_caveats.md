# Methods and caveats — Day 48 Emergency Service Coverage Analyzer

> Every distance here is a straight-line (haversine) distance from a
> population area's geometric centroid to the nearest listed station
> point. It is not a travel distance, not a response time, and not a
> measure of service quality or safety. Areas with a longer proxy are
> not 'uncovered' or 'unsafe', and this project publishes no
> worst-served ranking.

## Design

Exact full-population descriptive analysis — no sampling. Two
station layers (219 firehouses, 35 FDNY ambulance stations as listed
in FacDB, Jul 2026) against 178 MODZCTA population areas (2018 ACS
5-year `pop_est` on 2010 ZCTA boundaries, total 8,443,636). Layers
are never pooled. No ML model, no response-time estimate, no safety
ranking. Sources, queries and allowlist: `data/README.md`.

## Station definition rationale

Primary set: `factype='FIREHOUSE'` (219, all FDNY) and
`factype='AMBULANCE STATION'` (35, all FDNY). Excluded and counted:
`EMERGENCY MEDICAL STATION` (25, all NYCHHC — hospital-corporation
facilities whose role as ambulance bases is undocumented, some
duplicating an FDNY row at identical coordinates) and
`EMERGENCY MEDICL STN` (sic, 6, four operators incl. FDNY HQ —
legacy/administrative label). The 285-row superset is committed so
the exclusion is auditable and the sensitivity analysis is
computable offline. `uid` is the station key; `facname` is not.
Coordinates come from FacDB only, never mixed with the FDNY listing
(≈9 m geocoding-vintage differences). MARINE 1 (no ZIP/NTA,
waterfront) is kept and flagged. The FDNY listing cross-check
(219/219, every borough count) supports the fire layer; no
equivalent cross-check exists for EMS. A station point says nothing
about staffing, apparatus or ambulances available, call volume, or
whether a unit is in quarters — the source's `capacity` field is 0
for every one of the 285 superset rows (quoted from the research
brief; `capacity` itself is not fetched). Ambulances are not
necessarily dispatched from, or waiting at, the listed ambulance
stations; that deployment model is not in the data.

## Formulas (exact)

**Centroid.** Local equirectangular projection, fixed reference
latitude φ0 = 40.70° for every area: x = λ·cos φ0, y = φ (degrees).
Per ring, shoelace signed area A and ring centroid (Cx, Cy) by the
standard polygon-centroid formula. Ring weight w = +|A| for an outer
ring, −|A| for holes (orientation-independent). Area centroid =
Σ w·C / Σ w over all rings of all parts, converted back λ = x/cos φ0.
Degenerate |Σ w| < 1e-12 falls back to the mean of outer-ring
vertices, flagged (0 areas at fetch). The centroid is rounded to
6 dp (≈0.1 m) and the rounded value is the canonical input to every
distance, live and offline alike. It is a geometric centroid, never
a population centroid. `centroid_outside_polygon` is ray-casting
point-in-polygon (inside some part's outer ring, outside all its
holes): 6 areas (10024, 10464, 10467, 11370, 11693, 99999), flagged,
never "fixed" by moving the point.

**Distance.** Haversine, R = 6,371 km:
d = 2R·asin(√(sin²(Δφ/2) + cos φ1·cos φ2·sin²(Δλ/2))), asin argument
clamped to [0, 1]. From the rounded centroid to every station in the
layer (178 × 254 pairs, brute force). Stations sorted by
(distance, uid) — lowest uid (lexicographic; uid is text) wins exact
ties, including coordinate-identical stations (0 exact ties at
fetch). Per area/layer: `nearest_km`, `nearest_station_uid/name`,
`second_nearest_km` (next distinct station), `stations_within_1km`
/ `stations_within_2km` (d ≤ 1.0 / d ≤ 2.0, inclusive), and `band`:
≤0.5 / >0.5–1.0 / >1.0–1.5 / >1.5–2.0 / >2.0 km on `nearest_km`,
cut points inclusive downward. Bands are project-chosen descriptive
cut points; no FDNY/NFPA response standard is verified or implied,
and band labels never say "covered/uncovered".

**Summaries.** Population-weighted mean Σ p_i·d_i / Σ p_i over
p_i > 0 (`math.fsum`, MODZCTA order; denominator stated).
Population-weighted median: `nearest_km` of the first area, sorted
by (nearest_km, modzcta), whose cumulative population reaches
≥ 0.5·Σ p_i (lower weighted median, no interpolation). Unweighted
area median/Q1/Q3 over all 178 areas (numpy percentile, linear).
`stations_per_100k` = n_L / P × 100,000, citywide only, a
vintage-mismatched density ratio. Band/redundancy shares state
denominators (178 areas; P = 8,443,636 residents) and partition the
areas/population per layer. Assigned population: each area's whole
`pop_est` to its nearest station in the layer; stations assigned
zero areas are kept and included in the distribution (72 of 219
firehouses, 0 of 35 EMS at fetch); sums to P per layer. It is "the
residential population of areas whose centroid is nearest to this
station" — not a catchment, service area or workload; assignment
crosses borough lines. Borough summary is by station borough in
fixed order (Bronx, Brooklyn, Manhattan, Queens, Staten Island),
assignment-based; no borough population denominator exists (MODZCTA
has no borough field), so no borough per-100k and no area-level
borough assignment is invented.

**Sensitivity (footnote only).** EMS primary (35) vs primary ∪ 25
NYCHHC rows deduplicated on (round(lat,6), round(lon,6)) keeping
lowest uid (51 stations): weighted mean/median proxy and band
population shares. Never a headline, chart or KPI.

**Simplification (display only).** Douglas–Peucker (iterative) per
ring in projected coordinates (λ·cos 40.70°, φ), tolerance ladder
[0.0005, 0.001, 0.002, 0.004]°; first tolerance whose rounded-5-dp
GeoJSON is < 950,000 bytes wins (0.0005° at fetch: 141,371 bytes,
79,949 → 5,879 vertices). Ring closure preserved; <4-point outer
rings fall back to original vertices; <4-point holes dropped. No
topology repair — small neighbour overlaps/gaps are acceptable at
display scale and captioned. Simplified polygons draw the maps only;
never centroids, distances or areas.

**Determinism.** Frozen sort orders, mergesort, 6-dp floats in
processed CSVs, gzip mtime=0, JSON sort_keys, single-threaded, no
hash-seed dependence, coordinates quantised to 6 dp before metrics.
`--offline` rebuilds processed CSVs byte-identically from the raw
cache with no network and never touches `data_source.json`. Geometry
branch B was taken (full-geometry gz 1,113,969 bytes ≥ 950,000
gate): the simplified GeoJSON is retained as committed offline, and
centroids are a fetch-time derivation reproducible from the recorded
endpoint/query (SHA-256 of the uncommitted cache in
`data/data_source.json`).

**Sanity bbox deviation.** The plan's bbox was the FDNY-listing
coordinate range (lat 40.512739–40.893028, lon −74.238950–−73.716081).
Applied exactly to FacDB it rejects a real listed station at
lat 40.893045 — 1.9 m beyond the listing maximum, consistent with
the brief's ≈9 m geocoding-vintage difference between sources. The
implemented sanity bbox widens each side by 0.01° (~1 km); it still
catches gross errors (swapped lat/lon, null island) and coordinates
are reported, never clipped. This is the one deliberate deviation
from the plan's literal assertion, recorded here and in the coder
checkpoint.

## Caveats (verbatim where quoted)

- **Proxy:** "Every distance here is a straight-line (haversine)
  distance from a population area's geometric centroid to the nearest
  listed station point. It is not a travel distance, not a response
  time, and not a measure of service quality or safety. Areas with a
  longer proxy are not 'uncovered' or 'unsafe', and this project
  publishes no worst-served ranking."
- **Straight-line ≠ travel:** "Rivers, bridges, one-way systems,
  traffic and station turnout are absent. Waterfront and island
  areas (Staten Island, the Rockaways, City Island-type geographies)
  are where the proxy is weakest."
- **Centroid ≠ residents:** "The centroid is the geometric centre of
  a 2010-ZCTA-based polygon, not where residents live; within-area
  population distribution is unknown, and some centroids fall outside
  their own polygon (counted in the data-quality panel)."
- **Station ≠ service:** "A station point says nothing about
  staffing, apparatus or ambulances available, call volume, or
  whether a unit is in quarters — the source's `capacity` field is 0
  for every row. Ambulances are not necessarily dispatched from, or
  waiting at, the listed ambulance stations; that deployment model
  is not in the data."
- **Bands:** "Distance bands (≤0.5 / >0.5–1.0 / >1.0–1.5 / >1.5–2.0 /
  >2.0 km) are project-chosen descriptive cut points. No FDNY/NFPA
  response standard is verified or implied."
- **Assigned population:** "Assigned population is the residential
  population of areas whose centroid is nearest to this station —
  not a catchment, service area or workload. Areas are assigned
  whole by centroid and assignment crosses borough lines."
- **Vintages:** "Stations as listed in FacDB (Jul 2026) are compared
  with 2018 ACS 5-year residential population on 2010 boundaries.
  Neighbourhoods that grew after 2018 are under-weighted; daytime,
  commuter and tourist population are absent."
- **Definition:** "The EMS layer is the 35 FDNY-operated ambulance
  stations. 25 NYCHHC emergency-medical-station rows and 6 legacy
  rows are excluded for documented reasons and counted; the
  sensitivity table shows the EMS figures if the NYCHHC rows are
  included (deduplicated)."
- **Edges:** "Only NYC-listed stations are included; areas near the
  city line may in reality be nearer a station outside NYC, and
  mutual aid is not modelled. FacDB is a compiled planning database —
  read station presence as 'listed in FacDB as of Jul 2026'; the
  exact 219/219 FDNY cross-check supports the fire layer, and no
  equivalent cross-check exists for the EMS layer."
- **Drift/provenance:** "FacDB updates every six months; a re-fetch
  will not byte-match the committed cache. Provenance is the fetch
  timestamp, queries and row counts in `data/data_source.json`;
  `--offline` reproduces every processed figure from the cache."

Explicitly not computed: response/travel times, road-network
distance, "uncovered population", per-area safety scores or
worst-served rankings, demand/risk adjustment, station
capacity/workload/staffing, borough population rates, pooled
fire+EMS counts, daytime population.
