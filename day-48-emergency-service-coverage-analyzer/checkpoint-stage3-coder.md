# Checkpoint — Stage 3 Coder (Day 48, 2026-12-25)

## What was produced
Complete plan §5 tree (branch B = 50 final files; stage-4/5 files
remain for later roles): `src/{__init__,data_pipeline,metrics,
make_charts,app}.py` + `src/requirements.txt`, `tests/conftest.py` +
5 test files, executed `notebooks/analysis.ipynb` (17 cells, 0
errors), `data/raw/{stations_superset,modzcta_areas,
fdny_validation}.csv`, 8 processed CSVs +
`modzcta_simplified.geojson`, `data/data_source.json`,
`data/README.md`, exactly 5 charts in `outputs/charts/`,
`outputs/insights_summary.md`, `docs/methods_and_caveats.md`,
`README.md` (caveat banner before any metric; screenshot + 5 chart
embeds, all verified on disk), `pyproject.toml`, `requirements.txt`,
`.gitignore`, `.pre-commit-config.yaml`, `LICENSE`,
`screenshots/dashboard.png` (367,974 bytes, real capture). Per-day
`.venv` via hardlink-copy (`cp -al`) of Day 47 venv (ownership-
preserve warnings only); verified Python 3.12.3, pandas 3.1.1,
numpy 2.5.5, matplotlib 3.11.2, plotly 7.1.0, streamlit 1.67.0,
requests 2.34.2, pytest 9.2.0, black 26.10.1, ruff 0.17.4,
mypy 2.4.1. No root README/CHANGELOG edits, nothing staged/pushed.

## Verified numbers (live fetch 2026-12-25T14:03:48Z, 6 requests)
- Actual = probe exactly: superset 285 (fire 219, EMS 35, excluded
  25 NYCHHC + 6 legacy), areas 178, pop. total 8,443,636. All §3
  assertions passed (fetched == count, distinct keys, integral pop).
  S3 validation: **match** — 219 total, boroughs 34/66/48/51/20
  identical to FacDB fire layer.
- Geometry **branch B** (pre-authorised): raw JSON 3,135,522 B, gz
  1,113,969 B ≥ 950,000 gate, SHA-256
  f09bf988cc5eae059b94d77a812dd87121146bf35d4899ea1ebeb3bba64680e7
  recorded; simplified GeoJSON 141,371 B at tolerance 0.0005°,
  vertices 79,949 → 5,879. `data/` total 280,544 B (275,470 B excl. `data/README.md`), max file
  141,371 B (<1 MB / <5 MB rules met).
- Headline (denominator 8,443,636): pop.-weighted median proxy fire
  0.56 km (mean 0.66) vs EMS 1.73 km (mean 2.18); area medians
  0.56 (IQR 0.39–0.85) / 1.95 (1.21–3.03). ≤1.0 km population share
  fire 82.6% (6,978,229) vs EMS 19.2% (1,619,308); >2.0 km band
  fire 1.3% (107,494; 4 areas) vs EMS 42.6% (3,600,289; 88 areas).
  No station within 1 km: fire 17.4%, EMS 80.8%; weighted median
  second-nearest fire 1.10 km / EMS 3.06 km. Assigned population
  median fire 31,125 (IQR 0–67,307, max 151,806, 72/219 zero-area)
  vs EMS 176,211 (IQR 148,873–328,694, max 599,743, 0/35 zero).
  Staten Island: 20 fire / 1 EMS station, assigned 474,101 each
  layer, EMS assignment-based weighted mean proxy 4.96 km.
  Longest proxies: fire 11697 3.76 km (pop. 3,540); EMS 10307
  12.94 km (pop. 15,232). Sensitivity (footnote): EMS+NYCHHC dedup
  51 stations, weighted median 1.49 km, >2.0 km share 37.6%.
  DQ: MARINE 1 present (only missing ZIP/NTA), pop_est=0 area
  99999, 6 centroid-outside areas (10024/10464/10467/11370/11693/
  99999), 0 degenerate, duplicate-coordinate groups fire 0 / EMS 0 /
  superset 9, exact nearest ties 0/0.
- Hand spot-checks (tester to redo formally): weighted mean fire
  from `area_coverage.csv` 0.655223 vs `layer_summary.csv` diff
  3.9e-07 (<1e-6, 6-dp CSV rounding); haversine pair MODZCTA 10001
  diff 4.0e-07 km.

## Commands / gate results
- `black --check src tests` clean; `ruff check src tests` clean;
  `mypy src tests` (inside day folder) clean, 11 files.
- `pytest --cov=src --cov-fail-under=30`: **33 passed, coverage
  73.20%** (single figure; app.py exercised by smoke, not pytest).
- Notebook executed via nbconvert, 0 error cells; root resolved
  from notebook location.
- Streamlit smoke: fresh port **8507**, HTTP 200 on `/` and
  `/_stcore/health` ("ok"), clean log, real screenshot captured via
  headless Chrome/CDP after 25 s render wait (banner + KPIs + map
  visible), server killed, port 8507 verified free.
- `--offline` rebuild: SHA-256 of all processed + raw +
  `data_source.json` identical before/after (branch B: GeoJSON
  retained as committed, CSVs rebuilt byte-identically).
- Orchestrator `validate --day 48`: **11/11 PASS**.
- All 5 charts viewed: legible, denominators/proxy wording on-chart,
  sequential band palette, no danger scale.

## Defects found and fixed during build
1. **Plan bbox defect:** exact S3-derived bbox (lat ≤ 40.893028)
   rejects a real FacDB station at lat 40.893045 (1.9 m beyond;
   geocoding-vintage difference). Sanity bbox widened 0.01°/side,
   documented in code, `data/README.md`, methods doc. Coordinates
   never clipped. Only deviation from plan's literal assertion.
2. **Dashboard map blank in WebGL-less browsers:** Plotly
   `Scattergl` station trace blanked the whole map in headless
   Chrome (screenshot caught it, pytest could not). Switched to SVG
   `Scatter`; map renders. Also fixed Plotly aspect
   (`scaleratio=cos(40.70°)`) and truncated KPI label.
3. **Chart 03 overflow bin** dropped >3.0 km areas (bin edges ended
   at 3.0); edges extended so the last bin is the >3.0 overflow.
   Chart 04 title/legend/annotation overlaps fixed.
4. Test-fixture fixes only (centroid tolerance, equator construction
   for exact 1.0/2.0 km inclusivity, centred-hole fixture) — no
   metric-code changes resulted.

## Known gaps
- Branch B: centroids/simplified GeoJSON cannot be re-derived from
  the committed cache alone (by plan design); reproduction is via
  the recorded endpoint/query + SHA-256. Offline DQ degenerate list
  is recovered from the committed DQ panel in branch B.
- Whether NYCHHC rows are active ambulance bases remains unverified
  and unasserted (sensitivity is footnote-only).
- Screenshot taken before a formatting-only `black` pass on
  `app.py`; logic identical.

## Next role's first step
Tester: in this venv, re-run pytest + coverage (expect 33 passed,
73.20%), hand-validate weighted-mean fire `nearest_km` and one
haversine pair from committed CSVs (diffs <1e-6), Streamlit smoke on
a fresh port 8502+ with screenshot check, chart legibility, and
write `test_report.md`. Do not re-fetch live data.
