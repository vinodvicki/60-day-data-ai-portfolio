# Test report — Day 44 Network Intrusion Detection (2026-12-21)

Stage 4 (Tester), independent verification in the coder venv.
Defects found were reported, not silently fixed by the tester;
optimizer fixes are listed in checkpoint-stage5-optimizer.md.

## Gates (final, after optimizer fixes)

- black + ruff: clean (`src tests`).
- mypy: clean, 13 files (`python -m mypy src tests` from day folder).
- pytest: **26 passed**, coverage **83.40%** (single final figure).
- Notebook: 13 cells executed via nbconvert, 0 error cells.
- Offline rebuild: byte-identical processed CSVs across repeated
  runs and differing `PYTHONHASHSEED` values; `data_source.json`
  untouched by offline mode.
- Streamlit smoke: fresh port 8508, HTTP 200 on `/`, `ok` + HTTP
  200 on `/_stcore/health`, real screenshot captured
  (`screenshots/dashboard.png`, 139,389 bytes, inspected: headline
  metrics, caveat banner and category table rendered), server
  killed, port verified free.
- Charts: all 5 inspected (legible, labelled, log scales stated;
  counts annotated). Data: 16 extract parts each <1 MB, `data/`
  2,734 KB total, raw cache absent.
- Orchestrator: `agents/orchestrator.py --day 44 validate` 11/11.

## Hand validation (from committed CSVs)

From `test_predictions.csv` at threshold 0.379338: TP 1,258,
FP 21, TN 2,370, FN 6. Precision 1258/1279 = 0.983581,
recall 1258/1264 = 0.995253, FPR 21/2391 = 0.008783 — matches
`model_metrics.csv` to <1e-6 (rounding only).

## Defects found by tester (all fixed by optimizer, re-verified)

- D1: ruff 21 findings + mypy 5 errors in coder tree.
- D2: first screenshot was a Streamlit skeleton; dashboard had a
  stray metric from a `cols[2]`/`cols3[2]` typo; chart 02 title and
  app caption quoted ~90% prevalence for the pattern population.
- D3 (serious): offline rebuild was **not** byte-identical —
  split membership and model scores varied run-to-run
  (hash-seed-dependent row order after merge/groupby, plus
  multithreaded BLAS/OpenMP reduction variance). Published numbers
  moved between runs. Fixed by sorting cleaned patterns by
  `source_row` and pinning thread env vars to 1 in the pipeline;
  all docs/charts/notebook/screenshot/tests regenerated to the
  final deterministic numbers and re-verified twice.
- D4: coverage initially 25.86% (pipeline/charts untested);
  added extract round-trip, toy `build_processed`, and chart
  render tests → 83.40%.
