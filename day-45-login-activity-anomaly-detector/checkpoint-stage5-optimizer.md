# Checkpoint — Stage 5 Optimizer (Day 45, 2026-12-22)

## What was produced
- Fixes for tester D1–D3, no model/threshold/data/result change:
  D1 unused `row` in `tests/test_pipeline.py` now supplies exact
  TP/FN/FP/TN counts; D2 calibrated-vs-raw logistic PR-AUC
  disclosure (0.822837 calibrated / 0.824251 raw, logit-clipping
  ties, 6-dp-score AP 0.823369) in README, insights, methods doc
  and notebook cell; D3 README embeds `screenshots/dashboard.png`,
  chart 03 budget labels staggered in `src/make_charts.py` and
  regenerated (99,465 B, deterministic, inspected), screenshot-size
  assertion added inside existing smoke test (count stays 33).
  Insights error-cases wording corrected (50 sampled FP + all
  25 FN). `test_report.md` updated with optimizer resolution.
- Stage only: no push, no root README/CHANGELOG edit (publisher).

## Verified numbers
- Final: HistGradientBoosting, threshold 0.040582, test TP349
  FP174 TN16551 FN25, precision 0.667304, recall 0.933155, FPR
  0.010404, PR-AUC 0.944028; T3 61/84, S1 491/507, S2
  0.626/0.858, S3 0.707/0.921 (tester figures verbatim, unchanged).
- Gates re-run: ruff clean, black clean (14 files), mypy clean
  (14 files), pytest 33/33, coverage 77.03% (single figure
  everywhere), notebook 19 cells 0 errors (temp-copy execute),
  offline/regeneration byte-identical (all 32 `data/` SHA-256
  unchanged across the session), orchestrator validate 11/11,
  data/ 2,639 KB, largest file 657,836 B < 1 MB, screenshot
  355,935 B referenced in README and present.

## Known gaps / decisions for publisher
- Remaining defects: none. Publisher owns root README Day 45 row
  (Done, publisher date; 46–60 Planned) + CHANGELOG section above
  Day 44, diffing against live before upload.

## Next role's first step
Publisher/reviewer: frozen-tree check (every README reference,
incl. embedded screenshot and regenerated chart 03), staged
groups + manifests, publisher_handoff.md, day-log entry.
