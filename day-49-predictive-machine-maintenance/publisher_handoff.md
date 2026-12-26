# Publisher handoff — Day 49 (2026-12-26, STAGING ONLY)

Repo: `vinodvicki/60-day-data-ai-portfolio`, branch `main`. NOT pushed
by Stage 6; parent uploads via browser route, one commit per numbered
group in order, binaries first, repo-relative paths preserved. Staged
copies at `~/workspace/day-49-push/` (group dirs + `PUSH_PLAN.md`,
`browser-upload-list.txt`, `push-state.json`, `manifest.json`,
root-new README+CHANGELOG copies, `upload/` copies); staging dir
itself is NOT uploaded. Groups 03–04 are modified existing root
files — replace in place; all others new. Read-only GitHub connector
check by publisher: live head is Day 48 final commit **558b728dbf802dc4acaea333f51c4de093aea2e1**
(full SHA, "Day 48: tests (33 passed, coverage 73.20%)"),
`day-49-predictive-machine-maintenance/` is absent live, and live
root README/CHANGELOG blob SHAs (dc3fd225b7e6826b1e84d0a6aabad1150bd89a50 /
5e6cb89617d7fa563c4349bf729d6a882e1f1528) match local root files
byte-for-byte (synced to Day 48 Done 2026-12-25 / 49–60 Planned
before Day 49 edits). Parent must still confirm live head/diff
immediately before uploading, then verify live Day 49 page renders
+ CI. Do not claim anything live until that verification is done.

**Total: 13 groups, 58 files (56 day files + root README +
CHANGELOG), 2,876,115 bytes.** Every file < 1 MB (largest:
`day-49-predictive-machine-maintenance/data/raw/ai4i2020.csv`, 522,048 B).

## Frozen-tree check (PASS)

Day README references all present: `screenshots/dashboard.png`
(332,891 B, embedded), 5 charts in `outputs/charts/`
(`01_failure_modes_and_prevalence.png`,
`02_pr_roc_curves.png`, `03_alert_budget.png`,
`04_per_mode_recall.png`, `05_calibration_and_scores.png`),
`data/raw/ai4i2020.csv` (522,048 B), `data/processed/priority_list.csv`,
`docs/methods_and_caveats.md`, `outputs/insights_summary.md`,
`LICENSE`, `src/app.py`, `src/data_pipeline.py`, `src/make_charts.py`,
`requirements.txt`. Data README references all present:
`data/raw/ai4i2020.csv`, `data/data_source.json`, all 13 processed
CSVs, `docs/methods_and_caveats.md`. Docs/insights references
checked likewise. Root README Day 49 row/headline references
`day-49-predictive-machine-maintenance/` and its
`outputs/insights_summary.md`, both present in the staged tree.
Final tree: 56 day files including this `publisher_handoff.md`
(55 present before it was written; extras on disk are `.venv/`,
`.coverage`, `__pycache__/`, `.pytest_cache/`, `.mypy_cache/`,
`.ruff_cache/`, all excluded from the upload set). No `.venv/`,
caches, `.coverage`, `__pycache__` in upload set; `.gitignore`
does not exclude `data/`; both `requirements.txt` and
`src/requirements.txt` identical, all 12 deps pinned `==`;
committed `data/` 1,437,541 B incl. `data/README.md` (<5 MB),
largest data file 522,048 B; every staged file <1 MB.

## Gates

- Orchestrator `--day 49 validate`: **11/11** (optimizer Stage 5,
  pytest 42 passed inside validate, screenshot 332,891 B;
  publisher did not re-run it or the full pytest suite — tester
  and optimizer both already ran them, and the frozen-tree check
  revealed no problem).
- Tester/optimizer: pytest 42 passed, coverage 83.10% single figure
  (identical in day README, methods doc, `test_report.md`,
  checkpoints, root README and CHANGELOG); black/ruff/mypy clean
  (15 files); notebook 15 cells 0 errors (executed to /tmp copy);
  offline rebuild byte-identical (13 processed CSVs +
  `data/data_source.json` + raw CSV SHA-256-identical, no network,
  provenance untouched); Streamlit smoke tester port 8503 /
  optimizer re-capture port 8504 after KPI label fix
  ("Random forest (eng.)" → "RF (eng.)", full name in help/sidebar),
  HTTP 200 `/` + `/_stcore/health`, real full-page screenshot
  332,891 B (1400×2200) inspected, servers killed, ports verified
  free; hand-validated precision@5% 61/100 = 0.610000 and
  recall@5% 61/68 = 0.897059 exact, primary test PR-AUC recomputed
  from committed scores 0.8870126986 vs `model_metrics.csv`
  0.887013 (diff 3.01e-07 < 1e-4), rules_strict TP 60 / FP 0 /
  FN 8 / TN 1,932 exact, prevalence 339/10,000 = 3.39% and
  never-alert accuracy 96.61% exact.
- Disclosed deviations/notes: score-bearing processed CSVs at
  10 decimal places (6 dp created calibrated-score ties, hand
  PR-AUC diff 1.26e-4; 10 dp diff 3.01e-07), other processed
  floats 6 dp; chart label overlaps on charts 01/02/03/05 left
  as-is (tester minor note 2, no headline number obscured);
  `requests`/`scipy` pinned for portfolio consistency and unused
  (fetch is stdlib; no SMOTE/XGBoost/SHAP).
- Final numbers: synthetic AI4I 2020 (UCI 601, Matzka 2020,
  CC BY 4.0, downloaded 2026-12-26; raw CSV 522,048 B SHA-256
  dc6630cd…a8e, byte-for-byte, `dataset.synthetic: true`, no
  locally generated fallback), 10,000 records, failures
  339 (3.39%), never-alert accuracy 96.61% catching nothing;
  no timestamp/machine identity — contemporaneous classification,
  not forecasting/RUL/early warning; HDF/PWF/OSF deterministic
  published rules (computed flags exactly equal published columns
  on all 10,000 rows), rule recovery dominates ML scores.
  Held-out test (2,000 records, 68 failures): **rules strict beat
  the ML primary at its operating point** — TP 60, FP 0, FN 8,
  precision 1.000, recall 0.882 vs random-forest primary test
  PR-AUC 0.887013 (bootstrap 95% CI [0.806, 0.954], random
  baseline 0.034; validation PR-AUC 0.847 vs logistic raw 0.407 /
  engineered 0.424) and at validation-chosen threshold 0.242146
  TP 55, FP 3, FN 13, precision 0.948, recall 0.809. Alert
  budget: top 5% (100/2,000) precision@5% 61/100 = 0.610,
  recall@5% 61/68 = 0.897; top 1% 19/20 precision 0.950; rules
  precision 1.000 with only 60 alerts. Logistic engineered vs raw
  test PR-AUC 0.413 vs 0.409 (identical config). Per-mode primary
  recall HDF 25/26, PWF 13/15, OSF 18/20, TWF 0/7, RNF 0/0
  (unpredictable by construction). Calibration did not improve
  held-out Brier (0.008686 vs 0.008204, Platt on validation).
  Priority list top 50, 48/50 post-hoc failures, demonstration
  artefact only. Documentation discrepancies disclosed, not
  repaired (TWF 46 vs 51, RNF 19 vs 5, Type mix, label not exact
  OR of modes, UDI vs UID). No real-machine, deployment or
  production claim anywhere.

## Staged upload batches


### 01-charts (5 files, 650,836 B)
Destination directory in repo: `day-49-predictive-machine-maintenance/outputs/charts/`
Commit: `Day 49: predictive machine maintenance charts`
- `day-49-predictive-machine-maintenance/outputs/charts/01_failure_modes_and_prevalence.png` — 93,497 B
- `day-49-predictive-machine-maintenance/outputs/charts/02_pr_roc_curves.png` — 167,969 B
- `day-49-predictive-machine-maintenance/outputs/charts/03_alert_budget.png` — 169,981 B
- `day-49-predictive-machine-maintenance/outputs/charts/04_per_mode_recall.png` — 87,383 B
- `day-49-predictive-machine-maintenance/outputs/charts/05_calibration_and_scores.png` — 132,006 B

### 02-screenshots (1 files, 332,891 B)
Destination directory in repo: `day-49-predictive-machine-maintenance/screenshots/`
Commit: `Day 49: dashboard screenshot`
- `day-49-predictive-machine-maintenance/screenshots/dashboard.png` — 332,891 B

### 03-root-readme (1 files, 101,502 B)
Destination directory in repo: `(repo root)`
Commit: `Day 49: root README progress (Day 49 done, 50-60 planned)`
- `README.md` — 101,502 B

### 04-root-changelog (1 files, 57,945 B)
Destination directory in repo: `(repo root)`
Commit: `Day 49: changelog entry`
- `CHANGELOG.md` — 57,945 B

### 05-data (2 files, 5,725 B)
Destination directory in repo: `day-49-predictive-machine-maintenance/data/`
Commit: `Day 49: data provenance (synthetic AI4I 2020, UCI 601, CC BY 4.0)`
- `day-49-predictive-machine-maintenance/data/README.md` — 3,502 B
- `day-49-predictive-machine-maintenance/data/data_source.json` — 2,223 B

### 06-data-raw (1 files, 522,048 B)
Destination directory in repo: `day-49-predictive-machine-maintenance/data/raw/`
Commit: `Day 49: raw AI4I 2020 CSV byte-for-byte (10,000 synthetic records, 339 failures)`
- `day-49-predictive-machine-maintenance/data/raw/ai4i2020.csv` — 522,048 B

### 07-data-processed (13 files, 909,768 B)
Destination directory in repo: `day-49-predictive-machine-maintenance/data/processed/`
Commit: `Day 49: processed metrics, alert-budget, calibration and prediction tables`
- `day-49-predictive-machine-maintenance/data/processed/alert_budget.csv` — 897 B
- `day-49-predictive-machine-maintenance/data/processed/calibration_bins.csv` — 1,080 B
- `day-49-predictive-machine-maintenance/data/processed/class_and_type_summary.csv` — 184 B
- `day-49-predictive-machine-maintenance/data/processed/cv_summary.csv` — 336 B
- `day-49-predictive-machine-maintenance/data/processed/data_quality.csv` — 2,051 B
- `day-49-predictive-machine-maintenance/data/processed/model_metrics.csv` — 2,294 B
- `day-49-predictive-machine-maintenance/data/processed/per_mode_recall.csv` — 669 B
- `day-49-predictive-machine-maintenance/data/processed/permutation_importance.csv` — 393 B
- `day-49-predictive-machine-maintenance/data/processed/priority_list.csv` — 7,468 B
- `day-49-predictive-machine-maintenance/data/processed/split_summary.csv` — 103 B
- `day-49-predictive-machine-maintenance/data/processed/test_predictions.csv` — 414,400 B
- `day-49-predictive-machine-maintenance/data/processed/threshold_sweep.csv` — 65,495 B
- `day-49-predictive-machine-maintenance/data/processed/validation_predictions.csv` — 414,398 B

### 08-day-root (15 files, 123,763 B)
Destination directory in repo: `day-49-predictive-machine-maintenance/`
Commit: `Day 49: README, brief, plan, checkpoints and config`
- `day-49-predictive-machine-maintenance/README.md` — 6,640 B
- `day-49-predictive-machine-maintenance/research_brief.md` — 19,642 B
- `day-49-predictive-machine-maintenance/plan.md` — 49,264 B
- `day-49-predictive-machine-maintenance/test_report.md` — 5,034 B
- `day-49-predictive-machine-maintenance/checkpoint-stage1-researcher.md` — 5,179 B
- `day-49-predictive-machine-maintenance/checkpoint-stage2-planner.md` — 8,875 B
- `day-49-predictive-machine-maintenance/checkpoint-stage3-coder.md` — 5,624 B
- `day-49-predictive-machine-maintenance/checkpoint-stage4-tester.md` — 2,046 B
- `day-49-predictive-machine-maintenance/checkpoint-stage5-optimizer.md` — 3,455 B
- `day-49-predictive-machine-maintenance/publisher_handoff.md` — 14,219 B
- `day-49-predictive-machine-maintenance/pyproject.toml` — 701 B
- `day-49-predictive-machine-maintenance/requirements.txt` — 597 B
- `day-49-predictive-machine-maintenance/.gitignore` — 144 B
- `day-49-predictive-machine-maintenance/.pre-commit-config.yaml` — 1,280 B
- `day-49-predictive-machine-maintenance/LICENSE` — 1,063 B

### 09-docs (1 files, 6,196 B)
Destination directory in repo: `day-49-predictive-machine-maintenance/docs/`
Commit: `Day 49: methods and caveats`
- `day-49-predictive-machine-maintenance/docs/methods_and_caveats.md` — 6,196 B

### 10-notebooks (1 files, 69,169 B)
Destination directory in repo: `day-49-predictive-machine-maintenance/notebooks/`
Commit: `Day 49: analysis notebook (executed, 0 errors)`
- `day-49-predictive-machine-maintenance/notebooks/analysis.ipynb` — 69,169 B

### 11-outputs-insights (1 files, 4,996 B)
Destination directory in repo: `day-49-predictive-machine-maintenance/outputs/`
Commit: `Day 49: insights summary`
- `day-49-predictive-machine-maintenance/outputs/insights_summary.md` — 4,996 B

### 12-src (8 files, 69,099 B)
Destination directory in repo: `day-49-predictive-machine-maintenance/src/`
Commit: `Day 49: pipeline, features, model, metrics, charts and dashboard`
- `day-49-predictive-machine-maintenance/src/__init__.py` — 71 B
- `day-49-predictive-machine-maintenance/src/features.py` — 3,748 B
- `day-49-predictive-machine-maintenance/src/metrics.py` — 7,486 B
- `day-49-predictive-machine-maintenance/src/model.py` — 18,010 B
- `day-49-predictive-machine-maintenance/src/data_pipeline.py` — 15,045 B
- `day-49-predictive-machine-maintenance/src/make_charts.py` — 13,304 B
- `day-49-predictive-machine-maintenance/src/app.py` — 10,838 B
- `day-49-predictive-machine-maintenance/src/requirements.txt` — 597 B

### 13-tests (8 files, 22,177 B)
Destination directory in repo: `day-49-predictive-machine-maintenance/tests/`
Commit: `Day 49: tests (42 passed, coverage 83.10%)`
- `day-49-predictive-machine-maintenance/tests/conftest.py` — 1,894 B
- `day-49-predictive-machine-maintenance/tests/test_features.py` — 3,739 B
- `day-49-predictive-machine-maintenance/tests/test_metrics.py` — 4,259 B
- `day-49-predictive-machine-maintenance/tests/test_model.py` — 4,093 B
- `day-49-predictive-machine-maintenance/tests/test_pipeline.py` — 3,896 B
- `day-49-predictive-machine-maintenance/tests/test_offline.py` — 1,244 B
- `day-49-predictive-machine-maintenance/tests/test_make_charts.py` — 791 B
- `day-49-predictive-machine-maintenance/tests/test_smoke.py` — 2,261 B

## Known gaps / next step
- Blocking: none. Parent-only: confirm live head 558b728dbf802dc4acaea333f51c4de093aea2e1,
  diff groups 03–04 vs live, upload 01–13 in order (dotfiles in 08
  included), verify live page renders (5 charts + screenshot) + CI,
  append day-log live entry. Caveats: synthetic AI4I 2020 simulated
  records, not real machines — no real-machine/factory/failure-rate
  or deployable-maintenance claim; no timestamp/machine identity,
  contemporaneous classification only, not forecasting/RUL/early
  warning; HDF/PWF/OSF are deterministic published rules, so ML
  scores largely measure rule recovery and the rules beat the ML
  primary at its operating point (60/0/8, precision 1.000, recall
  0.882 vs primary PR-AUC 0.887013, 55/3/13, precision 0.948,
  recall 0.809; precision@5% 61/100); only 68 test failures, so
  precision/recall are noisy; validation reused for selection/
  calibration/threshold; 10:1 cost ratio is a labelled assumption,
  not measured cost data; calibration did not improve held-out
  Brier; priority list is a demonstration artefact, not work
  orders; documentation discrepancies disclosed, not repaired.
