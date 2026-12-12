# Day 35 — Test Report (Tester stage, independent re-verification)

Date: 2026-12-12. Tester did not trust coder numbers: pytest re-run with
coverage, pipeline offline rebuild compared byte-for-byte (inside pytest),
Streamlit smoke + real screenshot, one metric hand-validated from committed
CSVs, charts viewed.

| Gate | Command / method | Result |
|---|---|---|
| pytest + coverage | `.venv/bin/python -m pytest tests/ -q --cov=src --cov-report=term-missing --cov-fail-under=30` | **27/27 passed, coverage 72.87%** (352s; app.py 0% by design — smoke-tested; sql_queries 100%, features 98%, model 94%) |
| Offline byte-identical | `tests/test_offline.py` rebuilds all 10 processed CSVs from committed slim into tmp and hash-compares | PASS (inside pytest run) |
| Lint/format/types | `black --check src tests`, `ruff check src tests`, `mypy src tests` (inside day folder) | all clean (14 files; mypy strict) |
| Notebook | `jupyter nbconvert --to notebook --execute notebooks/analysis.ipynb` | 18 cells, **0 errors** |
| Streamlit smoke | fresh port **8502** (verified free first), `streamlit run src/app.py --server.headless true` | GET `/` **200**, GET `/_stcore/health` **200 "ok"**; real full-page screenshot via Playwright + cached Chromium headless-shell after waiting for rendered content (first headless-shell capture was a loading skeleton — rejected and recaptured); server killed, port verified free, curl fails |
| Screenshot | `screenshots/dashboard.png` viewed | 264,596 B; headline tiles (ROC-AUC 0.846, PR-AUC 0.805, Brier 0.155), non-use warning banner, model/tiers/segment/calibration/importance tables, what-if scorer all render |
| Charts | 5 PNGs viewed (04, 05 inspected closely) | legible, to scale, n printed; defect found: lead-time bands alphabetical in chart 04 — sent back, fixed to chronological order, regenerated |
| Hand validation | recomputed from committed CSVs only | tier n sums to 40,687, implied positives 15,745, prevalence 0.386978 ✓; HGB frozen-threshold precision 13,910/24,450=0.568916 ✓ recall 13,910/15,745=0.883455 ✓; baseline Brier from train prevalence 28,479/78,703=0.361854 → 0.237857 ✓; Non Refund rate 14,494/14,587=0.993624 ✓ |
| Orchestrator | `python agents/orchestrator.py --day 35 validate` (portfolio root, raw hotels.csv deleted first) | **11/11 PASS** (data/ = 1,182 KB, pytest 27 inside validate, screenshot 264,596 B) |
| Frozen references | every Markdown link / backticked path in README, data/README, docs, insights resolved | 0 missing |

## Defects found by tester (all fixed by optimizer, re-verified)
1. Train prevalence printed as 36.1% in README/insights; actual
   28,479/78,703 = 36.2% — corrected everywhere.
2. `Series.dt.dayofweek` Pandas4Warning — switched to `dt.day_of_week`;
   black/ruff/mypy re-run clean, validate pytest re-run green.
3. First screenshot was a loading skeleton (virtual-time capture) —
   recaptured with Playwright waiting for rendered selectors.

## Verified headline numbers
Train 78,703 (36.2%) / test 40,687 (38.7%). HGB ROC-AUC 0.846431, PR-AUC
0.805480, Brier 0.154549; LR 0.832232 / 0.795701 / 0.156255; baseline PR-AUC
0.386979, Brier 0.237857; booking-time HGB 0.792558, LR 0.763386. Frozen
thresholds: HGB 0.18, LR 0.27 (Jul–Dec 2016 validation). Coverage final
figure: **72.87%** (single figure used in README, root README, CHANGELOG).
