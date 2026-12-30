# Checkpoint — Stage 4 Tester (Day 53, 2026-12-30)

Verify only: no code/docs edited, nothing provisioned (coder's
`.venv`, Python 3.12.3), no staging/push/browser. Detail in
`test_report.md`.

## Produced files

- `test_report.md` (this stage's report).
- `screenshots/dashboard.png` overwritten with my real smoke capture:
  **110,152 B, 1400×1600 PNG** (port 8503; replaces coder's
  144,864 B). No other files changed; offline rerun left zero drift
  (16/16 processed CSVs md5-identical before/after).

## Verified numbers

- py_compile OK; black --check clean (15 files); ruff clean;
  `python -m mypy src tests` clean (15 files, inside day folder).
- `pytest --cov=src --cov-fail-under=30`: **30 passed in 166.57 s,
  coverage 83.85%** (single figure; app.py 32.31% via smoke).
  Orchestrator validate **11/11** (internal pytest 30 passed).
- Offline pipeline (`PYTHONHASHSEED=12345`, 105.0 s): all 16
  processed CSVs byte-identical, `data_source.json` unchanged.
  Pipeline + pytest wall ≈4.6 min (<8 min budget).
- Hand validation (no src imports, `scored_test_customers.csv` by
  `rank_headline`): AP sum 97.1430814171 / 100 = **0.971431**;
  precision@10% k = 64, TP 63 → **0.984375**. Both exact vs CSVs.
- Split/leakage: test 633/100, train 2,517/395; independently
  recomputed 0 duplicate-group overlap train/test; duplicates
  314/162/14 both definitions; deny-list honoured (Age dropped,
  Customer Value ablation-only); scaler/rule/Platt fitted on train
  folds/OOF only; tuning/thresholds/importance/ablations OOF-only;
  test touched once after locking. Headline 0.971 is not leakage in
  code — usage aggregates are starkly separable, without-Status
  ablation holds (0.930363), Customer Value adds +0.002382; residual
  risk is the disclosed unauditable feature timing.
- Smoke: fresh port **8503**, HTTP 200 `/` (7,863 B) and
  `/_stcore/health` (`ok`), clean log, real screenshot above
  (KPIs 3,150 / 15.71% / 633/100 / 0.971 / 113 alerts; scorer 4.6%
  at median defaults, disclaimer visible), server killed, port
  verified free.
- Notebook 14 cells, 0 errors; 5 charts legible/to scale with caveat
  subtitles; README numbers spot-checked vs CSVs, all match;
  `data/` 207,496 B, largest 131,728 B; `.gitignore` does not
  exclude `data/`/raw CSV, excludes zip + synthetic fallback.

## Known gaps / defects

- No correctness defects. Minor non-blocking chart label overlaps:
  chart 02 prevalence label over the HGB (cal.) bar; chart 03 bin-n
  labels overlap bottom-left and right edge (69/75). Optional fix.
- Plan §8 items 20–21 pending by design: root README/CHANGELOG +
  UCI licence live re-check (optimizer/publisher), frozen-tree +
  staged-md5 check (publisher).
- Empty retention segment 3 (n = 0, blank rates) correctly recorded;
  keep documented, do not fabricate 0%.

## Optimizer first step

Verify `screenshots/dashboard.png` (110,152 B tester capture) exists,
publish coverage **83.85%** as the single figure, optionally nudge
the chart 02/03 labels (re-verify against CSVs if regenerated), then
do the plan §7 root README row + findings paragraph and CHANGELOG
entry — keeping the telecom-deviation, empty-segment, and
too-good-headline caveats prominent — and re-run pytest + mypy after
any change.
