# Methods and caveats — Day 49 Predictive Machine Maintenance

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

## Generating rules (published, thresholds fixed a priori)

- HDF: process - air temperature difference < 8.6 K and rotational speed
  < 1,380 rpm.
- PWF: power = torque x rotational speed (rad/s) < 3,500 W or > 9,000 W,
  speed in rad/s = rpm x 2pi/60.
- OSF: tool wear x torque > 11,000 (L) / 12,000 (M) / 13,000 (H) min*Nm.
- TWF: replace-or-fail at a randomly selected tool-wear time in
  200-240 min, outcome randomly assigned.
- RNF: 0.1% random failure regardless of parameters.

Computed HDF/PWF/OSF flags exactly equal the published columns on all
10,000 rows (hard assertion). Engineered features are exactly the rule
quantities (`temp_diff_K`, `power_W`, `overstrain_ratio` = wear x torque /
per-type threshold); engineered-model skill is rule recovery.

## Split, leakage, models

Stratified 60/20/20 train/validation/test on `Machine failure`, seed 42
(train 6,000/203 failures, validation 2,000/68, test 2,000/68).
Preprocessing (scaling, one-hot Type) fitted inside train only via sklearn
pipelines. `UDI`, `Product ID`, target and mode columns are never features
(allowlist + guard test). No resampling anywhere; class weights plus
threshold moving only; test prevalence untouched at 3.39%.

Models (frozen): never-alert; rules_strict (HDF or PWF or OSF);
rules_plus_twf (or wear >= 200); logistic regression raw and engineered
(identical: C=1.0, lbfgs, max_iter=1000, class_weight balanced, scaled
numerics, one-hot Type); random forest engineered (500 trees,
min_samples_leaf=2, max_features sqrt, balanced_subsample, seed 42,
n_jobs=1). Train-only stratified 5-fold CV PR-AUC means (SD): logreg raw
0.443 (0.035), logreg
engineered 0.476 (0.071),
random forest 0.890 (0.035).
No hyperparameter tuning anywhere.

## Selection, calibration, threshold

Primary = highest validation PR-AUC among ML models, ties within 0.005
toward simpler (logreg_raw > logreg_engineered > random forest). Result:
random_forest_engineered, validation PR-AUC 0.847 vs
0.424 / 0.407; no tie-break needed. Validation is
reused for selection, Platt calibration and threshold choice — disclosed
as a mild optimism source for validation figures; test touched once.

Platt scaling: logistic regression on the primary model's validation
scores. Only the calibrated score is called a probability/risk;
uncalibrated scores are ranking scores. Test Brier calibrated
0.008686 vs uncalibrated 0.008204; reliability
bins are 10 fixed-width bins in `calibration_bins.csv`. Monotonicity:
rankings, alert budgets and PR-AUC unchanged by calibration.

Operating threshold: validation minimiser of the labelled illustrative
cost 10 x FN + FP (threshold 0.242146); full sweep with 5:1 and
20:1 sensitivity in `threshold_sweep.csv` (5:1 same threshold; 20:1
0.017250). The 10:1 missed-failure:false-inspection ratio is
an assumption, not measured cost data. Non-primary ML models get
validation cost-chosen thresholds by the same rule; rule models use their
natural binary alert; thresholds never chosen on test.

## Metrics

PR-AUC (average precision) is the headline, random baseline prevalence
0.034 stated wherever it appears. ROC-AUC secondary, labelled flattering
at low prevalence. Precision/recall/F1 always with TP/FP/FN counts and
the 68 test positives; Wilson 95% intervals for precision/recall;
primary test PR-AUC bootstrap 95% CI (2,000 resamples, seed 42)
[0.806, 0.954]. Accuracy
appears only as a reference column beside never-alert 96.61% (full data;
test never-alert accuracy reference 0.966). Alert budgets: top
1/2/5/10% of test (20/40/100/200), score-descending with UDI-ascending
tie-break, ML models only (rules are binary operating points). Per-mode
recall denominator is mode=1 and Machine failure=1, with mode totals and
mismatch counts in the same table. Permutation importance: primary model,
validation, PR-AUC drop, 10 repeats, seed 42.

Score-bearing processed CSVs (predictions, priority list, threshold
sweep) use 10 decimal places; other processed floats 6 dp. At 6 dp,
Platt-calibrated scores tied and hand-recomputed PR-AUC differed by
1.26e-4 from the committed value; at 10 dp the difference is <1e-6,
inside the <1e-4 hand-validation gate. Metrics are computed at full
precision before rounding.

## Caveats (verbatim where quoted)

- Synthetic: simulated records, not real machines; no production claim.
- Not forecasting: no timestamp, no machine identity; contemporaneous
  classification only, no remaining-useful-life or lead time.
- Rule recovery: three modes are deterministic published rules; the rule
  baseline sits beside every ML result.
- Leakage: mode columns, UDI and Product ID never features.
- Prevalence/accuracy: 339/10,000 (3.39%); never-alert 96.61% accurate,
  catches nothing.
- Ceiling: RNF fully random, TWF partly random; near-perfect scores would
  indicate leakage.
- Label quality: documentation/CSV discrepancies verified and disclosed;
  target is `Machine failure` as published, never repaired.
- Probabilities/costs: probability wording only after Platt calibration
  and held-out check; 10:1 cost is a labelled illustrative assumption.
- Priority list: demonstration artefact over simulated held-out records,
  not a work order list; post-hoc columns suffixed `_posthoc`.

Coverage: 83.10% (`pytest --cov=src --cov-fail-under=70`); `src/app.py` is
exercised by the Streamlit smoke gate, not pytest.
