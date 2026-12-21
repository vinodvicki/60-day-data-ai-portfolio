# Data provenance — Day 44 Network Intrusion Detection

## Source

RT-IoT2022 (UCI Machine Learning Repository, id 942), fetched live
2026-12-21 from https://archive.ics.uci.edu/static/public/942/data.csv
(HTTP 200, 43,441,554 bytes, 123,117 rows × 85 columns, SHA-256 in
`data_source.json`). `synthetic: false`. No API key or account.

## Licence / attribution

CC BY 4.0, verified on https://archive.ics.uci.edu/dataset/942/rt-iot2022
on 2026-12-21. Attribution: S., B. & Nagapadma, R. (2023).
RT-IoT2022 [Dataset]. UCI Machine Learning Repository.
https://doi.org/10.24432/C5P338. Changes made: `id`, `id.orig_p`,
`id.resp_p` dropped; floats rounded to 6 decimal places; rows kept
in original order across extract parts (`source_row` = row
position). The UCI page's class counts (incl. an "Amazon-Alexa"
pattern) do not match the file; the hashed file governs.

## Files

- `raw/rt_iot2022_extract_part1.csv.gz` … `part16.csv.gz` — slim
  extract, 8,000 rows per part, each <1 MB. Raw download cache
  (`raw/cache_rt_iot2022.csv`, git-ignored) is deleted after each
  live build and regenerable via `python src/data_pipeline.py`.
- `processed/` — split_summary, feature_summary, model_metrics,
  threshold_sweep, calibration_bins, category_metrics,
  sensitivity_metrics, prevalence_scenarios,
  permutation_importance, validation_predictions,
  test_predictions, error_cases (all CSV, each <1 MB).
  `--offline` rebuilds them byte-identically from the extract.

## Cleaning counts

123,117 rows in → 611 conflicting-label rows dropped (10 groups)
→ 104,244 exact duplicates collapsed → 18,262 distinct patterns
representing 122,506 flows (normal patterns 11,952, attack
patterns 6,310). Split (patterns): train 10,956 / validation
3,651 / test 3,655, stratified by category, seed 44.

## Manual validation (one metric, by hand)

Recorded in `test_report.md` by the tester from committed CSVs:
test precision/recall/FPR recomputed from `test_predictions.csv`
counts and compared with `model_metrics.csv`.
