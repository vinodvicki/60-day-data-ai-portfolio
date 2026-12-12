# Model Card — Day 35 Hotel Reservation Cancellation Predictor

Data: Antonio, N., de Almeida, A. & Nunes, L. (2019), *Hotel booking demand
datasets*, Data in Brief 22, 41–49, DOI 10.1016/j.dib.2018.11.126
(CC BY 4.0), via the TidyTuesday mirror (2020-02-11).

## Intended use
Rank upcoming arrivals by predicted probability that the booking will not
result in a stay (cancellation or no-show), to plan **aggregate**
operations: confirmation-outreach capacity, deposit-process review, and
overbooking caution by arrival week and risk-tier mix. Primary score is a
**day-prior-to-arrival** score (the dataset's extraction point); a
booking-time variant is reported as sensitivity.

## Non-uses (explicit)
- Never refuse, penalise, surcharge or deprioritise an **individual guest**
  because of this score.
- Never present feature associations as causal effects, or claim changing
  a feature (e.g. deposit policy) will change cancellation behaviour.
- Never quote the headline ROC-AUC (0.846) without "day-prior score,
  deposit-type pattern included"; the booking-time figure is 0.793.
- Not validated for other hotels, countries, or current-day operations
  without retraining and recalibration on local data.

## Models
Logistic regression (one-hot + scaled numerics, C=1.0) and histogram
gradient boosting (ordinal categoricals, lr 0.06, 400 iterations, seed 42),
scikit-learn 1.9.1. Prevalence baseline always reported. Thresholds frozen
on Jul–Dec 2016 validation arrivals (F1-maximising) before test evaluation.

## Training / evaluation data
119,390 bookings, two anonymised Portuguese hotels, arrivals
2015-07-01–2017-08-31. Temporal split: train arrivals before 2017-01-01
(n=78,703, prevalence 36.1%), test Jan–Aug 2017 (n=40,687, prevalence
38.7%). Test metrics: HGB ROC-AUC 0.846 / PR-AUC 0.805 / Brier 0.155;
logistic 0.832 / 0.796 / 0.156; baseline PR-AUC 0.387 / Brier 0.238.
Calibration imperfect in middle deciles (HGB under-predicts); segment
performance published in `data/processed/segment_performance.csv`.

## Leakage and fairness exclusions
- `reservation_status`, `reservation_status_date`: the outcome — excluded.
- `assigned_room_type`: settled at/after check-in — excluded.
- `country`, `agent`, `company`: guest origin / intermediary identity —
  excluded and dropped from the slim extract, so the model cannot profile
  by origin or memorise intermediaries. Performance is still audited by
  hotel, channel and lead-time band.
- Arrival year is never a feature (temporal split integrity).
- Features are an allow-list in `src/features.py`, enforced by tests.

## Known limitations and risks
- **Deposit-type pattern:** Non Refund bookings did not stay 99.4% of the
  time in the source data. This most plausibly reflects PMS
  recording/contracting practice, not guest behaviour, yet it is the
  model's dominant feature. Any deployment must audit local deposit
  semantics first; if local semantics differ, retrain without it and
  expect performance nearer the booking-time sensitivity.
- No-profile guests are conflated with clean-history guests
  (`previous_*` = 0 for both).
- Two hotels, 2015–2017, partial years; prevalence drift train→test.
- Exact-duplicate rows kept (legitimate separate bookings possible).
- Scores are rankings with approximate probabilities, not exact odds.

## Monitoring if ever deployed
Track prevalence, calibration by decile, and tier observed rates monthly;
retrain on a rolling window; alert if deposit-type semantics or channel
mix shift; keep a human override and an audit log of aggregate decisions.
