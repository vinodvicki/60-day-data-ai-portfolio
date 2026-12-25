# Day 48 — Emergency Service Coverage Analyzer: Test Report

Role 4 (Tester), 2026-12-25. Independently verified in the coder's
per-day `.venv` (Python 3.12.3); no dependencies installed, no code
edited, no live data re-fetched. Every distance below is a
straight-line (haversine) centroid-to-nearest-listed-station proxy —
not travel distance, not response time, not service quality/safety;
no unsafe/worst-served/uncovered ranking is published.

## Verdict: PASS (all §8 gates; 2 minor cosmetic/maintenance notes)

## Gate results (exact)

| Gate | Result |
|---|---|
| `py_compile src/*.py tests/*.py` | PASS (exit 0) |
| `black --check src tests` | PASS — 11 files unchanged |
| `ruff check src tests` | PASS — all checks passed |
| `mypy src tests` (inside day folder) | PASS — no issues, 11 source files |
| `pytest --cov=src --cov-fail-under=30` | PASS — **33 passed, coverage 73.20%** (single figure; matches coder claim exactly; `app.py` 19.72% exercised by smoke, `metrics.py` 98.33%, `make_charts.py` 97.13%, `data_pipeline.py` 60.38%) |
| Pipeline `--offline` byte-identical | PASS — SHA-256 of all 9 processed files + 3 raw CSVs + `data/data_source.json` identical before/after; repeated with `PYTHONHASHSEED=12345`, again byte-identical (plan §3 no-hash-seed-dependence). `data_source.json` untouched |
| Notebook | PASS — 17 cells, 0 error outputs as committed; independently re-executed via `nbconvert --execute` to a `/tmp` copy (committed file SHA-256 unchanged), re-executed copy also 17 cells / 0 errors |
| Streamlit smoke (fresh port **8512**, verified free before, not 8501/8507) | PASS — HTTP 200 on `/` (7,863 B) and HTTP 200 `ok` on `/_stcore/health`; real headless-Chrome/CDP screenshot after 25 s render wait written to `screenshots/dashboard.png`, **367,974 bytes**, 1500×2400, viewed: caveat banner before any number, KPI cards (219 / 35 / 8,443,636 / 0.56 km / 1.73 km / 42.6%), banded choropleth map with station points + proxy legend, bands/distribution section all render. Server killed, port 8512 verified free (no listener; health curl fails as expected) |
| Orchestrator validate (portfolio root) | PASS — `python agents/orchestrator.py --day 48 validate` (CLI confirmed via `--help`): **11/11 checks passed**, incl. its own pytest run 33 passed |
| Charts legibility (all 5 viewed) | PASS — exactly 5 PNGs (388,356 / 103,730 / 156,592 / 167,244 / 111,405 B); titles carry layer counts (219/35) + "straight-line centroid proxy — not response time; stations Jul 2026, population 2018 ACS"; denominators on-chart (8,443,636 / 178 areas); share axes from 0; sequential blue band scale, no danger/traffic-light colours; chart 01 two-panel map with station overlay and simplified-boundary/waterfront caption; chart 03 overflow bin labelled ">3.0 km", panel B truncation at 3.0 km labelled |
| Frozen-tree README references | PASS — README embeds `screenshots/dashboard.png` + all 5 `outputs/charts/*.png`; every referenced file exists on disk (sizes above; screenshot re-verified after tester overwrite) |
| Data sizes | PASS — every `data/` file < 1 MB (max `modzcta_simplified.geojson` 141,371 B); `data/` total 280,544 B incl. `data/README.md` (275,470 B excluding it) < 5 MB; `.gitignore` has no `data/` pattern |
| Caveat framing | PASS — headline caveat + no-ranking wording before any metric in README, dashboard banner, insights and methods doc; grep for unsafe/worst/uncovered/best/worst-served across README/insights/methods/`app.py`/`make_charts.py`/notebook: every hit is negated ("not 'uncovered' or 'unsafe'", "no worst-served ranking", "never 'uncovered'"); no ranking/best-worst label anywhere; no street-address field (`address`/`addressnum`/`streetname`/`capacity`) in any committed CSV header |

## Headline numbers verified against committed CSVs

- Stations: superset 285 = **219 FIREHOUSE + 35 AMBULANCE STATION**
  + 25 EMERGENCY MEDICAL STATION (NYCHHC) + 6 EMERGENCY MEDICL STN
  (excluded 31, counted in `data_quality.csv`); MARINE 1 present,
  sole missing ZIP/NTA row.
- Areas: **178 MODZCTAs, population total 8,443,636** (2018 ACS);
  one `pop_est=0` area (99999); 6 centroid-outside-polygon areas.
- S3 FDNY validation: **exact match** — total 219, boroughs
  Bronx 34 / Brooklyn 66 / Manhattan 48 / Queens 51 / Staten Island
  20, identical to FacDB fire layer (`data_source.json`,
  `data_quality.csv`).
- Geometry **branch B** confirmed: raw JSON 3,135,522 B, gz
  1,113,969 B ≥ 950,000 gate, SHA-256
  `f09bf988cc5eae059b94d77a812dd87121146bf35d4899ea1ebeb3bba64680e7`
  recorded, no geometry cache committed; simplified GeoJSON
  141,371 B at tolerance 0.0005°, vertices 79,949 → 5,879.
- Population-weighted median proxy: **fire 0.560730 km (mean
  0.655223) vs EMS 1.733879 km (mean 2.180217)** — displayed
  0.56 vs 1.73 km. Area medians 0.562789 / 1.952066 km.
- ≤1.0 km population share: **fire 6,978,229 / 8,443,636 = 82.6%
  vs EMS 1,619,308 = 19.2%**. >2.0 km band: **fire 107,494 (1.3%,
  4 areas) vs EMS 3,600,289 (42.6%, 88 areas)**.
- Assigned population: **fire median 31,125 (72/219 stations
  assigned zero areas, max 151,806) vs EMS median 176,211
  (0/35 zero, max 599,743)**; assigned sums = 8,443,636 per layer.
- Staten Island: 20 fire / 1 EMS station, assigned population
  **474,101 in each layer**, EMS assignment-based weighted mean
  proxy 4.961330 km.
- Longest proxies: fire MODZCTA 11697, 3.756018 km (pop. 3,540);
  EMS MODZCTA 10307, 12.937298 km (pop. 15,232) — listed with
  population and caveats, no safety language.
- Sensitivity (footnote): EMS+NYCHHC deduplicated = 51 stations,
  weighted median 1.491548 km, >2.0 km share 0.376457.

All coder claims reproduced exactly; no discrepancy found (coverage
73.20% confirmed, not merely ≥ threshold).

## Hand validation (plan §7, exact arithmetic)

1. **Population-weighted mean fire `nearest_km`** from committed
   `area_coverage.csv` (178 rows, `pop_est > 0`):
   Σ pop_est·fire_nearest_km = 5,532,461.177729 (math.fsum,
   MODZCTA order); Σ pop_est = 8,443,636;
   mean = 5,532,461.177729 / 8,443,636 = **0.6552226053 km**.
   `layer_summary.csv` fire value = 0.655223.
   **Diff = 3.95e-07 < 1e-6** (6-dp CSV rounding). PASS.
2. **One haversine pair**: MODZCTA 10001 centroid
   (40.750688, −73.997138) to nearest fire station
   ENGINE 1/LADDER 24, uid `a88326e9a65c6991ed0fe6f53ccce645`,
   (40.748509, −73.991135), R = 6,371 km:
   d = 2·6371·asin(√(sin²(Δφ/2) + cos φ1·cos φ2·sin²(Δλ/2)))
   = **0.5607304027 km**. CSV `fire_nearest_km` = 0.560730.
   **Diff = 4.03e-07 km < 1e-6**. PASS.

## Defects / notes (none blocking)

1. **Minor (optimizer):** Streamlit server log is error-free but
   emits repeated `use_container_width` deprecation warnings
   ("will be removed after 2025-12-31; use `width='stretch'`").
   App renders correctly on pinned streamlit 1.67.0; migrating to
   `width=` is a clear-gap fix for the optimizer if desired.
2. **Minor cosmetic:** at 1500 px screenshot width the sixth KPI
   label truncates to ">2.0 km pop., EMS (fi…" (value 42.6% and
   help tooltip intact; fire 1.3% is in the label/help). Not a
   correctness defect.
3. **Disclosed deviation, accepted:** plan §3 literal bbox rejects
   a real station at lat 40.893045 (1.9 m beyond); coder widened
   the sanity bbox 0.01°/side, documented in code/`data/README.md`/
   methods, coordinates never clipped. Tester concurs — not a
   defect in the shipped tree, but the plan text and code differ.
4. Branch B consequence (by plan design): centroids/simplified
   GeoJSON cannot be re-derived from the committed cache alone;
   reproduction is via the recorded endpoint/query + SHA-256.
   `--offline` still reproduces every processed CSV byte-identically.

Optimizer addendum (2026-12-25): notes 1–2 fixed — sixth KPI label
shortened to ">2.0 km pop., EMS" (fire 1.3% now in caption + help,
fully visible at 1500 px) and all 11 `use_container_width=True`
calls migrated to `width="stretch"` (pinned streamlit 1.67.0);
fresh smoke on port 8513, HTTP 200 `/` + `/_stcore/health`, clean
log with no deprecation warnings, final screenshot 367,974 bytes
(1500×2400), server killed, port verified free. Verdict unchanged.

## Next role's first step

Optimizer: release-ready pass only — pinned requirements, docs,
root README/CHANGELOG; optionally fix notes 1–2 above, then re-run
pytest + coverage (expect 33 passed, 73.20%) and mypy after any
change. Do not re-fetch live data; reuse the numbers above verbatim.
