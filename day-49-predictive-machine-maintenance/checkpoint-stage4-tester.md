# Checkpoint — Stage 4 Tester (Day 49, 2026-12-26)

## What was produced
`test_report.md` (full evidence) and this checkpoint only, plus re-captured
`screenshots/dashboard.png` (final file 332,891 bytes, 1400×2200 — optimizer
re-capture on port 8504 after KPI label fix; tester capture was real
headless-Chrome/CDP on fresh port 8503 after 25 s render wait). No code/docs edited; coder's `.venv` used, nothing
installed.

## Verified numbers
- py_compile PASS; black --check PASS (15 files); ruff PASS;
  mypy src tests PASS (15 files, from day folder).
- pytest --cov=src --cov-fail-under=70: **42 passed, coverage 83.10%**
  (app.py 17.12% smoke-gated, expected).
- Pipeline --offline (43.8 s): all 13 processed CSVs + data_source.json
  (`eb0577d7…`) + raw (`dc6630cd…`) SHA-256 byte-identical before/after.
- Notebook: nbconvert execute, 15 cells, counts 1–7, 0 errors.
- Streamlit port 8503: HTTP 200 `/` (7,863 B), HTTP 200 `ok`
  `/_stcore/health`, clean log, caveat banner + KPIs visually verified,
  server killed, port verified free.
- Hand-validation exact: precision@5% 61/100 = 0.610000, recall@5%
  61/68 = 0.897059, PR-AUC recomputed 0.8870126986 vs 0.887013
  (diff 3.01e-07 < 1e-4), rules_strict TP60/FP0/FN8, prevalence
  339/10,000 = 3.39%, never-alert 96.61%, priority rank-1 power_W
  3363.870806 / overstrain 0.018855 hand = CSV.
- Leakage guard present/tested (no UDI/Product ID/mode features);
  data/ 1,437,541 B total, max file 522,048 B; .gitignore = Day 48,
  no data/ pattern; all README-referenced assets exist; 10-dp deviation
  documented in data/README + methods and verified necessary.

## Verdict / gaps
**PASS** — no send-back defects. Minor cosmetic only: dashboard KPI
"Primary model" truncates to "Random for…" at 1400 px; small label
overlaps on charts 01/02/03/05 (no headline number obscured).

## Next role's first step
Optimizer: frozen-tree + pinned-requirements check, optional cosmetic
polish, re-run pytest + mypy after any change; reuse tester numbers
verbatim (42 passed, 83.10%).
