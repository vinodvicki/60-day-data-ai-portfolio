# Checkpoint — Stage 5 Optimizer, Day 51 Manufacturing Defect Analysis

Verdict: **PASS / release-ready** for publisher. Tester PASS reused;
only the clear chart-02 gap was fixed. No refactor, no data refetch,
no full pipeline rerun.

## What was produced / exact changes

1. `src/make_charts.py` — `chart_process_context` only:
   - Steel-mix stacked segments now carry per-segment counts from
     `process_associations.csv` (`n` column, derived in code, not
     hard-coded). Segments ≥5% are labelled in-stack (white bold):
     A300 Other_Faults 266, Bumps 279, Z_Scratch 172, Pastry 49;
     A400 Other_Faults 407, Bumps 123, K_Scatch 390, Pastry 109,
     Stains 71.
   - The five segments <5% would be illegible in-stack, so they are
     listed in a caption under the legend: "Small segments not
     labelled in-stack: A300 K_Scatch n=1; A400 Z_Scratch n=18;
     A300 Stains n=1; A300 Dirtiness n=9; A400 Dirtiness n=46".
     All 14 segment counts are therefore on-chart. Legend switched
     to 2 columns to make room for the caption. Chart visually
     re-read: labels legible, no overlap, caption clear of legend.
   - Regenerated via `python -m src.make_charts` only.
     `02_fault_mix_by_process_context.png` is now 151,243 B,
     SHA-256 `993529d3…26152f` (was 140,037 B, `47c32103…80ef`).
     Charts 01/03/04/05 are **byte-identical** to pre-change hashes
     (`10f536d6…`, `1f2daba1…`, `05ba3749…`, `e9e22d41…`), verified
     before/after regeneration and again after full pytest.
2. `README.md` line 127 — coverage figure updated 86.75% → **86.90%**
   (the 8 new covered statements in `make_charts.py` moved it; see
   gates below). Pytest count unchanged: 27 passed.
3. `checkpoint-stage5-optimizer.md` — this file.

No other files changed. In particular the p-value `0.000000`
printing was left as-is: already documented in
`docs/methods_and_caveats.md` (p < 5×10⁻⁷ print as 0.000000 at
6 dp, reported as p < 0.000001), and README/insights consistently
report p < 0.000001.

## Verified numbers / gates (optimizer re-run)

- `.venv/bin/black --check src tests` — exit 0, 15 files unchanged.
- `.venv/bin/ruff check src tests` — exit 0, all checks passed.
- `.venv/bin/python -m mypy src tests` — exit 0, no issues, 15 files.
- Relevant subset first: `pytest tests/test_make_charts.py
  tests/test_smoke.py -q` — **4 passed in 5.23s**, exit 0.
- Full suite because `make_charts.py` changed:
  `pytest tests/ -q --cov=src` — **27 passed in 480.88s, coverage
  86.90%** (687 stmts, 90 missed), exit 0. Per file: `app.py`
  25.58% (smoke-exercised, expected), `data_pipeline.py` 88.27%,
  `features.py` 97.37%, `make_charts.py` 97.47% (158 stmts, 4 miss),
  `metrics.py` 100%, `model.py` 98.77%, `__init__.py` 100%.
  (First full-suite attempt was interrupted by a runtime restart
  with no result; it was re-run cleanly to the result above —
  tests are idempotent, no external effect.)
- Single current coverage figure: **86.90% / 27 passed** in README
  (the only published doc carrying a coverage figure;
  insights/methods carry none). Stage-3/4 checkpoints and
  `test_report.md` still show 86.75% — that was the true figure for
  their runs (679 stmts) before this stage's chart change and is
  superseded by 86.90% (687 stmts) above; historical stage records
  were not rewritten.
- Frozen numbers spot-checked against committed CSVs, unchanged:
  test macro-F1 0.786520, CI [0.727921, 0.830768] in
  `model_metrics.csv` = README/insights/methods 0.787 [0.728, 0.831];
  class counts 673/402/391/190/158/72/55 in `class_summary.csv`;
  steel-mix segment counts above match `process_associations.csv`.
  Full number audit remains the tester's (all matched).
- Screenshot verified present and untouched:
  `screenshots/dashboard.png` 84,443 B, 1400×1100 PNG,
  SHA-256 `d7970c0b…49` (tester's port-8504 capture).
- `requirements.txt` ≡ `src/requirements.txt` (diff clean);
  `.gitignore` excludes only `data/raw/*_synthetic.json` from data.

## Known gaps / minor notes (non-blocking, carried forward)

- CSV p-values <5e-7 print `0.000000` (6 dp); documented, docs say
  p < 0.000001. Left unchanged per instructions.
- Dashboard Pareto cumulative-% axis auto-scaled ≈0–102 (tester
  note); values correct, not touched — out of optimizer scope.

## Next role's first step

Publisher/reviewer: frozen-tree check (5 charts incl. new chart 02,
`screenshots/dashboard.png` 84,443 B, 15 processed CSVs, README
86.90%/27 passed), then push and verify live rendering. Do not
re-run the pipeline; numbers above are frozen.
