# Checkpoint — Stage 2 Planner (Day 41, 2026-12-18)

## What was produced
- `day-41-solar-energy-generation-analyzer/plan.md` (only deliverable
  besides this checkpoint; no code, no root edits, no push).
  Inputs read: portfolio `AGENTS.md`, Day 41 `research_brief.md` +
  `checkpoint-stage1-researcher.md`, Day 40 `plan.md`, full Day 40
  file tree (47 files, `.venv` excluded), its requirements/pyproject/
  .gitignore/.pre-commit/LICENSE/checkpoints/publisher handoff, root
  README progress table + CHANGELOG format, Day 40 push staging plan.

## Decisions frozen in plan.md
- Problem/audience/3 questions: weather–generation relationships
  (raw/per-year/per-city r), modelled city yield vs realised national
  yield, chronological 80/20 holdout. Measured feed-in vs modelled
  yield never conflated; caveats (self-consumption excluded, ERA5
  modelled GHI, PR assumed, CF proxy) mandatory everywhere.
- Data: SMARD filter 4068 hourly (2023-01-01 warm-up confirmed yes,
  analysis 2024-01-01 → last complete Berlin day in both sources,
  ERA5 lag binds, expect ≈2026-12-11); Open-Meteo hourly 5 cities
  `timezone=UTC` only, Berlin aggregation in pandas; endpoints copied
  verbatim from brief, never re-searched. Daily layout, DST `hours`,
  daytime-cloud and radiation-sum definitions frozen.
- Methods: trailing-365 P99 CF proxy (inclusive, numpy linear) +
  trend term (implied %/yr with caveat) + year-coloured scatter;
  city kWh/kWp = radiation × PR 0.80 (0.75/0.85 sensitivity) vs
  realised GWh per kWh/m² per year; holdout seasonal-naïve lag 364
  vs radiation OLS vs ridge (cloud+temp+trend+Fourier K=2,
  standardised on train, alpha 1.0), MAE/RMSE/WAPE/R²/bias, winner
  lowest WAPE, tie ≤0.05 pp → simpler model.
- Exact file tree mirroring Day 40: brief/plan/checkpoints 1–5/
  test_report/publisher_handoff/README/LICENSE/.gitignore/
  .pre-commit-config.yaml/pyproject.toml/requirements.txt,
  data/{README,data_source.json,raw/ 4 SMARD yearly CSVs + 1 city
  weather CSV,processed/ 9 named CSVs}, docs/methods_and_caveats.md,
  notebooks/analysis.ipynb, outputs/{insights_summary.md,charts
  exactly 5 named PNGs}, screenshots/dashboard.png,
  src/{__init__,app,data_pipeline,make_charts,requirements.txt,
  solar_model.py}, tests/{conftest + 5 test files}. Per-file
  responsibilities specified. Raw hourly weather JSON cache-only
  gitignored (exact pattern), committed data <1 MB/file <5 MB total,
  `.gitignore` must not exclude `data/`, offline byte-identical with
  no `data_source.json` clobber.
- Charts: 01 generation+CF proxy and 02 monthly yield by city
  (roadmap deliverable), 03 scatter by year, 04 holdout actual vs
  predicted, 05 diurnal profile by season. Dashboard and tests specs
  frozen (tabs/KPIs/PR slider/caveat banner; model/pipeline/offline/
  charts/smoke test files, no network in tests).
- Pins exactly Day 40 (pandas 3.1.1 … scipy 1.18.1, Python 3.12.3) in
  both requirements files; dev tools from root requirements-dev.txt.
  Venv as Day 40 (verified `pyvenv.cfg`): `/usr/bin/python3 -m venv
  .venv` in day folder, no system site-packages, pip install day +
  root dev requirements; coder hands off working venv.
- §10 success checklist: black/ruff, `mypy src tests` inside folder,
  pytest root+folder `--cov=src --cov-fail-under=30`, single pinned
  coverage figure, notebook nbconvert 0 errors root-from-location,
  live+offline byte-identical, hand-validated metric diff ≈0,
  Streamlit fresh port ≥8502 HTTP 200 `/` + `/_stcore/health`,
  screenshot <1 MB, kill + port free, 5 charts, orchestrator
  `python agents/orchestrator.py --day 41 validate` 11/11, no secrets.
- Root README/CHANGELOG spec for optimizer/publisher: Day 41 row
  ✅ Done (2026-12-18), planned row becomes 42–60, headline paragraph
  + changelog entry mirroring Day 40, diff-vs-live first (Day 40
  stale-root warning). Staging: 13 numbered batches mirroring Day 40
  (binaries first, one commit/group, sha256-verified, PUSH_PLAN.md);
  parent browser-uploads, Stages 2–5 do not push.
- Plan-vs-brief: only refinement is freezing what brief left open —
  5 charts (adds diurnal) and ridge alpha = 1.0; noted in plan §4.
  No other disagreement; brief adopted verbatim otherwise.

## Known gaps
- Exact window end, snapped coords (4 cities), row counts and
  raw-cache hashes are the coder's to freeze at fetch time.
  Headline numbers, coverage figure and test count do not exist yet
  — plan forbids inventing them in root docs before tester verifies.

## Next role's first step
Coder: provision `.venv` (§8), copy Day 40 config files, then fetch
live once (SMARD 4068 hourly from 2023-01-01; 5 Open-Meteo hourly
UTC calls) and build only the §5 tree, gates green before handoff.
