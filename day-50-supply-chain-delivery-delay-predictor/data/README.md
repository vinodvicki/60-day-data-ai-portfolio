# Data provenance — Day 50

## Source

Cargo 2000 Freight Tracking and Tracing, UCI Machine Learning
Repository dataset 382 (Andreas Metzger, 2015), DOI
10.24432/C5559K, licence **CC BY 4.0**. Downloaded 2026-12-27 from
`https://archive.ics.uci.edu/static/public/382/cargo+2000+freight+tracking+and+tracing.zip`
(zip 1,145,363 B) containing `c2k_data_comma.csv` (1,145,229 B,
SHA-256 `da40666b12f4a5465a885f3df91d67cd7a1f20946a0ef07e62e9d35b3687984a`).
3,942 process instances × 98 columns after dropping one trailing
blank row; missing values are `?` (absent legs/segments).
Attribution: Metzger / UCI; changes: none to raw values.

Rejected candidates (licence/access gates, see
`../research_brief.md`): DataCo Mendeley V5 (CC BY 4.0 verified,
file host HTTP 403), Olist (CC BY-NC-SA, Kaggle-gated), LaDe
(CC BY-NC).

## Commit rule

Plain CSV exceeds the 1 MB/file rule, so raw data is committed as
`raw/c2k_data_comma.csv.gz` (deterministic gzip, mtime=0;
decompresses byte-identically to the UCI CSV — verified in
`tests/test_pipeline.py`). `.gitignore` does not exclude `data/`.
`python -m src.data_pipeline --offline` rebuilds all 14 processed
tables from the committed gzip with no network and never modifies
`data_source.json`; online mode re-fetches and rewrites provenance.

## Processed tables (14)

`class_and_route_summary`, `data_quality`, `split_summary`,
`cv_summary`, `model_metrics`, `model_meta`, `threshold_sweep`,
`alert_budget`, `calibration_bins`, `per_segment_performance`,
`permutation_importance`, `priority_list`,
`validation_predictions`, `test_predictions`. Floats 6 dp;
score-bearing tables 10 dp (Day 49 tie lesson).

## Manual validation (one metric, by hand)

Precision@10% on test: top 79 of 789 scores contain 59 late
shipments → 59/79 = 0.746835…, matching `alert_budget.csv`
(0.746835). Test PR-AUC recomputed from committed
`test_predictions.csv` scores: 0.563811 vs `model_metrics.csv`
0.563811. Prevalence 1,105/3,942 = 0.280315 exact.

## Versions

Python 3.12.3; pinned deps in `../requirements.txt` (Day 49 pins
verbatim, no new dependency).
