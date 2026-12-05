# Day 28 — Taxi Demand Hotspot Prediction: Insights Summary

**Scope:** September 2026, yellow taxi only, NYC. **3,870,742 trips**
kept (3,876,044 loaded; 22 spillover + 5,280 zones 264/265 dropped),
**263 ranked zones**, **720 hours**. Every number below is traceable
to `data/processed/zone_hour.csv`, `hotspot_summary.csv`,
`forecasts.csv`, `metrics.csv` or `taxi_hotspots.sqlite`.

## Top-10 zones by total September pickups

| Rank | Zone | Borough | Total pickups | Hotspot hours | Hotspot share |
|---|---|---|---|---|---|
| 1 | Upper East Side South (237) | Manhattan | 172,832 | 7 | 0.97% |
| 2 | Upper East Side North (236) | Manhattan | 155,118 | 4 | 0.56% |
| 3 | JFK Airport (132) | Queens | 151,618 | 17 | 2.36% |
| 4 | Midtown Center (161) | Manhattan | 145,110 | 41 | 5.69% |
| 5 | Penn Station/Madison Sq West (186) | Manhattan | 119,790 | 9 | 1.25% |
| 6 | Lincoln Square East (142) | Manhattan | 111,323 | 19 | 2.64% |
| 7 | Midtown East (162) | Manhattan | 111,132 | 33 | 4.58% |
| 8 | East Chelsea (68) | Manhattan | 106,250 | 22 | 3.06% |
| 9 | East Village (79) | Manhattan | 104,097 | 37 | 5.14% |
| 10 | Times Sq/Theatre District (230) | Manhattan | 104,083 | 31 | 4.31% |

**Busiest zone-hour of the month:** East Village (79), Sun Sep 13
01:00, **794 pickups**. The top 10 zones take 33.1% of all trips;
Manhattan takes 87.4%. LaGuardia Airport (138) has 100,039 pickups
(rank 12). Four zones had zero pickups all month.

## Hourly profile

Citywide hourly mean: **5,376 pickups/hour** (peak hour: Sep 17
19:00, 11,747 pickups; trough hour-of-day: 04:00, mean 1,074).
Weekday 17:00–19:00 averages **8,941**/hour vs 07:00–09:00 at
**5,470**/hour — the PM peak dominates the AM peak. Saturday
00:00–02:00 averages **5,988**/hour (late-night weekend demand);
Sunday 04:00–06:00 averages **1,751**/hour (the weekly trough).
Weekday and weekend hourly means are close overall (5,361 vs 5,417)
— the difference is *when* demand lands, not how much.

## Forecast results (test week Sep 24–30, n = 168 hours)

Citywide:

| Method | MAE | RMSE | Bias (actual − forecast) |
|---|---|---|---|
| Seasonal naive (lag-168) | 557.39 | 740.91 | −50.90 |
| Hour-of-week profile | 493.66 | 741.45 | +250.79 |
| Flat hourly-mean baseline | 2,455.25 | 2,959.16 | +256.92 |

**Success bar: PASSED.** Seasonal naive beats the flat-mean baseline
on citywide test-week MAE (557.39 vs 2,455.25, a 77% reduction), so
the forecast claim is supported. The profile method beats seasonal
naive citywide (493.66 vs 557.39) and in 15 of the 21 reported
series. Per-zone seasonal-naive MAE for the top 20 ranges from 17.0
(zone 48, Clinton East) to 62.2 (Midtown Center, 161) — the busiest,
spikiest zone is also the hardest to forecast. Bias is small for
seasonal naive (−50.90 citywide: slight over-prediction) and positive
for the profile (+250.79: under-prediction).

**Labor Day effect (reported separately, per the plan):** Sep 7
(Labor Day) totalled 95,915 trips vs 121,806 on Sep 14. A lag-168
diagnostic for Sep 14 — forecast = Sep 7 actuals — gives citywide
MAE **1,591.7** vs 833.8 for Sep 21 and 877.0 for Sep 28, with bias
**+1,078.8** (under-prediction). Sep 14 inherits the holiday dip, as
predicted; it is a diagnostic on the training window, not part of
the test-week backtest.

## Finding 1 — Persistent hotspots are Manhattan core + the airports

Volume and relative spikes point at the same small set of zones:
Upper East Side South/North, Midtown Center/East, East Village,
Times Sq, Penn Station, JFK. But volume ≠ spikiness: the #1 volume
zone (237) spends only 0.97% of its hours in hotspot status, while
Midtown Center (161, #4 by volume) spends 5.69% — the highest share
in the top 10 — and Williamsburg (North Side, 255) has the highest
share overall at 5.97% (43 of 720 hours). Only 1,410 of 189,360
zone-hours (0.74%) are in hotspot status at all. A dispatcher needs
both rankings: volume tells you where cars are always needed,
hotspot share tells you where demand *surges* relative to normal.

## Finding 2 — Demand has a PM peak and a late-night weekend tail

The day is shaped by the 17:00–19:00 weekday peak (8,941/hour, 63%
above the 07:00–09:00 AM peak) and by Friday–Saturday late night
(Saturday 00:00–02:00 at 5,988/hour, while the Sunday 04:00–06:00
trough falls to 1,751). The single busiest zone-hour of the month is
a Saturday-night hour (East Village, Sun 01:00, 794 pickups), not a
weekday rush hour. Pre-positioning on a weekday-only schedule would
miss the week's sharpest spike.

## Finding 3 — One month of history supports an hourly forecast, with the profile ahead

Seasonal naive beats the flat baseline by 77% citywide, and the
hour-of-week profile beats seasonal naive in 15 of 21 series —
averaging three training weeks per slot beats copying last week,
even with only 3 observations per slot. But errors scale with
volume and spikiness: Midtown Center's seasonal-naive MAE (62.2) is
nearly 4× Clinton East's (17.0). The forecast is usable for
pre-positioning in the top zones; it is not precise enough to
promise a zone-hour count, and it says nothing about thin zones
(mean < 5/hour), which get no per-zone error row by design.

## Recommendation — pre-position for the PM peak and Saturday late night first

Stage cars in **Midtown Center (161), East Village (79) and Times
Sq/Theatre District (230) for 17:00–19:00 on weekdays and
22:00–02:00 on Friday–Saturday**, keep a standing allocation at
**JFK Airport (132)** for steady all-day volume, and use the
hour-of-week profile (not last week alone) as the dispatch baseline
— it was the more accurate method on the test week. Do not dispatch
on the forecast for Mondays after a holiday (Sep 14 ran ~2× the
normal Monday error) or for thin zones where no per-zone error is
reported.

## Limitations (in full)

- One month only (September 2026), yellow taxi only — not a claim
  about other months, green taxis or FHV.
- No GPS in the data (zone IDs only): the map is a zone choropleth,
  not a point map; 4 zones had zero pickups all month.
- Thin zones (mean hourly pickups < 5) are excluded from per-zone
  forecast errors; the profile method rests on 3 training
  observations per hour-of-week slot.
- The forecast is a one-week backtest (Sep 24–30), not a live
  prediction; Labor Day sits in the training window and Sep 14
  inherits its dip.
- The TLC accuracy disclaimer applies: the trip data was collected
  and provided by TPEP technology providers, not created by TLC, and
  TLC makes no representation as to its accuracy.
- **Size deviation (documented):** `zone_hour.csv` (4,739,417 bytes)
  and `taxi_hotspots.sqlite` (7,536,640 bytes) exceed the 1 MB
  per-file rule because September has 100,653 non-zero zone-hours;
  no rows were dropped to fit. See `data/README.md`.
