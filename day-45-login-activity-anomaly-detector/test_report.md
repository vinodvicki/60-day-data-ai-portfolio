# Test report — Day 45 Login Activity Anomaly Detector (2026-12-22)

Stage 4 (Tester), independent verification in the coder `.venv`
(Python 3.12.3). No code/README/data edited by the tester; defects
below are reported for the optimizer/coder, not silently fixed.
Stage only, no GitHub push.

## Verdict

**CONDITIONAL PASS — one blocking gate failure (D1, ruff).** Every
number, data, notebook, offline, smoke and validate gate passes;
the tree is not release-ready until D1 is fixed and ruff re-run
clean. D2/D3 are non-blocking disclosure/polish items.
*(Stage 5 optimizer: D1–D3 all resolved and re-verified — see
"Optimizer resolution" at the end of this report.)*

## Gates (PASS/FAIL, exact)

- **pytest + coverage: PASS.** `pytest tests -q --cov=src
  --cov-fail-under=75` → **33 passed** in 229.90s, coverage
  **77.03%** (single final figure, matches coder claim exactly;
  app.py 100%, features 98.16%, make_charts 91.93%, model 93.57%,
  data_pipeline 61.18%).
- **black: PASS.** `black --check src tests` → 14 files unchanged.
- **ruff: FAIL (D1).** `ruff check src tests` → 1 error, F841
  unused variable `row` at `tests/test_pipeline.py:112`. Coder
  claim "ruff clean" does not reproduce on `src tests`.
- **mypy: PASS.** `python -m mypy src tests` from the day folder →
  no issues, 14 files.
- **Notebook: PASS.** `jupyter nbconvert --execute` to a temp copy
  (committed notebook untouched) → 19 cells, **0 error cells**
  (committed notebook also 19 cells / 0 errors).
- **Offline byte-identity: PASS.** SHA-256 of all 32 `data/` files
  before vs after `PYTHONHASHSEED=12345 python
  src/data_pipeline.py --offline` (3m18s, exit 0, backup kept in
  `/tmp` during the run) → **byte-identical, all 32 files**,
  `data_source.json` untouched. Grid output reproduced the frozen
  threshold 0.040582 and test confusion 349/174/16,551/25.
- **Streamlit smoke + screenshot: PASS.** Fresh port **8503**
  (8502/8503 verified free first): HTTP 200 on `/`, `ok` + HTTP 200
  on `/_stcore/health`, clean server log. Real capture via headless
  Chromium (CDP, 18s real wait — a `--virtual-time-budget` capture
  was only the Streamlit skeleton and was discarded) to
  `screenshots/dashboard.png` (**355,935 bytes**, 1400×2400),
  inspected visually: synthetic banner, winner histgb, test PR-AUC
  0.9440, recall 0.933, FPR 1.04%, threshold 0.0406, model table,
  alert explorer (523 alerts) and threshold explorer all rendered
  and legible. Server killed, **port 8503 verified free**.
- **Charts: PASS.** All 5 PNGs read and inspected: legible,
  labelled, counts/Wilson intervals annotated, synthetic stated in
  titles, normal bar to scale (01), prevalence floor shown (02),
  frozen threshold + FPR budgets marked (03; the 2.0%/1.0% budget
  labels are small and close together but readable), per-type
  counts + archetype FPR (04), calibration bin counts (05).
- **Data sizes / .gitignore: PASS.** Max data file 657,836 B
  (`test_predictions.csv.gz`) < 1 MB; `data/` total 2,638,640 B
  < 5 MB. `.gitignore` contains no `data/` pattern (grep count 0).
- **TEST-NET / synthetic labelling: PASS.** All 85,112 raw+S1 rows
  checked: 400 users, 0 IPs outside RFC 5737 TEST-NET-1/2/3,
  0 `.0`/`.255` addresses. "Synthetic" labelling present before
  metrics in README, `data/README.md`, insights, methods doc and
  the dashboard banner; deny-list constants present in
  `src/features.py` (labels/episode/auth_result/archetype/
  hard_negative) and causality is covered by the passing tests.
- **Frozen references: PASS with gap D3.** Every README link
  (LICENSE, data/README, data_source.json, methods, notebook,
  5 charts, insights, data_pipeline.py) exists on disk.
  `screenshots/dashboard.png` now exists but README does not embed
  it yet (coder disclosed; optimizer to add).
- **Orchestrator: PASS 11/11.** `python agents/orchestrator.py
  --day 45 validate` from the portfolio root → 11/11, including
  screenshot present (355,935 B) and pytest 33 passed in the day
  venv. No publisher files were required for validate to pass.

## Verified numbers (coder claims confirmed verbatim)

84,605 events, scored prevalence 2.416% (1,843/76,279), test
17,099 events / 374 anomalies. Validation PR-AUC: HistGB 0.962342,
logistic 0.822837 (see D2), IsolationForest 0.673976, rules
0.271700. Threshold 0.040582, val-B FPR 0.996% as published
(exact 81/8,137 = 0.9955%). Test HistGB TP 349 FP 174 TN 16,551
FN 25, precision 0.667304, recall 0.933155, FPR 0.010404, PR-AUC
0.944028, ROC-AUC 0.996989, Brier 0.003634, ECE 0.001092, 305.87
alerts/10k (CSV 305.86584). Per-type T1 90/90, T2 69/69, T3
61/84, T4 61/61, T5 68/70; episodes 208/231. S1 491/507, S2
precision 0.626 / recall 0.858, S3 0.707 / 0.921. README headline
numbers spot-checked against `split_summary.csv`,
`model_metrics.csv`, `type_metrics.csv`, `slice_metrics.csv`,
`episode_metrics.csv`, `sensitivity_metrics.csv`,
`prevalence_scenarios.csv`, `threshold_sweep.csv` and
`reason_code_summary.csv` — all match at published rounding.

## Hand validation (independent, from committed predictions)

From `data/processed/test_predictions.csv.gz` (`winner_alert` vs
`is_anomaly`, n=17,099, 374 anomalies): TP 349, FP 174, TN 16,551,
FN 25 — exact. Precision 349/523 = 0.667304015, recall 349/374 =
0.933155080, FPR 174/16,725 = 0.010403587, alerts/10k =
523/17,099×10,000 = 305.865840. From the 6-dp `score_winner`
column: PR-AUC (average precision) 0.944027721, ROC-AUC
0.996988881, Brier 0.003633651 — each within 5×10⁻⁷ of
`model_metrics.csv` (6-dp rounding only). Alert threshold
consistency: min alert score 0.041007 ≥ 0.040582 > max non-alert
0.040348. Per-type and episode (208/231) counts recomputed from
the same file match `type_metrics.csv` / `episode_metrics.csv`.

## Defects

- **D1 (blocking, send back to coder/optimizer):** ruff F841,
  unused `row` at `tests/test_pipeline.py:112`; `ruff check src
  tests` exits 1. One-line removal; then re-run ruff (and pytest
  if the line's removal changes anything — it should not).
  Coverage figure must stay the single 77.03% unless re-measured.
- **D2 (non-blocking, disclosure):** published logistic validation
  PR-AUC 0.822837 is computed on Platt-calibrated scores
  (`data_pipeline.py` metrics loop), while grid selection used raw
  scores: C=0.1 raw validation PR-AUC is 0.824251 (offline run
  output). The plan states calibration ranking is invariant, but
  logit clipping at 1e-12 creates ties that move logistic AP by
  ≈0.0014 (HistGB/IF unaffected at 6 dp; winner and threshold
  unaffected; README matches the CSV). Optimizer: either disclose
  "calibrated-score PR-AUC" in methods/README or report raw
  ranking PR-AUC consistently — do not change numbers silently.
  Related: AP recomputed from the 6-dp rounded prediction scores
  gives logistic validation 0.823369, so the committed predictions
  cannot reproduce 0.822837 exactly.
- **D3 (non-blocking, polish):** README does not yet embed
  `screenshots/dashboard.png` (Day 44 shape embeds it); chart 03
  budget labels at 2.0%/1.0% are cramped. No `test_smoke.py`
  screenshot-size assertion (Day 44 had one) — publisher frozen-
  tree check must cover the screenshot explicitly.

## Next role's first step

Optimizer: fix D1, re-run `ruff check src tests` clean, embed the
screenshot in README, resolve D2 disclosure, keep 77.03% as the
only coverage figure, then publisher staging (no push by tester).

## Optimizer resolution (Stage 5, 2026-12-22)

All three defects fixed; no model, threshold, data or published
result number changed. Stage only, no push.

- **D1 FIXED.** `tests/test_pipeline.py`: the unused `row` now
  supplies the exact TP/FN/FP/TN counts for the sensitivity/FPR
  recomputation (instead of hard-coded 349/374, 174/16,725).
  Evidence: `ruff check src tests` → all checks passed;
  `black --check src tests` → 14 files unchanged;
  `python -m mypy src tests` → no issues, 14 files.
- **D2 RESOLVED (disclosure, numbers unchanged).** README finding
  1, `outputs/insights_summary.md`, `docs/methods_and_caveats.md`
  (Selection + Calibration) and the notebook model-comparison cell
  now state logistic validation PR-AUC 0.822837 is the
  Platt-calibrated-score figure, grid selection used raw ranking
  scores (C=0.1 raw 0.824251), and logit clipping at 1e-12 creates
  ties moving logistic AP by ≈0.0014; winner/threshold unaffected.
  Methods also records that AP from the 6-dp committed validation
  scores is 0.823369 (optimizer spot-check reproduced 0.823369),
  so the predictions do not reproduce 0.822837 exactly.
- **D3 FIXED.** README embeds `screenshots/dashboard.png`
  (355,935 B, after the synthetic/decision-point caveats, Day 44
  shape). Chart 03 budget labels staggered (1%/2% at different
  heights, white backing, fontsize 8) in `src/make_charts.py`;
  regenerated chart 03 only (99,465 B), inspected legible, two
  consecutive renders byte-identical (SHA-256
  6450f7a6ec24b17e8eb7e79249ec3224ef5b8a21a6c9e4465513a0f376250c75),
  other four charts and the screenshot byte-unchanged.
  `tests/test_smoke.py` now asserts screenshot size > 20,000 B
  inside the existing test (count stays 33).
- **Re-verified gates.** Full `pytest tests -q --cov=src
  --cov-fail-under=75` → **33 passed** in 233.67s, coverage
  **77.03%** (unchanged single figure; make_charts 91.93%),
  including offline rebuild + seed-42 regeneration byte-identity;
  SHA-256 of all 32 `data/` files identical before/after the
  optimizer session. Notebook executed to a temp copy: 19 cells,
  0 error cells (committed notebook markdown-only edit).
  Orchestrator `python agents/orchestrator.py --day 45 validate`
  from the portfolio root → **11/11** (pytest 33 passed inside
  validate; screenshot 355,935 B; data/ 2,639 KB, no file > 1 MB).
- **Remaining defects: none.** Publisher: frozen-tree check
  (including the now-embedded screenshot), root README Day 45 row
  + CHANGELOG section, staged push binaries-first.
