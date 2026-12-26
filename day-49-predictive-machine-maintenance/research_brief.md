# Research Brief — Day 49: Predictive Machine Maintenance

Role 1 (Researcher), verified 2026-12-26 (one lean verification pass:
UCI dataset page opened, download endpoint HEAD-checked HTTP 200,
no data downloaded — fetching is the coder's job). Later roles: copy
these endpoints/params, do not re-search.

Roadmap scope: "Use labeled equipment records to predict failure risk
and evaluate alert precision. Deliverable: Failure risk model and
maintenance priority list."

**Headline caveat (must appear on the dashboard and in the README, not
buried):** this dataset is **synthetic** — simulated milling-process
records, not measurements from real machines — and three of its five
failure modes are **deterministic rules on the same input features**
(§3). A model that scores well here has largely **recovered the
simulator's published rules**, not learned to predict real equipment
failure. Every performance number must be framed that way. The honest
deliverable is an alert-precision / alert-budget evaluation methodology
at low prevalence, with a rule baseline the ML model must beat or match
transparently — not a deployable maintenance system, and no claim
about any real machine, factory, or failure rate.

## 1. Recommended source (verified)

**AI4I 2020 Predictive Maintenance Dataset**, UCI Machine Learning
Repository, dataset 601, author S. Matzka (2020).

| Item | Verified value |
|---|---|
| Dataset page | https://archive.ics.uci.edu/dataset/601/ai4i+2020+predictive+maintenance+dataset (also resolves as `.../dataset/601/ai4i`) |
| DOI | 10.24432/C5HS5C — https://doi.org/10.24432/C5HS5C |
| Licence | **CC BY 4.0** (Creative Commons Attribution 4.0 International), stated on the UCI page |
| Citation | Matzka, S. (2020). *AI4I 2020 Predictive Maintenance Dataset* [Dataset]. UCI Machine Learning Repository. https://doi.org/10.24432/C5HS5C |
| Introductory paper | Matzka, S. (2020). Explainable Artificial Intelligence for Predictive Maintenance Applications. *Proc. 3rd Int. Conf. on Artificial Intelligence for Industries (AI4I)*, 69–74. https://doi.org/10.1109/AI4I49448.2020.00023 |
| Direct download | https://archive.ics.uci.edu/static/public/601/ai4i+2020+predictive+maintenance+dataset.zip — **HEAD-checked 2026-12-26: HTTP 200**, no key/account |
| Size | Zip ≈ 509.9 KB (UCI page "Download (509.9 KB)"); contains one CSV, `ai4i2020.csv`, ≈ 522 KB (secondary source; coder confirms exact bytes + SHA-256 at fetch) |
| Shape | 10,000 rows × 14 columns, no missing values (UCI feature table: Missing Values = No for all 14) |
| Nature | **Synthetic** — UCI, verbatim sense: "a synthetic dataset that reflects real predictive maintenance data encountered in industry", provided because real predictive-maintenance data are "generally difficult to obtain and in particular difficult to publish" |

Attribution action: CC BY 4.0 permits committing the CSV; credit
Matzka/UCI + DOI + licence + access date + any modifications in
`data/README.md` and the project README. At ≈522 KB the CSV is under
the portfolio's 1 MB/file and 5 MB/day commit limits, so **commit the
raw CSV as the provenance record** (AGENTS.md data-commit rule); do
not git-ignore `data/`. Record URL, fetch timestamp, byte size and
SHA-256 in `data_source.json`.

Fetch recipe for the coder (no new dependency; stdlib `urllib` +
`zipfile`, or `requests` only if already pinned):

```python
URL = "https://archive.ics.uci.edu/static/public/601/ai4i+2020+predictive+maintenance+dataset.zip"
# download zip -> extract ai4i2020.csv -> assert 10_000 rows, 14 cols,
# exact header below; record sha256/size/timestamp in data_source.json.
# Offline mode (--offline/--use-cache) reads the committed CSV.
```

Exact CSV header (secondary-verified, coder asserts):
`UDI,Product ID,Type,Air temperature [K],Process temperature [K],Rotational speed [rpm],Torque [Nm],Tool wear [min],Machine failure,TWF,HDF,PWF,OSF,RNF`
Note the first column is `UDI` in the CSV although the UCI feature
table calls it `UID` — handle the real header, note the discrepancy.

## 2. Columns and label definition

| Column | Role | Definition (UCI documentation) |
|---|---|---|
| `UDI` | ID — **never a feature** | Unique identifier 1–10,000 |
| `Product ID` | ID — **never a feature** (its letter duplicates `Type`) | Letter L/M/H + variant-specific serial number |
| `Type` | Feature (categorical) | Product quality variant: L = low, M = medium, H = high. UCI text says 50%/30%/20% of products — see discrepancy note in §4 |
| `Air temperature [K]` | Feature | Random walk, normalised to σ = 2 K around 300 K |
| `Process temperature [K]` | Feature | Random walk σ = 1 K, added to air temperature + 10 K |
| `Rotational speed [rpm]` | Feature | Calculated from a power of 2,860 W, overlaid with normally distributed noise |
| `Torque [Nm]` | Feature | Normally distributed around 40 Nm, σ = 10 Nm, no negative values |
| `Tool wear [min]` | Feature | Quality variants H/M/L add 5/3/2 minutes of tool wear per process step |
| `Machine failure` | **Target (binary)** | 1 if the machine failed in this datapoint for any of the five failure modes |
| `TWF`, `HDF`, `PWF`, `OSF`, `RNF` | **Failure-mode labels — never features** (§3) | Which mode(s) caused the failure; known only after failure |

Usable model inputs are therefore exactly six: `Type` + the five
process variables. There is no timestamp, no machine ID, and no
sequence structure a model may legitimately exploit: rows are
simulated process datapoints, so this is **contemporaneous
classification** ("does this operating state coincide with a failure
label?"), **not** forecasting, remaining-useful-life, or
early-warning lead time. The README/dashboard must say so; "predict
failure risk" in the roadmap means scoring current operating states
for a maintenance priority list, nothing more.

## 3. CRITICAL: leakage structure and the known generating rules

UCI documentation publishes the exact generating rules for the five
independent failure modes. Verified verbatim from the UCI page
2026-12-26:

| Mode | Rule (UCI documentation) | Deterministic on inputs? |
|---|---|---|
| **TWF** tool wear failure | Tool is replaced or fails at a randomly selected tool-wear time between 200–240 min; at that point it is replaced or fails, randomly assigned | Partly: elevated risk only in the 200–240 min wear window, but the exact threshold and replace-vs-fail outcome are random — not perfectly recoverable |
| **HDF** heat dissipation failure | Process − air temperature difference **< 8.6 K** AND rotational speed **< 1,380 rpm** | **Yes — exact rule** on two input features |
| **PWF** power failure | Power = torque × rotational speed (rad/s) **< 3,500 W or > 9,000 W** | **Yes — exact rule** on two input features |
| **OSF** overstrain failure | Tool wear × torque **> 11,000 min·Nm for L, > 12,000 for M, > 13,000 for H** (note order: L lowest, H highest — some secondary sources reverse this; UCI is authoritative) | **Yes — exact rule** on two inputs + `Type` |
| **RNF** random failure | Each process has a **0.1%** chance to fail regardless of process parameters | No — unpredictable by construction; sets an irreducible error floor |

Consequences the design must handle explicitly:

1. **Mode columns are leakage.** `TWF/HDF/PWF/OSF/RNF` are the answer
   split five ways, known only after failure. They must be excluded
   from features in every model, and used only for post-hoc per-mode
   error analysis. Same for `UDI`/`Product ID` (identifiers; the
   `Product ID` letter also duplicates `Type`).
2. **Feature engineering that reconstructs the rules is legitimate
   physics but must be disclosed as rule recovery.** Derived features
   `temp_diff_K = process − air`, `power_W = torque × speed × 2π/60`,
   `overstrain = tool_wear × torque` (and its ratio to the per-type
   threshold) are exactly the quantities the simulator thresholded.
   Including them is defensible (they are real physical quantities a
   maintenance engineer would compute), but the write-up must state
   that high scores partly reflect recovering published thresholds,
   and must report a **raw-features-only model** alongside so the
   reader can see how much the engineered rule quantities add.
3. **A transparent rule baseline is mandatory.** Implement the three
   deterministic rules (HDF/PWF/OSF) plus a TWF wear-window flag
   (e.g. tool wear ≥ 200 min) as a non-ML baseline and evaluate it on
   the same test split with the same metrics. If the ML model does
   not beat the published rules, say so plainly — that is the honest
   and interesting finding, and it is exactly what "evaluate alert
   precision" should surface. Do not tune the rule thresholds on test
   data; they come from the documentation, fixed a priori.
4. **Perfect scores are impossible and suspicious.** RNF (0.1% random)
   and the random part of TWF cannot be predicted from inputs; a
   claimed ~100% recall/precision indicates leakage (mode columns or
   IDs in features, or resampling before the split), not skill. Treat
   any such result as a defect to investigate, not a headline.
5. **Per-mode evaluation** (post-hoc, using mode columns only as
   analysis labels): recall of alerts within each mode's positive
   rows. Expect HDF/PWF/OSF near-perfectly recoverable, TWF partial,
   RNF ~prevalence. This breakdown is more informative than any
   single aggregate number and belongs in the insights summary.

## 4. Prevalence, imbalance, and documentation-vs-data discrepancies

Failure prevalence ≈ **3.39%** (339 of 10,000 rows with
`Machine failure = 1`; imbalance ratio ≈ 28.5:1). This figure and the
mode counts below are corroborated by multiple secondary analyses of
the actual CSV; **the coder must assert them against the fetched file
and publish the fetched values, not these**.

| Label | Positives in CSV (secondary-verified) | UCI documentation text says |
|---|---|---|
| `Machine failure` | 339 (3.39%) | (not stated as a total) |
| `TWF` | 46 | 120 wear-window events: 69 replaced, **51** failed |
| `HDF` | 115 | 115 ✓ |
| `PWF` | 95 | 95 ✓ |
| `OSF` | 98 | 98 ✓ |
| `RNF` | 19 | "only **5** datapoints" |

Known inconsistencies to verify and disclose in `data/README.md`
(coder confirms each against the fetched CSV; do not silently "fix"
the data):

- Documentation counts for TWF (51) and RNF (5) do **not** match the
  CSV columns (46 and 19). HDF/PWF/OSF match exactly.
- `Machine failure` is **not** exactly the OR of the five mode
  columns: secondary checks find ~9 failures with no mode recorded
  and ~18 rows with an `RNF` flag but `Machine failure = 0`
  (mode columns can also overlap on one row, so mode counts sum to
  more than 339). The target for modelling is `Machine failure` as
  published; the mismatch is reported as a data-quality finding, not
  repaired.
- `Type` mix in the CSV is reported secondarily as roughly
  L 6,000 / M 2,997 / H 1,003 (≈60/30/10), not the documented
  50/30/20. Coder asserts actual counts and failure rate by type.
- First column header is `UDI`, feature table says `UID` (§1).

Why accuracy is banned as a headline metric: a model that never
alerts scores 96.61% accuracy and catches zero failures. Accuracy may
appear only next to that trivial-baseline number, if at all.

## 5. Evaluation design (alert precision at low prevalence)

The roadmap deliverable is alert quality, so evaluation is
precision/recall-centric, threshold-explicit, and budget-aware:

- **Split**: stratified train/test (e.g. 80/20 → test ≈ 2,000 rows,
  ≈ 68 failures) with fixed seed, or stratified cross-validation for
  model selection with a held-out test set touched once. All
  preprocessing (scaling, encoding, any resampling) fitted **inside**
  the training fold only. Report test-set failure count beside every
  metric — with ~68 positives, precision/recall have wide uncertainty;
  include counts (TP/FP/FN) and ideally Wilson or bootstrap intervals
  rather than bare decimals.
- **Primary metrics**: precision, recall, F1 at stated thresholds;
  **PR-AUC (average precision)** as the threshold-free headline
  (random baseline = prevalence ≈ 0.034, state it); ROC-AUC only as
  a secondary number (it flatters at low prevalence — say why).
  Confusion matrix in raw counts.
- **Alert-budget / threshold analysis** (the operational core):
  precision and recall as a function of alert rate — e.g. top
  1%/2%/5%/10% highest-risk rows alerted, and/or fixed alert counts
  per 1,000 records — presented as a table/curve a maintenance team
  could budget against ("if we can inspect N alerts, we catch X% of
  failures at Y% precision"). Threshold chosen on validation data,
  never tuned on test. State the cost asymmetry assumption behind
  any chosen operating point (missed failure vs false inspection)
  as an explicit, labelled assumption — no real cost data exists
  here, so any cost figures are illustrative scenarios, not findings.
- **Calibration**: if probabilities are shown as "risk", check
  calibration (reliability curve / Brier score) on held-out data.
  Class-weighting or resampling distorts raw probabilities — if used,
  recalibrate (e.g. Platt/isotonic on validation) or present scores
  as rankings, not probabilities. A priority list needs good ranking;
  calling an uncalibrated score a "failure probability" is a defect.
- **Imbalance handling**: prefer class weights / threshold moving
  over synthetic oversampling. If SMOTE-style resampling is used at
  all, it must be inside-fold only, disclosed, and compared against
  the no-resampling model — with deterministic-rule structure,
  oversampling mainly duplicates rule-boundary points and can inflate
  apparent performance. Never resample the test set; test prevalence
  stays 3.39%.
- **Models**: keep small and interpretable — logistic regression
  (raw and engineered-feature variants) and a tree ensemble
  (random forest or gradient boosting) suffice; the comparison that
  matters is ML vs the §3 rule baseline vs trivial baselines
  (never-alert; alert-at-prevalence random), not a leaderboard.
  Feature-importance/SHAP-style output, if shown, must be checked
  against the known rules (temp diff, power, overstrain should
  dominate) and labelled as rule recovery, per §3.
- **Maintenance priority list** (deliverable): ranked highest-risk
  records from the held-out set (or a clearly-labelled scoring of all
  records by a model trained without them — no scoring training rows
  and presenting it as validation), with risk score, the contributing
  operating values, and which documented rule(s) the record is near/
  past. Because rows are anonymous simulated datapoints (no machine
  identity or time), label it a **demonstration priority list over
  simulated records**, not a work order list.

## 6. Alternatives checked (brief) and recommendation

| Option | What it is | Licence / access | Why not primary |
|---|---|---|---|
| **NASA C-MAPSS turbofan** (FD001–FD004) | Simulated run-to-failure engine trajectories; remaining-useful-life regression, 26 columns, 4 sub-datasets | NASA Open Data Portal lists licence "not specified"; catalog.data.gov entry notes C-MAPSS software currently unavailable for download; zip ≈ 12 MB via legacy link (secondary) | Also simulated (no realism gain), licence unclear for committing data, >5 MB, and RUL trajectory modelling is a different, heavier task than the roadmap's alert-precision classification. Good future day, wrong day 49. |
| **UCI SECOM** (dataset 179) | Real semiconductor manufacturing: 1,567 examples × 591 sensor features, pass/fail yield, 104 fails (≈6.6%) | CC BY 4.0, DOI 10.24432/C54305, download 1.9 MB (UCI page) | Genuinely real labelled data — but 591 anonymised features with many missing values and only 104 positives makes it a feature-selection/missing-data exercise; no interpretable failure modes, weak maintenance-priority narrative, alert-precision estimates very noisy. Credible fallback (§7), not primary. |

**Recommendation: AI4I 2020.** Clearest licence (CC BY 4.0, commit
the 522 KB CSV with attribution), one-step no-key download
(HEAD-verified), right size, named failure modes enabling per-mode
alert analysis, and prevalence (3.39%) that makes precision/recall/
PR-AUC and alert-budget analysis genuinely instructive. Its synthetic,
rule-generated nature is the central caveat — handled head-on via
§3's rule baseline and disclosure, it becomes the project's honesty
feature rather than a hidden flaw. SECOM is the only real-data option
and is kept as fallback; C-MAPSS is rejected for licence ambiguity,
size, and task mismatch.

## 7. Fallback if download fails

In order: (a) retry the UCI static zip URL; also try the dataset page
download and the `ucimlrepo` package (`fetch_ucirepo(id=601)`) —
same source, same licence; (b) if UCI is unreachable, report the
blocker with evidence rather than substituting silently — a switch
to SECOM (UCI 179, CC BY 4.0) changes the story (real data, no
failure modes) and needs planner/orchestrator sign-off recorded in
the plan; (c) labelled synthetic data only as last resort per
portfolio rule (`data/raw/*_synthetic.*`, git-ignored,
`synthetic: true`, seed 42 in `data_source.json`) — note the irony
and disclose doubly: synthetic data standing in for a synthetic
dataset must never be presented as the AI4I benchmark. Kaggle mirrors
of AI4I exist but require an account and add licence ambiguity —
do not use them while the UCI original is reachable.

## 8. Caveats checklist (required in README + dashboard + insights)

1. Synthetic simulated data; no real machines, factories, or failure
   rates are described. Results do not transfer to real equipment.
2. Three of five failure modes are deterministic published rules on
   the input features; high scores = rule recovery. Rule baseline
   reported beside every ML result.
3. Mode columns (`TWF`…`RNF`), `UDI`, `Product ID` excluded from
   features (leakage); modes used only for post-hoc per-mode recall.
4. Contemporaneous classification, not forecasting/RUL/lead time;
   no timestamp or machine identity exists in the data.
5. Prevalence 3.39%: accuracy banned as headline (never-alert =
   96.61%); precision/recall/PR-AUC with TP/FP/FN counts and test
   positive count stated.
6. RNF + random part of TWF are unpredictable by construction —
   irreducible misses; near-perfect scores indicate leakage.
7. Documentation-vs-CSV discrepancies (TWF/RNF counts, label ≠ OR of
   modes, `Type` mix, `UDI`/`UID`) verified at fetch and disclosed,
   data not silently repaired.
8. Probabilities shown only if calibration-checked; otherwise scores
   are rankings. Any cost figures are labelled illustrative
   assumptions, not measured costs.
9. Priority list is over anonymous simulated records — demonstration
   artefact, not a maintenance work order.

## 9. Next role (planner) first step

Freeze in `plan.md`: the six-feature input set and leakage exclusions
(§2–3), engineered-feature disclosure + raw-only comparison, the
documented-rule baseline, split/seed and inside-fold preprocessing,
metric set (precision/recall/F1, PR-AUC with 0.034 random baseline,
alert-budget table, calibration check), per-mode recall analysis,
priority-list definition, exact file tree, charts/dashboard layout
with §8 caveat placement, and the §8 success checklist (incl. coder
assertions: 10,000×14, header, 339 failures, mode counts, `Type`
mix, label-vs-OR mismatch counts, CSV size/SHA-256, CC BY 4.0
attribution). Do not re-search endpoints or rules.
