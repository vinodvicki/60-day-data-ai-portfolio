# Checkpoint — Stage 3 Coder (Day 53, 2026-12-30)

Build only: no GitHub push, no staging, no root README/CHANGELOG
edits, no `test_report.md` (tester). Plan.md followed as source of
truth; deviations/gaps listed at the end.

## Produced files

- Code: `src/__init__.py`, `src/features.py`, `src/metrics.py`,
  `src/model.py`, `src/data_pipeline.py`, `src/make_charts.py`,
  `src/app.py`, `src/requirements.txt` (identical to root
  `requirements.txt`: Day 52 pins verbatim minus `openpyxl`).
- Tests: `tests/conftest.py`, `test_features.py`, `test_metrics.py`,
  `test_model.py`, `test_pipeline.py`, `test_offline.py`,
  `test_make_charts.py`, `test_smoke.py` (30 tests).
- Config: `pyproject.toml` (Day 52 substance), `requirements.txt`,
  `LICENSE` (MIT code; data CC BY 4.0 credited in docs),
  `.gitignore` (Day 52 list minus `data/raw/*.xlsx`; `data/` and raw
  CSV NOT excluded, `data/raw/*.zip` excluded),
  `.pre-commit-config.yaml`, `.venv/` with pinned deps installed
  (Python 3.12.3; plus black 26.10.1 / ruff 0.17.4 / mypy 2.4.1 dev
  tools and playwright 1.55.0 used only to capture the screenshot —
  not in requirements).
- Data: `data/README.md`, `data/data_source.json` (incl.
  `model_meta` block), `data/raw/customer_churn.csv` (131,728 B,
  byte-identical zip member), `data/processed/*.csv` exactly 16
  tables. Total `data/` 207,496 B; largest file raw CSV 131,728 B;
  processed total ≈66 KB. Zip not present on disk / gitignored.
- Outputs/docs: `outputs/charts/01..05_*.png` (5, visually
  inspected), `outputs/insights_summary.md`,
  `docs/methods_and_caveats.md`, `notebooks/analysis.ipynb`
  (executed, 14 cells, 0 error cells), `README.md` draft with chart
  embeds and caveats front centre, `screenshots/dashboard.png`
  (real capture, 144,864 B).

## Verified numbers

- Fetch: UCI 563 zip downloaded 2026-12-30, 41,943 B, SHA-256
  `696c3a1812267980751f30d19193a1b430ac4ad76172bb089e664c96813ead66`;
  member `Customer Churn.csv` 131,728 B, SHA-256
  `90d5fb6bd1630cd4de4b4d28fcf8b4cb92a8f6ab7484605b0799d47386f7dbe1`.
  Both match plan §2.1 exactly. Schema asserted: 3,150 rows, 14
  cols, double-space headers normalised, 0 missing, no ID column,
  495 positives (15.71%), Age↔Age Group determinism, duplicates
  314 rows / 162 groups / 14 conflicting under both 12- and
  13-column definitions.
- Split: StratifiedGroupKFold(5, shuffle, seed 42) on the 12-column
  duplicate-group key, fold 0 = test. Train 2,517 (395 positives,
  15.69%), **test 633 (100 positives, 15.80%)**. Group disjointness
  asserted for train/test and every CV fold.
- Tuning (train OOF PR-AUC only, all 12 configs in
  `validation_tuning.csv`): locked logistic C = 10 (OOF PR-AUC
  0.756417); locked HGB learning_rate 0.1, max_leaf_nodes 31,
  min_samples_leaf 50 (OOF PR-AUC 0.945180). OOF gap 0.188763 ≥
  0.005 → **headline = HGB**.
- PR-AUC (baseline = prevalence): OOF dummy 0.156933, rule
  0.598225, logistic calibrated 0.756417, HGB calibrated 0.945180;
  test dummy 0.157978, rule 0.692733, logistic calibrated 0.787634,
  **HGB calibrated 0.971431** (ROC-AUC 0.994250, Brier 0.020984,
  ECE 0.013651; uncalibrated Brier 0.022130, ECE 0.016876).
- Bootstrap test PR-AUC differences (1,000, seed 42): vs dummy
  +0.813453 [0.784229, 0.843089], vs rule +0.278698
  [0.186424, 0.374153], vs logistic +0.183797 [0.122742, 0.254406];
  Brier calibrated−uncalibrated −0.001146 [−0.003449, 0.000925]
  (includes zero).
- Alert budgets (test, headline): top 5% k = 32 precision 1.000000
  recall 0.320000; top 10% k = 64 precision 0.984375 recall
  0.630000 lift 6.231094; top 20% k = 127 precision 0.771654
  recall 0.980000. Threshold 0.25 (test, headline calibrated): 113
  alerts, TP 97, FP 16, precision 0.858407, recall 0.970000.
- Ablations (OOF ΔPR-AUC vs primary): without Status HGB −0.014817
  (0.930363), logistic −0.003509; with Customer Value HGB +0.002382,
  logistic −0.001651. No collapse without Status; Customer Value
  adds ~nothing.
- Permutation importance (HGB, OOF): usage block 0.513865,
  frequency_of_use 0.198680, subscription_length 0.147680,
  call_failure 0.117279, complains 0.115804, status 0.087646,
  tariff_plan −0.000038 (full table in CSV).
- Cost grid: 18 cells × OOF/test in `cost_sensitivity.csv`; central
  cell (10, 20%, 200 → p\* = 0.25) test EV 2,750 illustrative units
  under assumed save rate, 113 alerts. Retention waterfall sums to
  3,150: 241 / 624 / **0 (non-active contractual, no complaint —
  empty segment, blank rates)** / 923 / 1,362.

## Gates (run inside day folder, .venv)

- `black --check src tests` clean; `ruff check src tests` clean;
  `python -m mypy src tests` clean (15 files).
- `pytest --cov=src --cov-fail-under=30`: **30 passed, coverage
  83.85%** (single figure; app.py 32.31% — exercised by smoke, not
  pytest, stated openly).
- Notebook executed end-to-end, 14 cells, 0 errors; reads committed
  tables, no refit.
- Charts: all 5 visually inspected, legible, bars from zero,
  caveat subtitles; calibration mid-bins are tiny-n noisy by data,
  bin n labelled.
- Streamlit smoke: fresh port **8502** (never 8501), HTTP 200 on
  `/` and `/_stcore/health` ("ok"), clean server log, real
  full-page screenshot `screenshots/dashboard.png` (144,864 B,
  visually verified: KPI row, bounded scorer, disclaimer, score
  4.6% at median defaults), server killed, **port 8502 verified
  free** afterwards.
- Offline rebuild: `python src/data_pipeline.py --offline`
  byte-identical processed CSVs (md5-verified all 16; also
  hash-tested in `test_offline.py`, and live-fetch rebuild produced
  identical md5s). No `*_version`/runtime/timestamp rows in tables.
- Hand-validated metric (exact, from `scored_test_customers.csv`
  only, no src imports): headline test PR-AUC by `rank_headline`
  order = **0.971431** and precision@10% (k = 64, TP 63) =
  **0.984375**, both matching `model_metrics.csv` /
  `alert_budget_metrics.csv` at 6 dp.
- Runtimes: offline pipeline 115 s, pytest+coverage 153 s
  (total ≈4.5 min, budget <8 min). Data <1 MB/file, <5 MB/day;
  `.gitignore` does not exclude `data/`; no `.venv`/caches are part
  of the deliverable tree.

## Known gaps / deviations / notes for tester

- **Empty retention segment:** segment 3 (non-active contractual,
  no complaint) has n = 0 in this file (only 1 non-active
  contractual customer exists and they complained). Recorded with
  blank churn_rate/median_customer_value, documented in README,
  insights, methods and the CSV definition — not a fabricated 0%.
- **Too-good headline score** (test PR-AUC 0.971) is flagged in
  README/insights/methods/app as a property of this file's
  aggregates; ablations show it is not Status/Customer-Value
  leakage alone. Tester: sanity-check no identical-vector leakage
  (grouped split test covers it).
- Dummy PR-AUC is reported as split prevalence by construction
  (constant score); all other models use rank-order average
  precision (score desc, row_index asc). Scores in
  `scored_test_customers.csv` are 6-dp rounded, so rows tied after
  rounding may not be in row_index order — `rank_headline` is
  authoritative for hand validation (documented in methods).
- Calibrated OOF metrics apply Platt parameters fitted on those
  same OOF predictions; the calibration-gain read is the test row
  (documented in methods).
- Playwright was installed into `.venv` only for the screenshot;
  it is not in `requirements.txt` and no code imports it.
- Root README/CHANGELOG updates and UCI licence live re-check are
  publisher/optimizer scope per plan §7, not done here.

## Tester first step

Re-run the mandatory gates in the existing `.venv` (do not
reinstall): Streamlit smoke on a fresh port ≥8502 (HTTP 200 `/` +
`/_stcore/health`, real screenshot, kill server, port free), then
`pytest --cov=src` (record the single coverage figure), the
offline-rebuild hash check, chart legibility, and the plan §7
hand validation (headline test PR-AUC 0.971431, precision@10%
0.984375 from `scored_test_customers.csv` only) — then write
`test_report.md`.
