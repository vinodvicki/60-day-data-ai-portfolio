# Methods and caveats — Day 46 City Complaint Intelligence Dashboard

November 2026 cohort, status as of 2026-12-23. Source: NYC Open Data,
311 Service Requests from 2020 to Present (erm2-nwe9), accessed
2026-12-23; filtering/sampling described in `data/README.md`.

## Design in one paragraph

Exact SoQL aggregates over the full 332,631-request November 2026
cohort carry every volume/mix/backlog-share figure (no sampling
error). A deterministic 5% row sample (`unique_key % 20 = 0`,
n=16,621) carries distributions aggregates cannot give: response-time
percentiles, backlog age, grid cells. Every sample figure is labelled
"5% sample (n=…)" wherever it appears. The sample is deterministic and
reproducible, not a designed random sample; it was validated against
exact shares for agency, borough, status, channel and the top-10
complaint types (maximum absolute difference 0.363 pp, borough BRONX;
gate was escalate above 1.0 pp). No p-values are reported for a
deterministic sample.

## Metric definitions (exact formulas)

- **Complaint normalisation:** key = `upper(trim(complaint_type))`;
  display label = raw variant with the highest exact count (ties
  alphabetical). 180 raw types merge to 167 normalised types;
  `complaint_mapping.csv` publishes every raw → key → display row
  with exact counts (e.g. HEAT/HOT WATER 38,635 + Heat/Hot Water
  5,887 = 44,522). Literal ZIP values such as `N/A`/`n/a` are data,
  not missing values; only the empty string is null.
- **Shares (exact):** `group_count / 332,631`, or the agency/borough
  total for within-group shares (denominator stated). Borough
  `Unspecified` (350) and channel `UNKNOWN` (23,028) are kept as
  categories. Null ZIP (3,113 exact, 0.94%) is category `Unknown`,
  excluded from ZIP ranking.
- **Daily trend (exact):** created count per calendar date, 30 rows,
  share of cohort, 7-day trailing mean (min 1 day at the left edge).
- **Response time (sample):** `duration_days = (closed_date −
  created_date) / 86400` only where `status = 'Closed'` and
  `created_date ≤ closed_date ≤ fetch instant`. Excluded and counted
  in `data_quality.csv`: exact Closed-with-closed-before-created 371,
  Closed without `closed_date` 1, not-Closed with `closed_date`
  present 4,241 (status is authoritative, never treated as resolved),
  `closed_date` after fetch 0. Sample valid-closed n=14,796; median
  0.29 days, p90 8.74 days. Percentiles use linear interpolation
  (pandas/NumPy default). Mean is reference only.
- **Censoring:** "Response times cover only requests already Closed
  at 2026-12-23. Still-open requests — disproportionately the slow
  ones — have no response time yet, so median-among-closed flatters
  slow agencies. Read it beside % still open and backlog age."
- **Closure within t days (sample):** denominator is the full sampled
  group (open and invalid records count as not closed within t;
  invalid count disclosed per group). Overall: 54.2% within 1 day,
  67.9% within 3, 78.3% within 7, 83.7% within 14 (n=16,621).
  "1/3/7/14-day closure shares are descriptive benchmarks chosen for
  this dashboard, not NYC SLA targets. No official SLA was verified;
  `due_date` is populated for 0.29% of the cohort." The 30-day share
  (88.3%) uses only the subset created at or before 2026-11-23
  (sampled n=12,469), because 30 days is not fully observed for late
  November until 2026-12-30; it is never presented as full-cohort.
- **Backlog (exact + sample age):** not Closed at fetch (Open / In
  Progress / Assigned / Pending / Unspecified): 37,295 exact, 11.2% of
  cohort. Sample backlog age = fetch − created; overall sampled
  median 35.9 days (sampled backlog n=1,805). Age buckets ≤30 /
  31–45 / >45 days are anchored to the fetch lag (November ages at
  fetch run 23–52 days).
- **Spatial:** borough/ZIP counts exact; grid = 0.01° cells
  (≈1.1 km × 0.84 km) of sampled counts, cells with sampled count
  <5 suppressed (218 cells, 511 sampled requests), null coordinates
  excluded (241 sampled, 1.45%; 4,723 exact). "No population
  denominator is used. A high-count borough/ZIP/grid cell is not
  necessarily a high-rate one, and who reports to 311 (channel mix,
  reporting propensity) shapes the map." ×20 "≈ cohort scale" is an
  approximation only.
- **Suppression:** sample group statistics with sampled n < 30 are
  suppressed/flagged `n<30` (e.g. TLC response, valid-closed n=21;
  OTI/OOS/EDC throughout). Exact counts are still shown.
- **Agency fairness:** "Agencies handle different work. Compare mix,
  closure share, response and backlog age together — this is not a
  best/worst league table." NYPD closes parking/noise work in hours;
  DCWP consumer complaints show a sampled median of 30.3 days
  (valid-closed n=61) with 32.0% still open — different work, not a
  ranking.

## Caveats that travel with every figure

- **Seasonality:** "November is heating-season onset (HEAT/HOT WATER
  is the #2 complaint type). This cohort describes November, not a
  typical month or a year."
- **Scope:** only requests directable to an agency are in this
  dataset — not all 311 contacts. Channel mix (exact: ONLINE 55.4%,
  MOBILE 18.7%, PHONE 18.0%, UNKNOWN 6.9%, OTHER 1.0%) shapes who is
  counted.
- **Privacy:** no exact addresses fetched; coordinates rounded to
  3 dp before any write, mapped only as suppressed 0.01° cells; no
  row-level browsing in the dashboard (sample explorer shows
  aggregates only).
- **Timestamps/DST:** naive NYC wall-clock; DST ended 2026-11-01, so
  durations crossing fall-back are off by ≤1 h, negligible at day
  scale.
- **Drift/provenance:** "NYC corrects records over time; a re-fetch
  will not byte-match the committed cache. Provenance is the fetch
  timestamp, queries and row counts in `data/data_source.json`;
  `--offline` reproduces every processed figure from the cache."
- **Data-quality definition note:** the exact closed-before-created
  count (371) is defined for `status = 'Closed'` records, matching
  the response-validity classes; it is not directly comparable to a
  count over all statuses.
