# Checkpoint — Stage 3b (send-back round): Coder fix for tester defect D1 (+ minor D2)

**Stage:** 3 of 6 — Coder (send-back round). **Date:** 2026-12-06.
**Trigger:** planner stage 2b decision (`checkpoint-stage2b-planner-d1.md`) on tester
defect D1 in `test_report.md` §11 (incident-summaries table had no per-cell persons
injured/killed; plan §5.1 unmet). **Status:** D1 fixed per the amended plan; D2 fixed;
full gate set green; handed off to the tester for re-verification. No code, data, or
test files outside the D1/D2 scope were changed. No push to GitHub.

## Decision implemented: EXTEND the schema (planner stage 2b)

`hotspot_cells.csv` gained `persons_injured` and `persons_killed` (INTEGER sums of
`number_of_persons_injured` / `number_of_persons_killed` over the geocoded crashes in
the cell, rule C2), in the §4 exact column order
`cell_lat, cell_lon, crashes, persons_injured, persons_killed, zscore, is_hotspot, top_street`.
The incident-summaries table, the §3.1 query 4, the notebook, and the insights top-10
list now show them. Recomputed via `--use-cache` from the archived raw fetch
(`~/workspace/day29_raw_backup/crashes.json`, md5-verified) — no live re-fetch.

## Files changed (this stage)

- `src/data_pipeline.py` — hotspot aggregation (lines 531–561), SQL-vs-CSV verification
  (lines 723–724, exact integer comparison), insights top-10 lines (lines 905–910).
- `src/sql_queries.py` — `SQL_HOTSPOT_CELLS` (lines 29–33) is now plan §3.1 query 4.
- `src/app.py` — incident-summaries table + caption (lines 266–284), §5.1 column order.
- `tests/test_sql.py` — frozen schema + exact integer assertions (lines 40–48, 135–136).
- `tests/test_pipeline.py` — column-order/integer shape assertions (lines 160–170),
  exact severity comparison in the offline-rebuild test (lines 280–282).
- `notebooks/analysis.ipynb` — cells 10, 16, 18 (explicit §5.1 columns, exact SQL
  assertions, top-cell severity in finding 1).
- `outputs/insights_summary.md` — regenerated; top-10 list gains per-cell severity.
- `data/processed/hotspot_cells.csv`, `data/processed/crashes.sqlite` — regenerated
  with the two new columns. All other processed files byte-identical.
- `README.md` — obsolete limitations note about missing per-cell severity removed;
  coverage 56.19% → **56.31%** (line 146).
- `data/README.md` — D2: committed `data/` total corrected to **869,366 bytes**
  (lines 49, 51; processed 511,933 + sample 347,290 + `data_source.json` 2,035 +
  README 8,108; re-measured after the edit).
- `../CHANGELOG.md` — Day 29 entry coverage figure 56.19% → **56.31%** (line 16).
- `screenshots/dashboard.png` — fresh real capture on port 8504 (618,374 bytes,
  md5 `30a7da7517f972080d913b220268674e`; not byte-identical to the previous capture,
  as expected — the table gained two columns).

## What did NOT change

Hotspot rule C1, thresholds, the 0.01° grid, the window, the charts, the other eight
aggregate files, and the DB-mirrors-CSV rule. Headline totals 84,509 / 50,388 / 223;
905 populated cells, 46 hotspots; top cell (40.755, −73.985), 514 crashes, z = 4.963.
`data_source.json` byte-identical (fetch mode still `"live"`). The restored raw files
were removed from `data/raw/` after the rebuild; only `crashes_sample.json` remains.

## Verified numbers

- `black --check`, `ruff check`, `mypy src tests` — all clean.
- `pytest --cov=src --cov-fail-under=30` — **49 passed, coverage 56.31%**, from the
  day folder and from the repo root (identical figure). Coverage moved from 56.19%;
  pinned verbatim in README, CHANGELOG, and `coder_handoff_3b.md`.
- `--offline` rebuild — exit 0; all 17 checked files byte-identical;
  `data_source.json` untouched.
- Notebook `nbconvert --execute` — exit 0, 19 cells, 0 errors; same from a copy
  without `data/raw/`.
- Hand-validation (independent, raw backup, pipeline-exact binning): top cell
  **514 crashes, 267 injured, 0 killed — exact match**. All-cell severity sums
  49,151 injured / 207 killed = geocoded raw totals exactly.
- Streamlit smoke, port **8504**: HTTP 200 on `/` and `/_stcore/health`; screenshot
  618,374 bytes, md5 `30a7da7517f972080d913b220268674e`; server killed, port free.
- Orchestrator `validate` — **11/11 checks passed**.

## Open items / notes for the tester

- First full pytest run failed `test_offline_rebuild_reproduces_processed_files` once;
  it then passed 4 consecutive times with no code change in between (see
  `coder_handoff_3b.md` "Known gaps"). Unreproduced transient — watch for a recurrence
  and capture the assertion/stderr if it happens.
- `coder_handoff.md` (original stage-3 record) still carries the stale 864,400-byte
  figure on line 54; intentionally left as a historical record — the correct figure
  is 869,366 in `data/README.md:51` and `coder_handoff_3b.md`.
- Streamlit server log again shows the environment `inotify watch limit reached`
  warning (same as the tester recorded); not a code defect.
- Tester's first step: re-verify D1 (top-10 rows, especially 514 / 267 / 0) and D2
  (re-measure `data/` = 869,366 bytes), then re-run pytest (49 passed, 56.31%) and
  the smoke test on a fresh port (8505+).
