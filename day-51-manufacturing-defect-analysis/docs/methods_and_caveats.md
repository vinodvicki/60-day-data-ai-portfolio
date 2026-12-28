# Methods and caveats — Day 51 Manufacturing Defect Analysis

## Data and label

Steel Plates Faults (UCI 198, Buscema, Terzi & Tastle 2010, DOI
10.24432/C5J88N, CC BY 4.0), downloaded 2026-12-28; raw files
committed verbatim with SHA-256 in `data/data_source.json`
(`Faults.NNA` 299,482 B `08994f5b…fb55`, matching the research
brief's secondary-source cross-check; zip 100,890 B `cb8eb985…3919`).
1,941 rows × 34 columns asserted exactly; 27 features + 7 binary
indicators in file order (raw spellings `Length_of_Conveyer`,
`K_Scatch` preserved). The label is the single indicator equal to 1,
derived only after asserting all indicator values ∈ {0,1} and all
row sums = 1 (0 violations — the pipeline stops and reports
otherwise; no silent argmax). No missing values, duplicates, or
constant columns. `TypeOfSteel_A300 + TypeOfSteel_A400 = 1` on every
row. Class counts: Other_Faults 673, Bumps 402, K_Scatch 391,
Z_Scratch 190, Pastry 158, Stains 72, Dirtiness 55.

## Honesty caveats (load-bearing, not footnotes)

- **Faults only:** no defect-free plates, no production denominator →
  shares among recorded faults only; no defect rate, yield, or
  quality-rate claim is possible from this source.
- **No timestamps** or plate/shift/machine IDs → no time-series
  sensors, no control chart over time (the roadmap skill is not
  satisfiable here); row order is never treated as time. No spec
  limits, severity, or cost fields.
- **Other_Faults catch-all** is the largest class (34.67%): reframe
  "fix the top 3" as split/characterise Other_Faults plus act on the
  largest named types (Bumps, K_Scatch).
- **Inspection signatures, not process prediction:** geometry,
  luminosity and derived indexes measure the fault itself; only steel
  type, thickness, conveyor length are upstream context. No causal
  language for process variables anywhere.
- One undocumented source donated 2010-10-25; derived-index formulas
  undocumented (empirical redundancy reported instead: top
  |Spearman| pairs 0.989, 0.977, 0.909). Not a production QC system.

## Pareto (Q1)

Counts descending with share among recorded faults and cumulative
share (`class_summary.csv` is the single source). Top-2 55.38%,
top-3 75.53%, always with the catch-all caveat attached.

## Associations (Q2)

Steel type × fault type: contingency table, chi-square, Cramér's V,
adjusted standardised residuals, fault mix within A300/A400.
Thickness and conveyor length by fault type: median/IQR,
Kruskal–Wallis with epsilon-squared = (H − k + 1)/(n − k). Every
feature vs fault type likewise (Cramér's V for the two steel
one-hots, epsilon-squared otherwise), grouped as
geometry/position, luminosity, process context, derived indexes.
Benjamini–Hochberg FDR within each family (3 process tests; 27
feature tests); effect size and n beside every p-value. P-values
below 5×10⁻⁷ print as 0.000000 at 6 dp and are reported as
p < 0.000001. Confounding checked first: thickness distribution and
thickness bands by steel type (median 70 vs 40; ≤50 band 0.64% of
A300 vs 70.45% of A400 faults).

## Classification (Q3)

Stratified 60/20/20 train/validation/test, seed 42, two-stage
(80/20 holdout, then 75/25 of the remainder): 1,164/388/389 rows,
per-class counts in `split_summary.csv` (test Dirtiness 11, Stains
14 — counts beside every per-class figure). No timestamps/groups
exist, so random-split performance may overstate deployment
performance; disclosed, not hidden.

Baselines first: majority dummy (test macro-F1 0.074, accuracy
0.347) and stratified dummy (0.126). Candidates, all-27 features,
class-weight balancing, seed 42, `n_jobs=1`, no SMOTE/resampling:
multinomial logistic regression (StandardScaler, C=1.0, max_iter
1000, `TypeOfSteel_A400` dropped inside the linear pipeline since
A300+A400=1), random forest (300 trees, balanced subsample),
histogram gradient boosting (max_iter 300, learning_rate 0.05,
balanced). Selection: 5-fold stratified CV macro-F1 **on train
only** (HGB 0.808 ± 0.035 > RF 0.790 ± 0.012 > LR 0.664 ± 0.008).
No refit on train+validation; the train-fitted winner is tested
once. Validation used once for sanity and the descriptive
confidence/abstention curve; **no threshold tuned** (multiclass
argmax). Test reporting: macro-F1 primary (0.787, bootstrap 95% CI
[0.728, 0.831], 1,000 resamples, seed 42), balanced accuracy 0.780,
accuracy 0.784 (context only), macro PR-AUC one-vs-rest 0.862
(per-class average precision, prevalence as its baseline), log loss
1.022, per-class precision/recall/F1 with support, confusion matrix
counts + row shares. All candidates' test scores reported
(pre-registered in the plan; never used for selection). Dummy log
losses (≈23.5/28.0) reflect one-hot/near-one-hot dummy probabilities
under sklearn's epsilon clipping and are not meaningful risk scores.

Permutation importance on validation (10 repeats, seed 42, macro-F1
drop), individual plus grouped (process context / derived indexes /
geometry-position / luminosity; process context is 3 variables in 4
columns because steel type is a one-hot pair).

## Ablations (locked before test)

Same candidates × three feature sets, CV-on-train + validation
compared; test descriptive for the winning family only: all-27
(primary), raw-14 (first 14, excludes 13 derived indexes),
no-position-23 (all-27 minus X/Y min/max). Winner HGB: raw-14 test
0.808 / validation 0.821 vs all-27 test 0.787 / validation 0.791 —
derived features do not clearly earn their keep; no-position test
0.771 (−0.016) flags mild absolute-position dependence as a
deployment risk. Neither ablation re-selects the shipped model.

## Anomaly / review queue (Q4, descriptive)

IsolationForest (300 trees, seed 42, `n_jobs=1`, robust-scaled
all-27) fitted on train only; flag threshold = 95th percentile of
train scores, applied unchanged to test (12/389 flagged, 3.1%).
Sensitivity: Mahalanobis distance with Ledoit–Wolf covariance on
robust-scaled raw-14 (scaling first so the huge Y-coordinate scale
does not dominate), own train 95th-percentile threshold (12/389;
overlap 6, Jaccard 0.333). Flag rates by true/predicted class and
overlap with errors/low confidence reported in
`anomaly_flags.csv` and the insights summary. **No ground truth:**
no anomaly precision/recall/F1, flagged ≠ faulty (every row is
already a fault).

## Leakage audit

The 7 indicators and the derived label never enter any feature
matrix: single source of column lists in `src/features.py`,
`assert_no_leakage` called for every feature set and candidate, and
an explicit test asserting disjointness for all three feature sets.
No target encoding, no resampling before splitting, scalers fitted
inside pipelines/CV folds or on train only, anomaly thresholds from
train only, selection on train CV only, validation never selects,
test touched once after locking.

## Determinism and reproducibility

Seed 42 everywhere, `n_jobs=1`, file row order preserved (documented
non-temporal), processed floats 6 dp, prediction probabilities
10 dp, sorted/stable outputs. `python -m src.data_pipeline
--offline` rebuilds all 15 processed CSVs from committed raw with
no network, byte-identically (hash-verified in
`tests/test_offline.py`). Note: histogram gradient boosting makes
the full pipeline take ~6 minutes on this machine; that is the
plan-specified configuration, not a hang.

## What a real QC system would need

A production denominator (all plates inspected) by steel type /
thickness / conveyor; timestamps with line/shift/machine IDs for
control charts and drift monitoring; spec limits, severity and
cost; a split taxonomy replacing Other_Faults; calibrated
probabilities and a costed review policy; prospective validation on
current production with a time-based split before any automated
disposition. None of that is claimed here.
