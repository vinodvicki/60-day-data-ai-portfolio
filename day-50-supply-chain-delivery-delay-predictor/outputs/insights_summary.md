# Day 50 — Insights summary

Cargo 2000 airfreight (UCI 382, CC BY 4.0), 3,942 shipments, label =
outgoing-leg effective total > planned total (28.03% late).
Booking-time features only; all actual durations excluded.

## Finding 1 — Hop count is not a risk signal; planned stage mix is

Late rate is flat by outgoing hops (1 hop 583/2,097 = 27.8%, 2 hops
515/1,819 = 28.3%) and the hops ≥ 2 rule scores test PR-AUC 0.276,
below the 0.280 prevalence baseline. A random forest on planned
stage shares/totals reaches test PR-AUC 0.564 (95% CI [0.506,
0.628]); the outgoing delivery-stage (DLV) share of planned duration
is the dominant permutation feature (0.070).

## Finding 2 — Tight plans overrun; overruns are long

Shortest-planned-quartile outgoing legs are late 41.4% (82/198 test)
vs 22.8% (45/197) in the longest quartile. Median overrun among the
1,105 late shipments is 2,766 minutes (46.1 h), against a median
planned outgoing leg of 7,178 min — plans carry large buffers and
still overrun on more than a quarter of shipments.

## Finding 3 — Small alert budgets triage well; threshold alerts do not

Precision@5% = 30/39 = 0.769 and precision@10% = 59/79 = 0.747
(2.67× prevalence) on the 789-shipment test split. The
validation-chosen 5:1-cost threshold (0.210) instead alerts on
54.2% of shipments for precision 0.388 / recall 0.751. Calibration
is already reasonable (Brier 0.1685 → 0.1684 after Platt). At 10%
prevalence the same threshold's precision would fall to 0.153.

## Recommendation

Spend monitoring effort by ranked score (top 5–10%), audit
shortest-planned-quartile route maps and high-DLV-share plans first,
and set buffers from observed overrun quantiles per segment — then
A/B test each change live. These are hypotheses from one historical
dataset, not proven interventions.

## Limitations

One forwarder, five months, airfreight only, anonymised; "late" =
route-map overrun, not customer lateness; no timestamps (no drift
check); masked airport IDs excluded; cost ratio assumed; not a
production system. Full detail: `docs/methods_and_caveats.md`.
