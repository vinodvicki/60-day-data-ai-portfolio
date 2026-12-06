# Coder handoff — Day 29 Road Accident Risk Dashboard

**Stage:** 3 of 6 — Coder. **Date:** 2026-12-06. **Status:** READY for tester.
**Gate result:** all coder gates pass (see "Verified numbers").

## What was produced

Day folder: `~/workspace/goals/60-day-data-ai-portfolio/day-29-road-accident-risk-dashboard/`

- `src/data_pipeline.py` — live chunked Socrata fetch, cleaning (§3.1),
  nine aggregates, SQLite DB, SQL verification, `borough_geo.json`,
  `data_source.json`, charts + insights regeneration; `--live | --offline |
  --use-cache`; labelled synthetic fallback (seed 42, never overwrites real data).
- `src/geo.py` — grid-cell binning, `grid_counts`, hand-rolled
  Douglas–Peucker, borough GeoJSON builder.
- `src/hotspot.py` — z-scores, C1 flag (z ≥ 2.0 AND ≥ 5 crashes), top cells,
  top street per cell.
- `src/sql_queries.py` — the 5 canonical SQL queries + `run_queries`.
- `src/make_charts.py` — the 5 charts (1280 px wide) from processed CSVs only.
- `src/app.py` — Streamlit dashboard (Plotly cell-scatter map, no tiles;
  incident-summaries table; methodology always visible).
- `tests/` — `conftest.py` + 6 test files, 49 tests.
- `notebooks/analysis.ipynb` — 19 cells, reads processed CSVs + SQLite +
  `borough_geo.json` only.
- `README.md` (draft, 5 embedded charts + dashboard preview),
  `data/README.md` (full provenance + hand-validation),
  `outputs/insights_summary.md` (3 findings + 1 recommendation),
  `outputs/charts/*.png` (5), `screenshots/dashboard.png` (real capture),
  `data/processed/*` (9 CSVs + `borough_geo.json` + `crashes.sqlite`),
  `data/raw/crashes_sample.json` (500 rows, committed),
  `data/data_source.json`, `requirements.txt` (pinned §14 versions),
  `.gitignore` (only the 3 git-ignored raw files + caches), `pyproject.toml`
  (strict-by-default, unchanged from scaffold).
- Root `CHANGELOG.md`: Day 29 draft entry under "Unreleased".
- Raw-fetch backup (NOT in the repo): `~/workspace/day29_raw_backup/`
  (`crashes.json`, `borough_boundaries.json`, `crashes_synthetic.json` +
  README with md5s) — see "Known gaps" item 5.

## Verified numbers

- **Live fetch (NOT synthetic):** window 2025-12-03 → 2026-12-02,
  `max(crash_date)` 2026-12-02 re-checked at build time; **84,509 rows
  fetched, 84,509 unique `collision_id`s = window count query exactly**
  (provably complete). 183 two-day chunks, 183 queries, 0 repair rounds,
  **45 retries** (transient Socrata 503s), **duration 1,210.3 s (~20 min)**.
- **Cleaning:** 0 rows dropped in every category; rows kept 84,509.
  Missing coordinates **2,570 (3.04%)** = 595 NULL + 1,975 `"0"`
  placeholders; blank borough 2,671 → "Unknown"; unspecified factor 52,945
  (62.65%); blank street name 27,037.
- **Aggregates:** 905 populated cells, **46 hotspots**; top cell (40.755,
  −73.985), 514 crashes, z = 4.963, W 42 ST. Totals: 84,509 crashes, 50,388
  injured, 223 killed. Peak hour 16:00 (5,243); peak day Friday (13,036).
- **Borough geo:** present, tolerance 0.0001, 377,737 bytes, all 5 boroughs.
- **Sizes:** committed `data/` = 864,400 bytes (< 5 MB); largest processed
  file `borough_geo.json` 377,737 bytes; `crashes.sqlite` 90,112 bytes.
- **Tests:** `pytest --cov=src --cov-fail-under=30` → **49 passed**,
  **coverage 56.19%** (threshold 30). Same 49 passed from the repo root
  with the day venv. Coverage figure pinned verbatim in README + CHANGELOG
  + this handoff: **56.19%**.
- **Lint/type:** `black --check src tests` clean; `ruff check src tests`
  clean; `mypy src tests` clean (14 files, strict-by-default).
- **Notebook:** `jupyter nbconvert --execute` exit 0, **0 error cells**;
  also executed exit 0 with 0 error cells from a copy without `data/raw/`.
- **Offline rebuild:** `--offline` reproduces deterministic CSVs
  byte-identical, hotspot z-scores within 0.001, DB content-identical,
  `data_source.json` untouched (covered by test).
- **Streamlit smoke:** port **8502**, HTTP **200** on `/` and on
  `/_stcore/health`; real screenshot `screenshots/dashboard.png`
  (**611,364 bytes, md5 09287dce806cd376e4f9f224ac948d9c**); server killed,
  port 8502 verified free.
- **Orchestrator validate:** **11/11** from inside the day folder
  (`python3 ../agents/orchestrator.py --day 29 validate` — note: the path
  is `../agents/`, not `../../agents/`, because the day folder sits
  directly under the repo root).
- **Hand validation (one metric, by hand):** monthly crash counts summed
  by hand from `monthly_counts.csv`:
  6,874+6,774+6,494+6,763+6,671+7,466+7,451+6,942+6,881+6,990+7,829+6,977+397
  = **84,509**, matching `data_source.json` exactly (also in
  `data/README.md`; the tester re-does this independently for
  `test_report.md`).
- **Venv:** `.venv` (Python 3.12.3) with the §14 pinned versions verified
  installed (pandas 3.1.1, numpy 2.5.5, matplotlib 3.11.2, plotly 7.1.0,
  streamlit 1.67.0, requests 2.34.2, pytest 9.2.0, pytest-cov 7.1.0,
  jupyter 1.1.1, nbformat 5.11.1; dev: ruff 0.17.4, black 26.10.1,
  mypy 2.4.1, playwright 1.65.3).

## Known gaps / defects

1. **Fetch method deviates from the plan's letter (with evidence).**
   The plan's `$limit + $offset + $order=collision_id` paging cannot run:
   an ordered mid-window page times out (> 90 s, curl exit 000) and
   ordered fetches return HTTP 503, while the identical unordered page
   returns 200 in ~8 s; `$order=crash_date` takes ~48 s/page (~70 min).
   Unordered `$offset` paging is unstable: a full 85-page fetch returned
   84,509 rows but only 84,418 unique `collision_id`s (91 lost). The
   pipeline therefore fetches 183 two-day chunks (max 325 crashes/day, so
   ≤ ~650 rows/chunk, one page each), no `$order`, no `$offset`, and
   verifies completeness by unique-`collision_id` count vs the window
   count query (84,509 = 84,509, 0 repair rounds). Documented in
   `data/README.md` and the `fetch_crashes` docstring. Three earlier
   `--live` attempts failed first (two on ordered paging, one on the
   count mismatch) and fell back to synthetic per the plan; the chunked
   run succeeded. The synthetic file from those attempts is archived in
   the backup dir, never used in the final build.
2. **`monthly_counts.csv` has 13 rows, not the plan's 12.** The 12-month
   window (2025-12-03 → 2026-12-02) touches 13 calendar months; Dec 2026
   is a 2-day stub (397 crashes). All 13 are kept so monthly sums equal
   the 84,509 total. Documented in `data/README.md`, README, and the
   `test_aggregate_shapes` docstring. The insights summary compares
   full months only for the quietest month (Feb 2026, 6,494).
3. **Incident-summaries table lacks per-cell injured/killed.** Plan §5.1
   lists them, but the frozen `hotspot_cells.csv` schema (§4) has only
   centre/count/z-score/flag/top-street, and the DB must mirror the CSV
   exactly — so the table shows the six frozen fields. Noted in the README
   limitations. Needs a planner call if per-cell severity is wanted.
4. **Staten Island bbox correction.** The plan's nominal bbox
   (lon −74.05–−73.70) understates the city: Staten Island's west shore
   reaches lon −74.26 (4,424 genuine crashes outside the nominal box,
   3,080 Staten Island). The code uses lat 40.49–40.92, lon −74.26–−73.70
   (`src/geo.py` constants, with comment).
5. **Git-ignored raw files moved out of the day folder.** `validate`
   counts every file under `data/` on disk, including git-ignored ones,
   so the 58 MB `crashes.json` (plus boundaries + synthetic) made it
   10/11. The three files now live at `~/workspace/day29_raw_backup/`
   (md5s in its README). The committed tree is unchanged; `--offline`
   works from the committed aggregates, `--live` regenerates the raw
   fetch, and `--use-cache` needs `crashes.json` copied back first.
   No orchestrator exemption was added (per plan §3.4).
6. **"0" placeholder coordinates (new finding).** Socrata stores `"0"`
   for 1,975 rows with no recorded location; the researcher's probe saw
   only the 595 NULLs. Both are treated as missing (rule C2). The
   combined 2,570 (3.04%) is the verified figure.
7. **Day 25 coverage mismatch (81.02% vs 81.11%) stays open** — not
   touched, per plan §9. Day 28 untouched.

## Tester's first step

In the day venv, re-run `pytest --cov=src --cov-fail-under=30` (expect 49
passed, coverage 56.19%), then do the independent hand-validation of the
total crash count from `monthly_counts.csv` vs `data_source.json` and
record it in `test_report.md`; then the Streamlit smoke on a fresh port
8502+ with a real screenshot. Do NOT re-run a live fetch — the data is
already verified in the tree (the raw full fetch is archived at
`~/workspace/day29_raw_backup/`; `--offline` is the rebuild path).
