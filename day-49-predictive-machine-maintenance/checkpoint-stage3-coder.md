# Checkpoint — Stage 3 Coder (Day 49, 2026-12-26)

## What was produced
Complete working project per plan §5 (51 files now + this checkpoint =
52; remaining 4 of the final 56 are stage-4/5 checkpoints, test_report,
publisher_handoff). `.venv` hardlink-copied from Day 48, versions verified
(Python 3.12.3, pandas 3.1.1, numpy 2.5.5, scikit-learn 1.9.1, streamlit
1.67.0, matplotlib 3.11.2, plotly 7.1.0, pytest 9.2.0; ruff 0.17.4, black
26.10.1, mypy 2.4.1). `src/` = features, metrics, model, data_pipeline,
make_charts, app (+ `__init__`, pinned `requirements.txt`); 13 processed
CSVs; exactly 5 charts (visually checked, label overlaps fixed); notebook
executed 0 errors (root from notebook location, 15 cells); tests =
conftest + 7 files; README + data/README + insights + methods generated
from the committed CSVs; `screenshots/dashboard.png` real capture
(333,403 bytes); `.gitignore`/`.pre-commit-config.yaml`/LICENSE copied
from Day 48 (no `data/` pattern); pyproject mirrors Day 48.

## Verified numbers
- Live fetch (single UCI zip, stdlib urllib): zip 522,170 bytes;
  `ai4i2020.csv` **522,048 bytes, SHA-256
  dc6630cd9b1f0f853922fad78a1b6436570d3f1ec863f1dd5c4340ac56bc8a8e**,
  committed byte-for-byte; fetched 2026-12-26T14:10:39Z. All §2 hard
  assertions pass: 10,000x14, exact header, no missing, UDI 1–10,000,
  Product ID letter = Type, Type L 6,000/M 2,997/H 1,003, failures
  **339 (3.39%)**, modes TWF 46/HDF 115/PWF 95/OSF 98/RNF 19, binary
  labels, **computed HDF/PWF/OSF flags exactly equal published columns**.
  Discrepancies exact: 9 failures with no mode; 18 mode-flagged
  non-failures (all RNF); 24 rows with ≥2 modes; mode sum 373.
  `data/` total 1.5 MB, every file <1 MB.
- Split stratified 60/20/20 seed 42: train 6,000/203 failures,
  validation 2,000/68, test 2,000/68. CV (train-only) PR-AUC means:
  logreg_raw 0.442589, logreg_engineered 0.475649,
  random_forest_engineered 0.890029.
- **Primary = random_forest_engineered** (validation PR-AUC 0.846575 vs
  logreg_engineered 0.424213, logreg_raw 0.407168; no tie-break).
  **Test PR-AUC 0.887013** (random baseline 0.034; bootstrap 95% CI
  [0.806376, 0.954237]); ROC-AUC 0.982995 (secondary). Threshold
  0.242146 (validation 10:1 cost; 5:1 same, 20:1 = 0.017250):
  **TP 55, FP 3, FN 13, precision 0.948276, recall 0.808824, F1
  0.873016** (68 test failures).
- **Rules beat ML at the operating point (reported plainly):**
  rules_strict test TP 60, FP 0, FN 8, precision 1.000000, recall
  0.882353; rules_plus_twf TP 67, FP 158, FN 1, precision 0.297778,
  recall 0.985294; never-alert TP 0 (96.61% accuracy full data).
  Logreg test PR-AUC raw 0.408677 vs engineered 0.413303.
- Alert budget (primary, test): 1% TP 19/20 P 0.950000 R 0.279412;
  2% TP 38/40 P 0.950000 R 0.558824; **5% TP 61/100 P 0.610000
  R 0.897059 lift 17.941176**; 10% TP 65/200 P 0.325000 R 0.955882.
- Per-mode recall (primary, test): TWF 0/7, HDF 25/26, PWF 13/15,
  OSF 18/20, RNF 0/0 (5 RNF test rows all non-failure).
- Calibration: test Brier calibrated **0.008686** vs uncalibrated
  **0.008204** — Platt-on-validation did not improve held-out Brier,
  stated in README/insights/methods/dashboard.
- Permutation importance top: rotational speed 0.301302, temp_diff_K
  0.188804, overstrain_ratio 0.144394, power_W 0.089099 (rule recovery).
- Priority list: top 50 test records, all above threshold, 48/50
  post-hoc failures; rank 1 UDI 7012 (L54191), risk 0.938204.
- Hand-validation (from committed `test_predictions.csv`):
  precision@5% = 61/100 = 0.610000, recall@5% = 61/68 = 0.897059 —
  exact vs `alert_budget.csv`; PR-AUC recomputed 0.887013, diff
  3.01e-07 (<1e-4); priority rank-1 power_W hand 3363.870806 =
  CSV, overstrain_ratio hand 0.018855 = CSV.

## Commands / gates (all from inside the day folder)
- `src/data_pipeline.py` live: 47.5 s, assertions pass; `--offline`:
  42.7 s, byte-identical processed (also proven by `test_offline.py`,
  which monkeypatches fetch to raise and checks raw/data_source hashes).
- `black --check src tests` clean; `ruff check src tests` clean;
  `python -m mypy src tests` clean (15 files).
- `pytest --cov=src --cov-fail-under=70`: **42 passed, coverage
  83.10%** (single figure quoted in README/methods; app.py 17.12% —
  smoke-gated, expected).
- Notebook: nbconvert execute, 0 errors, execution counts 1–7.
- Streamlit smoke: fresh port **8502**, root HTTP 200, `/_stcore/health`
  HTTP 200 "ok", clean log; screenshot via headless Chrome/CDP after
  25 s render wait (banner + KPIs visible, KPI truncation fixed and
  re-captured); server killed, **port 8502 verified free**.

## Deviations / gaps
- Score-bearing processed CSVs (predictions, priority, threshold sweep)
  use **10 dp**, not plan's blanket 6 dp: at 6 dp calibrated scores tied
  and hand-recomputed PR-AUC differed by 1.26e-4, failing the plan's own
  <1e-4 hand-validation gate; at 10 dp diff is 3.01e-07. Documented in
  data/README + methods. Other processed floats remain 6 dp.
- `data_source.json` top-level `synthetic: false` (no local fallback)
  with `dataset.synthetic: true` + explanatory note, so the synthetic
  nature cannot be misread.
- No other gaps. Orchestrator validate / test_report / root README are
  later-stage items (tester/optimizer/publisher), not coder scope.

## Next role's first step
Tester: in this venv, re-run pytest+coverage, pipeline `--offline`
byte-identity, Streamlit smoke on a fresh port 8502+ with screenshot
re-verification, and the §7 hand-validation (precision@5%/recall@5%
exact, PR-AUC <1e-4, one priority-row engineered check) — expected
values above.
