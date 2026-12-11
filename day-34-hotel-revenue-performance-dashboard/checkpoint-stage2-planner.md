# Checkpoint — Stage 2 (Planner) — Day 34 Hotel Revenue Performance Dashboard

**Stage:** 2 of 6 — Planner
**Date:** 2026-12-11
**Status:** PLANNER COMPLETE — gate passed (plan written, no blockers).

## Files changed

- `plan.md` — new, full build plan (~65 KB, modelled on the Day 33 plan:
  §§1–11).
- `checkpoint-stage2-planner.md` — this file (new).

No other file was edited. `research_brief.md` and
`checkpoint-stage1-researcher.md` were read, not modified. No data sources
were re-searched; the brief is verified and copied once into the plan.

## Gate result

- Plan covers all required items: problem/audience/questions (§1–2), exact
  file tree (§4, **52 planned committed files**: 10 root incl. brief/plan/
  checkpoints, 2 `docs/`, 20 `data/` (README + `data_source.json` + 3 slim
  gzip parts + 15 processed), 1 notebook, 6 `src/`, 6 `outputs/` (insights
  + 5 charts), 1 screenshot, 6 `tests/`), per-file responsibilities +
  function signatures (§5), KPI definitions with exact formulas/grains
  (§2.2–2.4), 5-chart list with data + message (§6), quality gates (§7),
  success checklist (§8, 24 items), risks (§9), build order (§10),
  plan-vs-brief differences (§11, 11 items).
- Roadmap entry quoted verbatim in the plan header; descriptive KPIs only,
  no causal claims, no ML model; seasonal-naive allowed only as a labelled
  benchmark (§2.6).
- Sector label for the root README row: **"Hospitality & Revenue
  Management"**.
- Coverage threshold verified in CI (`.github/workflows/ci.yml`:
  `--cov-fail-under=30`) and Day 33 `pyproject.toml` (source `src`, no
  threshold in-file). Plan states threshold **30 only** — the ONE measured
  figure is pinned later by coder/tester verbatim everywhere.

## Key decisions for the coder (also in plan §11)

1. **Occupancy/RevPAR honesty (§2.2):** not observable (no inventory).
   Headline = occupied room-nights (Check-Out, night-date grain).
   **Occupancy index reference CONFIRMED:** per-hotel 95th-percentile daily
   occupied room-nights over night-dates 2015-08-01–2017-08-31 (edge dates
   excluded), printed wherever the index appears; no combined index.
   Scenario occupancy/RevPAR only with explicit assumed rooms (dashboard
   slider 10–1000, default = reference rounded up to nearest 10, labelled
   illustrative), impossible assumptions (>100%) flagged.
2. **ADR cleaning CONFIRMED, pre-registered (§2.4):** night-weighted
   `Σ adr×nights / Σ nights` over eligible Check-Out bookings; `adr ≤ 0` /
   zero-night excluded from headline numerator+denominator with counts
   printed (room-night still occupied if nights > 0); `adr > 1000`
   sensitivity (5,400 stays in headline, no winsorising); incl-invalid
   sensitivity; currency units as recorded, no €/$.
3. **SQL module justified (§5.2):** `src/sql_queries.py` (Day 31 precedent,
   roadmap SQL skill) with named queries Q1–Q8, Q1–Q6 as production path,
   stdlib `sqlite3` in-memory, pandas parity test (1e-6); no loose `.sql`
   files, no committed `.sqlite`. Power BI honestly mapped: star-schema
   CSVs (`powerbi_fact_daily` + 3 dims) + `docs/power_bi_measures.md` DAX,
   no `.pbix` claim; KPI definitions in `docs/kpi_definitions.md` +
   dashboard section.
4. **Forecasting INCLUDED, capped (§2.6):** seasonal-naive t−52 weekly
   occupied room-nights per hotel, final-52-complete-week backtest,
   MAE/MAPE vs naive t−1, labelled benchmark not a model.
5. **Data-commit design (§3.2–3.4):** raw `hotels.csv` (16,855,599 B)
   git-ignored by exact path and **deleted from `data/` before validate**
   (validator caps 1,000,000 B/file, 5,000,000 B total, walks `data/`
   ignoring `.gitignore`, no Day-34 exemption); committed slim gzip extract
   split by arrival year (28 cols incl. `booking_id` + constructed
   `arrival_date`, hotel×year split contingency at ≥950,000 B/part);
   aggregates computed from re-read slim parts; offline rebuild
   byte-identical (deterministic sorts/tie-breaks, gzip `mtime=0`, fixed
   float formats, SQL `ORDER BY`); synthetic fallback seed 42 labelled and
   guarded so it cannot clobber live data.
6. **Charts (exactly 5, §6):** executive KPI trend (weekly room-nights +
   ADR per hotel), cancellation leakage, channel/segment mix, weekday
   profile, forecast benchmark backtest.
7. **Hand-validation target (§7):** anchors (119,390; 44,224 = 37.0%;
   75,166/43,017/1,207) + Resort Hotel night-dates 2016-08-01–07 occupied
   room-nights/eligible nights/revenue/ADR recomputed independently from
   slim rows + occupancy references recomputed from daily file. Smoke gate
   fresh port **8502+**, HTTP 200 `/` + `/_stcore/health`, real screenshot,
   kill + port-free check.

## Gaps / open items for the coder

- **Slim gzip part sizes are estimates** (§3.4) — coder measures; apply the
  hotel×year split if any part ≥ 950,000 B. Do not request an exemption.
- **Exact excluded-ADR / zero-night / duplicate / week-number-mismatch
  counts unknown until fetch** — measured into `cleaning_audit.csv` +
  `data_source.json`, never assumed.
- **Europe PMC fallback contents unverified** — only if the primary
  TidyTuesday fetch fails after 3 attempts; reconcile 40,060/79,330 before
  use. Synthetic (seed 42) only after both real routes fail.
- **No other gaps.** URL, size, anchors, licence, KPI definitions and
  fallback parameters are copied from the verified brief; no re-search is
  needed or allowed.

## Next role's first step (Coder, stage 3)

Create the venv with the pinned deps (plan §5.16), then build
`src/data_pipeline.py` fetch/slim/audit: download `hotels.csv` once from
the §3.1 URL, assert the §3.1 anchors (119,390 rows; 40,060/79,330;
44,224 cancellations), write the slim gzip parts, measure the `data/`
budget, and delete the raw file from `data/` before any validate run —
then `src/sql_queries.py` Q1–Q6 and the processed CSVs.
