# Checkpoint — Stage 1 Researcher (Day 47, 2026-12-24)

## What was produced
- `research_brief.md` in this folder (full verified brief per AGENTS.md
  researcher gate) and this checkpoint. No code, no plan.md, no data,
  nothing pushed to GitHub.

## Verified numbers / facts
- NYC DOHMH Socrata endpoint live, anonymous (no key):
  `https://data.cityofnewyork.us/resource/43nn-pn8j.json`
  ("DOHMH New York City Restaurant Inspection Results", daily updates).
  Metadata: `/api/views/43nn-pn8j` HTTP 200 (28 fields + 4 computed
  regions, names/types in brief §2).
- Grain = one row per violation citation (score/grade repeat per row).
  Whole table 296,020 rows, 31,514 distinct CAMIS, inspection_date
  1900-01-01 (4,164 sentinel never-inspected rows) → 2026-12-22,
  record_date max 2026-12-23. Rolling ~3-years-prior-to-most-recent,
  active-establishments-only: 2020 = 116 rows vs 2025 = 83,684 — no
  COVID/long-run trend is supportable.
- Design window Jan 2025–Nov 2026 (23 complete months): 174,133
  citation rows, 26,272 CAMIS; score present 95.2%, grade present
  50.2%, violation_code present 98.8%. Exact SoQL group-by aggregates
  (Layer A) + CAMIS-cluster sample `camis::number % 10 = 0`
  (17,684 rows / 2,637 CAMIS, single page) for inspection-grain
  grade/score/repeat/time-to-reinspection (Layer B). Est. ~0.35–0.6 MB
  gzipped slim CSV. `camis % 10` / `like` 400 — cast is required.
- Grade semantics verified from DOHMH explainer: 0–13 A, 14–27 B,
  28+ C, lower better; Cycle Initial ≥14 is scored-but-ungraded,
  re-inspection (typically ~1 month, ≥7 days) is graded; Z/P = Grade
  Pending (OATH hearing / re-opening), N = Not Yet Graded — pending
  states, not grades. Window row-grain grade: null 49.8%, A 56,783,
  B 10,086, C 7,005, N 8,582, Z 4,648, P 308 (citation rows, NOT
  graded inspections). Critical share of applicable citations 53.8%.
- Quirks counted: score max 214, 1,417 window rows score >100;
  grade↔score-band mismatches (post-adjudication score updates);
  score nulls structural (0% present for Administrative Miscellaneous,
  100% Cycle/Pre-permit 2024–25); duplicate (camis,date,type,code)
  groups exist (max size 2, one fully duplicated inspection);
  `boro='0'` 72 window rows; 141 violation codes, 90 cuisines.
- Licence: metadata licence null by design — NYC Local Law 11 of 2012
  §23-502(d) (no registration/licence/usage restrictions); attribute
  source + modifications. Rate limits: anonymous per-IP pool, 429 on
  throttle; optional `X-App-Token`; design needs <20 requests.
- Privacy: name/address/phone are public business data but NOT fetched
  or committed (no-ranking policy, brief §5); commit aggregates +
  slim CAMIS sample (boro/ZIP/cuisine only, no lat/long, no point
  mapping). CAMIS is re-identifiable via source — disclosed, accepted
  for repeat linkage.

## Known gaps / decisions for planner
- Caveat-first framing is mandatory: scores/grades are not a safety
  ranking; outcome-dependent re-inspection frequency, grade-pending
  censoring, rolling active-only coverage, citation-vs-inspection
  grain, and cuisine/borough confounds all defined in brief §6.
- Exact full-window inspection-grain grade mix is sample-based
  (validate sample shares vs Layer A, publish max diff, suppress
  sampled n<30); no population denominator verified.
- Official violation-code category taxonomy not verified (dictionary
  xlsx unopened) — label any code groupings as project groupings.

## Next role's first step
Planner: freeze window/queries/fields/metrics from `research_brief.md`
into `plan.md` with exact file tree, dashboard layout and success
checklist — do not re-search endpoints.
