# Insights summary — Day 49 Predictive Machine Maintenance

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

All figures are from the committed processed CSVs. Test split: 2,000
records, 68 failures (3.39%); validation: 2,000 records, 68 failures;
train: 6,000 records, 203 failures. PR-AUC random baseline = prevalence
0.034. Accuracy is never the headline (never-alert = 96.61% accuracy,
0 failures caught).

## Q1 — Prevalence and label quality

Failures 339/10,000 (3.39%). By Type: L 235/6,000 (3.92%),
M 83/2,997 (2.77%), H 21/1,003
(2.09%). Modes: TWF 46, HDF 115, PWF 95,
OSF 98, RNF 19 (sum 373 > 339; 24 rows carry >=2 modes). Documentation
disagrees with the CSV (TWF 51 documented, RNF 5 documented, Type mix
50/30/20 documented, UDI vs UID) and `Machine failure` is not the OR of
modes (9 modeless failures; 18 RNF-flagged non-failures). Disclosed in
`data_quality.csv`; data not repaired.

## Q2 — ML vs rules vs trivial (test, 68 failures)

| model | PR-AUC | TP | FP | FN | precision | recall |
|---|---:|---:|---:|---:|---:|---:|
| never_alert | - | 0 | 0 | 68 | 0.000 | 0.000 |
| rules_strict | - (binary) | 60 | 0 | 8 | 1.000 | 0.882 |
| rules_plus_twf | - (binary) | 67 | 158 | 1 | 0.298 | 0.985 |
| logreg_raw | 0.409 | 40 | 81 | 28 | 0.331 | 0.588 |
| logreg_engineered | 0.413 | 43 | 92 | 25 | 0.319 | 0.632 |
| random_forest_engineered (primary) | 0.887 | 55 | 3 | 13 | 0.948 | 0.809 |

Primary selected by validation PR-AUC (0.847 vs 0.424
engineered logreg, 0.407 raw; no tie-break needed). Primary
test PR-AUC 0.887, bootstrap 95% CI
[0.806, 0.954]. Plainly:
**ML does not beat the published rules** at the operating point — rules
strict catches more failures (60 vs 55) with zero
false alerts. Adding the wear>=200 window catches 67/68 but at
precision 0.298 (158 false alerts).

## Q3 — Rule recovery

Engineered vs raw logistic (identical config): validation PR-AUC
0.424 vs 0.407; test 0.413 vs
0.409 — a small gain. The random forest (engineered) reaches
test PR-AUC 0.887 by approximating the rule thresholds.
Permutation importance (validation PR-AUC drop) lines up with the known
rules: rotational speed 0.301, temp_diff_K
0.189, overstrain_ratio
0.144, power_W
0.089, tool wear
0.045, torque
0.025; Type/temperature levels ~0. This is
rule recovery, labelled as such wherever engineered models appear.

## Q4 — Alert budget and operating threshold

Primary model, test: top 1% (20 alerts) TP 19,
precision 0.950, recall
0.279; top 2% (40) TP
38, precision 0.950,
recall 0.559; top 5% (100) TP
61, precision 0.610, recall
0.897, lift 17.9x prevalence;
top 10% (200) TP 65, precision
0.325, recall
0.956. Beside it, rules strict is a
single point: 60 alerts, precision 1.000,
recall 0.882 — better precision at a smaller budget than any
ML row. Operating threshold 0.242146 minimises the labelled
illustrative 10:1 cost on validation (TP 54, FP 4,
FN 14); 5:1 picks the same threshold, 20:1 picks
0.017250 (validation TP 61, FP 110,
FN 7). The 10:1 ratio is an assumption, not measured cost data.

## Q5 — Per-mode ceiling (test, denominator mode and failure)

Primary: TWF 0/7, HDF 25/26, PWF 13/15, OSF 18/20, RNF 0/0 (5 RNF-flagged
test rows, all labelled non-failure, so no denominator). Rules strict:
TWF 0/7, HDF/PWF/OSF all caught, RNF 0/0. Rules plus wear window: TWF 7/7
at the precision cost in Q2. Random failures (RNF) and part of tool-wear
failure (TWF) are unpredictable by construction and cap achievable recall.

## Q6 — Calibration and priority list

Platt calibration fitted on validation; on test, Brier calibrated
0.008686 vs uncalibrated 0.008204 — calibration
did not improve held-out Brier here, reported plainly. Reliability bins
are in `calibration_bins.csv` (most test records sit in the lowest bin;
mid-range bins have single-digit counts, so bin rates are noisy). Only
the calibrated score is called a probability/risk; Platt scaling is
monotonic, so rankings, alert budgets and PR-AUC are unchanged. The
priority list is the top 50 held-out test records by calibrated score
(all 50 above the chosen threshold; 48/50 post-hoc failures, post-hoc
columns suffixed and hidden by default in the dashboard). It ranks
anonymous simulated records: a demonstration artefact, not work orders.
