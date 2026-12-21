# Checkpoint — Stage 5 Optimizer (Day 44, 2026-12-21)

## What was produced
- Fixes for tester D1–D4: ruff/black/mypy clean; dashboard metric
  typo + prevalence wording; chart 02 title; determinism
  (`source_row` sort in `clean_frame`, single-thread env pinning
  in `data_pipeline.py`); coverage tests (extract round-trip, toy
  build, chart renders) → 83.40%.
- Regenerated after determinism fix: processed CSVs (final),
  5 charts, notebook (13 cells, 0 errors), screenshot, and every
  published number in README/insights/docs/tests/data_source.json.
- Root README Day 44 row + headline, CHANGELOG Day 44 section
  (local copies were synced to Day 43 live state; parent diffs
  against live before upload).

## Verified numbers
- Final: HistGradientBoosting, threshold 0.379338, test TP1258
  FP21 TN2370 FN6, precision 0.984, recall 0.995, FPR 0.88%,
  PR-AUC 0.99962, ECE 0.0032; pytest 26/26, coverage 83.40%
  (single figure everywhere); validate 11/11; offline
  byte-identical; data/ 2,734 KB, largest file <1 MB.

## Known gaps / decisions for publisher
- Staging only: parent uploads browser route, binaries first,
  confirms live head 84bec55 and diffs root README/CHANGELOG.

## Next role's first step
Publisher/reviewer: frozen-tree check, staged groups + manifests
in ~/workspace/day-44-push/, publisher_handoff.md, day-log entry.
