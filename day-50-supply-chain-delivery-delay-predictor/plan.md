# Day 50 — Build plan (Stage 2: Planner)

Source of truth: `research_brief.md`. No extra web searches. If brief and
plan disagree, plan wins and the difference is noted (none at writing).

## 1. Problem

At route-map creation (booking), which shipments will overrun their
planned final-leg delivery duration, and what should an operator do
about it? Questions: (Q1) How often is the outgoing leg late, and how
late? (Q2) Which booking-time route features (planned stage durations,
hops, incoming legs) predict lateness, leakage-free? (Q3) At a realistic
alert budget, how precise is triage, and which mitigations follow?

Audience: supply-chain / freight operations analyst deciding where to
add buffer, simplify routing, or spend monitoring effort.

## 2. Data

Cargo 2000 Freight Tracking and Tracing, UCI 382, CC BY 4.0, DOI
10.24432/C5559K, downloaded 2026-12-27 from the UCI static zip.
Label: outgoing-leg effective total > planned total (28.03% positive).
Features: planned durations + hops + legs only (engineered aggregates);
all `*_e`, `nr`, `*_legid`, `*_place` excluded from the model matrix
(place IDs documented, high-cardinality masked, no geography).

## 3. File tree (exact)

```
day-50-supply-chain-delivery-delay-predictor/
├── README.md requirements.txt pyproject.toml LICENSE
├── .gitignore .pre-commit-config.yaml
├── research_brief.md plan.md test_report.md publisher_handoff.md
├── checkpoint-stage1-researcher.md … checkpoint-stage5-optimizer.md
├── data/README.md data/data_source.json
│   ├── raw/c2k_data_comma.csv.gz
│   └── processed/*.csv (13 tables, §5)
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

## 4. Method

Stratified 60/20/20 split seed 42 (no timestamps/groups exist);
5-fold stratified CV on train+validation comparing: prevalence,
hops≥2 rule, logistic (raw planned), logistic (engineered),
random forest (engineered, primary candidate), hist-gradient-boosting
(engineered). Primary chosen by validation PR-AUC; threshold on
validation (5:1 cost assumption + F1 reference); test touched once.
Calibration: Platt on validation, Brier compared on test. Alert budget
precision@5/10/20%, prevalence scenarios 5/10/20%, per-segment
(o_hops, legs, planned quartile), permutation importance on test,
bootstrap 95% CI (1,000 resamples, seed 42) for test PR-AUC.

Engineered features (booking-time only): per-leg planned totals and
stage shares, log planned totals, max/mean incoming planned, outgoing
planned stage mix (RCS/DEP/RCF/DLV shares), hops, legs, planned
tightness proxies (DLV share, RCF share), segment counts present.

## 5. Processed tables (13)

class_and_route_summary, data_quality, split_summary, cv_summary,
model_metrics, threshold_sweep, alert_budget, calibration_bins,
per_segment_performance, permutation_importance, priority_list (top 50
test scores, demonstration only), validation_predictions,
test_predictions.

## 6. Charts (5, legible, to scale)

01 late rate by route structure (o_hops × legs) + prevalence;
02 PR + ROC curves (primary vs logistic vs rule/prevalence);
03 alert budget precision/recall vs budget;
04 per-segment recall/precision;
05 calibration + score distribution by outcome.

Dashboard (Streamlit): KPI row, route-structure explorer, model
performance, alert-budget slider reading committed CSVs, mitigation
ideas, caveats. No live scoring of new shipments claimed.

## 7. Success checklist (§8 gate)

- [ ] Leakage guard test passes (no `_e`/`legid`/`nr`/`place` in X)
- [ ] Baselines reported before ML; PR-AUC primary; threshold from
      validation only; calibration checked
- [ ] black/ruff/mypy clean; pytest + coverage recorded (one figure)
- [ ] Notebook executed, 0 errors; offline rebuild byte-identical
- [ ] Streamlit smoke ≥8502, HTTP 200 + health, real screenshot,
      server killed, port free
- [ ] One metric hand-validated exact; charts legible
- [ ] Orchestrator validate 11/11; data <1 MB/file, <5 MB/day
- [ ] README/insights/methods with caveats + mitigation ideas;
      every number verified against committed CSVs
- [ ] Frozen-tree check; staged 13 groups md5-identical (publisher)

## 8. Risks

Label semantics (route-map overrun ≠ customer lateness) — state
everywhere. Planned-duration buffers make absolute delay minutes
hard to interpret — report relative + median late overrun. Place-ID
exclusion may understate achievable performance — disclose. No
timestamps → random split may overstate deployment performance —
disclose, no drift claim.
