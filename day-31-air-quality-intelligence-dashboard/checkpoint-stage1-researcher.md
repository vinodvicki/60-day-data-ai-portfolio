# Checkpoint — Stage 1: Researcher (Day 31)

- **Stage:** 1 — Researcher
- **Date:** 2026-12-08 (Tue, ~06:00 PST / 14:00 UTC)
- **Day folder:** `/home/hatch/workspace/goals/60-day-data-ai-portfolio/day-31-air-quality-intelligence-dashboard/`

## Files changed

- `research_brief.md` — created (replaced scaffold placeholder). Chosen source, verified endpoints, exact fields, rate limits, terms/attribution, fallback parameters, rejected sources with evidence.
- `checkpoint-stage1-researcher.md` — this file.

## Gate result: PASS

One lean probe pass completed. Primary source verified live with a full download
and parse — no blocker.

### Probe evidence summary

- **Chosen:** EPA AirData pre-generated daily files, keyless.
  `https://aqs.epa.gov/aqsweb/airdata/daily_88101_2024.zip` — HTTP 200,
  8,405,604 bytes, downloaded in full and parsed: **740,924 rows, 1,555
  site+POC combos, 53 states/territories, 2024-01-01 → 2024-12-31 (366 days)**.
  AQI populated on 398,048 rows (53.7%); `Observation Percent` = 100.0 on
  707,877 rows (95.6%). Sample row verified: Fairhope, AL, 2024-01-02,
  mean 8.41 µg/m³, 10/24 obs, max 20.7 µg/m³.
- 2023 ZIP (9,919,616 bytes) and 2025 ZIP (8,647,326 bytes) both HTTP 200
  (HEAD). Hourly 2024 ZIP exists (66 MB) — not used. Annual-conc-by-monitor
  2024 exists — optional site-selection aid only.
- California 2024 measured: 90,366 rows / 167 sites — subsetting to a fixed
  10–12 site list is required by the data-size rule.
- **Rejected with evidence:** OpenAQ v3 401 (key required), AirNow 401 (key
  required), EPA AQS API 400 (key required), NOAA CDO 400 (token required),
  Census API 302 to missing_key.html (key appears required). No accounts or
  keys were created.
- **Terms:** EPA AQS data is public domain; EPA citation format recorded in
  the brief (§3). No key, no secrets, no personal data.
- **Known gaps (non-blocking):** 2025 date coverage unmeasured (HEAD only);
  EPA server is slow (~11 s/request — pipeline needs ≥ 60 s timeouts);
  probe ZIP lived in /tmp only and is not part of the deliverable.

## Planner's first step

Read `research_brief.md` §1.2 and fix the site list (recommended: 10–12 named
sites, 2023–2024 window, reduced column set) and the file tree in `plan.md`,
keeping the analysis frame at ~8,000–9,000 rows so the committed subset CSV
stays under the 1 MB / 5 MB data-commit rule. Do not re-probe any source.
