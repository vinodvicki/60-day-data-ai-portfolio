# Day 48 — Emergency Service Coverage Analyzer

> **Read this first.** Every distance here is a straight-line
> (haversine) distance from a population area's geometric centroid to
> the nearest listed station point. It is not a travel distance, not
> a response time, and not a measure of service quality or safety.
> Areas with a longer proxy are not 'uncovered' or 'unsafe', and this
> project publishes no worst-served ranking. A station point says
> nothing about staffing, apparatus/ambulances available, call
> volume, or whether a unit is in quarters (the source's `capacity`
> field is 0 for every row). Stations as listed in FacDB (Jul 2026)
> are compared with 2018 ACS 5-year residential population on 2010
> boundaries; fetched 2026-12-25. Firehouses (219) and FDNY ambulance
> stations (35) are analysed as two separate layers and never pooled;
> longer EMS proxy distances are arithmetic given about one-sixth as
> many listed stations, not a measure of EMS performance.

![Dashboard](screenshots/dashboard.png)

## Data

Three NYC Open Data / Socrata sources, no key (NYC Local Law 11 of
2012; metadata licence null by portal design — attribute name, ID
and access date). Full provenance, the six frozen queries and field
allowlist: `data/README.md` and `data/data_source.json`
(`synthetic: false`).

- **Stations (primary):** Facilities Database, DCP FacDB
  (`ji82-xba5`, listed Jul 2026). Frozen definition: 219 `FIREHOUSE`
  + 35 `AMBULANCE STATION`, all FDNY-operated, as separate layers.
  Excluded and counted, never silently dropped: 25
  `EMERGENCY MEDICAL STATION` (all NYCHHC; role as ambulance bases
  undocumented) + 6 `EMERGENCY MEDICL STN` (sic; legacy/administrative
  label, four operators) = 31 of the 285-row superset, which is
  committed so the exclusion is auditable. No street-address fields
  are fetched or committed. MARINE 1 (no ZIP/NTA) is kept and flagged.
- **Population areas:** Modified Zip Code Tabulation Areas, DOHMH
  (`pri4-ifjk`): 178 MODZCTAs, `pop_est` total 8,443,636 (2018 ACS
  5-year, 2010 ZCTA boundaries, residential only). One area (99999)
  has `pop_est = 0`. Area centroids are geometric centroids computed
  from the full polygon (see `docs/methods_and_caveats.md`), rounded
  to 6 dp and committed; they are not population centroids.
- **Cross-check (validation only):** FDNY Firehouse Listing
  (`hc8x-tcnd`, Apr 2022) aggregates corroborate the fire layer
  exactly: 219 total, Bronx 34 / Brooklyn 66 / Manhattan 48 / Queens
  51 / Staten Island 20. S3 rows are never committed and coordinates
  are never mixed with FacDB. No equivalent cross-check exists for
  the EMS layer.
- **Geometry:** the full MODZCTA geometry cache gzipped to
  1,113,969 bytes (≥ 950,000-byte gate), so pre-authorised branch B
  was taken: the cache is not committed, its SHA-256 is recorded in
  `data/data_source.json`, and committed centroids + simplified
  display polygons (Douglas–Peucker, tolerance 0.0005°, 79,949 →
  5,879 vertices, 141,371 bytes) carry the analysis. `data/` totals
  280,544 bytes incl. `data/README.md` (275,470 bytes
excluding it); every file < 1 MB.

## Headline findings

Every share states its denominator (population denominator
8,443,636 residents; area denominator 178 MODZCTAs). Full Q1–Q6
answers: `outputs/insights_summary.md`.

- **Typical proxy (Q1):** population-weighted median nearest-station
  proxy is **0.56 km for fire (219 stations)** vs **1.73 km for EMS
  (35 stations)**; population-weighted means 0.66 km vs 2.18 km
  beside them. Unweighted area medians are 0.56 km (IQR 0.39–0.85)
  and 1.95 km (IQR 1.21–3.03): weighting barely moves fire
  (0.002 km) but shifts EMS 0.22 km shorter, i.e. populous areas sit
  somewhat nearer listed ambulance stations than the typical area.
  Citywide density ratios (vintage-mismatched, labelled as such):
  2.59 firehouses and 0.41 ambulance stations per 100k residents.
- **Bands (Q2):** 82.6% of population (6,978,229/8,443,636) is in an
  area whose centroid is ≤1.0 km from a listed firehouse, vs 19.2%
  (1,619,308/8,443,636) for EMS. The >2.0 km band holds 1.3% of
  population for fire (107,494 people, 4 areas) and 42.6% for EMS
  (3,600,289 people, 88 areas). Bands are project-chosen descriptive
  cut points; no FDNY/NFPA standard is implied.
- **Redundancy proximity (Q3):** population share with no listed
  station within 1 km of the centroid: fire 17.4%
  (1,465,407/8,443,636), EMS 80.8% (6,824,328/8,443,636); within
  2 km: fire 1.3%, EMS 42.6%. Population-weighted median
  second-nearest proxy: fire 1.10 km, EMS 3.06 km. Proximity counts
  only — a second nearby station is not backup capacity.
- **Assigned population (Q4):** whole-area centroid assignment
  (not a catchment/workload): median assigned population per station
  is 31,125 for fire (IQR 0–67,307, max 151,806; **72 of 219
  firehouses are assigned zero areas** because a neighbouring
  firehouse is nearer every nearby centroid) vs 176,211 for EMS
  (IQR 148,873–328,694, max 599,743; 0 of 35 assigned zero). By
  station borough, the single Staten Island EMS station is assigned
  all 12 Staten Island areas (474,101 residents, assignment-based
  weighted mean proxy 4.96 km); Queens has 51 firehouses but 6 EMS
  stations. No borough per-100k rate exists (no borough population
  denominator in the source).
- **Geography (Q5):** the longest fire proxies are island/waterfront
  centroids — 11697 (3.76 km, pop. 3,540), 10464 (2.42 km, pop.
  4,434), 11434 (2.12 km, pop. 65,989), 10309 (2.12 km, pop. 33,531)
  — exactly where the straight-line proxy is weakest. Longest EMS
  proxies: 10307 (12.94 km, pop. 15,232), 11692 (10.28 km, pop.
  20,991), 10309 (9.96 km, pop. 33,531). Longer proxy ≠ uncovered or
  unsafe; see the map.
- **Definition sensitivity (Q6, footnote):** including the 25
  excluded NYCHHC rows (deduplicated on rounded coordinates, 51
  stations) would move the EMS weighted median proxy from 1.73 km to
  1.49 km and the >2.0 km population share from 42.6% to 37.6% —
  the qualitative fire/EMS contrast survives, but every EMS figure
  is definition-sensitive and is reported with the 35-station
  definition attached. Six area centroids fall outside their own
  polygon (10024, 10464, 10467, 11370, 11693, 99999); no duplicate
  coordinates exist within either primary layer (9 duplicate groups
  across the superset, all involving excluded rows).

## Charts

![Coverage-gaps map](outputs/charts/01_coverage_gaps_map.png)

![Distance bands](outputs/charts/02_distance_bands_population.png)

![Nearest-distance distribution](outputs/charts/03_nearest_distance_distribution.png)

![Assigned population per station](outputs/charts/04_assigned_population_per_station.png)

![Redundancy proximity counts](outputs/charts/05_redundancy_proximity_counts.png)

## Methods in brief

Haversine distance (R = 6,371 km) from each area's rounded geometric
centroid (area-weighted shoelace centroid, equirectangular projection
at fixed reference latitude 40.70°, holes subtracted) to every
station in the layer; stations ordered by (distance, uid). Bands
≤0.5 / >0.5–1.0 / >1.0–1.5 / >1.5–2.0 / >2.0 km, cut points
inclusive. Population-weighted median is the lower weighted median
(no interpolation); quartiles are numpy linear. No GIS dependency:
centroid, haversine and Douglas–Peucker simplification are stdlib +
numpy. Full formulas and caveats: `docs/methods_and_caveats.md`.
Exact full-population design — no sampling anywhere.

## How to run

```bash
python3.12 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python src/data_pipeline.py            # live fetch (6 requests)
.venv/bin/python src/data_pipeline.py --offline  # rebuild from cache, byte-identical
.venv/bin/python src/make_charts.py
.venv/bin/python -m streamlit run src/app.py
.venv/bin/python -m pytest --cov=src --cov-fail-under=30
```

Dev tools (black/ruff/mypy) are pinned in the portfolio-root
`requirements-dev.txt`. scikit-learn/scipy are pinned for consistency
with sibling days and unused (no ML in this project).

## Limitations

- Straight-line ≠ travel: rivers, bridges, one-way systems, traffic
  and station turnout are absent. Waterfront and island areas
  (Staten Island, the Rockaways, City Island-type geographies) are
  where the proxy is weakest.
- Centroid ≠ residents: geometric centre of a 2010-ZCTA-based
  polygon, not where residents live; within-area distribution is
  unknown; 6 centroids fall outside their own polygon.
- Station ≠ service: no staffing, apparatus/ambulance availability,
  call volume or in-quarters information; ambulances are not
  necessarily dispatched from or waiting at listed ambulance
  stations, and that deployment model is not in the data.
- Vintages: stations Jul 2026 vs 2018 ACS population on 2010
  boundaries; neighbourhoods that grew after 2018 are under-weighted;
  daytime/commuter/tourist population is absent.
- Edges: only NYC-listed stations; areas near the city line may be
  nearer a station outside NYC; mutual aid is not modelled.
- Drift: FacDB updates every six months; a re-fetch will not
  byte-match the committed cache. `--offline` reproduces every
  processed figure from the cache (geometry branch B: simplified
  GeoJSON is retained as committed; centroids are a fetch-time
  derivation reproducible from the recorded endpoint/query).

## License

MIT — see `LICENSE`. Data: NYC Open Data under Local Law 11 of 2012;
attribute DCP FacDB (ji82-xba5), DOHMH MODZCTA (pri4-ifjk) and FDNY
Firehouse Listing (hc8x-tcnd) as above.
