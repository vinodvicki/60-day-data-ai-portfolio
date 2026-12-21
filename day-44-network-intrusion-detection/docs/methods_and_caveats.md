# Methods and caveats — Day 44 Network Intrusion Detection

## Data and licence

RT-IoT2022, UCI Machine Learning Repository id 942, CC BY 4.0
(verified on the dataset page 2026-12-21). Citation: S., B. &
Nagapadma, R. (2023). RT-IoT2022 [Dataset]. UCI Machine Learning
Repository. https://doi.org/10.24432/C5P338. Downloaded CSV:
123,117 rows × 85 columns, 43,441,554 bytes, SHA-256 recorded in
`data/data_source.json`. Committed extract drops `id`,
`id.orig_p`, `id.resp_p` and rounds floats to 6 dp (changes stated
for CC BY). The UCI page lists an "Amazon-Alexa 86,842" normal
pattern absent from the file and counts that do not sum to the
file size; the hashed file is authoritative here.

Rejected alternatives (research_brief.md): UNSW-NB15
(academic-only terms, no redistribution grant, official download
not reliably accessible, mirrors documented with swapped
train/test names), CICIDS2017 (vague licence, identifier/timestamp
leakage, day-confounded attacks), NSL-KDD (official download
withdrawn; 1998 traffic), KDD Cup 1999 (CC BY but ~78% redundant
records). No mirror or synthetic substitute was used.

## Protocol (pre-registered in plan.md, one amendment)

Deny-list `id`/ports; drop conflicting-label feature-vector groups
whole (10 groups, 611 rows); exact-dedup to 18,262 distinct
patterns, retaining duplicate multiplicity; stratified-by-category
60/20/20 split of patterns (seed 44: 10,956/3,651/3,655);
preprocessing (median impute, scaling for logistic, one-hot
proto/service) fit on train only inside pipelines; models =
prevalence, 6-feature simple logistic, class-weighted logistic,
HistGradientBoosting, RandomForest; winner by validation PR-AUC
(tie-break Brier); threshold = lowest with validation FPR ≤ 1%;
test scored once. Amendment (plan.md §9): primary population is
distinct patterns because 85.1% of flows are exact duplicates;
row-weighted metrics published as sensitivity. Extract parts are
8,000-row gzip chunks (<1 MB each).

## What the metrics do and do not mean

Pattern-weighted precision/recall/FPR treat each distinct flow
shape once; row-weighted numbers weight by how often the shape
occurred. Neither estimates a real network: attack flow share is
89.8% (inverted), normal traffic is three device patterns, attacks
are single tool runs, and near-duplicate (non-identical) flows from
one run can straddle splits because no timestamp/session field
exists. Leave-one-category-out sensitivities are the only
generalisation evidence, and only for categories with ≥500
patterns. Prevalence scenarios transport test sensitivity/FPR
arithmetically; they are scenarios, not forecasts. Calibration
(ECE 0.0032) is within-benchmark only. Permutation importance
identifies model reliance (`flow_iat.min`), not causal attack
signatures.

## Reproducibility

`python src/data_pipeline.py` re-fetches, rewrites the extract and
provenance, rebuilds processed CSVs from the rounded extract, and
deletes the raw cache. `--offline` rebuilds processed CSVs from
the committed extract byte-identically without touching
`data_source.json`. Seeds fixed (44); permutation importance uses a
stratified 8,000-row validation subsample, 5 repeats.
