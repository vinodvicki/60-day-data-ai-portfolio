# Day 44 — Network Intrusion Detection: Insights

Data: RT-IoT2022 (UCI id 942, CC BY 4.0), 123,117 flows fetched
2026-12-21; analysis population 18,262 distinct patterns after
conflict-drop (611 rows) and exact dedup (104,244 duplicates).
Winner HistGradientBoosting, threshold 0.379 from validation
FPR ≤ 1% rule. Test: TP 1,258 FP 21 TN 2,370 FN 6 (patterns).

## Finding 1 — The benchmark is 85% duplicates (Q3)

DOS_SYN_Hping: 94,659 flows → 57 patterns. Nmap scans: 6,630 flows
→ 440 patterns. Distinct-pattern attack share is 34.5%, while flow
share is 89.8%. Row-level random splits on this benchmark measure
memorisation of identical flows; pattern-level splitting is the
minimum honest protocol, and effective sample sizes are pattern
counts, not flow counts.

## Finding 2 — Within-benchmark detection is near-ceiling (Q1)

Test precision 0.984, recall 0.995, FPR 0.88%, PR-AUC 0.99962,
ECE 0.0032. Baselines: prevalence PR-AUC 0.345, 6-feature logistic
0.721 (test) with 45.2% recall at its FPR-capped threshold, full
logistic 0.961 PR-AUC / 63.9% recall. Tree ensembles on the full
flow statistics separate these staged attacks from these three
devices almost perfectly — within the testbed.

## Finding 3 — Errors are concentrated, not uniform (Q2)

False positives: Wipro_bulb FPR 6.82% (3/44) vs MQTT_Publish 0.12%
(1/828); Thing_Speak 1.12% (17/1,519), mostly short DNS-like flows.
False negatives: five ARP_poisioning, one Slowloris. Seven attack
categories show 100% recall but five have ≤16 test patterns (Wilson
intervals in `category_metrics.csv`); ARP_poisioning 99.53%
(1,053/1,058) is the only large-n attack estimate.

## Finding 4 — Timing cadence is the load-bearing signal (Q3)

Permutation importance: `flow_iat.min` 0.169 vs next-best 0.0006.
Normal-device medians ~181–195 vs attack medians ~6–21. Removing
window-size or `service` fingerprints does not hurt (test PR-AUC
0.99950 / 0.99953), but a model leaning on inter-arrival cadence of
three specific devices may not transport to other devices or
jittered attacks.

## Finding 5 — Unseen categories are the real test (Q4)

Leave-one-attack-type-out recall: Slowloris 99.1% (106/107),
ARP_poisioning 70.7% (748/1,058). Leave-one-normal-device-out FPR:
Thing_Speak 1.45%, MQTT_Publish 1.81%. Novel attack families and
novel devices — not held-out rows of known ones — are where this
approach would fail first.

## Recommendation

For any real trial: budget by false alerts, not PR-AUC. At 1%
attack prevalence the scenario precision is 0.534 and at 0.1% it
is 0.102 (~88 false alerts per 10,000 flows). Next steps would be
per-device baselining, thresholding to an alert budget, temporal/
session-grouped evaluation on captured traffic with timestamps,
and drift monitoring — none of which this benchmark can validate.

## Limitations

One IoT lab, staged tools, three normal patterns, duplicate-heavy
flows, fingerprints, tiny rare categories, no time/session/IP
structure. Not a production IDS; not real-network performance.
