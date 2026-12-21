# Day 44 — Network Intrusion Detection

Can a transparent flow classifier flag suspicious IoT traffic while
rarely flagging normal device flows — and how much of its score is
benchmark artefact? This is a security-event analysis of a public
IDS benchmark under a pre-registered, leakage-aware protocol:
false-positive-capped threshold, per-attack-category recall,
per-device false-positive rates, and sensitivities for fingerprints
and unseen categories.

**Read this first: this is not a production IDS, and the headline
metrics are not real-network performance.** RT-IoT2022 is one lab
testbed: staged tool attacks (Hping, Nmap, Slowloris, Metasploit),
normal traffic from three named IoT device patterns, no timestamps,
IPs or session structure, and — the central finding — **104,244 of
122,506 non-conflicting flows (85.1%) are exact duplicates once
identifiers/ports are removed**. The 94,659-flow DOS_SYN_Hping flood
is only **57 distinct flow patterns**. All headline metrics are
therefore per *distinct pattern* (18,262 patterns, 34.5% attack);
row-weighted operational numbers are published alongside.

![Dashboard](screenshots/dashboard.png)

## Data (real, `synthetic: false`, fetched 2026-12-21)

- **RT-IoT2022** (UCI Machine Learning Repository, id 942),
  **CC BY 4.0**. Attribution: S., B. & Nagapadma, R. (2023).
  RT-IoT2022 [Dataset]. UCI Machine Learning Repository.
  https://doi.org/10.24432/C5P338. Direct CSV fetched live:
  123,117 flows × 85 columns, SHA-256 in
  [`data/data_source.json`](data/data_source.json).
- Normal (12,507 flows): Thing_Speak 8,108, MQTT_Publish 4,146,
  Wipro_bulb 253. Attack (110,610 flows, 89.8%): DOS_SYN_Hping
  94,659, ARP_poisioning 7,750, five Nmap scans 6,630,
  DDOS_Slowloris 534, Metasploit_Brute_Force_SSH 37. (The UCI page
  also lists an "Amazon-Alexa 86,842" normal pattern that is not in
  the downloaded file; the file is the source of truth.)
- UNSW-NB15, CICIDS2017 and NSL-KDD were verified and rejected for
  this build (academic-only/no redistribution terms and an
  inaccessible official download; vague licence plus known leakage;
  official download withdrawn) — see
  [`research_brief.md`](research_brief.md). No Kaggle mirror, no
  synthetic substitute.
- Committed extract: all 123,117 rows, `id`/ports dropped, floats
  rounded to 6 dp, 16 gzip parts under `data/raw/` (each <1 MB,
  `data/` total <5 MB). Raw 43 MB download is git-ignored cache,
  deleted after the build and regenerable by the pipeline.
  Provenance: [`data/README.md`](data/README.md).

## Headline findings

1. **The benchmark is mostly duplicates.** After dropping
   identifiers/ports and 611 conflicting-label rows (10 feature
   vectors carrying two labels), exact dedup leaves 18,262 distinct
   patterns representing 122,506 flows. DOS_SYN_Hping collapses
   94,659 → 57 patterns; Nmap scans collapse to 5–192 patterns each;
   ARP_poisioning (5,290 patterns) and normal traffic (11,952
   patterns) dominate the distinct-pattern population. Any
   row-level random split would put identical flows on both sides
   and report near-perfect scores for memorisation. Ours cannot:
   identical patterns exist once, in one split.
2. **At the frozen threshold, test precision 0.984, recall 0.995,
   FPR 0.88% per distinct pattern — read the caveat above before
   quoting it.** Winner by pre-registered validation PR-AUC:
   HistGradientBoosting (0.99927) over RandomForest (0.99908),
   logistic regression (0.96554), a 6-feature simple logistic
   baseline (0.74061) and prevalence (0.34539). Threshold 0.379
   chosen on validation only (lowest with FPR ≤ 1%; validation FPR
   0.96%, 23 FP). Held-out test (3,655 patterns): TP 1,258, FP 21,
   TN 2,370, FN 6; PR-AUC 0.99962, ROC-AUC 0.99980, Brier 0.00533,
   calibration ECE 0.0032. The simple baseline at its own capped
   threshold catches only 45.2% of attack patterns — the full
   feature set is doing real work within this benchmark.
3. **False positives concentrate in one device.** Per-device test
   FPR: Wipro_bulb 6.82% (3/44 patterns) vs Thing_Speak 1.12%
   (17/1,519) vs MQTT_Publish 0.12% (1/828). Per-attack recall is
   100% for seven categories, 99.53% for ARP_poisioning
   (1,053/1,058) and 99.07% for DDOS_Slowloris (106/107) — but five categories have ≤16 test patterns, so
   those 100%s carry wide Wilson intervals (e.g. FIN scan 1/1).
   False negatives are five ARP_poisioning flows and one Slowloris flow.
4. **One timing feature carries the model.** Permutation importance
   (validation): `flow_iat.min` 0.169, next feature (`service`)
   0.0006. Median `flow_iat.min` is ~181–195 for normal device
   patterns vs ~6–21 for attack patterns — device polling cadence
   vs tool cadence, a testbed fingerprint as much as behaviour.
   Removing window-size fingerprints or `service` barely moves
   test PR-AUC (0.99950 / 0.99953), so those specific fingerprints
   are not load-bearing; the timing gap may not transport.
5. **Unseen-category generalisation is mixed.** Leave-one-attack-
   type-out: Slowloris recall 99.1% (106/107) without ever seeing
   it, but ARP_poisioning only 70.7% (748/1,058). Leave-one-normal-
   device-out FPR: Thing_Speak 1.45%, MQTT_Publish 1.81% — a new
   device type is a false-alarm risk, exactly as the Wipro slice
   suggests. (Only categories with ≥500 patterns were eligible;
   DOS/Nmap/Wipro/SSH are too pattern-poor to test this way.)
6. **At realistic prevalence, precision collapses.** Applying test
   sensitivity/FPR as a scenario: precision 0.926 at 10% attack
   prevalence, **0.534 at 1%, 0.102 at 0.1%**, with ~88 false
   alerts per 10,000 flows in both rare-attack scenarios. A 1% FPR
   is the binding constraint on any real deployment — ranking
   quality (PR-AUC ≈ 0.999) is not.

Row-weighted view (patterns weighted by duplicate multiplicity,
test): precision 0.999, recall 0.99983, FPR 0.84%, but 9,333 alerts
per 10,000 test flows because test rows are 93.3% attack (DOS
patterns assigned to test represent 31,364 flows). Pattern split
does not balance row volume — disclosed, not hidden.

## Charts

![Class composition](outputs/charts/01_class_composition.png)

![PR and ROC curves](outputs/charts/02_pr_roc_curves.png)

![Threshold tradeoff](outputs/charts/03_threshold_tradeoff.png)

![Per-category recall and FPR](outputs/charts/04_category_recall_fpr.png)

![Calibration](outputs/charts/05_calibration.png)

## Methods in brief

- **Leakage discipline:** `id`, `id.orig_p`, `id.resp_p` dropped
  (test-enforced deny-list); conflicting-label feature vectors
  dropped whole (611 rows); exact dedup to distinct patterns with
  multiplicity retained; stratified-by-category 60/20/20 split
  (10,956 / 3,651 / 3,655 patterns, seed 44); preprocessing fit on
  train only inside sklearn pipelines; winner and threshold on
  validation only; test scored once. No timestamp/session field
  exists, so temporal/session-grouped splitting is impossible —
  near-identical (not identical) flows from one tool run can still
  straddle splits, which is why leave-one-category-out results are
  reported as the generalisation check.
- **Models:** prevalence + 6-feature simple logistic baselines
  first; logistic regression (class-weighted) vs
  HistGradientBoosting vs RandomForest on 80 usable features
  (81 allow-list minus 1 constant). Winner HistGradientBoosting.
- **Dashboard:** Streamlit explorer over committed CSVs — headline
  metrics, per-category table, validation threshold explorer,
  prevalence-scenario calculator, sensitivity table.

## How to run

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python src/data_pipeline.py            # live fetch + rebuild (deletes cache)
python src/data_pipeline.py --offline  # rebuild from committed extract
python src/make_charts.py
streamlit run src/app.py
pytest tests/ -q
```

## Limitations

Lab testbed, staged attacks, three normal device patterns, inverted
flow prevalence, 85% duplicate flows, tool/timing fingerprints,
pattern-poor rare categories, no timestamps/IPs/sessions, UCI page
counts inconsistent with the file. Benchmark ≠ production IDS;
nothing here estimates performance on a real network, against
adaptive attackers, or on encrypted/modern protocol mixes. Full
detail: [`docs/methods_and_caveats.md`](docs/methods_and_caveats.md),
[`outputs/insights_summary.md`](outputs/insights_summary.md),
[`notebooks/analysis.ipynb`](notebooks/analysis.ipynb).

## License

Code MIT — see [LICENSE](LICENSE). Data CC BY 4.0, attribution
above; the extract under `data/raw/` is redistributed under that
licence with the stated changes (identifier/port columns dropped,
floats rounded).

Quality gates: black + ruff clean, mypy clean (13 files), pytest
26/26 with coverage 83.40%, notebook executed with 0 errors (13
cells), offline rebuild byte-identical, Streamlit smoke HTTP 200 +
health check with real screenshot, orchestrator validate 11/11.
