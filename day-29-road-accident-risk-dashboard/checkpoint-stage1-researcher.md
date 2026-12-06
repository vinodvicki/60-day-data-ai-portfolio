# Checkpoint — Stage 1: Researcher (Day 29)

- **Stage:** 1 of 6 — Researcher
- **Day:** 29 — Road Accident Risk Dashboard
- **Date:** 2026-12-06
- **Gate result:** PASS — research brief complete and verified by live probe.

## Files changed

- `research_brief.md` — placeholder scaffold replaced with the verified brief (primary + secondary sources, exact query parameters, metric definitions, licence/attribution, synthetic fallback, caveats, verification status).
- `checkpoint-stage1-researcher.md` — this file.

## Verified numbers (all probed live 2026-12-06, no full fetch)

- Primary source: NYC Open Data, Motor Vehicle Collisions – Crashes, dataset `h9gi-nx95`, endpoint `https://data.cityofnewyork.us/resource/h9gi-nx95.json` — metadata API **HTTP 200**; **no API key/token needed**.
- Total rows: **2,310,425**; date coverage **2012-07-01 → 2026-12-02**; 29 columns, all needed columns confirmed present; one sample row verified.
- Recommended analysis window: **2025-12-03 → 2026-12-02 (most recent 12 months), 84,509 rows**; paged fetch = 85 pages of 1,000.
- Missing lat/lon in window: **594 / 84,509 (0.70%)** — excluded from map only.
- Secondary source: Borough Boundaries, dataset `gthc-hcne` — **HTTP 200**, 5 rows, fields `borocode`, `boroname`, `the_geom` (MultiPolygon). Wrong id `7t3b-ywvw` confirmed **HTTP 404** — do not use.
- Metric definitions fixed in the brief (§3): temporal counts, severity + pedestrian/cyclist/motorist splits, grid-cell hotspot rule (z ≥ 2, ≥ 5 crashes per cell), top streets/factors/vehicles, borough comparison.
- Synthetic fallback fixed in the brief (§5): seed 42, 5,000 rows, same schema, stated value ranges.

## Known gaps / defects

- None blocking. One caveat recorded in the brief (§6): Socrata intermittently returns transient `{"message":"Service unavailable"}` (3 of ~10 probe queries; identical query succeeded on retry). Coder must implement retry-with-backoff (up to 3 attempts) and only then fall back to synthetic.
- Data lag ~4 days at probe time (latest crash_date 2026-12-02). Coder must re-check `max(crash_date)` at build time and shift the 12-month window if newer data exists.

## Next role's first step (Planner)

Read `research_brief.md` (§1 query parameters, §3 metric definitions, §5 fallback) and the roadmap Day 29 entry, then write `plan.md` — do not re-search any endpoint or source; everything needed is in the brief.
