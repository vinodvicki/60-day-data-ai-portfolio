# Day 48 — Emergency Service Coverage Analyzer: Build Plan

Role 2 (Planner), 2026-12-25. Source of truth for the coder: this plan
plus `research_brief.md` (frozen design; endpoints/params copied, never
re-searched). Where plan and brief differ, this plan wins and the
difference is listed in §9. Build **only** the files in §5 — no clutter.
Structure mirrors Day 47 (exact file tree shape, 5 charts, coverage
floor 30, `docs/methods_and_caveats.md`, checkpoint naming).

Roadmap scope: map station/clinic locations against population or
travel-access proxies, noting proxies are not real response times.
Deliverable: **geographic coverage gaps map** (chart 01 + dashboard
map), supported by band/population, redundancy and assigned-population
summaries. Phase 4 Government & Public Services; skills: public data
APIs, GIS (centroid/haversine/polygon simplification in stdlib+numpy,
§3 — no GIS dependency), dashboards, KPI analysis. No ML model, no
response-time estimate, no safety ranking of any kind. Exact
full-population design — no sampling anywhere.

**Headline caveat (dashboard banner, README top, insights top, map
legend/caption — never buried):** every distance in this project is a
**straight-line (haversine) distance from a population area's
geometric centroid to the nearest listed station point**. It is not a
travel distance, not a response time, and not a measure of service
quality or safety. A station point says nothing about staffing,
apparatus/ambulances available, call volume, or whether a unit is in
quarters (`capacity` is `0` for all 285 superset rows in the source).
This project must never publish an "unsafe / worst-served /
uncovered neighbourhood" ranking; areas are described only as having
a longer or shorter centroid-to-station straight-line proxy, with the
§10 caveats attached wherever areas are listed. The roadmap phrase
"coverage gaps map" is retained as the deliverable name only; on-chart
wording is "longer straight-line proxy", never "gap = unserved".

## 1. Problem, audience, research questions

Audience: a city-operations / civic-data reader (FDNY-adjacent
analyst, planner, resident) asking how listed firehouse and FDNY
ambulance-station points sit relative to where the residential
population lives, how that differs between the two layers, and where
the straight-line proxy is longest — with the proxy's limits made
impossible to miss. It is a descriptive proximity analysis, not an
operational deployment tool.

Population frame (frozen): **178 MODZCTAs** (`pri4-ifjk`), `pop_est`
total 8,443,636 at probe (2018 ACS 5-year aggregated, 2010 ZCTA-based
boundaries). Station frame (frozen, §2): **219 FIREHOUSE + 35 FDNY
AMBULANCE STATION** from FacDB `ji82-xba5` (listed Jul 2026), analysed
as two separate layers, never pooled. Every figure is labelled
"stations as listed in FacDB (Jul 2026) vs 2018 ACS residential
population on 2010 boundaries; straight-line centroid proxy — not
response time". Fetch timestamp from `data/data_source.json` is shown
beside the vintage labels; a re-fetch may legitimately differ (§3).

- **Q1 (typical proxy distance):** What are the population-weighted
  mean/median and unweighted area median of `nearest_km`, fire vs EMS
  side by side, and how large is the weighted-vs-unweighted gap?
- **Q2 (bands):** How many areas and how much population fall in each
  descriptive distance band (≤0.5 / >0.5–1.0 / >1.0–1.5 / >1.5–2.0 /
  >2.0 km), per layer? (The map colours areas by these bands.)
- **Q3 (redundancy proximity):** How far is the second-nearest
  station, and what population share has 0 / 1 / 2 / 3+ stations
  within 1 km and within 2 km, per layer? (Proximity counts only —
  not backup capacity.)
- **Q4 (assigned population):** If each area's whole `pop_est` is
  assigned to its nearest station, what is the distribution of
  assigned population across stations (incl. stations assigned zero
  areas), and how do station counts / assigned population split by
  station borough? (Not a catchment, service area or workload.)
- **Q5 (geography):** Where is the centroid-to-station proxy longest
  on the map, and which areas have the longest proxy (listed with
  population and caveats, default-sorted by MODZCTA — never labelled
  worst/unsafe/uncovered)?
- **Q6 (definition & quality):** How sensitive is the EMS layer to
  including the 25 excluded NYCHHC rows (deduplicated), does the
  independent FDNY listing corroborate the 219 firehouses, and what
  data-quality flags apply (excluded 31, MARINE 1, `pop_est=0` area,
  centroid-outside-polygon areas, duplicate coordinates)?

Comparison rule: fire and EMS are always shown side by side with
station counts (219 vs 35 at probe) beside every distance figure;
longer EMS proxy distances are arithmetic given ~1/6 the stations and
are never framed as EMS underperformance (deployment model is not in
the data). Boroughs are compared on station counts and
assignment-based population together, in fixed borough order (Bronx,
Brooklyn, Manhattan, Queens, Staten Island) — never sorted or
labelled best/worst-served. No borough population denominator exists
(no borough field on MODZCTA), so there is no borough
stations-per-100k and no area-level borough assignment (§9).

## 2. Data design (frozen from brief §2–§4)

Three NYC Open Data / Socrata sources, no key (anonymous; optional
`X-App-Token` from env `SOCRATA_APP_TOKEN` only, never hard-coded):

| # | Dataset | ID | Role |
|---|---|---|---|
| S1 | Facilities Database (DCP FacDB) | `ji82-xba5` | Primary stations (fire + EMS layers + excluded rows counted) |
| S2 | Modified Zip Code Tabulation Areas (DOHMH) | `pri4-ifjk` | 178 population areas + polygon geometry |
| S3 | FDNY Firehouse Listing | `hc8x-tcnd` | Cross-check aggregates only; rows never committed |

Endpoints: `https://data.cityofnewyork.us/resource/<id>.json`
(metadata licence null by portal design — NYC Local Law 11 of 2012;
attribute name + ID + access date, describe filtering/derivation in
`data/README.md`).

**Station definition (frozen):** primary set = `factype='FIREHOUSE'`
(219 at probe, all FDNY) + `factype='AMBULANCE STATION'` (35, all
FDNY) = 254, two separate layers (`fire`, `ems`). Excluded and
counted in the data-quality panel, never silently dropped:
`EMERGENCY MEDICAL STATION` (25, all NYCHHC — hospital-corporation
facilities, role as ambulance bases undocumented, some duplicating an
FDNY row at identical coordinates) and `EMERGENCY MEDICL STN` (sic,
6, four operators incl. FDNY HQ — legacy/administrative label). The
285-row superset is fetched and committed so the exclusion is
auditable and the §4 sensitivity is computable offline. `uid` is the
station key (distinct 285/285 at probe; `facname` is not a key).
MARINE 1 (no ZIP/NTA, waterfront) is kept and flagged. Coordinates
come from S1 only — never mixed with S3 (≈9 m geocoding-vintage
differences). No street-address fields are fetched or committed
(`address`/`addressnum`/`streetname` excluded; station name, ZIP and
NTA of a public facility are committed). S3 company-name parsing
(Engine/Ladder counts) is **not** done: S3 rows are not fetched, and
a name parse is not capacity (§9).

**Population areas (frozen):** all 178 MODZCTAs with `modzcta`,
`label`, `zcta`, `pop_est`, `the_geom`. The one `pop_est=0` area
stays in map/table/band area counts, is excluded from
population-weighted denominators (it contributes 0 weight anyway) and
is counted in DQ. `pop_est` is residential only — no
daytime/commuter/tourist population, no call-volume weighting.
Vintage stack disclosed wherever numbers appear: stations Jul 2026 /
FDNY listing Apr 2022 (validation only) / population 2018 ACS 5-year
(centred ~2016) / boundaries 2010 ZCTA.

**Geometry (frozen, no heavy GIS dependency):** stdlib `math`/`json`
+ numpy/pandas/matplotlib/plotly only — no geopandas, shapely, fiona
or folium (178 × 254 distance pairs and 178 multipolygons need none;
small pinned dependencies rule). Three geometry products, three
distinct uses, never conflated:

1. **Geometric centroid** per MODZCTA, computed at live fetch from the
   full `the_geom` multipolygon (§4 formula), rounded to 6 dp and
   committed in `data/raw/modzcta_areas.csv`. The rounded centroid is
   the canonical input to every distance, live and offline alike.
   Labelled "geometric centroid", never population centroid.
2. **Full geometry cache** `data/raw/modzcta_geometry.json.gz`
   (branch A, expected): `[{"modzcta": …, "the_geom": …}, …]` sorted
   by `modzcta`, compact JSON, gzip `mtime=0`. Committed only if
   < 950,000 bytes. Offline, if present, centroids are recomputed and
   asserted equal to the committed rounded values (provenance check);
   metrics still use the committed rounded centroids.
3. **Simplified display polygons**
   `data/processed/modzcta_simplified.geojson` (always produced):
   Douglas–Peucker per ring (§4), coordinates rounded to 5 dp,
   FeatureCollection sorted by `modzcta`, `properties` = `modzcta`
   only. Used **only** to draw the chart-01 choropleth and the
   dashboard map; never for centroids, distances or areas. Captioned
   "boundaries simplified for display".

Branch B (pre-authorised, only if the gz cache ≥ 950,000 bytes): do
not commit the full geometry; record its byte size + SHA-256 + row
count in `data/data_source.json`, keep the committed centroids +
simplified GeoJSON, and state in `data/README.md` that centroids are
a fetch-time derivation reproducible from the recorded endpoint/query
but not from the committed cache. The map is never dropped and
centroid bubbles are never substituted (§9). Coder reports which
branch happened in the stage-3 checkpoint.

## 3. Pipeline spec (`src/data_pipeline.py`)

CLI: default = live fetch + build processed; `--offline` = rebuild
processed from committed raw cache, **no network**, byte-identical
processed output (CSVs + simplified GeoJSON), does not touch
`data_source.json` (Day 45–47 precedent). Determinism pins: stable
sorts (`kind="mergesort"`) with the §5 sort key per file, floats at
fixed 6 dp in processed CSVs, gzip `mtime=0`, JSON `sort_keys=True`,
compact separators for GeoJSON / indent 2 for `data_source.json`,
CSV `lineterminator="\n"`, single-threaded code only, no
dict/set-iteration or `PYTHONHASHSEED` dependence (every set is
sorted before it can affect output), weighted sums via `math.fsum`
over MODZCTA-sorted rows. Station lat/lon and centroids are
quantised to 6 dp in memory before any metric uses them, so live and
offline arithmetic is identical. Charts are regenerated from
processed data; PNG byte-identity is not required (matplotlib
metadata), processed-data byte-identity is.

Live fetch = **6 requests** (<10 budget; retries on 429/5xx, max 3,
backoff 1/2/4 s, timeout 30 s, `User-Agent` set; do not add query
shapes). Every query sets `$limit=50000` explicitly. Null fields are
omitted from Socrata JSON rows — records are built against a fixed
schema list per source.

| # | Query | Raw output |
|---|---|---|
| 1 | S1 `count(*)` where `factype in('FIREHOUSE','AMBULANCE STATION','EMERGENCY MEDICAL STATION','EMERGENCY MEDICL STN')` | assertion + `data_source.json` |
| 2 | S1 rows, same `$where`, `$select=uid,facname,factype,facsubgrp,boro,zipcode,latitude,longitude,nta2020,opabbrev,opname`, `$order=uid ASC` | `data/raw/stations_superset.csv` |
| 3 | S2 `count(*)` | assertion + `data_source.json` |
| 4 | S2 rows, `$select=modzcta,label,zcta,pop_est,the_geom`, `$order=modzcta ASC` | `data/raw/modzcta_areas.csv` (+ centroid columns) and geometry cache |
| 5 | S3 `$select=borough,count(*) as n`, `$group=borough`, `$order=borough ASC` | `data/raw/fdny_validation.csv` |
| 6 | S3 `count(*)` | assertion + `data_source.json` |

Assertions (fail loudly, write nothing partial): fetched rows ==
preceding `count(*)` for S1 and S2; `uid` distinct and non-null;
lat/lon present and inside the NYC sanity bbox (lat
40.512739–40.893028, lon −74.238950–−73.716081, from brief S3 ranges —
a station/centroid outside it fails the build and is reported, never
clipped); `modzcta` distinct, `pop_est` integral and ≥ 0; fire and
EMS layer counts each > 0 and area count ≥ 100 (sanity floors).
Probe counts (285 / 219 / 35 / 178 / pop total 8,443,636) are
**expected values reported against actuals** in DQ + checkpoint, not
hard-coded assertions — FacDB updates every 6 months and a legitimate
update must not break the build (§9). S3 is validation only: borough
group sum must equal query 6 (else S3 recorded unavailable), but an
S3-vs-FacDB firehouse count/borough mismatch, or S3 HTTP failure after
retries, does **not** fail the pipeline — it is recorded in
`data_quality.csv` + `data_source.json` and disclosed in
insights/methods; the fire layer remains FacDB either way. S3 borough
names are upper-cased for comparison with FacDB `boro`. Size budget:
every committed data file < 1 MB, `data/` total < 5 MB (expected:
stations ≈60 KB, areas ≈20 KB, processed ≈120 KB, simplified GeoJSON
target < 950 KB via §4 tolerance ladder, geometry gz branch A
< 950 KB). `.gitignore` must not exclude any part of `data/` (Day 1
lesson d; mirrors Day 47 exactly). Fallbacks in order (brief §7): S1
down → stop and report; a fire-only S3 design is a plan change for
the orchestrator, not a silent coder switch. S2 down → blocker with
evidence, no substitute population source. Synthetic only as labelled
last resort (`*_synthetic.json`, git-ignored, `synthetic: true`,
seed 42; pattern added to `.gitignore` only if it triggers).

`data/data_source.json` fields: `datasets` (name/id/endpoint/
attribution per S1–S3), `fetched_at_utc`, `queries` (6 parameter sets
verbatim), `counts` (superset/fire/ems/excluded-by-factype/areas/
pop_total + probe-expected values), `fdny_validation` (total, borough
counts, match flag or error), `geometry` (branch A/B, raw JSON bytes,
gz bytes or SHA-256, simplification tolerance used, simplified bytes,
vertex counts before/after), `centroid_method` (formula + reference
latitude + rounding), `fields_fetched`, `fields_committed`,
`fields_excluded` (address fields, S3 rows), `synthetic: false`,
`licence_note`, `known_drift_note` (FacDB updates 6-monthly; re-fetch
will not byte-match; `--offline` reproduces every processed figure
from the cache). Offline mode reads it, never rewrites it.

Environment (Day 47 precedent): **per-day `.venv`**, created by the
coder — hardlink-copy the Day 47 venv (`cp -al`) or
`python3.12 -m venv .venv` + install pins — then verify imports and
exact versions before building. Pins verbatim Day 47, in both
`requirements.txt` and `src/requirements.txt` (header updated to Day
48 / fetch date): `pandas==3.1.1 numpy==2.5.5 matplotlib==3.11.2
plotly==7.1.0 streamlit==1.67.0 requests==2.34.2 pytest==9.2.0
pytest-cov==7.1.0 jupyter==1.1.1 nbformat==5.11.1
scikit-learn==1.9.1 scipy==1.18.1` (scikit-learn/scipy unused — no
ML — kept for pin consistency, noted in README; `requests` is the
Socrata fetch; plotly is the dashboard, matplotlib the PNG charts).
Dev tools in the venv: ruff 0.17.4, black 26.10.1, mypy 2.4.1 (root
`requirements-dev.txt`). `pyproject.toml` mirrors Day 47 verbatim
except header comment (ruff/black line-length 88, pytest testpaths,
coverage source `src`, mypy strict-by-default
`disallow_untyped_defs`; mypy run from inside the day folder as
`python -m mypy src tests`). Tester works in the coder's venv and
provisions nothing — missing venv = "blocked: no venv" (AGENTS.md).

## 4. Metric definitions (exact formulas)

Notation: areas `i = 1..178` with `pop_est p_i`, centroid
`(φ_i, λ_i)`; layer `L ∈ {fire, ems}` with station set `S_L`
(219 / 35 at probe). All distances in km, stored 6 dp, displayed
2 dp; shares stored 6 dp, displayed 1 dp %; population integers with
thousands separators. Every published share states its denominator in
the same table/chart/sentence. No mean is published without its
median beside it.

**Centroid.** Local equirectangular projection with fixed reference
latitude `φ0 = 40.70°` for every area: `x = λ·cos φ0`, `y = φ`
(degrees). Per ring, shoelace signed area `A` and ring centroid
`(Cx, Cy)` by the standard polygon-centroid formula. Ring weight
`w = +|A|` for an outer ring (first ring of each polygon in the
GeoJSON multipolygon), `w = −|A|` for each hole ring — orientation
independent. Area centroid = `Σ w·C / Σ w` over all rings of all
parts, converted back `λ = x / cos φ0`. Degenerate case
`|Σ w| < 1e-12` (zero-area geometry): centroid = mean of outer-ring
vertices, flagged in DQ (not expected). Rounded to 6 dp (≈0.1 m)
before use. `centroid_outside_polygon` by ray-casting point-in-polygon
in (λ, φ) space: inside some part's outer ring and outside all its
holes; count + MODZCTA list in DQ (concave/multipart areas can
legitimately have outside centroids — flagged, never "fixed" by
moving the point). The parser asserts `the_geom.type ==
"MultiPolygon"` (a `Polygon` is wrapped as one part; anything else
fails loudly).

**Distance.** Haversine, `R = 6,371 km`:
`d = 2R·asin(√(sin²(Δφ/2) + cos φ1·cos φ2·sin²(Δλ/2)))`, angles in
radians, `asin` argument clamped to [0, 1]. Computed from the rounded
centroid to every station in the layer (178 × 254 pairs; brute force,
no spatial index). Per area and layer, stations sorted by
`(distance, uid)` ascending — deterministic tie-break, lowest `uid`
(lexicographic; `uid` kept as text) wins exact ties incl.
coordinate-identical stations, disclosed in methods:

- `nearest_km`, `nearest_station_uid`, `nearest_station_name`.
- `second_nearest_km`: distance to the next distinct station in that
  order (may equal `nearest_km` if coordinates coincide).
- `stations_within_1km` / `stations_within_2km`: count with
  `d ≤ 1.0` / `d ≤ 2.0` (inclusive, frozen).
- `band`: `≤0.5 km` if `d ≤ 0.5`; `>0.5–1.0 km` if `d ≤ 1.0`;
  `>1.0–1.5 km` if `d ≤ 1.5`; `>1.5–2.0 km` if `d ≤ 2.0`; else
  `>2.0 km`, on `nearest_km`. Project-chosen descriptive bands — no
  FDNY/NFPA standard is verified or cited; band labels never say
  "covered/uncovered".

**Layer summaries** (per layer, `layer_summary.csv`, one row each):
`stations n_L`; `total_population P = Σ p_i` (all 178, incl. the
zero-pop area); `stations_per_100k = n_L / P × 100,000` (citywide
only, vintage-mismatched density ratio, labelled as such);
population-weighted mean `Σ p_i·d_i / Σ p_i` over `p_i > 0`
(denominator `Σ p_i` stated; `math.fsum`, MODZCTA order);
population-weighted median = `nearest_km` of the first area, areas
sorted by `(nearest_km, modzcta)`, whose cumulative `p_i` reaches
`≥ 0.5·Σ p_i` (lower weighted median, no interpolation, frozen);
unweighted area median/Q1/Q3 of `nearest_km` over all 178 areas
(numpy percentile, `method="linear"`); population-weighted median
`second_nearest_km` (same weighted-median rule); population shares
with `stations_within_1km = 0` and `stations_within_2km = 0`
(denominator `P`). Fire/EMS always side by side with `n_L`.

**Band summary** (`band_summary.csv`, layer × 5 bands, band order as
above): `areas`, `population`, `area_share = areas/178`,
`population_share = population/P`. Area counts sum to 178 and
population to `P` per layer (asserted in tests).

**Redundancy summary** (`redundancy_summary.csv`, layer × radius
{1, 2} × count category {0, 1, 2, 3+}): `areas`, `population`,
`population_share` (denominator `P`). Categories partition the 178
areas per layer × radius (asserted).

**Assigned population** (`station_assigned_population.csv`, one row
per primary station, 254): each area assigned whole to its nearest
station in the layer; `assigned_areas`, `assigned_population`,
`assigned_population_share = assigned_population/P`. Stations
assigned zero areas are kept with 0/0 and included in the
distribution. Distribution (in `layer_summary.csv` + insights):
median, Q1, Q3, max of `assigned_population` across all `n_L`
stations (numpy percentile linear). Label verbatim: "residential
population of areas whose centroid is nearest to this station" — not
a catchment, service area or workload. Assigned population sums to
`P` per layer (asserted). Assignment crosses borough lines freely —
correct for a proximity proxy, never restricted to same-borough.

**Borough summary** (`borough_summary.csv`, layer × 5 boroughs, fixed
order Bronx/Brooklyn/Manhattan/Queens/Staten Island; a borough with
zero stations in a layer still gets a row of zeros): `stations`,
`assigned_areas`, `assigned_population` (by **station** borough),
`assigned_population_share`, population-weighted mean/median
`nearest_km` over areas assigned to stations in that borough
(assignment-based, not area-location-based — labelled). No borough
population denominator, no per-100k, no area borough is invented from
ZIP prefixes.

**EMS sensitivity** (`sensitivity_summary.csv`, 2 rows, footnote
only — never a headline, chart or KPI): `ems_primary` (35) vs
`ems_plus_nychhc_dedup` = primary EMS ∪ 25 NYCHHC
`EMERGENCY MEDICAL STATION` rows, deduplicated on
`(round(lat,6), round(lon,6))` keeping lowest `uid`; columns
`stations`, population-weighted mean/median `nearest_km`, and the 5
band population shares. The 6 legacy rows are in neither. Any EMS
conclusion in insights must state whether it survives this footnote
or be softened.

**Simplification (display only).** Douglas–Peucker (iterative,
explicit stack) per ring in projected coordinates
`(λ·cos 40.70°, φ)`, tolerance ladder `[0.0005, 0.001, 0.002,
0.004]` degrees (≈55/110/220/440 m in latitude): first tolerance
whose rounded-5-dp GeoJSON is < 950,000 bytes wins and is recorded.
Ring closure preserved (first point repeated last); if a simplified
outer ring has < 4 points, that ring falls back to its original
vertices rounded to 5 dp; hole rings simplifying to < 4 points are
dropped (display only). No topology repair, no shared-boundary
snapping — small overlaps/gaps between neighbours are acceptable at
display scale and captioned as simplification. Vertex counts
before/after recorded in `data_source.json`.

**Data-quality panel** (`data_quality.csv`: `check`, `value`,
`detail`, fixed row order): superset/fire/EMS/excluded counts by
`factype` and operator; S3 validation total + borough match/mismatch
(or unavailable + error); MARINE 1 flag; missing ZIP/NTA count;
`pop_est=0` count + MODZCTA; centroid-outside-polygon count + list;
duplicate coordinate groups within each primary layer + across the
superset; exact nearest-distance ties broken by `uid`; geometry
branch, tolerances, vertex counts; probe-expected vs actual counts;
`capacity` note is **not** a DQ row (`capacity` is not fetched — the
"capacity = 0 for all 285" evidence is quoted from the brief in
methods, §9).

Explicitly **not** computed: response/travel times, road-network
distance, "uncovered population", per-area safety scores or
worst-served rankings, demand/risk adjustment, station
capacity/workload/staffing, borough population rates, pooled
fire+EMS counts, daytime population.

## 5. File tree (exact, mirrors Day 47)

```
day-48-emergency-service-coverage-analyzer/
├── README.md  LICENSE  pyproject.toml  requirements.txt
├── .gitignore  .pre-commit-config.yaml
├── research_brief.md  plan.md  test_report.md  publisher_handoff.md
├── checkpoint-stage1-researcher.md … checkpoint-stage5-optimizer.md
├── data/
│   ├── README.md  data_source.json
│   ├── raw/ stations_superset.csv  modzcta_areas.csv
│   │        modzcta_geometry.json.gz   (branch A only, §2)
│   │        fdny_validation.csv
│   └── processed/ area_coverage.csv  station_assigned_population.csv
│       band_summary.csv  layer_summary.csv  borough_summary.csv
│       redundancy_summary.csv  sensitivity_summary.csv
│       data_quality.csv  modzcta_simplified.geojson
├── docs/methods_and_caveats.md
├── notebooks/analysis.ipynb (executed, 0 errors)
├── outputs/insights_summary.md
├── outputs/charts/01_coverage_gaps_map.png
│   02_distance_bands_population.png
│   03_nearest_distance_distribution.png
│   04_assigned_population_per_station.png
│   05_redundancy_proximity_counts.png        (exactly 5)
├── screenshots/dashboard.png (real Streamlit capture, <1 MB)
├── src/__init__.py  data_pipeline.py  metrics.py
│   make_charts.py  app.py  requirements.txt
└── tests/conftest.py  test_metrics.py  test_pipeline.py
    test_offline.py  test_make_charts.py  test_smoke.py
```

51 files in the final tree (50 in geometry branch B), excluding
`.venv`/caches. `.gitignore` and `.pre-commit-config.yaml` copy Day 47
verbatim (`.gitignore`: caches/`.venv`/`.env`/`*.key`/`*.log`/
secrets/notebook checkpoints — **no `data/` pattern**); `LICENSE`
copies Day 47 (MIT, Victor); `pyproject.toml` mirrors Day 47 with Day
48 header. Sort orders (all mergesort, frozen): `stations_superset`
by `uid`; `modzcta_areas` / `area_coverage` by `modzcta`;
`fdny_validation` by borough; `station_assigned_population` by layer
(fire, ems) then `uid`; `band_summary` by layer then band order;
`borough_summary` by layer then fixed borough order;
`redundancy_summary` by layer, radius, category; `layer_summary` /
`sensitivity_summary` fire/ems and primary/sensitivity order;
`data_quality` fixed check order; GeoJSON features by `modzcta`.
Per-file responsibilities:

- `src/data_pipeline.py`: 6 query builders (§3), live fetch with
  retries/assertions, schema-fixed record building, centroid +
  simplification calls into `metrics.py`, raw writing (incl. gzip
  cache branch logic), processed building (via `metrics.py`),
  `data_source.json`, CLI default/`--offline`. `--offline` reads raw
  CSVs (+ geometry cache assertion if present), rebuilds processed
  byte-identically, never touches `data_source.json` or raw files.
- `src/metrics.py`: pure functions, no I/O, no network — projection,
  ring/polygon centroid, point-in-polygon, haversine, Douglas–Peucker,
  band assignment, per-area layer metrics with `(distance, uid)`
  ordering, weighted mean/median, band/redundancy/borough/layer/
  sensitivity summaries, assigned-population derivation, DQ checks.
  This is the unit-test surface.
- `src/make_charts.py`: exactly 5 charts (§6) from processed CSVs +
  simplified GeoJSON only; no network, no raw geometry.
- `src/app.py`: Streamlit dashboard (§6) from processed CSVs +
  simplified GeoJSON only; no network, no basemap tiles.
- Processed files: `area_coverage` = one row per MODZCTA (`modzcta`,
  `label`, `pop_est`, `centroid_lat`, `centroid_lon`,
  `centroid_outside_polygon`, then per layer `fire_`/`ems_`
  `nearest_km`, `nearest_station_uid`, `nearest_station_name`,
  `second_nearest_km`, `stations_within_1km`, `stations_within_2km`,
  `band`); `station_assigned_population` = `uid`, `facname`, `layer`,
  `boro`, `zipcode`, `nta2020`, `latitude`, `longitude`,
  `assigned_areas`, `assigned_population`,
  `assigned_population_share`; `band_summary` / `layer_summary` /
  `borough_summary` / `redundancy_summary` / `sensitivity_summary` /
  `data_quality` per §4; `modzcta_simplified.geojson` per §4.
- `notebooks/analysis.ipynb`: executed, 0 errors, root resolved from
  the notebook's own location (`_find_root()` checking for
  `data/processed/area_coverage.csv`; Day 1 lesson e) — never
  `Path.cwd()` alone. Sections mirror Q1–Q6 + caveats; reads
  processed CSVs only.
- `README.md` (Day 47 shape): title; headline proxy caveat +
  no-ranking banner **before** any metric; dashboard screenshot;
  Data (3 sources, station definition + excluded 31, 178 areas,
  vintages, geometry branches, sizes); Headline findings (fire/EMS
  side by side, denominators stated, counts beside shares); Charts
  (5, embedded); Methods in brief; How to run (venv, pipeline,
  `--offline`, app, tests); Limitations (§10); License.
  `data/README.md`: provenance, 6 queries, field allowlist/exclusions,
  centroid/simplification derivation, regeneration, branch taken.
  `outputs/insights_summary.md`: Q1–Q6 answers with denominators and
  the sensitivity footnote. `docs/methods_and_caveats.md`: full §4
  formulas, station-definition rationale, centroid/band/tie-break
  rules, vintage stack, DQ findings, drift.

## 6. Charts (exactly 5) and dashboard

Charts (matplotlib, processed data only; every chart titled with
layers + station counts and subtitled "straight-line centroid proxy —
not response time; stations Jul 2026, population 2018 ACS";
denominators labelled on-chart; counts annotated; share axes start
at 0; legible at README width; band colours are a single sequential
scale, lightest = shortest proxy — no red "danger" scale, no
traffic-light semantics):

1. `01_coverage_gaps_map.png` — **the deliverable map** (Q2/Q5). Two
   side-by-side panels (fire, EMS), MODZCTA polygons from the
   simplified GeoJSON coloured by `band`, station points overlaid
   (small markers, layer-coloured), shared band legend worded
   "straight-line distance from area centroid to nearest listed
   firehouse / FDNY ambulance station (proxy — not response time)".
   Aspect corrected by `cos(40.70°)`; no basemap. Caption:
   boundaries simplified for display; waterfront/island areas are
   where the straight-line proxy is weakest (rivers/bridges absent);
   longer proxy ≠ uncovered/unsafe.
2. `02_distance_bands_population.png` — Q2. Grouped bars per band:
   population share (denominator `P`, stated) fire vs EMS, with area
   counts annotated above bars. Caption: project-chosen descriptive
   bands, no FDNY/NFPA standard; EMS has ~1/6 the stations.
3. `03_nearest_distance_distribution.png` — Q1. Panel A: histogram of
   area `nearest_km` (0.25 km bins from 0, overflow bin labelled),
   fire vs EMS overlaid/stepped, unweighted median lines. Panel B:
   population-weighted cumulative share vs distance (step curve per
   layer), weighted median markers, vertical lines at band cut
   points. Denominators: 178 areas (A), `P` residents (B).
4. `04_assigned_population_per_station.png` — Q4. Panel A: histogram
   of `assigned_population` per station, fire and EMS in separate
   sub-panels (different scales), median/IQR annotated, zero-assigned
   stations counted in caption. Panel B: assigned population by
   station borough (grouped fire/EMS bars, fixed borough order) with
   station counts annotated. Caption: centroid assignment, not a
   catchment/workload; assignment crosses borough lines.
5. `05_redundancy_proximity_counts.png` — Q3. Panel A: population
   share by stations-within-1 km category (0/1/2/3+), grouped
   fire/EMS; Panel B: same within 2 km. Denominators `P`; area
   counts annotated. Caption: proximity counts only — a second
   nearby station is not backup capacity or availability.

Dashboard (`src/app.py`, Plotly + Streamlit, processed only, renders
with no network and no map tiles): (1) banner before any number —
headline caveat verbatim (§10), vintage stack, layer definitions
(219 fire / 35 EMS at fetch, excluded 31 counted), fetch date;
(2) KPI cards: fire stations, EMS stations, total 2018 population,
population-weighted median `nearest_km` fire and EMS (denominator
stated), population share >2.0 km band fire and EMS (labelled
"longer straight-line proxy", never "uncovered"); (3) **Map**:
Plotly polygon traces from the simplified GeoJSON (one trace per
band, `fill="toself"`, lon/lat axes, `scaleanchor` with
`cos(40.70°)` aspect), station markers, sidebar/radio layer selector
(Fire / EMS) + station-overlay toggle, legend wording as chart 01,
caveat repeated directly under the map incl. waterfront weakness;
(4) Bands & distribution: band population-share bars + weighted
cumulative curves (Plotly versions of charts 02–03 data);
(5) Assigned population & borough: distribution + borough table
(fixed order, station counts beside assigned population,
assignment-based label); (6) Redundancy: within-1/2 km category
shares + second-nearest weighted medians; (7) Area explorer: table
of 178 areas (MODZCTA, label, population, per-layer nearest km/band/
nearest station name, within counts), default sort MODZCTA ascending,
sidebar filters band + minimum population apply **only** to this
table (filtered n + population always shown; headline sections stay
unfiltered), caveat line above the table, no best/worst labelling —
sorting by distance is the reader's action and column headers say
"centroid proxy km"; (8) Data quality & sensitivity: DQ table, S3
validation result, EMS sensitivity footnote table; (9) Methods &
caveats expander (link to docs). Sidebar: map layer, station toggle,
explorer filters only.

## 7. Tests (pytest, coverage `--cov=src --cov-fail-under=30`)

Threshold 30 (Day 47 floor; `app.py` is exercised by the smoke gate,
not pytest — expected, stated in test report). Unit tests use small
synthetic fixtures in `conftest.py` — never the live API; committed
data is used only by smoke/offline tests as specified.

- `test_metrics.py`: haversine known pairs (identical points = 0;
  1° latitude ≈ 111.195 km at R=6371; a hand-computed NYC pair);
  centroid of a square / square-with-hole / two-part multipolygon
  (area-weighted, hole subtracted, orientation-independent — reversed
  ring order gives the same centroid); degenerate zero-area fallback
  flag; point-in-polygon inside/outside/hole/concave; band boundaries
  (0.5/1.0/1.5/2.0 inclusive downward, just-above upward); nearest /
  second-nearest ordering and `(distance, uid)` tie-break incl.
  duplicate coordinates; within-1/2 km inclusivity at exactly 1.0/2.0;
  weighted mean/median on known vectors (incl. zero-pop area, exact
  half-cumulative boundary); unweighted quartiles; assigned
  population incl. zero-assigned station kept, sums to `P`; band and
  redundancy partitions sum to 178/`P`; borough summary fixed order
  incl. zero-station borough row; sensitivity dedup on rounded
  coordinates keeps lowest `uid`; Douglas–Peucker keeps endpoints/
  closure, collapses collinear points, <4-point ring fallback;
  simplification tolerance ladder picks first fitting tolerance.
- `test_pipeline.py`: query builders produce the 6 frozen parameter
  sets (`$select` allowlists, `$where` factypes, `$order`,
  `$limit=50000`); no excluded field (`address`, `addressnum`,
  `streetname`, `capacity`, `geometry`) in any `$select` or output
  schema; null-field record building against fixed schema; assertion
  helpers (fetched ≠ count raises; duplicate `uid` raises;
  out-of-bbox coordinate raises; non-integral `pop_est` raises);
  S3 mismatch/unavailable recorded, not raised; layer classification
  (4 factypes → fire/ems/excluded); `uid`/`modzcta`/`zipcode` kept as
  text; geometry branch A/B size gate at 950,000 bytes.
- `test_offline.py`: `--offline` on a tmp copy of committed raw
  rebuilds processed byte-identically (CSVs + GeoJSON) and leaves
  `data_source.json` and raw files untouched; no network calls (fetch
  functions monkeypatched to raise).
- `test_make_charts.py`: 5 chart files produced from fixture
  processed data, non-empty, PNG signature.
- `test_smoke.py`: processed CSV schemas/columns and row counts
  (178 areas, 254 stations, 10 band rows, 10 borough rows) as
  specified against committed data; partition sums (bands,
  redundancy, assigned) hold on committed data; `app.py` imports
  without side effects; no excluded field in any committed header;
  data files <1 MB, `data/` <5 MB; `.gitignore` contains no `data/`
  pattern; GeoJSON features = 178 sorted by `modzcta`.

**Hand-validation (tester, §8):** population-weighted mean fire
`nearest_km` recomputed independently from committed
`area_coverage.csv` (`Σ pop_est·fire_nearest_km / Σ pop_est`,
`pop_est > 0`) must match `layer_summary.csv` to <1e-6, **and** one
area–station haversine recomputed from the committed centroid +
station coordinates must match that area's `fire_nearest_km` to
<1e-6 km; exact numbers in `test_report.md`.

## 8. Success checklist (§8 quality gates)

Roadmap deliverable: **geographic coverage gaps map**, with proxies
explicitly not response times.

- [ ] Headline caveat + no-ranking wording before any metric in
      README, dashboard, insights, methods doc; map legend/caption
      wording per §6; no unsafe/worst/uncovered ranking or label
      anywhere; no street-address field fetched or committed
- [ ] Vintage labelling everywhere (stations Jul 2026, population
      2018 ACS, boundaries 2010, fetch date); fire/EMS side by side
      with station counts; every share states its denominator
- [ ] Live fetch: 6 requests, all §3 assertions pass (fetched ==
      count, distinct keys, bbox, integral pop); actual counts vs
      probe-expected (285/219/35/178, pop 8,443,636) reported with
      drift explained if different; S3 validation result recorded
      (match or disclosed mismatch); actual file sizes reported,
      each <1 MB, `data/` <5 MB; geometry branch A/B + tolerance
      reported; `data_source.json` complete (§3 fields)
- [ ] Station definition auditable: excluded 31 by factype/operator
      in DQ, MARINE 1 kept + flagged, sensitivity footnote computed;
      privacy audit: no excluded field in any header (test + manual)
- [ ] Metrics per §4 exactly (centroid formula + 6-dp canonical
      rounding, haversine R=6371, `(distance, uid)` tie-break, band/
      within inclusivity, weighted-median rule, zero-assigned
      stations kept, borough assignment-based, partitions sum);
      hand-validation (§7) diff <1e-6, exact numbers in
      `test_report.md`
- [ ] Exactly 5 charts (§6) incl. two-panel banded choropleth map
      with station overlay, legible at README size, denominators and
      proxy wording on-chart, share axes from 0, no danger scale
- [ ] Notebook executed, 0 errors, root from notebook location
- [ ] `pytest` passes, `--cov=src --cov-fail-under=30`, single final
      coverage figure quoted everywhere
- [ ] `black --check` + `ruff check` clean; `mypy src tests` clean
      from inside the day folder; orchestrator validate passes
- [ ] Streamlit smoke (tester, coder's venv): fresh port 8502+
      (never 8501), HTTP 200 on `/` and `/_stcore/health`, clean log,
      real `screenshots/dashboard.png` <1 MB showing banner + map,
      server killed, port verified free; port/statuses/screenshot
      size in `test_report.md`
- [ ] `--offline` rebuild byte-identical, no network,
      `data_source.json` untouched
- [ ] Coder handoff: working `.venv` (pinned deps + dev tools
      verified), draft README / `data/README.md` / insights;
      checkpoints per role; frozen-tree check before push (publisher
      only; root README Day 48 Done, 49–60 Planned; CHANGELOG section
      above Day 47)

## 9. Differences from research brief / researcher defects flagged

Brief passed overall (sources, station definition, metrics, caveats
all sound; no send-back). Gaps resolved here (plan wins); coder does
not re-decide them:

1. **Centroid frozen concretely.** Brief left projection choice open:
   fixed reference latitude 40.70° for all areas, orientation-
   independent ring weights, degenerate fallback, and 6-dp rounded
   centroid as the canonical metric input (live = offline arithmetic).
2. **Geometry size gate made deterministic.** Brief's "commit raw if
   <1 MB, else simplified, else bubbles" becomes: gzipped full
   geometry <950,000 bytes (branch A, expected) else branch B
   (SHA-256 recorded, centroids + simplified GeoJSON committed);
   simplified display GeoJSON always produced via the §4
   Douglas–Peucker tolerance ladder; centroid bubbles never used —
   the choropleth deliverable is guaranteed in both branches.
3. **Probe counts are expected, not asserted.** 285/219/35/178 and
   pop total are reported against actuals; hard assertions are
   fetched == preceding count, key distinctness, bbox and sanity
   floors, so a legitimate FacDB update cannot break the build.
   Likewise S3 mismatch/unavailability is disclosed, not fatal
   (validation-only source, 2022 vintage vs FacDB 2026).
4. **Inclusivity and estimator rules frozen** where brief was silent:
   bands/within-radius inclusive at cut points; lower population-
   weighted median (no interpolation); numpy linear quartiles;
   zero-assigned stations included in assigned-population
   distribution; `stations_per_100k` denominator = full `P`.
5. **Sensitivity is a committed table, footnote-only**
   (`sensitivity_summary.csv`, dedup on 6-dp rounded coordinates,
   lowest `uid` kept) instead of an optional footnote; never a
   headline/chart/KPI.
6. **S3 company-name parsing dropped.** Brief allowed describing
   Engine/Ladder name counts; S3 rows are not fetched in this design
   and a name parse invites capacity misreading. The `capacity = 0`
   evidence is quoted from the brief in methods (`capacity` itself is
   not fetched — it carries no information beyond the quoted fact).
7. **Dashboard map without tiles.** Plotly polygon traces from the
   simplified GeoJSON (no basemap, no network) instead of a tile
   choropleth, so the smoke screenshot is deterministic offline;
   layer selector is a radio (Fire/EMS), not a pooled view — layers
   are never pooled, including on the map.
8. **Area listing guardrails.** Explorer defaults to MODZCTA order;
   insights may name longest-proxy areas only with population +
   caveats and no safety language (brief §6 made operational).
9. **Fallback tightened.** Brief's fire-only S3 fallback requires a
   plan change via the orchestrator; the coder never switches design
   silently. MODZCTA-down blocker and labelled-synthetic last resort
   unchanged.

## 10. Risks and caveat wording (use verbatim where quoted)

- **Proxy (headline):** "Every distance here is a straight-line
  (haversine) distance from a population area's geometric centroid to
  the nearest listed station point. It is not a travel distance, not
  a response time, and not a measure of service quality or safety.
  Areas with a longer proxy are not 'uncovered' or 'unsafe', and this
  project publishes no worst-served ranking."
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
- Risks: API throttle/down at fetch (6 anonymous requests, retry
  policy §3; fallbacks §9.9); geometry payload size (branch gate
  §2 — map guaranteed either way); simplified-boundary artefacts
  misread as real boundaries (captioned, display-only); band colours
  misread as a safety scale (sequential palette + legend wording
  structural in chart 01 and dashboard map); EMS layer misread as
  underperformance (station counts beside every figure, deployment
  caveat structural). No licence, credential or PII blockers under
  the §2 allowlist.
