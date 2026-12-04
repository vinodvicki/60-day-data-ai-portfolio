# Checkpoint — Stage 1 Researcher (Day 27)

- **Stage:** 1 — Researcher
- **Day / project:** Day 27 — Education Inequality Dashboard (`day-27-education-inequality-dashboard`)
- **Date:** 2026-12-04 (America/Los_Angeles)

## Files changed

- `research_brief.md` — filled in from the scaffold placeholder (verified sources, endpoints, metric definitions, fallback parameters, planner handoff).
- `checkpoint-stage1-researcher.md` — this file.

## Gate result: PASS

One lean probe pass completed. All decisions are recorded in `research_brief.md` §1 and §5.

## Verified numbers (probe, 2026-12-04)

- Urban Institute Education Data Portal (`https://educationdata.urban.org/api/v1/`, **no key**): 8 probes, all HTTP 200 except the two noted below.
  - Districts CCD finance, CA 2020: count **2,153**, 10,535,701 bytes. CA 2021: count **0** (latest finance year is 2020).
  - Districts CCD enrolment grade-99, WY 2022: count **58**.
  - Districts SAIPE, WY 2022: count **48**.
  - Districts EDFacts grad-rates, WY 2019: count **393** rows (subgroup slices included).
  - Schools EDFacts grad-rates, WY 2019: count **665** rows.
  - Schools CCD directory, CA 2022: count **10,416** (10,000 page 1 + 416 page 2); WY 2023: count **367**.
- College Scorecard API (no key): **HTTP 403 `API_KEY_MISSING`** — needs a key Victor does not have; rejected as primary.
- Census API (no key): **HTTP 302 → missing_key.html**, header `X-DataWebAPI-KeyError: 1` — no-key path now closed; rejected as primary.
- Endpoint-name correction by test: `graduation-rates` → HTTP 404; correct name is `grad-rates` (HTTP 200).
- Totals recomputed: 10,416 = 10,000 + 416; synthetic fallback scope 6 × 40 × 5 = 1,200 district-years.

## Known gaps / defects

- None blocking. Two advisories for later roles (both in the brief): (a) the `?limit=` parameter is ignored and the default page is 10,000 rows — the coder must follow `next` pagination and column-filter every fetch, because one unfiltered state-year is ~10 MB; (b) NCES sentinel values (-1/-2/-9) and grad-rate suppression (null `grad_rate_midpt`) must be handled as missing.
- Day 26 untouched. Day 25 coverage mismatch not bundled in (per instructions).

## Next role's first step (Planner)

Fix the compact geography (recommended: 6 states × 2015–2019 district panel) and the exact file tree in `plan.md`, using the brief's §2 metric definitions and §6 handoff as the source of truth.
