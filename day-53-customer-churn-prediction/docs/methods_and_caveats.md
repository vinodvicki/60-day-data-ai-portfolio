# Methods and caveats — Day 53 Customer Churn Prediction

## Estimand and audience

P(recorded churned by month 12 | months 1–9 behaviour) for customers
of one Iranian telecom operator — a prioritisation score for
retention effort during the 3-month planning gap. Audience: a
retention/CRM analyst or ML engineer deciding whom to contact first
with a limited call/offer budget, and whether an ML score beats the
obvious complaint/inactivity flags. It is not a real-time alarm, a
churn date/reason, voluntary-vs-involuntary split, uplift model, or
production system.

Roadmap deviation: the roadmap suggested UCI Online Retail /
e-commerce reviews for the Days 52–54 block. Day 52 already used
Online Retail II; retail has no churn label, so churn would be a
constructed inactivity label with right-censoring and an arbitrary
window. Iranian Churn (UCI 563, DOI 10.24432/C5JW3Z, CC BY 4.0) has
a purpose-built label. Telecom, not e-commerce; no transfer claim.

## Data and windows

Iranian Churn [Dataset]. (2020). UCI Machine Learning Repository,
CC BY 4.0 (code MIT). Downloaded 2026-12-30; zip 41,943 B and CSV
131,728 B SHA-256 verified against the plan before modelling
(hashes in `data/data_source.json`); raw CSV committed
byte-identical, zip gitignored. 3,150 rows, 14 columns, 0 missing,
no customer-ID column (positional `row_index` only), 495 positives
(15.71% prevalence; dummy accuracy 84.29%, PR-AUC baseline 0.157).

Per UCI's documented design, features aggregate months 1–9, a
3-month planning gap follows, and the label is churn state at end
of month 12. The file has no timestamps to audit this; every
window claim carries that qualifier. Label 0 = not churned by
month 12 (right-censoring), not "never churn". Minimum
subscription length is 3 months (left truncation/survivor bias:
early-life churn is structurally under-represented). Features are
9-month aggregates: no recency, trend or sequence exists, so no
"declining usage" or hazard/days-to-churn claim is made.

## Leakage audit and deny-list

Never features in any variant: `churn` (label); `age`
(deterministic recode of `age_group`, 1–5 → 15/25/30/45/55,
asserted in code); any customer-ID, churn-reason, save-offer or
retention-outcome field (absent in the file, asserted); any
post-month-9 aggregate (none present, asserted by schema).
`customer_value` — derived, formula undisclosed — is denied in the
primary model and allowed only in labelled ablation variants; it
may be used for retention prioritisation (segment medians),
labelled as such. `row_index` is a tie-break/join key only.

Primary features (11): `call_failure`, `complains`,
`subscription_length`, `charge_amount`, `seconds_of_use`,
`frequency_of_use`, `frequency_of_sms`, `distinct_called_numbers`,
`age_group`, `tariff_plan`, `status`. Locked transforms, identical
input matrix for both learned models: binary recodes
(`complains` as-is; tariff pay-as-you-go 0 / contractual 1; status
active 0 / non-active 1); ordinal numeric `charge_amount` (0–10,
never currency) and `age_group` (1–5), no one-hot; `log1p` on the
zero-inflated counts (`call_failure`, `seconds_of_use`,
`frequency_of_use`, `frequency_of_sms`,
`distinct_called_numbers`, and `customer_value` in ablations);
`subscription_length` untransformed. Logistic regression adds
`StandardScaler` fitted inside each training fold only; HGB uses
the same matrix unscaled. No SMOTE/oversampling, no `class_weight`
(calibration integrity), no feature selection beyond the locked
sets.

Schema traps asserted in code: double-space raw headers
(`Call  Failure`, `Subscription  Length`, `Charge  Amount`)
normalised to snake_case; charge level 10 exists (7 rows, 0
churners) although the UCI page says 0–9; contractual tariff is
245 customers with 6 positives (small-cell flag everywhere);
usage is zero-inflated (154 zero-seconds rows, 603 zero-SMS rows).

Duplicates: 314 exact-duplicate feature rows beyond first
occurrence, 162 groups, 14 with conflicting labels — identical
under the 12-column model-usable key and the 13-feature definition
because `age` is deterministic (both counts recorded in
`data_quality.csv`). Never deduped (would change prevalence and
discard possibly-real customers); grouped in every split and fold.

## Split, CV and test discipline

Group key = tuple of the 12 model-usable columns (11 primary +
`customer_value`). `StratifiedGroupKFold(5, shuffle=True,
random_state=42)` over all 3,150 rows; fold 0 = locked test
(633 customers, 100 positives, 15.80% prevalence — measured, never
assumed), folds 1–4 pooled = train (2,517, 395 positives, 15.69%).
Stratification is approximate under grouping. Tuning, calibration,
threshold choice, permutation importance and ablations use the
same grouped scheme inside train only (5-fold OOF predictions for
every train customer); scalers, rule tier rates and Platt
parameters are fitted on training folds / OOF predictions only.
Locked configs are refit on full train and the test set is
evaluated exactly once; no config, threshold, feature or slice
change after seeing test numbers. The Streamlit scorer serves the
train-fitted logistic coefficients — no full-data refit anywhere.
No timestamps/ID exist, so temporal and customer-grouped splits
are impossible: a stated limitation, never simulated.

## Models, tuning and locking rule

In reported order: (1) dummy/prevalence — constant train
prevalence, PR-AUC = prevalence by construction; (2) rule —
tier 2 if `complains = 1`, else tier 1 if `status = 2`, else
tier 0, score = train churn rate of the tier; (3) logistic
regression, L2, lbfgs, max_iter 1000, C ∈ {0.01, 0.1, 1, 10};
(4) `HistGradientBoostingClassifier`, learning_rate ∈ {0.05, 0.1}
× max_leaf_nodes ∈ {15, 31} × min_samples_leaf ∈ {20, 50},
max_iter 200, l2_regularization 0, early_stopping False,
random_state 42. One tree model only (plan decision); no
XGBoost/LightGBM/CatBoost/SHAP/imblearn.

Selection metric: OOF PR-AUC (average precision), prevalence
baseline printed beside it. Per family, highest OOF PR-AUC wins;
ties break on OOF Brier (lower), then simpler config (smaller C;
fewer leaves, larger min_samples_leaf, lower learning rate).
Headline = family with higher OOF PR-AUC, except a gap < 0.005
makes logistic headline (interpretability + scorer parity,
pre-registered). Measured: logistic C = 10, OOF PR-AUC 0.756417;
HGB learning_rate 0.1 / max_leaf_nodes 31 / min_samples_leaf 50,
OOF PR-AUC 0.945180; gap 0.188763 → **HGB is headline**. All 12
configs are in `validation_tuning.csv`.

## Metrics, calibration, thresholds, alert budgets

Primary: PR-AUC with prevalence baseline. Secondary: ROC-AUC.
Calibration: Brier; 10 equal-width bins with bin n, mean
predicted and observed rate (empty bins recorded with n = 0);
ECE = Σ (n_b/N)·|mean_pred_b − observed_b|. Platt scaling is
own-code logistic regression of y on logit(p), p clipped to
[1e-6, 1−1e-6], fitted on train OOF predictions of the locked
config (logistic a = 0.969937, b = −0.036179; HGB a = 0.623464,
b = 0.277764) and applied to the full-train refit's test
probabilities. Headline probabilities are calibrated;
uncalibrated are reported beside them. No isotonic (small n).
Note calibrated OOF metrics apply Platt parameters fitted on those
same OOF predictions — the honest read of calibration gain is the
test row (Brier 0.022130 → 0.020984, paired difference −0.001146
[−0.003449, 0.000925], includes zero).

Ranking ties are broken deterministically everywhere: score
descending, then `row_index` ascending, stable sort only — never
`argpartition`. Average precision is computed over that locked
ranking order, which is what makes the headline test PR-AUC
hand-recomputable from `scored_test_customers.csv` by
`rank_headline` order (0.971431, exact). Scores in the CSV are
rounded to 6 dp, so rows tied after rounding may not appear in
`row_index` order; `rank_headline` is authoritative.

Threshold metrics (precision/recall/F1, TP/FP/TN/FN, alert
count/rate) at two pre-registered thresholds: 0.25 primary
(central cost assumption) and 0.50 secondary. Alert budgets:
precision@k / recall@k / lift at top 5% / 10% / 20% scored
(k = ceil(pct·N), absolute k printed). Segment churn rates are
descriptive full-data cells with n, positives, shares and
small-cell flags (n < 100 or positives < 10); no segment PR-AUC.
Uncertainty: paired customer-level bootstrap, 1,000 resamples,
seed 42, for test PR-AUC differences (headline vs dummy/rule/
logistic) and the calibrated-vs-uncalibrated Brier difference.
Accuracy appears only as the dummy footnote (84.29%).

## Ablations and importance

Ablations A–D × both families, locked hyperparameters, same folds,
OOF only: primary; without `status`; with `customer_value`;
without `status` with `customer_value`. Locked interpretation:
removing `Status` measures how much performance is "detecting
customers already disengaging" (HGB ΔPR-AUC −0.014817, logistic
−0.003509 — no collapse); adding `Customer Value` measures
whether the undisclosed derived value adds anything beyond its
likely inputs (HGB +0.002382, logistic −0.001651 — essentially
nothing). No ablation result changes the primary feature set.

Permutation importance (headline HGB, OOF): baseline OOF PR-AUC
0.945180; each primary feature permuted within held-out folds,
10 repeats (seeds 42–51), mean PR-AUC drop ± sd, plus a grouped
usage block (`seconds_of_use`, `frequency_of_use`,
`frequency_of_sms`, `distinct_called_numbers` permuted jointly
with one shared permutation) because correlated usage features
split credit. Usage block drop 0.513865 dominates; tariff plan
−0.000038. Logistic coefficients per SD with odds ratios give
direction, with collinearity caveats among usage variables.
Importance = predictive contribution in this sample, not causal
effect, wherever shown.

## Cost grid and retention plan

Alert if p × save_rate × margin_saved > offer_cost, i.e. threshold
p\* = offer_cost / (save_rate × margin). Grid: offer cost
{5, 10, 20} × save rate {10%, 20%, 30%} × margin {100, 200} = 18
cells, illustrative units only (charge level is ordinal, not
money). Central: 10 / (0.20 × 200) = 0.25. Per cell, on OOF and
test: threshold, alert count/rate, TP/FP, expected net value
EV = TP × save_rate × margin − alerts × offer_cost. Every EV is
labelled "under assumed save rate — no experiment in this data;
uplift needs a randomised holdout". Sensitivity across the grid
is the deliverable; the chosen threshold's alert volume (113 of
633 test customers at 0.25) is the workload it implies.

Retention waterfall over all 3,150 customers, mutually exclusive,
first match wins: (1) complainers 241 — service recovery first,
care team; (2) non-active pay-as-you-go without complaint 624 —
win-back/reactivation, retention/CRM; (3) non-active contractual
without complaint **0 in this file** (empty segment, blank rates)
— contract/renewal check, account management; (4) active
pay-as-you-go charge-0 923 — plan-fit check, retention/CRM;
(5) active other 1,362 — monitor only. Within segments 1–2,
contact order = headline risk score, then `customer_value`
(prioritisation only). Proving experiment per action: randomised
holdout within segment (e.g. 80/20 contact/no-contact),
pre-registered save definition and window, before any uplift
claim.

## Limitations and what production would need

- One operator, one 12-month window, calendar dates unpublished,
  donated 2020; 3,150 sampled customers. Not a market, not
  current, not transferable to e-commerce/SaaS without
  revalidation.
- Aggregates only: no recency/trend/sequence, no churn date,
  reason, or hazard. `Status`/`Customer Value` timing inside
  months 1–9 is unauditable; ablations + the documented-design
  qualifier are the mitigation, not proof.
- Offline PR-AUC on a grouped random holdout estimates ranking
  quality on similar customers from the same operator/period. It
  is not uplift, revenue saved, or production readiness. The
  headline 0.971 test PR-AUC is unusually separable for churn —
  a property of this file, to be distrusted as a general
  expectation. Test positives = 100, so test PR-AUC is noisy;
  bootstrap CIs and OOF estimates accompany every comparison, and
  no decision is taken on test.
- Contractual customers (245, 6 positives) make tariff segments
  fragile; duplicates' identity is unknowable without IDs.
- Production would need: customer IDs, event timestamps,
  point-in-time feature logging with a defined prediction time,
  label maturity handling, a randomised uplift experiment,
  calibration/drift monitoring, alert-volume staffing, and an
  owner. None of that exists here.

## Reproducibility

Seed 42 everywhere (split, CV, HGB, bootstrap; permutation seeds
42–51); stable sorts with explicit tie-breaks; processed floats
6 dp; fixed row order per table. `python src/data_pipeline.py`
fetches and SHA-verifies; `--offline`/`--use-cache` rebuilds all
16 processed CSVs from the committed raw CSV byte-identically
(hash-tested). No version/runtime/timestamp rows in byte-compared
tables. Notebook reads committed tables and refits nothing;
dashboard reads committed CSVs only and scores with committed
logistic coefficients + Platt parameters.
