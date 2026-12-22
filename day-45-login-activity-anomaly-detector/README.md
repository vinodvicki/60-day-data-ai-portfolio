# Day 45 — Login Activity Anomaly Detector

Can per-user-history anomaly scoring beat hand-written rules for
flagging suspicious logins, and what alert volume does a
false-positive budget imply? This project answers that question on a
**synthetic** login log with exact ground truth: causal per-user
history features, a pre-registered rule baseline, unsupervised and
supervised models, a validation-frozen threshold, reason codes, and
held-out-type / parameter-shift / unseen-user sensitivities.

**Read this first: synthetic data only.** The log is fabricated by the
committed generator (seed 42): 400 pseudonymous users
(`user_001`…`user_400`), IP addresses only from the RFC 5737
documentation blocks (TEST-NET-1/2/3), fictional regions
`region_a`…`region_h`, simulated timestamps. **No number here
estimates performance on a real identity provider, and no threshold
here should be deployed anywhere.** Circularity caveat: the detector
is evaluated on the same generator family that produced its training
data; the S1–S3 sensitivities probe that, they do not remove it.
Roadmap "NLP" is boilerplate: login logs have no free text, there is
no NLP component, and the deterministic reason codes are
explainability, not NLP.

**Decision point.** Each event is scored *as observed*, after the
attempt completes, because the anomaly types are defined on completed
attempts (bursts of failures, a success from a new device). But the
current event's own `auth_result` is **not** a feature: it is part of
the label definition, so feeding it in would leak and flatter every
score. Only *prior* outcomes enter features. A pre-auth deployment
(scoring before the result is known) is a different, harder problem
and is not evaluated.

![Dashboard](screenshots/dashboard.png)

## Data (synthetic, `synthetic: true`, seed 42)

- Generator in [`src/data_pipeline.py`](src/data_pipeline.py)
  (NumPy PCG64, seed 42) regenerates the data byte-identically
  offline; provenance and full parameters in
  [`data/data_source.json`](data/data_source.json) and
  [`data/README.md`](data/README.md). No network fetch exists in this
  project at all (`requests` is pinned for cross-day consistency and
  unused).
- Calendar (simulated, naive UTC): burn-in 2025-09-01–09-14
  (8,326 normal events, no anomalies, history only), train
  2025-09-15–11-23 (42,461 events, 1,061 anomalies, 2.50%),
  validation 2025-11-24–12-21 (16,719 events, 408 anomalies, 2.44%),
  test 2025-12-22–2026-01-18 (17,099 events, 374 anomalies, 2.19%).
  Total 84,605 events, 82,762 normal. Same 400 users in all splits
  by design; unseen-user generalisation is sensitivity S3, and
  new-joiner cold start is not evaluated.
- Five injected anomaly types (episodes): T1 brute-force burst,
  T2 impossible travel, T3 unusual hour, T4 new device + new IP,
  T5 success after failures. Test counts: T1 90, T2 69, T3 84,
  T4 61, T5 70.
- Hard negatives at comparable rates, so novelty alone cannot win:
  legitimate travel 717 events (0.87% of normal), VPN egress 624
  (0.75%), VPN neighbour flip-flop 179 (0.22%), DHCP change 248
  (0.30%), device replacement first-seen 114 (0.14%), office late
  nights 860 (1.04%), typo retries 1,924 (2.32%).
- Committed data: raw log + separate labels as 15,000-row gzip parts
  under `data/raw/` (each <1 MB, `data/` total 2.6 MB), processed
  CSVs under `data/processed/`. Labels never enter the feature table.

## Headline findings (synthetic; read the caveat above first)

1. **ML beats the rules by a wide margin here.** Winner by
   pre-registered full-validation PR-AUC: HistGradientBoosting
   (max_leaf_nodes 31, learning_rate 0.06, max_iter 300), validation
   PR-AUC 0.9623 vs logistic regression 0.8228 (C=0.1;
   calibrated-score PR-AUC 0.822837 — grid selection used raw
   ranking scores, 0.824251 for C=0.1, and logit clipping in Platt
   calibration creates ties that move logistic AP by ≈0.0014;
   winner and threshold are unaffected, see methods doc),
   IsolationForest (normal-only train) 0.6740, rules R1–R7 0.2717,
   prevalence floor 0.0244. The trivial-separability guard
   (validation PR-AUC ≥ 0.98) did not trip, but 0.962 is high: some
   injected types are easy for this generator (finding 3).
2. **At the frozen threshold, test precision 0.667, recall 0.933,
   FPR 1.04%.** Threshold 0.040582 chosen on val-B only (lowest with
   FPR ≤ 1%; Platt calibration fit on val-A). Held-out test:
   TP 349, FP 174, TN 16,551, FN 25; PR-AUC 0.9440, ROC-AUC 0.9970,
   Brier 0.0036, calibration ECE 0.0011, 305.9 alerts per 10,000
   logins. The rule baseline at any-rule alerting reaches only
   precision 0.170, recall 0.674, FPR 7.34% on test — the causal
   feature set is doing real work within this synthetic world.
   Logistic (0.648 / 0.797 / 0.97%) and IsolationForest
   (0.612 / 0.650 / 0.92%) sit between.
3. **Misses concentrate in unusual-hour anomalies.** Per-type test
   recall: T1 brute force 90/90, T2 impossible travel 69/69,
   T4 new device+IP 61/61, T5 success after failures 68/70 (0.971,
   Wilson 0.902–0.992), but T3 unusual hour only 61/84 (0.726,
   Wilson 0.623–0.810) — 23 of the 25 false negatives are T3, where
   hour is the only strong signal by design. Episode-level detection
   is 208/231 (0.900); T1/T5 episode recall rests on only 7 and 10
   test episodes, so those 100%s carry wide intervals.
4. **False alarms concentrate in frequent travellers.** Test FPR by
   archetype: traveller 1.98% (51/2,579), office 0.92% (82/8,913),
   shift 0.83% (30/3,613), night owl 0.68% (11/1,620). Legitimate
   travel is the hard negative that still fools the model most.
5. **Prevalence decides whether analysts drown.** Applying measured
   test sensitivity 0.933 / FPR 1.04% at lower prevalence: precision
   0.697 at 2.5%, 0.311 at 0.5%, 0.082 at 0.1%, 0.009 at 0.01%,
   while alerts stay ≈105–335 per 10,000 because false alerts
   (≈104/10,000) dominate. At realistic prevalence the FPR, not
   recall, binds — the threshold sweep shows the price of stricter
   budgets (0.1% FPR budget: test precision 0.903, recall 0.874).
6. **Sensitivities are mixed, reported as measured.** S1 held-out
   password spraying (never in train/validation, test-only, excluded
   from primary metrics): event recall 491/507 (0.968), all 5
   episodes detected — IP fan-out features generalise to this
   unseen type. S2 parameter shift (seed 1042, milder anomalies,
   hard negatives ×1.5): precision 0.626, recall 0.858, FPR 1.21%,
   PR-AUC 0.8788 — degradation is real but not collapse. S3
   grouped-by-user (80 unseen users, refit): precision 0.707,
   recall 0.921 (58/63), FPR 0.74%, PR-AUC 0.9358.
7. **Reason codes explain features, not correctness.** 95.1% of true
   alerts and 86.2% of false alerts carry ≥1 deterministic code.
   `FAILURE_RUN_BEFORE_EVENT` appears in 31.5% of TP and 0% of FP
   alerts, but `UNUSUAL_HOUR_FOR_USER` is *more* common in FP
   (44.8%) than TP (27.5%) alerts. Top permutation-importance
   features (validation PR-AUC): days since IP last seen, is-new
   device, circular hour distance from the user's mean.

## Charts

![Event composition](outputs/charts/01_event_composition.png)
![PR curves](outputs/charts/02_pr_curves.png)
![Threshold tradeoff](outputs/charts/03_threshold_tradeoff.png)
![Type recall and archetype FPR](outputs/charts/04_type_recall_archetype_fpr.png)
![Calibration](outputs/charts/05_calibration.png)

## Methods in brief

49 numeric + 2 categorical causal features (prior history only:
recency, velocity, novelty vs the user's seen-set, per-user circular
hour deviation, travel distance/implied speed, cross-user IP/device
fan-out). Deny-list, test-enforced: labels, episode ID, raw
user/IP/device IDs, absolute timestamp, current `auth_result`,
archetype, hard-negative tag. Rules R1–R7 are pre-registered and
outcome-free; no rule threshold is tuned on any split. Winner and
grid points by full-validation PR-AUC (mild optimism disclosed: the
same validation reports validation PR-AUC); Platt calibration on
val-A, threshold on val-B, test scored once. Full protocol,
generator parameters, distance matrix and caveats:
[`docs/methods_and_caveats.md`](docs/methods_and_caveats.md);
narrative summary: [`outputs/insights_summary.md`](outputs/insights_summary.md);
executed notebook: [`notebooks/analysis.ipynb`](notebooks/analysis.ipynb).

## How to run

```bash
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
.venv/bin/python src/data_pipeline.py            # regenerate + build (seed 42)
.venv/bin/python src/data_pipeline.py --offline  # rebuild processed from raw
.venv/bin/python src/make_charts.py              # 5 charts from processed CSVs
.venv/bin/streamlit run src/app.py               # dashboard (processed CSVs only)
.venv/bin/python -m pytest tests -q --cov=src --cov-fail-under=75
```

Python 3.12.3; dependencies pinned exactly in `requirements.txt`
(and `src/requirements.txt`). The pipeline takes a few minutes
(causal feature construction over ~85k events ×3 datasets, HistGB
grid, permutation importance); the offline rebuild is byte-identical.
Quality gates: 33 tests passed, coverage 77.03% (gate 75%),
black/ruff/mypy clean, notebook executed with 0 errors, offline
rebuild byte-identical, orchestrator validate 11/11.

## Limitations

Synthetic circularity is structural: train/test anomalies come from
the same generator distributions, severity overlap is designed, and
three of five types are caught perfectly on test — this generator is
easier than any real identity provider. Same users across splits;
cold start not evaluated; episode counts for burst types are small;
1% FPR is ≈100 false alerts per 10,000 logins at any prevalence;
calibration/threshold halves of validation are 14 days each, so the
0.1% FPR budget rests on ≈8 val-B false positives. Do not deploy
any threshold, score or reason code from this project.

## License

MIT — see [`LICENSE`](LICENSE). All data is synthetic and generated
by the committed code; IP addresses are RFC 5737 documentation
addresses that belong to no real host.
