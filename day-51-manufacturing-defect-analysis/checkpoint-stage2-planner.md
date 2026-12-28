# Checkpoint — Stage 2 Planner (Day 51, 2026-12-28)

Produced: `plan.md` (only file besides this checkpoint), mirroring Day 50
plan structure (§1 problem/audience/questions, §2 data, §3 exact file
tree + per-file responsibilities, §4 analysis design, §5 determinism,
§6 processed tables/charts/dashboard, §7 pins + gates, §8 success
checklist, §9 risks).
Verified: primary data Steel Plates Faults UCI 198, CC BY 4.0, DOI
10.24432/C5J88N, 1,941 rows, 27 features + 7 fault indicators (label
only, never features), no timestamps, faults-only/no denominator,
Other_Faults catch-all largest (expected 673/34.67%). Design locked:
Pareto (share among faults + cumulative, catch-all reframed);
process associations (steel type/thickness/conveyor + geometry/
luminosity effect sizes, Cramér's V / epsilon-squared, BH-FDR, no
causal claims, steel–thickness confounding check); imbalanced
multiclass stratified 60/20/20 seed 42, majority + stratified baselines,
logistic/RF/HistGB, 5-fold CV macro-F1 selection on train only,
validation threshold n/a (argmax; descriptive abstention curve only),
test macro-F1 primary + bootstrap CI, per-class P/R/F1 with support,
macro PR-AUC one-vs-rest, confusion matrix; ablations all-27 vs raw-14
(excl. derived index/log/sigmoid) vs minus absolute X/Y (23);
IsolationForest + Mahalanobis descriptive anomaly flagging (train-fitted
95th-percentile threshold, no ground truth, no anomaly P/R); leakage-
guard test. Exactly 15 processed CSVs, 5 named charts (01 Pareto …
05 per-class + anomaly flags), Streamlit 5-tab dashboard reading
committed CSVs. Pins Day 50 verbatim (pandas==3.1.1 numpy==2.5.5
matplotlib==3.11.2 plotly==7.1.0 streamlit==1.67.0 requests==2.34.2
pytest==9.2.0 pytest-cov==7.1.0 jupyter==1.1.1 nbformat==5.11.1
scikit-learn==1.9.1 scipy==1.18.1, Python 3.12.3). Gates: black/ruff/
mypy clean, pytest + coverage, notebook 0 errors, offline byte-identical
rebuild, Streamlit smoke ≥8502 + real screenshot. Plan-vs-brief
differences noted in plan header (CV on train only; no refit before
test; abstention descriptive on validation).
Known gaps: none for planning; coder must verify counts/hashes from the
file (file wins over expected counts), A300+A400=1, and label row-sum
asserts — stop and report on any failure; SECOM fallback per brief only.
Next role first step: coder fetches the UCI zip, records SHA-256s,
asserts 1,941×34 + label construction, then builds exactly the §3 tree.
