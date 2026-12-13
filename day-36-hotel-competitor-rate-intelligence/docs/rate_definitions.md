# Day 36 — rate definitions, audit summary, caveats, forecast method

## Definitions (plan §2.2, implemented exactly in `src/rate_metrics.py`)

- **Grain: arrival-cohort booking grain.** Each booking (all its nights and
  its single `adr`) is attributed to its arrival month, 2015-07 … 2017-08
  (26 complete arrival months). Monthly ADR therefore differs slightly from
  Day 34's night-date-grain ADR (City 107.92 / Resort 97.60 / combined
  103.05 whole-window magnitude check) — never forced to match, never
  presented as matching.
- `nights = stays_in_weekend_nights + stays_in_week_nights`; rooms-revenue
  proxy = `adr × nights` (rooms only; no taxes/fees/F&B/commissions).
- **Headline ADR (room-night-weighted):** `Σ(adr × nights) / Σ(nights)` over
  the slice — the only mean ADR used for index, premiums and parity.
  Booking-weighted mean `mean(adr)` and median booking ADR are secondary,
  always labelled, never shown alone; medians do not aggregate — SQL/Power BI
  carry sums/counts, median is a precomputed reference column only.
- **Realised** = `reservation_status = "Check-Out"` (75,166 before filters);
  **booked** = all 119,390 bookings, same filters, labelled sensitivity only,
  never averaged with realised. Realised ADR is a survivor rate.
- **Eligibility (both populations):** `nights > 0 AND 0 < adr ≤ 1,000`.
  Audit (`data/processed/cleaning_audit.csv`, per hotel × population):
  realised eligible 73,419 of 75,166 (Resort 28,270/28,938; City
  45,149/46,228); excluded realised 1,747 — all of them `adr ≤ 0` Check-Out
  bookings (the brief's 1,067 was a miscount; 2,781 room-nights); `adr > 1,000`
  excludes 1 booked and **0 realised** bookings, so the upper bound cannot
  move headline realised ADR; zero-night 715 (680 Check-Out, all also
  `adr ≤ 0` in the realised cross-tab — overlaps are cross-tabbed, never
  summed from marginals). Exact duplicates 31,994 kept/counted.
- **Include-`adr ≤ 0` sensitivity:** whole-window realised ADR including
  non-positive-rate stays: Resort 96.77 vs headline 97.60; City 106.50 vs
  107.92 (one labelled line, not charted).
- **Rate index vs combined two-property market (=100):**
  `100 × hotel monthly ADR / combined monthly ADR`; room-night-weighted
  average of the two hotel indices = 100 every month (unit-tested).
- **Channel parity vs Direct = 100** per hotel, crude and arrival-month
  standardised (direct standardisation to the hotel's pooled monthly
  room-night distribution; months where a channel has zero eligible
  room-nights dropped with weights renormalised, months dropped + weight
  covered printed; Undefined and absent Resort GDS have no standardised
  value). Standardisation removes arrival-month mix only.
- **Room-type premium** `100 × (ADR_code / ADR_base − 1)`, base = modal
  reserved code among eligible realised bookings: **A at both hotels**
  (Resort n=16,567; City n=34,529; no tie). Within-hotel only.
- **Lead-time bands** 0–7, 8–30, 31–90, 91–180, 181–365, 366+ days.
  **Small-slice flag** `< 100` eligible realised bookings → shown with n,
  hatched in charts, excluded from rankings and headline sentences.

## Forecast method (plan §2.4)

Monthly room-night-weighted realised ADR per hotel (26 points); Sep–Dec 2017
scenario h=1–4. Candidate A seasonal-naive-with-drift
(`ADR(origin+h−12) × (1+drift)`, drift = mean YoY growth over matched months
at the origin); candidate B damped Holt-Winters on log ADR (additive
seasonality on log scale, error-correction recursions, first-12-months
initialisation, bounded grid α/β/γ/φ chosen by one-step SSE on log ADR; no
lognormal bias correction — exponentiated log forecast ≈ median). Plain
seasonal-naive is a no-trend reference, not headline-eligible. Rolling-origin
backtest: **9 origins** (Aug 2016–Apr 2017), h=1–4, MAE/RMSE/MAPE/sMAPE
published; primary metric pooled MAPE; headline = lower pooled MAPE of A vs
B, gap < 0.1 pp → A. Result: Resort A 6.91% vs B 8.64% (A wins); City A
10.57% vs B 10.59% (tie rule → A); plain reference Resort 10.60%, City
14.11%. Final drift Resort +13.09%, City +20.23%; final Holt-Winters
Resort α=0.60 β=0.01 γ=0.50 φ=1.00, City α=0.35 β=0.01 γ=0.50 φ=1.00.
Intervals: empirical 80% backtest-residual interval (9 origins),
`forecast × (1+q10(r))` to `forecast × (1+q90(r))`, r = (actual−forecast)/
forecast — ≈80% coverage on the backtest residuals themselves by
construction, indicative, not validated coverage. **Scenario, not promise**;
never a pricing recommendation. The loser's forecasts are published too.

## SQL / Power BI notes

Q1–Q8 in `src/sql_queries.py` (sqlite3 in-memory over the slim extract);
Q3 base code is a bound parameter computed once in pandas; standardised
parity and median ADR are pandas-only, documented as such. Parity with
pandas is test-enforced (counts exact, ADR/index tolerance 1e-4). Power BI
facts are additive-only with a `population` column; DAX in
`docs/power_bi_measures.md`; no `.pbix` built or claimed.

## Caveats (full list, plan §8.1)

1. Two properties only, different markets (Algarve resort vs Lisbon city) —
   not a competitor set; gaps mix market, property and mix effects. Index
   named "rate index vs combined two-property market (=100)", never ARI/MPI/RGI.
2. `adr` is the achieved/booked per-night PMS rate — not a published rack/BAR
   rate, not scraped/live competitor pricing, not a future quote. No scraping.
3. Cancelled/no-show rates never realised; booked ADR is an on-books
   sensitivity; realised ADR is a survivor rate, selection differs by slice.
4. No occupancy denominator → no occupancy %, RevPAR, MPI/ARI/RGI.
5. Currency unstated — currency units as recorded; no €/$.
6. No taxes/fees/commissions/F&B/refunds — channel gaps are gross, never net.
7. 2015-07–2017-08 vintage, partial years, ≤3 obs per calendar month;
   forecast is a backtested scenario on 26 points, not a promise.
8. Room-type codes anonymised/property-specific — within-hotel only.
9. Filters exclude `adr ≤ 0` / zero-night / `adr > 1,000` with audited
   counts; complimentary-type stays sit in the excluded set; the upper bound
   excludes zero realised bookings.
10. Associations only — no causal claims; no individual-guest pricing.
    Arrival-cohort grain stated; not Day 34 night-grain ADR.
