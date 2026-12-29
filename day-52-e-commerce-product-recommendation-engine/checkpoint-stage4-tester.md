# Checkpoint — Stage 4 Tester (Day 52, 2026-12-29)

Verify only: no code edits, nothing installed (coder's `.venv`),
no staging/push. Full detail in `test_report.md`.

## Produced

- `test_report.md` (this stage's report).
- `screenshots/dashboard.png` — real Playwright full-page capture of
  the running app, 105,582 B, 1400×1100; `.gitkeep` removed (Day 51
  pattern, screenshots/ holds only dashboard.png).

## Verified numbers

- py_compile OK; black --check clean (15 files); ruff clean;
  mypy src tests clean (15 files, from inside day folder).
- pytest --cov=src --cov-fail-under=30: **26 passed in 62.29 s,
  coverage 83.26%** (one figure; coder-checkpoint figure corrected to
  this tester-measured value by the Stage 5 optimizer).
- Test holdout 1,742 eligible (recomputed from extracts), primary
  P@10 popularity 0.075832 / item-item 0.152985 / ALS 0.162629,
  NDCG@10 0.092850 / 0.175012 / 0.197128 (means re-derived from
  per-customer CSV, exact). New-item P@10 item-item leads 0.060296
  (popularity 0.029038, ALS 0.055179; 1,622 eligible).
- Hand validation (plan §7, no src imports): customer 12349, invoice
  529344, relevant 54, popularity hits@10 1, P@10 0.100000,
  NDCG@10 0.063621 — exact match.
- Leakage: extract max 2010-11-30 19:35 < 2010-12-01; catalogue
  3,836 items = train-window item set; popularity counts recomputed
  independently; demo/related codes all in train.
- Offline rebuild with PYTHONHASHSEED=12345: 13/13 processed CSVs
  md5 byte-identical (44.7 s). Pipeline+pytest ≈1m50s (<8 min).
- Notebook 14 cells, 0 error outputs. 13 processed CSVs, 5 charts
  viewed legible. Committed data/ 2,362,799 B, every file <1 MB.
  All README-referenced files exist after screenshot.
- Smoke: port 8504, HTTP 200 `/` and `/_stcore/health` (`ok`),
  clean log, screenshot visually verified (1,742 / 3,836 / 0.0758 /
  0.1626 KPIs, demo tables, no errors), server killed, port 8504
  verified free.

## Known gaps / defects

- Coverage figure discrepancy above (resolved by optimizer).
- Minor chart label overlap/clipping on charts 04/05 (readable;
  fixed by optimizer, charts regenerated and re-viewed).
- UCI licence-footer visual confirmation remains publisher's.

## Optimizer first step

Use coverage 83.26% everywhere; verify published numbers against
committed CSVs and `screenshots/dashboard.png` exists, then root
README/CHANGELOG per plan §7. Do not re-run live fetch.
