# Day 45 — Login Activity Anomaly Detector: Research Brief

**Stage 1 (Researcher), 2026-12-22.** Roadmap entry: "Login Activity
Anomaly Detector — fabricated authentication logs to highlight unusual
times, IP changes, and failed-login patterns. Deliverable: anomaly
alerts dashboard with privacy-safe data." Phase: Cybersecurity
(Days 43–45). Roadmap skills: classification, unsupervised, NLP,
explainability. Day 44 (Network Intrusion Detection) is live
(2026-12-21, head `716491c`, CI #597 green); this brief mirrors its
structure, pins, and false-positive-first evaluation discipline.

**Headline honesty note.** This is a *synthetic-data methods
demonstration*, not a detector validated on real authentication
traffic. Every number the later stages publish is conditional on the
generator described here. The README, dashboard banner,
`data/README.md`, and insights summary must all say "synthetic"
before they say any metric. Nothing in this project estimates
performance on a real identity provider, and no alert threshold from
it should be deployed anywhere.

## 1. Why synthetic, and why no real dataset is needed

The roadmap itself specifies *fabricated* logs, and that is the right
call for three independent reasons:

1. **Privacy.** Real authentication logs are among the most sensitive
   operational data an organisation holds: they reveal who was where,
   when, on what device, and how often they fail to log in. Even
   "anonymised" public releases carry re-identification risk through
   behavioural fingerprints (a user's hour/IP/device pattern is close
   to unique). A portfolio project has no need and no right to touch
   such data.
2. **No licence-clear, label-clear public benchmark fits.** Unlike
   Day 44's RT-IoT2022 (CC BY 4.0, primary-source download), there is
   no widely recognised public login-log benchmark that is
   simultaneously (a) redistributable under a clear licence,
   (b) labelled at event level with anomaly *types*, and
   (c) free of real people's behaviour. Chasing one would spend the
   day on provenance for data the roadmap does not ask for.
3. **Ground truth by construction.** The pedagogical point of Day 45
   is the *detection machinery* — causal per-user history features,
   rule vs unsupervised vs supervised comparison, threshold choice
   under a false-positive budget, reason codes. Synthetic injection
   gives exact ground truth (which events, which type, which episode)
   that real logs never have, so per-type recall is measurable at
   all.

The cost is circularity (§7): the detector is evaluated on the same
generator family that produced its training data. That caveat is
structural, must be stated wherever metrics appear, and is partly
mitigated — never removed — by the held-out anomaly type and
parameter-shift sensitivities in §8.

**NLP note (roadmap boilerplate).** Login logs have no free text:
fields are timestamps, pseudonymous IDs, IPs, regions, devices, and
outcomes. There is no honest NLP component. The project must say so
explicitly rather than invent one (e.g. TF-IDF over device strings
would be theatre). The nearest legitimate text element is
deterministic, template-generated *reason codes* for alerts (§9) —
that is explainability, not NLP, and will be labelled as such.

## 2. Privacy-safe synthetic identities (verified facts)

- **Users:** pseudonymous `user_001` … `user_400`. No names, emails,
  or attributes modelled on real people. Behavioural archetypes
  (office-hours, shift worker, night owl, frequent traveller) are
  generator parameters, not demographics; no protected attribute is
  simulated or inferred.
- **IP addresses:** only from the three IPv4 documentation blocks
  reserved by **RFC 5737** (Cotton & Vegoda, January 2010;
  verified 2026-12-22 via the IETF datatracker,
  <https://datatracker.ietf.org/doc/html/rfc5737>, and the IANA
  IPv4 Special-Purpose Address Registry):
  `192.0.2.0/24` (TEST-NET-1), `198.51.100.0/24` (TEST-NET-2),
  `203.0.113.0/24` (TEST-NET-3) — 256 addresses each, 768 total.
  RFC 5737: addresses in these blocks "SHOULD NOT appear on the
  public Internet" and are provided for documentation/examples
  without coordination with any registry. They are therefore
  guaranteed not to belong to any real host. A test must assert
  every generated IP lies in one of the three blocks (and is not a
  `.0`/`.255` boundary address).
- **Regions:** fictional codes `region_a` … `region_h` (country-like
  granularity, per the roadmap's "IP changes", but *not* real
  countries and not real geolocation). Each region owns a disjoint
  slice of the TEST-NET space (8 regions × 64 addresses = 512 of the
  768 available), so region is a deterministic function of IP —
  exactly as GeoIP lookup makes it in production, hence a legitimate
  observable, not leakage. Inter-region "distances" are an invented
  symmetric matrix in km-like units used only for impossible-travel
  speed; the matrix is published with the generator parameters.
- **Devices:** pseudonymous `device_0001`-style IDs plus coarse
  `device_type` (laptop/mobile/tablet) and OS family. No
  user-agent strings, no fingerprints.
- **Determinism:** seed **42** everywhere (generator, splits are
  chronological so need no seed, model seeds fixed), NumPy
  `Generator` (PCG64). `data/data_source.json` records
  `synthetic: true`, `seed: 42`, generator version, full parameter
  table (or its hash + path), row counts, and split dates. The
  generator code is committed; anyone can regenerate byte-identical
  data offline. No network fetch exists in this project at all.

## 3. Proposed scale and calendar (for the planner to freeze)

| Parameter | Proposed value | Rationale |
|---|---|---|
| Users | 400 | Enough per-user history diversity; home IPs fit TEST-NET pool |
| Simulated calendar | 2025-09-01 (Mon) – 2026-01-18 (Sun), 140 days | Clean weekday alignment; dates are simulated, labelled as such |
| Burn-in (history only, unscored) | Days 1–14: 2025-09-01 – 2025-09-14 | Per-user baselines exist before any scored event |
| Train | Days 15–84: 2025-09-15 – 2025-11-23 (70 d) | ≈40,600 normal events at 1.45/user/day |
| Validation | Days 85–112: 2025-11-24 – 2025-12-21 (28 d) | Threshold/model selection only |
| Test | Days 113–140: 2025-12-22 – 2026-01-18 (28 d) | Scored once, threshold frozen |
| Normal event rate | ≈1.45 logins/user/day averaged over week (≈81,200 normal events total; ≈16,240 per 28-day split) | Weekday-heavy, archetype-dependent; exact counts are generator output, to be published as generated |
| Anomaly prevalence (scored splits) | ≈2.5% of events | ≈1,040 train / ≈416 validation / ≈416 test anomaly events; deliberately higher than production so per-type recall is estimable — prevalence scenarios (§8) re-weight to realistic rates |
| Anomaly types (primary) | 5 (§5), roughly balanced | ≈80 test events/type average → Wilson 95% half-width ≈±0.09 at recall 0.8; counts must be printed beside every per-type figure |

These are *design targets*, not results. If the coder's generator
lands materially off them (e.g. prevalence 4% because burst episodes
emit more events than budgeted), that is a plan deviation to report,
not silently absorb — prevalence drives every precision number.

## 4. Normal-behaviour generator (transparent, with hard negatives)

Each user has a latent profile drawn once: archetype, home region,
home IP (stable, with occasional DHCP-style host change *within* the
home slice), 1–2 known devices, typical active hours (archetype
mean/spread on a circular clock), weekday/weekend activity rates,
and a baseline typo-failure probability. Normal events then sample:
timestamp from the user's hour distribution, IP = home IP (mostly),
device = known device, outcome = success with occasional typo
failure (sometimes 2–3 in a row, then success — this is normal and
must not be labelled anomalous).

**Hard negatives are mandatory.** Without benign novelty, every
"new IP / new device / odd hour" rule scores perfectly and the
project proves nothing. The normal generator must include, at rates
comparable to the anomaly rates they mimic:

- **Legitimate travel:** user logs in from another region for a few
  days at plausible travel speed (≈0.3% of events), sometimes with a
  new device.
- **Device replacement:** a user permanently switches to a new
  device (≈0.2% of events are first-seen-device but benign).
- **VPN/egress change:** home-region IP changes to a different
  TEST-NET slice without region change, or brief region flip-flop
  (split-tunnel artefact).
- **Schedule drift:** shift workers and night owls whose "unusual
  hour" is only unusual globally, not for them; occasional genuine
  late nights for office-hours users.
- **Typo clusters:** success after 2–3 failures from home IP/device.

If a rule or model cannot separate these from attacks, that *is* the
finding, and it must be reported, not tuned away by weakening the
hard negatives after seeing scores. Generator parameters are frozen
in the plan before the coder runs anything.

## 5. Anomaly taxonomy (injected, ground truth held separately)

Five primary types, injected as *episodes* (an episode emits 1–N
events sharing an `episode_id`):

1. **Credential-stuffing / brute-force burst** — many failures
   (proposed 6–30 over 2–20 min) against one user from one or a few
   foreign IPs, mostly failing; occasional final success (then it
   overlaps type 5 — label by episode origin, disclose overlap).
2. **Impossible travel / region change** — a successful login from a
   distant region too soon after the user's previous event for the
   invented distance matrix (implied speed above a stated cap,
   e.g. >900 km/h-equivalent), often new device.
3. **Unusual hour** — login (success or failure) far outside the
   user's own hour distribution (e.g. 02:00–05:00 for an
   office-hours user) from home or near-home IP/device, so hour is
   the *only* strong signal. Deliberately the hardest type.
4. **New device + new IP** — success from a never-seen device and
   never-seen IP in the home or a neighbouring region at a plausible
   hour (session hijack / stolen credential shape).
5. **Success after failure run** — ≥4 failures then a success within
   a short window from a foreign IP/device (password guessed).

**Severity variation is mandatory:** each type's parameters are drawn
from distributions that overlap normal behaviour at the mild end
(small bursts of 6, hour 2σ out, neighbouring region, slow travel).
A generator whose anomalies are all cartoonish produces a detector
that has learned the cartoon. The parameter ranges per type are
published in `docs/methods_and_caveats.md`.

**Ground-truth separation:** `is_anomaly`, `anomaly_type`, and
`episode_id` live in a separate labels file joined only at
evaluation. They never appear in the feature table, and a test
asserts the feature allow-list excludes them (plus raw `user_id`,
raw IP, and raw `device_id` — §6).

## 6. Causal features (prior history only — the core discipline)

Every feature for an event at time *t* is computed **only** from
events with timestamp < *t* (strictly prior; ties broken by event
order). History carries across split boundaries — validation/test
features may use train-period events as history, exactly as a
deployed system would — but labels never enter features, and no
statistic is fit on validation/test (scalers, encoders, imputation
fit on train only, inside sklearn Pipelines, as Day 44).

Proposed feature families (planner freezes the exact list):

- **Recency/velocity:** minutes since user's last event / last
  success / last failure; user event counts in prior 10 min / 1 h /
  24 h / 7 d; failure counts and failure rate in same windows;
  current consecutive-failure streak immediately before this event.
- **Novelty vs user's prior seen-set:** `is_new_ip`, `is_new_device`,
  `is_new_region`, `is_new_device_type`; counts of distinct
  IPs/devices/regions in prior 7 d / 30 d; days since this IP/device
  last seen for this user (capped, with a never-seen indicator).
- **Hour deviation:** circular distance of event hour from user's
  prior circular mean hour; user's prior empirical frequency of this
  hour bucket; is-weekend vs user's prior weekend rate. (Global
  hour features alone would flag every night owl — per-user is the
  point.)
- **Travel:** region changed since last event; invented distance
  from last region; implied speed = distance / hours since last
  event (capped); same-region-but-new-IP indicator.
- **IP-level (cross-user):** distinct users seen from this IP in
  prior 1 h / 24 h (fan-out — the password-spraying signal);
  failures from this IP in prior 1 h; IP's prior failure rate.
- **Context:** `auth_result` of *this* event is **not** a feature
  for scoring this event if the alert decision is pre-auth… planner
  must decide and state the decision point. Recommendation: score
  the event *as observed* (result known) because types 2–5 are
  defined on successes and type 1 on failures; but then
  `auth_result` itself must be excluded as a feature (it is part of
  the label definition — including it leaks: e.g. "success after
  failures" becomes trivially separable). Prior outcomes are
  features; current outcome is not. This choice and its consequence
  must be documented in one paragraph a non-specialist can follow.
- **History depth:** user's prior event count (log), days since
  first seen — lets models discount novelty for thin-history users.

**Excluded (deny-list, test-enforced):** `is_anomaly`,
`anomaly_type`, `episode_id`, raw `user_id`, raw IP address, raw
`device_id`, absolute timestamp (only derived cyclical/relative
quantities), and any aggregate computed over a window that includes
the current or future events. Raw IDs are excluded because a
supervised model would memorise which users/IPs the generator
targeted — a fingerprint of the simulation, not behaviour (the
Day 44 window-size lesson, applied prospectively).

**Cold start:** all 400 users exist from day 1; the 14-day burn-in
means no scored event has empty history. New-joiner cold start is
therefore *not* evaluated — disclose as a limitation, do not claim
it. (A grouped-by-user sensitivity, §8, partly covers unseen-user
generalisation.)

## 7. Leakage and circularity risks (named, with mitigations)

| Risk | How it would inflate scores | Mitigation frozen here |
|---|---|---|
| Future information in features | "Distinct IPs today" uses events after *t* | Strictly-prior windows; unit test: shuffling/truncating future events must not change earlier features |
| Label-definition leakage | `auth_result`, streak including current event | Current outcome excluded; streak counts prior failures only |
| ID memorisation | Model learns targeted users/IPs | Raw IDs deny-listed; only history aggregates enter |
| Episode correlation | A 30-event burst is 30 easy TPs; event recall flatters | Report **episode-level** detection too: episode detected if ≥1 alert in it; events/minutes to first alert. Per-type event recall always with counts |
| Generator circularity | Train/test anomalies from same distributions; model learns generator quirks | Held-out type + parameter-shift sensitivities (§8); caveat banner everywhere; severity overlap (§5) |
| Threshold peeking | Tuning on test | Threshold + model choice on validation only; test scored once (Days 43–44 rule) |
| Prevalence flattery | 2.5% synthetic prevalence ≫ production | Prevalence scenarios at 0.5% / 0.1% / 0.01% (§8); alerts-per-10k always reported |
| Hard-negative absence | Novelty = anomaly perfectly | §4 hard negatives at comparable rates, frozen pre-build |

## 8. Methods and evaluation plan

**Models compared** (all on identical causal features):

1. **Prevalence baseline** — constant score; PR-AUC floor = prevalence.
2. **Transparent rule baseline** — a small named rule set an analyst
   could write by hand (e.g. ≥5 failures/10 min for user; new region
   + implied speed over cap; new device + new IP + success;
   success after ≥4 failures/30 min; hour ≥3σ from user mean + new
   IP). Rules are pre-registered in the plan; if any rule threshold
   is tuned, it is tuned on validation only and the tuning is
   disclosed. This is the bar ML must beat to justify itself.
3. **IsolationForest (unsupervised)** — trained on *normal-only*
   train events (labels exist by construction; in production this
   corresponds to training on assumed-clean history — state that
   assumption). Score threshold set by the validation FPR budget,
   not by guessing `contamination`.
4. **Logistic regression (supervised)** — scaled features,
   `class_weight="balanced"`, interpretable coefficients.
5. **HistGradientBoosting (supervised)** — Day 44 hyperparameters as
   starting point (max_iter 300, learning_rate 0.06,
   max_leaf_nodes 31, seed fixed); no test-driven tuning.

Winner = highest validation PR-AUC, tie-break lower validation
Brier (Day 44 rule). All models also reported at the common
operating rule so the comparison is not winner-only.

**Operating threshold:** lowest threshold with **validation
FPR ≤ 1%** (Days 43–44 comparability), frozen before test scoring;
plus a published sweep at FPR budgets 0.1% / 0.5% / 1% / 2% so the
alert-volume cost of the choice is visible. Note what 1% means at
login scale: ≈100 false alerts per 10,000 logins regardless of
prevalence — the sweep exists so a reader can pick 0.1% and see the
recall price.

**Test metrics (once, at frozen threshold):** TP/FP/TN/FN,
precision, recall, FPR, alerts per 10,000 events, PR-AUC (primary
ranking metric; baseline = prevalence), ROC-AUC (secondary),
Brier + calibration (10 bins, ECE) for probabilistic models.
IsolationForest scores are not probabilities — no calibration claim
for it; if logistic/HistGB probabilities are recalibrated
(Platt/isotonic), the calibrator fits on validation and the
threshold is then chosen on the same validation — disclose that
mild optimism, or split validation chronologically
calibrate-then-threshold; planner picks one and writes it down.

**Per-type and per-slice reporting:** recall per anomaly type with
counts + Wilson 95% intervals; FPR by archetype (shift workers and
frequent travellers are the expected false-alarm sources — if they
are not, suspect the generator); episode-level detection rate and
time-to-first-alert for burst episodes.

**Prevalence scenarios (maths verified 2026-12-22).** With test
sensitivity *Se* and FPR *f*, scenario precision at prevalence *p*
is `Se·p / (Se·p + f·(1−p))` and alerts/10k is
`10,000·(Se·p + f·(1−p))`. Worked example at Se = 0.90, f = 1%:
p = 2% → precision 0.647, 278 alerts/10k; p = 0.5% → 0.311,
145/10k; p = 0.1% → 0.083, 109/10k; p = 0.01% → 0.009, 101/10k.
At f = 0.5% the same sensitivities give 0.786 / 0.475 / 0.153 /
0.018. The lesson the dashboard must teach: at realistic prevalence
the false-positive rate, not recall, decides whether analysts drown.
Scenarios use *measured* test Se/f, at p = 2.5% (as generated),
0.5%, 0.1%, 0.01%.

**Generalisation sensitivities (reported even if unflattering):**

- **S1 Held-out anomaly type:** *password spraying* — one foreign IP
  tries 1–2 failures each against many users over hours (weak
  per-user signal, strong IP fan-out). Generated **only in the test
  period**, excluded from primary test metrics, scored separately at
  the frozen threshold. Never in train/validation, so no model or
  rule was tuned for it.
- **S2 Parameter shift:** a second generated set (seed 1042, same
  calendar shape as test) with milder parameters — burst sizes
  halved, hour shifts smaller, travel distances shorter, hard
  negatives slightly more frequent — scored at the frozen threshold.
  This is the closest available proxy for "the real world differs
  from my generator".
- **S3 Grouped-by-user:** refit winner excluding a random 20% of
  users from training; score those users' test events (their history
  still builds features). Tests unseen-user generalisation that the
  chronological split cannot.
- **S4 Feature ablation:** winner refit without IP fan-out features
  (what if cross-user IP telemetry is unavailable?) — optional if
  planner judges scope tight; S1/S2 are not optional.

**Split justification.** Chronological (not random, not grouped) is
primary because deployment is chronological and per-user history is
the feature premise: a random split would leak future behaviour
into training and destroy the causal-feature story; a grouped split
would test a different question (new users) and is covered as S3.
Disclose that the same users appear in all splits by design.

## 9. Explainability plan

- **Reason codes on every alert**, from a deterministic rule layer
  over the causal features (independent of which model fired):
  e.g. `FAILURE_BURST`, `NEW_REGION_FAST_TRAVEL`, `NEW_DEVICE`,
  `NEW_IP`, `UNUSUAL_HOUR_FOR_USER`, `SUCCESS_AFTER_FAILURES`,
  `IP_FANOUT_HIGH`. Each alert carries its top codes with the
  underlying values ("7 failures in prior 10 min; first-seen device;
  region changed 40 min after last login"). Report code coverage
  (% alerts with ≥1 code) and code distribution for TP vs FP — if
  FP alerts carry the same codes as TP, the codes explain the
  *features*, not correctness, and that must be said.
- **Permutation importance** on validation (PR-AUC scoring, 5
  repeats, seed fixed) for the winner; **logistic coefficients**
  published regardless of winner. No SHAP — not in the pinned
  dependency set, and adding a dependency for one chart violates
  the portfolio's small-pinned-deps rule.
- **Error cases:** a committed `error_cases.csv` of sampled FP/FN
  events with features + reason codes, discussed honestly in the
  insights summary (which hard negatives fooled it; which mild
  anomalies it missed).

## 10. Deliverables (mirroring Day 44 exactly)

```
day-45-login-activity-anomaly-detector/
├── README.md  LICENSE  pyproject.toml  requirements.txt
├── .gitignore  .pre-commit-config.yaml
├── research_brief.md  plan.md  test_report.md  publisher_handoff.md
├── checkpoint-stage1-researcher.md … checkpoint-stage5-optimizer.md
├── data/
│   ├── README.md  data_source.json   (synthetic: true, seed: 42)
│   ├── raw/    (generated event log, gzip parts <1 MB each if
│   │            committed; labels file separate from features)
│   └── processed/ (model_metrics, threshold_sweep, calibration_bins,
│       type_metrics, slice_metrics, sensitivity_metrics,
│       prevalence_scenarios, permutation_importance, feature_summary,
│       split_summary, validation_predictions, test_predictions,
│       error_cases — final list frozen by planner/coder, each <1 MB)
├── docs/methods_and_caveats.md  (generator parameters, taxonomy,
│                                 circularity, decision-point note)
├── notebooks/analysis.ipynb (executed, 0 errors)
├── outputs/insights_summary.md
├── outputs/charts/01_*.png … 05_*.png (exactly 5)
├── screenshots/dashboard.png (real Streamlit capture)
├── src/__init__.py  data_pipeline.py  features.py  model.py
│   make_charts.py  app.py  requirements.txt
└── tests/conftest.py  test_features.py  test_model.py
    test_pipeline.py  test_make_charts.py  test_offline.py  test_smoke.py
```

Proposed charts (planner freezes): 01 event composition by split and
anomaly type (prevalence honesty); 02 PR curves (validation: rules
vs IsolationForest vs logistic vs HistGB vs prevalence floor);
03 threshold tradeoff (validation FPR/recall/precision, frozen
threshold + FPR budgets marked); 04 per-type recall (test, counts +
Wilson intervals) and FPR by archetype; 05 calibration (test bins vs
diagonal, counts annotated).

Dashboard (Streamlit, from processed CSVs): synthetic-data caveat
banner first; headline metrics at frozen threshold; alert explorer
(filter test alerts by type/reason code, showing causal feature
values); threshold explorer on validation predictions;
prevalence-scenario calculator (the §8 maths, interactive);
per-type table. No live scoring of user-entered "real" credentials
or IPs — the dashboard explores the synthetic set only.

**Pins (verbatim Day 44, Python 3.12.3, no new dependency):**
pandas==3.1.1, numpy==2.5.5, matplotlib==3.11.2, plotly==7.1.0,
streamlit==1.67.0, requests==2.34.2, pytest==9.2.0,
pytest-cov==7.1.0, jupyter==1.1.1, nbformat==5.11.1,
scikit-learn==1.9.1, scipy==1.18.1. (`requests` is unused — no
network in this project — but stays for pin consistency across
days, as in Day 44's verbatim carry-over; planner may note it.)

**Data-size rule:** ≈85k events × ~14 columns is roughly 10–14 MB as
plain CSV, ~1.5–3 MB gzipped. Commit gzip parts each <1 MB with
`data/` total <5 MB (Day 44 pattern), or — since the generator +
seed reproduce the data byte-identically — commit a smaller extract
and regenerate; planner/coder must verify actual sizes and keep the
offline rebuild byte-identical either way. Processed prediction
CSVs cover validation+test only (≈33k rows), not the full log.

## 11. Risks and blockers

- **Trivial separability** is the main failure mode: if test PR-AUC
  ≈ 1.0 and per-type recall ≈ 100%, the generator was too easy and
  the honest response is to say so prominently (and, if caught at
  coder stage before freeze, strengthen hard negatives / severity
  overlap — a *design* fix, disclosed in the plan amendment, never
  a post-hoc metric massage).
- **Burst correlation** inflating event-level metrics — mitigated by
  episode-level reporting (§7); planner must ensure `episode_id`
  survives into processed predictions for evaluation joins.
- **IP pool exhaustion:** 400 home IPs + travel/anomaly IPs within
  512 region-sliced addresses requires deliberate reuse (shared
  egress/NAT-style IPs are realistic anyway); coder must assert no
  address leaves TEST-NET space and no `.0`/`.255` is emitted.
- **Runtime:** causal feature construction over ~85k events with
  per-user windows must be vectorised or efficiently grouped
  (expanding/rolling per user), not a Python loop over events with
  full-history scans; HistGB on ~42k train rows is trivial.
  Feature-build correctness tests (causality, deny-list) matter
  more than speed.
- **Scope creep:** MFA outcomes, auth methods, session duration,
  user-agent parsing — all excluded unless the planner explicitly
  adds one with a reason. The five types + hard negatives + S1/S2
  already fill the day.
- **No blockers:** no network, no licence, no credentials, no real
  data. The only external facts needed were RFC 5737 (verified
  above, reuse verbatim — do not re-search) and the Day 44 pins/
  structure (read from disk).

## 12. Handoff to planner

Freeze in `plan.md`: exact generator parameters (archetype mix,
rates, hard-negative rates, per-type parameter ranges, severity
overlap), exact feature list + decision-point paragraph, rule set,
model hyperparameters, calibration route, FPR budget, S1/S2/S3
scope, file tree, chart list, and the §8-equivalent success
checklist. Where the plan differs from this brief, the plan wins
and the difference is noted (portfolio rule).
