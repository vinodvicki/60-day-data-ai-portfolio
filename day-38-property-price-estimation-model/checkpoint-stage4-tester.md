# Day 38 — Checkpoint Stage 4: Tester

**Date:** 2026-12-15. **Role:** tester only — verify, do not edit
code/docs. Full detail in `test_report.md`. No GitHub push/write.

## 1. What was produced

- `test_report.md` — verdict, gates table, every gate with exact
  numbers, defects D1–D3.
- `checkpoint-stage4-tester.md` — this file.
- Screenshot **not replaced**: fresh capture on port 8521 to `/tmp`
  was byte-identical to the committed `screenshots/dashboard.png`
  (**170,745 B, md5 `518efb070f77d79638002f1fe4382519`**), proving the
  existing file is a genuine current capture. Nothing else written;
  gate caches cleaned, `.venv` kept.

## 2. Verified numbers (coder's `.venv`, Python 3.12.3, nothing installed)

- Tree: 51 files excl. venv/caches = coder claim (56 − 5 later-role);
  every file < 1 MB, `data/` = 1,380,224 B; slim extract 915,024 B
  sha256 `ace6d264…5959b`, 80 cols, PID/Order absent; source download
  absent; `.gitignore` exact-path only, `data/` not excluded.
- `py_compile` exit 0; `black --check` clean (17 files);
  `ruff check` clean; `mypy src tests` from day folder clean
  (17 source files).
- `pytest --cov=src --cov-fail-under=30`: **32 passed in 237.06s,
  coverage 91.31%** (app.py 99%, diagnostics/sql 100%,
  data_pipeline.py 66% live-download path is the uncovered share).
- Offline rebuild `--offline` exit 0 (2m43s): all 10 processed CSVs
  **byte-identical**, `data_source.json` untouched (hash diff empty).
- Notebook nbconvert re-execute exit 0, 25 cells, 0 error cells,
  67,884 B; chart links relative, targets exist.
- Orchestrator validate from portfolio root: **11/11**, exit 0
  (pytest inside: 32 passed in 196.53s), no exemption.
- Headlines spot-checked exact vs CSVs: Ridge (log) MAE $13,044.34,
  RMSE $19,455.32, MAPE 7.996891%, median APE 5.363232%, bias
  −$613.14, R² 0.938641; baselines $55,737.44 / $38,429.73, RF
  $15,663.23, HGB-log $13,686.53; band MAEs 12858.18/9148.85/
  11184.95/16097.84/28034.15 at n 237/1016/798/638/236 = 2,925;
  sensitivities temporal $14,491.79, GroupKFold $14,735.93,
  Normal-only $11,187.17, outliers $14,925.18; permutation top-3
  +$7,088.23/+$5,227.50/+$4,829.13. No mismatch anywhere.
- Hand validation (different from coder's <$100k MAE, from
  `oof_predictions.csv`): ≥$300k bias **−$11,156.251356** vs CSV
  −$11,156.25 (diff −$0.001356), ≥$300k MAE $28,034.145339 vs
  $28,034.15 (diff −$0.004661), overall MAPE **7.996892%** vs
  7.996891% (diff +0.000001 pp) — pure cent-rounding.
- Leakage: deny-list (Order/PID/SalePrice/Sale Type/Sale Condition/
  Mo Sold/Yr Sold/Misc Val) intersection with 76 model features is
  empty (verified by import); 34 numeric + 42 nominal partition
  disjoint/complete. Licence wording present, no CC claim (grep finds
  only "none is claimed"); caveat banner in all five app tabs +
  README/insights/notebook/docs; no placeholders.
- Smoke: fresh port **8521**, HTTP 200 on `/` and `/_stcore/health`
  (`ok`), KPIs Ridge (log)/$13,044/5.4%/93.5%/2,925 + scatter visible
  in fresh capture byte-identical to committed screenshot, server
  killed, **port 8521 verified free**. Log traceback is only the
  known sandbox inotify watch-limit OSError (watcher), no app error.
- All 5 charts viewed: legible, units/source/caveat captions, band n,
  no mathtext mangling; chart 04 clip is D1 below.

## 3. Known gaps / defects (see test_report.md §11)

- **D1 minor (chart):** chart 04 y-axis clipped at +110% with 4
  residuals above it (max +393.51%) and no caption noting the clip.
  Annotate/regenerate; no data impact.
- **D2 minor (dashboard):** Overview model-comparison table truncated
  at the screenshot's right edge (`r2` cut, `rmsle` off-screen;
  scrollable live), and sample median is a caption, not a KPI tile
  per plan §6.2. If app changes, recapture screenshot fresh.
- **D3 cosmetic:** chart 01 x-axis to ~$750k vs primary max $625,000,
  slight band-label overlap; chart 03 bias labels overlap bars.
- Verdict: **CONDITIONAL PASS** — no critical/major defects; D1 is
  the only fix requested before publish, D2/D3 discretionary.

## 4. Next role's first step (optimizer)

Fix D1 (annotate the 4 clipped residuals on chart 04 via
`src/make_charts.py`, regenerate + re-view), decide D2/D3, keep the
single coverage figure **91.31%** (32 passed) and screenshot
(170,745 B, md5 above) unless the app changes — then recapture on a
fresh port and update size/md5 — re-run pytest+coverage and mypy
after any change (budget ~4 min), then root README/CHANGELOG per
plan §9 (sector Housing, Phase 3, planned range 39–60) for the
publisher. Do not re-run the live fetch; data is verified.

## Optimizer addendum (2026-12-15, Stage 5)

D1–D3 all fixed (see `checkpoint-stage5-optimizer.md`). Final figures
supersede the stage figures above: coverage **91.34%** (32 passed;
README updated), screenshot **168,256 B, md5
`c4af1b119e94f359561ede2333607a2e`** (fresh port 8527 recapture after
the D2 app fix), validate 11/11 re-run. Historical numbers above are
unchanged.
