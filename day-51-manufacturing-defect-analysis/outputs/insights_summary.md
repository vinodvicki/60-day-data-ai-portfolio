# Insights summary — Day 51 Manufacturing Defect Analysis

All numbers trace to `data/processed/*.csv`. Standing caveats:
**faults only** (shares among 1,941 recorded faults, never defect
rates; no denominator), **no timestamps**, **Other_Faults is a
catch-all**, features are the fault's **inspection signature** (only
steel type / thickness / conveyor length are upstream process
context), associations only — no causal claims, not production QC.

## Q1 — Pareto: which categories dominate recorded faults?

| Fault type | Count | Share among faults | Cumulative |
|---|---:|---:|---:|
| Other_Faults (catch-all) | 673 | 34.67% | 34.67% |
| Bumps | 402 | 20.71% | 55.38% |
| K_Scatch | 391 | 20.14% | 75.53% |
| Z_Scratch | 190 | 9.79% | 85.32% |
| Pastry | 158 | 8.14% | 93.46% |
| Stains | 72 | 3.71% | 97.17% |
| Dirtiness | 55 | 2.83% | 100.00% |

Top 2 = 55.38%, top 3 = 75.53% of recorded faults — but the largest
slice is the undefined Other_Faults bucket, so a naive "fix the top 3"
would aim a third of the effort at a taxonomy gap. The largest
*named* types, Bumps + K_Scatch, are 40.86% combined; imbalance
max/min ≈ 12.2:1. No 80/20 claim is made: reaching ~85% takes four
categories including the catch-all.

**QC implication (hypothesis to verify on the line):** first split
Other_Faults into named sub-types at inspection (it may hide a
dominant named defect); in parallel, root-cause effort on Bumps and
K_Scatch addresses the largest defined categories. Without a
denominator none of this says how often any fault occurs per plate.

## Q2 — Process associations: steel type, thickness, conveyor

- **Steel type × fault type:** Cramér's V = 0.586, BH-adjusted
  p < 0.000001 (chi-square). Within A300 (n=777): Bumps 35.91%
  (279), Other_Faults 34.23% (266), Z_Scratch 22.14% (172), Pastry
  6.31% (49), Dirtiness 1.16% (9), K_Scatch 0.13% (1), Stains 0.13%
  (1). Within A400 (n=1,164): Other_Faults 34.97% (407), K_Scatch
  33.51% (390), Bumps 10.57% (123), Pastry 9.36% (109), Stains 6.10%
  (71), Dirtiness 3.95% (46), Z_Scratch 1.55% (18). Largest adjusted
  standardised residuals: K_Scatch in A400 (+17.96), Z_Scratch in
  A300 (+14.96), Bumps in A300 (+13.50); Other_Faults is unremarkable
  in both (−0.33/+0.33). The fault *mix* is almost disjoint by steel
  type — K_Scatch/Stains essentially only appear on A400 faults,
  Z_Scratch mostly on A300 faults.
- **Thickness by fault type:** Kruskal–Wallis epsilon-squared 0.334,
  BH p < 0.000001. Medians (IQR): K_Scatch 40 (40–40), Stains 50
  (50–50), Bumps/Z_Scratch/Other_Faults 70, Pastry 85 (60–100),
  Dirtiness 100 (69–100).
- **Conveyor length by fault type:** epsilon-squared 0.203, BH
  p < 0.000001. Medians: Pastry 1,648, Bumps 1,624, Other_Faults
  1,372, Dirtiness 1,364, K_Scatch 1,362, Stains 1,358, Z_Scratch
  1,356 — Pastry/Bumps faults sit on distinctly longer conveyors in
  this snapshot, with wide IQRs (e.g. Bumps 1,362–1,690).
- **Confounding check:** steel type and thickness are strongly
  entangled — median thickness A300 70 (IQR 70–80) vs A400 40
  (40–70); thickness ≤50 covers 70.45% of A400 faults but 0.64% of
  A300 faults, while 51–70 covers 56.76% of A300 vs 5.58% of A400.
  Any thickness story is partly a steel-type story and vice versa;
  neither association is causal, and with faults only, neither says
  anything about fault *rates* on either steel type.

**QC implication (hypotheses):** check whether K_Scatch/Stains
inspection criteria or line setup differ by steel grade before
treating the mix difference as a process effect; verify conveyor
configuration for Pastry/Bumps. All need denominator data to become
rate statements.

## Q3 — Inspection signature: how well is fault type identified?

Baselines first (test, 389 faults): majority dummy macro-F1 0.074
(accuracy 0.347), stratified dummy 0.126. Candidates (all-27,
class-weighted, CV on train only): logistic regression CV macro-F1
0.664 ± 0.008, random forest 0.790 ± 0.012, **histogram gradient
boosting 0.808 ± 0.035 (winner)**. Test: HGB **macro-F1 0.787**
(bootstrap 95% CI [0.728, 0.831]), balanced accuracy 0.780, accuracy
0.784, macro PR-AUC 0.862, log loss 1.022. Random forest test
macro-F1 0.797 with far better log loss (0.695) — the winner's
probabilities are overconfident (median max-probability ≈ 0.999 on
test), so argmax triage yes, calibrated risk no. Logistic regression
test macro-F1 0.629.

Per-class test (precision/recall/F1, support): K_Scatch
0.973/0.936/0.954 (78), Z_Scratch 0.944/0.895/0.919 (38), Stains
0.857/0.857/0.857 (14), Other_Faults 0.715/0.800/0.755 (135),
Dirtiness 0.727/0.727/0.727 (11), Bumps 0.704/0.617/0.658 (81),
Pastry 0.645/0.625/0.635 (32). Per-class PR-AUC ranges 0.724 (Pastry)
to 0.969 (K_Scatch), each far above its prevalence baseline (e.g.
Dirtiness prevalence 0.028 vs PR-AUC 0.878). Dominant confusions:
Bumps→Other_Faults 24/81 (29.6%), Pastry→Other_Faults 9/32 (28.1%),
Other_Faults→Bumps 16/135 (11.9%). Small classes (Dirtiness n=11,
Stains n=14 test rows) make those per-class figures noisy.

**Ablations (winning family):** raw-14 CV 0.790, validation 0.821,
test 0.808; all-27 CV 0.808, validation 0.791, test 0.787;
no-position-23 CV 0.792, validation 0.776, test 0.771 (−0.016 vs
all-27). The 13 derived indexes do not clearly earn their keep
(they are also empirically redundant: |Spearman| Outside_X_Index vs
Log_X_Index 0.989, LogOfAreas vs SigmoidOfAreas 0.977); absolute
X/Y position contributes a little, which is a deployment risk if
plate placement changes. Test never selected anything.

**Permutation importance (validation, grouped macro-F1 drop):**
process context 0.269, derived indexes 0.226, geometry/position
0.150, luminosity 0.063. Individually: Steel_Plate_Thickness 0.110,
Length_of_Conveyer 0.093, Minimum_of_Luminosity 0.054,
TypeOfSteel_A300 0.041, Square_Index 0.041. Process context matters
most *for identifying which fault this is* — largely because fault
mix is near-disjoint by steel type/thickness — not because process
variables predict that a fault will occur.

**Confidence/abstention (validation, descriptive):** accuracy on the
kept fraction rises 0.791 (100% coverage) → 0.813 (95%, 19 routed to
review) → 0.834 (90%, 39 routed) → 0.865 (80%, 78 routed). No
threshold is tuned or shipped.

## Q4 — Review queue: atypical faults (descriptive, no ground truth)

IsolationForest (robust-scaled all-27, train-fitted, train 95th
percentile threshold) flags 12/389 test faults (3.1%); Mahalanobis
(Ledoit–Wolf, robust-scaled raw-14, own train threshold) flags
12/389; overlap 6, Jaccard 0.333, either-method 18. IF flag rate by
true class: K_Scatch 5.1% (4/78), Other_Faults 3.7% (5/135),
Z_Scratch 2.6% (1/38), Bumps 2.5% (2/81), Pastry/Stains/Dirtiness
0%. Flagged cases were misclassified 41.7% (5/12) vs 21.0% (79/377)
unflagged; only 3 test cases have max-probability < 0.5 (the winner
is overconfident), 1 of them IF-flagged. So atypicality overlaps
errors somewhat but barely overlaps low confidence — a manual-review
queue keyed on atypicality is a hypothesis worth a small pilot
(possibly surfacing Other_Faults sub-types), **not** a validated
anomaly detector: flagged ≠ faulty, and no anomaly
precision/recall exists or is claimed.

## Recommendations (hypotheses to verify, in order)

1. Split Other_Faults at inspection into named sub-types; it is
   34.67% of recorded faults and the main confusion sink.
2. Collect the denominator (all plates inspected, by steel type /
   thickness / conveyor) plus timestamps and line/shift IDs — only
   then do Pareto shares become defect rates and control charts
   possible.
3. Verify the steel-type fault-mix split on current production
   before acting; check inspection criteria per grade.
4. If piloting triage, prefer calibrated probabilities (random
   forest log loss 0.695 vs winner 1.022) or calibrate the winner;
   route atypical + low-confidence cases to humans; validate
   prospectively. Do not deploy from this 2010 snapshot alone.
