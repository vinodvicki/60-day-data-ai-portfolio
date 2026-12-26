# Day 49 — Predictive Machine Maintenance: Build Plan

Role 2 (Planner), 2026-12-26. Source of truth for the coder: this plan
plus `research_brief.md` (verified source; endpoints, generating rules
and counts copied, never re-searched). Where plan and brief differ,
this plan wins and the difference is listed in §9. Build **only** the
files in §5 — no clutter. Structure mirrors Day 48 (exact file-tree
shape, 5 charts, `docs/methods_and_caveats.md`, checkpoint naming,
§8 checklist), adapted for a classification deliverable.

Roadmap scope: "Use labeled equipment records to predict failure risk
and evaluate alert precision. Deliverable: Failure risk model and
maintenance priority list." Phase/skills: supervised classification at
low prevalence, leakage control, alert-budget evaluation, calibration,
dashboard. Exact full-population design — all 10,000 records, no
sampling of the dataset itself (the train/validation/test split in §4
is the only partition).

**Headline caveat (dashboard banner, README top, insights top, chart
captions — never buried):** this dataset is **synthetic** — simulated
milling-process records, not measurements from real machines — it has
**no timestamp and no machine identity**, so the task is
**contemporaneous classification** of operating states, **not**
forecasting, remaining-useful-life, or early-warning lead time; and
three of its five failure modes are **deterministic published rules on
the input features** (brief §3), so a high score largely means the
model **recovered the simulator's rules**, not that it can predict
real equipment failure. No production, deployment, or real-machine
claim is made anywhere. The honest deliverable is an
alert-precision / alert-budget evaluation methodology at 3.39%
prevalence, with a documented-rule baseline the ML models are judged
against transparently.

## 1. Problem, audience, research questions

Audience: a maintenance / reliability / ML-practitioner reader asking
how well failure alerts can be prioritised when failures are rare
(339/10,000 = 3.39%), what precision a team buys at a given inspection
budget, and how much of the apparent skill is rule recovery versus
learned signal. It is a methods demonstration on simulated data, not
an operational maintenance system.

- **Q1 (prevalence & label quality):** How rare is failure overall and
  by `Type`, how do the five failure modes overlap, and where does the
  published documentation disagree with the CSV (mode counts,
  `Machine failure` vs OR of modes, `Type` mix, `UDI`/`UID`)?
- **Q2 (ML vs rules vs trivial):** On held-out data, how do the ML
  models compare with the documented-rule baseline and the
  never-alert baseline on PR-AUC (headline), precision/recall/F1 at a
  validation-chosen threshold, and TP/FP/FN counts? If ML does not
  beat the published rules, that is reported plainly as the finding.
- **Q3 (rule recovery):** How much does adding the three engineered
  rule quantities (temperature difference, power, overstrain ratio)
  add over raw features only, and do permutation importances line up
  with the known generating rules?
- **Q4 (alert budget):** If a team can inspect only the top
  1%/2%/5%/10% highest-risk records, what precision@budget and
  recall@budget does each model deliver, and what operating threshold
  follows from a labelled 10:1 missed-failure:false-inspection cost
  assumption (sensitivity 5:1 and 20:1)?
- **Q5 (per-mode ceiling):** What recall is achieved within each
  failure mode, and how do the partly-random TWF and fully-random RNF
  modes cap achievable recall?
- **Q6 (calibration & priority list):** Are the primary model's scores
  calibrated enough to call probabilities (reliability bins + Brier,
  before/after Platt scaling), and what does the resulting ranked
  demonstration priority list over held-out simulated records contain?

Comparison rule: every ML number is shown beside the rule baseline
and the prevalence/never-alert reference in the same table or chart.
**Accuracy is never a headline** (never-alert = 96.61% accuracy,
0 failures caught); it appears only in `model_metrics.csv` as a
reference column and in text only next to the never-alert figure.
ROC-AUC is secondary only, always labelled as flattering at low
prevalence. No model leaderboard framing: the comparisons that matter
are ML vs rules, engineered vs raw, and precision vs alert budget.

## 2. Data design (frozen from brief §1–§4)

**Source:** AI4I 2020 Predictive Maintenance Dataset, UCI Machine
Learning Repository dataset 601, S. Matzka (2020), DOI
10.24432/C5HS5C, **licence CC BY 4.0**. Direct download (HEAD-verified
HTTP 200 by the researcher, no key/account):
`https://archive.ics.uci.edu/static/public/601/ai4i+2020+predictive+maintenance+dataset.zip`
(zip ≈509.9 KB; contains `ai4i2020.csv` ≈522 KB — coder confirms exact
bytes + SHA-256 at fetch). Introductory paper: Matzka (2020),
*Explainable Artificial Intelligence for Predictive Maintenance
Applications*, Proc. AI4I, 69–74, DOI 10.1109/AI4I49448.2020.00023.

Attribution (CC BY 4.0): credit Matzka/UCI + DOI + licence + access
date + modifications (none to raw values; derived columns only in
processed files) in `data/README.md` and the project README. The
project `LICENSE` (MIT, Victor, copied from Day 48) covers this
project's code only and does **not** relicense the dataset; say so in
`data/README.md`. At ≈522 KB the raw CSV is under the portfolio's
1 MB/file and 5 MB/day commit limits, so **commit
`data/raw/ai4i2020.csv` byte-for-byte as extracted** (no re-serialised
copy) as the provenance record. `.gitignore` must not exclude any part
of `data/` and needs no exact-path large-file rule (Day 1 lesson d).

**Columns and leakage rules (frozen, non-negotiable):**

| Column | Role |
|---|---|
| `UDI` | Row key only — **never a feature** |
| `Product ID` | Identifier only — **never a feature** (its letter duplicates `Type`); retained in prediction/priority outputs for traceability (§4) |
| `Type` (L/M/H) | Feature (categorical) |
| `Air temperature [K]`, `Process temperature [K]`, `Rotational speed [rpm]`, `Torque [Nm]`, `Tool wear [min]` | Features (the five sensor/process variables) |
| `Machine failure` | **Target** (binary, as published — never repaired to match the mode OR) |
| `TWF`, `HDF`, `PWF`, `OSF`, `RNF` | Failure-mode labels — **never features**; post-hoc per-mode analysis only |

Usable model inputs are exactly six: `Type` + the five process
variables, plus the three disclosed engineered quantities in §4 for
the engineered variants. Exact CSV header (coder asserts):
`UDI,Product ID,Type,Air temperature [K],Process temperature [K],Rotational speed [rpm],Torque [Nm],Tool wear [min],Machine failure,TWF,HDF,PWF,OSF,RNF`
(first column is `UDI` in the CSV; the UCI feature table says `UID` —
handle the real header, disclose the discrepancy).

**Generating rules (brief §3, copied verbatim; thresholds fixed a
priori from documentation, never tuned on any split):**

- **HDF:** process − air temperature difference < 8.6 K **and**
  rotational speed < 1,380 rpm.
- **PWF:** power = torque × rotational speed (rad/s) < 3,500 W **or**
  > 9,000 W, where speed in rad/s = rpm × 2π/60.
- **OSF:** tool wear × torque > 11,000 min·Nm for L, > 12,000 for M,
  > 13,000 for H (L lowest, H highest — UCI authoritative).
- **TWF:** replace-or-fail at a randomly selected tool-wear time in
  200–240 min, outcome randomly assigned — only the wear window is
  observable signal.
- **RNF:** 0.1% random failure regardless of parameters — unpredictable
  by construction, an irreducible error floor.

**Discrepancies — coder assertions and disclosures (frozen).** The
dataset is a static published file, so secondary-verified counts are
**hard assertions**: if the fetched file disagrees, the pipeline fails
loudly, writes nothing partial, and the coder reports the mismatch to
the orchestrator instead of publishing secondary numbers (a changed
upstream file is a plan change, not a silent update). Assert exactly:
10,000 rows × 14 columns; exact header above; no missing values;
`UDI` distinct and exactly 1–10,000; `Product ID` first letter equals
`Type` on every row; `Type` ∈ {L, M, H} with counts L 6,000 / M 2,997 /
H 1,003 (documented 50/30/20 is wrong — disclose); `Machine failure`
positives = 339 (3.39%); mode positives TWF 46 / HDF 115 / PWF 95 /
OSF 98 / RNF 19 (documentation text says TWF 51 fails of 120 events
and RNF "only 5" — disclose both); all six label columns binary
{0, 1}; torque ≥ 0, tool wear ≥ 0, rotational speed > 0. Assert also
that the computed HDF/PWF/OSF rule flags (§4) **exactly equal** the
published `HDF`/`PWF`/`OSF` columns on all 10,000 rows — the
deterministic-rule claim is verified, not assumed; any mismatch stops
the build and is reported. Computed and disclosed in
`data_quality.csv` + `data/README.md` (expected ≈, not hard-asserted,
because the brief's figures are approximate): failures with no mode
recorded (≈9), rows with a mode flag but `Machine failure = 0`
(≈18 RNF; report per mode), rows with ≥2 modes (mode counts sum to
373 > 339), failure rate by `Type`, sensor min/max per variable.
The data are never silently "fixed": target is `Machine failure` as
published.

**Fallbacks (brief §7, in order):** retry the UCI static zip; then the
dataset-page download / `ucimlrepo` `fetch_ucirepo(id=601)` (same
source, same licence; `ucimlrepo` is not a pinned dependency — use it
only as a one-off fetch route and record it, do not add it to
requirements). If UCI is unreachable, report the blocker with
evidence; switching to UCI SECOM (179) changes the story and needs
orchestrator sign-off recorded as a plan change — never a silent
coder switch. Labelled synthetic data only as last resort
(`data/raw/*_synthetic.*`, git-ignored, `synthetic: true`, seed 42 in
`data_source.json`; the `.gitignore` pattern is added only if this
triggers) and never presented as the AI4I benchmark. No Kaggle
mirrors.

## 3. Pipeline spec (`src/data_pipeline.py`)

CLI: default = live fetch + build processed; `--offline` = rebuild
processed from the committed raw CSV, **no network**, byte-identical
processed output, does not touch `data_source.json` or raw files
(Day 45–48 precedent). Fetch uses stdlib `urllib` + `zipfile` only
(no new dependency): download the zip to memory/temp, extract
`ai4i2020.csv`, run all §2 assertions, write the raw CSV
byte-for-byte as extracted, record provenance. Retries on 429/5xx,
max 3, backoff 1/2/4 s, timeout 30 s, `User-Agent` set. One request
total; do not add query shapes.

Determinism pins: seed 42 everywhere (split, CV, models, permutation
importance, bootstrap); stable sorts (`kind="mergesort"`) with the §5
sort key per file; ranking tie-break score descending then `UDI`
ascending everywhere a ranking is produced; floats at fixed 6 dp in
processed CSVs (metrics computed at full precision before rounding);
JSON `sort_keys=True`, indent 2; CSV `lineterminator="\n"`;
single-threaded model training (`n_jobs=1`); no dict/set-iteration or
`PYTHONHASHSEED` dependence. Charts regenerate from processed data;
PNG byte-identity is not required, processed-data byte-identity is.
Size budget: every committed data file < 1 MB, `data/` total < 5 MB
(expected: raw ≈522 KB, processed well under 1 MB total).

`data/data_source.json` fields: `dataset` (name, UCI id 601, DOI,
licence CC BY 4.0, citation, paper DOI), `download_url`,
`fetched_at_utc`, `zip_bytes`, `csv_filename`, `csv_bytes`,
`csv_sha256`, `rows`, `columns`, `header` (verbatim list),
`counts` (failure positives, prevalence, per-mode positives, `Type`
counts, label-vs-OR mismatch counts), `rule_column_match`
(HDF/PWF/OSF exact-match booleans), `synthetic: false`,
`modifications` ("none to raw values; derived columns in processed
files only"), `known_discrepancies` (the §2 list), `offline_note`
("`--offline` reproduces every processed figure from the committed
CSV"). Offline mode reads it, never rewrites it.

Environment (Day 48 precedent): **per-day `.venv`**, created by the
coder — hardlink-copy the Day 48 venv (`cp -al`) or
`python3.12 -m venv .venv` + install pins — then verify imports and
exact versions before building. Pins verbatim Day 48, in both
`requirements.txt` and `src/requirements.txt` (header updated to
Day 49 / fetch date): `pandas==3.1.1 numpy==2.5.5 matplotlib==3.11.2
plotly==7.1.0 streamlit==1.67.0 requests==2.34.2 pytest==9.2.0
pytest-cov==7.1.0 jupyter==1.1.1 nbformat==5.11.1
scikit-learn==1.9.1 scipy==1.18.1` (scikit-learn is the modelling
library this day; `requests`/`scipy` unused — fetch is stdlib —
kept for pin consistency, noted in README; plotly is the dashboard,
matplotlib the PNG charts). No SMOTE/imbalanced-learn, no XGBoost/
LightGBM, no SHAP — sklearn only, no new dependency without a plan
change. Dev tools in the venv: ruff 0.17.4, black 26.10.1, mypy 2.4.1
(root `requirements-dev.txt`). `pyproject.toml` mirrors Day 48
verbatim except header comment (ruff/black line-length 88, pytest
testpaths, coverage source `src`, mypy strict-by-default
`disallow_untyped_defs`; mypy run from inside the day folder as
`python -m mypy src tests`). Tester works in the coder's venv and
provisions nothing — missing venv = "blocked: no venv" (AGENTS.md).

## 4. Modelling and evaluation design (exact, frozen)

**Split.** Stratified train/validation/test = **60/20/20** on
`Machine failure`, seed 42, shuffled: train 6,000 (≈203 failures),
validation 2,000 (≈68), test 2,000 (≈68); exact counts recorded in
`split_summary.csv` and stated beside every metric. Roles are strict:
models fit on **train only**; validation is used for (a) primary-model
selection, (b) Platt calibration fitting, (c) operating-threshold
selection — this reuse is disclosed as a mild optimism source for
validation figures; **test is touched once**, for final reported
metrics, alert-budget table, per-mode recall, calibration check and
the priority list. All preprocessing (one-hot encoding, scaling) is
fitted inside the training data only, via sklearn `Pipeline` /
`ColumnTransformer`; no statistic from validation/test enters any fit.
Additionally, **stratified 5-fold cross-validation inside the train
split only** (shuffle, seed 42) reports PR-AUC mean/SD per ML model as
a stability check; hyperparameters are frozen below and are **not**
tuned by CV or anywhere else.

**Features.** Raw set: `Type` one-hot (L/M/H, all three columns) + the
five process variables. Engineered set adds exactly three disclosed
rule-recovery quantities (brief §3 — real physical quantities, and
exactly what the simulator thresholded; labelled as rule recovery
wherever the engineered models are reported):

- `temp_diff_K = process temperature − air temperature`
- `power_W = torque × rotational speed × 2π/60`
- `overstrain_ratio = (tool wear × torque) / threshold(Type)`,
  threshold L 11,000 / M 12,000 / H 13,000 min·Nm (ratio > 1 ⟺ OSF rule)

**Models (exactly these five rows; no others):**

| ID | Model | Features | Frozen configuration |
|---|---|---|---|
| `never_alert` | Trivial baseline | — | Predicts 0 for every record |
| `rules_strict` | Documented-rule baseline | rule flags | Alert iff HDF-rule ∨ PWF-rule ∨ OSF-rule (computed from inputs, §2 formulas) |
| `rules_plus_twf` | Rule baseline + wear window | rule flags | `rules_strict` ∨ (tool wear ≥ 200 min) |
| `logreg_raw` | Logistic regression | raw | `C=1.0`, `solver="lbfgs"`, `max_iter=1000`, `class_weight="balanced"`; numeric scaled (`StandardScaler`, train-fitted), `Type` one-hot |
| `logreg_engineered` | Logistic regression | raw + 3 engineered | Identical configuration to `logreg_raw` (the pair isolates the engineered-feature effect, Q3) |
| `random_forest_engineered` | Random forest | raw + 3 engineered | `n_estimators=500`, `min_samples_leaf=2`, `max_features="sqrt"`, `class_weight="balanced_subsample"`, `random_state=42`, `n_jobs=1`; `Type` one-hot, no scaling |

(Six rows counting both rule variants and the trivial baseline; the
three ML models are the only fitted models.) Class imbalance is
handled by class weights + threshold moving only. **Resampling
(SMOTE or otherwise) is banned in this project** — with
deterministic-rule structure it mainly duplicates rule-boundary points
and inflates apparent performance (brief §5); the test prevalence
stays 3.39% untouched. Rule thresholds come from the documentation,
fixed a priori, never tuned on validation or test. Rule models are
binary alerts: they have an operating point, not a ranking, so they
appear in `model_metrics.csv` and as single points on charts 02–03,
not in the alert-budget ranking table.

**Primary model selection (pre-declared).** Among the three ML
models, primary = highest validation PR-AUC; ties within 0.005
resolve toward the simpler model in the order `logreg_raw` >
`logreg_engineered` > `random_forest_engineered`. The selection, all
three validation PR-AUCs, and the tie rule outcome are recorded in
`model_metrics.csv` / insights. Only the primary model is calibrated,
thresholded for the headline operating point, and used for the
priority list; the other ML models are reported for the Q2/Q3
comparisons.

**Calibration.** Class weighting distorts raw probabilities, so the
primary model's validation scores are Platt-scaled (logistic
regression on the validation score, i.e. `CalibratedClassifierCV`
with `method="sigmoid"`, `cv="prefit"` semantics implemented
explicitly so the fit set is exactly the validation split). The
calibrated score is the only quantity ever called a probability /
risk; uncalibrated scores are labelled "ranking score". Calibration
is checked on **test**: Brier score calibrated vs uncalibrated, and
reliability bins (`calibration_bins.csv`: 10 fixed-width bins
[0,0.1), …, [0.9,1.0], empty bins kept, with `n`, mean score, observed
failure rate per bin, for both score versions). Platt scaling is
monotonic, so rankings, alert budgets and PR-AUC are unchanged by
calibration — state this where the priority list is presented.

**Operating threshold.** Chosen on validation only, for the primary
model's calibrated score, minimising the labelled illustrative cost
`10 × FN + 1 × FP` (missed failure assumed 10× a false inspection —
an assumption, not measured cost data; no real cost data exists
here). `threshold_sweep.csv` records the full validation sweep
(threshold, TP/FP/FN/TN, precision, recall, F1, cost at 5:1 / 10:1 /
20:1) so the sensitivity of the choice is auditable; the chosen
threshold and the 5:1/20:1 alternatives are reported in insights.
Each non-primary ML model also gets a validation cost-chosen threshold
by the same rule, so test precision/recall/F1 rows are comparable;
rule models use their natural binary alert; `never_alert` has no
threshold. Thresholds are never chosen or adjusted on test.

**Metrics (`model_metrics.csv`, one row per model × {validation,
test}).** Columns: model, split, `n`, positives, prevalence,
**PR-AUC** (average precision; random baseline = prevalence ≈ 0.034,
stated wherever PR-AUC appears), ROC-AUC (secondary), Brier score
(ML models; blank for rule/trivial rows), chosen threshold (blank
where not applicable), TP/FP/FN/TN, alert count and alert rate,
precision, recall, F1, Wilson 95% intervals for precision and recall,
and accuracy in a final reference-only column. With ≈68 test
positives, bare decimals are banned in prose: precision/recall always
appear with TP/FP/FN counts and the test positive count. For the
primary model on test, a bootstrap 95% interval for PR-AUC (2,000
resamples of test predictions, seed 42, percentile method) is recorded
in `model_metrics.csv` (extra columns, blank for other rows).
Near-perfect scores (≈100% precision/recall) are treated as a leakage
defect to investigate, not a headline (brief §3.4): RNF + random TWF
make them impossible without leakage.

**Alert-budget table (`alert_budget.csv`, test split, three ML
models).** For budgets top 1%/2%/5%/10% of the 2,000 test records
(20/40/100/200 alerts), ranked by score descending, `UDI` ascending
tie-break: alerts, TP, FP, FN, precision@budget, recall@budget, and
lift vs prevalence (precision@budget / test prevalence). This is the
operational core (Q4): "inspect N alerts, catch X% of failures at Y%
precision". The rule baselines' single operating points are quoted
beside it in insights/dashboard from `model_metrics.csv`.

**Per-mode recall (`per_mode_recall.csv`, test split).** For
`rules_strict`, `rules_plus_twf` and the primary model at its chosen
threshold: per mode (TWF/HDF/PWF/OSF/RNF), denominator = test rows
with mode = 1 **and** `Machine failure = 1` (the failures the alert
system is scored on), caught count, recall; plus mode = 1 total and
mode = 1 with `Machine failure = 0` count, so the label-vs-OR mismatch
is visible in the same table. Denominators are small (RNF especially,
≈4 expected) — counts always shown, no bare percentages. Expected
pattern, to be confirmed not assumed: HDF/PWF/OSF near-perfectly
recoverable, TWF partial, RNF ≈ alert rate. Mode columns are used
here only as post-hoc analysis labels, never as features.

**Permutation importance (`permutation_importance.csv`).** Primary
model, validation split, PR-AUC drop, `n_repeats=10`, seed 42, per
input column of the primary model's feature matrix (one-hot `Type`
columns reported individually). Checked against the known rules
(temp diff / power / overstrain should dominate for engineered
models) and labelled rule recovery; if they do not dominate, that
surprise is reported, not hidden.

**Maintenance priority list (`priority_list.csv`) — exact definition.**
The **top 50 held-out test records** (top 2.5% of 2,000) ranked by the
primary model's calibrated risk score (descending, `UDI` ascending
tie-break). Held-out only: no training or validation record appears,
and no record is scored by a model that trained on it. Columns:
`rank`, `UDI`, `Product ID`, `Type`, the five process variables,
`temp_diff_K`, `power_W`, `overstrain_ratio`, `risk_score`
(calibrated), `alert_at_chosen_threshold` (bool), rule flags computed
from inputs (`hdf_rule`, `pwf_rule`, `osf_rule`, `twf_window`),
and post-hoc evaluation columns suffixed `_posthoc`
(`actual_machine_failure_posthoc`, `actual_modes_posthoc`) that were
**not** available at scoring time and are labelled as such wherever
shown (dashboard hides them behind a toggle, default off).
`Product ID` (and `UDI`) are included **for traceability/actionability
only** — a real priority list must name the unit to inspect — and are
never model features; because rows are anonymous simulated datapoints
with no machine identity or time, the list is labelled a
**demonstration priority list over simulated records**, not a work
order list. Full ranked scores for all 2,000 test records (all ML
models + rule flags + post-hoc labels) are in `test_predictions.csv`,
and validation equivalents in `validation_predictions.csv`, so every
headline number is reproducible from committed CSVs.

Explicitly **not** computed: remaining-useful-life or time-to-failure,
lead-time/early-warning claims, per-machine risk (no machine ID),
real cost savings, deployment recommendations, SHAP values, tuned
hyperparameters, resampled-data metrics, accuracy headlines.

## 5. File tree (exact, mirrors Day 48)

```
day-49-predictive-machine-maintenance/
├── README.md  LICENSE  pyproject.toml  requirements.txt
├── .gitignore  .pre-commit-config.yaml
├── research_brief.md  plan.md  test_report.md  publisher_handoff.md
├── checkpoint-stage1-researcher.md … checkpoint-stage5-optimizer.md
├── data/
│   ├── README.md  data_source.json
│   ├── raw/ ai4i2020.csv            (committed byte-for-byte, ≈522 KB)
│   └── processed/ split_summary.csv  data_quality.csv
│       class_and_type_summary.csv  cv_summary.csv
│       model_metrics.csv  alert_budget.csv  threshold_sweep.csv
│       calibration_bins.csv  per_mode_recall.csv
│       permutation_importance.csv  validation_predictions.csv
│       test_predictions.csv  priority_list.csv
├── docs/methods_and_caveats.md
├── notebooks/analysis.ipynb (executed, 0 errors)
├── outputs/insights_summary.md
├── outputs/charts/01_failure_modes_and_prevalence.png
│   02_pr_roc_curves.png
│   03_alert_budget.png
│   04_per_mode_recall.png
│   05_calibration_and_scores.png        (exactly 5)
├── screenshots/dashboard.png (real Streamlit capture, <1 MB)
├── src/__init__.py  data_pipeline.py  features.py  model.py
│   metrics.py  make_charts.py  app.py  requirements.txt
└── tests/conftest.py  test_features.py  test_model.py
    test_metrics.py  test_pipeline.py  test_offline.py
    test_make_charts.py  test_smoke.py
```

56 files in the final tree, excluding `.venv`/caches. `.gitignore`
and `.pre-commit-config.yaml` copy Day 48 verbatim (`.gitignore`:
caches/`.venv`/`.env`/`*.key`/`*.log`/secrets/notebook checkpoints —
**no `data/` pattern**, and no exact-path rule is needed: the
≈522 KB raw CSV is committable under the 1 MB/file, 5 MB/day limits);
`LICENSE` copies Day 48 (MIT, Victor; code only, §2); `pyproject.toml`
mirrors Day 48 with Day 49 header. Sort orders (all mergesort,
frozen): raw CSV as extracted (source order, `UDI` ascending);
`split_summary` train/validation/test; `data_quality` fixed check
order; `class_and_type_summary` by `Type` (L, M, H) then overall row;
`cv_summary` by model (table order §4); `model_metrics` by model
(§4 order) then split (validation, test); `alert_budget` by model
then budget ascending; `threshold_sweep` by threshold ascending;
`calibration_bins` by score version (uncalibrated, calibrated) then
bin; `per_mode_recall` by model then mode (TWF, HDF, PWF, OSF, RNF);
`permutation_importance` by importance descending then feature name;
`validation_predictions` / `test_predictions` by `UDI` ascending;
`priority_list` by rank. Per-file responsibilities:

- `src/features.py`: pure functions, no I/O — engineered quantities
  (`temp_diff_K`, `power_W`, `overstrain_ratio` + per-type thresholds),
  rule flags (HDF/PWF/OSF/TWF-window) from inputs, feature-matrix
  builders for raw/engineered sets, and the **leakage guard**: an
  explicit feature allowlist and an assertion helper that raises if
  `UDI`, `Product ID`, `Machine failure` or any mode column is ever
  present in a feature matrix. This is a primary unit-test surface.
- `src/metrics.py`: pure functions, no I/O — confusion counts,
  precision/recall/F1, PR-AUC/ROC-AUC wrappers, Wilson interval,
  bootstrap PR-AUC interval (seeded), alert-budget computation with
  the frozen tie-break, calibration bins + Brier, per-mode recall,
  cost-threshold selection from a sweep.
- `src/model.py`: split construction (stratified 60/20/20, seed 42),
  the three frozen sklearn pipelines, train-only CV, validation
  scoring, primary selection rule, Platt calibration on validation,
  threshold selection, test scoring, permutation importance; returns
  the processed tables of §4. No file I/O beyond what the pipeline
  hands it.
- `src/data_pipeline.py`: live fetch (stdlib urllib/zipfile, retries),
  §2 assertions, raw writing byte-for-byte, `data_source.json`,
  processed building via `features.py`/`model.py`/`metrics.py`, CLI
  default/`--offline`. `--offline` reads the committed raw CSV,
  re-runs assertions + modelling deterministically, rebuilds processed
  byte-identically, never touches `data_source.json` or raw files.
- `src/make_charts.py`: exactly 5 charts (§6) from processed CSVs
  only; no network, no model fitting.
- `src/app.py`: Streamlit dashboard (§6) from processed CSVs only;
  no network, no model fitting at render time.
- Processed files: `split_summary` (split, n, positives, prevalence);
  `data_quality` (`check`, `value`, `detail`, fixed order: shape,
  header, missing, Type counts vs documented, failure/mode counts vs
  documented, label-vs-OR mismatches per mode, mode overlaps,
  rule-column exact-match results, `UDI`/`UID` note, sensor ranges);
  `class_and_type_summary` (per `Type` + overall: n, failures,
  failure rate, mode counts); `cv_summary` (model, fold PR-AUCs or
  mean/SD — mean/SD plus per-fold columns); `model_metrics`,
  `alert_budget`, `threshold_sweep`, `calibration_bins`,
  `per_mode_recall`, `permutation_importance` per §4;
  `validation_predictions` / `test_predictions` (`UDI`, `Product ID`,
  `Type`, five process variables, three engineered quantities, rule
  flags, per-ML-model scores, primary calibrated score where
  applicable, post-hoc label + mode columns suffixed `_posthoc`);
  `priority_list` per §4.
- `notebooks/analysis.ipynb`: executed, 0 errors, root resolved from
  the notebook's own location (`_find_root()` checking for
  `data/processed/model_metrics.csv`; Day 1 lesson e) — never
  `Path.cwd()` alone. Sections mirror Q1–Q6 + caveats; reads
  processed CSVs only (no refitting).
- `README.md` (Day 48 shape): title; headline synthetic/rule-recovery/
  not-forecasting caveat **before** any metric; dashboard screenshot;
  Data (AI4I 2020, UCI 601, CC BY 4.0 attribution + DOI, synthetic,
  10,000×14, prevalence, discrepancies, sizes); Headline findings
  (ML vs rules vs never-alert, counts beside shares, test positives
  stated); Charts (5, embedded); Methods in brief (split, leakage
  rules, models, alert budget, calibration); How to run (venv,
  pipeline, `--offline`, app, tests); Limitations (§10); License.
  `data/README.md`: provenance, download URL, SHA-256, CC BY 4.0
  attribution + modifications, column roles/leakage exclusions,
  discrepancy disclosures, regeneration. `outputs/insights_summary.md`:
  Q1–Q6 answers with counts and denominators. `docs/methods_and_caveats.md`:
  full §4 formulas, generating rules, split/selection/calibration/
  threshold rationale, cost-assumption labelling, DQ findings.

## 6. Charts (exactly 5) and dashboard

Charts (matplotlib, processed data only; every chart subtitled
"synthetic AI4I 2020 records — contemporaneous classification, not
real-machine prediction"; denominators and counts annotated on-chart;
share axes start at 0; legible at README width; no red "danger"
scale):

1. `01_failure_modes_and_prevalence.png` — Q1. Panel A: failure-mode
   positive counts (TWF/HDF/PWF/OSF/RNF) with the documented counts
   marked where they disagree (TWF 51, RNF 5), `Machine failure` = 339
   reference line, overlap note (modes sum to 373). Panel B: failure
   rate by `Type` (L/M/H) with n and failure counts annotated,
   prevalence 3.39% reference line.
2. `02_pr_roc_curves.png` — Q2/Q3. Panel A (headline): precision–recall
   curves on test for the three ML models, prevalence baseline
   (0.034) drawn and labelled, rule baselines as single operating
   points, PR-AUC values in legend. Panel B (secondary, labelled
   "flatters at low prevalence"): ROC curves for the three ML models
   with ROC-AUC in legend.
3. `03_alert_budget.png` — Q4. Precision@budget and recall@budget
   (two panels or twin series, clearly separated) vs alert budget
   1%/2%/5%/10% of test for the three ML models, alert counts
   (20/40/100/200) annotated, prevalence reference line on the
   precision panel, rule-baseline operating points marked.
4. `04_per_mode_recall.png` — Q5. Grouped bars: per-mode recall on
   test for primary model vs `rules_strict` (and `rules_plus_twf` if
   legible, else primary vs strict only), denominator counts
   annotated above bars, TWF/RNF annotated "partly/fully random —
   recall ceiling", mode order TWF/HDF/PWF/OSF/RNF.
5. `05_calibration_and_scores.png` — Q6. Panel A: reliability diagram
   on test, calibrated vs uncalibrated primary scores, diagonal
   reference, bin counts annotated (fixed-width bins §4). Panel B:
   distribution of primary calibrated scores on test by actual
   outcome (histogram, log or broken count axis if needed, chosen
   threshold marked), labelled post-hoc outcome split.

Dashboard (`src/app.py`, Plotly + Streamlit, processed only, renders
with no network): (1) banner before any number — headline caveat
verbatim (§10), dataset/licence line, prevalence, split sizes, fetch
date; (2) KPI cards: records 10,000, failures 339 (3.39%), test
positives (≈68, exact from CSV), primary model name, primary test
PR-AUC with 0.034 baseline, rule-baseline precision/recall beside
primary precision/recall at the chosen threshold (counts shown);
(3) **Alert budget**: precision@budget/recall@budget lines + table
(1/2/5/10%, all ML models, rule operating points quoted), cost-ratio
assumption labelled; (4) **Model comparison**: `model_metrics` table
(validation + test), PR/ROC curves (Plotly versions of chart 02 data),
engineered-vs-raw callout (Q3), permutation-importance table labelled
rule recovery; (5) **Per-mode recall**: chart-04 data as bars + table
with denominators and ceiling notes; (6) **Calibration**: reliability
bins calibrated vs uncalibrated, Brier scores, "ranking score vs
probability" wording; (7) **Priority list**: top-50 table (§4
columns), caveat line directly above it ("demonstration list over
simulated held-out records — not a work order"), post-hoc outcome
columns behind a toggle defaulting off; (8) Data quality &
discrepancies: `data_quality` table + `class_and_type_summary`;
(9) Methods & caveats expander (link to docs). Sidebar: model selector
for the alert-budget/PR views and the post-hoc toggle only; headline
KPIs always show the primary model and rule baseline, unfiltered.

## 7. Tests (pytest, coverage `--cov=src --cov-fail-under=70`)

Threshold 70 (ML day: `features`/`metrics`/`model` are pure and
heavily unit-tested; `app.py` is exercised by the smoke gate, not
pytest — expected, stated in test report). Unit tests use small
synthetic fixtures in `conftest.py` — never the live download;
committed data is used only by smoke/offline tests as specified.

- `test_features.py`: engineered quantities on known rows
  (`temp_diff_K`, `power_W` incl. the 2π/60 conversion, overstrain
  ratio per type incl. ratio = 1 boundary); rule flags at exact
  boundaries (temp diff 8.6 K not HDF, 8.599 is; speed 1,380 not HDF;
  power exactly 3,500/9,000 not PWF, just outside is; overstrain
  exactly at threshold not OSF, just above is, for each `Type`);
  TWF window at wear 200 inclusive; raw/engineered matrix column sets
  exactly as §4; **leakage guard raises** if `UDI`, `Product ID`,
  `Machine failure` or any mode column enters a feature matrix.
- `test_metrics.py`: confusion/precision/recall/F1 on known vectors
  incl. zero-alert and zero-positive edges; PR-AUC/ROC-AUC on known
  rankings (perfect = 1, prevalence baseline sanity); Wilson interval
  known values; alert-budget computation incl. `UDI` tie-break and
  budget counts; calibration bins incl. empty bins kept and score
  exactly 1.0 in the last bin; Brier known value; per-mode recall
  denominator rule (mode ∧ failure) on a fixture with mismatch rows;
  cost-threshold selection picks the hand-computed optimum at 10:1
  and differs correctly at 5:1/20:1 on a crafted sweep; bootstrap
  interval deterministic under seed 42 and brackets the point estimate
  on a fixture.
- `test_model.py`: split is stratified 60/20/20, disjoint, exhaustive,
  seed-reproducible, prevalence preserved within rounding; pipelines
  fit on train only (preprocessing statistics from train); primary
  selection rule incl. the 0.005 tie-break order; Platt calibration
  fitted on validation scores only and monotonic (ranking unchanged);
  frozen hyperparameters exactly as §4 (assert via `get_params`);
  no resampling anywhere (train size unchanged into fit); priority
  list = top 50 test records by calibrated score with tie-break, no
  train/validation `UDI` present.
- `test_pipeline.py`: §2 assertion helpers raise on wrong shape,
  wrong header, missing values, duplicate/out-of-range `UDI`,
  `Product ID`/`Type` letter mismatch, non-binary labels, wrong
  failure/mode/`Type` counts, and rule-column mismatch; discrepancy
  counters (label-vs-OR per mode, overlaps) on a crafted fixture;
  fetch URL and `data_source.json` field set exactly as §3 (mocked
  download, no network).
- `test_offline.py`: `--offline` on a tmp copy of committed raw
  rebuilds processed byte-identically and leaves `data_source.json`
  and the raw CSV untouched; no network calls (fetch functions
  monkeypatched to raise).
- `test_make_charts.py`: 5 chart files produced from fixture
  processed data, non-empty, PNG signature.
- `test_smoke.py`: processed CSV schemas/columns and row counts
  (split 3, model_metrics 12, alert_budget 12, per_mode 15,
  priority 50, test_predictions 2,000, validation_predictions 2,000)
  against committed data; `priority_list` ranks 1–50, scores
  non-increasing, all `UDI`s in the test split; no leakage column in
  any feature list recorded in processed outputs; `app.py` imports
  without side effects; data files <1 MB, `data/` <5 MB; `.gitignore`
  contains no `data/` pattern; raw CSV SHA-256 matches
  `data_source.json`.

**Hand-validation (tester, §8):** from committed
`test_predictions.csv`, independently recompute the primary model's
precision@5% and recall@5% (top 100 by calibrated score, `UDI`
tie-break: TP/100 and TP/test positives) — must match
`alert_budget.csv` counts exactly — **and** recompute primary test
PR-AUC from the rounded committed scores, matching `model_metrics.csv`
to <1e-4 (rounding tolerance stated); exact numbers in
`test_report.md`. Also spot-check one `priority_list` row's
`power_W`/`overstrain_ratio` by hand from its raw sensor values.

## 8. Success checklist (§8 quality gates)

Roadmap deliverable: **failure risk model and maintenance priority
list**, with alert precision evaluated — framed throughout as
contemporaneous classification on synthetic, rule-generated records.

- [ ] Headline caveat (synthetic, no timestamp/not forecasting,
      rule recovery, no production claim) before any metric in
      README, dashboard, insights, methods doc; chart subtitles per
      §6; accuracy never a headline (only beside never-alert
      96.61%); ROC-AUC always labelled secondary/flattering
- [ ] Live fetch: single UCI zip download, all §2 hard assertions
      pass (10,000×14, exact header, no missing, `UDI` 1–10,000,
      `Product ID` letter = `Type`, `Type` 6,000/2,997/1,003,
      failures 339, modes 46/115/95/98/19, binary labels, HDF/PWF/OSF
      rule flags exactly equal published columns); actual CSV bytes
      + SHA-256 reported, raw committed byte-for-byte ≈522 KB,
      each data file <1 MB, `data/` <5 MB; CC BY 4.0 attribution
      (Matzka/UCI/DOI/access date/modifications) in README +
      `data/README.md`; `data_source.json` complete (§3 fields)
- [ ] Discrepancies disclosed, data not repaired: TWF 46 vs documented
      51, RNF 19 vs documented 5, `Machine failure` ≠ OR of modes
      (exact mismatch/overlap counts in `data_quality.csv`),
      `Type` mix vs documented 50/30/20, `UDI` vs `UID`
- [ ] Leakage rules enforced and tested: features only `Type` + 5
      process variables (+ 3 disclosed engineered quantities in
      engineered variants); `UDI`/`Product ID`/all mode columns never
      features (guard test); preprocessing train-fitted only; no
      resampling; thresholds/calibration/selection on validation
      only, test touched once; rule thresholds from documentation,
      never tuned
- [ ] Models exactly as §4 (never-alert, both rule baselines,
      logreg raw, logreg engineered, random forest engineered;
      frozen hyperparameters, seed 42, `n_jobs=1`); stratified
      60/20/20 split + train-only 5-fold CV PR-AUC reported;
      primary selection by the pre-declared validation rule
- [ ] Metrics per §4 exactly: PR-AUC headline with 0.034 random
      baseline stated, precision/recall/F1 with TP/FP/FN counts and
      test positive count, Wilson intervals, primary PR-AUC bootstrap
      interval, alert-budget table top 1/2/5/10% (precision@budget,
      recall@budget, lift), cost-chosen threshold (10:1 labelled
      assumption, 5:1/20:1 sensitivity in sweep), calibration bins +
      Brier calibrated vs uncalibrated, per-mode recall with
      denominators and TWF/RNF ceiling wording; ML-vs-rules result
      reported plainly either way; near-perfect score treated as
      leakage defect, not headline
- [ ] Priority list exactly as §4: top 50 held-out test records by
      calibrated risk score, `UDI` tie-break, `Product ID` present
      for traceability only, rule flags from inputs, post-hoc columns
      suffixed and toggle-hidden in dashboard, labelled demonstration
      list over simulated records
- [ ] Exactly 5 charts (§6), legible at README size, denominators/
      counts and synthetic/not-forecasting wording on-chart, share
      axes from 0
- [ ] Notebook executed, 0 errors, root from notebook location
- [ ] `pytest` passes, `--cov=src --cov-fail-under=70`, single final
      coverage figure quoted everywhere
- [ ] `black --check` + `ruff check` clean; `mypy src tests` clean
      from inside the day folder; orchestrator validate **11/11**
- [ ] Streamlit smoke (tester, coder's venv): fresh port 8502+
      (never 8501), HTTP 200 on `/` and `/_stcore/health`, clean log,
      real `screenshots/dashboard.png` <1 MB showing banner + KPIs,
      server killed, port verified free; port/statuses/screenshot
      size in `test_report.md`
- [ ] Hand-validation (§7) exact for precision@5%/recall@5% counts,
      PR-AUC diff <1e-4, one priority-row engineered values checked;
      exact numbers in `test_report.md`
- [ ] `--offline` rebuild byte-identical, no network,
      `data_source.json` and raw CSV untouched
- [ ] Staging respected: coder hands off with working `.venv` (pinned
      deps + dev tools verified) and draft README / `data/README.md` /
      insights; tester verifies without editing code; optimizer fixes
      only clear gaps and re-runs pytest + mypy; checkpoints per role
      (`checkpoint-stage1…5`); publisher only touches GitHub —
      frozen-tree check before push (every README-referenced chart/
      screenshot/CSV exists), live page renders, root README Day 49
      Done / 50–60 Planned, CHANGELOG section above Day 48

## 9. Differences from research brief / researcher defects flagged

Brief passed overall (source, licence, leakage structure, evaluation
design and caveats all sound; no send-back). Gaps resolved here (plan
wins); coder does not re-decide them:

1. **Split frozen concretely.** Brief allowed 80/20 or CV variants:
   stratified 60/20/20 (train/validation/test, seed 42) so threshold
   selection, calibration and primary selection have a validation set
   that is not the test set, plus train-only stratified 5-fold CV
   PR-AUC as a stability report. Validation reuse for
   selection/calibration/threshold is disclosed.
2. **Model set and hyperparameters frozen.** Logistic regression raw +
   engineered (identical config, isolating the engineered effect) and
   random forest engineered; class weights only, **resampling banned**
   outright (brief: prefer weights, SMOTE inside-fold if used — here:
   not used, so no inside-fold resampling complexity or inflation
   risk). No hyperparameter tuning anywhere.
3. **Two rule baselines, binary operating points.** `rules_strict`
   (HDF∨PWF∨OSF) is the headline comparator; `rules_plus_twf`
   (∨ wear ≥ 200) is reported beside it so the TWF window's
   precision cost is visible. Rules are not ranked into the
   alert-budget table (binary alerts have no ranking); they appear as
   operating points on charts 02–03.
4. **Counts are hard assertions, not expected values.** Unlike Day 48's
   updating API, AI4I is a static published file: 339 failures, mode
   counts, `Type` counts and exact HDF/PWF/OSF rule-column equality
   are asserted; a mismatch stops the build for orchestrator decision
   rather than publishing secondary figures. Approximate discrepancy
   counts (≈9 / ≈18) are computed exactly and disclosed.
5. **Calibration made operational.** Platt scaling of the primary
   model on validation; only the calibrated score may be called a
   probability/risk; fixed-width reliability bins + Brier on test,
   calibrated vs uncalibrated. Monotonicity (ranking/PR-AUC unchanged)
   stated with the priority list.
6. **Operating point frozen.** Validation threshold minimising the
   labelled illustrative 10:1 cost, full sweep committed with 5:1/20:1
   sensitivity; alert budgets fixed at top 1/2/5/10% of test
   (20/40/100/200 alerts) with `UDI` tie-break.
7. **Priority list defined exactly.** Top 50 **held-out test** records
   by calibrated score (brief allowed held-out or all-records scoring;
   held-out only is chosen so every listed record's outcome is an
   honest evaluation), `Product ID`/`UDI` included for traceability
   only and never as features, post-hoc outcome columns suffixed and
   dashboard-hidden by default.
8. **Per-mode denominator frozen.** Mode ∧ `Machine failure = 1` rows
   in test, with mode-total and mismatch counts in the same table, so
   RNF rows labelled non-failure cannot inflate "caught" counts.
9. **Uncertainty quantified.** Wilson 95% intervals for
   precision/recall and a seeded bootstrap PR-AUC interval for the
   primary model (brief: "ideally" — here: required), because ≈68
   test positives make bare decimals misleading.

## 10. Risks and caveat wording (use verbatim where quoted)

- **Synthetic (headline):** "This project uses the AI4I 2020 dataset:
  synthetic, simulated milling-process records, not measurements from
  real machines. No result here describes any real machine, factory,
  or failure rate, and nothing here is a deployable maintenance
  system."
- **Not forecasting:** "The data have no timestamp and no machine
  identity. This is contemporaneous classification — does this
  operating state coincide with a failure label? — not forecasting,
  remaining-useful-life estimation, or early warning with lead time."
- **Rule recovery:** "Three of the five failure modes (heat
  dissipation, power, overstrain) are deterministic published rules
  on the input features. High model scores largely mean the model
  recovered the simulator's rules. The documented-rule baseline is
  reported beside every ML result, and a raw-features-only model shows
  what the engineered rule quantities add."
- **Leakage:** "The failure-mode columns (TWF/HDF/PWF/OSF/RNF), UDI and
  Product ID are never model features. Mode columns are used only for
  post-hoc per-mode recall analysis."
- **Prevalence/accuracy:** "Failures are 339 of 10,000 records
  (3.39%). A model that never alerts is 96.61% accurate and catches
  nothing, so accuracy is never the headline; precision, recall and
  PR-AUC (random baseline 0.034) are reported with TP/FP/FN counts."
- **Ceiling:** "Random failures (RNF) and part of tool-wear failure
  (TWF) are unpredictable by construction. Some failures cannot be
  caught from these inputs, and a near-perfect score would indicate
  leakage, not skill."
- **Label quality:** "The published documentation and the CSV disagree
  in places (tool-wear and random-failure counts, Type mix, and
  Machine failure is not exactly the OR of the mode columns). The
  discrepancies are verified and disclosed; the data are not repaired,
  and the target is Machine failure as published."
- **Probabilities/costs:** "Scores are called probabilities only after
  Platt calibration on validation data and a calibration check on
  held-out data; otherwise they are rankings. The 10:1
  missed-failure-to-false-inspection cost ratio is a labelled
  illustrative assumption, not measured cost data."
- **Priority list:** "The maintenance priority list ranks anonymous
  simulated held-out records by calibrated risk score. It is a
  demonstration artefact, not a maintenance work order list."
- Risks: UCI download unavailable at fetch (fallback order §2; SECOM
  switch needs sign-off, never silent); upstream file changed
  (§2 assertions stop the build — a provenance feature, reported not
  worked around); small test-positive count making precision/recall
  noisy (counts + Wilson/bootstrap intervals structural, §4);
  engineered-feature scores misread as real predictive skill
  (rule-recovery wording structural in banner, charts 02–03 and
  insights Q3); priority list misread as actionable work orders
  (demonstration labelling structural, post-hoc columns hidden by
  default). No credential or PII blockers; licence is CC BY 4.0 with
  attribution (§2).

## 11. Next role (coder) first step

Create `.venv` (hardlink Day 48 or fresh + pins, verify versions),
then `src/features.py` (engineered quantities, rule flags, leakage
guard) and `src/data_pipeline.py` per §§2–3, run the live UCI fetch
with all §2 assertions, and report actual CSV bytes/SHA-256, assertion
results, exact discrepancy counts and rule-column match results in
the stage-3 checkpoint before modelling, charts or app work. Do not
re-search endpoints or generating rules.
