# Checkpoint — Stage 3 Coder (Day 50, 2026-12-27)

Produced: `src/` (features, metrics, model, data_pipeline,
make_charts, app), `tests/` (8 files incl. leakage guard),
`data/raw/c2k_data_comma.csv.gz` (303,166 B class; exact in
data_source.json), 14 processed tables, 5 charts,
`screenshots/dashboard.png` (251,789 B, 1400×2200, port 8505 smoke:
HTTP 200 `/` + `/_stcore/health`, server killed, port free),
notebook (11 cells, 0 errors), README/insights/methods/data README.
Verified: black/ruff/mypy clean (15 files); pipeline fetch +
offline rebuild; primary random forest test PR-AUC 0.564
[0.506, 0.628], precision@10% 59/79 = 0.747; preliminary pytest
27 passed + 1 bootstrap-CI defect (CI 1.0000000002 > 1) fixed by
clipping in `src/metrics.py`, test_metrics re-run 7 passed;
preliminary coverage 86.87%.
Known gaps: full pytest re-run owed by tester; primary selection
changed to CV PR-AUC (RF 0.585) after single-validation selection
picked HGB — documented in methods.
Next role first step: tester independent full gates (pytest+coverage,
offline hash-seed proof, notebook, smoke record, hand validation).
