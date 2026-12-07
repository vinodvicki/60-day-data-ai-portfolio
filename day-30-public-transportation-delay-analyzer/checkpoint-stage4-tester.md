# Checkpoint — Stage 4 (Tester): Day 30 Public Transportation Delay Analyzer

**Stage:** 4 of 6 — TESTER. **Date:** 2026-12-07. **Status:** COMPLETE —
**FULL PASS, no defects.** Handoff to stage 5 (Optimizer).

## What was verified (no code edited)

- `py_compile` on `src/*.py`: exit 0.
- **pytest: 29 passed, coverage 60.69%** (threshold 30) — exact match to the
  coder's pinned figure; README.md line 169 also says 60.69%.
- `black --check src tests`, `ruff check src tests`, `mypy src tests`:
  all clean, exit 0 (11 files).
- **Offline pipeline:** `python src/data_pipeline.py --offline` exit 0
  (2,593 rows, 2,231 with delay); all 5 processed CSVs byte-identical,
  SQLite content-identical, `data_source.json` hash unchanged.
- **Streamlit smoke (mandatory gate):** fresh port **8503**,
  `GET /` → **200**, `GET /_stcore/health` → **200**; Playwright tall
  viewport 1440×7000 capture to `screenshots/dashboard.png`
  (**647,977 bytes, md5 `44cfbfd34f47f72655c2b7592313525b`** — coder's file
  was 647,977 bytes, md5 `f4a1c64f2bc103c836360d707d4ef8a4`; only 10 of
  10,080,000 pixels differ, content identical); server killed, port 8503
  verified free. All dashboard sections render.
- **Notebook:** `nbconvert --execute` exit 0, 13 cells, **0 error cells**;
  copy outside the project fails with the clear FileNotFoundError (Day 1
  lesson e) as expected.
- **Orchestrator validate: 11/11** from inside the day folder.
- **Manual validation:** Orange on-time recomputed from
  `data/processed/predictions.csv`: **892/905 = 98.5635%, diff 0.000000 pp**.
  Spot-checks: Red mean 40.0866 min / median 40.3167 min / n=846 (exact);
  overall on-time 48.27%, mean +16.78 min (exact); reliability-score
  formula recomputed for all 4 routes within ±0.005 (rounding only).
- **Charts:** all 4 PNGs opened — to scale, legible, no clipping.
- **Frozen tree:** README.md embeds all 4 charts + dashboard screenshot;
  every referenced file exists on disk (the only absent reference is the
  conditional synthetic-fallback filename, correctly absent).

## Coder caveats — verdicts

- (a) No synthetic data remains: **confirmed** (`synthetic: false`, no
  `*_synthetic.json`, 0 synthetic-pattern stop names, 101 real stop names).
- (b) Fallback triggers on stops-fetch failure: **confirmed present, does
  not affect committed data** (live data, byte-identical offline rebuild).
- (c) Trimmed raw snapshots: **verified lossless** (offline rebuild
  byte-identical).
- (d) pd.concat sparse-index fix: regression test
  `tests/test_pipeline.py:188` exists and **passes** (1 passed, 0.11 s).
- (e) Red +40 min: **internally consistent** (mean 40.087, median 40.317,
  p90 47.292, 97.99% late); limitation stated in insights + dashboard.

## Observations for the optimizer (minor, non-blocking)

- **OBS-1:** Wide dashboard tables overflow horizontally at 1440 px
  (rightmost columns need horizontal scroll; data present).
- **OBS-2:** Server log has one watchdog `inotify watch limit reached`
  traceback (VM resource limit, not an app error) and repeated
  `use_container_width` deprecation warnings — suggest switching to
  `width='stretch'` in `src/app.py`.
- **OBS-3:** Chart 03's 11:00 on-time marker sits on the top axis edge;
  chart 04's downtown labels crowd slightly. Both still readable.

## Files changed by this stage

- `test_report.md` (new)
- `checkpoint-stage4-tester.md` (new)
- `screenshots/dashboard.png` (re-captured by the tester on port 8503)

## Next role's first step (Optimizer)

Take the verified tree as-is; fix only the three minor observations above
if you judge them worth it (OBS-2's `width='stretch'` is the only code
touch suggested), re-run pytest + mypy after any change, and re-verify
`screenshots/dashboard.png` exists before handoff to the publisher.
