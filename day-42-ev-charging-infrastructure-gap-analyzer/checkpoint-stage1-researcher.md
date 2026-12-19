# Checkpoint — Stage 1 Researcher (Day 42, 2026-12-19)

## What was produced
- `day-42-ev-charging-infrastructure-gap-analyzer/research_brief.md`
  (only file besides this checkpoint; folder created fresh, nothing
  else touched). No code/project files, by design.

## Verified numbers (small probes, 2026-12-19, no full fetch)
- **AFDC/NLR**: `developer.nrel.gov` empty reply (HTTP 000);
  **`developer.nlr.gov`** works with `DEMO_KEY`. WA public available
  ELEC: **3,263 stations / 9,223 ports**; all-access 3,513/10,283;
  planned 10; DC-fast subset 565 stations / 2,502 ports.
  `limit>200` → HTTP 422, so 17 CSV pages (page 1: HTTP 200, 70,791 B,
  200 rows, 76 cols, 0 blank open-date/lat; JSON page 672,702 B — use
  CSV). Headers `X-Ratelimit-Limit: 10`, `Remaining: 9` (not
  decrementing across probes; coder: sleep + 429 backoff + optional
  `NREL_API_KEY` env override). No kW in CSV (JSON `power_kw` often
  null) — capacity = ports by level. Bulk-download form and
  `v1/all.csv` (422) both unusable. Open-date series survivor-biased.
- **WA DOL county EV history** `3d5d-sdqb` (Socrata no key, ODbL):
  2017-01-31→2026-11-30, 39 WA counties after `state='WA'` filter
  (raw file has out-of-state rows); aggregated query = 4,641 rows;
  Nov 2026 county sum 296,925 EVs. State history `d886-d5q2`: 119
  rows, latest 305,661 (BEV 246,636 + PHEV 59,025) — ~2.9% above
  county sum, disclose, don't mix. End-of-series dip Oct→Nov 2026
  flagged. Vehicle-level `f6w7-q2d2` (305,661 rows) rejected:
  model year ≠ registration date.
- **WA OFM population** `2hia-rqet` (Public Domain): exact-county
  filter `jurisdiction=county||' County'` → 39 rows (trap:
  "Incorporated King County" double-count; bare `filter` = SoQL
  keyword HTTP 400). King pop_2026 2,424,700.
- **TIGERweb boundaries**: generalised WA county GeoJSON HTTP 200,
  30,989 B, 39 features — commit as-is; point-in-polygon + haversine
  from scratch (no geopandas/shapely in pins); nearest-county
  assignment within 5 km, flagged, for border/coastal misses.
- **Rejected with evidence**: Census ACS no-key → 302
  `missing_key.html` (twice); Overpass probes hung/timed out, plus
  volunteer-completeness bias; BNetzA legacy CSV URL 404; CA
  `data.ca.gov` catalog search empty; EIA key-required (Day 40);
  UK DfT assessed, not probed, no UK numbers claimed.

## Design decisions handed to planner
- Geography: Washington, 39 counties; chargers assigned by
  point-in-polygon so charger geography = denominator geography.
- Primary metric ports per 1,000 EVs (+ EV/port, DCFC ports per
  1,000 BEV, ports per 100k pop, EV share); shortfall vs median-county
  benchmark; priority = equal-weight percentile composite (shortfall,
  inverse coverage, 36-mo EV CAGR, inverse DCFC coverage), components
  published, <1,000-EV counties flagged.
- Time series: monthly WA EV total 119 pts, holdout train ≤2023-12 /
  test 2024-01→2026-11; naïve vs seasonal-naïve vs log-trend vs ridge
  (Fourier K=2); winner by WAPE pre-registered; 24-mo forecast →
  ports-needed-to-hold-ratio vs recent additions pace.
- Size: slim committed CSVs + 31 KB GeoJSON ≈1 MB total; raw AFDC
  pages cache-only/gitignored; `--offline` from committed data.
  Day 41 dependency pins verbatim, no new dependency.
- Fallbacks: DCFC-only scope → scatter/ZIP if boundaries fail →
  population-only denominator → labelled synthetic (seed 42) last.

## Known gaps
- Exact AFDC open-date completeness across all 17 pages, unassigned-
  station count, and county-vs-state EV reconciliation are the
  coder's to freeze at fetch time in `data_source.json`. DEMO_KEY
  rate-limit window undocumented in-probe (mitigated by backoff +
  cache + env-key override). No plan/code/push done (by design).

## Next role's first step
Planner: freeze file tree + §8 success checklist in `plan.md` from
the brief, explicitly confirming benchmark, composite weights,
holdout split, and committed-CSV layout.
