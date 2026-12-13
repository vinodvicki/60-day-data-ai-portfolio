# Day 36 — insights summary (every number traces to a committed CSV)

Caveats first, in substance: two properties in different markets (Algarve
resort vs Lisbon city), not a competitor set; `adr` is the achieved/booked
PMS per-night rate — not a published rack/BAR rate, not scraped/live
competitor pricing, no scraping done; cancelled/no-show rates were never
realised and realised ADR is a survivor rate; no occupancy denominator, so
no RevPAR/MPI/ARI/RGI; currency units as recorded; channel gaps are gross
(no taxes/fees/commissions), never net; 2015-07–2017-08 vintage with ≤3
observations per calendar month and a scenario forecast, not a promise;
room-type codes anonymised/property-specific, within-hotel only; filters
(`nights > 0 AND 0 < adr ≤ 1,000`) audited, upper bound excludes zero
realised bookings; associations only, no causal claims, no individual-guest
pricing; arrival-cohort grain, not Day 34 night-grain ADR.

## Rate positioning over time (`monthly_adr_index.csv`, `seasonality_profile.csv`)

Whole-window realised ADR: Resort 97.60 (28,270 eligible realised bookings,
118,873 room-nights, index 94.7), City 107.92 (45,149, 133,386, index
104.7), combined 103.05. Including `adr ≤ 0` stays: Resort 96.77, City
106.50 (`cleaning_audit.csv`). The annual average hides a seasonal flip:
Resort mean monthly ADR peaks in August at 174.91 (mean index 120.5, 3 obs)
and troughs in January at 49.43 (72.4, 2 obs); City's relative position is
strongest in November (index 123.4, ADR 85.29) and weakest in August (77.3,
ADR 113.20) — the combined average sits closer to whichever property sold
more room-nights that month. YoY (14 matched months only): mean +13.1%
Resort, +20.2% City; Aug 2017 Resort 195.42 (+10.5%), City 135.18 (+13.0%).

## Room types (`room_type_premiums.csv`)

Base code A at both hotels (modal eligible realised code; Resort n=16,567,
City n=34,529, no tie; base premium 0% by construction). Largest premiums
among non-small slices: Resort H +145.1% (ADR 195.57, n=350), G +109.5%
(167.17, n=937), C +107.0% (165.18, n=601), F +79.1% (142.88, n=891);
City G +130.3% (225.78, n=313), F +91.8% (188.07, n=1,060), E +59.1%
(155.93, n=1,011), D +29.7% (127.11, n=7,513), B −8.0% (90.21, n=717).
Codes B/L/P (Resort) and C/P (City) are small-n, flagged and unranked.
Same letter ≠ same product across hotels.

## Channel parity and segment (`channel_parity.csv`, `segment_adr.csv`)

Gross achieved-rate parity vs Direct = 100 (Direct ADR Resort 119.86,
n=6,309; City 120.91, n=5,072): TA/TO Resort 79.5 crude → 80.7
month-standardised; City 88.6 → 88.9. Corporate Resort 45.3 → 67.2: much of
the crude gap is arrival-month mix, and the standardised gap still mixes
room-type/lead-time composition — associational only. Corporate City
74.0 → 73.4. GDS City only: 104.6 → 107.1 (n=152, 7 months dropped, weight
covered 0.818); Resort GDS absent, not zero. Undefined (5 bookings) flagged
small-n, no standardised value, unranked. Segment (separate taxonomy):
Direct segment ADR Resort 128.80 / City 121.67; Online TA 113.56 / 116.70;
Groups 67.92 / 87.74 with did-not-stay 42.4% / 68.9% (heavily selected
survivor rates); Complementary eligible share only 16.1% / 6.5%, so its
"ADR" (27.59 / 39.19, small-n) is meaningless without that share.

## Lead time and other booking conditions (`lead_time_curve.csv`, `booking_conditions.csv`)

Realised ADR is a survivor curve: City 366+ days realised 110.67 vs booked
82.88 at 71.1% did-not-stay; 0–7 days realised 109.25 vs booked 109.57 at
12.2%. Resort rises from 81.94 (0–7) to ~103.5 (31–180) then falls to 66.76
at 366+ (n=232). The realised–booked gap at long lead is largely
cancellation selection, not a pricing lever. Deposit: Non Refund 14,587
bookings, 99.36% did not stay; realised ADR (Resort 72.25 n=69, City 101.41
n=24) is flagged small-n — booked ADR (66.96 / 96.37) is the informative
cut. Meal gaps partly reflect rate-plan bundling (HB Resort 118.82 vs BB
88.70; meal Undefined 1,169 bookings, all Resort, ADR 100.29). Weekend
exposure is booking-level (mixed Resort 99.28 vs all-weekday 90.93 vs
all-weekend 84.04; City all ≈107.5–108.8) — a booking's single `adr` is
never split into invented nightly prices. LOS: Resort ADR rises to ~102 at
4–7 nights then dilutes to 67.42 at 15+ (n=148); City is flat ≈107–110
until 15+ (94.48, small-n).

## Forecast scenario (`forecast_monthly.csv`, `forecast_scores.csv`, `forecast_backtest.csv`)

9-origin rolling backtest (Aug 2016–Apr 2017, h=1–4), pooled MAPE:
Resort seasonal-naive-with-drift 6.91% (winner), damped Holt-Winters on log
ADR 8.64%, plain seasonal-naive reference 10.60%; City drift 10.57%,
Holt-Winters 10.59% — gap < 0.1 pp, pre-registered tie rule gives headline
to the simpler drift method — plain reference 14.11%. Headline Sep–Dec 2017
scenario (currency units as recorded, 80% backtest-residual interval,
9 origins): Resort Sep 108.52 [100.20, 116.16], Oct 75.94 [69.35, 84.38],
Nov 58.99 [53.57, 65.93], Dec 84.14 [75.68, 93.58]; City Sep 144.51
[120.17, 148.14], Oct 134.90 [112.52, 135.71], Nov 117.28 [99.79, 115.49],
Dec 117.31 [95.10, 113.66]. Note some point forecasts sit near/above their
interval high because drift extrapolates strong YoY growth while backtest
residuals were mostly negative — exactly why this is labelled **scenario,
not promise**, with the loser's forecasts published alongside. Final drift
Resort +13.09%, City +20.23%; Holt-Winters final parameters in
`forecast_scores.csv`.

## Audit note

The brief's "`adr ≤ 0` Check-Out = 1,067" anchor was wrong: live file
measures 1,747 (City 1,079 + Resort 668), matching the brief's 2,781
room-nights. Exact duplicates measured 31,994 (kept). Both are recorded in
`cleaning_audit.csv` / `data/data_source.json`, not forced to the brief.
