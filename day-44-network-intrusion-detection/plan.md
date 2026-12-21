# Day 44 — Network Intrusion Detection: Build Plan

**Stage 2 (Planner), 2026-12-21.** Source of truth:
`research_brief.md`. Where brief and plan differ, this plan wins and
the difference is noted (none at freeze time).

## 1. Problem and decision-maker

Decision-maker: a security analyst / SOC lead deciding whether a
flow-classifier is worth trialling, and at what alert threshold.
Questions: (Q1) At a false-positive-capped threshold, how much
attack traffic is caught and how many normal flows are flagged?
(Q2) Which attack categories are missed, and which normal devices
generate false alarms? (Q3) How much of the headline score is
benchmark artefact (inverted prevalence, tool fingerprints,
near-duplicate flows) rather than detection skill? (Q4) What happens
on attack types / normal devices the model never saw?

## 2. Data (frozen)

RT-IoT2022 via UCI (id 942), CC BY 4.0, direct CSV
`https://archive.ics.uci.edu/static/public/942/data.csv`, fetched
live by the pipeline (`synthetic: false`). Attribution: S., B. &
Nagapadma, R. (2023), DOI 10.24432/C5P338. Normal = {Thing_Speak,
MQTT_Publish, Wipro_bulb}; attack = the other nine `Attack_type`
values. No synthetic substitute; if the fetch fails the day stops.

## 3. Pre-registered experimental protocol

1. Drop `id`, `id.orig_p`, `id.resp_p`. Feature allow-list = the
   remaining 81 columns (79 numeric + `proto` + `service`); label
   columns (`Attack_type`, derived binary) never enter features.
2. Drop feature-vector groups with conflicting `Attack_type`
   (count rows/groups), then exact-dedup on features+label (count).
   Constant columns are kept in the extract but excluded from the
   model matrix by a variance check fit on train only — actually
   simpler and frozen here: drop columns constant in train.
3. Stratified-by-`Attack_type` split 60/20/20, seed 44
   (train/validation/test). Assert: no exact feature vector appears
   in two splits (post-dedup this holds by construction; test it).
4. Preprocessing fit on train only: numeric `log1p` on non-negative
   skewed counts is **not** applied blindly — frozen choice:
   `QuantileTransformer`-free simple route: median imputation (none
   expected), `StandardScaler` for logistic models; tree models use
   raw numeric. `proto`/`service` one-hot with
   `handle_unknown="ignore"`. All inside sklearn `Pipeline`s so
   nothing fits on validation/test.
5. Models: (a) prevalence baseline; (b) simple baseline — logistic
   regression on 6 named features (`flow_duration`, `fwd_pkts_tot`,
   `bwd_pkts_tot`, `flow_pkts_per_sec`, `flow_SYN_flag_count`,
   `payload_bytes_per_second`); (c) logistic regression, full
   allow-list, `class_weight="balanced"`; (d) HistGradientBoosting
   (max_iter 300, learning_rate 0.06, max_leaf_nodes 31, seed 44);
   (e) RandomForest (300 trees, min_samples_leaf 2, seed 44,
   n_jobs=-1). Winner = highest validation PR-AUC; tie-break lower
   validation Brier. No test-set peeking for selection.
6. Operating threshold: lowest threshold with validation FPR ≤ 1%
   for the winner (and, for comparison, the same rule per model in
   the metrics table). Frozen before test is scored.
7. Sensitivities (all reported, none used for selection):
   S1 winner architecture refit without window-size features
   (`fwd_init_window_size`, `bwd_init_window_size`,
   `fwd_last_window_size`); S2 without `service`; S3
   leave-one-attack-type-out recall for each attack category with
   ≥500 rows (train on train-split minus that category, threshold
   from validation FPR≤1% rule, recall on that category's test
   rows); S4 leave-one-normal-device-out FPR (same shape);
   S5 scenario precision/alerts at 10%/1%/0.1% prevalence from test
   sensitivity + FPR.
8. Calibration: 10 equal-width bins on test, ECE, Brier vs
   prevalence baseline. Permutation importance (validation,
   PR-AUC scoring, 5 repeats, seed 44) for the winner, top 15.

## 4. File tree (exact)

```
day-44-network-intrusion-detection/
├── README.md  LICENSE  pyproject.toml  requirements.txt
├── .gitignore  .pre-commit-config.yaml
├── research_brief.md  plan.md  test_report.md  publisher_handoff.md
├── checkpoint-stage1-researcher.md … checkpoint-stage5-optimizer.md
├── data/
│   ├── README.md  data_source.json
│   ├── raw/rt_iot2022_extract_part1.csv.gz … (parts <1 MB each)
│   └── processed/ (model_metrics, threshold_sweep, calibration_bins,
│       category_metrics, device_metrics, sensitivity_metrics,
│       prevalence_scenarios, permutation_importance, feature_summary,
│       split_assignments, validation_predictions, test_predictions,
│       error_cases — final list frozen by coder, all <1 MB)
├── docs/methods_and_caveats.md
├── notebooks/analysis.ipynb (executed, 0 errors)
├── outputs/insights_summary.md
├── outputs/charts/01_*.png … 05_*.png (exactly 5)
├── screenshots/dashboard.png (real Streamlit capture)
├── src/__init__.py  data_pipeline.py  features.py  model.py
│   make_charts.py  app.py  requirements.txt
└── tests/conftest.py  test_features.py  test_model.py
    test_pipeline.py  test_make_charts.py  test_offline.py  test_smoke.py
```

Raw download cache `data/raw/cache_rt_iot2022.csv` is git-ignored by
exact pattern (`data/raw/cache_*`, already in Day-43 `.gitignore`)
and removed after the build. Committed extract = all rows, 81
features + `Attack_type`, floats rounded to 6 dp, gzip parts split
by rows so each part <1 MB and `data/` total <5 MB. Offline mode
rebuilds processed CSVs from the extract byte-identically and does
not touch `data_source.json`.

## 5. Per-file responsibilities

- `src/features.py`: label mapping, allow-list/deny-list constants,
  dedup/conflict logic, split assignment, preprocessing builders.
- `src/model.py`: metric helpers (PR/ROC/Brier/ECE/confusion at
  threshold, Wilson interval), threshold rule, scenario maths.
- `src/data_pipeline.py`: fetch/cache/extract, build all processed
  CSVs + `data_source.json` (live only), `--offline` rebuild.
- `src/make_charts.py`: 5 charts from processed CSVs only.
- `src/app.py`: Streamlit dashboard from processed CSVs (headline
  metrics, per-category table, threshold explorer on validation
  predictions, prevalence-scenario calculator); caveat banner first.

## 6. Charts (5, labelled, to scale)

01 class composition (normal vs attack categories, log or broken
emphasis honest about DOS dominance); 02 PR + ROC curves
(validation, winner vs simple baseline vs prevalence);
03 threshold tradeoff (validation FPR/recall/precision vs
threshold, frozen threshold marked); 04 per-attack recall +
per-device FPR at frozen threshold (test, counts annotated);
05 calibration (test bins vs diagonal, bin counts annotated).

## 7. Success checklist (§8 equivalent)

- [ ] Real data only, licence + attribution everywhere it is quoted
- [ ] Leakage deny-list test-enforced; dedup/conflict counts published
- [ ] Winner/threshold from validation only; test scored once
- [ ] Per-category recall + per-device FPR + prevalence scenarios
- [ ] Sensitivities S1–S5 reported even if unflattering
- [ ] pytest pass, coverage single final figure everywhere
- [ ] black + ruff + mypy clean; orchestrator validate 11/11
- [ ] Notebook executed 0 errors; Streamlit smoke + real screenshot
- [ ] One metric hand-validated from committed CSVs (diff ~0)
- [ ] Offline rebuild byte-identical; data sizes within rule
- [ ] Root README Day 44 Done (2026-12-21), 45–60 Planned; CHANGELOG
      section above Day 43; staged push groups binaries-first

## 8. Risks

Near-perfect scores that mislead (mitigated by Q3 framing);
RandomForest/HGB runtime on ~70k×81 (bounded, seed-fixed);
rare-category metrics with n<10 in test (counts + Wilson intervals,
no over-claiming); gzip parts must remain byte-stable offline
(mtime=0, row-split deterministic).

## 9. Protocol amendment (coder stage, 2026-12-21, before tester)

First live run exposed two facts the brief's probe understated:
(1) after dropping ports and rounding, 104,244 of 122,506
non-conflicting rows are exact duplicates — `DOS_SYN_Hping` has only
57 distinct patterns in 94,659 rows — so the deduplicated population
is 18,262 distinct patterns at 34.5% attack share, not ~90%;
(2) equal-quarter gzip extract parts exceed 1 MB (part 1 = 2.2 MB,
rows are class-ordered). Amendments, methodological not
score-driven: primary population is explicitly **distinct flow
patterns** (rows are not independent observations); each pattern
carries its duplicate `multiplicity`, and a row-weighted
(operational alert-volume) sensitivity plus per-category row counts
are published alongside pattern-weighted headlines. Extract parts
are fixed 10,000-row chunks (13 parts, each <1 MB). All other frozen
protocol items unchanged.
