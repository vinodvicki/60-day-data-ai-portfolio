# Day 45 — Login Activity Anomaly Detector: Build Plan

**Stage 2 (Planner), 2026-12-22.** Source of truth:
`research_brief.md`. Where brief and plan differ, this plan wins;
differences are listed in §11. No GitHub push at this stage.

**Headline honesty note (frozen wording intent).** Synthetic-data
methods demonstration only. README, dashboard banner,
`data/README.md`, insights summary and methods doc say "synthetic"
before any metric. No number estimates performance on a real
identity provider; no threshold here should be deployed anywhere.
Roadmap "NLP" is boilerplate: login logs have no free text, there is
no NLP component, and deterministic reason codes (§7) are
explainability, not NLP. Say so explicitly; do not invent TF-IDF
over device strings.

## 1. Problem and decision-maker

Decision-maker: a security analyst / IAM lead deciding whether
per-user-history anomaly scoring beats hand-written rules, and what
alert volume a false-positive budget implies. Questions:
(Q1) At a validation-FPR-capped threshold, how many injected
anomalies are caught and how many normal logins are flagged?
(Q2) Which anomaly types are missed, and which user archetypes
generate false alarms? (Q3) Does ML beat the pre-registered rule
baseline enough to justify itself? (Q4) What happens on an unseen
anomaly type (password spraying), under milder generator
parameters, and for unseen users? (Q5) At realistic prevalence
(0.5% / 0.1% / 0.01%), what precision and alerts-per-10k follow
from the measured sensitivity/FPR?

## 2. Data (frozen): synthetic only, privacy-safe

- No network fetch, no real dataset, no credentials. Generator code
  is committed (in `src/data_pipeline.py`, §9) and regenerates the
  data byte-identically offline from seed **42** (NumPy PCG64
  `Generator`). `data/data_source.json`: `synthetic: true`,
  `seed: 42`, generator version, full parameter table, row counts
  by split/type, split dates, TEST-NET statement.
- Users `user_001`…`user_400` only. No names/emails/demographics;
  archetypes are generator parameters, no protected attribute is
  simulated or inferred.
- IPs only from RFC 5737 TEST-NET-1 `192.0.2.0/24`, TEST-NET-2
  `198.51.100.0/24`, TEST-NET-3 `203.0.113.0/24`. Test-enforced:
  every IP in one of the three blocks, never a `.0`/`.255` address.
- Regions `region_a`…`region_h`, fictional. Each region owns a
  disjoint 64-address primary slice plus a 32-address egress slice
  (96/region, all 768 addresses assigned, so no address block is
  itself an anomaly signal — see §11):
  a=`192.0.2.0–63`+`203.0.113.0–31`, b=`192.0.2.64–127`+
  `203.0.113.32–63`, c=`192.0.2.128–191`+`203.0.113.64–95`,
  d=`192.0.2.192–255`+`203.0.113.96–127`, e=`198.51.100.0–63`+
  `203.0.113.128–159`, f=`198.51.100.64–127`+`203.0.113.160–191`,
  g=`198.51.100.128–191`+`203.0.113.192–223`,
  h=`198.51.100.192–255`+`203.0.113.224–255`. Region is therefore a
  deterministic function of IP (as GeoIP is in production), a
  legitimate observable, not leakage.
- Invented inter-region distances from fictional coordinates (km):
  a(0,0) b(600,200) c(1200,-300) d(2000,400) e(3000,-600)
  f(4500,800) g(6500,-1000) h(9000,1500); Euclidean, rounded to
  nearest km, symmetric, published in `docs/methods_and_caveats.md`.
  "Neighbouring" = distance <1500 km. Impossible-travel cap
  900 km/h-equivalent.
- Devices `device_0001`-style pseudonymous IDs, relabelled by
  first-seen chronological order after all events merge (so ID
  magnitude cannot leak normal-vs-anomaly origin), plus coarse
  `device_type` (laptop/mobile/tablet) and OS family. No
  user-agent strings, no fingerprints.
- Event log columns (raw): `event_id` (chronological sequence),
  `timestamp` (simulated, naive UTC), `user_id`, `ip_address`,
  `region`, `device_id`, `device_type`, `os_family`,
  `auth_result` (success/failure). Ground truth
  (`event_id`, `is_anomaly`, `anomaly_type`, `episode_id`,
  `archetype`, `hard_negative` tag) lives in separate label files,
  joined only at evaluation, never in the feature table.

### 2.1 Calendar and splits (frozen, chronological)

| Split | Dates | Days | Use |
|---|---|---|---|
| Burn-in | 2025-09-01 – 2025-09-14 | 14 | History only, unscored, **no anomalies injected** |
| Train | 2025-09-15 – 2025-11-23 | 70 | Model fitting |
| Validation | 2025-11-24 – 2025-12-21 | 28 | Grid/winner selection, calibration, threshold |
| Test | 2025-12-22 – 2026-01-18 | 28 | Scored once, threshold frozen |

Validation halves (calibration route, §6): val-A
2025-11-24–12-07 (14 d) fits the calibrator; val-B
2025-12-08–12-21 (14 d) chooses thresholds. History carries across
split boundaries (validation/test features may use earlier events
as history, as a deployed system would); labels never enter
features; scalers/encoders/imputers fit on train only, inside
sklearn Pipelines. Same 400 users in all splits by design
(disclosed); unseen-user generalisation is sensitivity S3.
New-joiner cold start is **not** evaluated (all users exist from
day 1, burn-in guarantees non-empty history) — disclose, don't claim.

Design targets: ≈81k normal events total (≈1.45/user/day),
anomaly prevalence ≈2.5% in scored splits (≈1,046 train /
≈418 validation / ≈418 test anomaly events). Pre-modelling gates
(§10): normal total 78k–86k, scored prevalence 2.2–2.8%, every
primary type ≥40 test events. Outside a gate = stop and report the
deviation before any model selection; never silently absorb, and
never retune the generator after seeing model scores.

## 3. Generator parameters (frozen before any run)

One RNG stream, seed 42, consumed in this order: user profiles →
normal events (user by user, chronological within user) → primary
anomaly episodes (by calendar day, then type order T1…T5) → S1
spraying → relabelling/sorting. S2 uses its own seed 1042 stream
with the same order. No `set` iteration may affect output order
(sort everywhere; byte-identical under any `PYTHONHASHSEED`).

### 3.1 User profiles (exact counts where stated)

- Archetype mix (exact, shuffled): office-hours 220 (55%), shift
  worker 80 (20%), night owl 40 (10%), frequent traveller 60 (15%).
- Home region (exact, shuffled independently): a88 b72 c64 d56 e48
  f32 g24 h16 (=400).
- Known devices: exactly 260 users with 1 device, 140 with 2.
  Primary `device_type`: laptop 70% / mobile 25% / tablet 5%;
  secondary: mobile 80% / tablet 15% / laptop 5%. OS family by
  type — laptop: windows55/macos35/linux10; mobile:
  android55/ios45; tablet: android50/ios50 (percent).
- Home IP: drawn with replacement from the home region's primary
  slice (shared-egress/NAT collisions are intended). Second known
  device uses the same home IP.
- Active-hour centre per user: office Normal(9.5, 0.7), night owl
  Normal(1.0, 0.8), traveller Normal(10.0, 1.2); shift workers get
  centre ∈ {6, 14, 22} (equal thirds), rotating +8 h every 14 days
  with per-user phase. Event hour ~ Normal(centre, sd) wrapped on
  the 24 h clock; sd: office 1.6, shift 1.4, night 1.8,
  traveller 2.4. Minutes/seconds uniform.
- Daily primary-attempt rate λ (Poisson), weekday/weekend:
  office 1.85/0.35, shift 1.70/1.10, night 1.60/0.90,
  traveller 1.70/0.80. (Weighted ≈1.44/user/day before retries.)
- Typo failure: per-user p ~ Uniform(0.01, 0.06). On failure, 70%
  chance of a retry 1–6 min later (same IP/device), max 2 retries,
  retry failure probability p/2. Success after 2–3 failures from
  home IP/device is normal (hard negative), never labelled anomaly.

### 3.2 Hard negatives (mandatory, frozen rates)

Benign novelty at rates comparable to the anomalies it mimics.
Travel state overrides IP/region; otherwise VPN/DHCP draws apply;
device replacement overrides device from its date onward.

- **Legitimate travel:** per user-day, start a travel episode with
  p=0.012 (traveller, duration uniform 2–5 d) or p=0.0015 (others,
  1–3 d). Travel region: 70% within 2500 km of home, else any
  non-home region; stable travel IP from that region's primary
  slice; known device 85%, temporary new device 15%. Expected
  ≈0.85% of normal events (comparable to T2's ≈0.5%).
- **Device replacement:** each user with p=0.25 permanently
  switches to a new device at a uniform date in the 140 days
  (≈100 users; first-seen-device-but-benign ≈0.12% of events).
- **VPN/egress:** 0.8% of normal events use an IP from the home
  region's egress slice (new IP, same region); 0.2% use a
  neighbouring region's egress slice for a single event
  (split-tunnel flip-flop).
- **DHCP change:** 0.3% of normal events permanently move the
  user's home IP to a new host in the home primary slice.
- **Schedule drift:** shift rotation (above); office users: 2% of
  events uniform 19:00–23:00 (genuine late nights).
- **Typo clusters:** retry mechanism in §3.1.

Hard-negative shares actually generated are published in
`split_summary.csv` / methods doc. If a rule/model cannot separate
these from attacks, that is the finding — report it; never weaken
hard negatives after seeing scores.

### 3.3 Primary anomaly types (episodes, scored period only)

Episode counts per calendar day ~ Poisson(λ) per type; target user
uniform over 400 (repeats allowed); all injected events labelled
anomalous, labelled by episode origin where types overlap
(disclosed). Severity overlap is mandatory: mild-end parameters
overlap normal behaviour. Expected event shares ≈ T1 30%, T2 20%,
T3 20%, T4 15%, T5 15% (≈14.9 anomaly events/day vs ≈578 normal).

| Type | λ episodes/day | Episode shape (frozen ranges) |
|---|---|---|
| T1 `brute_force_burst` | 0.35 | Size mixture: 50% uniform 6–10, 35% 11–20, 15% 21–30 events over uniform 2–20 min (offsets sorted uniform). Foreign region ≠ home; 85% one IP, 15% 2–3 IPs same region; new device 90%, user's known device 10%. All failures except final event succeeds with p=0.08. Start hour uniform 0–24. |
| T2 `impossible_travel` | 3.0 | Single event, success 90% / failure 10%. Anchored 10–180 min (80%) or 3–8 h (20%, mild) after a randomly chosen normal event of that user that day (redraw user if none; anchor need not be the immediate prior event — features use actual history). Region distance >2500 km (80%) or 800–2500 km (20%). New device 70%. IP from that region's primary slice. Reject if timestamp leaves the scored period. |
| T3 `unusual_hour` | 3.0 | Single event, success 80% / failure 20%. Hour = user centre ± offset, offset magnitude uniform 5–9 h (80%) or 3.5–5 h (20%, mild), ±30 min jitter. Home IP 85%, new IP in home/neighbouring region 15%; known device 90%. Hour is the only strong signal by design. |
| T4 `new_device_new_ip` | 2.2 | Single event, success 90% / failure 10%. New device 100%, new IP 100% (redraw ≤10× to avoid user's prior IPs): home region 60%, neighbouring region 40%. Hour sampled from the user's own hour distribution (plausible hour). |
| T5 `success_after_failures` | 0.32 | Uniform 4–8 failures over 5–45 min, then one success 2–15 min after the last failure. Same IP/device throughout: foreign region 70%, new IP in home region 30%; new device 85%. |

Expected episodes train/val/test: T1 ≈24.5/9.8/9.8, T2 ≈210/84/84,
T3 ≈210/84/84, T4 ≈154/62/62, T5 ≈22/9/9. Event counts are
roughly balanced but episode counts are not — episode-level recall
for T1/T5 rests on ≈10 test episodes and must carry counts +
Wilson intervals, never a bare percentage.

## 4. Causal features (exact list, prior history only)

**Decision point (required paragraph, verbatim intent in README +
methods doc).** Each event is scored *as observed*, after the
attempt completes, because the anomaly types are defined on
completed attempts (bursts of failures, a success from a new
device). But the current event's own `auth_result` is **not** a
feature: it is part of the label definition, so feeding it in
would leak (e.g. "success after failures" would become trivially
separable) and would flatter every score. Only *prior* outcomes
enter features. A pre-auth deployment (scoring before the result
is known) is a different, harder problem and is not evaluated.

Every feature at time *t* uses only events strictly prior in
sorted order (timestamp, then `event_id` tie-break). Windows are
half-open `[t−w, t)`. Caps/fills below are part of the definition.
Feature builder must be O(n·window) with per-user/IP state
(deques/dicts), not full-history scans. Unit test: truncating or
shuffling future events must not change earlier features.

Numeric features (49, exact names):

- History depth: `log1p_prior_user_events`,
  `days_since_first_seen_user` (cap 140), `has_prior_user_event`.
- Recency: `log1p_minutes_since_last_user_event`,
  `log1p_minutes_since_last_success`,
  `log1p_minutes_since_last_failure` (each: minutes capped at
  10080, then log1p; no prior → cap value), `has_prior_failure`.
- Velocity: `user_events_prior_10m`, `user_events_prior_1h`,
  `user_events_prior_24h`, `user_events_prior_7d`,
  `user_failures_prior_10m`, `user_failures_prior_1h`,
  `user_failures_prior_24h`, `user_failures_prior_7d`,
  `user_failure_rate_prior_24h`, `user_failure_rate_prior_7d`
  (failures / max(1, events) in window),
  `consecutive_prior_failures` (streak immediately before this
  event, cap 20).
- Novelty vs user's prior seen-set: `is_new_ip`, `is_new_device`,
  `is_new_region`, `is_new_device_type`, `is_new_os_family`,
  `distinct_ips_prior_7d`, `distinct_devices_prior_30d`,
  `distinct_regions_prior_30d`,
  `days_since_ip_last_seen` (cap 30; never seen = 30),
  `days_since_device_last_seen` (cap 30; never seen = 30).
- Hour (per-user, circular): `hour_sin`, `hour_cos`, `is_weekend`,
  `circular_hour_distance_from_user_mean` (0–12, prior circular
  mean), `user_hour_deviation_z` (distance / max(prior circular
  sd, 0.5), cap 6), `user_prior_hour_bucket_freq` (prior share in
  this hour-of-day), `user_prior_weekend_rate`.
- Travel: `region_changed_since_last`,
  `log1p_distance_from_last_region_km`,
  `log1p_implied_speed_kmh` (distance / hours since last event,
  speed capped 20000, then log1p; no prior → 0),
  `same_region_new_ip`, `is_modal_region` (modal prior region,
  ties → alphabetically first),
  `log1p_distance_from_modal_region_km`.
- Cross-user IP/device: `ip_distinct_users_prior_1h`,
  `ip_distinct_users_prior_24h`, `ip_failures_prior_1h`,
  `ip_failures_prior_24h`, `ip_events_prior_24h`,
  `ip_failure_rate_prior_24h`, `log1p_ip_prior_events`,
  `device_distinct_users_prior_24h`.

Categorical features (2, one-hot in pipeline,
`handle_unknown="ignore"`): `device_type`, `os_family`.
Current `region` code is **not** a feature (would memorise
generator region rates); only modal/distance forms above enter.

**Deny-list (test-enforced):** `is_anomaly`, `anomaly_type`,
`episode_id`, raw `user_id`, raw `ip_address`, raw `device_id`,
absolute `timestamp`, current `auth_result`, `archetype`,
`hard_negative` tag, and any aggregate including current/future
events. Raw IDs are excluded because a supervised model would
memorise which users/IPs the generator targeted — a fingerprint
of the simulation, not behaviour. Constant-in-train columns are
dropped from the model matrix (fit on train only; e.g.
`has_prior_user_event` is constant on scored data).

## 5. Pre-registered rule baseline (frozen, outcome-free)

Rules use causal features only — no current `auth_result` (§4), so
the bar ML must beat is honest. Alert = any rule fires;
`rule_score` = sum of weights (ranking score for PR-AUC; ties
expected and disclosed).

| Rule | Condition (features only) | Weight |
|---|---|---|
| R1 failure burst | `user_failures_prior_10m ≥ 5` | 3 |
| R2 impossible travel | `region_changed_since_last = 1` and implied speed > 900 km/h | 3 |
| R3 failure run, new IP | `consecutive_prior_failures ≥ 4` and `is_new_ip = 1` | 3 |
| R4 new device + new IP | `is_new_device = 1` and `is_new_ip = 1` | 2 |
| R5 unusual hour, new IP | `user_hour_deviation_z ≥ 3` and `is_new_ip = 1` | 2 |
| R6 IP fan-out | `ip_distinct_users_prior_1h ≥ 10` and `ip_failures_prior_1h ≥ 10` | 3 |
| R7 hourly failure volume | `user_failures_prior_1h ≥ 8` | 2 |

No rule threshold is tuned on any split. `threshold_sweep.csv`
also reports rule_score ≥1/2/3 operating points for context.
Note the causal cost honestly: R1 cannot fire before the 6th
burst event, R3 not before the 5th event of a run.

## 6. Models, selection, calibration, threshold (frozen)

All models use identical causal features (§4). Preprocessing
inside sklearn Pipelines, fit on train only: median imputation
(none expected) + `StandardScaler` for logistic/IsolationForest;
HistGB uses median imputation, no scaling; categoricals one-hot.

1. **Prevalence baseline** — constant = train prevalence.
   PR-AUC floor = prevalence. No threshold.
2. **Rule baseline** — §5, fixed.
3. **IsolationForest (unsupervised)** — trained on **normal-only**
   train events (in production: assumed-clean history — state the
   assumption). `n_estimators=300`,
   `max_samples=min(4096, n_normal_train)`, `max_features=0.8`,
   `bootstrap=False`, `contamination="auto"` (unused for
   thresholding), `n_jobs=-1`, `random_state=42`.
   Score = `−decision_function`. Not a probability: no Brier/ECE/
   calibration claim for it.
4. **Logistic regression (supervised)** — `class_weight="balanced"`,
   solver lbfgs, `max_iter=1000`, grid `C ∈ {0.1, 1.0}`.
5. **HistGradientBoosting (supervised)** —
   `class_weight="balanced"`, `min_samples_leaf=20`,
   `l2_regularization=0.1`, `early_stopping=False`,
   `random_state=42`, grid `(max_leaf_nodes, learning_rate,
   max_iter) ∈ {(31, 0.06, 300), (15, 0.06, 300), (31, 0.03, 500)}`.

Selection: each family's grid point by **full-validation PR-AUC**;
winner = highest full-validation PR-AUC among IsolationForest /
logistic / HistGB; exact tie (<1e-12) → lower validation Brier,
and a probabilistic model beats IsolationForest on a tie (so
calibration/alert probabilities exist). Rules are the baseline
bar, not a winner candidate: if rules beat the winner on
validation PR-AUC, the headline must say ML is not justified here.
Grid+winner selection on the same validation used for reporting
validation PR-AUC is mild optimism — disclose; test is untouched.

Calibration (probabilistic models only): Platt scaling — logistic
regression on clipped logit of raw score, fit on **val-A** only.
Ranking (PR-AUC) is invariant to this monotonic map. Brier + ECE
(10 equal-width bins) on test, calibrated probabilities, vs
prevalence-baseline Brier.

Operating threshold: on **val-B** calibrated scores (raw score
for IsolationForest), the **lowest threshold t with
FPR(t) ≤ 1%**, alert = score ≥ t, candidates = unique val-B
scores. Frozen before test is scored; test scored once. Same rule
per ML model for the comparison table. Published sweep at FPR
budgets 0.1% / 0.5% / 1% / 2% (val-B thresholds, test outcomes at
each) — note 1% FPR ≈ 100 false alerts per 10,000 logins at any
prevalence, and the 0.1% budget rests on ≈8 val-B false positives
(noisy, disclosed).

Test metrics at frozen threshold (winner + every model):
TP/FP/TN/FN, precision, recall, FPR, alerts per 10,000 events,
PR-AUC (primary; floor = prevalence), ROC-AUC (secondary),
Brier/ECE where probabilistic. Per-type recall with counts +
Wilson 95% intervals; FPR by archetype; **episode-level**
detection (episode detected if ≥1 alert inside it) with episode
counts, plus events-to-first-alert and minutes-to-first-alert for
T1/T5 episodes. `episode_id` must survive into processed
predictions for these joins. Prevalence scenarios from measured
test sensitivity Se and FPR f at p ∈ {2.5%, 0.5%, 0.1%, 0.01%}:
precision = `Se·p / (Se·p + f·(1−p))`, alerts/10k =
`10000·(Se·p + f·(1−p))`.

Explainability: permutation importance for the winner on full
validation (PR-AUC scoring, 5 repeats, seed 42, permuting raw
feature columns); logistic coefficients published regardless of
winner (`logistic_coefficients.csv`). No SHAP (not in pinned deps).

## 7. Reason codes (deterministic, outcome-free)

Every alert (and every prediction row) carries codes from this
fixed layer over causal features, independent of which model
fired, with underlying values shown in the dashboard/error cases:

- `FAILURE_BURST`: `user_failures_prior_10m ≥ 3`
- `NEW_REGION_FAST_TRAVEL`: `region_changed_since_last = 1` and
  implied speed > 500 km/h
- `NEW_REGION`: `is_new_region = 1`
- `NEW_DEVICE`: `is_new_device = 1`
- `NEW_IP`: `is_new_ip = 1`
- `UNUSUAL_HOUR_FOR_USER`: `user_hour_deviation_z ≥ 2.5`, or
  (`circular_hour_distance_from_user_mean ≥ 4` and
  `user_prior_hour_bucket_freq ≤ 0.01`)
- `FAILURE_RUN_BEFORE_EVENT`: `consecutive_prior_failures ≥ 3`
- `IP_FANOUT_HIGH`: `ip_distinct_users_prior_1h ≥ 5`

Report code coverage (% test alerts with ≥1 code) and code
distribution for TP vs FP (`reason_code_summary.csv`); if FP carry
the same codes as TP, say plainly the codes explain the features,
not correctness. `error_cases.csv`: up to 50 sampled test FP + 50
FN (seed 42; all if fewer) with timestamp, user pseudonym,
archetype, type (FN), score, reason codes and the §4 feature
values — no raw IP/device ID. Discuss honestly in insights
(which hard negatives fooled it; which mild anomalies it missed).

## 8. Sensitivities (reported even if unflattering; none select)

- **S1 Held-out type — password spraying (test-only).** Generated
  only in the test window, never in train/validation, excluded
  from primary test metrics, scored separately at the frozen
  threshold. Episodes λ=0.18/day over 28 test days (≈5 episodes);
  each: one foreign-region IP + one new device, 40–120 distinct
  users, 1–2 failures each over 2–8 h, success p=0.005/attempt
  (max 1/episode). Stored separately (`s1_events`/`s1_labels`);
  **not** merged into the primary log. Scoring: primary features
  computed on primary data alone; S1 features computed on
  primary+S1 merged chronologically, S1 rows extracted — so S1
  cannot contaminate primary features or denominators. Report
  event recall, episode detection, alerts, at frozen threshold.
- **S2 Parameter shift (seed 1042).** Full 140-day regeneration,
  same calendar/profile structure, milder anomalies: T1 sizes
  halved (ceil), T2 distance 800–3000 km and delta 1–6 h, T3
  offset 3–6 h, T4 known device 30% (was 0%), T5 failures 3–5;
  hard-negative rates ×1.5 (travel, VPN, DHCP); normal behaviour
  unchanged. No refit; score only its test window
  (2025-12-22–2026-01-18) at the frozen threshold, its own
  earlier periods serving as feature history. S2 raw data is not
  committed (regenerated in-memory from seed 1042; metrics only).
  Closest available proxy for "the real world differs from my
  generator" — prevalence will drop; report it.
- **S3 Grouped-by-user.** Hold out 80 users (20%; permutation seed
  1045). Refit winner architecture + frozen hyperparameters on
  train events of the other 320 users; calibrator on their val-A,
  threshold by the §6 rule on their val-B (if winner is
  IsolationForest: normal-only train of 320 users, raw-score
  threshold). Score held-out users' test events (their own history
  still builds features). Report recall/FPR/precision/alerts-10k
  vs primary. Tests unseen-user generalisation the chronological
  split cannot.
- S4 (feature ablation) from the brief is **dropped** for scope
  (§11); S1–S3 are mandatory.

Trivial-separability guard: if full-validation PR-AUC ≥ 0.98 for
the winner, coder stops **before** test scoring and reports to the
orchestrator. Any generator strengthening then is a disclosed
plan amendment made pre-test, never post-hoc metric massage. If
test scores are near-perfect anyway, say prominently the
generator was too easy.

## 9. File tree (exact, mirrors Day 44)

```
day-45-login-activity-anomaly-detector/
├── README.md  LICENSE  pyproject.toml  requirements.txt
├── .gitignore  .pre-commit-config.yaml
├── research_brief.md  plan.md  test_report.md  publisher_handoff.md
├── checkpoint-stage1-researcher.md … checkpoint-stage5-optimizer.md
├── data/
│   ├── README.md  data_source.json   (synthetic: true, seed: 42)
│   ├── raw/ login_events_part1.csv.gz … (fixed 15,000-row parts)
│   │        login_labels_part1.csv.gz … (same row split)
│   │        s1_events.csv.gz  s1_labels.csv.gz
│   └── processed/ split_summary.csv  model_metrics.csv
│       threshold_sweep.csv  calibration_bins.csv  type_metrics.csv
│       slice_metrics.csv  episode_metrics.csv
│       sensitivity_metrics.csv  prevalence_scenarios.csv
│       permutation_importance.csv  logistic_coefficients.csv
│       feature_summary.csv  reason_code_summary.csv
│       validation_predictions.csv.gz  test_predictions.csv.gz
│       error_cases.csv
├── docs/methods_and_caveats.md
├── notebooks/analysis.ipynb (executed, 0 errors)
├── outputs/insights_summary.md
├── outputs/charts/01_event_composition.png 02_pr_curves.png
│   03_threshold_tradeoff.png 04_type_recall_archetype_fpr.png
│   05_calibration.png            (exactly 5)
├── screenshots/dashboard.png (real Streamlit capture)
├── src/__init__.py  data_pipeline.py  features.py  model.py
│   make_charts.py  app.py  requirements.txt
└── tests/conftest.py  test_generator.py  test_features.py
    test_model.py  test_pipeline.py  test_make_charts.py
    test_offline.py  test_smoke.py
```

Per-file responsibilities:

- `src/data_pipeline.py`: generator (§3, incl. S1/S2 variants),
  raw/label writing, processed-CSV building, `data_source.json`,
  CLI: default = generate + build; `--offline` = rebuild processed
  from committed raw+labels (S1 read from disk, S2 regenerated
  in-memory), byte-identical, does not touch `data_source.json`.
  No network code at all.
- `src/features.py`: §4 causal feature builder, allow/deny-list
  constants, region/distance tables, §7 reason codes.
- `src/model.py`: §5 rules, model builders/grids, Platt
  calibration, threshold rule, metric helpers (PR/ROC/Brier/ECE/
  Wilson/confusion), prevalence-scenario maths, S1–S3 scoring.
- `src/make_charts.py`: exactly 5 charts from processed CSVs only.
- `src/app.py`: Streamlit dashboard from processed CSVs only (§12).

Data-size rule: every committed data file <1 MB, `data/` total
<5 MB. Gzip with mtime=0, deterministic row splits; floats in
processed CSVs fixed 6 dp; prediction files gzipped (validation +
test only, ≈33.5k rows, columns: event_id, timestamp, user_id,
archetype, is_anomaly, anomaly_type, episode_id, score per model,
winner alert, reason_codes). `.gitignore` mirrors Day 44 **minus
all `data/` patterns** — it must not exclude `data/` in any form
(no `data/raw/cache_*`, no `*_synthetic.json`: here synthetic data
is the committed provenance record). Offline rebuild of processed
CSVs from committed raw must be byte-identical; full regeneration
from seed 42 must reproduce raw byte-identically.

Pins (verbatim Day 44, Python 3.12.3, no new dependency), in both
`requirements.txt` and `src/requirements.txt`: pandas==3.1.1
numpy==2.5.5 matplotlib==3.11.2 plotly==7.1.0 streamlit==1.67.0
requests==2.34.2 pytest==9.2.0 pytest-cov==7.1.0 jupyter==1.1.1
nbformat==5.11.1 scikit-learn==1.9.1 scipy==1.18.1. (`requests`
unused — no network — kept for pin consistency, noted in README.)
`pyproject.toml` mirrors Day 44 (ruff/black line-length 88,
pytest testpaths, coverage source `src`, mypy strict-by-default
`disallow_untyped_defs`).

## 10. Charts (exactly 5, labelled, to scale)

01 event composition by split and anomaly type (counts annotated;
prevalence honesty — normal bar not truncated without a break
mark). 02 PR curves on full validation: rules vs IsolationForest
vs logistic vs HistGB vs prevalence floor. 03 threshold tradeoff
on val-B (FPR/recall/precision vs threshold; frozen threshold +
0.1/0.5/1/2% FPR budgets marked). 04 per-type recall (test, counts
+ Wilson intervals) beside FPR by archetype. 05 calibration (test
bins vs diagonal, bin counts annotated; probabilistic winner —
if IsolationForest wins, chart logistic calibration and label it
as such, never imply IF probabilities).

## 11. Differences from research brief (plan wins)

1. TEST-NET-3 assigned as per-region egress slices (§2). Brief left
   256 addresses unassigned; had anomalies used them, the block
   itself would be a perfect signal. Fixed pre-build.
2. Rules and reason codes are outcome-free (§5/§7); brief examples
   conditioned on current success. `SUCCESS_AFTER_FAILURES` →
   `FAILURE_RUN_BEFORE_EVENT`.
3. Calibration route chosen: chronological val-A calibrate /
   val-B threshold (§6), one of the brief's two options.
4. Winner selected among the three ML models; rules are the bar,
   not a candidate (§6). IsolationForest tie-break defined.
5. Legit-travel hard-negative share ≈0.85% of normal events, not
   brief's ≈0.3% — deliberately comparable to T2 prevalence.
6. S4 ablation dropped (scope); S1–S3 mandatory (§8).
7. Prediction CSVs gzipped; `test_generator.py` added;
   `.gitignore` carries no `data/` pattern (§9).
8. Exact counts/ranges/windows frozen where brief proposed ranges
   (archetype mix, λ per type, 49 numeric + 2 categorical
   features, rule thresholds, small grids).

## 12. README outline and dashboard spec

README (Day 44 shape): title; synthetic-data banner + decision
point + NLP note before any metric; Data (synthetic, seed 42,
TEST-NET, calendar/splits, prevalence); Headline findings (winner
vs rules at frozen threshold, per-type misses, archetype FPR,
prevalence-scenario lesson, S1–S3 verdicts — honest numbers,
counts beside per-type figures); Charts (5, embedded); Methods in
brief (causal features, deny-list, calibration/threshold route);
How to run (venv, pipeline, `--offline`, app, tests); Limitations
(circularity, cold start not evaluated, same users across splits,
episode-count imbalance, do-not-deploy); License.

Dashboard (`src/app.py`, processed CSVs only, no live scoring of
user-entered credentials/IPs): (1) synthetic caveat banner first;
(2) headline metrics at frozen threshold, winner vs rules;
(3) alert explorer — filter test alerts by anomaly type / reason
code, showing causal feature values + codes with values;
(4) threshold explorer on validation predictions (FPR/recall/
precision/alerts-10k as threshold moves, frozen point marked);
(5) prevalence-scenario calculator — interactive p slider using
measured test Se/FPR and §6 maths, defaults 2.5/0.5/0.1/0.01%;
(6) per-type recall + archetype FPR table with counts/Wilson
intervals; (7) S1–S3 sensitivity summary. Must render with no
network and no raw-data dependency beyond processed CSVs.

## 13. Success checklist (§8 equivalent)

- [ ] Synthetic-only, labelled everywhere before metrics; NLP
      boilerplate stated; decision-point paragraph present
- [ ] Generator gates met pre-modelling (§2.1); hard-negative
      shares published; TEST-NET + no `.0`/`.255` test-enforced
- [ ] Causal features only; deny-list test-enforced; future-
      truncation causality test passes
- [ ] Rules pre-registered untuned; winner/threshold/calibration
      from validation only (val-A/val-B route); test scored once
- [ ] Per-type recall (counts + Wilson) + episode-level detection
      + archetype FPR + prevalence scenarios published
- [ ] S1/S2/S3 reported even if unflattering
- [ ] Exactly 5 charts; notebook executed, 0 errors, root resolved
      from notebook location (Day 1 lesson)
- [ ] pytest pass, `--cov=src --cov-fail-under=75`, coverage as a
      single final figure everywhere it is quoted
- [ ] black + ruff clean; `mypy src tests` clean from inside the
      day folder; orchestrator validate 11/11
- [ ] Streamlit smoke on port 8502: HTTP 200 on `/` and
      `/_stcore/health`, clean log, real `screenshots/dashboard.png`,
      server killed, port verified free
- [ ] One metric hand-validated from committed CSVs (diff ~0)
- [ ] Offline rebuild byte-identical; regeneration from seed 42
      byte-identical (incl. under a different `PYTHONHASHSEED`);
      every data file <1 MB, `data/` <5 MB, `.gitignore` excludes
      no part of `data/`
- [ ] Coder handoff: venv with pinned deps, draft README /
      `data/README.md` / insights; tester/optimizer/publisher per
      AGENTS.md; root README Day 45 Done (publisher date), 46–60
      Planned; CHANGELOG section above Day 44; staged push
      binaries-first (publisher only)

## 14. Risks

Trivial separability (guard in §8); burst correlation flattering
event recall (episode-level reporting, §6); IP-pool sharing making
fan-out features noisy by design (intended, disclosed); causal
feature builder correctness over speed (stateful, tested);
validation-B threshold granularity at 0.1% FPR (disclosed);
scope creep — MFA outcomes, auth methods, session duration,
user-agent parsing all excluded. No blockers: no network, licence,
credentials or real data.
