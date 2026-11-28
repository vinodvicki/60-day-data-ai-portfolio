# Checkpoint — Stage 4 Tester (Day 21)

- **Stage:** tester — DONE 2026-11-28. Verdict: PASS, no defects.
- **Produced:** `test_report.md`.
- **Re-verified independently (coder's venv, no reinstall):**
  py_compile PASS; pytest **35/35** from the day folder AND the repo
  root, coverage **75.47%**; black/ruff/mypy PASS; pipeline
  `--offline` byte-identical (all processed files + data_source.json
  still "live"); notebook 19 cells, 0 errors, from a copy without
  `data/raw/`; smoke port 8503 HTTP 200 + health 200, screenshot
  1280×4814 byte-identical to the coder's (md5 efa6403e…), port free.
- **Hand-validation (from raw EDGAR JSONs):** AAPL FY2024 revenue diff
  0.0; NVDA FY2026 YoY growth diff 0.0; NVDA FY2026 Z′ diff 0.0.
- **Defects:** NONE — no send-back. The coder's in-stage fixes (app
  KPI money/Z′ truncation, chart-01 mathtext footer) are verified
  fixed on the regenerated artifacts.
- **Next role's first step (optimizer):** re-run pytest + mypy after
  any change; verify every published number against the committed
  CSVs; do not re-run a live fetch.
