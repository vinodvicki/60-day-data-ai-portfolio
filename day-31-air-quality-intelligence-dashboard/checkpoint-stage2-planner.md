# Checkpoint — Stage 2: Planner (Day 31)

- **Stage:** 2 — Planner
- **Date:** 2026-12-08 (Tue, ~06:05 PST)
- **Day folder:** `/home/hatch/workspace/goals/60-day-data-ai-portfolio/day-31-air-quality-intelligence-dashboard/`

## Files changed

- `plan.md` — created (replaced scaffold placeholder). Problem, audience,
  research questions, exact file tree, per-file responsibilities, data
  pipeline design, 4 named charts, dashboard design, SQL queries, success
  checklist (§8, 18 items), risks, build order, plan-vs-brief differences
  (§11).
- `checkpoint-stage2-planner.md` — this file.

## Gate result: PASS

Plan is the source of truth for the coder. No source was re-probed; all
verified facts are copied verbatim from `research_brief.md` (stage 1).

### Decisions fixed by this plan

- **Site list (12, California, by city + county — brief gives no CA site
  codes):** San Francisco, Oakland, San Jose, Sacramento, Stockton, Fresno,
  Bakersfield, Los Angeles (Downtown), Long Beach, Riverside, San Bernardino,
  San Diego. Coder resolves EPA site codes from the downloaded data under
  the deterministic rule in plan §3.3 (most observed days 2023–2024;
  tie-break lowest site num, then lowest POC); substitutions recorded in
  `data_source.json`.
- **Window:** 2023–2024 only (731 days). 2025 excluded — coverage unmeasured.
- **AQI:** file value where populated, computed from the daily mean via EPA
  breakpoints where missing; `aqi` + `aqi_file` columns kept; cross-check
  match rate reported, < 95% is a defect.
- **Exceedance thresholds:** > 12.0 µg/m³ (annual-standard level) and
  > 35.0 µg/m³ (24-hour standard level), both counted, never merged.
- **Naive seasonal baseline INCLUDED** (site × month 2023–2024 mean, labelled
  baseline not forecast, low-n cells n < 10 flagged). No ML forecast.
- **Raw ZIPs git-ignored** (Day 8/9 precedent — ~9–10 MB each); committed
  data is the filtered subset `data/processed/pm25_daily.csv`, expected
  ~0.7–1.0 MB (must stay under 1 MB; drop `pm25_max`/`aqi_file` first if
  over), total committed data < ~2 MB (rule: < 1 MB/file, < 5 MB/day).
- **Coverage threshold 30** — stated identically ("30") in plan §7/§8, day
  README, and test report; ONE measured figure, pinned verbatim everywhere
  (Day 25 lesson).
- **SQL engine SQLite; map is matplotlib only** (Day 7 lesson — no Plotly
  geo / CDN topojson). Charts fixed to exactly 4 (§6).
- **NOAA and Census not used** (key/token-gated, brief §1.3); population
  angle dropped; seasonal patterns from monthly PM2.5 means.

### Known gaps (non-blocking, carried from stage 1)

- 2025 date coverage unmeasured — out of scope (window is 2023–2024).
- EPA server slow (~11 s/request) — pipeline uses ≥ 60 s timeouts, one
  request at a time, max 3 attempts (plan §5.1).
- Day 25 coverage mismatch, validator last-line-only pytest output,
  CHANGELOG Day 13–16 gaps, Day 30 pipeline fallback gap: explicitly NOT
  bundled into this build; left for a standalone decision.

## Coder's first step

Build the venv with the Day 30 pin set (confirm each pin in the Day 31 venv),
then implement `src/data_pipeline.py` live download: fetch
`daily_88101_2023.zip` + `daily_88101_2024.zip` into `data/raw/`, resolve the
12 site codes per plan §3.3, write `data/processed/pm25_daily.csv` +
`sites.csv` + `data_source.json`, and verify the subset CSV is under 1 MB
before proceeding to the aggregations.
