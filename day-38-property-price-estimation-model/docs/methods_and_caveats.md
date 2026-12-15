# Day 38 — Methods and Caveats

Historical sample: homes sold in Ames, Iowa, 2006–2010 (including the
housing-crisis period; 2010 is a partial year), prices in nominal
dollars of that period. This is a retrospective modelling exercise —
**not a valuation, appraisal, listing-price recommendation, or
lending/tax assessment** for any current property. No prediction here
is a 2026 price; nothing is inflation-adjusted.

## Protocol (frozen in `plan.md` §4 before modelling)

**Population and bands.** All sale conditions minus the 5 documented
outliers with `Gr Liv Area > 4000` (De Cock's recommendation) →
primary n = 2,925 of 2,930. The 5 excluded rows are in
`data/processed/excluded_outliers.csv`; no price-trimming and no
residual-based removal. Fixed price bands by actual `SalePrice`
(pre-registered, evaluation strata only, never a feature): <$100k
(n = 237), $100k–<$150k (1,016), $150k–<$200k (798), $200k–<$300k
(638), ≥$300k (236). Full-sample counts were 237/1,016/801/638/238.

**Features and leakage.** Deny-list, asserted in code and tests:
`Order`, `PID` (absent from the committed slim extract), `SalePrice`
(target), `Sale Type`, `Sale Condition`, `Mo Sold`, `Yr Sold`,
`Misc Val` — transaction-only or target-adjacent columns, retained
only for subgroup diagnostics and sensitivities. 74 raw feature
columns − 2 replaced year columns + 4 derived = **76 model features**:
`house_age_2010 = clip(2010 − Year Built, 0, …)`,
`years_since_remod_2010 = clip(2010 − Year Remod/Add, 0, …)` (fixed
2010 reference, so no sale-timing leakage), `total_bathrooms`, and
`total_sf`. `Overall Qual`/`Overall Cond` (1–10) and discrete counts
are numeric; every categorical (nominal and ordinal alike) is one-hot
encoded with `handle_unknown="ignore"` — no ordinal score mapping, no
target encoding, one identical feature matrix for every model.
Structural absence (no pool, alley, garage, …; 15 columns) is encoded
as the `"None"` category, never imputed away; other categorical NA
becomes `"Missing"` (1 cell); `Mas Vnr Area` NA → 0; remaining numeric
NA (chiefly `Lot Frontage`, 490; `Garage Yr Blt`, 160 after setting
the one post-2010 value missing) is training-fold median imputed with
an indicator. All preprocessing is fit on training folds only inside
sklearn pipelines. Part-whole collinearity (living area vs floor
components, `total_sf`/`total_bathrooms` vs theirs) is kept for all
models; Ridge regularisation handles it and Ridge coefficients are not
interpreted individually. Assessor quality ratings are legitimate
pre-sale features but subjective judgements from the assessing office;
the model does not use "only physical facts".

**Validation and models.** Primary evaluation is 5-fold
cross-validation, shuffled, `random_state=42`, out-of-fold predictions
for all 2,925 primary rows. No separate holdout; the calculator model
is refit on all 2,925 rows and its in-sample fit is never reported as
performance. Winner selection was pre-registered: lowest overall OOF
MAE among the three log-target models, tie-break lower median APE,
then simpler model (Ridge → RandomForest → HistGradientBoosting).
Baselines, computed per training fold: training-fold median price, and
training-fold median $/sq ft × living area. Models, hyperparameters
fixed a priori, no tuning on OOF metrics: Ridge(α=10),
RandomForest(300 trees, min_samples_leaf=2, max_features="sqrt"),
HistGradientBoosting(lr=0.05, 500 iterations, 31 leaves,
min_samples_leaf=20, l2=0.1, no early stopping) — all on
`log1p(SalePrice)` via `TransformedTargetRegressor` — plus an
identical raw-dollar HGB as a diagnostic comparator excluded from
winner selection. No smearing/bias correction.

**Metrics.** Per band and overall, per model: n, share, median actual
price, MAE, RMSE, MAPE, median APE, bias (mean predicted − actual),
bias %, % within ±10%/±20%; overall also R² and RMSLE. All metrics
are computed after back-transform in dollars/percent; RMSLE is the
one log-space metric and is labelled. Money is nominal 2006–2010 USD.

**Diagnostics.** Winner OOF residuals; subgroup error by sale
condition and year sold (small groups — AdjLand n = 12, Alloca
n = 24 — flagged unstable); permutation importance from the winner
family refit on a fixed 80% split (seed 42, stratified by band),
measured on the held-out 20% by permuting each original feature
through the full pipeline (`n_repeats=5`, MAE increase in dollars).
Sensitivities: temporal split (train ≤2009, test 2010), neighbourhood
`GroupKFold`, Normal-only refit, include-outliers refit.
Predicted-band summary (same edges on predicted price, with
actual/predicted ratio percentiles) provides the calculator's error
context.

## Caveats

1. Historical single-city sample: Ames, Iowa sales 2006–2010 including
   the housing crisis; 2010 is a partial year. Not a
   valuation/appraisal/listing/lending/tax assessment; nominal period
   dollars; no inflation adjustment; no prediction is a current price.
2. Error by band is the headline; a single overall R²/MAE hides
   tier-specific error. Banding by actual price mechanically
   over-predicts the bottom band and under-predicts the top
   (regression to the mean) — compare models on identical bands; no
   "bias against a tier" claim from band bias alone.
3. $ vs %: dollar MAE rises with price band even at constant % error;
   MAPE is asymmetric and inflates at low prices (paired with median
   APE); RMSE is dominated by large high-price errors.
4. Random-fold OOF flatters generalisation: same-neighbourhood homes
   sit in train and test (spatial leakage) and the market path is
   shared; temporal and neighbourhood-grouped sensitivities are the
   harder, more honest errors (MAE $14,492 and $14,736 vs $13,044).
5. Log-target back-transform estimates a median-like quantity and can
   understate the mean; no smearing correction; judge from band bias.
6. Features are assessor records including subjective quality ratings
   from the assessing office; transaction-only fields are excluded by
   design, so the model prices a property, not a transaction.
   Non-Normal sales (Partial/Family/Abnorml/…) are in the headline
   population; the Normal-only sensitivity is shown.
7. Permutation importance is model reliance on a held-out split, not
   causation; correlated/part-whole features share importance; Ridge
   coefficients are not interpreted.
8. What-if estimates hold all non-input features at sample median/mode
   defaults inside observed Ames ranges; unusual combinations are
   unvalidated; the interval is a historical OOF ratio interval, not a
   confidence interval; no address-level valuation is implied.
9. Licence: freely-available-with-attribution basis only, no
   CC/public-domain claim, no endorsement, identifiers dropped from
   the committed extract (exact wording in `data/README.md`).

## Reproducibility

`python src/data_pipeline.py` fetches the source once, verifies
bytes/SHA-256/anchors, writes the slim extract, deletes the source
download and rebuilds all processed CSVs. `--offline`/`--use-cache`
rebuilds byte-identically from the committed slim extract with no
network and without touching `data/data_source.json`. Seeds are 42
throughout; dependencies are pinned in `requirements.txt`.
