# Checkpoint — Stage 4b (re-verification round): Tester sign-off on coder fix for defect D1 (+ minor D2)

**Stage:** 4 of 6 — Tester (re-verification round). **Date:** 2026-12-06.
**Trigger:** coder stage 3b handoff (`coder_handoff_3b.md` /
`checkpoint-stage3b-coder-d1.md`) fixing tester defect D1 (incident-summaries
table lacked per-cell persons injured/killed, plan §5.1) and minor defect D2
(stale committed `data/` total in `data/README.md`).
**Status:** D1 PASS, D2 PASS — full sign-off. No new defect found. Handed
off to the optimizer. No push to GitHub.

## Gate result: FULL PASS

- **D1 — PASS.** `hotspot_cells.csv` now carries `persons_injured` /
  `persons_killed` (INTEGER) in the exact §4 8-column order
  (`cell_lat, cell_lon, crashes, persons_injured, persons_killed,
  zscore, is_hotspot, top_street`); `src/app.py` lines 266–284 select
  the §5.1 columns in order; the SQLite mirror, §3.1 query 4, notebook
  and insights top-10 all carry them. Independently hand-validated
  from the raw backup (`~/workspace/day29_raw_backup/crashes.json`):
  top cell (40.755, −73.985, W 42 ST) = **514 crashes / 267 injured /
  0 killed — exact match**; all 905 recomputed cells match the
  committed CSV with **0 mismatches**; all-cell severity sums
  49,151 injured / 207 killed = geocoded raw totals exactly; headline
  totals unchanged (84,509 / 50,388 / 223). The naive-interval
  515/268 difference is explained by the frozen-grid floor binning
  (one crash at lat exactly 40.75 bins into cell 40.745) — confirmed,
  not a counting error.
- **D2 — PASS.** Committed `data/` re-measured at **869,366 bytes**;
  `data/README.md:51` states 869,366 (processed 511,933 + sample
  347,290 + `data_source.json` 2,035 + README 8,108). Self-consistent.

## Files changed (this stage — tester only)

- `test_report.md` — new §4b re-verification section appended (stage-4
  section untouched).
- `checkpoint-stage4b-tester-d1.md` (this file, new).
- `screenshots/dashboard.png` — fresh real capture on port 8505;
  byte-identical to the coder's file (618,374 bytes, md5
  `30a7da7517f972080d913b220268674e`).
- No source, test, data, chart or doc file was edited.

## Verified numbers

- `compileall`, `black --check`, `ruff check`, `mypy src tests` — all
  clean (14 files).
- `pytest --cov=src --cov-fail-under=30` — **49 passed, coverage
  56.31%** (888 stmts, 388 missed), from the day folder (twice:
  68.30 s and 41.72 s) and from the repo root (42.95 s) — identical
  figure. Pinned verbatim in `README.md:146`, `../CHANGELOG.md:16`,
  `coder_handoff_3b.md`, `checkpoint-stage3b-coder-d1.md`.
- `--offline` rebuild — exit 0; all 18 checked files byte-identical
  (9 CSVs + `borough_geo.json` + `crashes.sqlite` +
  `data_source.json` + `insights_summary.md` + 5 charts).
  `data_source.json` md5 `3d390f7aea70d3a24ee761a557fbcc9a`, mode still
  `"live"`, synthetic `false`.
- Notebook `nbconvert --execute` — exit 0, 19 cells, 0 errors.
- Streamlit smoke, port **8505**: HTTP 200 on `/` and
  `/_stcore/health`; screenshot 618,374 bytes, md5
  `30a7da7517f972080d913b220268674e`; table visibly shows all eight
  §5.1 columns in order, legible, no truncation; server killed, port
  8505 verified free.
- Orchestrator `validate` — **11/11 checks passed** (data/ = 869 KB;
  pytest 49 passed in 37.61 s inside validate).

## Notes for the optimizer

- The coder's unreproduced transient pytest failure
  (`test_offline_rebuild_reproduces_processed_files`, once, cause not
  captured) did **not** recur in three full pytest runs this round —
  treat as closed unless it reappears.
- Stale figures `56.19%` and `864,400` bytes still appear only in
  historical stage records (`coder_handoff.md`,
  `checkpoint-stage3-coder.md`, the stage-4 section of
  `test_report.md`, `checkpoint-stage4-tester.md`) — intentionally
  not rewritten; the live figures are 56.31% and 869,366 bytes.
  Full flag list is in `test_report.md` §4b.2 / §4b.4.
- Standing notes carried forward unchanged: O1 chart-01 label
  crowding (cosmetic), O2 inotify warning (environment), O3 "unknown
  factor" wording nuance, O4 borough-table horizontal scroll. Day 25
  coverage mismatch (81.02% vs 81.11%) remains open, per plan §9.
- No unexpected file changes beyond the D1/D2 scope (checked by
  mtime; no git repo in this workspace copy). `plan.md` 15:57 mtime
  is the planner's own stage-2b amendment.
- Optimizer's first step: proceed with the release-ready pass on the
  verified tree; no send-back needed.
