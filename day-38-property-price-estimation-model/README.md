# Day 38 — Property Price Estimation Model

**Sector:** Housing · **Phase 3 — Domain analytics + risk (Days 31–45)**

> **Historical sample: homes sold in Ames, Iowa, 2006–2010 (including the
> housing-crisis period; 2010 is a partial year), prices in nominal
> dollars of that period. This is a retrospective modelling exercise —
> not a valuation, appraisal, listing-price recommendation, or
> lending/tax assessment for any current property. No prediction here is
> a 2026 price; nothing is inflation-adjusted.**

**Business question:** for a residential property with known physical,
quality and neighbourhood features, how accurately can a regression
model estimate its sale price — and does the error (size, percentage,
direction) differ systematically between low-, mid- and high-price
properties? The headline deliverable is **error by price band**, not a
single R².

## Headline findings

On 5-fold out-of-fold predictions (n = 2,925 Ames sales, 2006–2010,
all sale conditions minus the 5 documented `Gr Liv Area > 4000`
outliers), the best model was **Ridge on `log1p(SalePrice)`** with
**MAE $13,044**, median APE **5.4%**, and **93.5%** of predictions
within ±20% of actual — vs $55,737 MAE for the median-price baseline
and $38,430 for the $/sq-ft baseline. HistGradientBoosting (log) was
second at $13,687 MAE; RandomForest was third at $15,663.

Error by price band (Ridge winner): MAE rose from **$12,858**
(<$100k, n = 237) to **$28,034** (≥$300k, n = 236), while median APE
was **10.3%** vs **5.4%** — the cheapest homes carry roughly double
the percentage error of the most expensive. Bias was **+$8,688** in
the bottom band and **−$11,156** in the top band (regression to the
mean — see the warning under the table). The $100k–<$200k middle is
where the model is most trustworthy in percentage terms (median APE
5.2% and 4.8%).

Log-target vs raw-target HistGradientBoosting: overall MAE $13,687 vs
$13,707 — nearly identical overall, but by band the log target helped
at the extremes (<$100k: $14,802 vs $15,164; ≥$300k: $31,759 vs
$32,253) and hurt slightly in the $100k–<$200k middle. The raw target
had the better overall median APE (5.4% vs 5.6%).

Hardest generalisation: temporal 2010 test MAE **$14,492** (train
2006–2009, test 2010, n = 341 partial year) and neighbourhood-grouped
MAE **$14,736** vs $13,044 random-fold OOF — random folds flatter the
error by roughly 11–13%.

Most-relied-on features (permutation importance on a held-out 20%
split, not causal): overall quality (MAE +$7,088 when permuted),
above-ground living area (+$5,228), house age at 2010 (+$4,829),
total square feet (+$3,480) and overall condition (+$2,855).

## Error by price band (headline table, winner)

| Band (by actual price) | n | Median actual | MAE | Median APE | Bias | Within ±20% |
|---|---:|---:|---:|---:|---:|---:|
| <$100k | 237 | $84,500 | $12,858 | 10.3% | +$8,688 | 72.2% |
| $100k–<$150k | 1,016 | $129,900 | $9,149 | 5.2% | +$120 | 94.8% |
| $150k–<$200k | 798 | $172,950 | $11,185 | 4.8% | +$677 | 96.7% |
| $200k–<$300k | 638 | $234,375 | $16,098 | 5.0% | −$2,950 | 95.6% |
| ≥$300k | 236 | $350,000 | $28,034 | 5.4% | −$11,156 | 92.8% |

> **Regression-to-the-mean warning:** banding by actual price
> mechanically produces over-prediction in the bottom band and
> under-prediction in the top band. Compare models on the same bands;
> never claim the model is "biased against" a tier from band bias
> alone. Dollar MAE rises with band even at constant % error — judge
> cross-band fairness on % metrics, money impact on $ metrics. Full
> 6-model × 5-band table: `data/processed/error_by_band.csv`.

![Error by price band](outputs/charts/03_error_by_price_band.png)

![Actual vs predicted, out-of-fold](outputs/charts/02_actual_vs_predicted_oof.png)

![Sale-price distribution and fixed bands](outputs/charts/01_price_distribution_bands.png)

![Residuals vs actual price](outputs/charts/04_residuals_vs_actual_price.png)

![Permutation importance](outputs/charts/05_permutation_importance.png)

## Dashboard

![Dashboard](screenshots/dashboard.png)

Five tabs (Overview, Error by band, Diagnostics, What-if estimator,
Methods & caveats), caveat banner on every tab. The what-if estimator
takes 10 bounded inputs clamped to the observed Ames ranges, holds all
other features at sample median/mode defaults (listed in an expander),
and shows the estimate with its predicted band's historical OOF error
and an empirical actual/predicted ratio interval — not a confidence
interval. At the median/mode defaults (NAmes, quality 6, 1,441 sq ft,
built 1973) the estimate is **$159,770** (2006–2010 nominal $),
predicted band $150k–<$200k, ratio interval $144,019–$173,930.

## Method in brief

Frozen protocol (`plan.md` §4, `docs/methods_and_caveats.md`): leakage
deny-list (`Order`, `PID`, `SalePrice`, `Sale Type`, `Sale Condition`,
`Mo Sold`, `Yr Sold`, `Misc Val` never features); 76 features
(4 derived: house age and years since remodel at a fixed 2010
reference, total bathrooms, total sq ft); structural NA as a `"None"`
category; training-fold median imputation; one-hot every categorical;
5-fold shuffled seed-42 OOF evaluation; median + $/sq-ft baselines;
Ridge (α=10), RandomForest (300 trees) and HistGradientBoosting on
`log1p(SalePrice)` with fixed hyperparameters, raw-target HGB as a
non-selectable comparator; no tuning, no holdout, no smearing
correction. `expm1` back-transform estimates a median-like quantity
and can understate the mean — the band bias table shows the effect.

Sensitivities: Normal-only refit MAE $11,187 (n = 2,412; non-Normal
sales are harder — Abnorml subgroup median APE 11.8% vs Normal 5.1%);
including the 5 outliers MAE $14,925 and RMSE $37,020 vs $19,455
headline, which is why De Cock's exclusion matters.

## Data and licence

Source: Ames Housing data, Ames (Iowa) Assessor's Office, compiled by
Dean De Cock (2011), *Journal of Statistics Education* 19(3), via
jse.amstat.org. The Journal of Statistics Education data archive
requires contributors to make data freely available to all; no Creative
Commons or public-domain licence is stated for this dataset, and none
is claimed here. No endorsement by JSE, the ASA, Dean De Cock or the
Ames Assessor's Office is implied. The committed extract drops the
`Order` and `PID` identifier columns (see `data/README.md`).

## How to run

```bash
python -m venv .venv && .venv/bin/pip install -r requirements.txt
.venv/bin/python src/data_pipeline.py --offline   # rebuild CSVs from slim extract
.venv/bin/python src/data_pipeline.py             # live fetch once, then rebuild
.venv/bin/python src/make_charts.py
.venv/bin/streamlit run src/app.py
.venv/bin/python -m pytest tests/ -q --cov=src --cov-fail-under=30
```

Tests: 32 passed, coverage **91.34%** (`--cov=src`, gate 30%).

Notebook (the roadmap deliverable — price-prediction notebook with
error diagnostics): `notebooks/analysis.ipynb`. SQL Q1–Q6 with pandas
twins: `src/sql_queries.py`. Insights: `outputs/insights_summary.md`.
