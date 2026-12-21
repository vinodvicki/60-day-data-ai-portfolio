# Day 44 — Network Intrusion Detection: Research Brief

**Stage 1 (Researcher), 2026-12-21.** Roadmap entry: "Network Intrusion
Detection — Explore benchmark traffic records and classify suspicious
activity under transparent experimental splits. Deliverable: Security
event analysis notebook and metrics report." Phase: Cybersecurity
(Days 43–45). Suggested data: public IDS benchmarks.

## 1. Candidate benchmarks verified from scratch (2026-12-21)

| Candidate | Access verified | Licence / terms verified | Verdict |
|---|---|---|---|
| UNSW-NB15 (UNSW Canberra) | Official page `research.unsw.edu.au/projects/unsw-nb15-dataset` links source files via a "HERE" (SharePoint) link; direct fetch of the official page returned HTTP 503 in this run, and the partition CSVs (train 175,341 / test 82,332) are not at a stable no-key URL. Kaggle/Hugging Face mirrors exist but are third-party copies (one mirror is documented to have train/test filenames swapped). | "Free use … for academic research purposes is hereby granted in perpetuity. Use for commercial purposes should be agreed by the authors." Five papers must be cited. No redistribution grant, no CC licence. | **Rejected for this build**: licence is academic-only with no redistribution right for committed extracts, and official download was not reliably accessible without a mirror. Mirror use would violate the no-Kaggle-mirror rule. |
| CICIDS2017 (UNB Canadian Institute for Cybersecurity) | Official page `unb.ca/cic/datasets/ids-2017.html`; labelled-flow CSVs (`MachineLearningCSV.zip`, ~2.8M flows) offered to researchers. | "Publicly available for researchers"; cite Sharafaldin et al. (2018). No explicit licence or redistribution grant. | **Rejected**: vague licence, very large, and well-documented leakage/label problems (identifier/timestamp fields, duplicated flows, day-of-capture confounded with attack type) would dominate a one-day build. |
| NSL-KDD (UNB CIC) | Official page `unb.ca/cic/datasets/nsl.html` now states **"We apologize, this dataset is no longer available."** Only third-party mirrors remain. | Redistribution/mirroring allowed with citation to Tavallaee et al. (2009), but provenance of any mirror copy cannot be checked against an official file/hash. | **Rejected**: official download withdrawn; 1998 DARPA-derived traffic in any case. Its duplicate-record lesson is applied to the chosen data (exact-dedup + conflicting-label removal). |
| KDD Cup 1999 (UCI id 130) | UCI direct download, no key. | CC BY 4.0 on UCI. | **Rejected on quality, not licence**: 1998 simulated military traffic, ~78% redundant training records (the flaw NSL-KDD was created to fix); superseded as a benchmark. |
| **RT-IoT2022 (UCI id 942)** | **Direct no-key CSV verified live 2026-12-21**: `https://archive.ics.uci.edu/static/public/942/data.csv` returned HTTP 200, 43,441,554 bytes, SHA-256 `289632f1…d7d90` (full hash recorded by the pipeline in `data/data_source.json`). Dataset page: `https://archive.ics.uci.edu/dataset/942/rt-iot2022`. | **CC BY 4.0** (verified on the UCI dataset page: "licensed under a Creative Commons Attribution 4.0 International (CC BY 4.0) license"). Citation: S., B. & Nagapadma, R. (2023). RT-IoT2022 [Dataset]. UCI Machine Learning Repository. https://doi.org/10.24432/C5P338 | **Chosen**: only candidate that is simultaneously a recognised public IDS benchmark, licence-clear for redistribution of a slim extract with attribution, and downloadable from the primary source with no key, account, or mirror. |

## 2. Chosen data — verified facts (probe of the live file)

- 123,117 flow records × 85 columns (`id`, 83 features, `Attack_type`);
  no missing values, no infinite values. Features are Zeek/Flowmeter
  bidirectional flow statistics (duration, packet/payload counts,
  inter-arrival times, TCP flag counts, header/window sizes) plus
  `proto` (tcp/udp/icmp) and `service` (dns/mqtt/http/ssl/…/`-`).
  No IP addresses and no timestamps are present in the UCI file.
- Labels (`Attack_type`, 12 values). Normal device traffic (3):
  `Thing_Speak` 8,108; `MQTT_Publish` 4,146; `Wipro_bulb` 253 —
  **normal total 12,507 (10.16%)**. Attacks (9): `DOS_SYN_Hping`
  94,659; `ARP_poisioning` 7,750; `NMAP_UDP_SCAN` 2,590;
  `NMAP_XMAS_TREE_SCAN` 2,010; `NMAP_OS_DETECTION` 2,000;
  `NMAP_TCP_scan` 1,002; `DDOS_Slowloris` 534;
  `Metasploit_Brute_Force_SSH` 37; `NMAP_FIN_SCAN` 28 —
  **attack total 110,610 (89.84%)**.
- **Prevalence is inverted versus any real network**: attacks are
  ~90% of flows and one tool run (`DOS_SYN_Hping`) is 76.9% of all
  rows. Accuracy and PR-AUC will look near-perfect for almost any
  model; the honest metrics are false-positive rate on the small
  normal class, per-attack-category recall (especially the 28- and
  37-row categories), and precision re-weighted to realistic attack
  prevalence (1% / 0.1% scenarios).
- UCI page inconsistency to disclose: the page's "Normal Patterns"
  list includes `Amazon-Alexa 86842`, which does not appear in the
  downloaded file, and its counts do not sum to 123,117. The file
  itself (hash above) is the source of truth for this build.
- Duplicates: 5,195 exact duplicate rows ignoring `id`; 5,202
  duplicate feature vectors, of which 6 feature vectors carry more
  than one `Attack_type` (label noise). Dropping ports (below)
  creates further duplicates — the pipeline must count and remove
  them before splitting, or identical flows will straddle splits.
- Fingerprint risk: `fwd_init_window_size == 64` for exactly the
  94,659 `DOS_SYN_Hping` rows, and `fwd_last_window_size == 64`
  likewise — a tool fingerprint, not behaviour. A sensitivity model
  without window-size features is mandatory. `service` is also
  partly a device fingerprint (normal classes are named devices);
  sensitivity without `service` is required. One constant column
  (`bwd_URG_flag_count`); several exact linear redundancies
  (e.g. `flow_pkts_payload.tot = fwd + bwd` exactly).

## 3. Leakage and split discipline (for the planner)

- Drop `id`, `id.orig_p`, `id.resp_p` (row identifier + ports;
  ephemeral source port is a session fingerprint, destination port
  is retained only through the coarser `service` field).
- Exact-dedup on the remaining feature vector + label; drop entire
  feature-vector groups whose labels conflict (ambiguous ground
  truth), counting both.
- No timestamp/session/device-instance field exists, so a temporal
  or session-grouped split is impossible; flows from one tool run
  are near-identical and a random split measures within-benchmark
  interpolation, **not** detection of unseen attacks. Primary split:
  stratified by `Attack_type` 60/20/20 (train/validation/test),
  seed fixed, so rare categories appear in every split. Mandatory
  generalisation sensitivities: leave-one-attack-type-out recall and
  leave-one-normal-device-out false-positive rate.
- Threshold and model selection on validation only; test touched
  once. Operating rule pre-registered: lowest threshold with
  validation FPR ≤ 1% (false-positive-first, as Day 43).

## 4. Metrics (false-positive focus)

Prevalence baseline + a simple transparent baseline (logistic
regression on a small named feature set) before full models
(logistic regression vs HistGradientBoosting vs RandomForest on the
full allow-list). Report PR-AUC, ROC-AUC, Brier, calibration ECE,
and at the frozen threshold: TP/FP/TN/FN, precision, recall, FPR,
alerts per 10,000 flows, per-attack-category recall with counts,
per-normal-device FPR, and scenario precision at 10% / 1% / 0.1%
attack prevalence using test sensitivity/FPR.

## 5. Caveats that must be front and centre

Benchmark ≠ production IDS: one IoT lab testbed, staged tool attacks
(Hping/Nmap/Slowloris/Metasploit), normal traffic from three named
device patterns only, attack prevalence ~90% (inverted), no
timestamps/IPs/session structure, near-duplicate flows from single
tool runs, tool fingerprints in window sizes, tiny rare categories
(28/37 rows), and a UCI page whose stated class counts do not match
the file. Nothing here estimates performance on a real network.

## 6. Commit-size feasibility

Full 81-feature extract (ports/id dropped) gzips to ~3.0 MB; split
into <1 MB gzip parts under `data/raw/`, processed CSVs kept small,
total `data/` < 5 MB. Raw 43 MB download is git-ignored cache
(`data/raw/cache_*`) and deleted/regenerable; offline rebuild from
the committed extract must reproduce processed CSVs byte-identically.
