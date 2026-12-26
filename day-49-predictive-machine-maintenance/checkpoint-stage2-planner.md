# Checkpoint — Stage 2 Planner (Day 49, 2026-12-26)

## What was produced
- `plan.md` in this folder: problem/audience, Q1–Q6, frozen AI4I 2020
  data/leakage design copied from the brief, pipeline spec with hard
  assertions and `--offline` byte-identical rebuild, exact modelling/
  evaluation design (§4), exact file tree mirroring Day 48 (§5),
  5 chart specs + Streamlit dashboard spec (§6), test list with
  coverage floor 70 (§7), §8 success checklist (incl. orchestrator
  validate 11/11), brief differences (§9), verbatim caveat wording
  (§10). Plus this checkpoint. No code, no data fetched, no root
  README/CHANGELOG edits, nothing pushed to GitHub.

## Verified numbers / inputs reused
- Brief inputs verbatim, no re-search: AI4I 2020, UCI dataset 601,
  S. Matzka (2020), DOI 10.24432/C5HS5C, **CC BY 4.0**, paper DOI
  10.1109/AI4I49448.2020.00023; download
  https://archive.ics.uci.edu/static/public/601/ai4i+2020+predictive+maintenance+dataset.zip
  HEAD-checked HTTP 200, zip ≈509.9 KB, `ai4i2020.csv` ≈522 KB,
  10,000×14, no missing values, synthetic, no timestamp/machine ID
  (contemporaneous classification, not forecasting/RUL).
- Header `UDI,Product ID,Type,Air temperature [K],Process temperature
  [K],Rotational speed [rpm],Torque [Nm],Tool wear [min],Machine
  failure,TWF,HDF,PWF,OSF,RNF`; inputs = `Type` + 5 process variables
  only; `UDI`/`Product ID`/mode columns are leakage, never features.
- Rules verbatim: HDF temp-diff <8.6 K ∧ speed <1,380 rpm; PWF power
  torque×speed(rad/s) <3,500 W or >9,000 W; OSF wear×torque >11,000
  (L)/12,000 (M)/13,000 (H); TWF random replace-or-fail at wear
  200–240 min; RNF 0.1% random. Prevalence 339/10,000 = 3.39%,
  never-alert accuracy 96.61%, PR-AUC random baseline 0.034.
- Secondary counts frozen as coder hard assertions (static file):
  modes TWF 46/HDF 115/PWF 95/OSF 98/RNF 19, `Type` L 6,000/M 2,997/
  H 1,003; discrepancies to disclose, data not repaired: documented
  TWF 51/RNF 5, `Machine failure` ≠ OR of modes (≈9 modeless
  failures, ≈18 RNF-flagged non-failures — exact counts computed),
  documented `Type` 50/30/20, `UDI` vs `UID`.
- Day 48 precedent inspected: tree shape, exactly 5 charts,
  `docs/methods_and_caveats.md`, `data/data_source.json`, checkpoint
  naming stage1–stage5, `pyproject.toml` (ruff/black 88, mypy
  strict-by-default from inside day folder), `.gitignore` (no `data/`
  pattern), `.pre-commit-config.yaml`, LICENSE (MIT Victor). Pins
  reused verbatim in both `requirements.txt` files (pandas 3.1.1,
  numpy 2.5.5, matplotlib 3.11.2, plotly 7.1.0, streamlit 1.67.0,
  requests 2.34.2, pytest 9.2.0, pytest-cov 7.1.0, jupyter 1.1.1,
  nbformat 5.11.1, scikit-learn 1.9.1, scipy 1.18.1; dev ruff 0.17.4 /
  black 26.10.1 / mypy 2.4.1); per-day `.venv` via hardlink-copy of
  Day 48 venv or fresh venv + pins. sklearn only — no SMOTE/XGBoost/
  SHAP, no new dependency.

## Key decisions
- File tree (56 files final): raw = `ai4i2020.csv` committed
  byte-for-byte (≈522 KB, committable under 1 MB/file + 5 MB/day; no
  `.gitignore` data rule needed); processed = split_summary,
  data_quality, class_and_type_summary, cv_summary, model_metrics,
  alert_budget, threshold_sweep, calibration_bins, per_mode_recall,
  permutation_importance, validation_predictions, test_predictions,
  priority_list; src = data_pipeline + features + model + metrics +
  make_charts + app; tests = conftest + 7 files; exactly 5 charts;
  notebook, screenshot, checkpoints stage1–5, test_report,
  publisher_handoff.
- Split/evaluation frozen: stratified 60/20/20 train/validation/test
  seed 42 (≈203/68/68 failures) + stratified 5-fold CV inside train
  only (PR-AUC stability, no tuning); preprocessing train-fitted via
  sklearn pipelines; validation used for primary selection + Platt
  calibration + threshold choice (reuse disclosed), test touched once.
- Models exactly: never-alert; `rules_strict` (HDF∨PWF∨OSF) headline
  comparator; `rules_plus_twf` (∨ wear ≥200); logistic regression raw
  vs engineered (identical config `C=1.0`, balanced, scaled — pair
  isolates engineered effect); random forest engineered (500 trees,
  leaf 2, sqrt, balanced_subsample, seed 42, `n_jobs=1`). Engineered
  = `temp_diff_K`, `power_W` (×2π/60), `overstrain_ratio` (per-type
  threshold), disclosed as rule recovery. Resampling banned; class
  weights + threshold moving only. Primary = best validation PR-AUC,
  0.005 tie-break toward simpler (logreg_raw > logreg_engineered > RF).
- Metrics frozen: PR-AUC headline (baseline 0.034 stated), ROC-AUC
  secondary/flattering, precision/recall/F1 with TP/FP/FN + test
  positives, Wilson 95% intervals, primary PR-AUC bootstrap CI
  (2,000, seed 42), accuracy reference-column only beside never-alert
  96.61%; alert-budget table top 1/2/5/10% of test (20/40/100/200
  alerts, precision@budget/recall@budget/lift, score-desc/`UDI`-asc
  tie-break, ML models only — rules are binary operating points);
  operating threshold on validation minimising labelled illustrative
  10×FN+FP cost, full sweep committed with 5:1/20:1 sensitivity;
  calibration Platt-on-validation, test Brier + 10 fixed-width
  reliability bins calibrated vs uncalibrated, only calibrated score
  called probability; per-mode recall denominator mode ∧ failure=1
  with mismatch counts shown, TWF/RNF ceiling wording; permutation
  importance (validation, PR-AUC drop, 10 repeats) checked vs known
  rules.
- Priority list exact: top 50 **held-out test** records by calibrated
  risk score, `UDI` tie-break; `Product ID`/`UDI` included for
  traceability/actionability only, never features; sensor +
  engineered values, alert flag, input-computed rule flags, post-hoc
  outcome columns suffixed `_posthoc` and dashboard-hidden by default;
  labelled demonstration list over simulated records, not work orders.
- Assertions: shape/header/no-missing/`UDI` 1–10,000/`Product ID`
  letter = `Type`/counts/binary labels are hard assertions, plus
  computed HDF/PWF/OSF flags must exactly equal published columns —
  mismatch stops the build for orchestrator decision (static file,
  unlike Day 48's updating API). Determinism: seed 42, mergesort,
  frozen sort keys, 6-dp processed floats, single-threaded;
  `--offline` byte-identical, never touches `data_source.json`/raw.
- Quality gates: venv pinned, black+ruff, mypy from inside day folder,
  pytest `--cov=src --cov-fail-under=70`, orchestrator validate 11/11,
  notebook 0 errors (root from notebook location), Streamlit smoke
  fresh port 8502+ HTTP 200 + `/_stcore/health` + real screenshot,
  tester hand-validates precision@5%/recall@5% counts exactly and
  PR-AUC to <1e-4 from `test_predictions.csv` plus one priority-row
  engineered-value check; staging roles respected (publisher only
  touches GitHub, frozen-tree check, root README/CHANGELOG).

## Researcher check — differences flagged (plan §9, no send-back)
1. Split frozen 60/20/20 + train-only CV (brief left ratio open);
   validation reuse disclosed.
2. Model set/hyperparameters frozen; resampling banned outright
   (brief allowed inside-fold SMOTE).
3. Two binary rule baselines; rules excluded from ranked alert-budget
   table, shown as operating points.
4. Secondary counts upgraded to hard assertions + exact rule-column
   equality check (static published file).
5. Calibration operationalised (Platt on validation, fixed-width bins,
   Brier, probability wording rule); operating point frozen at
   labelled 10:1 cost with committed sensitivity sweep.
6. Priority list held-out-test-only top 50 (brief allowed all-records
   scoring); per-mode denominator frozen mode ∧ failure; Wilson +
   bootstrap uncertainty required (brief: ideally).
   Otherwise brief passed: source, licence, leakage rules, caveats
   sound. Fallback order unchanged (retry UCI → page/`ucimlrepo` →
   blocker report; SECOM switch needs sign-off; synthetic last resort
   only; no Kaggle).

## Known gaps
- Exact CSV bytes/SHA-256, exact label-vs-OR mismatch/overlap counts,
  split positive counts, primary-model identity, and all performance
  numbers resolve only at coder fetch/training; plan specifies
  handling and reporting for each. Whether ML beats the rule baseline
  is an open empirical question to report plainly either way.
- Headline findings cannot be drafted until the pipeline runs;
  README/insights numbers come from committed CSVs only.

## Next role's first step
Coder: create `.venv` (hardlink Day 48 or fresh + pins, verify
versions), then `src/features.py` (engineered quantities, rule flags,
leakage guard) and `src/data_pipeline.py` per plan §§2–3, run the
live UCI fetch with all §2 assertions, and report CSV bytes/SHA-256,
assertion results, exact discrepancy counts and rule-column match in
the stage-3 checkpoint before modelling, charts or app.
