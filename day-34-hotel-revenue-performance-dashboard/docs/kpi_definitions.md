# KPI definitions — Day 34 Hotel Revenue Performance Dashboard

Data: Antonio, N., de Almeida, A. & Nunes, L. (2019). Hotel booking
demand datasets. *Data in Brief*, 22, 41–49. DOI 10.1016/j.dib.2018.11.126
(CC BY 4.0), via the TidyTuesday mirror (2020-02-11).

ADR and revenue are in **currency units as recorded** — the source does
not state a currency, so no currency symbol is attached anywhere.

## The occupancy honesty core

Booking data records rooms **sold**, never rooms **available**. Neither
hotel's room count is in the dataset or the paper, so true occupancy
and true RevPAR are **not observed**. Exactly three forms are used:

| Form | Definition | Labelling |
|---|---|---|
| Occupied room-nights (observed, headline) | Per hotel per night-date: Check-Out bookings covering that night, nights > 0, any adr (a zero-rate room is still occupied) | "occupied room-nights" |
| Occupancy index (proxy) | 100 × occupied room-nights in period / (reference daily × days in period). Reference daily = per-hotel 95th-percentile daily occupied room-nights over night-dates 2015-08-01–2017-08-31 (numpy linear interpolation): **Resort Hotel 183, City Hotel 224**. The index can exceed 100 on peak days. No combined two-hotel index (references differ) | "occupancy index (95th-percentile day = 100)", reference printed wherever it appears |
| Scenario occupancy / scenario RevPAR (assumption-driven) | For an explicit assumed room count R over D days: scenario occupancy = occupied room-nights / (R × D); scenario RevPAR = rooms-revenue proxy / (R × D) | Every instance labelled "scenario — assumes R rooms (not in source data)"; if R is below the max daily occupied room-nights in the period, the assumption is flagged impossible |

Scenario RevPAR is not exactly ADR × scenario occupancy, because
headline ADR's denominator excludes adr ≤ 0 nights while occupied
room-nights include them. Both formulas are printed; neither is forced
to match.

True occupancy and true RevPAR would require daily available-room
inventory per hotel (rooms in service, out-of-order rooms), which this
dataset does not contain.

## Two time grains, kept separate

- **Night-date grain** (occupied room-nights, ADR, revenue proxy,
  occupancy index, scenario figures): each Check-Out booking is
  expanded over nights [arrival_date, arrival_date + nights).
  Month-boundary stays are attributed to the nights actually stayed.
- **Arrival-cohort grain** (bookings, cancellations, lead time,
  channel/segment mix of demand, length of stay): grouped by arrival
  date/week/month. The cancellation rate by arrival cohort answers "of
  bookings due to arrive that week, how many never stayed?"

Weeks are ISO weeks (Monday start). Partial weeks (not fully inside
the window) are flagged and excluded from week-over-week, rolling and
benchmark computations. Night-dates before 2015-08-01 and after
2017-08-31 are edge-truncated (pre-window arrivals are absent; the
late tail is only departures) and flagged `is_edge_truncated` in the
daily file; headline series and the occupancy-index reference use
2015-08-01–2017-08-31.

## Cleaning rules (fixed before results were seen, counts measured)

| Rule | Headline treatment | Measured count |
|---|---|---|
| Check-Out, nights = 0 | 0 occupied room-nights; excluded from per-night denominators; still counted in booking counts | 680 bookings |
| Check-Out, nights > 0, adr ≤ 0 | Room-night counts as occupied; excluded from headline ADR numerator and denominator and from headline revenue proxy | 1,067 bookings, 2,781 room-nights (Resort 1,014; City 1,767) |
| Check-Out, adr > 1000 | Stays in headline ADR/revenue; no winsorising | 0 Check-Out bookings — the single adr = 5,400 booking in the source is Canceled, so the excl-extreme sensitivity equals the headline |
| Cancelled / No-Show | Zero occupied room-nights, zero revenue proxy; Σ adr × nights (nights > 0, adr > 0) reported separately as cancelled value at booked rate (proxy) | 154,217 cancelled room-nights; 16,727,237.12 currency units at booked rate |
| Exact duplicate rows | Kept (identical-looking rows can be legitimate separate bookings) | 31,994 exact duplicates in the raw file; never deduplicated |
| `NULL` strings in country | Parsed deliberately as the category "NULL", never as float NaN | 488 bookings |
| Party-size outliers | Kept; median party/length figures reported beside means | Adults max 55 in source |

## KPI table

Notation: nights = stays_in_weekend_nights + stays_in_week_nights;
Check-Out ⇔ is_canceled = 0 ⇔ reservation_status = "Check-Out";
is_canceled = 1 is Canceled (43,017) + No-Show (1,207) = 44,224 (37.0%).

| KPI | Formula | Grain / population |
|---|---|---|
| Occupied room-nights | Check-Out bookings covering the night-date | Night-date × hotel |
| ADR-eligible room-nights | Occupied room-nights from Check-Out bookings with adr > 0 | Night-date × hotel |
| Rooms-revenue proxy (headline) | Σ adr over ADR-eligible room-nights (rooms only, never "total revenue") | Night-date × hotel |
| ADR (headline) | Revenue proxy / ADR-eligible room-nights — night-weighted, never the plain mean of booking adr | Any slice; eligible nights printed |
| ADR sensitivity (incl. invalid) | Σ adr × nights / Σ nights over Check-Out bookings with nights > 0, including adr ≤ 0 | Hotel total |
| ADR sensitivity (excl. extreme) | Headline formula additionally excluding adr > 1000 | Hotel total |
| Median booking ADR | Median booking-level adr, Check-Out, nights > 0, adr > 0 | Arrival cohort × hotel |
| Occupancy index | See honesty core above | Night-date period × hotel |
| Scenario occupancy / scenario RevPAR | See honesty core above | Selected period × hotel × assumed R |
| Bookings / arrivals | Count by arrival date | Arrival cohort × hotel |
| Cancellation rate | Mean of is_canceled; Canceled and No-Show rates split via reservation_status | Arrival cohort × hotel and slices |
| Cancelled room-nights | Σ nights over is_canceled = 1 | Arrival cohort × hotel |
| Cancelled value at booked rate (proxy) | Σ adr × nights, is_canceled = 1, nights > 0, adr > 0 | Arrival cohort × hotel |
| Channel / segment mix | Shares of bookings, occupied room-nights generated by the cohort, and revenue proxy by distribution_channel and by market_segment (both taxonomies, never merged); top-10 origin countries + Other, tie-break share desc then country asc | Arrival cohort × hotel |
| Cancellation rate by slice | Mean is_canceled within channel / segment / deposit type / lead-time bucket (0–7, 8–30, 31–90, 91–180, 181+) / customer type; slice n printed, n < 100 flagged small_n. Association only | Arrival cohort × hotel |
| Lead time | Median + IQR (mean also shown, labelled skewed) | Arrival cohort × hotel, and by channel |
| Length of stay | Median + mean nights, Check-Out; weekend-night share | Arrival cohort × hotel |
| Guests per occupied room | Σ (adults+children+babies) × nights / occupied room-nights, Check-Out | Arrival cohort × hotel |
| Repeat-guest share; requests/parking per booking | Mean is_repeated_guest; mean total_of_special_requests; mean required_car_parking_spaces | Arrival cohort × hotel |
| Room-type change share | Share of Check-Out bookings with assigned ≠ reserved room type (labelled "change", never "upgrade" — code ordering is anonymised) | Arrival cohort × hotel |
| Weekday profile | Mean daily occupied room-nights, pooled ADR and mean occupancy index by weekday over non-edge night-dates | Night-date × hotel |
| Week-over-week %; 4-week rolling mean | Complete ISO weeks only; base printed beside every % change | Weekly night grain × hotel |
| Year-over-year % | Same month vs prior year, only Jul 2016–Aug 2017 overlap, base printed (2015 = Jul–Dec, 2017 = Jan–Aug; no annual totals) | Monthly × hotel |
| Seasonal-naive benchmark | Forecast(t) = actual(t−52) weekly occupied room-nights, final 52 complete weeks, MAE/MAPE vs naive t−1. A benchmark, not a forecasting model | Weekly × hotel |

Combined two-hotel totals are shown only for additive quantities
(bookings, occupied room-nights, revenue proxy) and night-weighted ADR
/ overall cancellation rate, always labelled "both hotels combined"
with per-hotel figures beside them. There is no combined occupancy
index and no combined scenario occupancy.
