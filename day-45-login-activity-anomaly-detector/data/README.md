# Day 45 data — synthetic login log (seed 42)

**Synthetic data only.** Everything under `data/` is fabricated by
`src/data_pipeline.py` (NumPy PCG64, seed 42); there is no network
fetch and no real user, host or login anywhere in it. Users are
`user_001`…`user_400`; IP addresses come only from the RFC 5737
documentation blocks `192.0.2.0/24` (TEST-NET-1),
`198.51.100.0/24` (TEST-NET-2) and `203.0.113.0/24` (TEST-NET-3),
never a `.0`/`.255` address; regions `region_a`…`region_h` are
fictional; timestamps are simulated naive UTC. No number derived
from this data estimates performance on a real identity provider.

## Layout

- `data_source.json` — provenance: `synthetic: true`, seed 42,
  generator version, parameter table, row counts by split/type,
  split dates, TEST-NET statement, raw-file hashes. Written by the
  default pipeline run; `--offline` never touches it.
- `raw/login_events_part1.csv.gz` … `part6` — event log in fixed
  15,000-row parts (84,605 events): `event_id`, `timestamp`,
  `user_id`, `ip_address`, `region`, `device_id`, `device_type`,
  `os_family`, `auth_result`. Device IDs are relabelled by
  first-seen chronological order so ID magnitude cannot leak
  normal-vs-anomaly origin.
- `raw/login_labels_part1.csv.gz` … `part6` — ground truth in the
  same row split, kept separate from features: `event_id`,
  `is_anomaly`, `anomaly_type`, `episode_id`, `archetype`,
  `hard_negative`. Joined only at evaluation.
- `raw/s1_events.csv.gz`, `raw/s1_labels.csv.gz` — S1 held-out
  password-spraying episodes (507 events, 5 episodes, test window
  only). Never merged into the primary log or its denominators;
  scored separately at the frozen threshold.
- `processed/` — split/model/threshold/calibration/type/slice/
  episode/sensitivity/prevalence/permutation/coefficient/feature/
  reason-code summaries (floats at 6 dp), gzipped validation+test
  predictions (scores per model, winner alert, reason codes, key
  causal feature values), and sampled error cases (no raw IP/device
  IDs). Every file <1 MB; `data/` total 2.6 MB (<5 MB rule).

## Splits (chronological)

Burn-in 2025-09-01–09-14 (8,326 normal, no anomalies, history
only); train 2025-09-15–11-23 (42,461 events, 2.50% anomalies);
validation 2025-11-24–12-21 (16,719, 2.44%; val-A calibrates,
val-B thresholds); test 2025-12-22–2026-01-18 (17,099, 2.19%).
History carries across split boundaries; labels never enter
features.

## Regeneration

```bash
.venv/bin/python src/data_pipeline.py            # regenerate raw + processed
.venv/bin/python src/data_pipeline.py --offline  # processed from committed raw
```

Regeneration from seed 42 reproduces the raw files byte-identically
(including under a different `PYTHONHASHSEED`); the offline rebuild
reproduces every processed CSV byte-identically. Gzip files use
mtime=0. S2 (parameter shift, seed 1042) raw data is not committed;
it is regenerated in-memory and only its metrics are published.
