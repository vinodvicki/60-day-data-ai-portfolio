# Test Report — Day 49 Predictive Machine Maintenance (Stage 4 Tester, 2026-12-26)

## Verdict: PASS

No defects requiring send-back. Minor cosmetic notes only (below). No code/docs
edited by the tester; only this report, `checkpoint-stage4-tester.md`, and the
re-captured `screenshots/dashboard.png` were written. All checks run in the
coder's `.venv` (Python 3.12.3) from inside the day folder; nothing installed.

## Gates (independent re-run)

| Check | Result |
|---|---|
| `py_compile src/*.py tests/*.py` | PASS |
| `black --check src tests` | PASS — 15 files unchanged |
| `ruff check src tests` | PASS — all checks passed |
| `python -m mypy src tests` (from day folder) | PASS — no issues, 15 files |
| `pytest --cov=src --cov-fail-under=70` | **PASS — 42 passed, coverage 83.10%** (99.35 s; `src/app.py` 17.12%, smoke-gated as planned; all other modules ≥78.18%) |
| Pipeline `--offline` byte-identity | PASS — SHA-256 of all 13 processed CSVs + `data/data_source.json` (`eb0577d7…`) + raw CSV (`dc6630cd…`) identical before/after (43.8 s); `data_source.json` and raw untouched |
| Notebook executes | PASS — nbconvert execute to `/tmp`, 15 cells, code execution counts 1–7, **0 errors** |
| Streamlit smoke | PASS — fresh port **8503** (verified free before, not 8501): HTTP 200 on `/` (7,863 B), HTTP 200 `ok` on `/_stcore/health`, log clean (no error/exception/traceback). Real headless-Chrome/CDP screenshot after 25 s render wait re-captured over the coder's: `screenshots/dashboard.png`, **332,891 bytes, 1400×2200** (final file: optimizer re-capture on port 8504 after the KPI label fix below; tester capture was on port 8503), visually checked — caveat banner before any number, KPI cards (10,000/339, PR-AUC 0.887, 68 of 2,000, P 0.948·R 0.809 vs rules P 1.000·R 0.882), alert-budget chart/table and model-comparison table render. Server killed, **port 8503 verified free** (no listener, health curl fails). |

## Hand-validation (from committed CSVs, independent)

- Precision@5% (top 100 of 2,000 test by `primary_risk_score_calibrated`,
  UDI tie-break): **TP 61 → 61/100 = 0.610000** — exact vs `alert_budget.csv`.
- Recall@5%: **61/68 = 0.897059** (68 test positives) — exact.
- Primary test PR-AUC recomputed from committed scores: **0.8870126986** vs
  `model_metrics.csv` 0.887013 — **diff 3.01e-07 < 1e-4**.
- `rules_strict` on test from rule flags: **TP 60, FP 0, FN 8, TN 1,932** —
  exact vs `model_metrics.csv`.
- Prevalence from raw CSV: **339/10,000 = 3.39%**; never-alert accuracy
  **9,661/10,000 = 96.61%** — exact.
- Priority rank 1 (UDI 7012, L54191): `power_W` hand
  12.2 × 2633 × 2π/60 = **3363.870806** = CSV; `overstrain_ratio` hand
  17 × 12.2 / 11,000 = **0.018855** = CSV.

## Other checks

- **Charts (5, viewed):** all legible, synthetic/not-forecasting subtitle,
  denominators/counts on-chart, share axes from 0, rule points and prevalence
  baselines shown. Minor cosmetic overlaps only: chart 01 "documented 51/5"
  labels touch bar counts; chart 02 prevalence-baseline label partly behind
  legend; chart 03 `49/200`/`46/200` labels overlap at 10%; chart 05 small-n
  labels crowded. None obscures a headline number — optimizer may polish,
  not a send-back.
- **README/insights vs CSVs spot-check:** primary PR-AUC 0.887, TP/FP/FN
  55/3/13, rules 60/0/8, alert budget 19/20, 38/40, 61/100, 65/200,
  per-mode TWF 0/7 HDF 25/26 PWF 13/15 OSF 18/20 RNF 0/0, Brier
  0.008686 vs 0.008204, coverage 83.10%, 339/3.39%/96.61% — all match.
  Caveat precedes metrics in both; accuracy only beside never-alert.
- **Leakage guard:** `src/features.py` allowlist is `Type` + 5 process
  variables (+3 engineered); `FORBIDDEN_FEATURE_COLUMNS = [UDI, Product ID,
  Machine failure, TWF, HDF, PWF, OSF, RNF]` with assertion helper; no mode/
  UDI/Product ID feature use in `src/model.py` (IDs only in output tables,
  modes only post-hoc). Guard covered by passing tests.
- **Data sizes:** largest file raw CSV 522,048 B (<1 MB); `data/` total
  1,437,541 B (<5 MB); every processed file <1 MB.
- **`.gitignore`:** matches Day 48 verbatim, no `data/` pattern.
- **Frozen references:** README-referenced screenshot, all 5 charts,
  `priority_list.csv`, raw CSV, `docs/methods_and_caveats.md`,
  `outputs/insights_summary.md` all exist on disk.
- **Deviation (10 dp):** documented in `data/README.md` and
  `docs/methods_and_caveats.md` (score-bearing CSVs at 10 dp so hand PR-AUC
  diff <1e-4; verified 3.01e-07 above). Accepted — it serves plan §7's own
  gate; other processed floats remain 6 dp.

## Minor notes (non-blocking)

1. Dashboard KPI "Primary model" value truncates to "Random for…" at
   1400 px width (full name in sidebar selector and text). Cosmetic.
2. Chart label overlaps listed above. Cosmetic.

## Next role's first step

Optimizer: verify pinned requirements/coverage figure (83.10%) and frozen
tree, optionally polish the cosmetic label/KPI truncation, re-run pytest +
mypy after any change. Do not re-fetch data.
