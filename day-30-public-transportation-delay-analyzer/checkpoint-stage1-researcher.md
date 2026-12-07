# Checkpoint — Stage 1: Researcher (Day 30)

- **Stage:** 1 — Researcher
- **Day:** 30 — Public Transportation Delay Analyzer
- **Date:** 2026-12-07

## Files changed

- `research_brief.md` — overwritten (scaffold stub → full verified brief, 15 KB).

## Gate result: PASS — verification pass done, brief complete

- **Source chosen:** MBTA V3 API (`https://api-v3.mbta.com`), keyless, Boston subway/light rail.
- **Why:** the roadmap's suggested NYC TLC trip records are taxi/FHV data with no
  route, stop, or scheduled time — they cannot support delay quantification
  (evidence in brief §0/§1.3). NYC Open Data has no MTA performance dataset with
  scheduled vs actual times. MBTA V3 was verified live: predictions + schedules
  join to give `delay = predicted − scheduled` per route/stop/time-of-day.
- **Key numbers:** all probed endpoints HTTP 200 keyless; rate limit 20 req/min
  (confirmed in MBTA docs and live `x-ratelimit-limit: 20` header); one probe call
  returned 100 predictions across 8 subway routes, 87 with a joined schedule;
  sample delays −2.9…+0.5 min. Expected analysis frame ~1,500–4,000 rows from
  3 snapshots. No archive exists — snapshot-only, morning EST coverage, labelled
  as such.
- **Caveats:** snapshot-only data (no multi-day history), so no trained delay
  forecast is supportable — descriptive scorecard only, naive baseline at most.
  Bus routes excluded by scope decision (170 routes would blow the keyless budget).
  Full-snapshot row count is an estimate; the coder measures it on fetch.

## Next role's first step (Planner)

Read `research_brief.md` §1.2 and §2, then write `plan.md`: fix the reliability
score formula (candidate in §2), the 3-snapshot fetch plan, and the SQL + GIS
deliverables. Do not re-probe endpoints — they are verified once, in the brief.
