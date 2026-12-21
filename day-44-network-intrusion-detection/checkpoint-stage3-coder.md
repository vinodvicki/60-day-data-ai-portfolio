# Checkpoint — Stage 3 Coder (Day 44, 2026-12-21)

## What was produced
- Config (Day 43 pins verbatim), venv, `src/` (features, model,
  data_pipeline, make_charts, app), live fetch + extract (16 gzip
  parts) + 12 processed CSVs, 5 charts, executed notebook
  (13 cells, 0 errors), README/insights/docs/data README, tests.
- Plan amendment §9 recorded: distinct-pattern primary population
  (104,244 duplicates; DOS 94,659 flows = 57 patterns),
  row-weighted sensitivity, 8,000-row extract parts.

## Verified numbers
- Winner HistGradientBoosting, validation PR-AUC 0.999270,
  threshold 0.379338 (validation FPR 0.96%); test TP1258 FP21
  TN2370 FN6, precision 0.984, recall 0.995, FPR 0.88%,
  PR-AUC 0.99962, ECE 0.0032 (final after tester determinism fix). Offline rebuild byte-identical
  (coder run). Cache deleted; data/ 2.73 MB.

## Known gaps / decisions for tester
- Independent gates still owed: black/ruff/mypy, pytest+coverage,
  Streamlit smoke + real screenshot, hand validation, chart
  inspection. Coverage figure not yet final — docs must carry the
  single final figure once measured.

## Next role's first step
Tester: run all gates in the coder venv, report defects, do not
edit code to make tests pass.
