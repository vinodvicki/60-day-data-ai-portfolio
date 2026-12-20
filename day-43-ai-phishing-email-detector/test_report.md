# Day 43 test report (Stage 4 Tester, 2026-12-20)

## Gates (independent re-run in coder venv, Python 3.12.3)
- py_compile OK; black --check 13 files unchanged; ruff clean;
  mypy `src tests` from inside day folder clean (13 files).
- pytest **29 passed**, coverage **78.65%** (609 stmts, 130 miss;
  app.py largest uncovered share, exercised by smoke).
- Offline rebuild byte-identical: sha256 of all 13 processed CSVs
  unchanged after `src/data_pipeline.py --offline` (exit 0).
- Notebook 10 cells, 0 error cells (coder execution verified).
- Streamlit smoke fresh port **8507**: HTTP 200 `/`, `/_stcore/health`
  "ok", real full-page screenshot recaptured (192813 bytes, inspected:
  KPIs PR-AUC 0.9977 / P 0.959 / R 0.979 / FPR 1.11% / threshold 0.470,
  default example score 0.969 PHISHING with token contributions),
  server killed, port 8507 verified free.
- All 5 charts visually inspected, legible, to scale, counts labelled.
- Data caps: largest committed extract 900,237 B (<1 MB); data/ 3.8 MB
  total after cache removal (<5 MB); .gitignore excludes only
  `data/raw/cache_*` + synthetic pattern, not `data/`.

## Hand validation (independent awk over test_predictions.csv)
TP=141 FP=6 TN=535 FN=3; precision 141/147=0.959184,
recall 141/144=0.979167, FPR 6/541=0.011091 — exact match to
model_metrics.csv (diff 0.000000 at 6 dp).

## Defects sent to optimizer
- D1 (docs): README calibration bin counts stale vs
  calibration_bins.csv (0.1–0.2 is 0/179 not 0/176; 0.2–0.3 is 0/25
  not 2/31; 0.7+ is 131/131 not 137/137).
- D2 (docs): README threshold-0.50 FPR stated 0.74%; actual
  5/541=0.92% (model_metrics.csv tfidf_logreg_at_0.50).
- D3 (docs): README coverage placeholder must be pinned to 78.65%
  and pytest 29/29 everywhere (single figure).

No code/data defects. Caveats stand as documented.
