# Checkpoint — Stage 2 Planner (Day 48, 2026-12-25)

## What was produced
- `plan.md` in this folder: problem/audience, Q1–Q6, frozen station
  definition (219 fire + 35 FDNY EMS, excluded 31 counted) and
  178-MODZCTA population frame copied from the brief, 6-request
  pipeline spec with assertions and `--offline` byte-identical
  rebuild, exact metric formulas with denominators (§4), exact file
  tree mirroring Day 47 (§5), 5 chart specs incl. the coverage-gaps
  map deliverable + Streamlit dashboard spec (§6), test list with
  coverage floor 30 (§7), §8 success checklist, brief differences
  (§9), verbatim caveat wording (§10). Plus this checkpoint. No code,
  no data, no fetch, no root README/CHANGELOG edits, nothing pushed
  to GitHub.

## Verified numbers / inputs reused
- Brief inputs verbatim, no re-search: FacDB `ji82-xba5` FIREHOUSE
  219 / AMBULANCE STATION 35 (both FDNY) / EMERGENCY MEDICAL STATION
  25 (NYCHHC) / EMERGENCY MEDICL STN 6 (mixed operators), superset
  285, `uid` distinct 285/285, lat/lon 285/285, MARINE 1 missing
  ZIP/NTA, `capacity` = 0 for all 285; FDNY listing `hc8x-tcnd`
  cross-check 219 with borough counts Bronx 34 / Brooklyn 66 /
  Manhattan 48 / Queens 51 / Staten Island 20, NYC bbox lat
  40.512739–40.893028, lon −74.238950–−73.716081; MODZCTA `pri4-ifjk`
  178 areas, `pop_est` total 8,443,636 (2018 ACS 5-year, 2010 ZCTA
  boundaries), 1 area `pop_est=0`, max 112,425, no borough field.
  Dead ends not retried: Census API key wall, 2020 NTAs without
  population, 2010 NTA population unjoinable, no SoQL `centroid()`.
- Day 47 precedent inspected (non-venv tree): `src/` = data_pipeline
  + metrics + make_charts + app, tests = conftest + 5 files, exactly
  5 charts, `docs/methods_and_caveats.md`, `data/data_source.json`,
  checkpoint naming stage1–stage5, coverage gate 30, `pyproject.toml`
  (ruff/black 88, mypy strict-by-default, run from inside day folder),
  `.gitignore` (13 lines, no `data/` pattern), `.pre-commit-config.yaml`,
  LICENSE. Pins reused verbatim in both `requirements.txt` files
  (pandas 3.1.1, numpy 2.5.5, matplotlib 3.11.2, plotly 7.1.0,
  streamlit 1.67.0, requests 2.34.2, pytest 9.2.0, pytest-cov 7.1.0,
  jupyter 1.1.1, nbformat 5.11.1, scikit-learn 1.9.1, scipy 1.18.1;
  dev ruff 0.17.4 / black 26.10.1 / mypy 2.4.1); per-day `.venv` via
  hardlink-copy of Day 47 venv or fresh venv + pins. No GIS
  dependency added.

## Key decisions
- File tree (51 files final, 50 in geometry branch B): raw =
  stations_superset + modzcta_areas (with committed centroids) +
  modzcta_geometry.json.gz (branch A) + fdny_validation; processed =
  area_coverage, station_assigned_population, band_summary,
  layer_summary, borough_summary, redundancy_summary,
  sensitivity_summary, data_quality, modzcta_simplified.geojson;
  exactly 5 charts; notebook, screenshot, checkpoints stage1–5,
  test_report, publisher_handoff. Only pre-authorised deviation:
  geometry branch B if the gz cache ≥ 950,000 bytes (SHA-256 recorded,
  map + centroids unaffected); never centroid bubbles, never drop
  the map.
- Geometry without GIS deps (stdlib math/json + numpy): centroid =
  area-weighted shoelace centroid in equirectangular projection at
  fixed reference latitude 40.70°, holes subtracted, orientation-
  independent, rounded 6 dp and used as the canonical metric input
  live and offline; centroid-outside-polygon via ray casting, flagged
  not fixed. Display polygons = Douglas–Peucker per ring, tolerance
  ladder 0.0005/0.001/0.002/0.004° (first GeoJSON <950,000 bytes,
  coords 5 dp, closure preserved, <4-point outer-ring fallback,
  small holes dropped), display-only, never used for metrics.
  Dashboard map = Plotly polygon traces, no basemap tiles (offline-
  deterministic screenshot); chart 01 = matplotlib two-panel banded
  choropleth (fire/EMS) + station overlay, sequential palette, no
  red danger scale.
- Caveat-first framing frozen: straight-line centroid proxy ≠ travel/
  response time, station ≠ staffing/capacity, no unsafe/worst/
  uncovered ranking, bands are project-chosen descriptive cut points
  (no FDNY/NFPA standard cited); banner before any metric in README,
  dashboard, insights; verbatim caveats plan §10; area explorer
  defaults to MODZCTA order.
- Metrics frozen with exact denominators: haversine R=6,371 km from
  rounded centroid; stations sorted `(distance, uid)`, lowest-uid
  tie-break; nearest/second-nearest/within-1km/within-2km (inclusive)
  per area per layer, layers never pooled; bands ≤0.5/>0.5–1.0/
  >1.0–1.5/>1.5–2.0/>2.0 km with area + population shares
  (denominators 178 / total pop); population-weighted mean (`fsum`,
  pop>0) and lower weighted median (no interpolation) beside
  unweighted median/quartiles (numpy linear); assigned population
  whole-area by centroid, zero-assigned stations kept in the
  distribution, sums to total pop, labelled not-catchment; borough
  table station/assignment-based only, fixed borough order, no
  borough per-100k; citywide stations/100k only; EMS sensitivity
  (35 vs 35+25 NYCHHC dedup on 6-dp coordinates) as committed
  footnote table, never headline/chart/KPI.
- Determinism: per-file frozen sort orders, mergesort, 6-dp floats,
  6-dp quantised coordinates before metrics, gzip mtime=0, JSON
  sort_keys, single-threaded, no hash-seed dependence; `--offline`
  byte-identical processed (CSVs + GeoJSON), never touches
  `data_source.json`. Size rules <1 MB/file, <5 MB/day; `.gitignore`
  excludes no part of `data/`.
- Quality gates: venv pinned, black+ruff, mypy from inside day
  folder, pytest `--cov=src --cov-fail-under=30`, orchestrator
  validate, notebook 0 errors (root from notebook location),
  Streamlit smoke fresh port 8502+ HTTP 200 + `/_stcore/health` +
  real screenshot, tester hand-validates population-weighted mean
  fire `nearest_km` from `area_coverage.csv` plus one haversine
  pair (both diff <1e-6).

## Researcher check — differences flagged (plan §9, no send-back)
1. Centroid projection/rounding frozen (fixed 40.70°, 6-dp canonical)
   where brief left the choice open.
2. Geometry gate made deterministic: gz branch A/B at 950,000 bytes,
   simplified GeoJSON always produced via tolerance ladder, centroid-
   bubble fallback removed so the choropleth is guaranteed.
3. Probe counts (285/219/35/178) are expected-vs-actual reporting,
   not hard assertions; S3 mismatch/unavailability disclosed, not
   fatal — legitimate FacDB updates must not break the build.
4. Inclusivity/estimator rules frozen: band/within cut points
   inclusive, lower weighted median, linear quartiles, zero-assigned
   stations included, per-100k denominator = full population.
5. Sensitivity upgraded from optional footnote to committed
   footnote-only table; S3 company-name parsing dropped (rows not
   fetched, capacity-misreading risk; `capacity=0` quoted from brief,
   field not fetched).
6. Dashboard map is tile-free Plotly polygons with Fire/EMS radio —
   layers never pooled, including on the map. Fire-only S3 fallback
   now requires a plan change, not a silent coder switch.
   Otherwise brief passed: sources, station definition, metrics,
   privacy allowlist, caveats sound.

## Known gaps
- Full MODZCTA geometry payload size, actual simplification tolerance
  needed, centroid-outside-polygon count, duplicate-coordinate groups
  within primary layers, and fetch-time drifted counts resolve only
  at coder fetch; plan specifies handling for each.
- Headline findings cannot be drafted until fetch; README/insights
  numbers come from committed CSVs only. Whether NYCHHC rows are
  active ambulance bases remains unverified and unasserted.

## Next role's first step
Coder: create `.venv` (hardlink Day 47 or fresh + pins, verify
versions), then `src/metrics.py` (geometry + metrics) and
`src/data_pipeline.py` per plan §§2–4, run the 6-request live fetch
with all assertions, and report actual counts vs probe, S3 validation
result, geometry branch/tolerance and file sizes in the stage-3
checkpoint before charts/app.
