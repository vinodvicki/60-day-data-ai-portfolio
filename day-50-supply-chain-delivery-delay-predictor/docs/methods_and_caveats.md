# Methods and caveats — Day 50

## Label

Late = outgoing (final delivery) leg total effective duration >
total planned duration, summing RCS/DEP/RCF/DLV stages present
(minutes). 1,105/3,942 = 28.03%. Sensitivity labels: DLV-stage-only
late 29.60%, any-leg late 47.44% (context only). Summing all legs
would double-count parallel incoming legs, so it is not used.

## Leakage audit

Allowed features: planned durations (`*_p`), `*_hops`, `legs`, and
aggregates derived from them (stage shares, log totals, incoming
max/mean/spread, outgoing-vs-incoming). Excluded: all 32 effective
durations (`*_e`) — the label is a deterministic function of
outgoing `_e` vs `_p`, so any `_e` feature is direct leakage —
plus `nr`, `*_legid`, and masked `*_place` airport IDs (high
cardinality, up to 185 distinct values, no geography; excluding
them may understate achievable performance). Guarded by
`tests/test_features.py::test_no_leakage_columns_in_matrices`.

## Split and selection

No timestamps or shipment groups exist, so time/group splits are
impossible; stratified 60/20/20 (train 2,364 / validation 789 /
test 789, seed 42, sorted by `nr` first) keeps prevalence matched
(28.05% / 28.01% / 28.01%). Candidates (logistic raw, logistic
engineered, random forest engineered, hist-gradient-boosting
engineered) compared by 5-fold stratified CV PR-AUC on
train+validation: 0.512 / 0.542 / **0.585** / 0.570. Primary =
random forest engineered. Threshold from validation only:
0.210 at 5:1 missed-late:false-alert cost (labelled assumption);
F1-optimal validation threshold 0.133 for reference. Platt
calibration fitted on validation. Test touched once.

## Results (test, 789 shipments, 221 late)

Primary PR-AUC 0.564 (bootstrap 95% CI [0.506, 0.628], 1,000
resamples seed 42), ROC-AUC 0.727, Brier 0.1685 (Platt 0.1684).
Prevalence baseline PR-AUC 0.280; hops ≥ 2 rule 0.276 (TP 97,
FP 260, FN 124, TN 308). At threshold 0.210: TP 166, FP 262,
FN 55, TN 306, precision 0.388, recall 0.751, alert rate 54.2%,
expected cost 0.681/shipment under the 5:1 assumption.
Precision@5/10/20% = 30/39 = 0.769, 59/79 = 0.747, 93/158 =
0.589. Scenario precision at 5/10/20% prevalence = 0.079 / 0.153
/ 0.289 (sensitivity/FPR held fixed). Per-segment PR-AUC ranges
from 0.743 (shortest planned quartile) to 0.325 (longest); the
3-hop segment has only 6 test shipments and 0 positives — do not
interpret it. Coverage 86.87% (`src/`; `app.py` via smoke test).

## Caveats

One forwarding company, five months, airfreight only, anonymised.
Planned durations are route-map milestone windows with large
buffers (median planned 7,178 min vs effective 5,311 min), so
"late" is plan overrun, not customer lateness, and absolute delay
minutes inherit that definition. No timestamps → no seasonality
or drift assessment; random-split performance may overstate
deployment performance. No carrier/mode/weight/product fields, so
segments are route structure only. Mitigation ideas are
hypotheses requiring live trials; nothing here is causal or
production-ready.
