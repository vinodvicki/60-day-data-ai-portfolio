# Publisher handoff — Day 43 (2026-12-20, STAGING ONLY)

Repo: `vinodvicki/60-day-data-ai-portfolio`, branch `main`. NOT pushed
by Stage 6; parent uploads via browser route, one commit per numbered
group in order, binaries first, repo-relative paths preserved. Staged
copies at `~/workspace/day-43-push/` (group dirs + `PUSH_PLAN.md`,
`browser-upload-list.txt`, `push-state.json`, `manifest.json`,
remote/root-new README+CHANGELOG copies, `upload/` copies); staging
dir itself is NOT uploaded. Groups 03–04 are modified existing root
files — replace in place; all others new. Before uploading, parent
must confirm live head is Day 42 final commit **03e9c1c** (short SHA
from day-log; verify full SHA live) and diff local root
README/CHANGELOG against live (local synced to Day 42), then verify
live Day 43 page renders + CI.

**Total: 13 groups, 60 files (58 day files + root README +
CHANGELOG), 4,774,125 bytes.** Every file < 1 MB (largest:
`data/raw/spamassassin_ham_extract_part2.csv`, 900,237 B).

## Frozen-tree check (PASS)

Day README references all present: `screenshots/dashboard.png`,
`data/data_source.json`, `data/README.md`, 5 charts in
`outputs/charts/`, `docs/methods_and_caveats.md`,
`outputs/insights_summary.md`, `notebooks/analysis.ipynb`, `LICENSE`.
Data README raw (5 extracts) / processed (13 CSVs) references all
present; raw download cache removed, not uploaded. No `.venv/`,
caches, `.coverage`, synthetic files in upload set; `.gitignore` does
not exclude `data/`; both requirements pinned `==`; committed data
3,915 KB (<5 MB).

## Gates

- Orchestrator `--day 43 validate`: **11/11**, exit 0 (29 passed).
- Tester/optimizer: pytest 29 passed, coverage 78.65% single figure;
  black/ruff/mypy clean (13 files); notebook 10 cells 0 errors;
  offline rebuild byte-identical; Streamlit smoke port 8507 HTTP 200
  `/` + `/_stcore/health`, screenshot inspected, port freed; hand
  validation P/R/FPR exact (141/147, 141/144, 6/541).
- Optimizer fixed tester D1–D3 doc defects; numbers verified vs CSVs.

## Staged upload batches


### 01-charts (5 files, 390,201 B)
Destination directory in repo: `day-43-ai-phishing-email-detector/outputs/charts/`
Commit: `Day 43: AI phishing detector charts`
- `day-43-ai-phishing-email-detector/outputs/charts/01_pr_roc_curves.png` — 78,620 B
- `day-43-ai-phishing-email-detector/outputs/charts/02_threshold_tradeoff.png` — 112,798 B
- `day-43-ai-phishing-email-detector/outputs/charts/03_calibration.png` — 65,785 B
- `day-43-ai-phishing-email-detector/outputs/charts/04_top_coefficients.png` — 79,466 B
- `day-43-ai-phishing-email-detector/outputs/charts/05_subgroup_error_rates.png` — 53,532 B

### 02-screenshots (1 files, 192,813 B)
Destination directory in repo: `day-43-ai-phishing-email-detector/screenshots/`
Commit: `Day 43: dashboard screenshot`
- `day-43-ai-phishing-email-detector/screenshots/dashboard.png` — 192,813 B

### 03-root-readme (1 files, 83,899 B)
Destination directory in repo: `(repo root)`
Commit: `Day 43: root README progress (Day 43 done, 44-60 planned)`
- `README.md` — 83,899 B

### 04-root-changelog (1 files, 43,095 B)
Destination directory in repo: `(repo root)`
Commit: `Day 43: changelog entry`
- `CHANGELOG.md` — 43,095 B

### 05-data (2 files, 5,012 B)
Destination directory in repo: `day-43-ai-phishing-email-detector/data/`
Commit: `Day 43: data provenance (Nazario CC BY 4.0, SpamAssassin no licence)`
- `day-43-ai-phishing-email-detector/data/README.md` — 1,842 B
- `day-43-ai-phishing-email-detector/data/data_source.json` — 3,170 B

### 06-data-raw (5 files, 3,391,208 B)
Destination directory in repo: `day-43-ai-phishing-email-detector/data/raw/`
Commit: `Day 43: redacted phishing, ham and spam extracts`
- `day-43-ai-phishing-email-detector/data/raw/nazario_phishing_extract.csv` — 491,163 B
- `day-43-ai-phishing-email-detector/data/raw/spamassassin_ham_extract_part1.csv` — 870,610 B
- `day-43-ai-phishing-email-detector/data/raw/spamassassin_ham_extract_part2.csv` — 900,237 B
- `day-43-ai-phishing-email-detector/data/raw/spamassassin_ham_extract_part3.csv` — 654,130 B
- `day-43-ai-phishing-email-detector/data/raw/spamassassin_spam_extract.csv` — 475,068 B

### 07-data-processed (13 files, 518,395 B)
Destination directory in repo: `day-43-ai-phishing-email-detector/data/processed/`
Commit: `Day 43: processed metrics, predictions, calibration and model tables`
- `day-43-ai-phishing-email-detector/data/processed/calibration_bins.csv` — 306 B
- `day-43-ai-phishing-email-detector/data/processed/engineered_model.csv` — 940 B
- `day-43-ai-phishing-email-detector/data/processed/error_cases.csv` — 977 B
- `day-43-ai-phishing-email-detector/data/processed/feature_summary.csv` — 514 B
- `day-43-ai-phishing-email-detector/data/processed/model_metrics.csv` — 989 B
- `day-43-ai-phishing-email-detector/data/processed/model_vocab.csv` — 134,583 B
- `day-43-ai-phishing-email-detector/data/processed/sensitivity_metrics.csv` — 280 B
- `day-43-ai-phishing-email-detector/data/processed/split_assignments.csv` — 273,115 B
- `day-43-ai-phishing-email-detector/data/processed/subgroup_metrics.csv` — 219 B
- `day-43-ai-phishing-email-detector/data/processed/test_predictions.csv` — 45,862 B
- `day-43-ai-phishing-email-detector/data/processed/threshold_sweep.csv` — 12,952 B
- `day-43-ai-phishing-email-detector/data/processed/top_terms.csv` — 1,805 B
- `day-43-ai-phishing-email-detector/data/processed/validation_predictions.csv` — 45,853 B

### 08-day-root (15 files, 41,642 B)
Destination directory in repo: `day-43-ai-phishing-email-detector/`
Commit: `Day 43: README, brief, plan, checkpoints and config`
- `day-43-ai-phishing-email-detector/README.md` — 7,661 B
- `day-43-ai-phishing-email-detector/research_brief.md` — 6,135 B
- `day-43-ai-phishing-email-detector/plan.md` — 7,646 B
- `day-43-ai-phishing-email-detector/test_report.md` — 1,825 B
- `day-43-ai-phishing-email-detector/checkpoint-stage1-researcher.md` — 1,145 B
- `day-43-ai-phishing-email-detector/checkpoint-stage2-planner.md` — 817 B
- `day-43-ai-phishing-email-detector/checkpoint-stage3-coder.md` — 1,866 B
- `day-43-ai-phishing-email-detector/checkpoint-stage4-tester.md` — 699 B
- `day-43-ai-phishing-email-detector/checkpoint-stage5-optimizer.md` — 1,142 B
- `day-43-ai-phishing-email-detector/publisher_handoff.md` — 9,066 B
- `day-43-ai-phishing-email-detector/pyproject.toml` — 697 B
- `day-43-ai-phishing-email-detector/requirements.txt` — 413 B
- `day-43-ai-phishing-email-detector/.gitignore` — 187 B
- `day-43-ai-phishing-email-detector/.pre-commit-config.yaml` — 1,280 B
- `day-43-ai-phishing-email-detector/LICENSE` — 1,063 B

### 09-docs (1 files, 2,910 B)
Destination directory in repo: `day-43-ai-phishing-email-detector/docs/`
Commit: `Day 43: methods and caveats`
- `day-43-ai-phishing-email-detector/docs/methods_and_caveats.md` — 2,910 B

### 10-notebooks (1 files, 43,766 B)
Destination directory in repo: `day-43-ai-phishing-email-detector/notebooks/`
Commit: `Day 43: analysis notebook (executed, 0 errors)`
- `day-43-ai-phishing-email-detector/notebooks/analysis.ipynb` — 43,766 B

### 11-outputs-insights (1 files, 1,959 B)
Destination directory in repo: `day-43-ai-phishing-email-detector/outputs/`
Commit: `Day 43: insights summary`
- `day-43-ai-phishing-email-detector/outputs/insights_summary.md` — 1,959 B

### 12-src (7 files, 47,206 B)
Destination directory in repo: `day-43-ai-phishing-email-detector/src/`
Commit: `Day 43: features, model, pipeline, charts and dashboard`
- `day-43-ai-phishing-email-detector/src/__init__.py` — 41 B
- `day-43-ai-phishing-email-detector/src/features.py` — 5,567 B
- `day-43-ai-phishing-email-detector/src/model.py` — 4,910 B
- `day-43-ai-phishing-email-detector/src/data_pipeline.py` — 24,376 B
- `day-43-ai-phishing-email-detector/src/make_charts.py` — 7,014 B
- `day-43-ai-phishing-email-detector/src/app.py` — 4,885 B
- `day-43-ai-phishing-email-detector/src/requirements.txt` — 413 B

### 13-tests (7 files, 12,019 B)
Destination directory in repo: `day-43-ai-phishing-email-detector/tests/`
Commit: `Day 43: tests (29 passed, coverage 78.65%)`
- `day-43-ai-phishing-email-detector/tests/conftest.py` — 724 B
- `day-43-ai-phishing-email-detector/tests/test_features.py` — 1,847 B
- `day-43-ai-phishing-email-detector/tests/test_make_charts.py` — 1,079 B
- `day-43-ai-phishing-email-detector/tests/test_model.py` — 1,982 B
- `day-43-ai-phishing-email-detector/tests/test_offline.py` — 791 B
- `day-43-ai-phishing-email-detector/tests/test_pipeline.py` — 4,561 B
- `day-43-ai-phishing-email-detector/tests/test_smoke.py` — 1,035 B

## Known gaps / next step
- Blocking: none. Parent-only: confirm live head 03e9c1c full SHA,
  diff groups 03–04 vs live, upload 01–13 in order (dotfiles in 08
  included), verify live page + CI, append day-log. Caveats: era/source
  confound, hard-ham FP 10.42%, ECE 0.100, spam transfer 25.5%,
  ham corpus no licence (copyright with senders).
