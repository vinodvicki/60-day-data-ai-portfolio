# Checkpoint — Stage 3 Coder (Day 45, 2026-12-22)

Stage only; no GitHub push. Screenshot is the tester gate
(AGENTS.md) and is not yet captured.

## What was produced

- Config mirroring Day 44 (pyproject, requirements + src/requirements
  with Day 44 pins verbatim, LICENSE, .pre-commit-config.yaml,
  .gitignore with **no** `data/` pattern) and a working `.venv`
  (Python 3.12.3, pinned deps + black 26.10.1/ruff 0.17.4/mypy 2.4.1;
  hardlinked from the Day 44 venv, verified importable).
- `src/`: `data_pipeline.py` (seed-42 generator incl. S1/S2 variants,
  raw/label writing, processed build, `--offline`), `features.py`
  (49 numeric + 2 categorical causal features, deny-list, region/
  distance tables, reason codes), `model.py` (rules R1–R7, model
  grids, Platt calibration, threshold rule, metrics), `make_charts.py`
  (exactly 5 charts), `app.py` (synthetic banner, headline winner vs
  rules, alert explorer with causal feature values + reason codes,
  val-B threshold explorer, prevalence calculator, type/archetype/
  episode tables, S1–S3).
- `data/`: `README.md`, `data_source.json` (`synthetic: true`,
  seed 42), raw log+labels in 6+6 gzip parts of 15,000 rows,
  `s1_events/s1_labels.csv.gz`, 16 processed files (incl. gzipped
  validation/test predictions with episode IDs, per-model scores,
  winner alert, reason codes and key causal feature values).
  Every data file <1 MB (max 657,836 B); `data/` total 2,638,640 B.
- `outputs/charts/` 5 PNGs (inspected, legible), `outputs/
  insights_summary.md`, `docs/methods_and_caveats.md`, draft
  `README.md` (synthetic banner + decision point + NLP note before
  metrics, 5 charts embedded, exact numbers), `notebooks/
  analysis.ipynb` (19 cells, executed, 0 errors, root resolved via
  `_find_root()`), `tests/` (conftest + generator/features/model/
  pipeline/charts/offline/smoke).

## Verified numbers

- Generator gates pass: 84,605 events, 82,762 normal (78k–86k),
  scored prevalence 2.416% (2.2–2.8%); burn-in 8,326/0 anomalies,
  train 42,461/1,061 (2.50%), validation 16,719/408 (2.44%),
  test 17,099/374 (2.19%). Test types T1 90, T2 69, T3 84, T4 61,
  T5 70 (all ≥40). Hard negatives: legit travel 717 (0.87% of
  normal), VPN egress 624 (0.75%), VPN neighbour 179 (0.22%), DHCP
  248 (0.30%), device replacement 114 (0.14%), late night 860,
  typo retries 1,924. TEST-NET-only + no `.0`/`.255` test-enforced.
- Winner HistGradientBoosting (31/0.06/300) by full-validation
  PR-AUC 0.962342 — trivial-separability guard (≥0.98) did **not**
  trip, test scored once after freezing. Validation PR-AUC:
  logistic C=0.1 0.822837, IsolationForest 0.673976, rules 0.271700,
  prevalence 0.024403. Grid: logistic C=1.0 0.822943 raw ranking;
  HistGB (15,0.06,300) 0.961893, (31,0.03,500) 0.961986.
- Frozen threshold 0.040582 (val-B FPR 0.996% ≤1%, Platt on val-A).
  Test: TP 349 FP 174 TN 16,551 FN 25; precision 0.667304, recall
  0.933155, FPR 0.010404, PR-AUC 0.944028, ROC-AUC 0.996989,
  Brier 0.003634, ECE 0.001092, 305.87 alerts/10k. Rules test:
  0.170385/0.673797/7.3363%, PR-AUC 0.278341. Logistic test
  0.647826/0.796791/0.9686%, PR-AUC 0.811541. IsolationForest test
  0.612091/0.649733/0.9208%, PR-AUC 0.630117.
- Per-type test recall: T1 90/90, T2 69/69, T3 61/84 (0.726),
  T4 61/61, T5 68/70; episodes detected 208/231 (T1 7/7, T5 10/10).
  Archetype FPR: traveller 51/2,579 (1.98%), office 82/8,913
  (0.92%), shift 30/3,613 (0.83%), night owl 11/1,620 (0.68%).
- Prevalence scenarios (test Se/FPR): precision 0.696959 @2.5%,
  0.310692 @0.5%, 0.082388 @0.1%, 0.008891 @0.01%; alerts/10k
  334.72/150.17/113.26/104.96. Sweep: 0.1% budget test precision
  0.903/recall 0.874; 2% budget 0.535/0.957.
- S1 spraying: recall 491/507 (0.968442), 5/5 episodes. S2 shift:
  n=16,893, prevalence 2.297%, precision 0.625940, recall 0.858247,
  FPR 0.012057, PR-AUC 0.878785. S3 unseen users: n=3,303,
  threshold 0.054502, precision 0.707317, recall 0.920635 (58/63),
  FPR 0.007407, PR-AUC 0.935817.
- Reason codes: ANY covers 332/349 TP alerts (95.1%) and 150/174
  FP alerts (86.2%). Permutation top: days_since_ip_last_seen
  0.074694, is_new_device 0.054183, circular hour distance 0.041279.
- Gates: pytest **33 passed**, coverage **77.03%** (`--cov=src
  --cov-fail-under=75`; single final figure, also in README);
  black + ruff clean; `mypy src tests` clean from the day folder
  (14 files); notebook nbconvert 0 errors; offline rebuild
  byte-identical and seed-42 regeneration byte-identical under
  `PYTHONHASHSEED=12345` (both in `test_offline.py`, included in
  the 33); hand validation from `test_predictions.csv.gz`:
  confusion 349/174/16,551/25 exact, precision/recall/FPR/PR-AUC
  diffs ≤4.2e-7 (6-dp rounding); Streamlit smoke on port 8502:
  HTTP 200 on `/` and `/_stcore/health` (`ok`), clean log, server
  killed, port verified free. Charts inspected visually, legible.

## Known gaps / decisions for tester

- `screenshots/dashboard.png` not captured — tester mandatory gate
  (fresh port 8502+, real capture, kill + port-free check). README
  does not embed it yet.
- Disclosed implementation choices where the plan was silent or
  inconsistent (methods doc): neighbouring-region fallback to the
  nearest region for f/g/h (no region <1500 km); known-device
  choice primary 85%/secondary 15%; `same_region_new_ip` = new IP
  with region unchanged from last event; Platt logistic default
  C=1.0, logit clip 1e-12; prediction CSVs carry 13 key causal
  feature columns beyond the plan list so the alert explorer can
  show reason-code values.
- Pipeline runtime ≈3.5 min (feature builds ×3, HistGB grid,
  permutation importance); full pytest ≈4 min including the offline
  rebuild. Coverage: `build_processed` is exercised via the offline
  subprocess (not coverage-counted); 77.03% is measured as-is.
- Honest weakness to keep prominent: validation PR-AUC 0.962 and
  three types at 100% test recall mean parts of this generator are
  easy; T3 unusual-hour (61/84) and traveller FPR are the real
  failure modes. Circularity caveat is in README/dashboard/data/
  insights/methods before metrics.

## Next role's first step

Tester: in this venv, re-run pytest+coverage, black/ruff/mypy,
pipeline `--offline` byte-identity, Streamlit smoke on a fresh port
with real `screenshots/dashboard.png`, hand-validate one metric,
inspect charts; report defects with exact numbers, do not edit code.
