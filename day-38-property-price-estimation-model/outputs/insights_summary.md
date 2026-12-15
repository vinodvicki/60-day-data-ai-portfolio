# Day 38 — Insights Summary: Property Price Estimation Model

> Historical sample: homes sold in Ames, Iowa, 2006–2010 (including the
> housing-crisis period; 2010 is a partial year), prices in nominal
> dollars of that period. This is a retrospective modelling exercise —
> **not a valuation, appraisal, listing-price recommendation, or
> lending/tax assessment** for any current property. No prediction here
> is a 2026 price; nothing is inflation-adjusted. Every number below
> traces to a committed CSV in `data/processed/`.

## Finding 1 — A regularised linear model beat the tree models, and both baselines by a wide margin

On 5-fold out-of-fold predictions (n = 2,925), Ridge on
`log1p(SalePrice)` had MAE **$13,044**, median APE **5.4%**, MAPE
**8.0%**, RMSE **$19,455**, R² **0.939** and **93.5%** of predictions
within ±20% of actual (`model_comparison.csv`). HistGradientBoosting
(log) was second ($13,687 MAE), RandomForest third ($15,663), while
the median baseline ($55,737) and $/sq-ft baseline ($38,430) were not
close. With ~300 one-hot columns, assessor quality ratings and strong
part-whole collinearity, shrinkage on a log target generalised better
than 300 trees — and RandomForest's top-band error was the worst of
the three primaries (≥$300k MAE $46,756, bias −$43,489;
`error_by_band.csv`), the classic tree inability to extrapolate to
expensive homes.

## Finding 2 — Percentage error is worst where homes are cheapest; dollar error is worst where they are dearest

Winner error by fixed price band (`error_by_band.csv`): <$100k
(n = 237) MAE $12,858 but median APE **10.3%** and only 72.2% within
±20%; $100k–<$150k (n = 1,016) MAE $9,149, median APE 5.2%;
$150k–<$200k (n = 798) MAE $11,185, median APE **4.8%**;
$200k–<$300k (n = 638) MAE $16,098, median APE 5.0%; ≥$300k (n = 236)
MAE **$28,034**, median APE 5.4%. Bias runs +$8,688 in the bottom band
to −$11,156 in the top — partly regression to the mean from banding
by actual price, so the honest reading is comparative: every model
shows the same pattern, and Ridge's is the smallest. A single overall
MAE/R² would hide the fact that the model is roughly twice as
unreliable in percentage terms for sub-$100k homes as for the middle
bands. The log target earned its keep at the extremes (HGB log vs raw
MAE: <$100k $14,802 vs $15,164; ≥$300k $31,759 vs $32,253) while
costing a little in the middle.

## Finding 3 — Random folds flatter the error; sale condition matters more than the headline suggests

Harder generalisation (`sensitivity_results.csv`): training on
2006–2009 and testing on 2010 (n = 341, partial year) gives MAE
**$14,492**; neighbourhood-grouped folds give **$14,736** — both
11–13% worse than the $13,044 random-fold OOF figure, because random
folds share neighbourhoods and the market path between train and test.
Refitting on Normal sales only drops MAE to **$11,187** (n = 2,412),
and subgroup diagnostics show why (`subgroup_error.csv`): Normal
median APE 5.1% vs Abnorml 11.8%, Alloca 9.8%, Family 9.4%. Including
the 5 documented >4,000 sq ft outliers pushes RMSE from $19,455 to
$37,020. Permutation importance (held-out split, reliance not
causation; `permutation_importance.csv`) ranks overall quality
(+$7,088 MAE when permuted), living area (+$5,228), house age
(+$4,829), total sq ft (+$3,480) and overall condition (+$2,855)
first — assessor judgement is doing real work in this model, which
any reuse must state.

## Recommendation

Use this model class (log-target Ridge on assessor features) only as a
**band-aware screening estimate with its error attached**: quote the
predicted band's historical MAE/median APE and ratio interval next to
every estimate (as the dashboard does), treat sub-$100k estimates as
roughly ±10% median-error rather than ±5%, and never present a point
estimate for a current property. Before any real-world reuse, the
binding work is not tuning — it is fresh local data, a temporal
validation design, and a decision on how non-Normal (non-market) sales
are handled, since they carry double the percentage error.
