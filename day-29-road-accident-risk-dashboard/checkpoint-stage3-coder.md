# Checkpoint — Stage 3: Coder (Day 29)

- **Stage:** 3 of 6 — Coder
- **Day:** 29 — Road Accident Risk Dashboard
- **Date:** 2026-12-06
- **Gate result:** PASS — all coder gates green (see below).

## Files changed

- `src/data_pipeline.py` (new) — chunked live fetch, cleaning, aggregates,
  SQLite, SQL verification, borough GeoJSON, `data_source.json`, charts +
  insights regeneration; `--live | --offline | --use-cache`; synthetic
  fallback (seed 42).
- `src/geo.py`, `src/hotspot.py`, `src/sql_queries.py`, `src/make_charts.py`,
  `src/app.py` (new) — per plan §5.
- `tests/conftest.py`, `tests/test_pipeline.py`, `tests/test_geo.py`,
  `tests/test_hotspot.py`, `tests/test_sql.py`, `tests/test_make_charts.py`,
  `tests/test_smoke.py` (new) — 49 tests.
- `notebooks/analysis.ipynb` (new) — 19 cells, processed CSVs + SQLite +
  `borough_geo.json` only.
- `README.md`, `data/README.md`, `outputs/insights_summary.md` (drafts
  filled in), `outputs/charts/*.png` (5), `screenshots/dashboard.png`.
- `data/processed/*` (9 CSVs + `borough_geo.json` + `crashes.sqlite`),
  `data/raw/crashes_sample.json`, `data/data_source.json`.
- `requirements.txt` (pinned §14 versions; stale Day 1 versions fixed),
  `.gitignore` (3 git-ignored raw files + `.ruff_cache/`).
- Root `CHANGELOG.md` — Day 29 draft entry under "Unreleased".
- `coder_handoff.md` — this stage's handoff report.

## Verified numbers

- Live fetch: 84,509 crashes (2025-12-03 → 2026-12-02), 84,509 unique
  `collision_id`s = window count query; 183 chunks, 45 retries, 1,210.3 s.
- Cleaning: 0 dropped; 2,570 missing coordinates (595 NULL + 1,975 `"0"`);
  2,671 blank borough; 52,945 unspecified factor (62.65%).
- 905 populated cells, 46 hotspots; top cell W 42 ST, 514 crashes, z = 4.963.
- Tests: 49 passed, coverage **56.19%** (threshold 30), also from repo root.
- black + ruff + mypy clean; notebook nbconvert exit 0, 0 error cells
  (also from a copy without `data/raw/`); Streamlit smoke port 8502,
  HTTP 200 on `/` and `/_stcore/health`, real screenshot 611,364 bytes,
  server killed, port free; orchestrator validate **11/11**.
- Hand validation: monthly counts sum by hand to 84,509 = `data_source.json`.

## Decisions made by the coder (documented, not in the plan)

- Fetch in 183 two-day chunks instead of the plan's `$order` paging
  (ordered paging times out / 503s; unordered `$offset` paging loses 91
  rows — evidence in `data/README.md`).
- `(0, 0)` placeholder coordinates treated as missing (1,975 rows).
- `monthly_counts.csv` keeps 13 calendar months (window touches 13).
- Corrected NYC bbox west edge to lon −74.26 (Staten Island).
- Git-ignored raw files archived at `~/workspace/day29_raw_backup/` so
  `validate` counts only committed files (11/11); no orchestrator
  exemption added.

## Known gaps / defects

See `coder_handoff.md` items 1–7: the fetch deviation, the 13-row monthly
table, the incident-summaries table lacking per-cell injured/killed
(plan §5.1 vs §4 tension), the bbox correction, the raw-file archive, the
`"0"` placeholder finding, and the still-open Day 25 coverage mismatch.

## Next role's first step (Tester)

Re-run `pytest --cov=src --cov-fail-under=30` in the day venv (expect 49
passed, 56.19%), then independently hand-validate the total crash count
from `monthly_counts.csv` vs `data_source.json` and record it in
`test_report.md`. Do not re-run a live fetch.
