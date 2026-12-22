# Day 45 methods and caveats — synthetic login anomaly detection

**Synthetic data only.** This document describes a methods
demonstration on fabricated logs (seed 42). No result estimates
performance on a real identity provider; no threshold, score or
reason code here should be deployed. Circularity is structural:
training and test anomalies come from the same generator family.
Roadmap "NLP" is boilerplate — login logs have no free text, there
is no NLP component, and deterministic reason codes are
explainability, not NLP.

## Decision point

Each event is scored *as observed*, after the attempt completes,
because the anomaly types are defined on completed attempts (bursts
of failures, a success from a new device). But the current event's
own `auth_result` is **not** a feature: it is part of the label
definition, so feeding it in would leak (e.g. "success after
failures" would become trivially separable) and would flatter every
score. Only *prior* outcomes enter features. A pre-auth deployment
(scoring before the result is known) is a different, harder problem
and is not evaluated. Rules and reason codes are likewise
outcome-free.

## Generator (frozen in plan.md before any run)

One NumPy PCG64 stream, seed 42, consumed in order: user profiles →
normal events (user by user) → primary anomaly episodes (by
calendar day, then type T1…T5) → S1 spraying → relabelling/sorting.
No set iteration affects output order; regeneration is
byte-identical under any `PYTHONHASHSEED`. S2 uses seed 1042 with
the same order and milder parameters.

- **Users**: 400 pseudonymous (`user_001`…`user_400`). Archetypes
  exact: office 220, shift 80, night owl 40, traveller 60. Home
  regions exact: a88 b72 c64 d56 e48 f32 g24 h16. Known devices:
  260 users with 1, 140 with 2 (primary used 85% / secondary 15%
  when both exist — implementation choice, plan silent). Device
  type/OS drawn from the plan's coarse distributions; devices are
  relabelled by first-seen chronological order after merging.
- **IPs/regions**: only RFC 5737 TEST-NET-1 `192.0.2.0/24`,
  TEST-NET-2 `198.51.100.0/24`, TEST-NET-3 `203.0.113.0/24`; never
  `.0`/`.255`. Each region owns a disjoint 64-address primary slice
  plus a 32-address egress slice (plan §2), so region is a
  deterministic function of IP, as GeoIP is in production, and no
  address block is itself an anomaly signal. Home IPs are drawn with
  replacement (shared-egress/NAT collisions intended).
- **Invented distances** (km, Euclidean from fictional coordinates
  a(0,0) b(600,200) c(1200,-300) d(2000,400) e(3000,-600)
  f(4500,800) g(6500,-1000) h(9000,1500), rounded, symmetric):

  | | a | b | c | d | e | f | g | h |
  |---|---|---|---|---|---|---|---|---|
  | a | 0 | 632 | 1237 | 2040 | 3059 | 4571 | 6576 | 9124 |
  | b | 632 | 0 | 781 | 1414 | 2530 | 3946 | 6021 | 8500 |
  | c | 1237 | 781 | 0 | 1063 | 1825 | 3479 | 5346 | 8005 |
  | d | 2040 | 1414 | 1063 | 0 | 1414 | 2532 | 4713 | 7086 |
  | e | 3059 | 2530 | 1825 | 1414 | 0 | 2052 | 3523 | 6357 |
  | f | 4571 | 3946 | 3479 | 2532 | 2052 | 0 | 2691 | 4554 |
  | g | 6576 | 6021 | 5346 | 4713 | 3523 | 2691 | 0 | 3536 |
  | h | 9124 | 8500 | 8005 | 7086 | 6357 | 4554 | 3536 | 0 |

  "Neighbouring" means <1500 km. Regions f/g/h have no neighbour
  under that definition in this geometry; where the plan requires a
  neighbouring region (VPN flip-flop, T3/T4 new IP), the nearest
  region is used instead — a disclosed implementation fallback, not
  a silent parameter change. Impossible-travel cap 900 km/h.
- **Normal behaviour**: per-user active-hour centre (office
  Normal(9.5,0.7), night owl Normal(1.0,0.8), traveller
  Normal(10.0,1.2), shift centre ∈ {6,14,22} rotating +8h every
  14 days), hour sd 1.6/1.4/1.8/2.4 by archetype, daily Poisson
  rates weekday/weekend office 1.85/0.35, shift 1.70/1.10, night
  1.60/0.90, traveller 1.70/0.80. Typo failure p~Uniform(0.01,0.06)
  per user, 70% retry after 1–6 min, max 2 retries at p/2; success
  after 2–3 failures from home is normal.
- **Hard negatives** (frozen rates; realised shares in
  `split_summary.csv`): legitimate travel (start p=0.012/user-day
  traveller 2–5 d, p=0.0015 others 1–3 d; 70% within 2500 km;
  known device 85%), device replacement (p=0.25 per user, permanent),
  VPN home egress 0.8% / neighbouring egress 0.2%, DHCP home-IP
  change 0.3%, office late nights 2% uniform 19:00–23:00, typo
  clusters. Realised: travel 0.87% of normal events, VPN egress
  0.75%, neighbour 0.22%, DHCP 0.30%, replacement first-seen 0.14%.
- **Anomalies** (scored period only, episodes/day Poisson λ):
  T1 brute-force burst λ=0.35 (6–30 events/2–20 min, foreign region,
  new device 90%, final success p=0.08); T2 impossible travel λ=3.0
  (anchored 10–180 min or 3–8 h after a same-day normal event,
  distance >2500 km 80% / 800–2500 km 20%, new device 70%);
  T3 unusual hour λ=3.0 (centre ±5–9 h, mild ±3.5–5 h 20%, home IP
  85%, known device 90%); T4 new device+new IP λ=2.2 (home region
  60% / neighbouring 40%, plausible hour); T5 success after failures
  λ=0.32 (4–8 failures/5–45 min then success, foreign 70%, new
  device 85%). Mild-end parameters overlap normal behaviour by
  design. Labels are by episode origin where types overlap.
- **Calendar/splits**: burn-in 2025-09-01–09-14 (history only, no
  anomalies), train 09-15–11-23, validation 11-24–12-21
  (val-A 11-24–12-07 calibrate, val-B 12-08–12-21 threshold), test
  12-22–2026-01-18. Chronological because deployment is
  chronological and per-user history is the feature premise; the
  same 400 users appear in all splits by design (S3 covers unseen
  users; cold start is not evaluated — burn-in guarantees non-empty
  history). Pre-modelling gates met: 82,762 normal events
  (78k–86k), scored prevalence 2.42% (2.2–2.8%), every type ≥61
  test events (≥40). Generator parameters were not retuned after
  seeing model scores.

## Causal features

49 numeric + 2 categorical (`device_type`, `os_family`, one-hot,
`handle_unknown="ignore"`), exact list in `src/features.py`:
history depth, recency, velocity (10m/1h/24h/7d counts, failure
rates, consecutive prior failures), novelty vs the user's prior
seen-set (new IP/device/region/type/OS, distinct counts, days since
last seen), per-user circular hour deviation, travel (region change,
distance/implied speed capped at 20,000 km/h, modal region;
`same_region_new_ip` = new IP with region unchanged from the last
event), and cross-user IP/device fan-out. Every feature uses only
events strictly prior in sorted order (timestamp, then `event_id`);
windows are half-open `[t-w, t)` over prior events. The builder is
O(n·window) with per-user/IP/device deques; a unit test truncates
and shuffles future events and asserts earlier features are
unchanged. Current region code is not a feature. Deny-list,
test-enforced: `is_anomaly`, `anomaly_type`, `episode_id`, raw
`user_id`/`ip_address`/`device_id`, absolute `timestamp`, current
`auth_result`, `archetype`, `hard_negative`. Raw IDs are excluded
because a supervised model would memorise which users/IPs the
generator targeted. `has_prior_user_event` is constant on scored
data and dropped from the model matrix (48 numeric used); scalers/
encoders/imputers fit on train only inside sklearn Pipelines.

## Rules, models, calibration, threshold

- **Rules R1–R7** (pre-registered, untuned, outcome-free): failure
  burst ≥5/10m (w3), region change + implied speed >900 km/h (w3),
  ≥4 consecutive prior failures + new IP (w3), new device + new IP
  (w2), hour z ≥3 + new IP (w2), IP fan-out ≥10 users and ≥10
  failures/1h (w3), ≥8 failures/1h (w2). Alert = any rule;
  `rule_score` = weighted sum (ties expected). Causal cost is
  honest: R1 cannot fire before the 6th burst event.
- **Prevalence baseline**: constant train prevalence; PR-AUC floor
  = prevalence.
- **IsolationForest**: normal-only train (assumed-clean history
  assumption), 300 trees, `max_samples=min(4096, n)`,
  `max_features=0.8`, seed 42; score = −decision_function; not a
  probability, no calibration claim.
- **Logistic**: balanced, lbfgs, C ∈ {0.1, 1.0} → C=0.1 selected.
- **HistGradientBoosting**: balanced, min_samples_leaf 20,
  l2 0.1, grid (31,0.06,300)/(15,0.06,300)/(31,0.03,500) →
  (31, 0.06, 300) selected.
- **Selection**: grid points and winner by full-validation PR-AUC
  on raw ranking scores (HistGB 0.962342, logistic C=0.1 raw
  0.824251, IsolationForest 0.673976, rules 0.271700). The
  published validation PR-AUCs in `model_metrics.csv` (and quoted
  in README/insights) are instead computed on Platt-calibrated
  scores for the probabilistic models: logistic 0.822837 there,
  not 0.824251. Platt scaling is monotonic, but the logit is
  clipped at 1e-12 before fitting/applying, which creates ties at
  the extremes and moves logistic average precision by ≈0.0014;
  the winner (HistGB, by a wide margin either way) and the frozen
  threshold are unaffected, and no published number was changed to
  hide the gap. Related rounding note: recomputing AP from the
  6-dp scores in `validation_predictions.csv.gz` gives logistic
  0.823369, so the committed predictions do not reproduce
  0.822837 exactly (6-dp rounding + clipped ties). Rules are the
  bar, not a candidate; ML clears it here. Selection and
  validation reporting share one validation set — mild optimism,
  disclosed; test was untouched until the threshold froze.
  Trivial-separability guard: validation PR-AUC 0.9623 < 0.98, so
  test scoring proceeded; three types at 100% test recall still
  say this generator is easy in places.
- **Calibration**: Platt scaling (logistic regression, default
  C=1.0, on logit clipped at 1e-12) fit on val-A only for
  probabilistic models; ranking is invariant to the monotonic map
  except for the clipping ties disclosed under Selection above.
  Test Brier/ECE (10 equal-width bins): HistGB 0.0036/0.0011 vs
  prevalence-baseline Brier 0.0214.
- **Threshold**: lowest val-B threshold with FPR ≤ 1% per ML model
  (winner 0.040582, val-B FPR 0.996%, recall 0.960); frozen before
  test. Sweep at 0.1/0.5/1/2% FPR budgets published in
  `threshold_sweep.csv`; the 0.1% budget rests on ≈8 val-B false
  positives and is noisy. 1% FPR ≈ 100 false alerts per 10,000
  logins at any prevalence.
- **Metrics**: TP/FP/TN/FN, precision, recall, FPR, alerts/10k,
  PR-AUC primary, ROC-AUC secondary, Brier/ECE where
  probabilistic; per-type recall and episode detection with counts
  + Wilson 95% intervals; FPR by archetype; prevalence scenarios
  from measured test sensitivity/FPR at 2.5/0.5/0.1/0.01%.
  Permutation importance on full validation (PR-AUC, 5 repeats,
  seed 42); logistic coefficients published regardless of winner.
  No SHAP (not in pinned dependencies).

## Reason codes

Deterministic layer over causal features, independent of the model:
`FAILURE_BURST`, `NEW_REGION_FAST_TRAVEL`, `NEW_REGION`,
`NEW_DEVICE`, `NEW_IP`, `UNUSUAL_HOUR_FOR_USER`,
`FAILURE_RUN_BEFORE_EVENT`, `IP_FANOUT_HIGH` (thresholds in
plan.md §7 / `src/features.py`). Test coverage 95.1% of TP alerts,
86.2% of FP alerts; FP carry some codes as often as TP
(`UNUSUAL_HOUR_FOR_USER` 44.8% FP vs 27.5% TP), so the codes
explain the features, not correctness. `error_cases.csv` samples
50 FP + all 25 FN (seed 42) with feature values and codes, no raw
IP/device IDs.

## Sensitivities (none select anything)

- **S1 held-out type**: password spraying generated only in the
  test window (λ=0.18/day, 5 episodes, 507 events), excluded from
  primary metrics, scored at the frozen threshold with features
  computed on primary+S1 merged (S1 cannot contaminate primary
  features or denominators). Recall 491/507 (0.968), 5/5 episodes.
- **S2 parameter shift** (seed 1042, milder anomalies: T1 sizes
  halved, T2 800–3000 km/1–6 h, T3 offset 3–6 h, T4 known device
  30%, T5 3–5 failures; hard negatives ×1.5; no refit): test-window
  precision 0.626, recall 0.858, FPR 1.21%, PR-AUC 0.8788,
  prevalence 2.30%. Closest proxy for "the real world differs from
  my generator" — degradation, not collapse.
- **S3 grouped-by-user**: 80 users held out (seed 1045), winner
  architecture refit on 320 users, calibrator/threshold on their
  val-A/val-B: precision 0.707, recall 0.921, FPR 0.74%,
  PR-AUC 0.9358 on held-out users' test events.

## Caveats

Circularity (same generator family train/test); designed severity
overlap may not match real attack/benign overlap; IP-pool sharing
makes fan-out features noisy by design; burst correlation flatters
event-level recall (episode metrics alongside); same users across
splits and no cold-start evaluation; small episode counts for
T1/T5; validation halves are short; synthetic prevalence 2.2–2.5%
is far above production, hence prevalence scenarios. Scope
exclusions: MFA outcomes, auth methods, session duration,
user-agent parsing. Dependencies pinned verbatim from Day 44
(Python 3.12.3); `requests` unused, kept for pin consistency.
