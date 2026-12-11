# Checkpoint — Stage 4 (Tester) — Day 34 Hotel Revenue Performance Dashboard

**Stage:** 4 of 6 — Tester
**Date:** 2026-12-11
**Status:** CONDITIONAL PASS — all numeric/functional gates reproduced
exactly; chart-content deviations from plan §6 + one wrong byte total
to fix or explicitly accept (see `test_report.md` Defects 1–5).

## What was produced

- `test_report.md` — full verified results, hand validation, defects.
- `checkpoint-stage4-tester.md` — this file.
- `screenshots/dashboard.png` — replaced with tester smoke capture per
  plan §7: 1,578,208 B md5 `a3a96af75240d391aed9623ce2a890ac` →
  **1,386,702 B md5 `46ee272264e222a446058decd6faa61a`** (1440×9200).
- No code edited, nothing installed; coder's `.venv` used (Python 3.12.3).

## Verified numbers (exact)

- pytest **42 passed, coverage 78.36%** (`--cov=src --cov-fail-under=30`),
  twice (48.28s / 48.36s) — deterministic; then orchestrator validate
  **11/11** from inside the day folder (CI sequence).
- `py_compile` OK; black clean (11 files); ruff clean; mypy `src tests`
  inside day folder: Success, 11 files.
- Offline rebuild byte-identical: 15 processed CSVs + `data_source.json`
  md5 all OK before/after `--offline`; raw `hotels.csv` absent.
- Notebook nbconvert exit 0, 20 cells, 0 errors; copy without data
  fails clearly with FileNotFoundError.
- Streamlit smoke fresh port **8503**: `/` 200, `/_stcore/health` 200
  "ok", real screenshot viewed (honesty banner, KPI tiles, scenario
  190 rooms → 79.0% / 75.30), server killed, port verified free.
  Log: no app errors (one env inotify watcher traceback + 
  `use_container_width` deprecations, Defect 5).
- Hand validation (awk over slim parts): anchors 119,390 / 44,224
  (37.0%) / 75,166 / 43,017 / 1,207 exact; Resort 2016-08-01–07
  occupied **1,269**, eligible 1,269, revenue **227,648.97**, ADR
  **179.39** — diff vs `daily_night_kpis.csv` = 0. References
  recomputed: Resort **183.0**, City **224.0** (762 days).
- Headline spot-check vs `kpi_summary.csv`: Resort 119,887 RN, ADR
  97.60, cancel 27.8%; City 135,153 RN, ADR 107.92, cancel 41.7% —
  exact. All 5 charts viewed, legible. Frozen references: 0 missing.
  53 files (52 planned + coder checkpoint). Largest data file
  655,550 B; `data/` 1,667,920 B. No observed occupancy/RevPAR,
  currency-symbol, or causal claims in shipped surfaces; KPI
  definitions present.

## Known gaps / defects

1. Chart 02 (`src/make_charts.py:96`) lacks §6 Canceled/No-Show split +
   cancelled room-nights (shows lead-time panel instead).
2. Chart 03 (`src/make_charts.py:175`) shows booking share only; §6
   also requires room-night/revenue shares + cancellation rate by
   segment/channel with n.
3. Chart 04 (`src/make_charts.py:227`) lacks §6 occupancy-index series
   by weekday (reference in titles only).
4. `data/` total published as 1,661,441 B (`README.md:126`,
   `data/README.md:116`); measured **1,667,920 B** (diff = data/README
   6,479 B). Caps still met.
5. `use_container_width` deprecation (`src/app.py:206,227,238,248,303,330`)
   — non-blocking on pinned streamlit 1.67.0; switch to
   `width="stretch"`.

## Next role's first step (Optimizer, stage 5)

Fix Defects 1–4 (or record explicit plan deviation for 1–3), apply
Defect 5, regenerate charts/screenshot if charts change, then re-run
pytest (expect 42 passed, 78.36% unless chart code changes coverage)
+ mypy + orchestrator validate 11/11 before publisher frozen-tree check.

> Optimizer note (stage 5, 2026-12-11): Defects 1–5 fixed; final
> **42 passed, coverage 79.67%** (supersedes 78.36% above), validate
> 11/11, screenshot 1,696,062 B md5
> `deb79475d4239461480764244679ed5a`. See
> `checkpoint-stage5-optimizer.md`.
