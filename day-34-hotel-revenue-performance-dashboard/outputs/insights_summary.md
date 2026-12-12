# Insights summary — Day 34 Hotel Revenue Performance Dashboard

Data: Antonio, N., de Almeida, A. & Nunes, L. (2019). Hotel booking
demand datasets. *Data in Brief*, 22, 41–49. DOI 10.1016/j.dib.2018.11.126
(CC BY 4.0), via the TidyTuesday mirror (2020-02-11). Every number
below is traceable to a committed processed CSV or a notebook cell.

Occupancy and RevPAR are not observed in this dataset (no room
inventory). The occupancy index (95th-percentile day = 100; reference
Resort 183, City 224 occupied room-nights/day) and scenario figures
(explicit assumed rooms) are labelled proxies. ADR and revenue are in
currency units as recorded. Slice differences are associations, not
causal effects.

## Headline (full window, bases printed)

| Hotel | Bookings | Occupied room-nights | ADR (eligible nights) | Revenue proxy | Cancellation rate |
|---|---|---|---|---|---|
| Resort Hotel | 40,060 | 119,887 | 97.60 (118,873) | 11,601,914.03 | 27.8% (11,122 of 40,060) |
| City Hotel | 79,330 | 135,153 | 107.92 (133,386) | 14,394,410.18 | 41.7% (33,102 of 79,330) |
| Both hotels combined | 119,390 | 255,040 | 103.05 (252,259) | 25,996,324.21 | 37.0% (44,224 of 119,390) |

Excluded from headline ADR: 2,781 adr ≤ 0 room-nights (still counted
as occupied) and 680 zero-night Check-Out bookings. ADR including the
invalid-rate nights would be 96.77 (Resort) and 106.50 (City); the
excl-extreme sensitivity equals the headline because no Check-Out
booking has adr > 1000 (the single adr = 5,400 booking is Canceled).

## Finding 1 — Volume is seasonal at the resort, rate-led in the city; Sundays are the weak weekday at both

Night-date grain. The Resort Hotel's occupied room-nights peak every
August (5,612 in Aug 2016; 5,604 in Aug 2017, occupancy index 98.9 and
98.8) with ADR peaking alongside (180.89 and 198.62), while winter
months fall to about 3,100 room-nights at ADR near 56. The City Hotel
runs flatter volume (6,769 room-nights in Aug 2017, index 97.5) with
ADR growth doing more of the work: Aug 2017 ADR 134.94 vs 119.84 in
Aug 2016 (+12.6% year-over-year on a 6,809 room-night base) at almost
flat volume (−0.6%). By weekday (non-edge dates), Saturday is the
strongest day at both hotels (Resort mean 160.78 room-nights/day,
index 87.9; City 182.50, index 81.5) and Sunday the weakest (Resort
142.28, index 77.7; City 163.77, index 73.1), while ADR barely moves
by weekday (Resort 95.24–97.18; City 107.56–108.68) — the weekday gap
is a volume gap, not a rate gap. Seasonality rests on at most two
observations of each calendar month.

## Finding 2 — Cancellation leakage is large, concentrated in long-lead and intermediary bookings

Arrival-cohort grain. Of 119,390 bookings, 44,224 (37.0%) never
stayed: 43,017 Canceled + 1,207 No-Show. Cancelled bookings represent
154,217 room-nights and 16,727,237.12 currency units at booked rate
(proxy, not realised revenue) — about 64% of the realised revenue
proxy. The rate rises steeply with lead time at both hotels: Resort
6.5% for 0–7 days (n=8,938) vs 41.6% for 181+ days (n=7,744); City
12.2% (n=10,808) vs 64.1% (n=16,948). By channel, TA/TO bookings ran
at 31.5% (Resort, n=28,925) and 45.0% (City, n=68,945) vs Direct at
16.8% (n=7,865) and 18.2% (n=6,780). By segment, Groups ran highest
(Resort 42.4%, n=5,836; City 68.9%, n=13,975). These are associations
with slice sizes printed — they do not prove a causal effect of a channel or segment
on cancellations. One data quirk needs care: "Non Refund" deposit
bookings show a 96–100% cancellation rate in the source, which is
best read as a recording artefact of how deposit status was captured
before arrival, not as guest behaviour.

## Finding 3 — Both hotels depend on intermediaries; direct is small but higher-value per booking

Arrival-cohort grain. TA/TO carries 72.2% of Resort bookings (75.7%
of occupied room-nights, 74.1% of revenue proxy) and 86.9% of City
bookings (85.0% of room-nights, 84.8% of revenue proxy). Direct is
19.6% of Resort bookings but 22.8% of revenue proxy, and 8.5% of City
bookings but 11.7% of revenue proxy — direct bookings are worth more
per booking than their share suggests, and they also ran at lower
cancellation rates (Finding 2, association only). Online TA is the
largest segment at both hotels (Resort 44.3% of bookings, 42.7% of
revenue proxy; City 48.8% of bookings, 60.9% of revenue proxy).
Origin mix differs: Portugal is the top country by bookings at both
(Resort 44.0%, City 39.0%), but at the Resort the UK generates more
room-nights (30.2%) than Portugal (24.0%) despite fewer bookings
(17.0%) — longer stays.

## Finding 4 — Scenario figures need a stated capacity; last year alone is a weak weekly benchmark

Scenario illustration (assumption-driven, not observed): if the
Resort Hotel had 190 rooms, Aug 2016 scenario occupancy would be
95.3% (5,612 / (190 × 31)) and scenario RevPAR 172.29; the busiest
observed day in the full window is 187 occupied room-nights, so any
assumed count below 187 is impossible for that period and the
dashboard flags it. The seasonal-naive benchmark (forecast = same
week last year) backtested on the final 52 complete weeks gives MAE
109.60 room-nights / MAPE 11.6% at the Resort and MAE 218.13 / MAPE
18.2% at the City — worse than a naive last-week reference at both
hotels (MAE 79.23 / 9.4% and 104.17 / 9.9%), because year-over-year
level shifts (especially City growth from its low 2015 base) are
exactly what a t−52 rule cannot see. It is a labelled benchmark, not
a forecasting model.

## Recommendation

Protect the long-lead intermediary pipeline instead of chasing more
of it: put a reconfirmation and partial-prepayment step on TA/TO and
Groups bookings made 91+ days out (the slices running at 37–69%
cancellation with the largest cancelled room-night counts), and price
Sunday-night direct offers to close the Sunday volume gap, where ADR
is already holding. Measure both as cohort cancellation rate and
Sunday occupied room-nights against the bases printed above; treat
any improvement as an association to verify, not proof of cause.

## Limitations

- No room inventory: occupancy and RevPAR are not observed; only the
  labelled index and scenario forms exist (see KPI definitions).
- Partial years (2015 Jul–Dec, 2017 Jan–Aug): no annual totals;
  year-over-year only in the Jul 2016–Aug 2017 overlap, and City
  year-over-year bases in late 2015 are low, so early City growth
  rates are inflated by the base.
- Edge truncation: night-dates before 2015-08-01 and after 2017-08-31
  are flagged and excluded from headline series and the index
  reference.
- Cleaning: adr ≤ 0 / zero-night rules and counts are in the headline
  table above; duplicates are kept and counted (31,994 exact
  duplicates in the raw file); cancelled-booking attributes are as
  last recorded before arrival.
- Currency is not stated in the source; all money figures are
  currency units as recorded. Seasonality has at most two
  observations per calendar month.

## Methods note

Night-date grain for room-nights/ADR/revenue/index; arrival-cohort
grain for cancellations and mix; ISO weeks; complete-week
week-over-week and 4-week rolling figures with bases printed. SQL
queries Q1–Q8 in `src/sql_queries.py` are the production path for the
daily/weekly/cancellation/mix aggregates, verified against pandas in
tests. Aggregates are computed from the committed slim extract, and
`--offline` rebuilds them byte-identically.
