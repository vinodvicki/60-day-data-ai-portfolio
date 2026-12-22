# Day 45 insights — Login Activity Anomaly Detector (synthetic)

**Synthetic data only (seed 42, TEST-NET IPs, fictional regions).**
Every figure below is conditional on the committed generator; none
estimates performance on a real identity provider, and no threshold
here should be deployed. Circularity is structural — train/test
anomalies share generator distributions — partly probed by S1–S3,
never removed. Reason codes are deterministic explainability, not
NLP; login logs have no free text.

## What was built

84,605 synthetic login events (82,762 normal) for 400 pseudonymous
users over 140 simulated days: 14-day burn-in with no anomalies,
then chronological train (42,461 events, 2.50% anomalies),
validation (16,719, 2.44%) and test (17,099, 2.19%). Five injected
types (brute-force burst, impossible travel, unusual hour, new
device+IP, success after failures) compete with hard negatives at
comparable rates (legitimate travel 0.87% of normal events, VPN
egress 0.75%, DHCP change 0.30%, device replacement 0.14%).
49 numeric + 2 categorical causal features use prior history only;
the current `auth_result`, raw IDs, labels and archetype are
deny-listed and test-enforced.

## Findings

- **Winner: HistGradientBoosting, validation PR-AUC 0.9623** vs
  logistic 0.8228 (calibrated-score PR-AUC 0.822837; raw ranking
  score used for grid selection was 0.824251 — logit-clipping ties
  in Platt calibration, winner/threshold unaffected),
  IsolationForest 0.6740, pre-registered rules
  0.2717, prevalence floor 0.0244. ML is justified over rules in
  this synthetic world; the ≥0.98 trivial-separability guard did
  not trip, but the score is high enough to say plainly that parts
  of this generator are easy.
- **Frozen threshold 0.040582** (val-B lowest with FPR ≤ 1%, Platt
  calibration on val-A): test TP 349, FP 174, TN 16,551, FN 25 —
  precision 0.667, recall 0.933, FPR 1.04%, PR-AUC 0.9440,
  Brier 0.0036, ECE 0.0011, 305.9 alerts/10,000 logins. Rules reach
  precision 0.170 / recall 0.674 / FPR 7.34%; logistic
  0.648 / 0.797 / 0.97%; IsolationForest 0.612 / 0.650 / 0.92%.
- **Misses are unusual-hour logins**: T3 recall 61/84 (0.726,
  Wilson 0.623–0.810) accounts for 23 of 25 false negatives, while
  T1 (90/90), T2 (69/69) and T4 (61/61) are caught completely and
  T5 reaches 68/70. Episode detection 208/231 (0.900); burst-type
  episode counts (T1 7, T5 10) are too small for bare percentages.
- **False alarms are travellers**: archetype FPR traveller 1.98%
  (51/2,579) vs office 0.92%, shift 0.83%, night owl 0.68%.
  Legitimate travel remains the hardest benign pattern.
- **Prevalence lesson**: at measured sensitivity/FPR, precision
  falls 0.697 → 0.311 → 0.082 → 0.009 as prevalence falls
  2.5% → 0.5% → 0.1% → 0.01%, while false alerts stay
  ≈104/10,000. Stricter FPR budgets trade recall for precision
  (0.1% budget: test precision 0.903, recall 0.874, FPR 0.21%).
- **Sensitivities**: S1 held-out password spraying recall
  491/507 (0.968), 5/5 episodes — fan-out features transfer.
  S2 milder parameter shift (seed 1042): precision 0.626, recall
  0.858, FPR 1.21%, PR-AUC 0.8788. S3 unseen users (80 held out,
  refit): precision 0.707, recall 0.921, FPR 0.74%, PR-AUC 0.9358.
- **Explainability**: permutation importance is led by days since
  IP last seen (0.0747), is-new device (0.0542) and circular hour
  distance (0.0413). Reason-code coverage is 95.1% of TP alerts
  and 86.2% of FP alerts; `UNUSUAL_HOUR_FOR_USER` is more common
  among false alerts (44.8%) than true ones (27.5%), so codes
  explain the features that fired, not correctness.
- **Error cases** (`error_cases.csv`, 50 sampled FP + all 25 FN):
  false negatives are mild unusual-hour events from known
  IP/device (median hour-deviation z 1.38 in the sample);
  false positives skew traveller/office with genuine novelty.

## Caveats

Same 400 users in every split; cold start not evaluated; burst
correlation flatters event recall (episode metrics published
alongside); validation halves are 14 days each, so strict FPR
budgets rest on few false positives; grid/winner selection and
validation reporting share one validation set (mild optimism);
test was scored once at the frozen threshold. Full methods:
`docs/methods_and_caveats.md`.
