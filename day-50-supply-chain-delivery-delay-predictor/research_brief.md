# Day 50 — Research brief (Stage 1: Researcher)

Roadmap entry (exact): "DAY 50 | Supply Chain Delivery Delay Predictor —
Problem / analysis: Investigate order features associated with late
deliveries and model delay likelihood. GitHub deliverable: Delivery delay
dashboard and mitigation ideas." Phase core skills (Days 49–51):
time-series sensors, classification, anomaly detection. Suggested data:
UCI predictive maintenance; public logistics datasets. Day 49 already
used UCI AI4I, so Day 50 uses a public logistics dataset.

## Candidate evaluation (licence first, verified 2026-12-27)

| Candidate | Licence (primary record) | Access | Verdict |
|---|---|---|---|
| DataCo SMART SUPPLY CHAIN FOR BIG DATA ANALYSIS (Constante, Silva & Pereira 2019, Mendeley Data V5, DOI 10.17632/8gx2fvg2k6.5) | CC BY 4.0 — verified in the Mendeley public API `data_licence` field (`short_name: CC BY 4.0`) at `https://data.mendeley.com/public-api/datasets/8gx2fvg2k6` | **Blocked**: metadata API returns 200, but the file host (`public-files/.../file_downloaded`, 95,910,149 B CSV, SHA-256 `fa6d022e…aa6`) returns HTTP 403 Forbidden to this client (also with browser UA, referer and session cookies). Kaggle/Hugging Face copies are mirrors — rejected per portfolio rule (no mirror scraping). | Rejected on access gate, not licence. |
| Olist Brazilian E-Commerce (Kaggle) | CC BY-NC-SA 4.0 (non-commercial, share-alike) | Kaggle account-gated | Rejected: NC-SA licence + mirror/account gate. |
| LaDe last-mile delivery (Cainiao, Hugging Face) | CC BY-NC 4.0 (custom non-commercial) | Public | Rejected: NC licence; courier traces, no promised-vs-actual label without heavy derivation. |
| **Cargo 2000 Freight Tracking and Tracing (UCI 382, Metzger 2015, DOI 10.24432/C5559K)** | **CC BY 4.0** (UCI repository licence; page `https://archive.ics.uci.edu/dataset/382/cargo+2000+freight+tracking+and+tracing`) | **Verified**: `https://archive.ics.uci.edu/static/public/382/cargo+2000+freight+tracking+and+tracing.zip` HTTP 200, 1,145,363 B, containing `c2k_data_comma.csv` (1,145,229 B, SHA-256 `da40666b…984`). | **Selected.** Real (not synthetic) anonymised airfreight tracking events. |
| Synthetic generator (seed 42) | n/a | n/a | Not needed — real data passed licence + access gates. |

## Selected dataset facts (verified from UCI API + file)

- 3,942 process instances (shipments), 7,932 transport legs, 56,082
  activities, five months at one forwarding company; sanitised /
  anonymised (airport codes masked to numeric IDs).
- 98 columns: `nr` (instance id), then per leg (incoming `i1`/`i2`/`i3`,
  outgoing `o`): `legid`, planned (`_p`) and effective/actual (`_e`)
  durations in minutes for stages RCS (check-in), DEP_1..3 (departure),
  RCF_1..3 (arrival), DLV (delivery), masked `_place` airport IDs,
  `_hops` (1–3); plus `legs` (incoming legs, 1–3). Missing = `?`
  (absent legs/segments). One trailing blank row. Incoming-leg counts:
  1 leg 1,318; 2 legs 1,258; 3 legs 1,366.

## Label definition (planner to confirm)

**Late delivery = outgoing (final delivery) leg total effective duration
exceeds its total planned duration** (sum over RCS/DEP/RCF/DLV stages
present). Prevalence 1,105 / 3,942 = 28.03%. Summing all legs would
double-count parallel incoming legs. Sensitivity labels (DLV-stage-only
late 29.60%, any-leg late) reported as context, not modelled.

## Leakage audit (headline risk)

Allowed (knowable at booking / route-map creation): planned durations
(`*_p`), `*_hops`, `legs`, masked `*_place` IDs. **Excluded
(post-outcome)**: every effective duration (`*_e`, 32 columns), `nr`,
`*_legid`. The label is a deterministic function of outgoing `_e` vs
`_p`; any `_e` feature is direct label leakage — tester must include a
leakage-guard test asserting no `_e`/`legid`/`nr` reaches the feature
matrix. Masked place IDs are high-cardinality (up to 185 distinct) with
no geography; primary model excludes them (documented); segments use
route structure (hops / incoming legs / planned-duration quartile) —
the dataset has no carrier/region/mode fields.

## Modelling parameters

- No timestamps/groups → stratified 60/20/20 train/validation/test
  (seed 42) with justification; 5-fold stratified CV for comparison.
- Baselines first: prevalence, simple rule (outgoing hops ≥ 2),
  logistic regression. Primary PR-AUC; ROC-AUC/Brier/calibration
  secondary. Threshold on validation only (5:1 missed-late:false-alert
  cost = labelled assumption; F1 threshold for reference).
- Alert-budget precision@k (5/10/20%), scenario precision at 5/10/20%
  prevalence, per-segment performance, permutation importance,
  bootstrap CI for test PR-AUC.
- Determinism: seed 42, `n_jobs=1`, sort by `nr` before splitting;
  processed floats 6 dp (score files 10 dp, Day 49 lesson).
- Raw CSV 1,145,229 B (>1 MB/file) → commit deterministic gzip
  (~303 KB, mtime=0; decompressed bytes identical, SHA-256 recorded).
  Committed data <5 MB total.
- Mitigation ideas tied to findings, labelled hypotheses to test —
  no causal identification in this data.

## Caveats for every doc

One forwarder, five months, airfreight only, anonymised; planned
durations are route-map milestone windows with large buffers (medians
far above effective), so "late" = overran the route-map plan, not
missed a customer promise; no timestamps → no drift/seasonality check;
not a production system.
