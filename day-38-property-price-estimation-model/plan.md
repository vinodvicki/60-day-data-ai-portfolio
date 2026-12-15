# Day 38 — Property Price Estimation Model: Build Plan

**Status:** Planner stage complete, 2026-12-15. This plan is the source of
truth; where it differs from `research_brief.md`, the plan wins and the
difference is noted in §11. No endpoint was re-searched or re-probed — all
URLs, sizes, hashes, row counts and anchors below are copied verbatim from
the brief (verified once, 2026-12-15). No code is built by this stage.

**Roadmap entry (verbatim):** "Property Price Estimation Model — Train a
regression model using property features and report error by property-price
bands. Deliverable: Price prediction notebook with error diagnostics."
(Skills per brief: regression, interactive calculators, economic analysis.)

**Sector / phase label (FIXED):** sector **Housing**, phase **Phase 3 —
Domain analytics + risk (Days 31–45)**, matching the root README phase
table as fixed on Day 37. Do not publish "Real Estate" as the sector (that
is roadmap-catalog wording). Publisher updates the planned range to 39–60.

## 1. Problem

**Business question:** For a residential property with known physical,
quality and neighbourhood features, how accurately can a regression model
estimate its sale price — and does the error (size, percentage, direction)
differ systematically between low-, mid- and high-price properties?

**Questions the deliverable must answer:**

- Q1. How accurate is each model overall (MAE, RMSE, MAPE, median APE,
  bias, % within ±10%/±20%), and does it beat both a median-price baseline
  and a price-per-square-foot baseline under the identical protocol?
- Q2. **Headline:** how does error vary across the five fixed price bands
  (<$100k, $100–150k, $150–200k, $200–300k, ≥$300k) — in dollars, in
  percent, and in direction (bias)? Where is the model trustworthy, and
  where is it not?
- Q3. Does training on `log1p(SalePrice)` change the error profile by band
  versus a raw-dollar target?
- Q4. Which property features does the model rely on most (permutation
  importance — reliance, not causation)?
- Q5. How much worse is error under harder generalisation: a later year
  (temporal split), unseen neighbourhoods (grouped folds), Normal sales
  only, and including the five documented outliers?
- Q6. For a bounded what-if property inside the observed Ames ranges, what
  estimate does the model give, and what historical error should accompany
  it?

### 1.1 Caveat-first framing (binding wording, above the first result)

Every surface (README, notebook first markdown cell, dashboard banner on
every tab, insights summary) opens with this in substance **before** any
chart, metric or estimate:

> Historical sample: homes sold in Ames, Iowa, 2006–2010 (including the
> housing-crisis period; 2010 is a partial year), prices in nominal
> dollars of that period. This is a retrospective modelling exercise —
> **not a valuation, appraisal, listing-price recommendation, or
> lending/tax assessment** for any current property. No prediction here is
> a 2026 price; nothing is inflation-adjusted.

### 1.2 What is NOT built (scope guardrails)

- No current-market valuation, no address/PID lookup, no map pin, no
  buy/sell/lend advice, no causal claims (importance ≠ price drivers in a
  causal sense), no forecast of future prices.
- No ACS/FHFA/Zillow features (Day 37 aggregates cannot price a property;
  brief §1). No Kaggle/OpenML/OpenIntro copy of Ames (brief §3). No
  XGBoost/LightGBM or any new dependency. No model pickle/binary artefact
  committed (the app refits deterministically from committed data, §6).
- No hyperparameter search (§4.4), no separate holdout (§4.3), no
  price-trimming, no residual-based row removal (brief §5.1).
- No Power BI pack: band error metrics are ratios/medians over evaluation
  strata — non-additive under slicers, same correctness argument as
  Day 37 §5.1. SQL Q1–Q6 **is** included (§5.1).

## 2. Audience / decision-maker

A housing analyst, lender-model reviewer, or data-science hiring manager
who needs to know not just "how accurate is the model" but "for which
price tier can I trust it, and by how much could it be wrong in dollars".
Secondary: a portfolio reviewer checking leakage discipline, honest
diagnostics and provenance. The one actionable output is an analytical
judgement (which bands/models warrant trust or further work), never a
price recommendation for a real property.

## 3. Data plan

Source verbatim from brief §2 (no re-verification, no new sources):

| Item | Value |
|---|---|
| Data | `https://jse.amstat.org/v19n3/decock/AmesHousing.txt` — HTTP 200, 960,807 B, tab-delimited, SHA-256 `6cfe6cb525ba437de428653a1040e2aed7d696640bf75203786a6d7a0e67cfcc`, 2,930 × 82 |
| Documentation | `https://jse.amstat.org/v19n3/decock/DataDocumentation.txt` — HTTP 200, 19,653 B, SHA-256 `93d741d17422cca39584c6f03fd3f45194501101790bd8241e33d21c991e3eed` (linked + hash recorded, **not committed**, §11 decision 1) |
| Article | De Cock, D. (2011), "Ames, Iowa: Alternative to the Boston Housing Data as an End of Semester Regression Project", *Journal of Statistics Education* 19(3), DOI 10.1080/10691898.2011.11889627 |
| Origin | Ames, Iowa Assessor's Office records for residential properties sold in Ames, IA, 2006–2010 |

**Anchors (assert on live fetch, fail loudly, report drift — brief §10):**
960,807 B and the SHA-256 above; 2,930 rows × 82 cols; `SalePrice`
median $160,000, min $12,789, max $755,000, no missing/≤0; exactly 5 rows
with `Gr Liv Area > 4000` → primary n = 2,925; fixed-band counts on the
full sample 237 / 1,016 / 801 / 638 / 238; `Sale Condition` Normal 2,413 /
Partial 245 / Abnorml 190 / Family 46 / Alloca 24 / AdjLand 12; `Yr Sold`
2006–2009 ≈ 622–694/yr, 2010 = 341 (partial year); `Neighborhood` 28
distinct values; `Lot Frontage` 490 NA.

**Licence wording (exact substance wherever attribution appears — README,
`data/README.md`, notebook, dashboard methods tab):**

> Source: Ames Housing data, Ames (Iowa) Assessor's Office, compiled by
> Dean De Cock (2011), *Journal of Statistics Education* 19(3), via
> jse.amstat.org. The Journal of Statistics Education data archive
> requires contributors to make data freely available to all; no Creative
> Commons or public-domain licence is stated for this dataset, and none
> is claimed here. No endorsement by JSE, the ASA, Dean De Cock or the
> Ames Assessor's Office is implied. The committed extract drops the
> `Order` and `PID` identifier columns (see `data/README.md`).

Never label the data CC0/CC-BY/public domain; never sublicense or
re-license it; the day-folder `LICENSE` (MIT, Victor) covers this
project's code and writing only and must say so in `data/README.md`.

**Pipeline (`src/data_pipeline.py`):**

- *Live mode* (default): `requests` GET the data URL (browser UA, no
  key/cookie), retry with backoff, stop after 3 attempts (brief §7).
  Download to `data/raw/ames_housing_source.txt` (git-ignored by exact
  path), verify bytes + SHA-256 + anchors, write the committed slim
  extract `data/raw/ames_housing_slim.txt` (tab-delimited, all 2,930 rows
  in source order, **80 columns: every source column except `Order` and
  `PID`, values otherwise verbatim**), then **delete the source download**
  so `PID` never sits in the tree at validate/stage time. Record URL,
  download date, source bytes/SHA-256, slim bytes/SHA-256, row/col counts
  and `synthetic: false` in `data/data_source.json`. Then run cleaning,
  modelling and diagnostics to (re)build every processed CSV (§5).
- *Offline mode* (`--offline` / `--use-cache`): reads **only** the
  committed slim extract, rebuilds every processed CSV **byte-identical**
  to the live run (deterministic seeds, sorted rows, fixed rounding/
  float formatting, no timestamps inside processed CSVs), and **does not
  touch `data/data_source.json`** (no timestamp/hash rewrite — tested).
  No network call in offline mode.
- *Failure:* if the JSE file is unreachable after retries **and** no slim
  extract exists, stop and report — never silently substitute the UCI or
  California fallback (brief §3: planner-approved scope change only) and
  never fabricate a synthetic target (error-by-band diagnostics on
  synthetic prices would be meaningless). No synthetic mode is built.
- *Size design:* slim extract ≈ 914 KB estimated (960,807 B minus the two
  identifier columns; coder asserts < 1,000,000 B and fails loudly if
  not), processed CSVs ≲ 0.5 MB, so committed `data/` ≈ 1.4 MB — every
  file < 1 MB, total < 5 MB, no validate exemption needed or requested.

## 4. Modelling protocol (FROZEN before the coder — implement exactly)

### 4.1 Population, outliers, bands

- **Headline population: all sale conditions, minus the 5 documented
  outliers** (`Gr Liv Area > 4000`, De Cock's recommendation) → n = 2,925
  (§11 decision 2). The 5 excluded rows are reported in
  `data/processed/excluded_outliers.csv` and the notebook; never trim by
  `SalePrice`, never remove rows for large residuals.
- **Fixed price bands by actual `SalePrice`** (pre-registered, not
  data-derived): `<$100k`, `$100k–<$150k`, `$150k–<$200k`, `$200k–<$300k`,
  `≥$300k`. Full-sample counts 237/1,016/801/638/238; coder re-asserts
  counts on the primary n = 2,925 and reports both. Bands are evaluation
  strata only — never a model feature. Quantile bands are **not** built
  (§11 decision 5); a predicted-price banding of the same edges is built
  for the calculator (§4.7).
- **Regression-to-the-mean warning** must accompany every band table:
  banding by actual price mechanically produces over-prediction in the
  bottom band and under-prediction in the top band; compare models on the
  same bands and never claim the model is "biased against" a tier from
  band bias alone (brief §5.2).

### 4.2 Features, leakage, preprocessing

- **Leakage deny-list (asserted in code and tests):** `Order`, `PID`
  (absent from the slim extract), `SalePrice` (target), `Sale Type`,
  `Sale Condition`, `Mo Sold`, `Yr Sold`, `Misc Val` — never features.
  `Sale Condition`/`Yr Sold` are retained only for subgroup diagnostics
  and sensitivities. 82 source columns − 2 identifiers − 1 target − 5
  diagnostic-only = **74 raw feature columns**.
- **Derived features (exactly four; two replace raw years):**
  `house_age_2010 = clip(2010 − Year Built, 0, …)` and
  `years_since_remod_2010 = clip(2010 − Year Remod/Add, 0, …)` replace
  `Year Built`/`Year Remod/Add` (fixed 2010 reference = last sale year;
  a deterministic re-expression of build year, no sale-timing leakage —
  §11 decision 3); `total_bathrooms = Full Bath + 0.5·Half Bath +
  Bsmt Full Bath + 0.5·Bsmt Half Bath`; `total_sf = Total Bsmt SF +
  Gr Liv Area`. Model feature count: 74 raw features − 2 replaced year
  columns + 4 derived = **76**; coder asserts this count from the schema
  lists and reports any discrepancy rather than silently absorbing it.
- **Schema lists:** `src/features.py` holds explicit `NUMERIC_FEATURES`
  and `NOMINAL_FEATURES` tuples partitioning the model features exactly
  (asserted disjoint and complete against the cleaned frame), transcribed
  from the data documentation (23 nominal / 23 ordinal / 14 discrete /
  20 continuous in the source). `Overall Qual`/`Overall Cond` (1–10) and
  discrete counts are numeric. Column names are normalised by one
  deterministic mapping (lowercase snake_case; `1st`→`first`, `2nd`→
  `second`, `3Ssn`→`three_season`; uniqueness tested) and recorded in
  `data/processed/feature_dictionary.csv` (raw name, clean name, role:
  feature/target/diagnostic/excluded, type, missing-value handling).
  String values are stripped before encoding (e.g. `WD ` trailing space).
- **Encoding (FIXED): one-hot for every categorical** (nominal and
  ordinal alike), `handle_unknown="ignore"`, dense output (≈300 columns,
  fine at n = 2,925). No ordinal score mapping, no target/mean encoding
  (§11 decision 3). One identical feature matrix for every model so the
  comparison is fair.
- **Missing values:** structural absence is a category, never imputed
  away. Categorical NA in the structural list (`Alley`, `Bsmt Qual`,
  `Bsmt Cond`, `Bsmt Exposure`, `BsmtFin Type 1`, `BsmtFin Type 2`,
  `Fireplace Qu`, `Garage Type`, `Garage Finish`, `Garage Qual`,
  `Garage Cond`, `Pool QC`, `Fence`, `Misc Feature`, `Mas Vnr Type`)
  → `"None"`; any other categorical NA → `"Missing"`. Numeric:
  `Mas Vnr Area` NA → 0 (absence); all other numeric NA (chiefly
  `Lot Frontage`, 490; `Garage Yr Blt`, ~157) → training-fold median via
  `SimpleImputer(strategy="median", add_indicator=True)`. Per-column
  handling is documented in `feature_dictionary.csv` and `data/README.md`.
- **Impossible-value audit:** counts reported in `cleaning_audit.csv`
  (e.g. `Garage Yr Blt` or `Year Remod/Add` after `Yr Sold`, negative or
  zero areas, `Gr Liv Area ≤ 0`). Fix by rule only: `Garage Yr Blt > 2010`
  → missing (then imputed); ages clipped at 0; nothing silently edited.
- **Part-whole collinearity** (`Gr Liv Area` vs its floor components,
  `Total Bsmt SF` vs its components, `Garage Cars`/`Garage Area`,
  `total_sf`/`total_bathrooms` vs theirs): kept for all models; Ridge
  regularisation handles it and Ridge coefficients are **not** interpreted
  individually. Assessor quality ratings are legitimate pre-sale features
  but subjective judgements from the assessing office — methods text says
  so; never describe the model as using "only physical facts".
- **All preprocessing is fit on training folds only** inside an sklearn
  `Pipeline`/`ColumnTransformer` (numeric: median-impute + indicator +
  `StandardScaler`; categorical: one-hot). No statistic computed on the
  full sample may enter a fold's training. Calculator defaults/ranges
  (§6) are descriptive sample statistics, labelled as such, and are not
  part of model fitting.

### 4.3 Validation design (one primary protocol)

- **Primary: 5-fold cross-validation, shuffled, `random_state=42`,
  out-of-fold (OOF) predictions for all 2,925 primary rows.** Every
  headline metric, band table, chart and subgroup diagnostic uses these
  OOF predictions, so each band keeps its full n (≥ ~237) instead of a
  holdout's ~47 in the extreme bands.
- **No separate holdout** (§11 decision 4): OOF is the evaluation; the
  final calculator model is refit on all 2,925 rows and its in-sample fit
  is never reported as performance.
- **Winner selection (pre-registered):** lowest overall OOF MAE among the
  three log-target models; tie-break lower median APE, then simpler model
  in the order Ridge → RandomForest → HistGradientBoosting. The winner
  must beat both baselines overall; if it does not, that is reported as
  the finding, not tuned away.
- **Sensitivities (FIXED set, winner model + baselines where stated, all
  in `sensitivity_results.csv`):** (a) temporal split — train
  `Yr Sold ≤ 2009`, test 2010 (n = 341, partial year, crisis drift
  expected); (b) neighbourhood-grouped 5-fold `GroupKFold` by
  `Neighborhood` (spatial-leakage check); (c) Normal-only — subgroup
  diagnostics on primary OOF **plus** a refit 5-fold OOF on the
  Normal-only subset; (d) including the 5 outliers — refit 5-fold OOF on
  n = 2,930. `Misc Val` in/out and quantile bands are **not** built
  (§11 decision 5).

### 4.4 Baselines, models, target transform (no tuning)

All hyperparameters are fixed a priori below; **no grid/random search, no
tuning on OOF metrics** (§11 decision 4). `random_state=42` everywhere.

| Model | Role | Fixed specification |
|---|---|---|
| Median baseline | baseline | Training-fold median `SalePrice` for every home |
| $/sq-ft baseline | baseline | Training-fold median `SalePrice / Gr Liv Area` × home's `Gr Liv Area` |
| Ridge | primary candidate | `Ridge(alpha=10.0)`, log1p target |
| RandomForest | primary candidate | `RandomForestRegressor(n_estimators=300, min_samples_leaf=2, max_features="sqrt", n_jobs=-1, random_state=42)`, log1p target |
| HistGradientBoosting | primary candidate | `HistGradientBoostingRegressor(learning_rate=0.05, max_iter=500, max_leaf_nodes=31, min_samples_leaf=20, l2_regularization=0.1, early_stopping=False, random_state=42)`, log1p target |
| HistGradientBoosting (raw $) | diagnostic comparator only | Identical HGB spec, raw-dollar target; **excluded from winner selection** so the log choice is measured, not shopped |

- **Log target:** primary models train on `log1p(SalePrice)` via
  `TransformedTargetRegressor(func=log1p, inverse_func=expm1)`; **all**
  reported metrics are computed after back-transform, in dollars/percent
  (never log space alone; RMSLE is the one log-space metric, labelled).
  Back-transform caveat stated wherever results appear: `expm1` of a
  log-space mean estimates a median-like quantity and can understate the
  mean — the band bias table is where the reader sees the effect.
  **No smearing/bias correction** (§11 decision 4).
- Baselines are computed per training fold under the identical 5-fold
  protocol (never from full-sample statistics).
- Pipeline runtime target < 5 minutes end-to-end offline; if the winner
  is RandomForest, sensitivity refits are the long pole and are still
  bounded (≤ 21 forest fits of 300 trees at n ≈ 2.9k).

### 4.5 Metrics (same definitions everywhere)

Per band and overall, per model: **n, share of sample, median actual
price, MAE ($), RMSE ($), MAPE (%), median APE (%), bias =
mean(pred − actual) ($), bias % = mean((pred − actual)/actual),
% within ±10% and ±20% of actual.** Overall also **R²** and **RMSLE**.
Caveats printed with the tables: RMSE ≥ MAE and is dominated by large
(usually high-price) errors; MAPE is asymmetric and inflates at low
prices — always paired with median APE and MAE; dollar MAE rises with
band even at constant % error — judge cross-band fairness on % metrics,
money impact on $ metrics. Nominal 2006–2010 dollars; display rounding
$100 / 0.1% in prose, full precision in CSVs; n next to every band figure.

### 4.6 Residual diagnostics and permutation importance

- Residuals = OOF pred − actual for the winner: residual % vs actual
  price (chart 04), subgroup error by `Sale Condition` and by `Yr Sold`
  (`subgroup_error.csv`, winner OOF only, n shown; small groups — AdjLand
  n = 12, Alloca n = 24 — flagged as unstable).
- **Permutation importance:** winner family refit on a fixed 80% split
  (seed 42, stratified by price band), importance measured on the held-out
  20% by permuting each **original** feature column through the full
  pipeline (`permutation_importance`, `n_repeats=5`, scoring
  `neg_mean_absolute_error`, `random_state=42`, `n_jobs=-1`), reported as
  MAE increase in dollars (mean ± sd across repeats) in
  `permutation_importance.csv`. Labelled split-based model reliance,
  **not causal**, and correlated features share/dilute importance.

### 4.7 Predicted-band summary (calculator context)

Same fixed edges applied to the winner's OOF **predicted** price:
`predicted_band_summary.csv` with band, n, median predicted, median
actual, MAE, median APE, bias, % within ±10%/±20%, and the 10th/90th
percentiles of the actual/predicted ratio. This — not the actual-price
band table — is what the calculator shows next to an estimate (§6).

## 5. File tree (exact — build only this)

56 planned day files (excluding `.venv/` and caches; the git-ignored
source download must not be present at validate/stage time):

```
day-38-property-price-estimation-model/
  research_brief.md  plan.md  README.md  test_report.md
  publisher_handoff.md
  checkpoint-stage1-researcher.md … checkpoint-stage6-publisher.md
  pyproject.toml  requirements.txt  .gitignore  .pre-commit-config.yaml
  LICENSE
  data/README.md  data/data_source.json
  data/raw/ames_housing_slim.txt                 (committed slim, <1 MB)
  data/processed/model_comparison.csv            (6 models, overall)
  data/processed/error_by_band.csv               (6 models × 5 bands)
  data/processed/oof_predictions.csv             (2,925 rows, slim, no PID)
  data/processed/permutation_importance.csv      (one row per feature)
  data/processed/sensitivity_results.csv
  data/processed/subgroup_error.csv
  data/processed/predicted_band_summary.csv      (5 predicted bands)
  data/processed/cleaning_audit.csv
  data/processed/excluded_outliers.csv           (5 rows, no PID)
  data/processed/feature_dictionary.csv          (80 slim columns)
  docs/methods_and_caveats.md
  notebooks/analysis.ipynb
  outputs/charts/01_price_distribution_bands.png
                 02_actual_vs_predicted_oof.png
                 03_error_by_price_band.png
                 04_residuals_vs_actual_price.png
                 05_permutation_importance.png
  outputs/insights_summary.md
  screenshots/dashboard.png
  src/__init__.py src/features.py src/data_pipeline.py src/model.py
  src/diagnostics.py src/make_charts.py src/sql_queries.py src/app.py
  src/requirements.txt
  tests/conftest.py tests/test_features.py tests/test_pipeline.py
  tests/test_model.py tests/test_diagnostics.py tests/test_make_charts.py
  tests/test_sql.py tests/test_offline.py tests/test_smoke.py
```

**Processed CSV schemas (FIXED columns; money 2 dp, ratios/% 6 dp in
file, sorted deterministic row order):**

- `model_comparison.csv`: `model, role (baseline/primary/comparator),
  target_transform (log1p/raw/none), is_winner, n, mae_usd, rmse_usd,
  mape_pct, median_ape_pct, bias_usd, bias_pct, within_10_pct,
  within_20_pct, r2, rmsle`.
- `error_by_band.csv`: `model, price_band, band_low_usd, band_high_usd
  (blank for ≥$300k), n, share_pct, median_actual_usd, mae_usd, rmse_usd,
  mape_pct, median_ape_pct, bias_usd, bias_pct, within_10_pct,
  within_20_pct`.
- `oof_predictions.csv`: `record_index` (0-based position in the slim
  extract — the only row key; **no `PID`/`Order` anywhere**),
  `actual_price_usd, price_band, neighborhood, sale_condition, yr_sold,
  gr_liv_area, overall_qual, pred_median_baseline_usd,
  pred_sqft_baseline_usd, pred_ridge_usd, pred_random_forest_usd,
  pred_hist_gradient_boosting_usd, pred_hgb_raw_usd, pred_winner_usd,
  residual_winner_usd, abs_error_winner_usd, ape_winner_pct`.
- `permutation_importance.csv`: `rank, feature, mae_increase_mean_usd,
  mae_increase_sd_usd`.
- `sensitivity_results.csv`: `scenario (temporal_2010 /
  neighbourhood_groupkfold / normal_only_refit / include_outliers_refit),
  model, n_train, n_eval, mae_usd, rmse_usd, mape_pct, median_ape_pct,
  bias_usd, within_10_pct, within_20_pct, note`.
- `subgroup_error.csv`: `dimension (sale_condition/yr_sold), group, n,
  median_actual_usd, mae_usd, mape_pct, median_ape_pct, bias_usd,
  within_10_pct` (winner OOF).
- `predicted_band_summary.csv`: `predicted_band, n, median_predicted_usd,
  median_actual_usd, mae_usd, median_ape_pct, bias_usd, within_10_pct,
  within_20_pct, actual_over_pred_p10, actual_over_pred_p90`.
- `cleaning_audit.csv`: `step, rows_in, rows_out, rows_dropped, note`
  (source load, identifier drop, outlier exclusion, impossible-value
  fixes, missing-value counts by handling class).
- `excluded_outliers.csv`: `record_index, gr_liv_area, sale_price_usd,
  sale_condition, overall_qual, neighborhood`.
- `feature_dictionary.csv`: `raw_name, clean_name, role, data_type,
  missing_handling, notes`.

**Per-file responsibilities:** `features.py` — schema lists, name mapping,
leakage deny-list, cleaning + derived features, structural-NA handling,
preprocessor builder; pure functions shared by pipeline/model/app/tests.
`data_pipeline.py` — fetch + anchor/hash asserts + slim extract +
`data_source.json` + orchestration of cleaning/modelling/diagnostics
writes + audit. `model.py` — baseline/model factories (§4.4), OOF runner,
winner selection, sensitivity runners, final full-data fit, bounded
what-if prediction with clamping (§6). `diagnostics.py` — metric
definitions (§4.5), band/subgroup/predicted-band tables, permutation
importance; one shared implementation, no metric re-derived elsewhere.
`make_charts.py` — 5 PNGs from processed CSVs, offline. `sql_queries.py`
— Q1–Q6 (§5.1), stdlib `sqlite3` in-memory over processed CSVs. `app.py`
— Streamlit dashboard + what-if estimator (§6). `src/requirements.txt` —
same pins as root, header says Day 38. Notebook: §6.1 outline, reads
processed CSVs (no heavy retraining), 0 errors under nbconvert, root
resolved from the notebook file's own location (`_find_root()` checking
for `data/processed/model_comparison.csv`), never `Path.cwd()` alone.
`docs/methods_and_caveats.md` — §4 protocol + §8.1 caveats in full.
`data/README.md` — provenance, URLs, hashes, licence wording, slim-extract
transformation, row counts, hand-validation record, re-download route.
`README.md` — problem/questions first, caveat above first chart, headline
findings, how to run. `outputs/insights_summary.md` — 3 findings + 1
recommendation, every number traced to a committed CSV.

**`.gitignore` (exact):** Day 37 list in substance (caches, `.venv/`,
`venv/`, `.env`, `*.key`, `*.log`, `.streamlit/secrets.toml`,
`.ipynb_checkpoints/`, `.coverage`, `.mypy_cache/`, `.ruff_cache/`,
`data/raw/*_synthetic.json`) **plus one exact path** with a comment that
the slim extract IS committed and the source download is deleted after
slimming:

```
data/raw/ames_housing_source.txt
```

It must NOT exclude `data/` generally (AGENTS.md lesson (d)); no broad
pattern (`data/raw/*`, `data/raw/*.txt`, …) — exact paths only.

### 5.1 SQL Q1–Q6 included (FIXED)

Stdlib `sqlite3`, in-memory, loaded from the processed CSVs; each query
has a pandas twin via `diagnostics.py`, cross-checked in
`tests/test_sql.py` (counts exact, money tolerance 1e-6 relative).

| ID | Query |
|---|---|
| Q1 | Model ranking by overall OOF MAE with MAPE/within-±20% alongside (`RANK() OVER`) |
| Q2 | Winner MAE + median APE by price band, with band n and share |
| Q3 | Winner vs $/sq-ft baseline MAE improvement ($) and (%) per band (self-join on band) |
| Q4 | Neighbourhood error from OOF predictions: n, median actual, MAE, bias — only n ≥ 30, worst 10 by median APE |
| Q5 | Largest winner OOF absolute errors: top 15 rows (record_index, band, actual, predicted, APE) |
| Q6 | Subgroup error by sale condition with share of sample (window sum) |

## 6. Charts (5), notebook and dashboard (FIXED)

All PNGs: title, axis units, source note ("Source: Ames Housing data,
Ames (Iowa) Assessor's Office, via De Cock (2011), JSE 19(3) — Ames sales
2006–2010, nominal $"), caveat caption where a prediction appears, legible
at README width, n printed wherever a band/group is shown.

1. `01_price_distribution_bands.png` — *What does the price distribution
   look like, and where do the bands fall?* Histogram of actual
   `SalePrice` (primary n = 2,925) with the five fixed band edges shaded/
   labelled with per-band n, median line ($160k full-sample anchor
   distinguished from the primary-sample median if they differ).
2. `02_actual_vs_predicted_oof.png` — *How close are OOF predictions?*
   Winner actual vs predicted scatter, 45° line, ±20% guide lines, points
   coloured by actual price band, MAE/MAPE/within-±20% annotated.
3. `03_error_by_price_band.png` — *Headline: how does error differ by
   band?* Two panels: MAE ($) by band and median APE (%) + bias direction
   by band, winner vs both baselines, band n labelled.
4. `04_residuals_vs_actual_price.png` — *Is error systematic?* Winner
   residual % vs actual price, zero line, band shading, rolling-median
   line; caption carries the regression-to-the-mean warning (§4.1).
5. `05_permutation_importance.png` — *What does the model rely on?*
   Top-15 features by MAE increase ($) with ±sd whiskers; caption:
   split-based reliance, not causal, correlated features share importance.

### 6.1 Notebook (`notebooks/analysis.ipynb`) — the roadmap deliverable

Price-prediction notebook with error diagnostics, in this order:
(0) title + §1.1 caveat + licence/attribution; (1) data provenance,
anchors, slim-extract note, population/outlier decision with the 5-row
table; (2) price distribution + bands (chart 01 data); (3) leakage
deny-list, feature schema, preprocessing (train-fold-only) explained;
(4) baselines vs models, OOF protocol, model comparison table;
(5) **headline error-by-band diagnostics** (table + chart 03, regression-
to-the-mean warning, $ vs % reading); (6) actual-vs-predicted and
residual diagnostics (charts 02/04); (7) permutation importance
(chart 05, not causal); (8) sensitivities (temporal, neighbourhood,
Normal-only, outliers) + subgroup error; (9) one bounded what-if worked
example with predicted-band error context; (10) limitations (§8.1) and
reproducibility (offline command, seeds, pins). Reads committed processed
CSVs + slim extract; recomputes one band metric live via
`src.diagnostics` as a visible check; no heavy retraining in-notebook.

### 6.2 Dashboard (`src/app.py`, Streamlit)

Caveat banner (§1.1) above the first chart on **every** tab; historical-
sample labelling on every estimate. Tabs:

1. **Overview** — KPI tiles (winner model, overall OOF MAE / median APE /
   % within ±20%, primary n, sample median price), actual-vs-predicted
   plotly scatter from `oof_predictions.csv`, band counts.
2. **Error by band** — headline table (`error_by_band.csv`, model
   selector incl. baselines), MAE + median-APE-by-band charts, regression-
   to-the-mean warning.
3. **Diagnostics** — residual scatter, subgroup error tables,
   sensitivity results, permutation-importance bars.
4. **What-if estimator** — bounded inputs (§6.3), estimate with
   predicted-band error context and empirical ratio interval, fixed-
   features expander.
5. **Methods & caveats** — §4 protocol summary, §8.1 caveats, licence
   wording, attribution.

App data flow: reads committed processed CSVs for all diagnostics; for
the what-if it loads the slim extract, cleans via `features.py`, and
refits the winner family (from `model_comparison.csv` `is_winner`) on all
2,925 primary rows under `st.cache_resource` — deterministic, no pickle,
no network. Screenshot gate: tester captures a real full-page screenshot
to `screenshots/dashboard.png` (fresh port ≥ 8502, HTTP 200 on `/` and
`/_stcore/health`, clean log, server killed, port verified free);
optimizer/publisher re-verify; a composite, if ever used, is flagged.
Screenshot must be < 1 MB.

### 6.3 What-if estimator bounds (FIXED inputs)

Ten user inputs; defaults = primary-sample median (numeric) / mode
(categorical), computed from the slim extract and labelled as such;
numeric ranges **clamped to the observed primary-sample min/max** (so
`gr_liv_area` can never exceed the 4,000 sq ft outlier boundary);
clamping is enforced in `model.py` (tested), not only in widget bounds.

| Input | Type | Notes |
|---|---|---|
| `neighborhood` | select (28 values) | Ames neighbourhoods only; no address input |
| `overall_qual` | slider 1–10 | Assessor rating, labelled subjective |
| `gr_liv_area` | number (sq ft) | Clamped to observed range |
| `total_bsmt_sf` | number (sq ft) | Clamped |
| `lot_area` | number (sq ft) | Clamped |
| `year_built` | number → `house_age_2010` | Clamped to observed build years; display shows both |
| `full_bath` + `half_bath` | steppers | Feed `total_bathrooms` with basement baths at defaults |
| `garage_cars` | stepper | Clamped to observed range |
| `kitchen_qual` | select (Ex/Gd/TA/Fa/Po) | Plus `"None"` only if observed |

All other model features are held at their median/mode defaults; the app
lists every fixed feature and its default in an expander and states that
unusual input combinations were not validated. Output: point estimate
labelled "estimated 2006–2010 Ames sale price (nominal $)", its predicted
band, that band's OOF MAE / median APE / % within ±10%/±20% from
`predicted_band_summary.csv`, and an empirical interval
`[estimate × ratio_p10, estimate × ratio_p90]` labelled "historical OOF
actual/predicted ratio interval — not a confidence interval".

**Headline-findings placeholders (coder fills from committed CSVs; no
number is invented in this plan, and the bracketed tokens must never
reach README/insights verbatim):**

- "On 5-fold OOF predictions (n = 2,925 Ames sales, 2006–2010), the best
  model was [fill: model] with MAE $[fill] and median APE [fill]%,
  [fill]% of predictions within ±20% of actual — vs $[fill] MAE for the
  median baseline and $[fill] for the $/sq-ft baseline."
- "Error by price band: MAE rose from $[fill] (<$100k, n = [fill]) to
  $[fill] (≥$300k, n = [fill]), while median APE was [fill]% vs [fill]%;
  bias was [fill: direction/$] in the bottom band and [fill] in the top
  band (regression to the mean — see methods)."
- "Log-target vs raw-target HGB: overall MAE $[fill] vs $[fill]; by band
  [fill: where log helped/hurt]."
- "Hardest generalisation: temporal 2010 test MAE $[fill] and
  neighbourhood-grouped MAE $[fill] vs $[fill] random-fold OOF — random
  folds flatter the error by [fill]."
- "Most-relied-on features (permutation, not causal): [fill: top 3 with
  MAE increase $]."

## 7. Quality gates

- **Pinned venv** (Python 3.12.3 precedent), Day 37 stack + Day 35 ML pins
  verbatim — no new dependency: pandas==3.1.1, numpy==2.5.5,
  matplotlib==3.11.2, plotly==7.1.0, streamlit==1.67.0, requests==2.34.2,
  pytest==9.2.0, pytest-cov==7.1.0, jupyter==1.1.1, nbformat==5.11.1,
  scikit-learn==1.9.1, scipy==1.18.1. Coder verifies installed versions in
  the venv and pins those, reporting any drift. Root `requirements.txt`
  and `src/requirements.txt` identical pins, both headers say Day 38.
  Dev tools (ruff 0.17.4, black 26.10.1, mypy 2.4.1) pinned once in
  portfolio-root `requirements-dev.txt`. `pyproject.toml` mirrors
  Day 37/Day 35 (ruff/black line-length 88, target py312, pytest
  testpaths `tests`, coverage source `src`, mypy strict-by-default
  `disallow_untyped_defs = true`). `.pre-commit-config.yaml` and
  `LICENSE` copied from Day 37 (MIT, Copyright (c) 2026 Victor).
- **Lint/type:** `black --check` + `ruff check` clean; `mypy src tests`
  run **from inside the day folder** clean (AGENTS.md tooling note).
- **Tests/coverage:** pytest green; gate `pytest tests/ -q --cov=src
  --cov-report=term-missing --cov-fail-under=30` (30 = current CI floor in
  `.github/workflows/ci.yml`; floor not raised for one day, but coverage
  materially below ~70% must be explained in `test_report.md` — Day 37
  measured 82.57%, `app.py` smoke-tested-not-pytest-covered being the
  expected largest uncovered share). Coverage is recorded as **ONE final
  figure** everywhere it is quoted. No fixed pytest count target; every
  §8 item that can be a test is a test, including: leakage deny-list
  absent from the feature matrix and `PID`/`Order` absent from every
  committed data file; schema partition complete/disjoint; name mapping
  unique; structural-NA → `"None"` (not imputed) and `Lot Frontage`
  median imputation fit on training data only (fit-on-train/transform-
  test values differ from full-sample median on a constructed case);
  band assignment edges ($99,999/$100,000/$300,000 boundaries) and band
  counts sum to n; band-metric hand-check on a small constructed frame
  (MAE/RMSE/MAPE/median-APE/bias/within-±10/20% to exact values);
  baselines computed from training fold only; OOF predictions cover every
  primary row exactly once, no NaN predictions, winner-selection rule;
  deterministic refit (same seed → identical predictions on a subsample);
  what-if clamping at/beyond observed bounds and interval arithmetic;
  offline rebuild byte-identical + `data_source.json` untouched; SQL
  parity; chart files exist/non-trivial; smoke import.
- **Notebook:** `nbconvert --execute` 0 errors.
- **Streamlit smoke:** fresh port ≥ 8502, HTTP 200 on `/` and
  `/_stcore/health`, real screenshot < 1 MB, server killed, port free.
- **Hand validation:** tester recomputes the winner's MAE and median APE
  for one price band independently from `oof_predictions.csv` (and the
  median baseline's overall MAE), records inputs/result/diff in
  `data/README.md`.
- **Orchestrator validate 11/11, designed to need no exemption.**
  Verified in `agents/orchestrator.py` `validate()`: (1) README > 500 B,
  no placeholder token; (2) `data/README.md` > 200 B; (3) ≥ 2 chart PNGs
  (5 planned); (4) insights filled, no placeholder token; (5) ≥ 1 test
  file (8 planned); (6) all `requirements.txt` lines `==`-pinned;
  (7) `.gitignore` free of broad `data/` excludes (exact-path source
  download only); (8) no secret-shaped strings in text files; (9) data
  size — walks `data/` with `rglob` **without honouring `.gitignore`**,
  every file ≤ 1,000,000 B and total ≤ 5,000,000 B, exemptions hard-coded
  for Days 4/6/28/31/32 only (no Day 38 entry, none requested): the slim
  extract (< 1 MB asserted) + processed CSVs are designed at ≈ 1.4 MB
  total, and the git-ignored source download must be **deleted from
  disk before validate** (it would also reintroduce `PID`); (10)
  `screenshots/dashboard.png` exists; (11) pytest passes in the day venv
  run from the day folder.
- **Publisher frozen-tree check** immediately before staging (every file
  README/`data/README.md`/insights reference exists on disk; source
  download absent; tree exactly §5) + live GitHub page render check
  after push.

## 8. Success checklist

- [ ] 1. Anchors asserted (§3); committed `data/` every file < 1 MB,
      total < 5 MB; slim extract committed without `Order`/`PID`;
      source download git-ignored by exact path **and deleted before
      validate**; `data_source.json` records URLs, dates, source + slim
      SHA-256/bytes/rows, `synthetic: false`; licence wording (§3) in
      README, `data/README.md`, notebook, dashboard; no CC claim.
- [ ] 2. Primary population n = 2,925 (all sale conditions minus 5
      `Gr Liv Area > 4000` outliers, reported in
      `excluded_outliers.csv`); fixed bands with re-asserted counts;
      no price-trimming or residual-based removal.
- [ ] 3. Leakage deny-list enforced and tested (`Order`, `PID`,
      `SalePrice`, `Sale Type`, `Sale Condition`, `Mo Sold`, `Yr Sold`,
      `Misc Val` never features; `PID` in no committed file);
      preprocessing fit on training folds only inside sklearn pipelines;
      structural NA as `"None"` category; schema partition asserted.
- [ ] 4. Primary protocol exactly §4.3–4.4: 5-fold shuffled seed-42 OOF,
      median + $/sq-ft baselines per training fold, Ridge/RF/HGB log1p
      candidates with frozen hyperparameters, raw-HGB comparator excluded
      from winner selection, no tuning, no holdout, winner by OOF MAE.
- [ ] 5. Headline error-by-band table for all 6 models × 5 bands with
      n/share/median/MAE/RMSE/MAPE/median-APE/bias/bias-%/within-±10/20%,
      regression-to-the-mean warning attached; overall comparison with
      R²/RMSLE; every number traces to a committed CSV.
- [ ] 6. Residual + subgroup diagnostics (sale condition, year sold) and
      permutation importance (split-based, MAE-increase $, not causal)
      per §4.6; sensitivities exactly §4.3 (temporal, neighbourhood-
      grouped, Normal-only, include-outliers) in `sensitivity_results.csv`.
- [ ] 7. Charts 01–05 per §6 with units, source note, caveat captions,
      band n; notebook §6.1 order with caveat first, nbconvert 0 errors;
      SQL Q1–Q6 parity with pandas; no Power BI artefacts.
- [ ] 8. Dashboard tabs + caveat banner per §6.2; what-if estimator
      exactly §6.3 (10 bounded/clamped inputs, defaults labelled, fixed
      features listed, predicted-band error + ratio interval, historical
      labelling); real screenshot via smoke gate (port ≥ 8502, HTTP 200 +
      health, < 1 MB, killed, port free).
- [ ] 9. black/ruff/mypy clean (mypy from day folder); pytest green,
      coverage ≥ 30 gate, one coverage figure quoted consistently;
      offline rebuild byte-identical with `data_source.json` untouched;
      deterministic seeds throughout.
- [ ] 10. Caveats (§8.1) present in substance in README (above first
      chart), dashboard banner + methods tab, insights summary,
      notebook and `docs/methods_and_caveats.md`; one band metric
      hand-validated and recorded in `data/README.md`.
- [ ] 11. Orchestrator `validate` 11/11 with no exemption; publisher
      frozen-tree check passes; root README sector "Housing" / Phase 3,
      planned range 39–60 (§9); live GitHub page renders (publisher).

### 8.1 Caveats wording requirements (must appear, in substance)

1. Historical single-city sample: Ames, Iowa sales 2006–2010 incl. the
   housing crisis; 2010 partial year. Not a valuation/appraisal/listing/
   lending/tax assessment; nominal period dollars; no inflation
   adjustment; no prediction is a current price.
2. Error by band is the headline; a single overall R²/MAE hides
   tier-specific error. Banding by actual price mechanically over-predicts
   the bottom band and under-predicts the top (regression to the mean) —
   compare models on identical bands; no "bias against a tier" claim from
   band bias alone.
3. $ vs %: dollar MAE rises with price band even at constant % error;
   MAPE is asymmetric and inflates at low prices (paired with median APE);
   RMSE is dominated by large high-price errors.
4. Random-fold OOF flatters generalisation: same-neighbourhood homes sit
   in train and test (spatial leakage) and the market path is shared;
   temporal and neighbourhood-grouped sensitivities are the harder,
   more honest errors.
5. Log-target back-transform estimates a median-like quantity and can
   understate the mean; no smearing correction; judge from band bias.
6. Features are assessor records incl. subjective quality ratings from
   the assessing office; transaction-only fields (sale type/condition,
   timing, misc value) are excluded by design, so the model prices a
   property, not a transaction. Non-Normal sales (Partial/Family/Abnorml…)
   are in the headline population; Normal-only sensitivity shown.
7. Permutation importance is model reliance on a held-out split, not
   causation; correlated/part-whole features share importance; Ridge
   coefficients are not interpreted.
8. What-if estimates hold all non-input features at sample median/mode
   defaults inside observed Ames ranges; unusual combinations are
   unvalidated; the interval is a historical OOF ratio interval, not a
   confidence interval; no address-level valuation is implied.
9. Licence: freely-available-with-attribution basis only, no CC/public-
   domain claim, no endorsement, identifiers dropped from the committed
   extract (§3 wording).

## 9. Root docs + staging (publisher, staging only — parent pushes)

Root README: Day 38 row Done with date, sector **Housing**, planned range
updated to 39–60, headline paragraph built from the §6 filled
placeholders; CHANGELOG `## <date> — Day 38` above Day 37, preserve all.
Build from the latest local staged copies after verifying currency
against the remote head (local root README may lag the Day 37 push).
Stage the push folder per task spec; day-log append: BUILT, VERIFIED,
STAGED FOR PUSH (not live) until the parent confirms the push. Only the
publisher role touches GitHub staging; no role pushes directly.

**Staging groups awareness (Day 37 browser-route pattern, binaries
first, one commit per group):** 01-charts (5 PNGs), 02-screenshot (1),
03-root-readme (1), 04-root-changelog (1), 05-data provenance
(`data/README.md` + `data/data_source.json`, 2), 06-data-raw (slim
extract, 1), 07-data-processed (10 CSVs), 08-day-root (16: brief, plan,
README, test_report, publisher_handoff, 6 checkpoints, pyproject,
requirements, .gitignore, .pre-commit-config.yaml, LICENSE), 09-docs (1),
10-notebook (1), 11-insights (1), 12-src (9), 13-tests (9) — **58 files
in 13 groups** (56 day files + 2 root), each exactly once, with sizes/md5
in the publisher's `browser-upload-list.txt` and a `publisher_handoff.md`
in the Day 37 format (frozen-tree check, one coverage figure, validate
11/11, headlines, caveats, parent push steps).

## 10. Risks

Licence ambiguity is the day's residual risk (no explicit open licence;
mitigated by attribution, no CC claim, identifier-free slim extract, no
sublicensing — §3/§11 decision 1; the only zero-ambiguity alternative,
UCI CC BY 4.0, is a scope change, not a swap). Slim extract approaching
the 1,000,000 B cap (assert size; if it ever exceeded the cap the fallback
is git-ignore-by-exact-path + fetch-on-run with processed CSVs committed,
reported as a plan deviation — not expected at ≈914 KB). Source download
left on disk reintroducing `PID` and failing the frozen-tree check
(deletion step on every validate/stage checklist). One-hot cardinality
blow-up or unseen categories (dense ≈300 cols asserted; `handle_unknown=
"ignore"`). RandomForest runtime in pipeline/CI (bounded fits, §4.4;
permutation importance is split-based with `n_jobs=-1`, §4.6). Metric
over-interpretation in prose (§8.1 checklist at review; regression-to-
the-mean and not-an-appraisal wording above every result). Byte-identical
offline rebuild (seeds, sorted rows, fixed formatting, no timestamps in
processed CSVs; RF determinism under `n_jobs=-1` verified by the
deterministic-refit test). Anchor drift if JSE ever revises the file
(hash assert fails loudly, report — never force).

## 11. Planner decisions on brief §11 + differences from brief

1. **Raw file: commit a slimmed extract, not the verbatim raw, and do
   not git-ignore the data.** `data/raw/ames_housing_slim.txt` = all
   2,930 rows in source order, tab-delimited, every column except `Order`
   and `PID`, values otherwise verbatim (≈914 KB < 1 MB cap; committed
   `data/` ≈ 1.4 MB < 5 MB; `.gitignore` excludes only the exact-path
   transient source download, never `data/` generally). Justification:
   the portfolio data rule commits small raw data as the provenance
   record and offline reproducibility needs the feature data in-tree
   (processed predictions alone cannot refit the what-if model); but
   committing the verbatim file would commit `PID` — a parcel identifier
   the brief itself requires dropping from committed outputs — for zero
   analytical gain. Slimming costs exact byte-identity with the source,
   which is preserved as provenance instead: source URL/bytes/SHA-256
   and slim bytes/SHA-256 both recorded in `data/data_source.json`, the
   transformation is deterministic and documented, and live mode
   re-verifies the source hash before slimming. Licence risk is
   essentially unchanged by slimming (it is still a redistribution of
   freely-available-with-attribution data), so the §3 wording, no-CC
   claim and no-sublicense rules carry the mitigation; the
   `DataDocumentation.txt` is linked and hash-recorded but **not**
   committed, to avoid redistributing more than the analysis needs.
2. **Headline population: all sale conditions minus the 5 documented
   `Gr Liv Area > 4000` outliers (n = 2,925)** — brief recommendation
   adopted. The sample stays the documented population; Normal-only is a
   sensitivity + subgroup diagnostic, not the headline, so no population
   change needs stating everywhere.
3. **Encoding: one-hot every categorical** (nominal and ordinal); no
   ordinal score mapping (avoids invented equal-spacing on quality
   scales), no target encoding. **Part-whole columns kept** for all
   models on one identical feature matrix; Ridge regularisation handles
   collinearity, coefficients not interpreted. **Age rule:** fixed 2010
   reference — `house_age_2010`/`years_since_remod_2010` replace the raw
   year columns (§4.2), so no `Yr Sold`-derived age can leak sale timing
   and the calculator converts its year-built input deterministically.
4. **Model set: median + $/sq-ft baselines, Ridge/RF/HGB on log1p, plus
   raw-target HGB as a non-selectable comparator; no hyperparameter
   tuning at all** (fixed a priori specs, §4.4 — tuning on OOF would leak
   the evaluation), **no separate holdout** (5-fold OOF is the primary
   and only headline evaluation), **no smearing correction** (bias shown
   honestly in the band table instead of corrected away silently).
5. **Sensitivity set FIXED:** temporal 2010 split, neighbourhood
   `GroupKFold`, Normal-only (subgroup + refit), include-outliers refit.
   `Misc Val` in/out is **out** (the exclusion rationale is strong and an
   in-model variant would invite exactly the target-adjacent reading the
   day teaches against); quantile bands are **out** (fixed bands are the
   pre-registered headline; predicted-price bands serve the calculator).
6. **Calculator + charts + tree FIXED:** 10 bounded/clamped inputs with
   median/mode defaults, fixed-features disclosure, predicted-band error
   context and empirical ratio interval (§6.3); 5 charts (§6); 56-file
   tree (§5) mirroring Day 37 structure with ML modules
   (`features`/`model`/`diagnostics`); SQL Q1–Q6 included, Power BI
   omitted (§5.1); coverage gate `--cov-fail-under=30` (CI floor) with
   ONE final figure quoted everywhere.

Differences from brief beyond §11: slimmed-not-verbatim raw extract and
uncommitted documentation file (decision 1); four derived features added
(§4.2); permutation importance made split-based through the full pipeline
on original columns (§4.6); predicted-band summary added for calculator
context (§4.7); sector label fixed to root README "Housing" / Phase 3.
Everything else follows the brief verbatim.
