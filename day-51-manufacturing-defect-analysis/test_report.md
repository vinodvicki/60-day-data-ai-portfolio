# Day 51 — Test report (Stage 4: Tester)

Verdict: **PASS** — all coder claims independently reproduced exactly;
no blocking defects. Minor non-blocking notes at the end.

Environment: coder's existing `.venv` (Python 3.12.3), nothing
provisioned/installed, no code edited. All commands run from inside
`day-51-manufacturing-defect-analysis/`.

## Static gates

| Command | Result |
|---|---|
| `.venv/bin/python -m py_compile src/*.py tests/*.py` | exit 0 |
| `.venv/bin/black --check src tests` | exit 0, 15 files unchanged |
| `.venv/bin/ruff check src tests` | exit 0, all checks passed |
| `.venv/bin/python -m mypy src tests` | exit 0, no issues in 15 files |

## Pytest + coverage

`.venv/bin/python -m pytest tests/ -q --cov=src` — **27 passed in
490.92s (wall 8m16s), coverage 86.75%** (679 stmts, 90 missed),
exit 0. Exactly the coder's claim. Per file: `app.py` 25.58%
(smoke-exercised, expected), `data_pipeline.py` 88.27%,
`features.py` 97.37%, `make_charts.py` 97.33%, `metrics.py` 100%,
`model.py` 98.77%, `__init__.py` 100%.

## Offline rebuild byte-identical

SHA-256 of all 15 processed CSVs + 5 charts recorded before testing;
unchanged after pytest (which includes `test_offline.py`).
Then `.venv/bin/python -m src.data_pipeline --offline` (exit 0,
5m38s, `rows=1941 fault_types=7`, 15 tables written) — all 15 CSV
hashes identical to before. `.venv/bin/python -m src.make_charts`
(exit 0, 5.6s) — all 5 chart PNG hashes identical. Raw hashes match
`data/data_source.json`: `Faults.NNA` 299,482 B
`08994f5b…fb55` (matches brief cross-check), `Faults27x7_var` 497 B
`887dbfa1…a953`; `synthetic: false`, DOI 10.24432/C5J88N, CC BY 4.0.

## Streamlit smoke (mandatory gate)

Fresh port **8504** (never 8501): `streamlit run src/app.py
--server.port 8504 --server.headless true`. HTTP **200** on `/`,
HTTP **200** on `/_stcore/health` (body `ok`), clean log (startup
lines only, no errors/tracebacks). Real full-page screenshot
captured with Playwright (cached chromium headless shell 1248 via
explicit executable path) overwriting `screenshots/dashboard.png`:
**84,443 B, 1400×1100** (coder's was 84,441 B). Visually read:
title, faults-only/no-timestamp caveat, KPIs Recorded faults 1,941 /
Fault types 7 / Largest named Bumps 20.7% / Test macro-F1 0.787 /
Majority baseline 0.074, catch-all banner, 5 tabs, Pareto bars with
share labels, cumulative line, class table (Other_Faults 673,
34.6728%). Server killed (PID 10513), port 8504 verified free
(`ss` no listener, health unreachable), no streamlit process left.

## Hand-validated metrics (independent calc from committed CSVs)

- Pareto top-3: (673+402+391)/1941 = **75.528078%** = CSV
  `cumulative_share_pct` 75.528078 (README 75.53%). Top-2 55.383823%,
  Bumps+K_Scatch 40.855229% (README 40.86%), Other 673/1941 =
  34.672849% (34.67%). Class counts sum to 1,941.
- Bumps F1 from `confusion_matrix.csv`: TP 50, FP 21, FN 31 →
  P 0.704225, R 0.617284, **F1 0.657895** = `per_class_metrics.csv`
  exactly. Mean of 7 per-class F1 = 0.786521 = test macro-F1
  0.786520 (CSV, 6 dp). Diagonal 305/389 = accuracy 0.784062.
- Anomaly: IF flags 12/389, Mahalanobis 12/389, overlap 6,
  Jaccard 6/18 = 0.333333; flagged error 5/12 = 41.7%, unflagged
  79/377 = 21.0% — all as README.
- Validation abstention from `validation_predictions.csv`:
  100% acc 0.791237, 95% (369 kept, 19 routed) 0.813008,
  90% (349, 39) 0.833811, 80% (310, 78) 0.864516 → README/insights
  0.791 → 0.865, 78 routed. Correct.

## README / published numbers vs CSVs

Every README number checked against processed CSVs and matches at
stated rounding: Pareto counts/shares/top-2/top-3/40.86%; steel mix
A300 n=777 (Bumps 35.91%, Z_Scratch 22.14%, K_Scatch 0.13% = 1),
A400 n=1,164 (K_Scatch 33.51%, Bumps 10.57%, Z_Scratch 1.55%),
Cramér's V 0.586204; thickness epsilon² 0.333877, conveyor 0.202669;
confounding medians 70 vs 40, ≤50 band 0.643501% vs 70.446735%;
median thickness K_Scatch 40 / Stains 50 / Dirtiness 100, conveyor
Pastry 1,648 / Bumps 1,624 vs 1,356–1,372 rest; split 1,164/388/389;
CV HGB 0.807704 ± 0.034721 (RF 0.789761, LR 0.664170); test macro-F1
0.786520, CI [0.727921, 0.830768] → [0.728, 0.831], balanced acc
0.779619, macro PR-AUC 0.862150, log loss 1.022379, RF test 0.796526 /
log loss 0.695274; dummies 0.073610 / 0.126235; per-class F1+support
all match; confusions Bumps→Other 24/81, Other→Bumps 16/135;
ablations raw-14 CV 0.789918 / val 0.821070 / test 0.808135,
no-position test 0.770746 (delta −0.015775 → −0.016); anomaly as
above; 27 tests / 86.75% coverage. Insights/methods spot-checked
(CV, test, per-class P/R/F1, abstention curve) — match.
Caveats (faults-only, no timestamps, catch-all, inspection
signature, no causal claims, not production QC) prominent in README,
insights, methods, dashboard; attribution + DOI + CC BY 4.0 present.

## Leakage guard

`src/features.py`: `FEATURE_SETS` all_27 / raw_14 / no_position_23
built only from `FEATURES`; `assert_no_leakage` raises if any of the
7 indicators or the label enters a matrix. Indicator names appear in
`features.py` only as the `INDICATORS` constant, nowhere in
`model.py`. Covered by passing `test_features.py`. Selection by CV
macro-F1 on train only, argmax/no threshold, baselines reported —
per `model_meta.csv` and `model_metrics.csv`.

## Charts (all 5 visually read)

1. Pareto — legible, bars from zero, counts+shares labelled, hatched
   Other_Faults, cumulative to 100.0%, no-denominator subtitle.
2. Process context — legible; steel-mix stacks, thickness/conveyor
   median+IQR labelled. Minor: segment counts not labelled inside
   stacks (only A300 n=777 / A400 n=1,164 in title; plan §6 said
   "with counts") — counts are in `process_associations.csv`.
3. Effect sizes — legible, grouped colours, BH stars, values match
   CSV (steel 0.586 both one-hots, Sum_of_Luminosity 0.425, …).
4. Confusion matrix — legible, counts + row %, support in axis
   labels, small-support warning; cells match CSV.
5. Per-class P/R/F1 + anomaly flag rate — legible, support shown,
   "no ground truth; flagged ≠ faulty" subtitle; values match CSVs.

## File tree / orchestrator validate

Exactly **15 processed CSVs** (plan §6 names) and **5 charts**;
tree matches plan §3 (src 6 modules + requirements, tests conftest +
7 files, notebook 18 cells 0 errors, docs, insights, LICENSE,
pyproject, .pre-commit). `requirements.txt` ≡ `src/requirements.txt`,
12 pinned `==` lines (Day 50 pins). `.gitignore` excludes only
`data/raw/*_synthetic.json` from data — data/ not excluded.
`data/` = 435,303 B total, no file >1 MB. No secret-shaped strings.

Orchestrator validate (`python agents/orchestrator.py --day 51
validate`) not run end-to-end: it re-runs the full pytest suite
(another ~8¼ min) which was just run above with exit 0. Its logic
checks were run manually instead and all pass: README 6,961 B
filled, data/README 3,102 B, 5 charts (≥2), insights 8,060 B filled,
7 test files, requirements pinned, .gitignore rule, no secrets,
data-size rule. Optimizer/publisher may run the full validate.

## Minor notes (non-blocking)

- P-values <5e-7 print as `0.000000` in CSVs (6 dp); docs correctly
  report p < 0.000001.
- Chart 02 stacked segments lack per-segment count labels (above).
- Dashboard Pareto cumulative-% axis is auto-scaled (≈0–102) rather
  than fixed 0–100; line values are correct.
- Dummy log losses ≈23.5/28.0 are epsilon-clipping artefacts,
  explained in methods (coder note confirmed).
