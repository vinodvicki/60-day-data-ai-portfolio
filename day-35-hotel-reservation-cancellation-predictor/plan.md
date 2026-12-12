# Day 35 — Hotel Reservation Cancellation Predictor: Build Plan

**Status:** PLANNER COMPLETE — 2026-12-12.
**Source of truth:** `research_brief.md` (stage 1, 2026-12-12, reusing Day 34
§1 verified facts) + this plan. If brief and plan disagree, the plan wins and
the difference is noted (§11). No extra web searches.
**Roadmap entry:** "Hotel Reservation Cancellation Predictor —
Problem/analysis: Find booking features associated with cancellations and
evaluate a leakage-free prediction model. GitHub deliverable: Cancellation
risk model and operational suggestions." Phase skills: Power BI, operational
KPIs, SQL, forecasting. Suggested data: public hotel booking demand dataset.
**Associational + predictive ONLY — no causal claims, no guest-level
decisioning.** Language is "associated with", "bookings with X cancelled at
a higher observed rate", never "X causes/drives cancellations". The model
ranks risk for aggregate operational planning; it must never be presented as
a basis for refusing, penalising or price-discriminating an individual
guest. The leakage table (brief §2) governs every feature, chart and
sentence in the day folder.

## 1. Problem

Two real hotels (Resort, Algarve, 40,060 bookings; City, Lisbon, 79,330;
arrivals 2015-07-01–2017-08-31; 119,390 bookings; 37.0% did not result in a
stay — Resort 27.8%, City 41.7%) lose over a third of booked demand before
arrival. A revenue/operations manager needs (a) which pre-arrival booking
features are associated with not staying, and (b) an honest, leakage-free
risk score for upcoming arrivals to plan confirmation outreach, deposit
policy and overbooking caution — evaluated the way it would actually be
deployed: trained on the past, scored on the future.

Questions the analysis / dashboard answers:

1. **Which booking features are associated with not staying?**
   Cancellation (did-not-stay) rate by deposit type, lead-time band, channel,
   segment, customer type, repeat-guest/history, special requests — slice n
   always printed, association only (SQL Q1–Q6 + pandas parity).
2. **How well can a leakage-free model rank future arrivals by risk?**
   Temporal split (train arrivals < 2017-01-01, test 2017-01-01–2017-08-31);
   logistic regression vs histogram gradient boosting; ROC-AUC, PR-AUC,
   Brier, log loss vs a prevalence baseline.
3. **Are the predicted probabilities believable as probabilities?**
   Calibration by predicted-risk decile on the test period; Brier vs
   baseline.
4. **What happens at an operating threshold?** Threshold frozen from a
   2016-H2 validation slice before touching test; confusion counts at the
   frozen threshold and at 0.50; risk tiers with observed rate + lift.
5. **Where does the model work better or worse?** Segment performance by
   hotel, distribution channel, lead-time band (n printed, small segments
   flagged).
6. **How much performance depends on late information?** Booking-time
   sensitivity: refit without `booking_changes`, `days_in_waiting_list`,
   `deposit_type`, `total_of_special_requests`,
   `required_car_parking_spaces`; report the delta. The primary model is a
   **day-prior-to-arrival** score (the dataset's extraction point, brief §1);
   the sensitivity bounds an at-booking score.
7. **What should operations do differently?** Operational suggestions tied
   to risk tiers (aggregate actions only), each labelled with the evidence
   behind it and its non-causal caveat.

## 2. Audience / decision-maker

- **Primary:** hotel revenue/operations manager planning outreach capacity,
  deposit policy review and overbooking limits by arrival week.
- **Secondary:** data reader checking leakage discipline (allow-list
  features, temporal split, frozen threshold, baseline comparison,
  calibration) and fairness exclusions (`country`/`agent`/`company` dropped).
- **Portfolio audience:** leakage-free ML evaluation, SQL rate tables with
  parity test, Power BI-ready fact + DAX, model card.

### 2.1 What is NOT built (scope guardrails)

- **No leaky features, anywhere:** `reservation_status`,
  `reservation_status_date`, `assigned_room_type` never enter a feature
  matrix (test-enforced allow-list). `country`, `agent`, `company` are
  dropped from the slim extract (fairness/identity, brief §2).
- **No causal claims** and no "change X to reduce cancellations" wording;
  deposit-type association is explicitly flagged as policy-confounded.
- **No individual-guest decisioning** recommendation (no deny/penalise/
  surcharge by score). Tiers drive aggregate actions only.
- **No random-split headline metrics.** Temporal split only; any CV is
  inside the training period and labelled as such (none planned — the
  validation slice serves threshold selection).
- **No currency symbol** (source states none; `adr` in "currency units as
  recorded"). **No annual-total comparisons** across partial years.
- **No `.pbix` claim; no synthetic primary data; no new dependency** beyond
  scikit-learn (+ its scipy dependency), pinned from the verified venv.
- **No model pickle committed.** The app refits the logistic model from the
  committed slim extract (fast, deterministic) for its what-if scorer;
  coefficients are also published as CSV.

### 2.2 Prediction point and target (FIXED)

- Target `is_canceled`: 1 = booking did not result in a stay (Canceled
  43,017 + No-Show 1,207 = 44,224; 37.0%), 0 = Check-Out (75,166).
- Primary prediction point: **day prior to arrival** (dataset extraction
  point). Booking-time sensitivity per Q6.
- Features (allow-list, exact): numeric — `lead_time`, `nights`,
  `weekend_nights`, `adults`, `children`, `babies`, `total_guests`,
  `is_repeated_guest`, `previous_cancellations`,
  `previous_bookings_not_canceled`, `booking_changes`,
  `days_in_waiting_list`, `adr_clipped`, `adr_nonpositive`,
  `required_car_parking_spaces`, `total_of_special_requests`,
  `arrival_month_sin`, `arrival_month_cos`, `arrival_dow`,
  `has_children`, `lead_time_log1p`; categorical — `hotel`, `meal`,
  `market_segment`, `distribution_channel`, `reserved_room_type`,
  `deposit_type`, `customer_type`. Derived features are computed in one
  shared `src/features.py` used by pipeline, app and tests (no train/serve
  drift). Arrival year is never a feature.

### 2.3 Split, threshold, models (FIXED)

- Train: arrival_date < 2017-01-01. Test: 2017-01-01 ≤ arrival_date ≤
  2017-08-31. Sizes + prevalence reported for both.
- Threshold: fit on arrivals < 2016-07-01, choose the threshold maximising
  F1 on validation arrivals 2016-07-01–2016-12-31 (per model), freeze,
  refit on full train, apply to test. Also report 0.50 confusion.
- Logistic regression: one-hot categoricals (handle_unknown=ignore),
  standard-scaled numerics, `C=1.0`, `max_iter=1000`, seed 42.
  Odds ratios published (`logistic_coefficients.csv`).
- HistGradientBoosting: ordinal-encoded categoricals with
  `categorical_features`, `learning_rate=0.06`, `max_iter=400`,
  `max_leaf_nodes=31`, `min_samples_leaf=40`, seed 42. Permutation
  importance on a fixed test subsample (seed 42, ≤20,000 rows, 5 repeats,
  ROC-AUC scoring) published.
- Baseline: constant train-prevalence prediction on test.
- Metrics per model + baseline: ROC-AUC, PR-AUC, Brier, log loss;
  calibration deciles (HGB + LR); confusion at frozen + 0.50 thresholds;
  risk tiers (0–0.2, 0.2–0.4, 0.4–0.6, 0.6–0.8, 0.8–1.0) with n, share,
  observed rate, lift vs test prevalence (headline model = higher test
  ROC-AUC; tie → logistic). Segment table for the headline model.

### 2.4 Cleaning (FIXED, audited)

`children` missing → 0 (count); `adr_clipped = clip(adr, 0, 1000)`,
`adr_nonpositive = adr ≤ 0` (counts); party caps adults ≤ 10, children ≤ 5,
babies ≤ 3 for modelling with clip counts (raw values stay in slim);
zero-night bookings kept (count); exact duplicates kept (count);
`arrival_date` built from year + month-name map + day, validated against
the documented window. Every count lands in `cleaning_audit.csv` and
`data_source.json`.

## 3. Data plan

- Live fetch of the TidyTuesday CSV (brief §1) with retries; assert anchors
  (119,390 × 32; by-hotel 40,060/79,330; `is_canceled` 44,224; status split
  75,166/43,017/1,207); record SHA-256 + bytes in `data_source.json`.
- Slim extract: drop `country`, `agent`, `company`, `assigned_room_type`
  and the four arrival-date parts (replaced by `arrival_date`); keep
  `reservation_status` for audit only (never a feature — test-enforced).
  Split by arrival year → `data/raw/bookings_slim_{2015,2016,2017}.csv.gz`,
  each <1 MB, `data/` total <5 MB. Full raw `data/raw/hotels.csv`
  git-ignored by exact path and **deleted before validate** (Day 34
  precedent; no orchestrator exemption).
- All processed outputs computed **from the slim extract re-read from
  disk**, so live and `--offline` builds are byte-identical. CLI:
  `python src/data_pipeline.py` (live), `--offline`/`--use-cache`,
  `--synthetic` (labelled fallback, seed 42, refuses to clobber live
  outputs without `--output-dir`).

## 4. Processed outputs (exact)

`data/processed/`: `model_metrics.csv` (model × split incl. baseline +
booking-time sensitivity rows), `calibration_deciles.csv`,
`confusion_thresholds.csv`, `risk_tiers.csv`, `segment_performance.csv`,
`feature_importance.csv` (HGB permutation), `logistic_coefficients.csv`,
`cancellation_rates.csv` (SQL Q1–Q6 long table), `cleaning_audit.csv`,
`powerbi_fact_risk_daily.csv` (arrival_date × hotel: bookings, observed
did-not-stay, mean predicted risk on test period; train rows flagged
`period=train` with predicted risk blank — no in-sample predictions
presented as scores). Floats rounded consistently (6 dp) for byte-identical
reruns.

## 5. File tree (exact — build only this)

```
day-35-hotel-reservation-cancellation-predictor/
  research_brief.md  plan.md  README.md  test_report.md
  publisher_handoff.md
  checkpoint-stage1-researcher.md … checkpoint-stage6-publisher.md
  pyproject.toml  requirements.txt  .gitignore  .pre-commit-config.yaml
  LICENSE
  data/README.md  data/data_source.json
  data/raw/bookings_slim_{2015,2016,2017}.csv.gz
  data/processed/*.csv            (§4, 10 files)
  docs/model_card.md  docs/power_bi_measures.md
  notebooks/analysis.ipynb
  outputs/charts/01_roc_pr_curves.png 02_calibration.png
                 03_feature_importance.png 04_cancellation_rates.png
                 05_risk_tiers_segments.png
  outputs/insights_summary.md
  screenshots/dashboard.png
  src/__init__.py src/data_pipeline.py src/features.py src/model.py
  src/sql_queries.py src/make_charts.py src/app.py src/requirements.txt
  tests/conftest.py tests/test_pipeline.py tests/test_model.py
  tests/test_sql.py tests/test_make_charts.py tests/test_offline.py
  tests/test_smoke.py
```

Per-file responsibilities: `features.py` — allow-list, derived features,
cleaning/clips, design-matrix builders (shared train/serve); `model.py` —
split, fit LR/HGB/baseline, threshold freezing, metrics/calibration/tiers/
segments/importance; `data_pipeline.py` — fetch, slim, audit, orchestrate
processed CSVs (SQL rates via `sql_queries.py`); `sql_queries.py` — Q1–Q6
rate queries (stdlib sqlite3, in-memory); `make_charts.py` — 5 charts from
processed CSVs + slim (offline); `app.py` — Streamlit: headline metrics,
calibration, tiers, segment table, what-if scorer (refit LR from slim),
limitations banner. Notebook: narrative walkthrough reading processed CSVs
+ slim, 0 errors under nbconvert, root resolved from notebook location.

## 6. Charts (5, legible, to scale, n/prevalence printed)

01 ROC + PR curves (both models + baseline reference, test period labelled
Jan–Aug 2017); 02 calibration deciles vs diagonal (both models);
03 HGB permutation importance (top 15, error bars); 04 observed
did-not-stay rate by deposit type / lead-time band / channel (three panels,
n printed, association-only caption); 05 risk-tier observed rate + lift
(bars) with segment ROC-AUC table inset or second panel by hotel/channel.

## 7. Quality gates

Pinned venv; black + ruff + mypy (strict, from inside day folder) clean;
pytest passing with coverage recorded as ONE final figure everywhere
(CI threshold `--cov-fail-under=30`); pipeline offline byte-identical;
notebook nbconvert 0 errors; Streamlit smoke on fresh port ≥8502 (HTTP 200
+ `/_stcore/health`), real screenshot, server killed, port verified free;
one metric hand-validated by tester from committed CSVs (e.g. a tier's
observed rate or a confusion-cell rate recomputed independently);
orchestrator `validate` 11/11 from portfolio root.

## 8. Success checklist

- [ ] Anchors asserted; slim parts <1 MB each; raw full CSV deleted.
- [ ] Leakage allow-list test passes; excluded columns absent from features.
- [ ] Temporal split + frozen threshold; baseline comparison published.
- [ ] ROC/PR/Brier/log-loss + calibration + confusion (frozen & 0.50).
- [ ] Risk tiers + segment performance + booking-time sensitivity.
- [ ] SQL Q1–Q6 parity with pandas within tolerance.
- [ ] 5 charts + dashboard screenshot real; notebook 0 errors.
- [ ] Model card: intended use, non-uses, fairness exclusions, limitations.
- [ ] Operational suggestions tied to tiers, aggregate-only, non-causal.
- [ ] README/insights numbers all trace to committed CSVs; one coverage
      figure; attribution CC BY 4.0 present.

## 9. Root docs + staging (publisher, staging only — parent pushes)

Root README (Day 35 row Done (2026-12-12), planned 36–60, headline
paragraph) and CHANGELOG (`## 2026-12-12 — Day 35` above Day 34, preserve
all) built from the Day 34 staged copies (remote head 687a6b9) after
verifying they are the latest local copies. Stage `~/workspace/day-35-push/`
per task spec. Day-log append: BUILT, VERIFIED, STAGED FOR PUSH (not live).

## 10. Risks

HGB categorical handling + mypy strictness on sklearn types (use `Any` at
boundaries, typed wrappers); permutation importance runtime (subsample
capped); app refit latency (LR on 90k rows is seconds; cache it);
byte-identical floats (fixed rounding + sorted outputs + gzip mtime=0).

## 11. Differences from brief

None substantive. Brief §3's "maybe CV" resolved as: no CV headline;
2016-H2 validation slice for threshold only. Brief §5 file shape fixed
exactly in §5 above.
