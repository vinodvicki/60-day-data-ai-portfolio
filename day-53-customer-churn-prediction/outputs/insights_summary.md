# Day 53 — Insights summary: Customer Churn Prediction

Every number below is taken from the committed CSVs in
`data/processed/` (named per claim). Estimand: P(recorded churned by
month 12 | months 1–9 behaviour), one Iranian telecom operator
(UCI 563, DOI 10.24432/C5JW3Z, CC BY 4.0), 3,150 customers, 495
churners (15.71% prevalence = PR-AUC baseline). Locked test: 633
customers, 100 churners. **No causal retention or uplift claim is
made anywhere in this file** — actions are hypotheses under labelled
assumptions, with the proving experiment stated.

## Q1 — Which signals are associated with churn?

Descriptive full-data rates (`segment_churn_rates.csv`), association
only, not causal effect:

- **Complains:** 82.99% churn (241 customers, 200 churners) vs
  10.14% without a complaint (2,909). Complainers are 7.65% of
  customers but 40.40% of churners.
- **Status:** non-active 47.31% (782; 370 churners, 74.75% of all
  churners) vs active 5.28% (2,368). Combined complains × status:
  complains + non-active 89.24% (158), complains + active 71.08%
  (83, small-cell), no complaint + non-active 36.70% (624), no
  complaint + active 2.89% (2,285).
- **Tariff:** pay-as-you-go 16.83% (2,905) vs contractual 2.45%
  (245, only 6 churners — small-cell flag). Contract mechanically
  suppresses leaving; this is not "contracts cause loyalty".
- **Charge band (ordinal, not money):** level 0 churns 23.81%
  (1,768 customers, 421 churners = 85.05% of all churn), level 1
  6.97% (617), levels 2–4 4.63% (670), level 5+ 0.00% (95,
  small-cell).
- **Age group:** group 1 (123) and group 5 (170, 2 churners) churn
  near zero; groups 2–4 churn 17.74% / 16.14% / 20.00%. Both tails
  are small cells — do not build an age story on them.
- **Expected stories that are absent marginally:** subscription
  length median is 35 months overall and near-identical by class
  (no Telco-style tenure story; the <12-month band is small —
  121 customers at 41.32% — and everyone already survived ≥3
  months to be sampled, so early-life churn is under-represented).
  Call failure is ~null marginally. Both still matter to the tree
  model through interactions (Q4/Q5 importance), which is a
  modelling fact, not a marginal association.

## Q2 — Do learned models beat dummy and rule on ranking?

Yes, by a wide margin (`model_metrics.csv`, `bootstrap_ci.csv`).
PR-AUC (baseline = prevalence 0.157 full-data; split prevalence in
tables):

| Model | Train OOF | Test |
|---|---|---|
| Dummy | 0.156933 | 0.157978 |
| Rule (complains → non-active tiers) | 0.598225 | 0.692733 |
| Logistic calibrated (C = 10) | 0.756417 | 0.787634 |
| HGB calibrated (headline) | 0.945180 | 0.971431 |

Test PR-AUC paired bootstrap differences (1,000, seed 42): headline
vs dummy +0.813453 [0.784229, 0.843089]; vs rule +0.278698
[0.186424, 0.374153]; vs logistic +0.183797 [0.122742, 0.254406].
The rule is a serious competitor — either flag covers 865 customers
at 49.6% churn (429/495 churners) — so the learned model's added
value is ranking sharpness at fixed alert volume
(`alert_budget_metrics.csv`, test): top 5% (k = 32) precision
1.000000 / recall 0.320000; top 10% (k = 64) precision 0.984375 /
recall 0.630000 / lift 6.231094×; top 20% (k = 127) precision
0.771654 / recall 0.980000. The rule at top 20% reaches precision
0.566929 / recall 0.720000. **Honesty note:** a test PR-AUC of
0.971 is unusually separable for churn; it is a property of this
file's 9-month aggregates (and its suspect features, Q4), not a
production expectation.

## Q3 — Are probabilities calibrated?

Mostly, at the extremes where most customers sit
(`model_metrics.csv`, `calibration_bins.csv`). Platt scaling is
fitted on train OOF only; headline test probabilities are
calibrated, uncalibrated beside them. Headline test Brier 0.020984
calibrated vs 0.022130 uncalibrated (paired difference −0.001146,
95% CI [−0.003449, 0.000925] — includes zero); ECE 0.013651 vs
0.016876. Logistic test Brier 0.065469 calibrated, ECE 0.033831.
Mid-probability calibration bins contain very few test customers
(single digits to low teens) and bounce around the diagonal — the
curve should be read with its bin-n labels, not as smooth truth.

## Q4 — Dependence on suspect features

Ablations, train OOF only, locked hyperparameters
(`ablation_metrics.csv`):

| Variant | Logistic OOF PR-AUC | HGB OOF PR-AUC |
|---|---|---|
| Primary (11 features) | 0.756417 | 0.945180 |
| Without `Status` | 0.752908 (Δ −0.003509) | 0.930363 (Δ −0.014817) |
| With `Customer Value` | 0.754766 (Δ −0.001651) | 0.947562 (Δ +0.002382) |
| Without `Status`, with `Customer Value` | 0.751071 (Δ −0.005346) | 0.931689 (Δ −0.013491) |

Verdict, stated plainly: performance does **not** collapse without
`Status`, so the headline score is not merely detecting customers
already disengaging; and the undisclosed-formula `Customer Value`
adds essentially nothing beyond its likely inputs. Permutation
importance (headline HGB, train OOF, 10 repeats;
`permutation_importance.csv`): grouped usage block mean drop
0.513865, frequency of use 0.198680, subscription length 0.147680,
call failure 0.117279, complains 0.115804, seconds of use 0.094178,
status 0.087646, frequency of SMS 0.064349, age group 0.061839,
distinct called numbers 0.053911, charge amount 0.004701, tariff
plan −0.000038. Correlated usage features share credit (hence the
grouped block). Logistic coefficients (`logistic_coefficients.csv`)
give direction per SD — frequency of use −2.153001, call failure
+1.107515, complains +1.013599, charge amount −0.762734 — but signs
among collinear usage variables (e.g. seconds of use +0.702435)
must not be read as independent effects.

## Q5 — Threshold, segments, actions, proving experiment

Alert rule: alert if p × save_rate × margin > offer_cost, i.e.
threshold p\* = offer_cost / (save_rate × margin), in labelled
illustrative units (`cost_sensitivity.csv`, 18 cells × OOF/test).
Central assumption (cost 10, save rate 20%, margin 200) → p\* =
0.25. On test (`threshold_metrics.csv`): 113 alerts of 633
(17.85%), TP 97, FP 16, precision 0.858407, recall 0.970000;
expected net value 2,750 units **under the assumed save rate — no
experiment in this data**. At the conventional 0.50: 97 alerts,
TP 90, precision 0.927835, recall 0.900000. Grid sensitivity is the
deliverable: e.g. the most aggressive cell (cost 5, save 30%,
margin 200, p\* = 0.083333) alerts 137 for TP 99 on test, while
cells with p\* ≥ 1 alert nobody. Alert volume is workload — the
team must staff whatever threshold it chooses.

Retention waterfall (`retention_segments.csv`, mutually exclusive,
sums to 3,150; median `customer_value` is prioritisation only):

1. **Complainers** — 241 (7.65%), 82.99% churn, median value
   164.12. Service recovery first: human outreach, resolve the
   complaint before any offer. Owner: care team.
2. **Non-active pay-as-you-go, no complaint** — 624 (19.81%),
   36.70% churn, median value 76.24. Win-back / reactivation
   offer. Owner: retention/CRM.
3. **Non-active contractual, no complaint** — **0 customers** in
   this file; the segment is empty (rates recorded blank, never
   fabricated as 0%). If it appears in live data: check contract
   and renewal timing, account review, no discounting by default.
   Owner: account management.
4. **Active pay-as-you-go, charge level 0** — 923 (29.30%), 3.36%
   churn, median value 237.92. Plan-fit / engagement check.
   Owner: retention/CRM.
5. **Active, all other** — 1,362 (43.24%), 2.57% churn, median
   value 443.30. Monitor only; no proactive spend.

Within segments 1–2, contact order = headline risk score, then
`customer_value` (prioritisation use only). **Proving experiment
for every action:** randomised holdout within segment (e.g. 80/20
contact/no-contact), pre-registered save definition and window,
before any uplift claim. Until that runs, "expected saves" remain
arithmetic under assumptions, not results.
