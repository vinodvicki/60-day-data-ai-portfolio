# Coder handoff — Day 22 GitHub Open-Source Trends Analyzer

**From:** Coder (stage 3). **To:** Tester (stage 4). **Date:** 2026-11-29.

## 1. What was produced (exact paths)

Day folder: `/home/hatch/workspace/goals/60-day-data-ai-portfolio/day-22-github-open-source-trends-analyzer/`

- `src/__init__.py`, `src/data_pipeline.py`, `src/analysis.py`,
  `src/make_charts.py`, `src/app.py`
- `data/raw/` — 60 raw JSONs (6 per repo × 10 repos, plan's exact
  filenames); `data/processed/` — the 7 frozen files
  (`data_source.json`, `repo_summary.csv`, `issue_activity.csv`,
  `releases.csv`, `momentum.csv`, `summary_stats.csv`,
  `github_trends.sqlite`)
- `notebooks/analysis.ipynb` (executed in place, 0 error cells)
- `tests/conftest.py`, `tests/test_pipeline.py`,
  `tests/test_analysis.py`, `tests/test_make_charts.py`,
  `tests/test_smoke.py` (25 tests)
- `outputs/charts/01_stars_and_growth.png`,
  `outputs/charts/02_issue_activity.png`,
  `outputs/charts/03_release_cadence.png`,
  `outputs/charts/04_maintenance_momentum.png` (all 1280×720)
- `outputs/insights_summary.md`, `README.md`, `data/README.md`,
  `requirements.txt`, `pyproject.toml`, `.gitignore`,
  `.pre-commit-config.yaml`, `LICENSE`
- `screenshots/dashboard.png` (82,375 bytes, real capture)
- Working venv: `.venv/` in the day folder (pinned deps installed)
- Run scripts (outside the day folder, not deliverables):
  `~/workspace/runs/day22-live-fetch.log`,
  `~/workspace/runs/day22-trim-raws.py`,
  `~/workspace/runs/day22-hand-validation.py`,
  `~/workspace/runs/day22-screenshot.py`,
  `~/workspace/runs/day22-streamlit.log`

## 2. Verified numbers

- Live fetch 2026-11-29, unauthenticated: **50 core + 50 search
  calls, all HTTP 200**, ~6 min, no 403/429. `data_source.json`:
  `"source": "live"`, `"synthetic": false`.
- `black --check` clean; `ruff check` clean; `mypy src tests` clean
  (10 files, run from inside the day folder).
- `pytest --cov=src --cov-fail-under=30`: **25 passed, coverage
  64.10%**.
- Notebook nbconvert exit 0, **0 error cells**.
- Streamlit smoke on port **8502**: HTTP **200** on `/` and on
  `/_stcore/health`; screenshot 82,375 bytes, viewed and rendering
  correctly; server killed, port verified free.
- Orchestrator validate: **11/11** (run as
  `python3 ../agents/orchestrator.py --day 22 validate` from the day
  folder — the `../../agents/` path in the task text does not exist
  from the day folder).
- Hand-validation (independent script, no `src` imports):
  rust-lang/rust momentum **95.3, diff 0** including all four
  sub-scores; react/react closure rate **diff 0.0**.
- Data sizes: **420,926 bytes** total, largest file 20,480 bytes
  (every raw file < 1 MB, day total < 5 MB).
- Headlines: top momentum rust-lang/rust **95.3**; total stars
  **1,438,725**; total releases 12mo **258**; mean closure rate
  **0.9179**.

## 3. Known gaps / defects

- **Raw-file trimming (deliberate, documented):** the full API
  payloads totalled 19.06 MB, so raws store only the fields the
  metrics consume (see `data/README.md` "Raw-file trimming"). The
  plan's fallback (git-ignore issues lists) would have left ~11.9 MB,
  still over the limit. No published number reads a dropped field.
- **Thin median samples:** newest-100 issues are mostly PRs, so
  median days to close rests on n=0–8 closed non-PR issues per repo;
  react and tensorflow have n=0 (no median). Flagged in the data and
  noted on every surface.
- **Node's latest "stable" release is `v27.0.0-alpha.0.2.0`** because
  GitHub marks it `prerelease: false`. Displayed as returned.
- `src/app.py` 0% pytest-covered (smoke-tested instead);
  live-fetch code paths uncovered (ran once live; quota spent).
- Playwright 1.55.0 is installed in the day venv only (smoke
  screenshot tool), not in `requirements.txt`.

## 4. Next role's first step

Tester: re-run every gate independently in the day venv — start with
`pytest --cov=src --cov-fail-under=30` and the Streamlit smoke on a
fresh port (8502+), then the one-metric hand-validation from the raw
JSONs (`~/workspace/runs/day22-hand-validation.py` shows the method),
and view all 4 charts + the dashboard screenshot for legibility. Do
not re-run a live API fetch — the data is already verified in the tree.
