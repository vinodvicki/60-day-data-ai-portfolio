# Day 53 — Customer Churn Prediction

> **60-Day Data Analytics + AI Portfolio, Day 53.** Customer-level
> churn-risk scoring for 3,150 customers of one Iranian telecom
> operator: months 1–9 behaviour, a 3-month planning gap, recorded
> churn by month 12. Dummy and a transparent complains/non-active rule
> vs logistic regression vs gradient boosting, PR-AUC first, Platt
> calibration, labelled cost assumptions, and a retention waterfall.

![Dashboard](screenshots/dashboard.png)

## Caveats, front and centre

- **Not production, not uplift.** This is an offline prioritisation
  study on one operator's sampled customers. Nothing here proves a
  retention action works, saves revenue, or is ready to deploy; the
  cost grid's expected values assume a stated save rate — no
  experiment exists in this data.
- **Telecom, not e-commerce (roadmap deviation, deliberate).** The
  roadmap suggested UCI Online Retail / e-commerce reviews; Day 52
  already used Online Retail II and retail has no churn label (a
  constructed inactivity label would import right-censoring and an
  arbitrary window). This day uses Iranian Churn (UCI 563) instead.
  No transfer claim to retail/SaaS churn.
- **One operator, one 12-month window** (calendar dates unpublished,
  donated 2020), 3,150 sampled customers, 9-month aggregates only —
  no recency/trend/sequence, so no "declining usage" story, no churn
  date, reason or hazard claim. Label 0 = "not churned by month 12",
  not "never churn" (right-censoring); everyone already survived
  ≥3 months to be sampled (left truncation, early-life churn
  under-represented).
- **Suspect features are handled, not hidden.** `Status` and
  `Customer Value` timing inside months 1–9 is unauditable (no
  timestamps). `Customer Value` (undisclosed derived formula) is
  excluded from the primary model; mandatory ablations show
  performance with/without `Status` and with/without
  `Customer Value`. Importance is predictive contribution, never
  causal effect — suppressing complaints would not retain anyone.
- **Duplicates disclosed, never deduped.** 314 exact-duplicate
  feature rows in 162 groups (14 with conflicting labels), no
  customer-ID column to resolve them. Identical vectors are grouped
  in every split and fold so they cannot leak across train/test.
- **The headline score is unusually separable** (test PR-AUC 0.971
  vs prevalence baseline 0.157). Treat that as a property of this
  file's aggregates, not an expectation for production churn
  modelling. Threshold and cost numbers are labelled assumptions in
  illustrative units (`charge_amount` is ordinal, not money).

## Dataset

Iranian Churn [Dataset]. (2020). UCI Machine Learning Repository.
DOI [10.24432/C5JW3Z](https://doi.org/10.24432/C5JW3Z), **CC BY 4.0**
data licence; code is MIT — see [`LICENSE`](LICENSE) (code licence ≠
data licence). Downloaded 2026-12-30 from
`https://archive.ics.uci.edu/static/public/563/iranian+churn+dataset.zip`
and SHA-256 verified (zip `696c3a18…ead66`, 41,943 B; CSV
`90d5fb6b…dbe1`, 131,728 B; full hashes in
[`data/data_source.json`](data/data_source.json)). The raw CSV is
committed byte-identical at `data/raw/customer_churn.csv` (renamed
from the zip member `Customer Churn.csv`); the zip is gitignored.

3,150 rows, 14 columns (13 features + `Churn`), 0 missing, no
customer-ID column. **495 churners = 15.71% prevalence** — the PR-AUC
baseline printed beside every PR-AUC (a dummy "nobody churns" scores
84.29% accuracy and 0 recall, which is why accuracy never headlines).
`Age` is a deterministic recode of `Age Group` and is dropped;
primary model = 11 features.

![Churn rate by segment](outputs/charts/01_churn_rate_by_segment.png)

## Method in one paragraph

Duplicate-grouped `StratifiedGroupKFold(5, shuffle, seed 42)` over all
rows; fold 0 is the locked test set (**633 customers, 100 churners,
15.80% prevalence**), folds 1–4 pooled are train (2,517 / 395).
Tuning (logistic C grid, 8 gradient-boosting configs), Platt
calibration, thresholds, permutation importance and ablations all use
grouped out-of-fold (OOF) predictions inside train only; locked
configs are refit on full train and the test set is evaluated once.
Headline = better OOF family unless the gap is < 0.005 (then
logistic); measured OOF gap 0.188763, so **gradient boosting
(HistGradientBoosting, learning_rate 0.1, max_leaf_nodes 31,
min_samples_leaf 50) is headline**. Locked logistic: C = 10.

![Model comparison](outputs/charts/02_model_comparison_pr_auc.png)

## Headline findings (verified against committed CSVs)

| Model | OOF PR-AUC | Test PR-AUC | Test ROC-AUC | Test Brier | Test ECE |
|---|---|---|---|---|---|
| Dummy (prevalence) | 0.156933 | 0.157978 | 0.500000 | 0.133022 | 0.001045 |
| Rule (complains/non-active) | 0.598225 | 0.692733 | 0.898752 | 0.070732 | 0.019782 |
| Logistic (calibrated) | 0.756417 | 0.787634 | 0.941135 | 0.065469 | 0.033831 |
| **HGB headline (calibrated)** | **0.945180** | **0.971431** | **0.994250** | **0.020984** | **0.013651** |

- Paired bootstrap 95% CIs (1,000 resamples, seed 42) for test PR-AUC
  differences: headline vs dummy **+0.813453 [0.784229, 0.843089]**,
  vs rule **+0.278698 [0.186424, 0.374153]**, vs logistic
  **+0.183797 [0.122742, 0.254406]**. The rule is a serious baseline
  — either flag (complains or non-active) covers 865 customers at
  49.6% churn (429 of 495 churners) — but the learned ranking is far
  sharper at equal alert volume.
- **Alert budgets (test):** contacting the top 5% scored (k = 32)
  reaches 32 churners at precision 1.000000; top 10% (k = 64)
  precision 0.984375, recall 0.630000, lift 6.231094× prevalence;
  top 20% (k = 127) precision 0.771654, recall 0.980000.
- **Calibration:** Platt scaling fitted on train OOF only. Headline
  test Brier improves 0.022130 → 0.020984 calibrated (paired
  difference −0.001146, 95% CI [−0.003449, 0.000925] — includes
  zero, so the gain is suggestive, not proven); ECE 0.016876 →
  0.013651. Mid-probability bins hold very few customers and are
  noisy — see the calibration chart.

![Calibration](outputs/charts/03_calibration_curve.png)

- **Ablations (train OOF):** removing `Status` costs HGB
  ΔPR-AUC −0.014817 (0.945180 → 0.930363) and logistic −0.003509 —
  performance does **not** collapse without the suspect feature, so
  the score is not merely "detecting customers already
  disengaging". Adding `Customer Value` changes HGB by +0.002382
  and logistic by −0.001651 — the undisclosed derived value adds
  essentially nothing beyond its likely inputs.
- **Factors:** complainers churn at 82.99% (241 customers, 200
  churners) vs 10.14% for non-complainers; non-active 47.31% (782)
  vs active 5.28% (2,368); pay-as-you-go 16.83% (2,905) vs
  contractual 2.45% (245, only 6 churners — small-cell flag;
  contracts mechanically suppress leaving, not "contracts cause
  loyalty"); charge level 0 churns 23.81% (1,768) vs 6.97% at
  level 1. Permutation importance (headline, OOF): grouped usage
  block drop 0.513865, then frequency of use 0.198680, subscription
  length 0.147680, call failure 0.117279, complains 0.115804,
  status 0.087646; tariff plan ≈ 0 (−0.000038). Subscription length
  and call failure look weak marginally (median tenure 35 months in
  both classes) yet matter to the tree model through interactions —
  reported as such, not as a tenure story.
- **Threshold/cost (labelled assumptions):** alert if
  p × save_rate × margin > offer_cost. Central assumption (cost 10,
  save rate 20%, margin 200) → threshold 0.25: on test, 113 alerts
  (17.85% of 633), TP 97, FP 16, precision 0.858407, recall
  0.970000, expected net value 2,750 illustrative units *under the
  assumed save rate*. The rule at the same recall region needs 183
  alerts for TP 90. Sensitivity across all 18 grid cells is in
  `data/processed/cost_sensitivity.csv`.
- **Retention waterfall** (mutually exclusive, sums to 3,150):
  complainers 241 (82.99% churn, service recovery first);
  non-active pay-as-you-go without complaint 624 (36.70%, win-back);
  non-active contractual without complaint **0 customers** in this
  file (the segment is empty — recorded blank, not 0% churn);
  active pay-as-you-go charge-0 923 (3.36%, plan-fit check); active
  other 1,362 (2.57%, monitor only). Each action names an owner and
  the randomised-holdout experiment that would prove it works.

![Alert budgets](outputs/charts/04_alert_budget_precision_recall.png)

![Permutation importance](outputs/charts/05_permutation_importance.png)

## How to run

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python src/data_pipeline.py            # fetch + SHA-verify + build
.venv/bin/python src/data_pipeline.py --offline  # rebuild from committed raw CSV
.venv/bin/python src/make_charts.py              # 5 charts from processed CSVs
.venv/bin/python -m pytest --cov=src --cov-fail-under=30
.venv/bin/streamlit run src/app.py --server.port 8502
```

Offline rebuild is byte-identical for all 16 processed CSVs
(hash-verified in `tests/test_offline.py`). Tests: 30 passed,
coverage 83.95% of `src/` (Streamlit `app.py` is exercised by the
smoke test/screenshot, not pytest — expected). The Streamlit risk scorer
computes the train-fitted logistic model from committed coefficients
plus Platt parameters (no pickle, no refit), inputs bounded to
observed ranges, with the on-tab disclaimer.

## Repository map

- `src/features.py` — schema, deny-list, transforms, duplicate groups
- `src/metrics.py` — PR-AUC/ROC-AUC/Brier/ECE, alert budgets, bootstrap
- `src/model.py` — baselines, logistic/HGB, tuning, Platt, importance
- `src/data_pipeline.py` — fetch/verify, locked protocol, 16 tables
- `src/make_charts.py` — 5 charts from processed CSVs only
- `src/app.py` — Streamlit dashboard (5 tabs, logistic scorer)
- `data/processed/` — exactly 16 CSVs; `notebooks/analysis.ipynb`
  reads them and refits nothing
- `docs/methods_and_caveats.md`, `outputs/insights_summary.md`,
  `data/README.md` — method, Q1–Q5 answers, provenance

## Attribution

Iranian Churn [Dataset]. (2020). UCI Machine Learning Repository.
https://doi.org/10.24432/C5JW3Z — licensed CC BY 4.0. Code in this
folder is MIT (see `LICENSE`); the data licence is CC BY 4.0.
