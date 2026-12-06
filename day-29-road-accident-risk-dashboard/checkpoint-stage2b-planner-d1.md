# Checkpoint — Stage 2b (send-back round): Planner decision on tester defect D1

**Stage:** 2 of 6 — Planner (send-back round). **Date:** 2026-12-06.
**Trigger:** tester defect D1 in `test_report.md` §11 (incident-summaries
table has no per-cell persons injured/killed; plan §5.1 requirement unmet).
**Status:** plan amended; ready to send back to the coder. No code, data,
or test files were changed in this stage.

## Decision: EXTEND the schema — do NOT waive plan §5.1

Add `persons_injured` and `persons_killed` columns to
`hotspot_cells.csv`, and show them in the incident-summaries table.

**Rationale:** plan §5.1 already requires the top-10 incident-summaries
table to show "persons injured/killed in the cell". Waiving it would
weaken the plan's own definition of the roadmap deliverable ("crash
hotspot map with incident summaries") — a safety analyst using the table
could not tell which hotspot cells carry the most severe outcomes.
There is no concrete reason the data cannot support the requirement:
the archived raw fetch at `~/workspace/day29_raw_backup/crashes.json`
carries `number_of_persons_injured` / `number_of_persons_killed` for
every crash, and the tester independently reproduced the window totals
(50,388 injured / 223 killed) from that file. The two columns are
recomputable per cell from the archived raw fetch.

## Files changed (this stage)

- `plan.md` only:
  - Header status line — notes the 2026-12-06 stage 2b amendment.
  - §3.1 hotspot definition — top-10 cells now report persons
    injured/killed in the cell (INTEGER sums over the geocoded crashes
    in the cell, rule C2).
  - §3.1 canonical SQL query 4 — selects `persons_injured`,
    `persons_killed` from `hotspot_cells`.
  - §4 `hotspot_cells.csv` schema — exact column order is now
    `cell_lat, cell_lon, crashes, persons_injured, persons_killed,
    zscore, is_hotspot, top_street`; the two new columns are INTEGER
    sums of `number_of_persons_injured` / `number_of_persons_killed`
    over the geocoded crashes in the cell.
  - §5 `src/data_pipeline.py` — hotspot aggregation sums the per-cell
    severity; the `hotspot_cells` SQLite table mirrors the extended CSV.
  - §5 `tests/test_sql.py` — SQL hotspot cells must match the CSV
    exactly on `persons_injured` / `persons_killed` (z-score still
    within 0.001).
  - §5.1 incident-summaries panel — table columns fixed in order:
    centre lat/lon, crash count, persons injured, persons killed,
    z-score, hotspot flag, most common street.
  - §5.2 notebook §4 — top-10 hotspot cells carry per-cell
    persons injured/killed.
  - §7 insights brief — top-10 hotspot cells list persons
    injured/killed per cell.
  - §8 checklist — incident-summaries item now names the per-cell
    severity columns.
  - §11 item 2 — new integer columns compared exactly in the
    offline-rebuild test; only `zscore` is tolerance-compared.
  - §12 item 9 — full decision record (defect, decision, what changes,
    what does not change, rebuild path).

## What does NOT change

Hotspot rule C1 (z ≥ 2.0 AND ≥ 5 crashes), all thresholds, the 0.01°
grid, the charts, the window (2025-12-03 → 2026-12-02), the other eight
aggregate files, and the DB-mirrors-CSV rule. Tester minor defect D2
(stale `data/` byte total in `data/README.md`) is out of planner scope —
the optimizer fixes that figure; no plan change needed.

## Coder's exact next step

Implement the amended plan, in this order:

1. **`src/data_pipeline.py`** — hotspot aggregation (tester: ~lines
   535–544): sum `number_of_persons_injured` /
   `number_of_persons_killed` per grid cell into the new
   `persons_injured` / `persons_killed` columns of
   `hotspot_cells.csv`, in the §4 exact column order. Recompute from
   the archived raw fetch — restore `crashes.json` from
   `~/workspace/day29_raw_backup/` and run `--use-cache` (or `--live`).
   Do NOT re-fetch live if the cached raw file suffices.
2. **`src/sql_queries.py`** — update `SQL_HOTSPOT_CELLS` to the §3.1
   query 4 column list (adds the two severity columns).
3. **`src/app.py`** — incident-summaries table (tester: lines 266–270)
   and its caption (lines 271–275): show the §5.1 columns in order —
   centre lat/lon, crash count, persons injured, persons killed,
   z-score, hotspot flag, most common street.
4. **`tests/`** — update every test that asserts the
   `hotspot_cells` schema / SQL shape (`test_sql.py`,
   `test_pipeline.py` aggregate-shape assertions, `test_hotspot.py`
   if it asserts columns): new columns present, in §4 order,
   INTEGER, exact match on rebuild.
5. **`notebooks/analysis.ipynb`** — hotspots section (§5.2 item 4):
   show per-cell persons injured/killed for the top-10 cells.
6. **`outputs/insights_summary.md`** — top-10 hotspot list gains
   persons injured/killed per cell (§7).
7. **`README.md`** — update any number that changes (headline totals
   must still be 84,509 crashes / 50,388 injured / 223 killed; the
   README limitations note about the missing per-cell severity is now
   obsolete — remove it).
8. **Re-run the full gate set** before handoff: `black --check`,
   `ruff check`, `mypy src tests`, `pytest --cov=src
   --cov-fail-under=30` (from the day folder AND the repo root),
   `--offline` rebuild (new integer columns byte-exact; z-score
   within 0.001), notebook `nbconvert --execute` exit 0, Streamlit
   smoke on a fresh port 8502+ with a real screenshot, orchestrator
   `validate` 11/11. Then hand off to the tester for re-verification
   of D1 only (plus the standard gates).
