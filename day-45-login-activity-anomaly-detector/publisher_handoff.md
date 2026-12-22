# Publisher handoff — Day 45 (2026-12-22, STAGING ONLY)

Repo: `vinodvicki/60-day-data-ai-portfolio`, branch `main`. NOT pushed
by Stage 6; parent uploads via browser route, one commit per numbered
group in order, binaries first, repo-relative paths preserved. Staged
copies at `~/workspace/day-45-push/` (group dirs + `PUSH_PLAN.md`,
`browser-upload-list.txt`, `push-state.json`, `manifest.json`,
root-new README+CHANGELOG copies, `upload/` copies); staging dir
itself is NOT uploaded. Groups 03–04 are modified existing root
files — replace in place; all others new. Before uploading, parent
must confirm live head is Day 44 final commit **716491c** (verify
full SHA live) and diff local root README/CHANGELOG against live
(local was synced to Day 44 Done 2026-12-21 / 45–60 Planned before
Day 45 edits), then verify live Day 45 page renders + CI.

**Total: 13 groups, 73 files (71 day files + root README +
CHANGELOG), 3,995,092 bytes.** Every file < 1 MB (largest:
`day-45-login-activity-anomaly-detector/data/processed/test_predictions.csv.gz`, 657,836 B).

## Frozen-tree check (PASS)

Day README references all present: `screenshots/dashboard.png`
(355,935 B, embedded), `src/data_pipeline.py`, `data/data_source.json`,
`data/README.md`, 5 charts in `outputs/charts/`
(`01_event_composition.png`, `02_pr_curves.png`,
`03_threshold_tradeoff.png`, `04_type_recall_archetype_fpr.png`,
`05_calibration.png`), `docs/methods_and_caveats.md`,
`outputs/insights_summary.md`, `notebooks/analysis.ipynb`, `LICENSE`.
Data README raw references all present (login events parts 1–6, login
labels parts 1–6, `s1_events.csv.gz`, `s1_labels.csv.gz` — 14 gzip
parts) and processed references all present (16 files incl. gzipped
validation/test predictions); S2 raw is regenerated in-memory, not
committed, by design. No `.venv/`, caches, `.coverage`, `__pycache__`
in upload set; `.gitignore` does not exclude `data/`; both
requirements pinned `==`; committed `data/` 2,638,640 B (<5 MB);
every staged file <1 MB.

## Gates

- Orchestrator `--day 45 validate`: **11/11** (optimizer Stage 5,
  pytest 33 passed inside validate; publisher did not re-run it —
  tester and optimizer both already ran the full suite, ~4 min).
- Tester/optimizer: pytest 33 passed, coverage 77.03% single figure
  (identical in day README, `test_report.md`, root README and
  CHANGELOG; `plan.md` quotes only the 75% gate, no figure);
  black/ruff/mypy clean (14 files, after optimizer fixed tester
  D1 ruff F841); notebook 19 cells 0 errors; offline rebuild
  byte-identical (all 32 `data/` files, hash-seed proof); Streamlit
  smoke port 8503 HTTP 200 `/` + `/_stcore/health`, screenshot
  355,935 B inspected, port freed; hand validation P/R/FPR exact
  (349/523, 349/374, 174/16,725).
- Optimizer fixed tester D1–D3 (ruff, calibrated-vs-raw logistic
  PR-AUC disclosure 0.822837/0.824251, screenshot embed + chart 03
  labels + screenshot-size assertion); numbers verified vs CSVs.
- Final numbers: synthetic only (seed 42, `synthetic: true`),
  84,605 events, scored prevalence 2.416%; HistGB winner,
  validation PR-AUC 0.962342, threshold 0.040582, test TP349 FP174
  TN16551 FN25, precision 0.667304, recall 0.933155, FPR 0.010404,
  PR-AUC 0.944028, ROC-AUC 0.996989, Brier 0.003634, ECE 0.001092,
  305.87 alerts/10k; T1 90/90, T2 69/69, T3 61/84, T4 61/61,
  T5 68/70, episodes 208/231; S1 spraying 491/507, S2 0.626/0.858,
  S3 0.707/0.921; scenario precision 0.697 @2.5% / 0.311 @0.5% /
  0.082 @0.1% / 0.009 @0.01% prevalence. Synthetic/circularity
  caveat: same generator family for train and test — no real-IdP
  estimate, do not deploy any threshold.

## Staged upload batches


### 01-charts (5 files, 518,878 B)
Destination directory in repo: `day-45-login-activity-anomaly-detector/outputs/charts/`
Commit: `Day 45: login activity anomaly detector charts`
- `day-45-login-activity-anomaly-detector/outputs/charts/01_event_composition.png` — 116,755 B
- `day-45-login-activity-anomaly-detector/outputs/charts/02_pr_curves.png` — 128,130 B
- `day-45-login-activity-anomaly-detector/outputs/charts/03_threshold_tradeoff.png` — 99,465 B
- `day-45-login-activity-anomaly-detector/outputs/charts/04_type_recall_archetype_fpr.png` — 90,095 B
- `day-45-login-activity-anomaly-detector/outputs/charts/05_calibration.png` — 84,433 B

### 02-screenshots (1 files, 355,935 B)
Destination directory in repo: `day-45-login-activity-anomaly-detector/screenshots/`
Commit: `Day 45: dashboard screenshot`
- `day-45-login-activity-anomaly-detector/screenshots/dashboard.png` — 355,935 B

### 03-root-readme (1 files, 88,963 B)
Destination directory in repo: `(repo root)`
Commit: `Day 45: root README progress (Day 45 done, 46-60 planned)`
- `README.md` — 88,963 B

### 04-root-changelog (1 files, 47,296 B)
Destination directory in repo: `(repo root)`
Commit: `Day 45: changelog entry`
- `CHANGELOG.md` — 47,296 B

### 05-data (2 files, 8,846 B)
Destination directory in repo: `day-45-login-activity-anomaly-detector/data/`
Commit: `Day 45: data provenance (synthetic, seed 42)`
- `day-45-login-activity-anomaly-detector/data/README.md` — 2,973 B
- `day-45-login-activity-anomaly-detector/data/data_source.json` — 5,873 B

### 06-data-raw (14 files, 1,284,348 B)
Destination directory in repo: `day-45-login-activity-anomaly-detector/data/raw/`
Commit: `Day 45: synthetic login log and labels (14 gzip parts, seed 42)`
- `day-45-login-activity-anomaly-detector/data/raw/login_events_part1.csv.gz` — 179,735 B
- `day-45-login-activity-anomaly-detector/data/raw/login_events_part2.csv.gz` — 180,189 B
- `day-45-login-activity-anomaly-detector/data/raw/login_events_part3.csv.gz` — 180,149 B
- `day-45-login-activity-anomaly-detector/data/raw/login_events_part4.csv.gz` — 181,009 B
- `day-45-login-activity-anomaly-detector/data/raw/login_events_part5.csv.gz` — 181,704 B
- `day-45-login-activity-anomaly-detector/data/raw/login_events_part6.csv.gz` — 116,276 B
- `day-45-login-activity-anomaly-detector/data/raw/login_labels_part1.csv.gz` — 45,105 B
- `day-45-login-activity-anomaly-detector/data/raw/login_labels_part2.csv.gz` — 45,885 B
- `day-45-login-activity-anomaly-detector/data/raw/login_labels_part3.csv.gz` — 46,235 B
- `day-45-login-activity-anomaly-detector/data/raw/login_labels_part4.csv.gz` — 46,078 B
- `day-45-login-activity-anomaly-detector/data/raw/login_labels_part5.csv.gz` — 46,057 B
- `day-45-login-activity-anomaly-detector/data/raw/login_labels_part6.csv.gz` — 29,545 B
- `day-45-login-activity-anomaly-detector/data/raw/s1_events.csv.gz` — 4,821 B
- `day-45-login-activity-anomaly-detector/data/raw/s1_labels.csv.gz` — 1,560 B

### 07-data-processed (16 files, 1,345,446 B)
Destination directory in repo: `day-45-login-activity-anomaly-detector/data/processed/`
Commit: `Day 45: processed metrics, predictions, calibration and sensitivity tables`
- `day-45-login-activity-anomaly-detector/data/processed/calibration_bins.csv` — 392 B
- `day-45-login-activity-anomaly-detector/data/processed/episode_metrics.csv` — 435 B
- `day-45-login-activity-anomaly-detector/data/processed/error_cases.csv` — 31,146 B
- `day-45-login-activity-anomaly-detector/data/processed/feature_summary.csv` — 2,526 B
- `day-45-login-activity-anomaly-detector/data/processed/logistic_coefficients.csv` — 2,604 B
- `day-45-login-activity-anomaly-detector/data/processed/model_metrics.csv` — 1,504 B
- `day-45-login-activity-anomaly-detector/data/processed/permutation_importance.csv` — 2,002 B
- `day-45-login-activity-anomaly-detector/data/processed/prevalence_scenarios.csv` — 263 B
- `day-45-login-activity-anomaly-detector/data/processed/reason_code_summary.csv` — 462 B
- `day-45-login-activity-anomaly-detector/data/processed/sensitivity_metrics.csv` — 475 B
- `day-45-login-activity-anomaly-detector/data/processed/slice_metrics.csv` — 301 B
- `day-45-login-activity-anomaly-detector/data/processed/split_summary.csv` — 1,151 B
- `day-45-login-activity-anomaly-detector/data/processed/test_predictions.csv.gz` — 657,836 B
- `day-45-login-activity-anomaly-detector/data/processed/threshold_sweep.csv` — 969 B
- `day-45-login-activity-anomaly-detector/data/processed/type_metrics.csv` — 330 B
- `day-45-login-activity-anomaly-detector/data/processed/validation_predictions.csv.gz` — 643,050 B

### 08-day-root (15 files, 112,439 B)
Destination directory in repo: `day-45-login-activity-anomaly-detector/`
Commit: `Day 45: README, brief, plan, checkpoints and config`
- `day-45-login-activity-anomaly-detector/README.md` — 10,113 B
- `day-45-login-activity-anomaly-detector/research_brief.md` — 27,404 B
- `day-45-login-activity-anomaly-detector/plan.md` — 33,144 B
- `day-45-login-activity-anomaly-detector/test_report.md` — 9,998 B
- `day-45-login-activity-anomaly-detector/checkpoint-stage1-researcher.md` — 2,119 B
- `day-45-login-activity-anomaly-detector/checkpoint-stage2-planner.md` — 2,650 B
- `day-45-login-activity-anomaly-detector/checkpoint-stage3-coder.md` — 6,434 B
- `day-45-login-activity-anomaly-detector/checkpoint-stage4-tester.md` — 2,465 B
- `day-45-login-activity-anomaly-detector/checkpoint-stage5-optimizer.md` — 1,960 B
- `day-45-login-activity-anomaly-detector/publisher_handoff.md` — 12,452 B
- `day-45-login-activity-anomaly-detector/pyproject.toml` — 702 B
- `day-45-login-activity-anomaly-detector/requirements.txt` — 511 B
- `day-45-login-activity-anomaly-detector/.gitignore` — 144 B
- `day-45-login-activity-anomaly-detector/.pre-commit-config.yaml` — 1,280 B
- `day-45-login-activity-anomaly-detector/LICENSE` — 1,063 B

### 09-docs (1 files, 13,066 B)
Destination directory in repo: `day-45-login-activity-anomaly-detector/docs/`
Commit: `Day 45: methods and caveats`
- `day-45-login-activity-anomaly-detector/docs/methods_and_caveats.md` — 13,066 B

### 10-notebooks (1 files, 61,636 B)
Destination directory in repo: `day-45-login-activity-anomaly-detector/notebooks/`
Commit: `Day 45: analysis notebook (executed, 0 errors)`
- `day-45-login-activity-anomaly-detector/notebooks/analysis.ipynb` — 61,636 B

### 11-outputs-insights (1 files, 4,302 B)
Destination directory in repo: `day-45-login-activity-anomaly-detector/outputs/`
Commit: `Day 45: insights summary`
- `day-45-login-activity-anomaly-detector/outputs/insights_summary.md` — 4,302 B

### 12-src (7 files, 126,185 B)
Destination directory in repo: `day-45-login-activity-anomaly-detector/src/`
Commit: `Day 45: features, model, pipeline, charts and dashboard`
- `day-45-login-activity-anomaly-detector/src/__init__.py` — 68 B
- `day-45-login-activity-anomaly-detector/src/features.py` — 21,085 B
- `day-45-login-activity-anomaly-detector/src/model.py` — 11,825 B
- `day-45-login-activity-anomaly-detector/src/data_pipeline.py` — 73,064 B
- `day-45-login-activity-anomaly-detector/src/make_charts.py` — 12,290 B
- `day-45-login-activity-anomaly-detector/src/app.py` — 7,342 B
- `day-45-login-activity-anomaly-detector/src/requirements.txt` — 511 B

### 13-tests (8 files, 27,752 B)
Destination directory in repo: `day-45-login-activity-anomaly-detector/tests/`
Commit: `Day 45: tests (33 passed, coverage 77.03%)`
- `day-45-login-activity-anomaly-detector/tests/conftest.py` — 879 B
- `day-45-login-activity-anomaly-detector/tests/test_features.py` — 5,143 B
- `day-45-login-activity-anomaly-detector/tests/test_generator.py` — 4,374 B
- `day-45-login-activity-anomaly-detector/tests/test_model.py` — 4,808 B
- `day-45-login-activity-anomaly-detector/tests/test_pipeline.py` — 7,430 B
- `day-45-login-activity-anomaly-detector/tests/test_make_charts.py` — 1,790 B
- `day-45-login-activity-anomaly-detector/tests/test_offline.py` — 1,742 B
- `day-45-login-activity-anomaly-detector/tests/test_smoke.py` — 1,586 B

## Known gaps / next step
- Blocking: none. Parent-only: confirm live head 716491c full SHA,
  diff groups 03–04 vs live, upload 01–13 in order (dotfiles in 08
  included), verify live page + CI, append day-log live entry.
  Caveats: synthetic only / circularity (same generator family),
  three types at 100% test recall means parts of this generator are
  easy, T3 unusual-hour 61/84 and traveller FPR are the real failure
  modes, 1% FPR ≈100 false alerts per 10,000 logins at any
  prevalence, rare-prevalence precision collapse; not a production
  detector, do not deploy any threshold.

