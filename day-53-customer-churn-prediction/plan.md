# Day 53 — Build plan (Stage 2: Planner)

Source of truth: `research_brief.md` (Stage 1, 2026-12-30). No extra web
searches. If brief and plan disagree, **plan wins**; every difference is
listed here and nowhere silently:

1. **Roadmap deviation (documented, deliberate).** Roadmap suggested
   UCI Online Retail / e-commerce reviews for the Days 52–54 block.
   Day 52 already used UCI Online Retail II; Online Retail has no churn
   label, so churn would be a constructed inactivity label with
   right-censoring at the data end and arbitrary window choice. Plan
   uses **Iranian Churn (UCI 563)** instead: purpose-built churn label
   (features months 1–9, 3-month planning gap, label at end of month
   12), CC BY 4.0 read directly on the UCI record, tiny committed raw
   file. Telecom, not e-commerce — stated prominently in every doc;
   no transfer claim to retail/SaaS churn.
2. **One tree model, not two:** sklearn `HistGradientBoostingClassifier`
   only (no RandomForest). HGB handles zero-inflated/skewed usage
   without transforms and usually calibrates better than RF at
   n = 3,150; a second tree adds comparison noise, not a new lesson.
3. **Permutation importance and ablations are validation (OOF) only**,
   never on test (brief allowed test-or-validation). Test is touched
   once, for the locked models' metrics (§4.4).
4. **Calibration is mandatory, not conditional:** Platt scaling fitted
   on out-of-fold predictions for both learned models; headline test
   probabilities are the calibrated ones, uncalibrated reported beside
   them (§4.5).
5. **Alert budgets are percentages** (top 5% / 10% / 20% scored), with
   the implied absolute k printed, instead of the brief's illustrative
   top-50/100 — percentages survive the exact test-fold size.
6. **Raw file renamed** `data/raw/customer_churn.csv` (original member
   name `Customer Churn.csv` recorded in `data/README.md` /
   `data_source.json`); bytes unchanged, SHA-256 still verifiable.
7. **`requests` kept** in pins for Day 52 consistency although the
   fetch is stdlib; `openpyxl` dropped (CSV source). No new dependency.
8. **Duplicate-group key = the 12 model-usable columns** (all features
   except the deterministic duplicate `Age`, §4.1). Because `Age` is a
   deterministic recode of `Age Group`, this yields the same grouping
   as the brief's 13-feature definition; coder asserts both counts.

## 1. Problem, audience, questions

Roadmap: "Customer Churn Prediction. Explore churn factors, model
customer-level risk, and propose retention actions. GitHub deliverable:
Churn model, feature importance, and retention plan."

What this project can honestly deliver: a customer-level churn-risk
score for 3,150 customers of one Iranian telecom operator, where
features aggregate months 1–9, a 3-month planning gap follows, and the
label is operator-recorded churn state at end of month 12 (per UCI's
documented design; the file has no timestamps to audit this). The
estimand is P(recorded churned by month 12 | months 1–9 behaviour) —
a prioritisation score for retention effort during the gap, not a
real-time alarm, not a churn date/reason, not voluntary-vs-involuntary,
not uplift. It cannot deliver retention causality, revenue saved, or
production readiness (caveats §2.4, prominent everywhere).

Audience: a retention / CRM analyst or ML engineer deciding whom to
contact first with a limited call/offer budget, and whether an ML
score beats the obvious complaint/inactivity flags.

Questions:
- Q1 (factors): Which months 1–9 signals are associated with churn —
  complaints, activity status, tariff, charge level, usage — and which
  expected stories are absent (tenure, call failures)?
- Q2 (ranking): Do logistic regression and gradient boosting beat the
  prevalence dummy and a transparent complains/non-active rule on
  PR-AUC (primary), ROC-AUC, and precision/recall at fixed alert
  budgets?
- Q3 (probability meaning): Are predicted probabilities calibrated
  (Brier, calibration bins/ECE), before and after Platt scaling?
- Q4 (dependence on suspect features): How much performance survives
  removing `Status`, and how much does adding the undisclosed-formula
  `Customer Value` change it (ablations)?
- Q5 (action): At labelled cost/save/margin assumptions, what alert
  threshold and volume follow, which segments get which retention
  action, and what experiment would prove an action works?

## 2. Data

### 2.1 Source (verified by researcher; coder re-verifies, never re-searches)

Iranian Churn [Dataset]. (2020). UCI Machine Learning Repository.
https://doi.org/10.24432/C5JW3Z — **CC BY 4.0, read directly on the UCI
record** (no licence-confirm debt; publisher still re-checks the live
page at push as routine). Donated 2020-04-08. Public zip, no key:
`https://archive.ics.uci.edu/static/public/563/iranian+churn+dataset.zip`
(the near-miss `iranian+churn.zip` 404s — do not use). Verified
2026-12-30: zip 41,943 B, SHA-256
`696c3a1812267980751f30d19193a1b430ac4ad76172bb089e664c96813ead66`;
single member `Customer Churn.csv`, 131,728 B, SHA-256
`90d5fb6bd1630cd4de4b4d28fcf8b4cb92a8f6ab7484605b0799d47386f7dbe1`.
Coder re-downloads (stdlib `urllib`/`zipfile`, retry-with-backoff),
re-verifies both hashes, records them in `data/data_source.json`;
mismatch = stop and report, never proceed silently, never fall back
to synthetic on hash mismatch. Synthetic fallback (seed 42, labelled
`synthetic: true`, never overwriting the real CSV) only if UCI is
unreachable after retries.

File facts the coder asserts (mismatch = investigate, stop-and-report):
3,150 rows; 14 columns (13 features + `Churn`) with exact headers
`Call  Failure`, `Complains`, `Subscription  Length`,
`Charge  Amount`, `Seconds of Use`, `Frequency of use`,
`Frequency of SMS`, `Distinct Called Numbers`, `Age Group`,
`Tariff Plan`, `Status`, `Age`, `Customer Value`, `Churn` (double
spaces in three headers — normalise on load to snake_case and assert
the normalised set); 0 missing in every column; **no customer-ID
column** (row identity is positional `row_index` 0–3149 only, never
presented as a customer ID); `Churn` positives 495 / 3,150 = **15.71%
prevalence** (dummy accuracy 84.29%, PR-AUC baseline 0.157 — printed
beside every PR-AUC; accuracy never headlines).

### 2.2 Cleaning / schema traps (locked handling)

No rows dropped, no dedupe, no imputation (none needed), no outlier
clipping. Locked interpretations, asserted in code:

- `Age` is a deterministic recode of `Age Group` (1–5 → 15/25/30/45/55):
  **drop `Age`, keep `Age Group` ordinal**. Assert the mapping.
- `Charge Amount` ordinal 0–10 in file (page says 0–9; level 10 has
  7 rows, 0 churners): keep as ordinal, never present as currency.
  Level 0 = 56.2% of customers, 23.81% churn vs 6.97% at level 1.
- `Tariff Plan` 1 = pay-as-you-go (2,905; 16.83% churn), 2 =
  contractual (245; 2.45%, only 6 positives — small-cell flag in every
  segment table; contract mechanically suppresses leaving, so this is
  not "contracts cause loyalty").
- `Status` 1 = active (2,368; 5.28%), 2 = non-active (782; 47.31%).
  `Complains` 1 = 241 customers, 82.99% churn vs 10.14%.
- Usage zero-inflated/right-skewed (Seconds of Use median 2,990, max
  17,090, 154 zeros; Frequency of SMS median 21, max 522, 603 zeros).
- `Subscription Length` 3–47 months, near-identical by class (median
  35 both): no Telco tenure story; left-truncation/survivor bias
  stated (everyone already survived ≥3 months to be sampled).
- `Call Failure` ~null marginally (r ≈ −0.01): report as honest null.
- **Exact-duplicate feature vectors: 314 rows beyond first occurrence,
  162 duplicate groups, 14 with conflicting labels.** No ID, so these
  may be distinct customers with identical aggregates: do **not**
  dedupe (would change prevalence, discard real customers); group
  them in every split (§4.3) and disclose the counts.
- `Customer Value`: derived, formula undisclosed, leakage-suspect.
  Excluded from primary features; ablation-only (§4.6); may be used
  for retention *prioritisation* (segment medians), labelled as such.

### 2.3 Raw-commit strategy and size budget

Raw CSV is 131,728 B — far under the portfolio rule (<1 MB/file,
<5 MB/day). **Commit it as-is** at `data/raw/customer_churn.csv`
(bytes unchanged from the zip member, §"Differences" 6), plus
`data/data_source.json` (URL, DOI, licence, attribution, download
date, both SHA-256 hashes, original member name, row/column counts,
prevalence, duplicate counts, `synthetic: false`). The zip itself is
not committed (`.gitignore`: `data/raw/*.zip`); SHA-verified fetch
regenerates the CSV byte-identically; `--offline`/`--use-cache` runs
from the committed CSV with no network. `.gitignore` must **not**
exclude `data/` or `*.csv`. Budget: raw ≈0.13 MB, processed ≤0.5 MB
(scored test table is the only large one, ~630 rows), total `data/`
≤1.0 MB.

### 2.4 Honesty caveats (README, insights, methods, dashboard, notebook)

- One Iranian operator, one 12-month window (calendar dates
  unpublished, donated 2020), 3,150 sampled customers — not a market,
  not current, not transferable to e-commerce/SaaS without
  revalidation. Features are 9-month aggregates: no recency/trend/
  sequence, so no "declining usage" story can be told.
- Label = recorded churn by month 12, not inactivity; 0 = "not churned
  by month 12", not "never churn" (right-censoring); no churn date,
  reason, or hazard/days-to-churn claim. Early-life churn is
  structurally under-represented (left truncation, §2.2).
- `Status`/`Customer Value` timing inside months 1–9 is unauditable
  (no timestamps): "per UCI's documented design" qualifier + mandatory
  ablations (§4.6) are the mitigation. If performance collapses
  without `Status`, docs say so plainly — that is a finding.
- Offline PR-AUC on a grouped random holdout (no timestamps/ID, so
  temporal and customer-grouped splits are impossible — limitation
  stated, never simulated) estimates ranking quality on similar
  customers from the same operator/period. It is not uplift, revenue
  saved, or production readiness. Importance ≠ causal effect:
  suppressing complaints would not retain anyone.

## 3. File tree (exact, mirroring Day 52)

```
day-53-customer-churn-prediction/
├── README.md requirements.txt pyproject.toml LICENSE
├── .gitignore .pre-commit-config.yaml
├── research_brief.md plan.md test_report.md publisher_handoff.md
├── checkpoint-stage1-researcher.md … checkpoint-stage5-optimizer.md
├── data/README.md data/data_source.json
│   ├── raw/customer_churn.csv                 (131,728 B, §2.3)
│   └── processed/*.csv (16 tables, §6)
├── docs/methods_and_caveats.md
├── notebooks/analysis.ipynb
├── outputs/insights_summary.md outputs/charts/01..05_*.png
├── screenshots/dashboard.png
├── src/__init__.py features.py metrics.py model.py
│       data_pipeline.py make_charts.py app.py requirements.txt
└── tests/conftest.py test_features.py test_metrics.py test_model.py
          test_pipeline.py test_offline.py test_make_charts.py
          test_smoke.py
```

Per-file responsibilities:
- `README.md` — problem, roadmap-deviation note (§"Differences" 1),
  headline findings (verified numbers only, PR-AUC with 0.157
  baseline), model-comparison + calibration charts, how to run
  (fetch vs offline), caveats up front, attribution + DOI + CC BY 4.0.
- `LICENSE` — MIT for code, as Day 52; data licence CC BY 4.0 credited
  in README and `data/README.md` (code licence ≠ data licence, say so).
- `requirements.txt` / `src/requirements.txt` — identical pins (§7).
- `pyproject.toml` — Day 52 config verbatim in substance (ruff/black
  line-length 88, pytest testpaths, coverage source `src`, mypy
  strict `disallow_untyped_defs`, run from inside the day folder).
- `.gitignore` — Day 52 list with `data/raw/*.zip` kept and
  `data/raw/*.xlsx` dropped (no workbook); must **not** exclude
  `data/`, `data/raw/*.csv`, or processed CSVs; synthetic fallback
  `data/raw/*_synthetic.json` ignored; `.venv/`, caches, `.coverage`,
  `.env`, `*.key`, `.streamlit/secrets.toml` ignored.
- `.pre-commit-config.yaml` — copy of Day 52 / scaffold version.
- `research_brief.md`, `plan.md` — stages 1–2, unedited by later roles.
- `checkpoint-stage{1..5}-*.md` — one handoff per role (produced /
  verified numbers / gaps / next step), per AGENTS.md.
- `test_report.md` — tester only: commands, exit codes, one coverage
  figure, smoke gate record, hand-validated metric (§7), chart
  legibility, pipeline/test runtimes.
- `publisher_handoff.md` — publisher only: frozen-tree check, UCI
  licence re-check, push, live-link check.
- `data/README.md` — source, DOI, licence, schema (incl. double-space
  headers and normalised names), windows/label definition, duplicate
  disclosure, file inventory with sizes, rebuild commands.
- `data/data_source.json` — §2.3 contents.
- `data/raw/customer_churn.csv` — exactly this one raw file.
- `data/processed/*.csv` — exactly the 16 tables in §6, nothing else.
- `docs/methods_and_caveats.md` — full method: estimand, windows,
  leakage audit + deny-list, split/CV, models + transforms, tuning
  and locking rule, calibration, threshold/cost assumptions,
  ablations, importance, retention plan + proposed A/B test,
  limitations, what production would need (timestamps, IDs, event
  logging, uplift experiment, monitoring).
- `notebooks/analysis.ipynb` — executed end-to-end, 0 errors, ~14
  cells (§6); resolves project root from notebook location
  (`_find_root()`), never cwd alone; reads processed CSVs (+ raw for
  prevalence check), reproduces headline numbers, caveats in prose.
- `outputs/insights_summary.md` — Q1–Q5 answered with numbers tied to
  CSVs; retention actions as hypotheses under labelled assumptions,
  no uplift/"save X customers" claim.
- `outputs/charts/01..05_*.png` — exactly the 5 charts in §6.
- `screenshots/dashboard.png` — real capture of the running Streamlit
  app (tester gate), never a mock/composite unless flagged as such.
- `src/__init__.py` — package marker (docstring only).
- `src/features.py` — schema constants (raw→normalised names, primary
  feature list, deny-list, ablation variants), load + assert schema/
  prevalence/duplicates, group-key construction, transforms
  (log1p set, binary recodes), leakage-guard helpers
  (`assert_no_denied_features`, split disjointness check).
- `src/metrics.py` — PR-AUC (average precision), ROC-AUC, Brier, ECE +
  calibration bins, precision/recall/F1 at threshold, precision@k /
  recall@k / lift at alert budgets, confusion counts, bootstrap CI
  for paired PR-AUC/Brier differences. Pure functions on
  (y_true, y_score) with deterministic tie handling (stable sort by
  score desc, then `row_index` asc; **never `argpartition`**).
- `src/model.py` — dummy, rule baseline, logistic regression and HGB
  builders with locked grids, grouped-CV tuning driver, OOF
  prediction, Platt calibration (own code: logistic regression on
  clipped OOF logit), locked refit on full train, permutation
  importance (single + grouped usage block) on OOF, ablation runner.
- `src/data_pipeline.py` — fetch/verify zip+CSV, assert facts (§2.1),
  split, tune, calibrate, evaluate test once, write all 16 processed
  CSVs; `--offline`/`--use-cache` rebuild from committed CSV,
  byte-identical processed output.
- `src/make_charts.py` — the 5 PNGs from processed CSVs only.
- `src/app.py` — Streamlit dashboard (§6); reads committed CSVs only;
  risk scorer computes the logistic model from committed coefficients
  (no pickle, no live refit), labelled as the interpretable model.
- `tests/conftest.py` — shared fixtures (tiny synthetic churn frame
  with known prevalence, duplicates incl. a conflicting-label group,
  and hand-computable scores; never the real data for unit logic).
- `tests/test_features.py` — header normalisation, schema/prevalence
  assertions, Age↔Age Group determinism, **leakage deny-list test**
  (primary + every ablation variant contains no denied column;
  `churn`, `age`, and — in primary — `customer_value` absent; absent
  ID/reason/save-offer columns asserted), group-key construction,
  transforms (log1p of 0 = 0, binary recodes), **duplicate-group
  split disjointness** (no group key on both sides of train/test or
  any CV fold, on fixture and on the real split summary logic).
- `tests/test_metrics.py` — hand-computed PR-AUC/ROC-AUC/Brier/ECE,
  precision/recall/F1, precision@k/recall@k/lift, confusion counts on
  known arrays (incl. ties broken by row_index, k > n, all-negative
  edge); bootstrap determinism (seed 42) and paired-difference sign.
- `tests/test_model.py` — dummy = train prevalence; rule tiers +
  train-rate scores; LR/HGB fit on fixture and predict in [0,1];
  tuning driver selects by OOF PR-AUC only and records every config;
  Platt fit on OOF only (monotone, parameters finite); permutation
  importance determinism (same seed → identical drops) and grouped
  block permutes jointly; headline tie rule (within 0.005 → LR).
- `tests/test_pipeline.py` — fetch-hash verification on fixture bytes
  (mismatch raises), processed outputs written with expected columns,
  split sizes/prevalence recorded, scored-test ranking stable-sorted
  with row_index tie-break.
- `tests/test_offline.py` — offline rebuild from committed raw CSV
  produces byte-identical processed CSVs (hash compare). Byte-compared
  tables contain **no environment `*_version` rows, no runtimes, no
  generated-at timestamps** (Days 50–52 lesson) — enforced by schema.
- `tests/test_make_charts.py` — 5 chart files created, non-trivial
  size, charted values match their source CSVs.
- `tests/test_smoke.py` — app imports / data-loading + scorer
  functions run headless (full server smoke is the tester gate, §7);
  scorer output in [0,1] and monotone in `complains` on a fixture.

## 4. Analysis design

### 4.1 Feature set, deny-list, encoding/scaling (locked)

Primary features (11, normalised names): `call_failure`, `complains`,
`subscription_length`, `charge_amount`, `seconds_of_use`,
`frequency_of_use`, `frequency_of_sms`, `distinct_called_numbers`,
`age_group`, `tariff_plan`, `status`.

**Deny-list (never features in any variant):** `churn` (label);
`age` (deterministic duplicate of `age_group`); any customer-ID,
churn-reason, save-offer or retention-outcome field (absent in file —
asserted); any post-month-9 aggregate (none present — asserted by
schema). `customer_value` is denied in the primary model and allowed
only in the labelled ablation variants (§4.6). `row_index` is an
identifier for tie-breaks/joins only, never a feature.

Transforms (identical input matrix for both learned models, so the
comparison is about the learner, not the preprocessing):
- Binary recode: `complains` 0/1 as-is; `tariff_plan` 1→0
  (pay-as-you-go), 2→1 (contractual); `status` 1→0 (active), 2→1
  (non-active).
- Ordinal numeric (assumption stated): `charge_amount` 0–10,
  `age_group` 1–5. No one-hot (levels are ordered; one-hot would
  fragment the 7-row charge-10 and 245-row contractual cells).
- `log1p` on zero-inflated/skewed counts: `call_failure`,
  `seconds_of_use`, `frequency_of_use`, `frequency_of_sms`,
  `distinct_called_numbers`. `subscription_length` untransformed.
- **Logistic regression:** `StandardScaler` fitted inside each
  training fold only (never on validation/test/full data), then LR.
  Coefficients reported per standard deviation (§6).
- **HGB:** same transformed matrix, no scaling (tree splits are
  scale-invariant; log1p kept only for input parity).
- No SMOTE/oversampling anywhere; no `class_weight` in primary models
  (unweighted probabilistic models + threshold choice; a class-weight
  sensitivity is **not** run — calibration integrity over a labelled
  extra). No feature selection beyond §4.1/§4.6.

### 4.2 Models (own code, sklearn only — no new dependency)

Reported in this order, baselines first:
1. **Dummy/prevalence:** constant p = train prevalence for every
   customer. PR-AUC = prevalence baseline by construction.
2. **Rule baseline:** tiers — tier 2 if `complains = 1`, else tier 1
   if `status = 2` (non-active), else tier 0; score = train churn
   rate of the tier (fitted on train/OOF-fold only). Full-data sanity
   rates from the brief: complainers 82.99% (recall 40.4%),
   non-active 47.31% (recall 74.7%), either flag 865 customers at
   49.60% (recall 86.7%) — alert volume is part of the comparison.
3. **Logistic regression:** L2, `solver="lbfgs"`, `max_iter=1000`,
   grid C ∈ {0.01, 0.1, 1, 10} (4 configs).
4. **HistGradientBoostingClassifier:** grid `learning_rate` ∈
   {0.05, 0.1} × `max_leaf_nodes` ∈ {15, 31} × `min_samples_leaf` ∈
   {20, 50} (8 configs); fixed `max_iter=200`, `l2_regularization=0`,
   `early_stopping=False` (no internal random validation split),
   `random_state=42`. Justification: handles skew/zero-inflation and
   interactions (e.g. complains × status) without hand-built terms.
No XGBoost/LightGBM/CatBoost/SHAP/imblearn — none pinned, none needed
at n = 3,150.

### 4.3 Split and validation usage (locked)

- **Group key:** tuple of the 12 model-usable raw columns (11 primary
  + `customer_value`; §"Differences" 8). Identical vectors — including
  the 162 duplicate groups / 14 conflicting-label groups — never
  straddle any split or fold. Coder asserts disjointness and records
  group counts; a naive random split is banned (identical-vector
  leakage).
- **Locked test holdout ≈20%:** `StratifiedGroupKFold(n_splits=5,
  shuffle=True, random_state=42)` over all 3,150 rows; fold 0 = test
  (≈630 customers, ≈99 expected positives — exact n/positives
  measured and recorded, small-n uncertainty handled by bootstrap
  CIs), folds 1–4 pooled = train (≈2,520). Stratification is
  approximate under grouping — actual test prevalence is reported,
  never assumed to be 15.71%.
- **Tuning / calibration / threshold / importance / ablations:**
  inside train only, via the same grouped scheme —
  `StratifiedGroupKFold(5, shuffle=True, random_state=42)` on train,
  out-of-fold (OOF) predictions for every train customer. Scalers,
  rule tier rates and Platt parameters are fitted on training folds /
  OOF predictions only, never on test.
- **Test touched once:** locked configs refit on full train, Platt
  parameters from train OOF applied, evaluated on test exactly once.
  No config, threshold, feature or slice change after seeing test
  numbers; any post-test change voids the test claim and must be
  reported as a new validation result. The Streamlit scorer serves
  the train-fitted logistic coefficients, labelled as such — no
  full-data refit anywhere.

### 4.4 Selection and locking rule

Selection metric: **OOF PR-AUC (average precision)**; baseline =
train prevalence printed beside it. Per family pick the config with
highest OOF PR-AUC; tie-break by OOF Brier (lower), then simpler
config (smaller C; fewer leaves / larger `min_samples_leaf` / lower
learning rate, in that order). **Headline model** = family with
higher OOF PR-AUC, except if the gap is < 0.005 the logistic
regression is headline (interpretability + scorer parity,
pre-registered). All 12 configs recorded in `validation_tuning.csv`;
locked configs + selection source in `model_meta.csv`. If no learned
model beats the rule on OOF PR-AUC, docs say so plainly — the rule is
a serious competitor, and added value may be ranking/calibration
only.

### 4.5 Metrics, calibration, thresholds, alert budgets (locked)

For dummy, rule, LR, HGB (calibrated + uncalibrated for learned
models), on OOF (train) and once on test:
- **Primary: PR-AUC** with prevalence baseline (0.157 full-data;
  split-specific prevalence in tables). Secondary: ROC-AUC.
- **Calibration:** Brier score; 10 equal-width bins [0,0.1)…[0.9,1]
  with bin n, mean predicted, observed rate (empty bins recorded
  with n = 0, never dropped silently); ECE = Σ (n_b/N)·|mean_pred_b −
  observed_b|. **Platt scaling:** own-code logistic regression of
  y on logit(p) with p clipped to [1e-6, 1−1e-6], fitted on train OOF
  predictions of the locked config; applied to the full-train refit's
  test probabilities. Headline = calibrated; uncalibrated beside it
  so the calibration gain/cost is visible. No isotonic (small n,
  Platt's 2 parameters are the honest choice).
- **Threshold metrics:** precision / recall / F1 + confusion counts
  (TP/FP/TN/FN) + alert count/rate at exactly two pre-registered
  thresholds: **0.25 primary** (central cost assumption, §4.7) and
  **0.50 secondary** (conventional, for comparability). No threshold
  shopping on test; both thresholds fixed before test is touched.
- **Alert budgets:** precision@k, recall@k, lift vs prevalence at
  k = top **5% / 10% / 20%** of scored customers (k = ceil(pct·N),
  absolute k printed), ranking by score desc, `row_index` asc
  tie-break, stable sort only.
- **Segment churn rates:** descriptive full-data table (§6) by
  tariff, status, complains, charge band (0 / 1 / 2–4 / 5+), age
  group, subscription band (<12 / 12–35 / 36+ months), and
  complains × status; every cell with n, positives, churn rate,
  share of customers/churners, small-cell flag (n < 100 or
  positives < 10 — contractual will flag). Descriptive, not model
  performance; no segment PR-AUC (cells too small, esp. 6 contractual
  positives).
- **Uncertainty:** bootstrap 95% CIs (1,000 resamples, seed 42,
  customer-level, paired) for test PR-AUC differences headline vs
  dummy, vs rule, vs the non-headline learned model, and Brier
  difference headline calibrated vs uncalibrated. Accuracy reported
  only as a cautionary footnote beside the 84.29% dummy.

### 4.6 Ablations and importance (locked, OOF only)

Ablations (both learned families, locked hyperparameters, same folds,
OOF PR-AUC/ROC-AUC/Brier + ΔPR-AUC vs primary):
A. primary (11 features, with `status`, without `customer_value`);
B. without `status` (10); C. with `customer_value` added (12,
log1p-transformed, scaled for LR); D. without `status`, with
`customer_value` (11). Interpretation locked in advance: B/D measure
how much headline performance is "detecting customers already
disengaging"; C/D measure whether the undisclosed derived value adds
anything beyond its likely inputs. No ablation result changes the
primary feature set after the fact.

Permutation importance (headline model, OOF): baseline OOF PR-AUC;
for each primary feature, 10 repeats (seeds 42–51): within each CV
fold, permute that column in the held-out fold, predict with the
fold model, reassemble OOF scores, record PR-AUC drop (mean ± sd).
Plus one **grouped usage block** (`seconds_of_use`, `frequency_of_use`,
`frequency_of_sms`, `distinct_called_numbers` permuted jointly with
one shared row permutation) because correlated usage features split
credit. Logistic coefficients (per-SD, with odds ratios) give
direction. Importance = predictive contribution in this sample, not
causal effect — stated wherever shown.

### 4.7 Cost / threshold grid (labelled assumptions, no causal claim)

Alert rule: alert if `p(churn) × save_rate × margin_saved >
offer_cost`, i.e. threshold `p* = offer_cost / (save_rate × margin)`.
Grid (illustrative units — `charge_amount` is ordinal, not money, so
no currency is claimed): offer cost ∈ {5, 10, 20}, save rate ∈
{10%, 20%, 30%}, margin saved ∈ {100, 200} (18 cells).
**Central assumption: cost 10, save rate 20%, margin 200 → p* = 0.25**
(the primary threshold in §4.5). For each grid cell, on OOF and on
test: threshold, alert count/rate, TP/FP, and expected net value
`EV = TP × save_rate × margin − alerts × offer_cost` (expected saves
= TP × save_rate under the assumption; FP alerts cost the offer and
save nobody; FN churn uncontacted). Every EV number is labelled
"under assumed save rate — no experiment in this data; uplift needs
a randomised holdout". Sensitivity across the grid is the deliverable,
not a point promise; the chosen threshold's alert volume is reported
so the team sees the workload it implies.

### 4.8 Retention segments and actions (derived, no uplift claim)

Mutually exclusive priority waterfall over all 3,150 customers (each
customer in exactly one segment, first match wins; n, share, churn
rate, median `customer_value` for prioritisation only):
1. **Complainers** (`complains = 1`) — service recovery first: human
   outreach, resolve the complaint before any offer. Owner: care team.
2. **Non-active pay-as-you-go, no complaint** (`status = 2`,
   `tariff_plan = 1`) — win-back / reactivation offer.
3. **Non-active contractual, no complaint** (`status = 2`,
   `tariff_plan = 2`) — check contract/renewal timing, account review;
   no discounting by default.
4. **Active pay-as-you-go, charge level 0** (`status = 1`,
   `tariff_plan = 1`, `charge_amount = 0`) — plan-fit / engagement
   check (lowest charge band churns most; verify plan matches need).
5. **Active, all other** — monitor only; no proactive spend.
Within segments 1–2, contact order = headline risk score, then
`customer_value` (prioritisation use only). Each action states owner,
alert-budget link (§4.5 budgets), assumed cost (§4.7 grid), and the
proving experiment: randomised holdout (e.g. 80/20 contact/no-contact
within segment, pre-registered save definition and window) before any
uplift claim. Segment table is descriptive (full data); it does not
redefine model features or thresholds.

## 5. Determinism, runtime and reproducibility

Seed 42 everywhere (split, CV, HGB, bootstrap; permutation seeds
42–51); `n_jobs=1` where applicable; stable sorts with explicit
tie-breaks (score desc, `row_index` asc) in every ranking —
**never `argpartition`** or other unstable partial sorts; processed
floats 6 dp; row order in every processed CSV fixed by its sort key
(§6). **Runtime budget: full pipeline (offline) + pytest < 8 minutes**
(n = 3,150; 12 configs × 5 folds + ablations + permutation is small);
coder records both runtimes in the checkpoint, tester in
`test_report.md` (runtimes never enter byte-compared tables).
`python src/data_pipeline.py --offline` rebuilds all 16 processed
CSVs (and, via `make_charts.py`, charts) from the committed raw CSV
with no network; rebuild must be **byte-identical** (hash-verified in
`test_offline.py` and by the tester). Live fetch regenerates the raw
CSV byte-identically from the SHA-verified zip.

## 6. Processed tables (16, exact), charts (5), notebook, dashboard

Processed CSVs in `data/processed/` — these 16, no more, no fewer.
No `*_version` rows, no runtimes, no timestamps in any of them.
Budget ≤0.5 MB total. Floats 6 dp.

1. `data_quality.csv` — `metric,value,expected,note`: rows, columns,
   positives, prevalence, missing total, duplicate rows/groups/
   conflicting groups (13- and 12-column definitions), Age-mapping
   check, charge-10 count, zero-usage counts, split disjointness
   result. Sorted by metric.
2. `feature_summary.csv` — `feature,role,min,p25,median,p75,max,mean,
   zero_count,missing_count,unique_count` for all 14 columns; role ∈
   {primary, ablation_only, dropped_duplicate, label}. Source of app
   scorer bounds/defaults. Sorted by feature.
3. `segment_churn_rates.csv` — `segment_type,segment,n,positives,
   churn_rate,share_of_customers,share_of_churners,small_cell_flag`
   (§4.5 segment types). Sorted by segment_type, segment.
4. `split_summary.csv` — `split,n,positives,prevalence,
   duplicate_groups,rows_in_duplicate_groups` for train/test (and
   full for reference). Sorted by split.
5. `validation_tuning.csv` — `model,config_id,params,oof_pr_auc,
   oof_roc_auc,oof_brier,selected` for all 12 configs (params =
   deterministic `k=v;…` string). Sorted by model, config_id.
6. `model_metrics.csv` — `split,model,n,positives,prevalence,pr_auc,
   pr_auc_baseline,roc_auc,brier,ece`; split ∈ {oof,test}; model ∈
   {dummy,rule,logistic,logistic_calibrated,hgb,hgb_calibrated}.
   Sorted by split, model.
7. `threshold_metrics.csv` — `split,model,threshold_label,threshold,
   tp,fp,tn,fn,precision,recall,f1,alert_count,alert_rate`;
   threshold_label ∈ {cost_central_0.25, conventional_0.50}; models
   as in (6) minus dummy (constant score makes thresholds degenerate;
   dummy accuracy footnote lives in docs). Sorted by split, model,
   threshold.
8. `alert_budget_metrics.csv` — `split,model,budget_pct,k,tp,
   precision_at_k,recall_at_k,lift_vs_prevalence`; budget_pct ∈
   {5,10,20}; models exactly {rule, logistic_calibrated,
   hgb_calibrated}.
   Sorted by split, model, budget_pct.
9. `calibration_bins.csv` — `split,model,bin,bin_lower,bin_upper,n,
   mean_predicted,observed_rate`; 10 bins × models in (6) minus
   dummy/rule (rule has 3 distinct scores; its calibration is the
   tier table in docs). Empty bins n = 0 with blank rates.
10. `ablation_metrics.csv` — `model,variant,features_removed,
    features_added,n_features,oof_pr_auc,oof_roc_auc,oof_brier,
    delta_pr_auc_vs_primary`; variant ∈ {primary,without_status,
    with_customer_value,without_status_with_customer_value} ×
    {logistic,hgb}. Sorted by model, variant.
11. `permutation_importance.csv` — `model,feature_or_block,block_type,
    baseline_oof_pr_auc,mean_drop,std_drop,repeats,rank`; headline
    model, 11 features + usage block. Sorted by rank.
12. `logistic_coefficients.csv` — `feature,transform,scaler_mean,
    scaler_scale,coefficient,odds_ratio_per_sd,rank_abs`; full-train
    locked LR (scaler stats from full train — this table is the app
    scorer's model). Sorted by rank_abs.
13. `cost_sensitivity.csv` — `split,offer_cost,save_rate,margin,
    threshold,alert_count,alert_rate,tp,fp,expected_net_value,
    expected_net_per_alert`; headline calibrated model, 18 grid
    cells × {oof,test}. Sorted by split, offer_cost, save_rate,
    margin.
14. `retention_segments.csv` — `priority_rank,segment,definition,n,
    share,churn_rate,median_customer_value,action,owner,
    experiment`; the 5 waterfall segments (§4.8). Sorted by
    priority_rank.
15. `bootstrap_ci.csv` — `comparison,metric,estimate,ci_lower,
    ci_upper,resamples,seed`; test paired differences (§4.5).
    Sorted by comparison, metric.
16. `scored_test_customers.csv` — `row_index,churn,p_dummy,p_rule,
    p_logistic,p_hgb,p_headline_calibrated,rank_headline,
    alert_cost_central,complains,status,tariff_plan,customer_value`;
    ~630 test rows, sorted by rank_headline (score desc, row_index
    asc). Source for hand validation and app score distribution.
    `row_index` is positional, not a customer ID — labelled in docs.
Locked configs, Platt parameters (a, b per learned model), headline
choice + OOF gap, seed, split method, feature list and thresholds are
recorded in a `model_meta` block inside `data/data_source.json`
(JSON, not a byte-compared CSV; still no versions/timestamps), with
the selected flags in `validation_tuning.csv`. Coder must not add a
17th processed table without a plan change.

Charts in `outputs/charts/` — exactly 5 PNGs, legible at README width,
axes to scale (bars from zero), counts labelled, caveat in subtitle
where a chart could be misread. Each chart's data source is a
processed CSV (make_charts reads nothing else):
1. `01_churn_rate_by_segment.png` — churn rate bars for complains,
   status, tariff, charge band with n + positives labelled and
   overall prevalence line; source `segment_churn_rates.csv`;
   subtitle "descriptive association, not causal effect; contractual
   n=245, 6 churners".
2. `02_model_comparison_pr_auc.png` — grouped bars OOF vs test
   PR-AUC by model (dummy/rule first), prevalence baseline line at
   0.157 labelled; source `model_metrics.csv`; subtitle "grouped
   holdout, test touched once; PR-AUC baseline = prevalence".
3. `03_calibration_curve.png` — test binned mean-predicted vs
   observed for LR/HGB calibrated + uncalibrated headline, diagonal,
   bin n annotated; source `calibration_bins.csv`; subtitle "Platt
   fitted on train OOF only".
4. `04_alert_budget_precision_recall.png` — test precision@k and
   recall@k at 5/10/20% budgets, rule vs calibrated learned models,
   lift annotated; source `alert_budget_metrics.csv`; subtitle "if
   the team can contact the top k% scored, how many churners are
   reached".
5. `05_permutation_importance.png` — horizontal bars, mean OOF
   PR-AUC drop ± sd, 11 features + usage block highlighted; source
   `permutation_importance.csv`; subtitle "predictive contribution,
   not causal effect; correlated usage features share credit".

Notebook `notebooks/analysis.ipynb` (~14 cells, executed, 0 errors):
1 md title/estimand/deviation note; 2 code `_find_root()` + load
processed CSVs; 3 md data/windows; 4 code prevalence + data_quality;
5 code segment churn rates (Q1); 6 md leakage/split design; 7 code
split summary + duplicate disclosure; 8 code model metrics OOF vs
test with baseline (Q2); 9 code calibration bins/ECE (Q3); 10 code
alert budgets + threshold metrics; 11 code ablations (Q4); 12 code
permutation importance + LR coefficients; 13 code cost grid +
retention segments (Q5); 14 md caveats + what would prove uplift
(randomised holdout). No model refitting in the notebook — it reads
committed tables and reproduces headline numbers.

Dashboard (`src/app.py`, Streamlit, reads committed CSVs only):
- Header KPI row: n = 3,150, prevalence 15.71%, test n/positives,
  headline test PR-AUC vs 0.157 baseline and vs rule (with CI),
  alert volume at p ≥ 0.25 — each with caveat caption; "features
  months 1–9, label month 12, one Iranian operator (UCI 563)" in
  header.
- Tab 1 "Risk scorer": inputs for the 11 primary features, each
  bounded to observed [min, max] from `feature_summary.csv`
  (sliders/selects: complains 0/1, tariff pay-as-you-go/contractual,
  status active/non-active, age_group 1–5, charge_amount 0–10,
  subscription_length 3–47, usage counts 0–observed max, defaults =
  observed medians); computes logistic probability from
  `logistic_coefficients.csv` + Platt parameters in `data_source.json`
  (own code, transforms mirrored from `features.py`); shows score,
  alert/no-alert at 0.25, and top contributing features. Disclaimer
  on-tab: "Illustrative score from one operator's 2020-donated data;
  not a production churn system; probability = recorded churn by
  month 12 given months 1–9 behaviour, per UCI's documented design."
- Tab 2 "Model performance": model/threshold/alert-budget tables,
  charts 02–04, bootstrap CIs, protocol in text (grouped split, OOF
  tuning, test once).
- Tab 3 "Factors & ablations": segment rates (chart 01), permutation
  importance (chart 05), LR coefficients, ablation table with the
  locked interpretation (§4.6).
- Tab 4 "Retention plan": waterfall segments + actions/owners,
  cost-sensitivity table with assumption labels, proposed randomised
  holdout; no uplift claim anywhere.
- Tab 5 "Methods & caveats": provenance, DOI/licence, roadmap
  deviation, windows, deny-list, duplicate handling, limitations,
  what production would need.
No live scoring claim beyond the labelled logistic scorer; no refit,
no pickle, no external calls in the app.

## 7. Dependencies and quality gates

Day 52 pins verbatim (Python 3.12.3) **minus `openpyxl`** (CSV source;
documented deviation, §"Differences" 7). `requests` kept for pin
consistency although fetch is stdlib. No new runtime dependency.

```
pandas==3.1.1
numpy==2.5.5
matplotlib==3.11.2
plotly==7.1.0
streamlit==1.67.0
requests==2.34.2
pytest==9.2.0
pytest-cov==7.1.0
jupyter==1.1.1
nbformat==5.11.1
scikit-learn==1.9.1
scipy==1.18.1
```

Gates (coder before handoff; tester re-runs; CI enforces):
- venv exists with pinned deps installed; coder hands off a working
  venv. Pipeline (offline) + pytest runtime < 8 min (§5), recorded.
- `black --check` + `ruff check` clean; `mypy src tests` clean, run
  from inside the day folder (strict-by-default, typed tests included).
- `pytest` passes with coverage at/above the CI threshold
  (`--cov=src --cov-fail-under=30`, the Day 52 floor); **one**
  coverage figure recorded in `test_report.md` (app.py exercised by
  smoke, not pytest — expected, stated openly). Expectation: src
  logic modules well covered; do not chase app.py coverage with
  artificial tests.
- Notebook executed, 0 errors; offline rebuild byte-identical (§5);
  no version/runtime/timestamp rows in byte-compared tables.
- Streamlit smoke (tester, mandatory): fresh port ≥8502 (never 8501),
  HTTP 200 on `/` and `/_stcore/health`, clean log, real full-page
  screenshot to `screenshots/dashboard.png`, server killed, port
  verified free; port/statuses/screenshot size recorded.
- **Hand-validation target (exact)**: tester independently recomputes,
  from `scored_test_customers.csv` only (no src/ imports), the
  headline model's test PR-AUC (average precision over
  `p_headline_calibrated` vs `churn`, ties by rank_headline order)
  and precision@10% (k = ceil(0.10·N), TP among top-k by
  rank_headline); both must match `model_metrics.csv` /
  `alert_budget_metrics.csv` exactly (6 dp). All 5 charts
  legibility-checked; every published number verified against
  committed CSVs.
- Orchestrator validate 11/11; data <1 MB/file, <5 MB/day (budget
  §2.3); `.gitignore` diffed against §3 (`data/` and raw CSV not
  excluded; zip excluded); no secrets; zip not staged.
- Publisher frozen-tree check immediately before push: every file the
  READMEs reference exists on disk; UCI licence re-checked on the
  live record; live GitHub page renders.
- Root updates (publisher/optimizer, spec): root `README.md` day-53
  table row mirroring the Day 52 row format — dataset + DOI + licence,
  roadmap-deviation note (telecom churn, not Online Retail), test
  n/positives, headline test PR-AUC vs 0.157 baseline and vs rule
  with CI, calibration (Brier/ECE), ablation verdict, caveats, pytest
  count + single coverage figure, status Done with date — plus the
  Day 53 headline-findings paragraph and insights link in the Day 52
  positions. Root `CHANGELOG.md`: new dated
  `## YYYY-MM-DD — Day 53: Customer Churn Prediction` entry at the top
  of the dated entries, mirroring Day 52's entry structure (source/
  hashes/raw size, deviation rationale, protocol, locked
  hyperparameters, headline metrics, caveats, test counts). No other
  root files change; Dependabot config already covers every day's
  `requirements.txt` (verify day-53 entry exists or is glob-covered,
  add if the config enumerates days explicitly).

## 8. Success checklist (gate)

- [ ] Roadmap deviation (telecom UCI 563, not Online Retail) recorded
      with reason in plan/README/methods/app; no e-commerce transfer
      claim anywhere
- [ ] Zip + CSV SHA-256 verified against §2.1, raw CSV committed
      byte-identical (131,728 B), zip gitignored and unstaged;
      `data/` ≤5 MB, every file <1 MB
- [ ] Schema asserted: 3,150 rows, 14 cols, double-space headers
      normalised, 0 missing, no ID column, 495 positives / 15.71%,
      Age↔Age Group determinism; mismatch stop-and-reported
- [ ] Deny-list honoured and tested: no `churn`/`age`/ID/reason/
      offer field in any variant; `customer_value` ablation-only;
      primary = exactly the 11 locked features with locked transforms
- [ ] Duplicates disclosed (314 rows / 162 groups / 14 conflicting),
      never deduped; duplicate-grouped split + CV disjointness test
      passes (no group straddles train/test or any fold)
- [ ] Split locked: StratifiedGroupKFold(5, shuffle, seed 42), fold 0
      = test ≈20%, exact test n/positives/prevalence recorded;
      tuning/calibration/threshold/importance/ablations OOF-in-train
      only; test touched once after locking
- [ ] Baselines first (dummy prevalence, complains/non-active rule
      with tier rates + alert volume); LR (C grid) + HGB (8-config
      grid) tuned on OOF PR-AUC only, all 12 configs recorded,
      headline rule incl. <0.005 → LR applied and recorded
- [ ] PR-AUC primary with prevalence baseline printed beside it;
      ROC-AUC, Brier, calibration bins + ECE, precision/recall/F1 +
      confusion at 0.25 and 0.50, precision@k/recall@k/lift at
      5/10/20% budgets — OOF and test, per §4.5
- [ ] Platt calibration fitted on train OOF only; headline test
      probabilities calibrated, uncalibrated reported beside them
- [ ] Ablations A–D × both families on OOF with ΔPR-AUC and locked
      interpretation; permutation importance (11 features + usage
      block, 10 repeats, OOF) + LR coefficients; importance never
      stated as causal
- [ ] Cost grid 18 cells with EV formula, central p* = 0.25, alert
      volumes, assumption labels, sensitivity — no causal/uplift or
      "save X customers" claim anywhere
- [ ] Retention waterfall: 5 mutually exclusive segments summing to
      3,150, each with n/share/churn rate/action/owner/experiment
      (randomised holdout proposed)
- [ ] Segment churn rates with n/positives/small-cell flags
      (contractual 245/6 flagged); tenure/call-failure honest nulls
      reported; accuracy only as dummy footnote
- [ ] Exactly 16 processed CSVs and 5 charts as specified (§6),
      charts legible/to scale with caveat subtitles and named CSV
      sources; notebook ~14 cells executed, 0 errors
- [ ] Determinism: seed 42, stable sorts + row_index tie-breaks,
      never `argpartition`; offline rebuild byte-identical; no
      version/runtime/timestamp rows in byte-compared tables
- [ ] black/ruff/mypy clean from inside day folder; pytest passes,
      one coverage figure recorded (≥30 floor); pipeline + pytest
      < 8 min, runtimes in reports only
- [ ] Streamlit smoke ≥8502, HTTP 200 + health, real screenshot,
      server killed, port free; scorer inputs bounded to observed
      ranges with on-tab disclaimer
- [ ] Hand-validated headline test PR-AUC + precision@10% exact (§7);
      orchestrator validate 11/11; .gitignore/data-size rules honoured
- [ ] README/insights/methods/dashboard carry estimand, windows,
      right-censoring/left-truncation, suspect-feature and
      offline-only caveats prominently; attribution Iranian Churn
      (2020), DOI 10.24432/C5JW3Z, CC BY 4.0; every number verified
      against committed CSVs
- [ ] Root README row + findings paragraph and CHANGELOG entry per
      §7 spec; UCI licence re-checked (publisher)
- [ ] Frozen-tree check; staged files md5-identical to disk (publisher)

## 9. Risks

The headline risk is a too-good score: `complains` (82.99% churn) and
`status` (47.31%) are semantically adjacent to the label, so PR-AUC
may largely measure "detecting customers already disengaging" rather
than forecasting from usage — the without-Status ablation, rule
baseline at equal alert volume, and locked interpretation keep that
honest, and a collapse without Status is reported as the finding, not
hidden. Duplicate vectors (314 rows, 14 conflicting-label groups)
would leak under a naive split — grouped split/CV plus the
disjointness test bound it; whether duplicates are distinct customers
is unknowable without IDs and is disclosed, not resolved. Test
positives ≈99 make test PR-AUC noisy — bootstrap CIs and OOF
estimates accompany every headline comparison, and no decision is
taken on test. Contractual customers (245, 6 positives) make tariff
segments fragile — small-cell flags, no segment PR-AUC, no
"contracts cause loyalty" reading. `Customer Value`'s undisclosed
formula could encode post-window information — excluded from primary,
ablation-only, prioritisation use labelled. Charge level is ordinal,
not money, so all cost arithmetic stays in labelled illustrative
units. One operator, aggregates only, no timestamps: no recency,
trend, hazard, or transfer claim survives contact with this file, and
the docs must not pretend otherwise.
