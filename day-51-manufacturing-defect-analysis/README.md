# Day 51 — Manufacturing Defect Analysis

> **60-Day Data Analytics + AI Portfolio, Day 51.** Quality-control
> Pareto of steel-plate fault categories, process-variable associations,
> an imbalanced multiclass fault-type classifier for inspection triage,
> and a descriptive atypical-fault review queue.

![Dashboard](screenshots/dashboard.png)

## Caveats, front and centre

- **Faults only.** Every one of the 1,941 rows is already a fault:
  there are no defect-free plates and no production denominator, so
  every share below is a share *among recorded faults*, never a defect
  rate, yield, or quality rate.
- **No timestamps** (no plate/shift/machine IDs either): no
  time-series or control-chart-over-time analysis is possible, and row
  order is never treated as time. No spec limits, severity, or cost.
- **`Other_Faults` is a heterogeneous catch-all and the largest class**
  (673, 34.67%). "Fix the top 3" is reframed: Bumps + K_Scatch are the
  largest *named* types; the first QC action for Other_Faults is to
  split/characterise it, not to "reduce" an undefined bucket.
- **Features measure the fault itself at inspection** (geometry,
  luminosity, derived indexes). Only steel type, plate thickness and
  conveyor length are upstream process context. Classifier performance
  means "the inspection signature identifies fault type" (triage), not
  "process variables predict quality problems". No causal claims.
- One undocumented source donated in 2010; derived-index formulas are
  undocumented and are not invented here. **Not a production QC system.**

## Dataset

Steel Plates Faults (UCI 198, Buscema, Terzi & Tastle 2010,
DOI [10.24432/C5J88N](https://doi.org/10.24432/C5J88N), **CC BY 4.0**
data licence; code is MIT — see [`LICENSE`](LICENSE)), downloaded
2026-12-28 from
`https://archive.ics.uci.edu/static/public/198/steel+plates+faults.zip`.
1,941 recorded faults, 27 features + 7 binary fault indicators
(`Pastry`, `Z_Scratch`, `K_Scatch` [sic], `Stains`, `Dirtiness`,
`Bumps`, `Other_Faults`); the single label is the one indicator equal
to 1, derived only after asserting every indicator ∈ {0,1} and every
row sum = 1 (0 violations). Raw `Faults.NNA` (299,482 B, SHA-256
`08994f5b…fb55`) and `Faults27x7_var` (497 B) are committed verbatim;
full hashes in [`data/data_source.json`](data/data_source.json).
No missing values, no duplicate rows, no constant columns.

![Pareto](outputs/charts/01_pareto_defect_categories.png)

## Key findings

- **Pareto (share among recorded faults):** Other_Faults 673 (34.67%),
  Bumps 402 (20.71%), K_Scatch 391 (20.14%), Z_Scratch 190 (9.79%),
  Pastry 158 (8.14%), Stains 72 (3.71%), Dirtiness 55 (2.83%).
  Top 2 = 55.38%, top 3 = 75.53% — but the top category is the
  catch-all, so concentration overstates actionable focus. Largest
  named types Bumps + K_Scatch together are 40.86%.
- **Fault mix differs sharply by steel type** (chi-square Cramér's
  V = 0.586, BH-adjusted p < 0.000001): within A300 (n=777) Bumps are
  35.91% and Z_Scratch 22.14% of faults, K_Scatch 0.13% (1 fault);
  within A400 (n=1,164) K_Scatch are 33.51%, Bumps 10.57%, Z_Scratch
  1.55%. Other_Faults is ~34–35% in both. Steel type and thickness are
  confounded (median thickness A300 70 vs A400 40; 70.45% of A400
  faults are ≤50 thick vs 0.64% of A300), so neither association can
  be read in isolation — and neither is causal.
- **Thickness and conveyor length differ by fault type** (Kruskal–
  Wallis epsilon-squared 0.334 and 0.203, BH p < 0.000001): median
  thickness K_Scatch 40, Stains 50, Dirtiness 100; median conveyor
  length Pastry 1,648 and Bumps 1,624 vs ~1,356–1,372 for the rest.
- **Inspection-signature triage works, with a weak spot.** Winner by
  5-fold CV macro-F1 on train only: histogram gradient boosting
  (CV 0.808 ± 0.035). Held-out test (389 faults) **macro-F1 0.787**
  (bootstrap 95% CI [0.728, 0.831]), balanced accuracy 0.780, macro
  PR-AUC 0.862, vs majority-dummy macro-F1 0.074 and stratified-dummy
  0.126. Per-class test F1: K_Scatch 0.954 (n=78), Z_Scratch 0.919
  (n=38), Stains 0.857 (n=14), Other_Faults 0.755 (n=135), Dirtiness
  0.727 (n=11), Bumps 0.658 (n=81), Pastry 0.635 (n=32). The dominant
  confusion is Bumps ↔ Other_Faults (24 of 81 Bumps called Other;
  16 of 135 Other called Bumps) — exactly where the catch-all hurts.
- **Ablations:** raw-14 (dropping the 13 derived indexes) scored
  *higher* on validation (0.821 vs 0.791) and test (0.808 vs 0.787)
  despite lower CV (0.790 vs 0.808) — the derived features do not
  clearly earn their keep. Removing absolute X/Y position dropped
  test macro-F1 to 0.771 (−0.016): some location dependence, flagged
  as a deployment risk, not hidden. Test was never used to choose.
- **Probabilities are overconfident:** winner test log loss 1.022 is
  worse than random forest's 0.695 at similar macro-F1 (RF test
  0.797). Use the winner for argmax triage, not for calibrated risk.
- **Review queue is descriptive only.** IsolationForest (train-fitted,
  top-5% threshold) flags 12/389 test faults (3.1%); Mahalanobis also
  12, overlap 6 (Jaccard 0.333). Flagged cases were misclassified
  41.7% (5/12) vs 21.0% unflagged — exploratory context for a manual
  queue, with no anomaly ground truth and no precision/recall claim.

## Method in brief

Stratified 60/20/20 train/validation/test (1,164/388/389, seed 42;
no time/group split exists). Baselines first (majority, stratified
dummy). Candidates: multinomial logistic regression, random forest,
histogram gradient boosting — all-27 features, class-weight balancing,
no resampling, multiclass argmax (no threshold tuned). Selection by
CV macro-F1 on train only; validation for sanity + descriptive
confidence/abstention (keeping the most confident 80% of validation
raises accuracy 0.791 → 0.865, routing 78 cases to review); test
touched once. The 7 indicators never enter any feature matrix —
enforced by a leakage-guard test. Full detail:
[`docs/methods_and_caveats.md`](docs/methods_and_caveats.md),
[`outputs/insights_summary.md`](outputs/insights_summary.md).

## Visuals

![Process context](outputs/charts/02_fault_mix_by_process_context.png)
![Effect sizes](outputs/charts/03_feature_association_effect_sizes.png)
![Confusion matrix](outputs/charts/04_confusion_matrix.png)
![Per-class and anomaly flags](outputs/charts/05_per_class_performance_and_anomaly_flags.png)

## How to run

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python -m src.data_pipeline --offline   # rebuild 15 CSVs from committed raw
python -m src.make_charts
pytest tests/ -q --cov=src
streamlit run src/app.py
```

Tests: 27 passed, coverage 86.90% of `src/` (Streamlit `app.py` is
exercised by the smoke test/screenshot, not pytest — expected).
Notebook: [`notebooks/analysis.ipynb`](notebooks/analysis.ipynb)
(executed, 0 errors). Data inventory: [`data/README.md`](data/README.md).
