# Checkpoint — Stage 2 Planner (Day 44, 2026-12-21)

## What was produced
- `plan.md`: problem/Q1–Q4, frozen data, pre-registered protocol
  (deny-list, conflict-drop, dedup, stratified 60/20/20 seed 44,
  5 models, winner by validation PR-AUC, threshold = lowest with
  validation FPR ≤1%, sensitivities S1–S5), exact file tree,
  5 charts, success checklist.

## Verified numbers
- Protocol inputs taken from research brief probe (123,117 rows;
  normal 10.16%; rare categories 28/37 rows). No new searches.

## Known gaps / decisions for coder
- Exact processed-CSV list frozen by coder within plan §4; keep
  every file <1 MB and `data/` <5 MB; gzip extract parts mtime=0.
- RandomForest runtime to watch; do not change hyperparameters to
  chase test scores — selection is validation-only.

## Next role's first step
Coder: config + venv, src modules, pipeline live fetch, processed
CSVs, charts, notebook, app, tests, draft README/insights/data docs.
