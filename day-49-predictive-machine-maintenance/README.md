# Day 49 — Predictive Machine Maintenance

**Read this first.** This project uses the AI4I 2020 dataset: synthetic,
simulated milling-process records, not measurements from real machines. No
result here describes any real machine, factory, or failure rate, and nothing
here is a deployable maintenance system. The data have no timestamp and no
machine identity: this is contemporaneous classification — does this operating
state coincide with a failure label? — not forecasting, remaining-useful-life
estimation, or early warning with lead time. Three of the five failure modes
(heat dissipation, power, overstrain) are deterministic published rules on the
input features, so high model scores largely mean the model recovered the
simulator's rules. The documented-rule baseline is reported beside every ML
result.

![Dashboard](screenshots/dashboard.png)

## Data

AI4I 2020 Predictive Maintenance Dataset, UCI Machine Learning Repository
dataset 601, S. Matzka (2020), DOI 10.24432/C5HS5C, licence **CC BY 4.0**
(introductory paper DOI 10.1109/AI4I49448.2020.00023). Downloaded
2026-12-26T14:10:39Z from the UCI static zip; raw `data/raw/ai4i2020.csv`
committed byte-for-byte (522,048 bytes, SHA-256
`dc6630cd9b1f0f853922fad78a1b6436570d3f1ec863f1dd5c4340ac56bc8a8e`). Modifications: none to raw values; derived columns
only in processed files. The MIT `LICENSE` covers this project's code only
and does not relicense the dataset.

10,000 synthetic records x 14 columns; failures 339/10,000 = 3.39%. Inputs are
`Type` (L/M/H) plus five process variables; `UDI`, `Product ID` and the five
failure-mode columns (TWF/HDF/PWF/OSF/RNF) are never features. Documentation
discrepancies are disclosed, not repaired: TWF 46 in the CSV vs 51 documented,
RNF 19 vs 5 documented, Type counts L 6,000 / M 2,997 / H 1,003 vs documented
50/30/20, `Machine failure` is not exactly the OR of the modes (9 failures
with no mode; 18 mode-flagged non-failures, all RNF; 24 rows with multiple
modes), and the CSV header says `UDI` where the UCI table says `UID`.

## Headline findings (held-out test: 2,000 records, 68 failures)

Failures are 339 of 10,000 records (3.39%). A model that never alerts is
96.61% accurate and catches nothing, so accuracy is never the headline;
precision, recall and PR-AUC (random baseline 0.034) are reported with
TP/FP/FN counts.

- **The published rules beat the ML primary at its operating point.**
  Rules strict (HDF or PWF or OSF rule): TP 60, FP 0,
  FN 8 — precision 1.000, recall 0.882 of
  68 test failures. Primary model (random forest, engineered/rule-recovery
  features; chosen by validation PR-AUC 0.847 vs logreg raw
  0.407, logreg engineered 0.424): test PR-AUC
  0.887 (bootstrap 95% CI [0.806,
  0.954]; random baseline 0.034), and at the
  validation-chosen threshold 0.242: TP 55,
  FP 3, FN 13 — precision 0.948,
  recall 0.809. The forest approximates the rules; it does not
  beat knowing them.
- **Alert budget:** inspecting the primary model's top 5% (100 of 2,000)
  catches TP 61 at precision@5% 0.610 and
  recall@5% 0.897 (61 of 68 failures). Top 1% (20
  alerts): 19/20 precision 0.950.
  Rules strict gets precision 1.000 with only 60 alerts.
- **Engineered features barely help logistic regression:** test PR-AUC
  0.413 engineered vs 0.409 raw (identical config). The
  tree model exploits the rule thresholds far better — rule recovery, not
  real-machine skill.
- **Ceiling:** primary per-mode recall — HDF 25/26, PWF 13/15, OSF 18/20,
  TWF 0/7, RNF 0/0 (all 5 RNF-flagged test rows are labelled non-failure).
  Random failures (RNF) and part of tool-wear failure (TWF) are
  unpredictable by construction; a near-perfect score would indicate
  leakage, not skill.
- **Calibration did not improve held-out Brier:** calibrated
  0.008686 vs uncalibrated 0.008204 on test
  (Platt scaling fitted on validation). Scores are called probabilities
  only after that calibration check; otherwise they are rankings.
- **Priority list:** top 50 held-out test records by calibrated risk score
  (`data/processed/priority_list.csv`); 48 of the 50 are post-hoc failures.
  It ranks anonymous simulated records — a demonstration artefact, not a
  maintenance work order list.

## Charts

![Failure modes and prevalence](outputs/charts/01_failure_modes_and_prevalence.png)
![PR and ROC curves](outputs/charts/02_pr_roc_curves.png)
![Alert budget](outputs/charts/03_alert_budget.png)
![Per-mode recall](outputs/charts/04_per_mode_recall.png)
![Calibration and scores](outputs/charts/05_calibration_and_scores.png)

## Methods in brief

Stratified 60/20/20 train/validation/test split (seed 42; 203/68/68
failures); preprocessing fitted on train only via sklearn pipelines; no
resampling (class weights + threshold moving only); train-only stratified
5-fold CV PR-AUC as a stability check (means: logreg raw
0.443, logreg engineered 0.476,
random forest 0.890). Models: never-alert, two
documented-rule baselines, logistic regression raw vs engineered (identical
config), random forest engineered. Validation is used for primary selection,
Platt calibration and threshold choice (reuse disclosed); test is touched
once. The operating threshold minimises a labelled illustrative 10:1
missed-failure:false-inspection cost on validation — an assumption, not
measured cost data (5:1 picks the same threshold 0.242146; 20:1
picks 0.017250). ROC-AUC is secondary and flatters at low
prevalence (primary test ROC-AUC 0.983). Full detail:
`docs/methods_and_caveats.md`; Q1-Q6 answers: `outputs/insights_summary.md`.

## How to run

```bash
python3.12 -m venv .venv && .venv/bin/pip install -r requirements.txt
.venv/bin/python src/data_pipeline.py            # live UCI fetch + build
.venv/bin/python src/data_pipeline.py --offline  # rebuild from committed raw
.venv/bin/python src/make_charts.py
.venv/bin/streamlit run src/app.py
.venv/bin/python -m pytest --cov=src --cov-fail-under=70
```

Coverage: 83.10% (`--cov=src`; `src/app.py` is exercised by the Streamlit
smoke gate, not pytest). `requests`/`scipy` are pinned for portfolio
consistency and unused (fetch is stdlib; no SMOTE/XGBoost/SHAP).

## Limitations

Synthetic simulated data; contemporaneous classification, not forecasting;
deterministic-rule recovery dominates engineered-model scores; only 68 test
failures, so precision/recall are noisy (Wilson/bootstrap intervals in
`model_metrics.csv`); validation reuse for selection/calibration/threshold;
label documentation discrepancies disclosed above; no production, deployment
or real-machine claim anywhere.

## License

MIT (code only; dataset CC BY 4.0, attribution above).
