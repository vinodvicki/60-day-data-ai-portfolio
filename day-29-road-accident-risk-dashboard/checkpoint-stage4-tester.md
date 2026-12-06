# Checkpoint — Stage 4: Tester (Day 29)

- **Stage:** 4 of 6 — Tester
- **Day:** 29 — Road Accident Risk Dashboard
- **Date:** 2026-12-06
- **Gate result:** NOT FULLY PASS — one specific defect (D1) blocks full
  sign-off; every other gate verified green (see below).

## Files changed

- `test_report.md` (new) — full verified results, smoke-gate record,
  hand-validation, chart legibility verdict, incident-summaries verdict,
  defect list D1–D2.
- `screenshots/dashboard.png` — overwritten with a fresh real capture on
  port 8503; byte-identical to the coder's file (611,364 bytes,
  md5 09287dce806cd376e4f9f224ac948d9c).
- `checkpoint-stage4-tester.md` (this file, new).
- No source, test, data, chart or doc file was edited.

## Verified numbers

- py_compile exit 0; black exit 0 (14 files unchanged); ruff exit 0;
  mypy exit 0 (14 source files, no issues).
- pytest: **49 passed, coverage 56.19%** (threshold 30), exit 0 — from
  the day folder AND from the repo root (identical figure). Coder's
  claim confirmed exactly.
- Offline pipeline: exit 0; all 12 data files (9 CSVs +
  `borough_geo.json` + `crashes.sqlite` + `data_source.json`)
  byte-identical after rebuild; `data_source.json` unchanged
  (`fetch.mode` still `"live"`, `synthetic: false`).
- Streamlit smoke, fresh port **8503**: HTTP **200** on `/` and on
  `/_stcore/health`; real screenshot 611,364 bytes, md5
  09287dce806cd376e4f9f224ac948d9c (byte-identical to coder's); server
  killed, port 8503 verified free.
- Hand-validation (independent): monthly counts sum to **84,509** =
  `data_source.json` total, diff 0. Cross-checks: dow/hourly/borough
  totals all 84,509; injured 50,388; killed 223.
- Headline figures verified against the committed CSVs: 84,509 total,
  50,388 injured, 223 killed, 905 cells, 46 hotspots, top cell
  (40.755, −73.985) 514 crashes z = 4.963 W 42 ST, peak hour 16:00
  (5,243), peak day Friday (13,036). All exact.
- Notebook: nbconvert exit 0, 19 cells, 0 error cells, from a copy
  without `data/raw/`.
- Orchestrator validate: **11/11** from inside the day folder.
- Independent raw-fetch cross-check (read-only, from
  `~/workspace/day29_raw_backup/crashes.json`): 84,509 rows, injured
  50,388, killed 223, missing coordinates 2,570 (595 NULL + 1,975
  `"0"`), blank borough 2,671 — all match the committed aggregates.
- Charts: all 5 legible, drawn to scale, no truncation/overlap that
  breaks readability; README embeds all 5 + the dashboard preview.

## Defects (see test_report.md §11 for full detail)

- **D1 — SPECIFIC DEFECT (blocking):** the incident-summaries table
  (`src/app.py` lines 266–270) shows only centre / crashes / z-score /
  flag / top street — no per-cell persons injured/killed, which plan
  §5.1 explicitly requires ("persons injured/killed in the cell").
  Root cause is the frozen `hotspot_cells.csv` schema (plan §4) having
  no severity columns. Needs a planner call: extend the schema and
  rebuild, or explicitly waive §5.1 in the plan. Send back to the
  coder/planner; do not silently drop the requirement.
- **D2 — Minor:** `data/README.md` line 51 states the committed
  `data/` total as 864,400 bytes; measured actual is **864,845 bytes**
  (README itself is 8,108 bytes). Still well under 5 MB; optimizer can
  correct the figure.
- Coder deviations judged **acceptable**: 183 two-day chunk fetch (plan
  paging evidenced unworkable; completeness verified 84,509 = 84,509),
  13-row monthly table (Dec 2026 2-day stub), Staten Island bbox
  correction to lon −74.26, 1,975 `"0"` coordinates treated as missing,
  raw files archived at `~/workspace/day29_raw_backup/` (not in the day
  folder, not needed for offline run or validate).

## Next role's first step (Optimizer)

Send D1 back for a planner decision (extend `hotspot_cells.csv` with
per-cell injured/killed, or record an explicit §5.1 waiver), fix the
D2 figure (864,400 → 864,845 in `data/README.md`), then re-run pytest
(with coverage) and `mypy` after any change. Do not re-run a live fetch.
