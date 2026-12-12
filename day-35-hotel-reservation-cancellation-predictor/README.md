# Day 35 — Hotel Reservation Cancellation Predictor

**Leakage-free cancellation-risk model for two real hotels** — which
pre-arrival booking features are associated with a booking not resulting in
a stay, and how well a model trained on the past ranks future arrivals by
risk. Built 2026-12-12 as Day 35 of the 60-day Data + AI portfolio.

![ROC and PR curves](outputs/charts/01_roc_pr_curves.png)

## Headline results (test: arrivals Jan–Aug 2017, n = 40,687)

Target: `is_canceled` = booking did not result in a stay (cancellation **or**
no-show). Test prevalence 38.7%; train (arrivals before 2017, n = 78,703)
prevalence 36.2%.

| Model | ROC-AUC | PR-AUC | Brier | Log loss |
|---|---|---|---|---|
| Prevalence baseline (predict 36.2% for all) | — (0.500 by construction) | 0.387 | 0.238 | 0.669 |
| Logistic regression | 0.832 | 0.796 | 0.156 | 0.468 |
| **Hist. gradient boosting (headline)** | **0.846** | **0.805** | **0.155** | **0.459** |
| Logistic, booking-time features only | 0.763 | 0.699 | 0.187 | 0.553 |
| Gradient boosting, booking-time only | 0.793 | 0.738 | 0.174 | 0.516 |

- **Risk tiers separate outcomes sharply:** headline-model tier 0.0–0.2
  (43.1% of test bookings) observed 12.4% did-not-stay (lift 0.32×);
  tier 0.8–1.0 (15.3%) observed 92.2% (lift 2.38×). See
  `data/processed/risk_tiers.csv`.
- **At the frozen validation threshold (0.18, chosen on Jul–Dec 2016
  arrivals before touching test):** TP 13,910 / FP 10,540 / TN 14,402 /
  FN 1,835 — precision 0.569, recall 0.883, F1 0.692, flagging 60.1% of
  arrivals. At 0.50: precision 0.771, recall 0.582. The frozen threshold
  maximises F1, not operational value — a hotel should pick its own
  threshold from outreach capacity and the cost of a missed cancellation.
- **Calibration is imperfect:** gradient boosting under-predicts in the
  middle deciles (e.g. decile 5: mean predicted 0.211 vs observed 0.304);
  logistic regression is closer in the middle but over-confident at the
  very top (decile 10 mean 0.990 vs observed 0.999 — that decile is
  dominated by the deposit-type pattern below). Treat scores as rankings
  with approximate probabilities, not exact odds.
- **Segment performance (headline):** Resort ROC-AUC 0.852 (n = 13,179),
  City 0.842 (n = 27,508); Direct channel 0.773 vs TA/TO 0.841; short
  lead-time (0–7 days) 0.758 vs 366+ days 0.981. GDS is small-n (88) —
  flagged, do not over-read.

## What is associated with not staying (association only, all 119,390 bookings)

SQL Q1–Q6 (`src/sql_queries.py`, pandas parity-tested) →
`data/processed/cancellation_rates.csv`:

- **Deposit type dominates — and demands scepticism:** Non Refund bookings
  did not stay 99.4% of the time (14,494 / 14,587) vs No Deposit 28.4%
  (29,694 / 104,641) and Refundable 22.2% (36 / 162). A non-refundable
  deposit associated with near-certain non-arrival is counter-intuitive as
  guest behaviour and most plausibly reflects how these bookings were
  recorded/contracted in the source PMS (e.g. block or agency bookings
  later released). It is the model's top permutation-importance feature
  (ROC-AUC drop 0.132). **Never read this as "requiring a deposit changes
  cancellation behaviour"** — the booking-time sensitivity (which excludes
  deposit type and four other late features) drops ROC-AUC from 0.846 to
  0.793, bounding how much headline performance leans on late/policy
  information.
- **Lead time:** 0–7 days 9.6% did-not-stay → 366+ days 67.7%, monotone
  across bands. Long-lead bookings are where confirmation outreach has the
  most room to matter (association, not proof outreach works).
- **Channel/segment:** Direct 17.5% vs TA/TO 41.0%; Groups segment 61.1%
  vs Direct segment 15.3%; Online TA 36.7%.
- **History:** repeat guests 14.5% vs not-repeat/no-profile 37.8% (the
  latter conflates "no profile" with "clean history" — a stated
  limitation).
- Next permutation importances after deposit type: lead time (0.055),
  special requests (0.050), market segment (0.048), parking spaces (0.033).

![Observed rates](outputs/charts/04_cancellation_rates.png)
![Risk tiers and segments](outputs/charts/05_risk_tiers_segments.png)

## Leakage discipline (the point of this project)

Features are an explicit **allow-list** in `src/features.py`, test-enforced:

- **Excluded as direct leakage:** `reservation_status`,
  `reservation_status_date` (they *are* the outcome).
- **Excluded as post-arrival:** `assigned_room_type` (settled at/after
  check-in; cancelled bookings never receive a real assignment).
- **Excluded for fairness/identity:** `country`, `agent`, `company` —
  dropped from the slim extract entirely; no guest-origin or intermediary
  profiling.
- **Prediction point:** the dataset's values were extracted as of the day
  prior to arrival, so the primary model is a **day-prior score**.
  `booking_changes`, `days_in_waiting_list`, `deposit_type`,
  `total_of_special_requests` and `required_car_parking_spaces` are known
  by then but not at booking creation — hence the booking-time sensitivity
  above.
- **Temporal split only** (train past → test future), threshold frozen on a
  validation slice inside train, prevalence baseline always shown.

## Operational suggestions (aggregate actions only)

1. **Staff confirmation outreach by tier × arrival week:** the 0.6–1.0
   tiers are ~25.6% of test bookings with 63.9–92.2% observed non-stay;
   prioritise human confirmation there, automate the 0.0–0.2 tier.
2. **Review deposit recording/policy before acting on deposit type:** audit
   what "Non Refund" means operationally in the PMS first; the 99.4%
   figure is a data/process signal until proven otherwise.
3. **Overbooking caution by tier mix, not by individual:** weeks whose
   on-books mix skews to high tiers historically realised far fewer stays;
   set overbooking limits from tier-mix, with the calibration caveat.
4. **Long-lead and Groups/TA-TO bookings** carry the highest observed
   rates — earlier reconfirmation windows and group-block release
   deadlines are the levers to test (A/B them; this analysis does not
   prove they work).
5. **Never** use the score to refuse, penalise or surcharge an individual
   guest. It ranks aggregate risk for planning; individual decisions need
   human judgement and the guest's actual circumstances.

## Data

Antonio, N., de Almeida, A. & Nunes, L. (2019). *Hotel booking demand
datasets.* Data in Brief, 22, 41–49. DOI 10.1016/j.dib.2018.11.126
(**CC BY 4.0**), via the TidyTuesday mirror (2020-02-11). Two anonymised
Portuguese hotels (Resort, Algarve, 40,060 bookings; City, Lisbon, 79,330),
arrivals 2015-07-01–2017-08-31. `adr` is in currency units as recorded
(source states no currency). See `data/README.md` and
`data/data_source.json` (raw SHA-256 recorded; slim gzip parts committed;
full raw CSV git-ignored and deleted before validate).

## Run it

```bash
pip install -r requirements.txt
python src/data_pipeline.py --offline   # rebuild CSVs from committed slim
python -m src.make_charts               # 5 charts, offline
streamlit run src/app.py                # dashboard + what-if scorer
pytest tests/ -q --cov=src              # 72.87% coverage
```

Dashboard: `screenshots/dashboard.png`. Model card: `docs/model_card.md`.
Power BI pack: `data/processed/powerbi_fact_risk_daily.csv` +
`docs/power_bi_measures.md` (DAX definitions; no fabricated .pbix).
Full narrative: `outputs/insights_summary.md`; notebook:
`notebooks/analysis.ipynb`.

## Limitations

Two hotels, 2015–2017, test period is Jan–Aug only (season mix, not a full
year); deposit-type pattern likely reflects recording practice; no-profile
guests conflated with clean-history guests; calibration imperfect in the
middle deciles; associations are not causal effects; scores must never
drive individual-guest refusal or pricing. See `docs/model_card.md`.
