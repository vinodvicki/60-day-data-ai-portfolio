# Day 50 — Supply Chain Delivery Delay Predictor

> **60-Day Data Analytics + AI Portfolio, Day 50.** Delivery-delay
> dashboard and mitigation ideas from real airfreight tracking data,
> with leakage discipline as the headline design constraint.

![Dashboard](screenshots/dashboard.png)

## Problem

At route-map creation (booking), which shipments will overrun their
planned final-leg delivery duration — and where should an operator
spend monitoring effort or add buffer? The model may only use what is
knowable at booking: planned stage durations, hop counts and incoming
leg count. Every actual (effective) duration is post-outcome and is
excluded from the feature matrix; a dedicated leakage-guard test
enforces this.

## Dataset

Cargo 2000 Freight Tracking and Tracing (UCI 382, Andreas Metzger
2015, DOI 10.24432/C5559K, **CC BY 4.0**), downloaded 2026-12-27:
3,942 anonymised airfreight process instances (shipments), 7,932
transport legs, five months at one forwarding company. Label: the
outgoing (final delivery) leg's total effective duration exceeds its
total planned duration — 1,105 / 3,942 = **28.03% late**. Raw CSV
(1,145,229 B) is committed as deterministic gzip
[`data/raw/c2k_data_comma.csv.gz`](data/raw/c2k_data_comma.csv.gz)
(decompresses byte-identically; SHA-256 in
[`data/data_source.json`](data/data_source.json)). DataCo (Mendeley,
CC BY 4.0) was evaluated first but its file host returned HTTP 403;
Olist/LaDe were rejected on non-commercial licences — see
[`research_brief.md`](research_brief.md).

**Caveat, front and centre:** "late" means overrunning the route-map
plan in one forwarder's historical anonymised data — not missing a
customer promise. Planned durations carry large buffers (median
planned outgoing leg 7,178 min vs median effective 5,311 min). This
is not a production system and makes no claim about any current
carrier, lane or shipment.

## Method

Stratified 60/20/20 train/validation/test split (seed 42; no
timestamps or groups exist, so no time/group split is possible).
Baselines first: prevalence, an outgoing-hops ≥ 2 rule, logistic
regression. Candidates compared by 5-fold CV PR-AUC on
train+validation; primary = random forest on engineered booking-time
features (planned stage shares/totals, hops, legs). Threshold chosen
on validation only (5:1 missed-late:false-alert cost, a labelled
assumption). PR-AUC is the primary metric; calibration, alert-budget
precision@k, prevalence scenarios and per-segment performance are
reported in [`docs/methods_and_caveats.md`](docs/methods_and_caveats.md)
and [`outputs/insights_summary.md`](outputs/insights_summary.md).

## Key findings (held-out test, 789 shipments, 221 late)

- **Route structure alone barely predicts lateness.** Late rate is
  flat across outgoing hops (1 hop 27.8%, 2 hops 28.3% overall) and
  the hops ≥ 2 rule scores PR-AUC 0.276 — *below* the 0.280
  prevalence baseline (precision 97/357 = 0.272, recall 0.439).
- **Planned stage mix predicts much better.** Random forest test
  PR-AUC **0.564** (bootstrap 95% CI [0.506, 0.628]), ROC-AUC 0.727,
  vs prevalence 0.280 and logistic-engineered validation PR-AUC
  0.529. Top permutation feature: outgoing delivery-stage (DLV)
  share of planned duration (importance 0.070), then check-in and
  departure shares.
- **Tight plans overrun.** The shortest-planned quartile of outgoing
  legs is late 41.4% of the time vs 22.8% in the longest quartile;
  median overrun among late shipments is 2,766 min (46.1 hours).
- **Alert triage works at small budgets.** Flagging the top 10%
  (79 shipments) catches 59 late shipments — precision@10% =
  59/79 = **0.747**, 2.67× prevalence; top 5% precision 30/39 =
  0.769. At the validation-chosen threshold 0.210: TP 166, FP 262,
  FN 55, TN 306 (precision 0.388, recall 0.751, alert rate 54.2%) —
  the 5:1 cost assumption buys recall with many alerts, so budget
  triage is the more usable operating mode.
- **Calibration is already reasonable.** Brier 0.1685; Platt scaling
  on validation improves it only to 0.1684. If late prevalence fell
  to 10% with the same sensitivity/FPR, precision at threshold
  would fall to 0.153 (scenario table in `alert_budget.csv`).

## Mitigation ideas (hypotheses to test, not proven fixes)

1. **Triage monitoring by model score, not hop count** — ranked
   alerts concentrate late shipments (0.747 precision@10%) where the
   hops rule does not beat prevalence.
2. **Audit tight outgoing plans first** — shortest-planned-quartile
   routes overrun at 41.4%; re-plan or buffer those route maps and
   A/B test the change.
3. **Review delivery-stage share in the plan** — a high DLV share of
   planned duration is the strongest risk signal; check whether
   last-mile allowances are realistic per destination.
4. **Set buffers from observed overrun quantiles by route segment**
   instead of uniform padding, then measure — this dataset cannot
   prove causality, so every mitigation needs a live trial.

## Visuals

![Late rate by route structure](outputs/charts/01_late_rate_by_route_structure.png)
![PR and ROC curves](outputs/charts/02_pr_roc_curves.png)
![Alert budget](outputs/charts/03_alert_budget.png)
![Per-segment performance](outputs/charts/04_per_segment_performance.png)
![Calibration and scores](outputs/charts/05_calibration_and_scores.png)

## How to run

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python -m src.data_pipeline --offline   # rebuild from committed raw
python -m src.make_charts
pytest tests/ -q --cov=src
streamlit run src/app.py
```

Tests: 28 passed, coverage 86.87% of `src/` (Streamlit `app.py` is
exercised by the smoke test/screenshot, not pytest — expected).
Notebook: [`notebooks/analysis.ipynb`](notebooks/analysis.ipynb)
(executed, 0 errors). Priority list
[`data/processed/priority_list.csv`](data/processed/priority_list.csv)
(top-50 test scores, 38/50 late post hoc) is a demonstration
artefact, not work orders.

## Limitations

One forwarder, five months, airfreight only, anonymised masked
airport IDs (excluded from the model — including them might raise
performance but they carry no geography); no timestamps, so no
drift/seasonality check and the random split may overstate
deployment performance; no carrier/mode/weight fields; label is
route-map overrun, not customer lateness; cost ratio is an
assumption, not measured cost data.

## License

Code MIT — see [LICENSE](LICENSE). Data CC BY 4.0, Andreas Metzger /
UCI Machine Learning Repository; changes: none to raw values
(gzip storage only), derived tables in `data/processed/`.
