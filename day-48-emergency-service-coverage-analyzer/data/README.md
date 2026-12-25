# Data — Day 48 Emergency Service Coverage Analyzer

> Every distance derived from this data is a straight-line centroid
> proxy — not a travel distance, not a response time, and not a
> measure of service quality or safety. No worst-served ranking is
> supported by this data.

## Sources (NYC Open Data / Socrata, no key)

| # | Dataset | ID | Role | Vintage |
|---|---|---|---|---|
| S1 | Facilities Database (DCP FacDB) | `ji82-xba5` | Primary stations | listed Jul 2026 |
| S2 | Modified Zip Code Tabulation Areas (DOHMH) | `pri4-ifjk` | 178 population areas + geometry | 2018 ACS 5-year, 2010 ZCTA boundaries |
| S3 | FDNY Firehouse Listing | `hc8x-tcnd` | Cross-check aggregates only | Apr 2022 |

Endpoints: `https://data.cityofnewyork.us/resource/<id>.json`.
Licence: NYC Local Law 11 of 2012 (metadata licence null by portal
design); attribute name + ID + access date (fetched
2026-12-25T14:03:48Z; exact timestamp and the six queries verbatim in
`data_source.json`). Optional `X-App-Token` comes from env
`SOCRATA_APP_TOKEN` only, never hard-coded.

## The six frozen queries

1. S1 `count(*)` where `factype in('FIREHOUSE','AMBULANCE STATION',
   'EMERGENCY MEDICAL STATION','EMERGENCY MEDICL STN')`.
2. S1 rows, same `$where`,
   `$select=uid,facname,factype,facsubgrp,boro,zipcode,latitude,
   longitude,nta2020,opabbrev,opname`, `$order=uid ASC`.
3. S2 `count(*)`.
4. S2 rows, `$select=modzcta,label,zcta,pop_est,the_geom`,
   `$order=modzcta ASC`.
5. S3 `$select=borough,count(*) as n`, `$group=borough`,
   `$order=borough ASC`.
6. S3 `count(*)`.

Every query sets `$limit=50000`. Assertions: fetched rows equal the
preceding `count(*)`; `uid`/`modzcta` distinct and non-null; lat/lon
inside the NYC sanity bbox (S3 ranges widened by 0.01° per side —
the exact S3 latitude maximum 40.893028 excludes a real FacDB
station at 40.893045, a ~1.9 m geocoding-vintage difference; see
`docs/methods_and_caveats.md`); `pop_est` integral and ≥ 0. Probe
counts (285/219/35/178, pop. 8,443,636) matched actuals exactly at
fetch. S3 matched the FacDB fire layer exactly (219; Bronx 34,
Brooklyn 66, Manhattan 48, Queens 51, Staten Island 20).

## Field allowlist / exclusions

Fetched and committed station fields: `uid, facname, factype,
facsubgrp, boro, zipcode, latitude, longitude, nta2020, opabbrev,
opname` (station name, ZIP and NTA of a public facility). **Never
fetched or committed:** `address`, `addressnum`, `streetname`,
`capacity`, and S3 rows (aggregates only). `uid`/`modzcta`/`zipcode`
are kept as text. Station definition: 219 FIREHOUSE + 35 AMBULANCE
STATION (all FDNY) analysed as separate layers; 25 EMERGENCY MEDICAL
STATION (NYCHHC) + 6 EMERGENCY MEDICL STN (legacy label) excluded
and counted in `processed/data_quality.csv`. MARINE 1 has no ZIP/NTA
and is kept and flagged.

## Files and sizes

Raw (committed cache, provenance record):

- `raw/stations_superset.csv` — 285 rows, 43,831 bytes.
- `raw/modzcta_areas.csv` — 178 rows incl. committed rounded
  centroids, 9,488 bytes.
- `raw/fdny_validation.csv` — 5 borough aggregates, 71 bytes.
- Full MODZCTA geometry: **branch B**. The compact JSON was
  3,135,522 bytes, gzipped (mtime=0) 1,113,969 bytes — at/above the
  950,000-byte gate, so `raw/modzcta_geometry.json.gz` is not
  committed. Its SHA-256
  (`f09bf988cc5eae059b94d77a812dd87121146bf35d4899ea1ebeb3bba64680e7`)
  and sizes are recorded in `data_source.json`. Centroids are a
  fetch-time derivation reproducible from the recorded endpoint/query
  but not from the committed cache.

Processed (rebuilt byte-identically by `--offline`; the simplified
GeoJSON is retained as committed under branch B):

- `processed/area_coverage.csv` (178 rows, 40,450 bytes),
  `station_assigned_population.csv` (254 rows, 30,043),
  `band_summary.csv` (505), `layer_summary.csv` (703),
  `borough_summary.csv` (686), `redundancy_summary.csv` (618),
  `sensitivity_summary.csv` (367), `data_quality.csv` (2,378),
  `modzcta_simplified.geojson` (141,371; Douglas–Peucker tolerance
  0.0005°, display only, never used for metrics).

`data/` total 280,544 bytes incl. this README (275,470 bytes
excluding it); every file < 1 MB, total < 5 MB.
`.gitignore` excludes no part of `data/`.

## Derivation

Centroid: area-weighted shoelace centroid in an equirectangular
projection at fixed reference latitude 40.70° (outer rings +|area|,
holes −|area|), rounded to 6 dp; the rounded centroid is the
canonical metric input live and offline. Six centroids fall outside
their own polygon (flagged, never moved). Distances: haversine,
R = 6,371 km. Full formulas: `docs/methods_and_caveats.md`.

## Regeneration

```bash
.venv/bin/python src/data_pipeline.py            # live, 6 requests
.venv/bin/python src/data_pipeline.py --offline  # cache rebuild, no network
```

FacDB updates every six months; a re-fetch will not byte-match the
committed cache. `--offline` reproduces every processed CSV
byte-identically and never touches `data_source.json` or raw files.
`synthetic: false` — no synthetic data anywhere in this project.
