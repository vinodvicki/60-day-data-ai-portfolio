# Day 35 — Insights Summary: Hotel Reservation Cancellation Predictor

Data: Antonio, N., de Almeida, A. & Nunes, L. (2019), *Hotel booking demand
datasets*, Data in Brief 22, 41–49, DOI 10.1016/j.dib.2018.11.126
(CC BY 4.0), via the TidyTuesday mirror (2020-02-11). 119,390 bookings,
arrivals 2015-07-01–2017-08-31; target = booking did not result in a stay
(Canceled 43,017 + No-Show 1,207 = 44,224; 37.0%). Resort 27.8%, City 41.7%.
All figures below trace to committed CSVs in `data/processed/`.
Association and prediction only — **no causal claims**.

## Q1. Which booking features are associated with not staying?

(SQL Q1–Q6 in `src/sql_queries.py`, parity-checked against pandas;
`cancellation_rates.csv`.)

- Deposit type: Non Refund 99.4% did-not-stay (14,494/14,587), No Deposit
  28.4% (29,694/104,641), Refundable 22.2% (36/162). The Non Refund figure
  is treated as a recording/process signal, not guest behaviour (see Q6).
- Lead time, monotone: 0–7d 9.6% (1,902/19,746), 8–30d 27.9%, 31–90d
  37.7%, 91–180d 44.7%, 181–365d 55.5%, 366+d 67.7% (2,130/3,148).
- Channel: Direct 17.5% (2,557/14,645), Corporate 22.1%, TA/TO 41.0%
  (40,152/97,870); GDS 19.2% on n=193 and Undefined 80% on n=5 — small-n,
  flagged, not interpreted.
- Segment: Groups 61.1% (12,097/19,811), Online TA 36.7%, Offline TA/TO
  34.3%, Corporate 18.7%, Direct 15.3%, Complementary 13.1%.
- Customer type: Transient 40.7%, Contract 31.0%, Transient-Party 25.4%,
  Group 10.2%.
- Repeat guests 14.5% (552/3,810) vs not-repeat/no-profile 37.8%
  (43,672/115,580); "no profile" and "clean history" are conflated in the
  source, so this gap overstates what history alone explains.

## Q2. How well does a leakage-free model rank future arrivals?

Temporal split: train arrivals before 2017-01-01 (n=78,703, prevalence
36.2%), test Jan–Aug 2017 (n=40,687, prevalence 38.7%). Features are an
allow-list (`src/features.py`); `reservation_status`,
`reservation_status_date`, `assigned_room_type`, `country`, `agent`,
`company` never enter the model (test-enforced).

| Model | ROC-AUC | PR-AUC | Brier | Log loss |
|---|---|---|---|---|
| Prevalence baseline | — | 0.387 | 0.238 | 0.669 |
| Logistic regression | 0.832 | 0.796 | 0.156 | 0.468 |
| Hist. gradient boosting | 0.846 | 0.805 | 0.155 | 0.459 |

Gradient boosting ranks best; logistic regression is close and more
interpretable (odds ratios in `logistic_coefficients.csv`: Non Refund
deposit OR 43.1, previous cancellations OR 19.6 per standardised unit,
lead-time log OR 2.28; parking spaces strongly negative). Permutation
importance (HGB, test subsample): deposit type 0.132, lead time 0.055,
special requests 0.050, market segment 0.048, parking 0.033
(`feature_importance.csv`).

## Q3. Are the probabilities believable?

Partly. HGB under-predicts through the middle deciles (decile 4: predicted
0.154 vs observed 0.221; decile 5: 0.211 vs 0.304; decile 6: 0.281 vs
0.375) and is well calibrated at the extremes (decile 1: 0.009 vs 0.011;
decile 10 near 0.95+). Logistic regression tracks the diagonal more closely
in the middle (decile 6: 0.337 vs 0.335) but its top decile averages 0.990
predicted vs 0.999 observed — a near-deterministic slice created by the
deposit-type pattern. Brier improves from 0.238 (baseline) to 0.155 (HGB).
Use scores for ranking and tiering; do not quote mid-range scores as exact
probabilities without recalibration on current data.

## Q4. What happens at an operating threshold?

Thresholds were frozen on Jul–Dec 2016 validation arrivals (F1-maximising)
before test was touched (`confusion_thresholds.csv`):

- HGB at 0.18: TP 13,910, FP 10,540, TN 14,402, FN 1,835; precision
  0.569, recall 0.883, F1 0.692; flags 60.1% of arrivals.
- HGB at 0.50: precision 0.771, recall 0.582, F1 0.664; flags 29.2%.
- Logistic at 0.27: precision 0.589, recall 0.813, F1 0.683.
- Risk tiers (HGB): 0.0–0.2 → 12.4% observed (43.1% of bookings, lift
  0.32×); 0.2–0.4 → 37.5% (lift 0.97×); 0.4–0.6 → 48.9% (1.26×);
  0.6–0.8 → 63.9% (1.65×); 0.8–1.0 → 92.2% (15.3% of bookings, lift
  2.38×). Tiering is the operational surface; a single threshold throws
  away the gradient.

## Q5. Where does the model work better or worse?

(`segment_performance.csv`, headline HGB, test period.) Resort ROC-AUC
0.852 (n=13,179, prevalence 30.8%) vs City 0.842 (n=27,508, 42.5%).
Corporate channel 0.889 (n=1,921), TA/TO 0.841 (n=33,617), Direct 0.773
(n=5,061), GDS 0.686 on n=88 (small-n flagged). By lead time: 366+d 0.981
(n=1,364 — the deposit pattern concentrates there), 181–365d 0.823,
91–180d 0.839, 31–90d 0.810, 8–30d 0.761, 0–7d 0.758. Short-lead,
direct bookings are the hardest to rank — and also the lowest-risk, so
ranking errors there cost least.

## Q6. How much depends on late information (incl. deposit type)?

Booking-time sensitivity (dropping `booking_changes`,
`days_in_waiting_list`, `deposit_type`, `total_of_special_requests`,
`required_car_parking_spaces`): HGB ROC-AUC 0.846 → 0.793, PR-AUC 0.805 →
0.738, Brier 0.155 → 0.174; logistic 0.832 → 0.763. So roughly a third of
the headline model's AUC advantage over chance depends on information
only available shortly before arrival, with deposit type the single
biggest contributor. An at-booking score is still useful (0.793), but
anyone quoting 0.846 must say "day-prior score, deposit-type pattern
included" in the same breath.

## Q7. Operational suggestions (aggregate only)

1. Tier-based confirmation outreach capacity by arrival week (human effort
   on 0.6–1.0 tiers, automated on 0.0–0.2).
2. Audit the Non Refund deposit recording process before any deposit-policy
   change; do not infer guest behaviour from 99.4%.
3. Overbooking limits from on-books tier mix per week, with calibration
   caveat and human override.
4. Earlier reconfirmation for long-lead, Groups and TA/TO bookings —
   test with A/B experiments; this analysis shows association, not that
   outreach changes outcomes.
5. Never refuse, penalise or surcharge an individual guest by score.

## Caveats

Two hotels, 2015–2017; test is Jan–Aug only; prevalence drifted 36.2% →
38.7% between train and test; exact-duplicate rows kept (they can be
legitimate separate bookings); party/adr clipping audited in
`cleaning_audit.csv` (adr ≤ 0: 1,960 bookings; adr > 1000: 1; zero-night:
715; children missing filled 0: 4). Currency units as recorded for `adr`.
