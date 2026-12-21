# Publisher handoff — Day 44 (2026-12-21, STAGING ONLY)

Repo: `vinodvicki/60-day-data-ai-portfolio`, branch `main`. NOT pushed
by Stage 6; parent uploads via browser route, one commit per numbered
group in order, binaries first, repo-relative paths preserved. Staged
copies at `~/workspace/day-44-push/` (group dirs + `PUSH_PLAN.md`,
`browser-upload-list.txt`, `push-state.json`, `manifest.json`,
root-new README+CHANGELOG copies, `upload/` copies); staging dir
itself is NOT uploaded. Groups 03–04 are modified existing root
files — replace in place; all others new. Before uploading, parent
must confirm live head is Day 43 final commit **84bec55** (verify
full SHA live) and diff local root README/CHANGELOG against live
(local was synced to Day 43 Done 2026-12-20 / 44–60 Planned before
Day 44 edits), then verify live Day 44 page renders + CI.

**Total: 13 groups, 70 files (68 day files + root README +
CHANGELOG), 3,638,814 bytes.** Every file < 1 MB (largest:
`day-44-network-intrusion-detection/data/raw/rt_iot2022_extract_part1.csv.gz`, 877,978 B).

## Frozen-tree check (PASS)

Day README references all present: `screenshots/dashboard.png`,
`data/data_source.json`, `data/README.md`, 5 charts in
`outputs/charts/`, `docs/methods_and_caveats.md`,
`outputs/insights_summary.md`, `notebooks/analysis.ipynb`, `LICENSE`,
`research_brief.md`. Data README raw (16 gzip extract parts) /
processed (12 CSVs) references all present; raw download cache
deleted, not uploaded. No `.venv/`, caches, `.coverage`, synthetic
files in upload set; `.gitignore` does not exclude `data/`; both
requirements pinned `==`; committed data 2,669 KB (<5 MB).

## Gates

- Orchestrator `--day 44 validate`: **11/11**, exit 0 (26 passed).
- Tester/optimizer: pytest 26 passed, coverage 83.40% single figure;
  black/ruff/mypy clean (13 files); notebook 13 cells 0 errors;
  offline rebuild byte-identical (hash-seed proof); Streamlit smoke
  port 8508 HTTP 200 `/` + `/_stcore/health`, screenshot inspected,
  port freed; hand validation P/R/FPR exact (1258/1279, 1258/1264,
  21/2391).
- Optimizer fixed tester D1–D4 (lint/mypy, dashboard typo/wording,
  run-to-run nondeterminism, coverage tests); numbers verified vs CSVs.
- Final numbers: RT-IoT2022 CC BY 4.0, 123,117 flows → 18,262
  distinct patterns (104,244 duplicates, DOS 94,659 flows = 57
  patterns); HistGB winner, threshold 0.379338, test TP1258 FP21
  TN2370 FN6, precision 0.984, recall 0.995, FPR 0.88%,
  PR-AUC 0.99962, ECE 0.0032; Wipro FPR 6.82%; unseen ARP recall
  70.7%; scenario precision 0.534 @1% / 0.102 @0.1% prevalence.

## Staged upload batches


### 01-charts (5 files, 469,978 B)
Destination directory in repo: `day-44-network-intrusion-detection/outputs/charts/`
Commit: `Day 44: network intrusion detection charts`
- `day-44-network-intrusion-detection/outputs/charts/01_class_composition.png` — 120,455 B
- `day-44-network-intrusion-detection/outputs/charts/02_pr_roc_curves.png` — 102,955 B
- `day-44-network-intrusion-detection/outputs/charts/03_threshold_tradeoff.png` — 61,726 B
- `day-44-network-intrusion-detection/outputs/charts/04_category_recall_fpr.png` — 93,547 B
- `day-44-network-intrusion-detection/outputs/charts/05_calibration.png` — 91,295 B

### 02-screenshots (1 files, 139,389 B)
Destination directory in repo: `day-44-network-intrusion-detection/screenshots/`
Commit: `Day 44: dashboard screenshot`
- `day-44-network-intrusion-detection/screenshots/dashboard.png` — 139,389 B

### 03-root-readme (1 files, 86,117 B)
Destination directory in repo: `(repo root)`
Commit: `Day 44: root README progress (Day 44 done, 45-60 planned)`
- `README.md` — 86,117 B

### 04-root-changelog (1 files, 45,234 B)
Destination directory in repo: `(repo root)`
Commit: `Day 44: changelog entry`
- `CHANGELOG.md` — 45,234 B

### 05-data (2 files, 5,006 B)
Destination directory in repo: `day-44-network-intrusion-detection/data/`
Commit: `Day 44: data provenance (RT-IoT2022 CC BY 4.0)`
- `day-44-network-intrusion-detection/data/README.md` — 2,023 B
- `day-44-network-intrusion-detection/data/data_source.json` — 2,983 B

### 06-data-raw (16 files, 2,553,505 B)
Destination directory in repo: `day-44-network-intrusion-detection/data/raw/`
Commit: `Day 44: RT-IoT2022 slim extract (16 gzip parts, CC BY 4.0)`
- `day-44-network-intrusion-detection/data/raw/rt_iot2022_extract_part1.csv.gz` — 877,978 B
- `day-44-network-intrusion-detection/data/raw/rt_iot2022_extract_part10.csv.gz` — 26,441 B
- `day-44-network-intrusion-detection/data/raw/rt_iot2022_extract_part11.csv.gz` — 29,233 B
- `day-44-network-intrusion-detection/data/raw/rt_iot2022_extract_part12.csv.gz` — 27,377 B
- `day-44-network-intrusion-detection/data/raw/rt_iot2022_extract_part13.csv.gz` — 25,673 B
- `day-44-network-intrusion-detection/data/raw/rt_iot2022_extract_part14.csv.gz` — 25,996 B
- `day-44-network-intrusion-detection/data/raw/rt_iot2022_extract_part15.csv.gz` — 24,446 B
- `day-44-network-intrusion-detection/data/raw/rt_iot2022_extract_part16.csv.gz` — 11,288 B
- `day-44-network-intrusion-detection/data/raw/rt_iot2022_extract_part2.csv.gz` — 239,825 B
- `day-44-network-intrusion-detection/data/raw/rt_iot2022_extract_part3.csv.gz` — 25,612 B
- `day-44-network-intrusion-detection/data/raw/rt_iot2022_extract_part4.csv.gz` — 27,369 B
- `day-44-network-intrusion-detection/data/raw/rt_iot2022_extract_part5.csv.gz` — 43,196 B
- `day-44-network-intrusion-detection/data/raw/rt_iot2022_extract_part6.csv.gz` — 608,251 B
- `day-44-network-intrusion-detection/data/raw/rt_iot2022_extract_part7.csv.gz` — 505,864 B
- `day-44-network-intrusion-detection/data/raw/rt_iot2022_extract_part8.csv.gz` — 26,888 B
- `day-44-network-intrusion-detection/data/raw/rt_iot2022_extract_part9.csv.gz` — 28,068 B

### 07-data-processed (12 files, 175,210 B)
Destination directory in repo: `day-44-network-intrusion-detection/data/processed/`
Commit: `Day 44: processed metrics, predictions, calibration and sensitivity tables`
- `day-44-network-intrusion-detection/data/processed/calibration_bins.csv` — 314 B
- `day-44-network-intrusion-detection/data/processed/category_metrics.csv` — 774 B
- `day-44-network-intrusion-detection/data/processed/error_cases.csv` — 1,843 B
- `day-44-network-intrusion-detection/data/processed/feature_summary.csv` — 2,741 B
- `day-44-network-intrusion-detection/data/processed/model_metrics.csv` — 1,390 B
- `day-44-network-intrusion-detection/data/processed/permutation_importance.csv` — 2,427 B
- `day-44-network-intrusion-detection/data/processed/prevalence_scenarios.csv` — 267 B
- `day-44-network-intrusion-detection/data/processed/sensitivity_metrics.csv` — 996 B
- `day-44-network-intrusion-detection/data/processed/split_summary.csv` — 731 B
- `day-44-network-intrusion-detection/data/processed/test_predictions.csv` — 64,860 B
- `day-44-network-intrusion-detection/data/processed/threshold_sweep.csv` — 9,090 B
- `day-44-network-intrusion-detection/data/processed/validation_predictions.csv` — 89,777 B

### 08-day-root (15 files, 48,875 B)
Destination directory in repo: `day-44-network-intrusion-detection/`
Commit: `Day 44: README, brief, plan, checkpoints and config`
- `day-44-network-intrusion-detection/README.md` — 8,994 B
- `day-44-network-intrusion-detection/research_brief.md` — 8,493 B
- `day-44-network-intrusion-detection/plan.md` — 8,844 B
- `day-44-network-intrusion-detection/test_report.md` — 2,417 B
- `day-44-network-intrusion-detection/checkpoint-stage1-researcher.md` — 1,195 B
- `day-44-network-intrusion-detection/checkpoint-stage2-planner.md` — 968 B
- `day-44-network-intrusion-detection/checkpoint-stage3-coder.md` — 1,234 B
- `day-44-network-intrusion-detection/checkpoint-stage4-tester.md` — 1,033 B
- `day-44-network-intrusion-detection/checkpoint-stage5-optimizer.md` — 1,355 B
- `day-44-network-intrusion-detection/publisher_handoff.md` — 10,700 B
- `day-44-network-intrusion-detection/pyproject.toml` — 698 B
- `day-44-network-intrusion-detection/requirements.txt` — 414 B
- `day-44-network-intrusion-detection/.gitignore` — 187 B
- `day-44-network-intrusion-detection/.pre-commit-config.yaml` — 1,280 B
- `day-44-network-intrusion-detection/LICENSE` — 1,063 B

### 09-docs (1 files, 3,178 B)
Destination directory in repo: `day-44-network-intrusion-detection/docs/`
Commit: `Day 44: methods and caveats`
- `day-44-network-intrusion-detection/docs/methods_and_caveats.md` — 3,178 B

### 10-notebooks (1 files, 47,867 B)
Destination directory in repo: `day-44-network-intrusion-detection/notebooks/`
Commit: `Day 44: analysis notebook (executed, 0 errors)`
- `day-44-network-intrusion-detection/notebooks/analysis.ipynb` — 47,867 B

### 11-outputs-insights (1 files, 3,043 B)
Destination directory in repo: `day-44-network-intrusion-detection/outputs/`
Commit: `Day 44: insights summary`
- `day-44-network-intrusion-detection/outputs/insights_summary.md` — 3,043 B

### 12-src (7 files, 46,066 B)
Destination directory in repo: `day-44-network-intrusion-detection/src/`
Commit: `Day 44: features, model, pipeline, charts and dashboard`
- `day-44-network-intrusion-detection/src/__init__.py` — 42 B
- `day-44-network-intrusion-detection/src/features.py` — 7,263 B
- `day-44-network-intrusion-detection/src/model.py` — 4,956 B
- `day-44-network-intrusion-detection/src/data_pipeline.py` — 21,358 B
- `day-44-network-intrusion-detection/src/make_charts.py` — 7,640 B
- `day-44-network-intrusion-detection/src/app.py` — 4,393 B
- `day-44-network-intrusion-detection/src/requirements.txt` — 414 B

### 13-tests (7 files, 15,346 B)
Destination directory in repo: `day-44-network-intrusion-detection/tests/`
Commit: `Day 44: tests (26 passed, coverage 83.40%)`
- `day-44-network-intrusion-detection/tests/conftest.py` — 727 B
- `day-44-network-intrusion-detection/tests/test_features.py` — 2,785 B
- `day-44-network-intrusion-detection/tests/test_model.py` — 2,392 B
- `day-44-network-intrusion-detection/tests/test_pipeline.py` — 6,018 B
- `day-44-network-intrusion-detection/tests/test_make_charts.py` — 1,591 B
- `day-44-network-intrusion-detection/tests/test_offline.py` — 939 B
- `day-44-network-intrusion-detection/tests/test_smoke.py` — 894 B

## Known gaps / next step
- Blocking: none. Parent-only: confirm live head 84bec55 full SHA,
  diff groups 03–04 vs live, upload 01–13 in order (dotfiles in 08
  included), verify live page + CI, append day-log live entry.
  Caveats: benchmark ≠ production IDS, duplicate-heavy flows,
  timing fingerprint, Wipro FPR 6.82%, unseen-ARP recall 70.7%,
  rare-prevalence precision collapse.
