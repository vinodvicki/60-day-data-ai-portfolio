# Checkpoint — Stage 4 Tester (Day 54, 2026-12-31)

Verify only: no code/docs edited, nothing provisioned (coder's
`.venv`, Python 3.12.3), no staging/push/browser. Detail in
`test_report.md`. Coordinator override honoured: orchestrator not
modified; validate run on committed-tree equivalent.

## Verdict

**CONDITIONAL PASS** — all headline claims exact; 3 exact-number
data-quality defects must be fixed before publish (below).

## Produced files

- `test_report.md` (this stage's report).
- `screenshots/dashboard.png` overwritten with my real smoke capture:
  **147,467 B, 1400×1600 PNG** (port 8503; replaces coder's
  151,779 B). No other files changed; offline rerun left zero drift
  (15/15 processed CSVs + `data_source.json` SHA-256-identical).

## Verified numbers

- py_compile OK; black --check clean (15 files); ruff clean;
  `python -m mypy src tests` clean (15 files, inside day folder).
- `pytest --cov=src --cov-fail-under=30`: **33 passed in 51.04 s,
  coverage 82.66%** (single figure; app.py 26.98% via smoke).
  Orchestrator validate **11/11** on committed-tree equivalent (raw
  moved out, SHA-256 `bd93cc51…e36ee0` verified before/after
  restore; internal pytest 32 passed, 1 skipped — offline
  byte-compare skip with raw absent, by design).
- Raw re-hashed: 8,483,448 B, SHA-256
  `bd93cc515747ad1f87b8bc863c9e40da758509e6db6506a96d06976e61e36ee0`,
  S3 route, `synthetic: false`. Offline pipeline
  (`PYTHONHASHSEED=12345`, 40.3 s): 15/15 processed CSVs +
  `data_source.json` byte-identical. Pipeline + pytest ≈1.6 min
  (<10 min). No `argpartition` use, no `*_version` rows.
- Hand validation (confusion CSV arithmetic, no src imports):
  rating-band n=19,818, correct 17,012, accuracy **0.858412 vs
  majority 0.880412**, coverage 0.926834, covered 0.926176,
  negative P 0.765351 / R **0.294515** / F1 0.425350, macro-F1
  0.680071; recommended **0.800627 vs 0.818868**. Theme n sum
  22,641, shares 1.000002, weighted mean **4.183561** = corpus
  mean. T1 n=5,879 mean 3.808811, T10 n=731 mean 4.808482,
  silhouette k10 0.010263. Priority recount from raw (refit seed
  42, theme sizes exact): T1×Dresses n=652, 142/652 = **21.7791%**
  1–2★, mean 3.622699. Three manual lexicon scorings traced
  token-by-token (negation/intensifier/diminisher/tie-neutral) all
  exact vs code.
- Leakage: Review Text only; deny-list honoured; lexicon 101/102
  disjoint, no `recommend*`; TF-IDF/KMeans params exact; 3★ kept
  separate; examples 36 rows ≤240 chars, no Age/Clothing ID.
  Theme labels T1–T10 all coherent vs terms/examples (T1 57% Tops
  dept, T4 43% Bottoms — disclosed, not defects; T9 `ca n't`
  artefact disclosed in methods).
- Smoke: fresh port **8503**, HTTP 200 `/` (7,863 B) and
  `/_stcore/health` (`ok`), clean log, real screenshot above
  (KPIs 23,486 / 22,641 / 77.1% / 82.2% / 0.858/0.880 / 0.010,
  caveat banner, filter scope on-tab), server killed, port
  verified free. Notebook 14 cells, 0 errors; 5 charts legible/to
  scale with caveat subtitles; committed data 56,338 B, each
  <1 MB; `.gitignore` exact raw path, no broad `data/`; frozen-tree
  doc links all resolve.

## Known gaps / defects (fix before publish)

1. **Missing-category double-count:** `src/data_pipeline.py:327`
   adds `isna` + `fillna("")==""` counts of the same rows →
   published **28/field, true 14 raw (13 corpus)**. Wrong in
   `data_quality.csv`, `docs/methods_and_caveats.md:47`,
   `data/README.md:44`, `outputs/insights_summary.md:109`, notebook
   output.
2. **`initmates_rows_remapped`=0 wrong:** `src/data_pipeline.py:341-342`
   counts Department only; raw Division `Initmates` = **1,502 rows
   (1,426 corpus)**, remapped to Intimates in processed tables.
   "Affected 0 rows" false at `docs/methods_and_caveats.md:49`,
   `data/README.md:46`.
3. **77.08% → 77.06%:** 17,448/22,641 = 0.770637; fix
   `README.md:53`, `outputs/insights_summary.md:14`.

Fixing 1–2 changes `data_quality.csv` only; rerun pipeline +
notebook and re-verify byte-identity/0 errors. Plan §8 root
README/CHANGELOG + publisher frozen-tree/staged-raw-absence/live
Kaggle licence check pending by design.

## Optimizer first step

Fix defects 1–3 at the exact lines above, rerun pipeline offline +
notebook + pytest/mypy (publish coverage **82.66%**, re-record if
it moves), verify `screenshots/dashboard.png` (147,467 B tester
capture) exists, then root README row + findings and CHANGELOG per
plan §7 — keeping below-baseline accuracy, snapshot/skew, theme
overlap and CC0/mirror caveats prominent.
