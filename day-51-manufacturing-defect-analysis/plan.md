# Day 51 — Build plan (Stage 2: Planner)

Source of truth: `research_brief.md`. No extra web searches. If brief and
plan disagree, plan wins and the difference is noted. Differences from the
brief, decided here: (1) model selection uses 5-fold CV **inside train
only** (brief said CV for comparison, split unspecified); validation is
not used for selection or any threshold; (2) no refit on train+validation
before test — the train-fitted winner is tested once, so every number
traces to one fitted model; (3) the brief's optional abstention analysis
is kept, descriptive on validation only.

## 1. Problem, audience, questions

Roadmap: "Manufacturing Defect Analysis — summarize defect categories and
process variables linked with quality problems. Deliverable: quality
control Pareto chart and defect insights. Skills: time-series sensors,
classification, anomaly detection."

What this project can honestly deliver from the selected data: a Pareto
of recorded steel-plate fault categories, associations between fault type
and the few upstream process variables, an imbalanced multiclass
fault-type classifier for inspection triage, and a descriptive
anomaly-flagging review queue. It cannot deliver defect rates, defect
prediction before occurrence, or time-series/control-chart analysis
(see caveats, §2 and §9 — prominent in every output, not footnotes).

Audience: quality / process engineer or inspection lead deciding where
to focus root-cause effort and whether automated fault-type triage at
inspection is worth piloting.

Questions:
- Q1 (Pareto): Which fault categories dominate recorded faults, what is
  the cumulative concentration, and how much of the "top category" is
  just the heterogeneous `Other_Faults` catch-all?
- Q2 (process associations): How does the fault mix differ by steel type
  (A300/A400), plate thickness, and conveyor length — with effect sizes,
  not just p-values — and are steel type and thickness confounded?
- Q3 (inspection signature): How well do geometry/luminosity/index
  measurements identify fault type (macro-F1 first, per-class second),
  which classes get confused, and do the 13 derived index/log/sigmoid
  features or absolute X/Y position actually add anything (ablations)?
- Q4 (review queue): Which faults look atypical versus the training
  distribution, and do atypical/low-confidence cases overlap enough to
  justify a manual-review queue? (Descriptive only — no anomaly ground
  truth exists.)

## 2. Data

Steel Plates Faults, UCI 198, Buscema, Terzi & Tastle (2010), CC BY 4.0,
DOI 10.24432/C5J88N. Public zip, no key:
`https://archive.ics.uci.edu/static/public/198/steel+plates+faults.zip`
(98.5 KB; `Faults.NNA` headerless whitespace matrix, expected
1,941 × 34, plus `Faults27x7_var` column list). Coder records SHA-256 of
zip and both members in `data/data_source.json`; brief's secondary-source
hash for `Faults.NNA`
(`08994f5b0185a8e6cc22afe9910fd36834990fb1ca30852ed79012a832fbff55`) is a
cross-check — mismatch means investigate and report, never proceed
silently. All raw files <1 MB, day total ≪5 MB: commit raw as-is.

Schema: 27 features + 7 binary fault indicators, in file order.
Features: `X_Minimum`, `X_Maximum`, `Y_Minimum`, `Y_Maximum`,
`Pixels_Areas`, `X_Perimeter`, `Y_Perimeter`, `Sum_of_Luminosity`,
`Minimum_of_Luminosity`, `Maximum_of_Luminosity`, `Length_of_Conveyer`
[sic, keep raw spelling], `TypeOfSteel_A300`, `TypeOfSteel_A400`,
`Steel_Plate_Thickness`, then 13 derived indexes/transforms:
`Edges_Index`, `Empty_Index`, `Square_Index`, `Outside_X_Index`,
`Edges_X_Index`, `Edges_Y_Index`, `Outside_Global_Index`, `LogOfAreas`,
`Log_X_Index`, `Log_Y_Index`, `Orientation_Index`, `Luminosity_Index`,
`SigmoidOfAreas`.
Indicators (label only, **never features**): `Pastry`, `Z_Scratch`,
`K_Scatch` [sic], `Stains`, `Dirtiness`, `Bumps`, `Other_Faults`.

Label: single multiclass label = the one indicator equal to 1, derived
**only after asserting** every indicator value ∈ {0,1} and every row sum
= 1. Any violation stops the pipeline with a report; no silent argmax.
Raw indicators stay in the processed audit file; label column documented
as derived. Expected counts (secondary literature; file wins):
Other_Faults 673 (34.67%), Bumps 402, K_Scatch 391, Z_Scratch 190,
Pastry 158, Stains 72, Dirtiness 55 (2.83%); imbalance ≈12.2:1.

Honesty caveats (state in README, insights, methods, dashboard, notebook):
- **Faults only.** Every row is already a fault: no defect-free plates,
  no production denominator → Pareto shares are shares *among recorded
  faults*, never defect rates; no yield/quality-rate claim is possible.
- **No timestamps** (no plate/shift/machine IDs either): no time-series
  sensors, no control chart over time; roadmap time-series skill is not
  satisfiable from this source and row order must never be treated as
  time. No spec limits, severity, or cost fields.
- **`Other_Faults` is a catch-all and the largest class** (expected
  34.67%): "fix the top 3" is reframed — Bumps + K_Scatch are the
  largest *named* types; the first QC action for Other_Faults is to
  split/characterise it, not to "reduce" an undefined bucket.
- **Features measure the fault itself at inspection** (geometry,
  luminosity, derived indexes). Only steel type, thickness, and conveyor
  length are upstream process context. High classifier accuracy means
  "inspection signature identifies fault type" (triage), not "process
  variables predict quality problems". No causal language anywhere.
- One undocumented source, donated 2010-10-25 (~16-year-old snapshot);
  plant, line, dates, sampling frame undocumented. Derived-index
  formulas undocumented — do not invent them; report empirical
  redundancy instead. Not a production QC system.
- Fallback (only if zip unreachable or shape/label asserts fail): SECOM
  UCI 179 per brief, with reframed deliverable; never mix datasets.
  Synthetic only if both fail, labelled `synthetic: true`, seed 42.

## 3. File tree (exact, mirroring Day 50)

```
day-51-manufacturing-defect-analysis/
├── README.md requirements.txt pyproject.toml LICENSE
├── .gitignore .pre-commit-config.yaml
├── research_brief.md plan.md test_report.md publisher_handoff.md
├── checkpoint-stage1-researcher.md … checkpoint-stage5-optimizer.md
├── data/README.md data/data_source.json
│   ├── raw/Faults.NNA raw/Faults27x7_var
│   └── processed/*.csv (15 tables, §6)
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
- `README.md` — problem, headline findings (verified numbers only),
  Pareto chart, how to run, caveats up front, attribution + DOI.
- `LICENSE` — as Day 50; data licence CC BY 4.0 credited in README and
  `data/README.md` (code licence ≠ data licence, say so).
- `requirements.txt` / `src/requirements.txt` — identical pins (§7).
- `pyproject.toml` — Day 50 config verbatim in substance (ruff/black
  line-length 88, pytest testpaths, coverage source `src`, mypy strict:
  `disallow_untyped_defs`, run from inside the day folder).
- `.gitignore` — venv/caches/`__pycache__`/`.coverage`; must **not**
  exclude `data/` (small raw files are the provenance record).
- `.pre-commit-config.yaml` — copy of Day 50 / scaffold version.
- `research_brief.md`, `plan.md` — stages 1–2, unedited by later roles.
- `checkpoint-stage{1..5}-*.md` — one handoff per role (produced /
  verified numbers / gaps / next step), per AGENTS.md.
- `test_report.md` — tester only: commands, exit codes, coverage figure,
  smoke gate record, hand-validated metric, chart legibility.
- `publisher_handoff.md` — publisher only: frozen-tree check, push,
  live-link verification.
- `data/README.md` — source, DOI, licence, schema, label derivation,
  faults-only/no-denominator warning, file inventory, rebuild command.
- `data/data_source.json` — URL, DOI, licence, download date, SHA-256
  (zip + members), row/column counts, `synthetic: false`.
- `data/raw/Faults.NNA`, `data/raw/Faults27x7_var` — committed verbatim.
- `data/processed/*.csv` — exactly the 15 tables in §6, nothing else.
- `docs/methods_and_caveats.md` — full method: split, models, metrics,
  ablations, anomaly design, leakage audit, limitations, what would be
  needed for a real QC system (denominator, timestamps, spec limits).
- `notebooks/analysis.ipynb` — executed end-to-end, 0 errors; resolves
  project root from notebook location (`_find_root()`), never cwd alone;
  reads processed CSVs, reproduces headline numbers, caveats in prose.
- `outputs/insights_summary.md` — Q1–Q4 answered with numbers tied to
  CSVs; QC recommendations framed as hypotheses to verify on the line.
- `outputs/charts/01..05_*.png` — exactly the 5 charts in §6.
- `screenshots/dashboard.png` — real capture of the running Streamlit
  app (tester gate), never a mock/composite unless flagged as such.
- `src/__init__.py` — package marker (docstring only).
- `src/features.py` — column constants (27 features, 7 indicators, raw-14,
  derived-13, position-4, process-3), label construction with asserts,
  feature-set selectors for the three ablations, leakage guard helper.
- `src/metrics.py` — macro-F1, per-class P/R/F1, balanced accuracy,
  macro PR-AUC (one-vs-rest), confusion matrix, bootstrap CI,
  association effect sizes (Cramér's V, epsilon-squared, BH-FDR).
- `src/model.py` — split, baselines + candidates, CV selection,
  validation/test evaluation, permutation importance, anomaly flagging
  (IsolationForest + Mahalanobis sensitivity).
- `src/data_pipeline.py` — fetch/parse raw, asserts, write all 15
  processed CSVs; `--offline`/`--use-cache` rebuild from committed raw
  with no network, byte-identical output.
- `src/make_charts.py` — the 5 PNGs from processed CSVs only.
- `src/app.py` — Streamlit dashboard (§6); reads committed CSVs only,
  no live scoring of new plates claimed.
- `tests/conftest.py` — shared fixtures (tiny synthetic frame with known
  labels; never the real data for unit logic).
- `tests/test_features.py` — label asserts (row-sum, {0,1}), feature-set
  membership/sizes (27/14/23), **leakage guard**: none of the 7 indicator
  names and no label column in any feature set / model matrix.
- `tests/test_metrics.py` — hand-computed macro-F1, per-class P/R/F1,
  PR-AUC, Cramér's V on known inputs; bootstrap determinism (seed 42).
- `tests/test_model.py` — split stratification/sizes, dummy baseline
  behaviour, CV selection picks by macro-F1, anomaly flag rate ≈5% on
  train-thresholded scores, determinism (same seed → same predictions).
- `tests/test_pipeline.py` — parse fixture `Faults.NNA`-format text,
  schema/order, processed outputs written with expected columns.
- `tests/test_offline.py` — offline rebuild from committed raw produces
  byte-identical processed CSVs (hash compare).
- `tests/test_make_charts.py` — 5 chart files created, non-trivial size,
  Pareto cumulative ends at 100%.
- `tests/test_smoke.py` — app imports / data-loading functions run
  headless (full server smoke is the tester gate, §7).

## 4. Analysis design

### 4.1 Pareto of defect categories (Q1)
Counts descending, share among recorded faults (%), cumulative share;
top-2/top-3 concentration stated with the catch-all caveat attached every
time. Largest *named* types (expected Bumps, K_Scatch) reported
separately from Other_Faults. No 80/20 claim unless the numbers earn it;
no defect-rate language. `class_summary.csv` is the single source.

### 4.2 Process-variable and signature associations (Q2, Q3 context)
- Steel type × fault type: contingency table, chi-square, Cramér's V,
  standardised residuals (which cells drive any association); fault mix
  within A300 vs A400 as % with counts.
- Thickness, conveyor length by fault type: median/IQR per class,
  Kruskal–Wallis with epsilon-squared effect size.
- Confounding check first: thickness distribution by steel type
  (median/IQR + crosstab of thickness bands) before interpreting either.
- Geometry/luminosity/derived features by fault type: same
  Kruskal–Wallis + epsilon-squared, grouped (geometry/position,
  luminosity, process context, derived indexes) so "signature vs process"
  strength is visible; empirical redundancy among derived features
  reported (max |Spearman| pairs), formulas never invented.
- Benjamini–Hochberg FDR across the association tests; report effect
  size + n beside every p-value. Associations only — the words
  "cause/drives/leads to" are banned for process variables.

### 4.3 Classification — imbalanced multiclass triage (Q3)
- Split: stratified 60/20/20 train/validation/test, seed 42 (no
  timestamps/groups exist, so no time/group split is possible — disclose
  that random-split performance may overstate deployment performance).
  Two-stage stratified shuffle: 80/20 test holdout, then 75/25 of the
  remainder. Exact per-class counts per split in `split_summary.csv`;
  smallest classes give only ~11 Dirtiness / ~14 Stains test rows, so
  counts sit beside every per-class figure.
- Baselines first, always reported before ML: majority-class dummy
  (expected accuracy 34.67%, macro-F1 near 0.07 — compute, don't assume)
  and stratified dummy.
- Candidates (all-27 features, class-weight balancing, seed 42,
  `n_jobs=1`): multinomial logistic regression (StandardScaler,
  `class_weight="balanced"`, C=1.0, max_iter=1000; drop
  `TypeOfSteel_A400` inside the linear pipeline if A300+A400=1 verified),
  random forest (300 trees, `class_weight="balanced_subsample"`),
  histogram gradient boosting (max_iter=300, learning_rate=0.05,
  `class_weight="balanced"`). No SMOTE/resampling anywhere; balancing
  via class weights only.
- Selection: 5-fold stratified CV **on train only**, primary criterion
  CV macro-F1 (mean ± sd reported). Validation is then used once for a
  sanity check and the descriptive confidence/abstention curve
  (coverage vs accuracy as low-confidence cases route to manual review);
  **no threshold is tuned — multiclass argmax, threshold n/a**, and
  validation never selects the model. Test touched once, after locking.
- Test reporting (primary: **test macro-F1**): balanced accuracy,
  accuracy (context only, never headline), per-class precision/recall/F1
  with support, macro PR-AUC one-vs-rest (average precision per class,
  macro-averaged; per-class prevalence as its baseline), multiclass log
  loss, confusion matrix (counts + row-normalised), bootstrap 95% CI
  for test macro-F1 (1,000 resamples of test rows, seed 42, percentile).
  Same table for baselines and all candidates on validation; test table
  for winner + baselines (candidates' test scores only if pre-registered
  here: yes, report all — no selection on test, stated explicitly).
- Permutation importance on **validation** (10 repeats, seed 42,
  macro-F1 drop): individual features plus grouped permutation
  (process-3 / geometry-position / luminosity / derived-13), so the
  signature-vs-process story is quantified, not asserted.

### 4.4 Ablations (locked before test)
Same candidate set, CV-on-train macro-F1 + validation macro-F1 compared
across three feature sets; test macro-F1 reported descriptively for the
winning family across sets, never used to choose:
- A: all 27 features (primary).
- B: raw measurements only, first 14 (excludes the 13 derived
  index/log/sigmoid features) — do derived features earn their keep?
- C: all 27 minus absolute position (`X_Minimum`, `X_Maximum`,
  `Y_Minimum`, `Y_Maximum`, 23 features) — position may encode where on
  the plate/line, not fault morphology; a big drop means location
  leakage-like dependence, to be flagged as a deployment risk.

### 4.5 Anomaly / QC review-queue angle (Q4, descriptive)
- IsolationForest (300 trees, seed 42, `n_jobs=1`) fitted on **train
  only** (robust-scaled all-27); flag threshold = 95th percentile of
  train anomaly scores (≈top 5% atypical), applied unchanged to
  validation/test. Sensitivity: Mahalanobis distance (Ledoit–Wolf
  covariance, raw-14) with its own train 95th-percentile threshold;
  report flag overlap (Jaccard) between the two methods.
- Report flag rate by true class and by predicted class, and overlap
  with misclassified and low-confidence (max-probability) test cases —
  exploratory context for a manual-review queue only.
- **No ground truth**: never report anomaly precision/recall/F1, never
  call flagged rows "defects the model caught". Flagged ≠ faulty; every
  row is already a fault. Framing: "atypical faults worth a human look,
  possibly Other_Faults sub-types" — a hypothesis, labelled as such.

### 4.6 Leakage guard
The 7 indicator columns and the derived label must never enter any
feature matrix (they *are* the label). Enforced in `features.py`
(single source of column lists) and by an explicit test
(`test_features.py`) asserting disjointness for all three feature sets
and for the actual matrices handed to models. Derived-index redundancy
and absolute-position dependence are handled openly via ablations
(§4.4), not hidden. No target encoding, no resampling before splitting,
scalers/encoders fitted inside CV folds / on train only.

## 5. Determinism and reproducibility
Seed 42 everywhere; `n_jobs=1`; stable row order (file order preserved,
documented as non-temporal); processed floats 6 dp, prediction
probabilities 10 dp. `python src/data_pipeline.py --offline` rebuilds
all processed CSVs (and, via `make_charts.py`, charts) from committed
raw with no network; rebuild must be **byte-identical** (hash-verified
in `test_offline.py` and by the tester).

## 6. Processed tables (15, exact), charts (5), dashboard

Processed CSVs in `data/processed/` — these 15, no more, no fewer:
1. `class_summary.csv` — fault type, count, share among faults %,
   cumulative share %, rank (Pareto source).
2. `data_quality.csv` — rows/cols, missing per column, indicator
   row-sum check, A300+A400 check, duplicates, constant columns.
3. `split_summary.csv` — per class × split counts and shares.
4. `process_associations.csv` — steel-type contingency + residuals,
   thickness/conveyor by class, chi-square/Cramér's V, Kruskal–Wallis
   epsilon-squared, BH-adjusted p-values.
5. `feature_associations.csv` — every feature: group, epsilon-squared
   (or Cramér's V), raw + BH p, median by class summary.
6. `cv_summary.csv` — candidate × feature-set CV macro-F1 mean/sd
   (train only), plus validation macro-F1.
7. `ablation_summary.csv` — winning family across sets A/B/C: CV,
   validation, test macro-F1 with deltas vs all-27.
8. `model_metrics.csv` — baselines + candidates: validation and test
   macro-F1, balanced accuracy, accuracy, macro PR-AUC, log loss;
   bootstrap CI for winner's test macro-F1.
9. `per_class_metrics.csv` — winner, test: per-class precision, recall,
   F1, support, prevalence, per-class PR-AUC.
10. `confusion_matrix.csv` — winner, test: counts (long form) +
    row-normalised shares.
11. `permutation_importance.csv` — validation, individual + grouped,
    macro-F1 drop mean/sd.
12. `anomaly_flags.csv` — test rows: true/predicted label, max
    probability, IsolationForest score + flag, Mahalanobis distance +
    flag, correct/incorrect (review-queue source).
13. `validation_predictions.csv` — row id, true, predicted, per-class
    probabilities (10 dp).
14. `test_predictions.csv` — same schema as validation.
15. `model_meta.csv` — winner, hyperparameters, feature set, seed,
    split sizes, library versions, primary-metric definition.

Charts in `outputs/charts/` — exactly 5 PNGs, legible at README width,
axes to scale (bars from zero), counts labelled, caveat in subtitle
where a chart could be misread:
1. `01_pareto_defect_categories.png` — Pareto: bars = count per fault
   type descending (share-among-faults % labelled), line = cumulative
   share %; `Other_Faults` bar hatched/annotated "catch-all — split
   before acting"; subtitle "share among recorded faults — no
   defect-free denominator".
2. `02_fault_mix_by_process_context.png` — two panels: fault mix within
   A300 vs A400 (100% stacked bars with counts) and thickness +
   conveyor-length median/IQR by fault type.
3. `03_feature_association_effect_sizes.png` — horizontal bars of
   epsilon-squared/Cramér's V per feature, coloured by group (process
   context vs geometry/luminosity vs derived), BH-significance marked.
4. `04_confusion_matrix.png` — winner on test: row-normalised heatmap
   annotated with counts; class order by support; small-support classes
   flagged in axis labels (n=…).
5. `05_per_class_performance_and_anomaly_flags.png` — two panels sharing
   class order: per-class precision/recall/F1 with support, and anomaly
   flag rate by true class (descriptive, "no ground truth" subtitle).

Dashboard (`src/app.py`, Streamlit, reads committed CSVs only):
- Header KPI row: recorded faults (1,941 expected), fault types (7),
  largest named type + share, test macro-F1 with CI, majority-baseline
  macro-F1 — each with its caveat tooltip/caption.
- Tab 1 "Pareto": chart 01 data, interactive cumulative table,
  catch-all explainer.
- Tab 2 "Process variables": fault mix by steel type (filter),
  thickness/conveyor distributions, association table with effect sizes.
- Tab 3 "Model": CV/ablation tables, per-class metrics, confusion
  matrix, permutation importance; confidence/abstention curve
  (validation, descriptive).
- Tab 4 "Review queue": anomaly-flagged test cases table (filter by
  class/flag method), overlap with errors/low confidence, explicit
  "no ground truth — atypical, not faulty" banner.
- Tab 5 "Methods & caveats": data provenance, DOI/licence, faults-only
  and no-timestamp limitations, what a real QC deployment would need.
No live scoring of new plates is claimed anywhere in the app.

## 7. Dependencies and quality gates

Pins reused from Day 50 verbatim (Python 3.12.3); no new dependency.
`scipy` is used (chi-square/Kruskal–Wallis); `requests` unused (stdlib
urllib/zipfile fetch) but kept for pin consistency. No SMOTE/XGBoost/SHAP.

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
- venv exists with pinned deps installed; coder hands off a working venv.
- `black --check` + `ruff check` clean; `mypy src tests` clean, run from
  inside the day folder (strict-by-default, typed tests included).
- `pytest` passes with coverage at/above the CI threshold
  (`--cov=src --cov-fail-under=<threshold>`); one coverage figure
  recorded in `test_report.md` (app.py exercised by smoke, not pytest —
  expected, stated openly).
- Notebook executed, 0 errors; offline rebuild byte-identical (§5).
- Streamlit smoke (tester, mandatory): fresh port ≥8502 (never 8501),
  HTTP 200 on `/` and `/_stcore/health`, clean log, real full-page
  screenshot to `screenshots/dashboard.png`, server killed, port
  verified free; port/statuses/screenshot size recorded.
- One metric hand-validated exactly from committed CSVs (e.g. Pareto
  top-3 cumulative share or one per-class F1); all 5 charts legibility-
  checked; every published number verified against committed CSVs.
- Orchestrator validate passes; data <1 MB/file, <5 MB/day; `.gitignore`
  diffed against §3 (data/ not excluded); no secrets.
- Publisher frozen-tree check immediately before push: every file the
  READMEs reference exists on disk; live GitHub page renders.

## 8. Success checklist (gate)

- [ ] Raw committed verbatim; SHA-256 recorded; shape/label asserts pass
      (1,941 × 34 expected, indicator row sums = 1) or stop-and-report
- [ ] Pareto delivered as share among recorded faults; Other_Faults
      catch-all reframing present in README, insights, chart 01, app
- [ ] Process associations with effect sizes + BH-FDR; steel/thickness
      confounding checked; zero causal claims for process variables
- [ ] Leakage guard test passes (7 indicators + label never in X, all
      three feature sets)
- [ ] Baselines reported before ML; selection by CV macro-F1 on train
      only; no threshold tuned (multiclass argmax); test touched once
- [ ] Test macro-F1 primary with bootstrap CI; per-class P/R/F1 +
      support; macro PR-AUC OvR; confusion matrix counts + row shares
- [ ] Ablations A/B/C reported (all-27 vs raw-14 vs minus-position)
      with honest interpretation, incl. position-dependence risk
- [ ] Anomaly flags descriptive only; no anomaly precision/recall;
      train-fitted threshold; method-overlap reported
- [ ] Exactly 15 processed CSVs and 5 charts as specified; charts
      legible, to scale, caveats on-chart where misreadable
- [ ] black/ruff/mypy clean; pytest + coverage recorded (one figure)
- [ ] Notebook executed, 0 errors; offline rebuild byte-identical
- [ ] Streamlit smoke ≥8502, HTTP 200 + health, real screenshot,
      server killed, port free
- [ ] One metric hand-validated exact; orchestrator validate passes;
      data-size and .gitignore rules honoured
- [ ] README/insights/methods/dashboard carry faults-only,
      no-timestamp, catch-all, inspection-signature caveats prominently;
      attribution Buscema, Terzi & Tastle (2010), DOI 10.24432/C5J88N,
      CC BY 4.0; every number verified against committed CSVs
- [ ] Frozen-tree check; staged files md5-identical to disk (publisher)

## 9. Risks

Faults-only data is the headline risk: any reader (or headline) turning
shares-among-faults into defect rates invalidates the project — caveat
placement is a success criterion, not decoration. Other_Faults being
largest invites a meaningless "reduce Other" recommendation; the plan
reframes it as a taxonomy problem. Inspection-signature features will
likely classify well; that must not be sold as process prediction —
grouped permutation importance and the process-association section keep
the two stories separate. Absolute X/Y position may inflate scores via
plate/line location; ablation C exposes it. Small classes (Dirtiness,
Stains) make per-class test metrics noisy — counts + CI always shown.
Random split (no time/groups) may overstate deployment performance; no
drift or generalisation claim beyond this one undocumented 2010 source.
Derived-index formulas are undocumented; redundancy is reported
empirically and raw-14 ablation bounds their contribution.
