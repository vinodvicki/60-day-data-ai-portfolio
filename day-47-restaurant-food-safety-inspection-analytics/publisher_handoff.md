# Publisher handoff — Day 47 (2026-12-24, STAGING ONLY)

Repo: `vinodvicki/60-day-data-ai-portfolio`, branch `main`. NOT pushed
by Stage 6; parent uploads via browser route, one commit per numbered
group in order, binaries first, repo-relative paths preserved. Staged
copies at `~/workspace/day-47-push/` (group dirs + `PUSH_PLAN.md`,
`browser-upload-list.txt`, `push-state.json`, `manifest.json`,
root-new README+CHANGELOG copies, `upload/` copies); staging dir
itself is NOT uploaded. Groups 03–04 are modified existing root
files — replace in place; all others new. Before uploading, parent
must confirm live head is Day 46 final commit **6d91097** (verify
full SHA live) and diff local root README/CHANGELOG against live
(local was synced to Day 46 Done 2026-12-23 / 47–60 Planned before
Day 47 edits), then verify live Day 47 page renders + CI. Do not
claim anything live until that verification is done.

**Total: 13 groups, 72 files (70 day files + root README +
CHANGELOG), 2,766,142 bytes.** Every file < 1 MB (largest:
`day-47-restaurant-food-safety-inspection-analytics/screenshots/dashboard.png`, 791,708 B).

## Frozen-tree check (PASS)

Day README references all present: `screenshots/dashboard.png`
(791,708 B, embedded), 5 charts in `outputs/charts/`
(`01_monthly_trend.png`, `02_grade_score_by_inspection_type.png`,
`03_critical_violations.png`, `04_repeat_violations.png`,
`05_reinspection_and_closures.png`), `data/README.md`,
`data/data_source.json`, `docs/methods_and_caveats.md`,
`outputs/insights_summary.md`, `notebooks/analysis.ipynb`,
`LICENSE`, `src/app.py`, `src/data_pipeline.py`, `src/make_charts.py`,
`src/requirements.txt`. Data README references all present: 13 raw
Layer A aggregate CSVs + `raw/nyc_restaurant_inspections_sample.csv.gz`
(186,706 B), 17 processed CSVs + `processed/inspections_sample.csv.gz`
(83,887 B), `data_source.json`, `docs/methods_and_caveats.md`,
`src/data_pipeline.py`. Root README Day 47 row/headline references
`day-47-restaurant-food-safety-inspection-analytics/` and its `outputs/insights_summary.md`, both present.
Final tree matches plan §5 exactly: 70 day files including this
`publisher_handoff.md` (69 present before it was written; the only
extra file on disk is `.coverage`, excluded from the upload set).
No `.venv/`, caches, `.coverage`, `__pycache__` in upload set;
`.gitignore` does not exclude `data/`; both `requirements.txt` and
`src/requirements.txt` identical, all 12 deps pinned `==`;
committed `data/` 441,286 B (<5 MB), largest data file 186,706 B;
every staged file <1 MB.

## Gates

- Orchestrator `--day 47 validate`: **11/11** (optimizer Stage 5,
  pytest 38 passed inside validate; publisher did not re-run it or
  the full pytest suite — tester and optimizer both already ran
  them, and the frozen-tree check revealed no problem).
- Tester/optimizer: pytest 38 passed, coverage 76.88% single figure
  (identical in day README, `test_report.md`, root README and
  CHANGELOG); black/ruff/mypy clean (11 files); notebook 32 cells
  (17 code, execution counts 1–17) 0 errors; offline rebuild
  byte-identical (all 18 processed files + `data/data_source.json`
  sha256-identical, `PYTHONHASHSEED=12345`, no network, provenance
  untouched); Streamlit smoke port 8504 HTTP 200 `/` +
  `/_stcore/health`, real full-page screenshot 791,708 B inspected,
  server killed, port verified free; hand-validated exact critical
  share 91,984/170,910 = 53.8201% (Critical 91,984, Not Critical
  78,926, Not Applicable 3,223 excluded from denominator), diff 0
  vs `critical_summary.csv`.
- Validation uncertainty adjudication (tester D1, coordinator
  decision, plan amendment 2026-12-24): sample-vs-exact max diff
  1.785 pp (Queens) breached the original plan §4/§8 1.0 pp gate;
  cluster-robust analysis shows it is consistent with ordinary
  CAMIS-cluster sampling variation — Queens cluster-robust SE
  1.175 pp (bootstrap 1.173 pp), exact 26.30% inside the 95%
  interval [22.22, 26.83], max standardized diff |z|=1.73 across
  51 diffs, only 2/51 >1 pp, P(max borough diff >1 pp)=0.76 at
  this 10% cluster design. Gate amended to max standardized diff
  ≲2; sample findings ship with the published uncertainty in
  README/methods/insights/notebook. No redesign, re-fetch or
  modulo-digit change (changing digit would be cherry-picking).
  Optimizer also fixed D2 (stale inspections gzip size 83,205 →
  83,887 B in README + data README) and D3 (chart 03 label wrap,
  212,164 → 228,140 B, other 4 charts byte-identical).
- Final numbers: NYC Open Data DOHMH (43nn-pn8j), inspections dated
  Jan 2025–Nov 2026, extract 2026-12-24, active establishments
  only; exact Layer A 174,133 citation rows / 26,272 distinct
  CAMIS; deterministic 10% CAMIS-cluster sample (`camis::number %
  10 = 0`) 17,684 rows / 2,637 establishments / 5,463 inspections,
  `synthetic: false`. Critical 53.8% of applicable citations
  (exact, citation grain) vs 79.4% (4,172/5,256) of coded sample
  inspections with ≥1 Critical (inspection grain — never
  conflated); top code 10F 24,480 (14.1%), top-10 codes
  112,432/174,133 = 64.6%; repeat code 1,080/1,571 = 68.7%
  pooled, 54.9%/80.4%/93.4% at 2/3/4+ inspections; poor Cycle
  Initials (score ≥14) re-inspected median 85 days (IQR 45–182,
  738 pairs), 27.7% within 60 days, 259 censored; monthly
  citations 6,652 (Jan 2025) → peak 9,539 (Aug 2026) → 7,532
  (Nov 2026). No safety ranking, no name/address/phone/lat-long
  fetched or committed; borough/ZIP aggregation only.

## Staged upload batches


### 01-charts (5 files, 914,025 B)
Destination directory in repo: `day-47-restaurant-food-safety-inspection-analytics/outputs/charts/`
Commit: `Day 47: restaurant food safety inspection analytics charts`
- `day-47-restaurant-food-safety-inspection-analytics/outputs/charts/01_monthly_trend.png` — 168,194 B
- `day-47-restaurant-food-safety-inspection-analytics/outputs/charts/02_grade_score_by_inspection_type.png` — 165,397 B
- `day-47-restaurant-food-safety-inspection-analytics/outputs/charts/03_critical_violations.png` — 228,140 B
- `day-47-restaurant-food-safety-inspection-analytics/outputs/charts/04_repeat_violations.png` — 178,919 B
- `day-47-restaurant-food-safety-inspection-analytics/outputs/charts/05_reinspection_and_closures.png` — 173,375 B

### 02-screenshots (1 files, 791,708 B)
Destination directory in repo: `day-47-restaurant-food-safety-inspection-analytics/screenshots/`
Commit: `Day 47: dashboard screenshot`
- `day-47-restaurant-food-safety-inspection-analytics/screenshots/dashboard.png` — 791,708 B

### 03-root-readme (1 files, 94,104 B)
Destination directory in repo: `(repo root)`
Commit: `Day 47: root README progress (Day 47 done, 48-60 planned)`
- `README.md` — 94,104 B

### 04-root-changelog (1 files, 51,503 B)
Destination directory in repo: `(repo root)`
Commit: `Day 47: changelog entry`
- `CHANGELOG.md` — 51,503 B

### 05-data (2 files, 15,532 B)
Destination directory in repo: `day-47-restaurant-food-safety-inspection-analytics/data/`
Commit: `Day 47: data provenance (NYC DOHMH 43nn-pn8j, exact aggregates + 10% CAMIS sample)`
- `day-47-restaurant-food-safety-inspection-analytics/data/README.md` — 5,643 B
- `day-47-restaurant-food-safety-inspection-analytics/data/data_source.json` — 9,889 B

### 06-data-raw (14 files, 248,328 B)
Destination directory in repo: `day-47-restaurant-food-safety-inspection-analytics/data/raw/`
Commit: `Day 47: raw exact aggregates and CAMIS-cluster sample (Jan 2025-Nov 2026)`
- `day-47-restaurant-food-safety-inspection-analytics/data/raw/action_counts.csv` — 353 B
- `day-47-restaurant-food-safety-inspection-analytics/data/raw/borough_counts.csv` — 142 B
- `day-47-restaurant-food-safety-inspection-analytics/data/raw/borough_critical.csv` — 483 B
- `day-47-restaurant-food-safety-inspection-analytics/data/raw/critical_flag_counts.csv` — 82 B
- `day-47-restaurant-food-safety-inspection-analytics/data/raw/cuisine_counts.csv` — 1,733 B
- `day-47-restaurant-food-safety-inspection-analytics/data/raw/grade_row_counts.csv` — 70 B
- `day-47-restaurant-food-safety-inspection-analytics/data/raw/inspection_type_counts.csv` — 1,757 B
- `day-47-restaurant-food-safety-inspection-analytics/data/raw/month_critical.csv` — 1,751 B
- `day-47-restaurant-food-safety-inspection-analytics/data/raw/month_inspection_type.csv` — 27,922 B
- `day-47-restaurant-food-safety-inspection-analytics/data/raw/monthly_counts.csv` — 449 B
- `day-47-restaurant-food-safety-inspection-analytics/data/raw/nyc_restaurant_inspections_sample.csv.gz` — 186,706 B
- `day-47-restaurant-food-safety-inspection-analytics/data/raw/violation_code_counts.csv` — 2,307 B
- `day-47-restaurant-food-safety-inspection-analytics/data/raw/violation_lookup.csv` — 21,477 B
- `day-47-restaurant-food-safety-inspection-analytics/data/raw/zip_counts.csv` — 3,096 B

### 07-data-processed (18 files, 177,426 B)
Destination directory in repo: `day-47-restaurant-food-safety-inspection-analytics/data/processed/`
Commit: `Day 47: processed trend, grade, repeat and re-inspection tables`
- `day-47-restaurant-food-safety-inspection-analytics/data/processed/action_mapping.csv` — 459 B
- `day-47-restaurant-food-safety-inspection-analytics/data/processed/borough_summary.csv` — 1,180 B
- `day-47-restaurant-food-safety-inspection-analytics/data/processed/closures_summary.csv` — 1,461 B
- `day-47-restaurant-food-safety-inspection-analytics/data/processed/critical_summary.csv` — 2,291 B
- `day-47-restaurant-food-safety-inspection-analytics/data/processed/cuisine_summary.csv` — 12,058 B
- `day-47-restaurant-food-safety-inspection-analytics/data/processed/data_quality.csv` — 15,601 B
- `day-47-restaurant-food-safety-inspection-analytics/data/processed/grade_distribution.csv` — 1,874 B
- `day-47-restaurant-food-safety-inspection-analytics/data/processed/inspection_type_summary.csv` — 2,975 B
- `day-47-restaurant-food-safety-inspection-analytics/data/processed/inspections_sample.csv.gz` — 83,887 B
- `day-47-restaurant-food-safety-inspection-analytics/data/processed/monthly_grade_mix.csv` — 1,946 B
- `day-47-restaurant-food-safety-inspection-analytics/data/processed/monthly_trend.csv` — 1,085 B
- `day-47-restaurant-food-safety-inspection-analytics/data/processed/reinspection_intervals.csv` — 854 B
- `day-47-restaurant-food-safety-inspection-analytics/data/processed/repeat_by_code.csv` — 16,440 B
- `day-47-restaurant-food-safety-inspection-analytics/data/processed/repeat_summary.csv` — 630 B
- `day-47-restaurant-food-safety-inspection-analytics/data/processed/sample_validation.csv` — 4,671 B
- `day-47-restaurant-food-safety-inspection-analytics/data/processed/score_distribution.csv` — 906 B
- `day-47-restaurant-food-safety-inspection-analytics/data/processed/violation_summary.csv` — 20,885 B
- `day-47-restaurant-food-safety-inspection-analytics/data/processed/zip_summary.csv` — 8,223 B

### 08-day-root (15 files, 148,818 B)
Destination directory in repo: `day-47-restaurant-food-safety-inspection-analytics/`
Commit: `Day 47: README, brief, plan, checkpoints and config`
- `day-47-restaurant-food-safety-inspection-analytics/README.md` — 9,692 B
- `day-47-restaurant-food-safety-inspection-analytics/research_brief.md` — 28,165 B
- `day-47-restaurant-food-safety-inspection-analytics/plan.md` — 51,018 B
- `day-47-restaurant-food-safety-inspection-analytics/test_report.md` — 14,285 B
- `day-47-restaurant-food-safety-inspection-analytics/checkpoint-stage1-researcher.md` — 3,696 B
- `day-47-restaurant-food-safety-inspection-analytics/checkpoint-stage2-planner.md` — 7,317 B
- `day-47-restaurant-food-safety-inspection-analytics/checkpoint-stage3-coder.md` — 6,953 B
- `day-47-restaurant-food-safety-inspection-analytics/checkpoint-stage4-tester.md` — 2,959 B
- `day-47-restaurant-food-safety-inspection-analytics/checkpoint-stage5-optimizer.md` — 4,996 B
- `day-47-restaurant-food-safety-inspection-analytics/publisher_handoff.md` — 15,978 B
- `day-47-restaurant-food-safety-inspection-analytics/pyproject.toml` — 714 B
- `day-47-restaurant-food-safety-inspection-analytics/requirements.txt` — 558 B
- `day-47-restaurant-food-safety-inspection-analytics/.gitignore` — 144 B
- `day-47-restaurant-food-safety-inspection-analytics/.pre-commit-config.yaml` — 1,280 B
- `day-47-restaurant-food-safety-inspection-analytics/LICENSE` — 1,063 B

### 09-docs (1 files, 16,110 B)
Destination directory in repo: `day-47-restaurant-food-safety-inspection-analytics/docs/`
Commit: `Day 47: methods and caveats`
- `day-47-restaurant-food-safety-inspection-analytics/docs/methods_and_caveats.md` — 16,110 B

### 10-notebooks (1 files, 136,819 B)
Destination directory in repo: `day-47-restaurant-food-safety-inspection-analytics/notebooks/`
Commit: `Day 47: analysis notebook (executed, 0 errors)`
- `day-47-restaurant-food-safety-inspection-analytics/notebooks/analysis.ipynb` — 136,819 B

### 11-outputs-insights (1 files, 10,315 B)
Destination directory in repo: `day-47-restaurant-food-safety-inspection-analytics/outputs/`
Commit: `Day 47: insights summary`
- `day-47-restaurant-food-safety-inspection-analytics/outputs/insights_summary.md` — 10,315 B

### 12-src (6 files, 124,639 B)
Destination directory in repo: `day-47-restaurant-food-safety-inspection-analytics/src/`
Commit: `Day 47: pipeline, metrics, charts and dashboard`
- `day-47-restaurant-food-safety-inspection-analytics/src/__init__.py` — 62 B
- `day-47-restaurant-food-safety-inspection-analytics/src/metrics.py` — 33,048 B
- `day-47-restaurant-food-safety-inspection-analytics/src/data_pipeline.py` — 52,670 B
- `day-47-restaurant-food-safety-inspection-analytics/src/make_charts.py` — 17,662 B
- `day-47-restaurant-food-safety-inspection-analytics/src/app.py` — 20,639 B
- `day-47-restaurant-food-safety-inspection-analytics/src/requirements.txt` — 558 B

### 13-tests (6 files, 36,815 B)
Destination directory in repo: `day-47-restaurant-food-safety-inspection-analytics/tests/`
Commit: `Day 47: tests (38 passed, coverage 76.88%)`
- `day-47-restaurant-food-safety-inspection-analytics/tests/conftest.py` — 1,684 B
- `day-47-restaurant-food-safety-inspection-analytics/tests/test_metrics.py` — 15,396 B
- `day-47-restaurant-food-safety-inspection-analytics/tests/test_pipeline.py` — 5,311 B
- `day-47-restaurant-food-safety-inspection-analytics/tests/test_offline.py` — 2,184 B
- `day-47-restaurant-food-safety-inspection-analytics/tests/test_make_charts.py` — 5,304 B
- `day-47-restaurant-food-safety-inspection-analytics/tests/test_smoke.py` — 6,936 B

## Known gaps / next step
- Blocking: none. Parent-only: confirm live head 6d91097 full SHA,
  diff groups 03–04 vs live, upload 01–13 in order (dotfiles in 08
  included), verify live page renders (5 charts + screenshot) + CI,
  append day-log live entry. Caveats: an inspection score/grade is
  a point-in-time result for one visit under outcome-dependent
  re-inspection (better scores ~11–13 months, worse sooner; B/C
  only from re-inspections, two chances at an A); Z/P/N are pending
  states, not grades, and recent months are right-censored;
  rolling active-establishments-only coverage (closed/inactive
  drop out, history included) confounds the monthly rise; one
  source row is one citation, not one inspection; counts ≠ rates
  (no population denominator, cuisine owner-provided); repeats are
  window-truncated and inspection-count confounded; the modulo
  sample is deterministic — cluster-robust intervals show the
  diffs are consistent with cluster sampling variation but cannot
  prove zero modulo-correlated bias, so borough/cuisine sample
  reads carry the quantified composition uncertainty; scores are
  post-adjudication and drift, so a re-fetch will not byte-match.
  This project does not rank individual restaurants by safety and
  publishes no "worst restaurants" list.

