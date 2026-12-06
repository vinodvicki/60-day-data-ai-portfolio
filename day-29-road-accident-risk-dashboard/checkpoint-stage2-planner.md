# Checkpoint — Stage 2: Planner (Day 29)

- **Stage:** 2 of 6 — Planner
- **Day:** 29 — Road Accident Risk Dashboard
- **Date:** 2026-12-06
- **Gate result:** PASS — plan written and frozen as the source of truth.

## Files changed

- `plan.md` — placeholder scaffold replaced with the full frozen build
  plan (§0 sanity check with rules C1–C6, problem/audience/questions,
  data plan with metric definitions, exact file tree, per-file
  responsibilities, 5 charts, insights brief, success checklist §8,
  risks, build order, quality gates §11, brief-vs-plan differences
  §12, dependencies §14).
- `checkpoint-stage2-planner.md` — this file.

## Decisions fixed by the plan (planner's calls)

- **Data-size decision (§3.4, rule C5): NO orchestrator exemption
  needed.** Full raw Socrata fetch (~40–70 MB est.) is git-ignored
  at `data/raw/crashes.json`; a 500-row sampled raw file
  (`data/raw/crashes_sample.json`, < 1 MB) is committed as
  provenance; every processed file is an aggregate table and the
  SQLite DB holds aggregates only (nine tables mirroring the CSVs)
  — so every committed file stays under 1 MB and `data/` stays well
  under 5 MB. This deliberately avoids repeating Day 28's named
  exemption (row-level `zone_hour.csv` 4,739,417 bytes +
  `taxi_hotspots.sqlite` 7,536,640 bytes).
- **Hotspot rule:** grid cells ~0.01° lat/lon, hotspot when z ≥ 2.0
  AND ≥ 5 crashes per cell (rule C1); only geocoded rows enter the
  map (rule C2, ~594 excluded rows counted and reported); blank
  borough → "Unknown" (C3); `Unspecified` factor reported as
  unknown, never ranked as a cause (C4).
- **Window rule (C6):** 12 months ending at the build-time verified
  `max(crash_date)`; at probe time 2025-12-03 → 2026-12-02
  (84,509 rows). The coder shifts the window if newer data exists
  and records the actual window.
- **Map:** Plotly scatter on lon/lat axes (no tiles, no token);
  borough boundaries (`gthc-hcne`) fetched once, simplified
  `borough_geo.json` committed only if < 1 MB, otherwise the
  cell-scatter map without outlines is the fallback. No geopandas /
  pyshp / pyproj / pyarrow — no new dependency this day (§14,
  Day 28 verified versions reused).
- **No trained model:** the hotspot z-score is the extent of
  "prediction", per the roadmap entry. No TLC data fetched (brief
  §6, confirmed as frozen scope).
- **One metric for hand-validation:** the total crash count, summed
  by hand from `monthly_counts.csv` against `data_source.json`.
- **5 charts** (§6): hotspot map, hourly profile, monthly trend,
  contributing factors + vehicle mix, top streets.

## Brief-vs-plan differences (plan wins — §12)

Eight items, all recorded in plan §12: (1) raw storage / no
exemption, (2) SQLite aggregates only, (3) borough-boundaries
fallback fixed, (4) window rule confirmed not hard-coded,
(5) Plotly scatter map library fixed, (6) no geometry libraries
needed, (7) 5 charts fixed, (8) TLC data explicitly not fetched.

## Known gaps / defects

- None blocking. Open numbers for the coder to record at build time
  (§3.3): exact row count, populated grid-cell count,
  `borough_geo.json` size / fallback outcome, fetch duration and
  any retries fired, dropped-row counts.

## Next role's first step (Coder)

Read `research_brief.md` (§1 exact query parameters, §3 metric
definitions, §5 synthetic fallback) together with `plan.md`
(§0 rules C1–C6, §3.4 data-commit decision, §4 frozen file tree,
§11 quality gates), then build the venv with the §14 pinned
versions and implement `src/data_pipeline.py` first — do not
re-search any endpoint or source.
