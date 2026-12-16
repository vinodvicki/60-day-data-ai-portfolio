# Checkpoint — Stage 5 Optimizer (Day 39, 2026-12-16)
- Published numbers spot-verified against committed CSVs (17/51,
  median DTI 32.727, stress counts [17,7,1,19,13,17,3,0], ref PITI
  $2,268.06, max price at $100k $350,618.87) — all match README/
  insights. No code changes (no clear gaps; tester PASS).
- Gate caches cleaned (.coverage/.mypy_cache/.pytest_cache/
  .ruff_cache/__pycache__ removed); .venv kept (git-ignored).
- Final re-run: pytest 41 passed, coverage 81.99% (single figure).
- Next (publisher): frozen-tree check + manifest + root-doc text.
