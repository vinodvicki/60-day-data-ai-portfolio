# Checkpoint — Stage 5 Optimizer, Day 55

Release-ready tree. Tester defects 1–3 fixed; no numbers changed, no
re-fetch, R pattern not retuned. Nothing pushed/staged; root
README/CHANGELOG/day-log untouched (publisher).

## Changes

- `src/make_charts.py` (defect 1): heatmap scope labels are now human
  labels from `role_summary.scope_label` (Analyst family (n=11), Data
  Scientist (n=10), Data Engineer (n=11), Other data role (n=33)),
  with a `SCOPE_LABELS` fallback; x tick labels wrapped (long words
  intact) at 45° `ha="right"`, fontsize 8.5 — no overlap.
- `src/make_charts.py` (defect 3): charts 02/04 count labels now sit
  beyond the Wilson whisker (whisker never strikes through the count)
  and the x-axis ends at the widest whisker + label room (02 → 90%,
  04 → 75%) instead of ~112%. Zero baseline kept; scale undistorted.
  All 5 charts regenerated from processed CSVs and 02/03/04 viewed.
- `src/app.py` (defect 2): Overview raw `st.dataframe(roles)` replaced
  by `overview_role_table()` — Role/scope, Postings, Share of
  universe (count + % + Wilson CI), Skill denominator, Salary
  disclosed, Senior/Director, Status; index hidden. Thin scopes
  (n<10) show salary disclosure as counts + CI only (Analytics
  Engineer "1 of 1 (95% CI 21%–100%; thin)", Data Analyst "3 of 4
  (95% CI 30%–95%; thin)"); BI Analyst "not shown (n=0)"; no bare
  thin rate, no raw decimals. Caption states the thin-cell rule.
- `tests/test_smoke.py`: new `test_overview_role_table_formats_thin_scopes`
  locking the thin formatting (28 tests total).
- `screenshots/dashboard.png`: regenerated real Streamlit capture
  (headless Chromium via CDP, 1400×1969, 163,732 bytes) — formatted
  table, level/type mix, complete Filter funnel and attribution
  footer all visible, nothing cropped mid-table. Viewed.
- `README.md`: final gate line updated to 28 passed, coverage 81.11%
  (single publish figure; earlier stage figures in the coder/tester
  reports are superseded by this checkpoint and the README).

## Verified numbers (unchanged)

Funnel 72 at every stage; Analyst family 11 (DA 4 + BI 0 + Other
Analyst 7), Data Scientist 10, SQL 50/72, Python 49/72, salary
disclosed 38/72, USD-yearly n=26 median midpoint $166,185. Offline
rebuild (`src/data_pipeline.py --offline`) regenerated all 9
processed CSVs byte-identical (SHA-256 before/after, 9/9 OK).

## Gates (coder venv, Python 3.12.3)

- black `--check src tests` clean (17 files unchanged); ruff clean;
  mypy strict `src tests` clean (17 files, run inside day folder).
- pytest `--cov=src --cov-fail-under=30`: **28 passed, coverage
  81.11%** (app.py 20.95%, exercised by smoke).
- Streamlit smoke: port 8502 free before, HTTP 200 `/`, HTTP 200
  `/_stcore/health` ("ok"), real screenshot above, server killed,
  port 8502 verified free after. Log has only pre-existing
  `use_container_width` deprecation warnings, no errors.
- Notebook untouched: 16 cells, 0 error outputs.
- Orchestrator validate from portfolio root: **11/11** (its pytest:
  28 passed).
- Markdown local links: none missing; README embeds charts 01/02/03
  + screenshot; Jobicy attribution present in README, insights,
  data/README, methods, app.py; caveats before findings; secret grep
  clean; requirements pinned and identical in `src/`; every pinned
  runtime dependency is imported (no unused deps, no clutter beyond
  gitignored caches/venv/raw snapshot).

## Remaining defects / gaps (accepted, not blocking)

- R lexicon false positives (universe R 4/72 overstated, family 0/11
  unaffected) — frozen-lexicon rule; documented in methods.
- `salary_summary.csv` lists Data Scientist once (under roles), not
  duplicated — coder interpretation kept per tester note.
- `use_container_width` deprecation warnings in the Streamlit log
  (works on pinned streamlit 1.67.0; mechanical `width="stretch"`
  migration left for a future day, not a release blocker).
- `checkpoint-stage1-researcher.md` and a stage-4 checkpoint file are
  absent from the folder (`research_brief.md` and `test_report.md`
  carry those stages); coordinator/publisher to note, not fabricate.

## Publisher first step

Frozen-tree check (every README-referenced chart/screenshot/CSV
exists), then root README/CHANGELOG/day-log updates and push via the
browser route; publish coverage as 81.11% (28 passed) only.
