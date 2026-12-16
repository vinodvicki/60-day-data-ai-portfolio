# Checkpoint — Stage 3 Coder (Day 39, 2026-12-16)
- Produced: src/{mortgage,scenarios,data_pipeline,make_charts,app}.py,
  10 processed CSVs, 2 raw extracts, 5 charts, notebook (18 cells,
  0 errors), README/data README/methods/insights, tests (6 files).
- Verified: venv Day-38 pins verbatim (Python 3.12.3); black+ruff
  clean; mypy src tests clean; pytest 41 passed, coverage 81.99%
  (app.py smoke-only, main uncovered share); offline rebuild
  byte-identical; Streamlit port 8529 HTTP 200 + health ok, real
  screenshot 191,853 B (Playwright/Chromium, legible).
- Defects found+fixed in-stage: schedule float-residue overrun at
  month 360 (final-payment clear); tornado HOA mathtext label + clipped
  swing text; FRED stalls for requests/browser-UA and repeat fetches
  (urllib + honest UA in pipeline; committed extract built from
  verified HTTP-200 researcher payloads per brief §3, disclosed).
- Headlines: 17/51 clear 28%; median DTI 32.73%; ref PITI $2,268.06.
- Next (tester): independent gates incl. fresh-port smoke + hand-check.
