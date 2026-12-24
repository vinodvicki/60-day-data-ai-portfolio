# Research Brief — Day 47: Restaurant Food Safety Inspection Analytics

Role 1 (Researcher), verified 2026-12-24 (one lean probe pass; metadata,
counts, group-by aggregates and a 5-row slim sample only — no bulk fetch).
Later roles: copy these endpoints/params, do not re-search.

Roadmap scope: review repeat violations and inspection trends while
avoiding unsupported safety rankings. Deliverable: inspection trend
dashboard and repeat-issue summary. Phase 4 Government & Public Services;
skills: public data APIs, GIS, dashboards, KPI analysis.

**Headline caveat (must appear on the dashboard, not buried):** an
inspection score/grade is a point-in-time sanitary-inspection result for
one visit, under a system that re-inspects worse performers sooner and
more often. This project describes inspection-system patterns in
aggregate. It does **not** rank individual restaurants by safety, does
not estimate foodborne-illness risk, and must never publish a
"worst restaurants" list.

## 1. Verified source

| Item | Verified value |
|---|---|
| Dataset | "DOHMH New York City Restaurant Inspection Results", NYC Open Data, attribution Department of Health and Mental Hygiene (DOHMH), category Health |
| Dataset ID | `43nn-pn8j` (verified live, not assumed) |
| Resource endpoint | `https://data.cityofnewyork.us/resource/43nn-pn8j.json` |
| Metadata endpoint | `https://data.cityofnewyork.us/api/views/43nn-pn8j` (HTTP 200) |
| Total rows (probe 2026-12-24) | 296,020 violation-grain rows; 31,514 distinct `camis` |
| Coverage | `inspection_date` 1900-01-01 (sentinel, see §6) → 2026-12-22; `record_date` max 2026-12-23T06:00:18; metadata `rowsUpdatedAt` = 2026-12-23T23:07:36Z |
| Update frequency | Daily (metadata custom fields: Automation = Yes, Update Frequency = Daily, Date Made Public 7/10/2015) |
| Auth | **No key required** — every probe below was anonymous HTTP 200. Optional free Socrata app token via `X-App-Token` header (env var only, never hard-coded) |
| Rate limits | Same Socrata platform as Day 46 (verified there): anonymous requests share a per-IP throttle pool, HTTP 429 when throttled; app-token requests get their own pool (~1,000 req/rolling hour as safe planning number). This design needs <20 requests total, so anonymous is fine |
| Licence / terms | Metadata `license` field is **null** — expected, not an omission: NYC Local Law 11 of 2012 (Admin Code §23-502(d)) requires public datasets be available without registration, licence requirement or usage restrictions; re-publishers may be required to identify source, version and modifications; City gives no warranty of completeness/accuracy (NYC Open Data Technical Standards Manual, https://cityofnewyork.github.io/opendatatsm/publicpolicies.html). Action: attribute "Source: NYC Open Data, DOHMH New York City Restaurant Inspection Results (43nn-pn8j), accessed <date>; window/sampling/filtering described in data/README.md" |
| Attachments in metadata | `RestaurantInspectionDataDictionary_09242018.xlsx`, `About_NYC_Restaurant_Inspection_Data_on_NYC_OpenData_050222.docx` (not opened in this pass; field meanings below are from metadata column descriptions + dataset description + DOHMH grading explainer) |

### What the dataset actually is (dataset description, verified)

- **Grain = one row per violation citation**, not per inspection: "When
  an inspection results in more than one violation, values for associated
  fields are repeated for each additional violation record." Score,
  grade, action etc. repeat on every violation row of an inspection.
  Any count of rows is a count of *citations*, never of inspections or
  restaurants, unless explicitly deduplicated (§4, §6).
- **Rolling, active-only window:** "every sustained or not yet
  adjudicated violation citation from every full or special program
  inspection conducted **up to three years prior to the most recent
  inspection** for restaurants and college cafeterias **in an active
  status** on the RECORD DATE". Restaurants that closed / went inactive
  drop out entirely, history included. Consequences: (a) this is not a
  complete historical archive — long-run and COVID-era trend analysis is
  **not supported** (probe: 2019 = 440 rows, 2020 = 116, 2021 = 161,
  2022 = 4,661, vs 2025 = 83,684 — the early remnants are survivorship
  artefacts, not inspection volume); (b) even within 2024–2026, earlier
  months are progressively under-counted as establishments exit, so a
  rising monthly count is partly a coverage artefact (§6).
- Establishments are uniquely identified by `camis` (record ID, static
  per restaurant permit) — repeat-violation linkage is identifiable.
- Includes permit applicants not yet inspected (`inspection_date` =
  1900-01-01) and inspections with no violations (single row, coded via
  `action`).
- "contains some illogical values that could be a result of data entry
  or transfer errors. Data may also be missing." — data-quality counts
  are part of the deliverable, not an afterthought.
- Same source as DOHMH's Restaurant Grading website.

### SoQL parameters (verified live in probes)

`$select`, `$where`, `$group`, `$order`, `$limit`, `count(distinct x)`,
`date_extract_y(...)`, `date_trunc_ym(...)` all work. Gotchas:

- **Default `$limit` is 1,000**, SODA 2.x page cap **50,000** — always
  set `$limit` explicitly and assert returned rows == a preceding
  `count(*)` for the same `$where` (Day 46 rule).
- **`camis` is text**: `camis % 10 = 0` and `camis like '%0'` both
  return HTTP 400 type-mismatch. The working deterministic-sample
  predicate is **`camis::number % 10 = 0`** (verified, §3).
- Null fields are omitted from JSON rows entirely (observed: `grade` /
  `grade_date` absent on ungraded rows). Build records against a fixed
  schema list, never from the first row's keys.
- Dates are naive `calendar_date` values at midnight
  (`2025-11-25T00:00:00.000`), no timezone suffix, no time-of-day.
  Durations are whole days only.

## 2. Fields (actual names/types from metadata, 2026-12-24)

`camis` text (10-digit permit ID; cast to number for modulo) · `dba`
text (business name) · `boro` text · `building` text · `street` text ·
`zipcode` text · `phone` text · `cuisine_description` text (optional,
owner/manager-provided) · `inspection_date` calendar_date · `action`
text · `violation_code` text · `violation_description` text ·
`critical_flag` text (`Critical` / `Not Critical` / `Not Applicable`) ·
`score` number · `grade` text (`A`/`B`/`C`/`N`/`Z`/`P`, often null) ·
`grade_date` calendar_date · `record_date` calendar_date ·
`inspection_type` text (program / type combination) · `latitude`
number · `longitude` number · `community_board` text ·
`council_district` text · `census_tract` text · `bin` text · `bbl` text ·
`nta` text · `location` point · plus 4 `:@computed_region_*` numbers
(ignore).

Note `boro` values in data are names (`Manhattan`, `Queens`, `Brooklyn`,
`Bronx`, `Staten Island`) plus a junk value `'0'` (269 rows overall;
72 in the analysis window), despite the column description listing
numeric codes 1–5. Keep `'0'` as its own "Unknown (coded 0)" category;
never silently drop or remap it.

## 3. Probe evidence (2026-12-24, anonymous, all HTTP 200 unless noted)

Base: `https://data.cityofnewyork.us/resource/43nn-pn8j.json`
(URL-encoded in flight; shown decoded).

1. Whole table: 296,020 rows, 31,514 distinct `camis`,
   `inspection_date` 1900-01-01 → 2026-12-22, `record_date` max
   2026-12-23. Rows with `inspection_date = 1900-01-01`: **4,164**
   (permit applicants never inspected; their `inspection_type` and
   `action` are null — exactly the null counts in those group-bys).
2. Rows / distinct `camis` by inspection year: 2019: 440/126;
   2020: 116/34; 2021: 161/46; 2022: 4,661/1,283; 2023: 31,986/8,366;
   2024: 74,148/16,760; 2025: 83,684/17,355; 2026 (to Dec 22):
   95,914/20,104. Monthly rows Jan 2024 ≈ 4,972 rising to
   Sep 2026 = 9,502, Dec 2026 (partial, to 22nd) = 5,465 — trend is
   confounded by the rolling active-only coverage (§6), it is **not**
   evidence inspections doubled.
3. **Analysis window** `2025-01-01 ≤ inspection_date < 2026-12-01`
   (23 complete months; Dec 2026 incomplete at probe): **174,133**
   violation rows, **26,272** distinct `camis`; `score` present
   165,731 (95.2%), `grade` present 87,412 (50.2%), `violation_code`
   present 171,959 (98.8%).
4. Deterministic CAMIS-cluster sample, same window:
   `camis::number % 10 = 0` → **17,684 rows, 2,637 distinct camis**
   (10.2% of rows, 10.0% of establishments);
   `% 5 = 0` → 35,534 rows, 5,298 camis. Modulo on CAMIS keeps **all**
   rows of sampled establishments, preserving repeat-violation and
   time-to-reinspection linkage (unlike row-level sampling, which would
   destroy it). Single page: 17,684 < 50,000 cap.
5. Grade (violation-row grain, window): null 86,721 (49.8%); A 56,783;
   B 10,086; C 7,005; N 8,582; Z 4,648; P 308. **These are citation-row
   counts, not graded-inspection counts** — an inspection with 8
   violations contributes 8 rows. Grade distribution must be computed
   at inspection grain (§4B/§6).
6. Critical flag (window): Critical 91,984; Not Critical 78,926;
   Not Applicable 3,223. Critical share of applicable citations =
   91,984 / 170,910 = 53.8%.
7. Inspection types (whole table, 36 non-null values). Dominant:
   Cycle Inspection / Initial 157,600; Cycle / Re-inspection 58,242;
   Pre-permit (Operational) / Initial 39,633; Pre-permit (Operational)
   / Re-inspection 10,263; Administrative Miscellaneous / Initial
   9,571; then a long tail (Pre-permit Non-operational, Reopening,
   Compliance, Inter-Agency Task Force, Smoke-Free Air Act, Calorie
   Posting, Trans Fat, Sodium Warning, Accelerated Inspection
   Program…). In 2024–25, `score` is present on 100% of Cycle and
   Pre-permit rows but **0% of Administrative Miscellaneous** rows
   (score nulls are structural, not random); `grade` present on
   37.6% of Cycle Initial rows vs 96.1% of Cycle Re-inspection rows
   (the two-chances-at-an-A rule, §6).
8. Action (2024–25): "Violations were cited…" 149,099;
   "Establishment Closed by DOHMH…" 5,628; "No violations were
   recorded…" 1,499; "Establishment re-opened…" 838;
   "Establishment re-closed…" 768. Closure rows ≠ closure events
   (repeated per violation row).
9. Borough (window, rows / distinct camis): Manhattan 64,155/10,361;
   Queens 45,804/5,943; Brooklyn 42,783/6,713; Bronx 16,378/2,287;
   Staten Island 4,941/951; `'0'` 72/17. (Distinct-camis by borough
   sums slightly above the window total — a CAMIS can appear under
   more than one borough value over time; coder must check and disclose
   rather than force a partition.)
10. Violations: 141 distinct codes, 90 distinct cuisines, 253 distinct
    ZIPs (whole table). Top codes 2025 (rows): 10F Not Critical 11,836
    (non-food-contact surface/equipment not clean/sealed…); 08A Not
    Critical 6,858 (harborage/conditions conducive to pests); 10B Not
    Critical 5,549 (back-flow/drainage/sewage); 02G **Critical** 5,541
    (cold TCS food above 41 °F); 06C Critical 5,528 (food/supplies not
    protected from contamination); 06D Critical 5,073 (food-contact
    surface not properly washed/rinsed/sanitised); 02B Critical 4,536
    (hot TCS food below 140 °F); 04L Critical 3,920 (evidence of mice);
    04N Critical 2,909 (filth flies); 04A Critical 2,252 (no Food
    Protection Certificate). A code's critical flag is essentially
    fixed per code (06C: 5,528 Critical vs 13 other in the grouped
    probe — coder verifies code→flag consistency and reports
    exceptions, does not assume it).
11. Score quirks: since 2023, min 0, **max 214**, row-grain mean 25.6
    (meaningless as a headline — row grain + type mix). Window rows
    with score > 100: 1,417. Grade↔score band mismatches exist at row
    grain (2025+: grade B rows span score 7–34, grade C rows 0–108,
    grade N rows up to 214) because **scores are updated after
    adjudication** (metadata: "Scores are updated based on adjudication
    results") while the issued grade can lag. Count and disclose
    mismatches; never "correct" grade from score or vice versa.
12. Duplicates: grouping 2024–25 by
    (camis, inspection_date, inspection_type, violation_code), the
    maximum group size is 2, and the top groups are all one CAMIS on
    one date with every code duplicated (a duplicated inspection).
    Exact duplicate-row handling must be defined (§6); do not assume
    the key is unique.
13. Cuisine is owner-provided and noisy: 90 values incl. `Other`
    (1,802 window rows) and `Not Listed/Not Applicable` (34). Top 2025:
    American 11,830; Chinese 9,034; Coffee/Tea 5,944; Pizza 4,850;
    Latin American 4,775 (row grain — reflects establishment counts ×
    inspection frequency × violations per inspection, not risk).

## 4. Recommended design (ONE concrete design)

**Window:** `2025-01-01 ≤ inspection_date < 2026-12-01` — 23 complete
months, recent enough that rolling-window/active-only truncation is
mildest, long enough for repeat-violation and re-inspection intervals.
Label everything "inspections dated Jan 2025–Nov 2026, extract as of
<fetch date>, active establishments only". December 2026 is excluded
(incomplete); 1900-01-01 sentinel rows are excluded by the window and
counted separately in the data-quality panel. No COVID-era or
pre-2024 trend claims — the source cannot support them (§1).

Two layers, same endpoint (Day 46 pattern):

**A. Exact aggregate tables (full 174,133-row window, SoQL group-by).**
Small CSVs, exact counts, no sampling error — these carry headline
volume / mix / citation findings. Each query: `$where=<window>`,
explicit `$limit=50000`, `$order` on group keys; assert group counts
sum to the window `count(*)` (174,133 at probe; re-count at fetch —
daily updates and adjudication will drift it slightly; record fetch
timestamp + `record_date` max in `data_source.json`).

- A1 monthly: `date_trunc_ym(inspection_date)`, rows, `count(distinct camis)`
- A2 `boro` × rows / distinct camis; A3 `boro × critical_flag`
- A4 `inspection_type` × rows / `count(score)` / `count(grade)`
- A5 `grade` × rows (labelled citation-row grain, for reconciliation
  only — not the grade distribution)
- A6 `critical_flag` × rows; A7 `action` × rows
- A8 `violation_code × critical_flag` × rows (≤ ~282 rows) +
  code→description lookup (`$group=violation_code,violation_description,critical_flag`;
  if a code has >1 description/flag, keep all rows and flag it)
- A9 `cuisine_description` × rows / distinct camis (90 rows)
- A10 `zipcode` × rows / distinct camis (≤253 rows; counts only, no
  rates without a denominator — §6)
- A11 month × `critical_flag`; A12 month × `inspection_type` (top
  types; collapse tail <1% into "Other inspection types" in display,
  keep full table in CSV)

**B. Row-level CAMIS-cluster sample for inspection-grain analysis**
(grade/score distribution, repeat violations, time-to-reinspection,
closures as events — things citation-row aggregates cannot give):

```
$where=inspection_date >= '2025-01-01T00:00:00'
       AND inspection_date < '2026-12-01T00:00:00'
       AND camis::number % 10 = 0
$order=inspection_date ASC, camis ASC, inspection_type ASC, violation_code ASC
$limit=50000        (single page; expected 17,684 rows / 2,637 camis at
                     probe time — re-count at fetch, assert equality)
$select=<slim list in §5>
```

- Size estimate: slim CSV ≈ 110–140 B/row → ~2.0–2.5 MB raw,
  **~0.35–0.6 MB gzipped** (`nyc_restaurant_inspections_sample.csv.gz`)
  — inside <1 MB/file and <5 MB/day-folder; aggregates add <0.3 MB.
  (Estimate; coder verifies actual size and reports it. If gzip
  exceeds 1 MB, drop `zipcode`/`grade_date` from the committed sample
  before shrinking the sample — do not shrink silently.)
- Representativeness: modulo on CAMIS is deterministic/reproducible and
  was 10.0% of establishments at probe. It is **not** a designed random
  sample — coder validates sample shares vs Layer-A exact shares
  (borough, inspection_type, critical_flag, cuisine top-10) and
  publishes the max absolute difference; expect <1 pp. Suppress/flag
  sample-based stats for groups with sampled inspections < 30
  (cuisine/borough cells especially).
- Inspection-grain derivation (in pipeline, documented): one inspection
  = distinct (`camis`, `inspection_date`, `inspection_type`); assert
  `score`/`grade`/`action`/`boro`/`cuisine` are constant within the
  group, count and report violations of that assertion instead of
  silently taking `first`. Assign `source_row` = sequential index in
  the `$order` above before any filtering, so every committed row is
  traceable to fetch order (null `violation_code` sorts as returned;
  record the rule).
- Fallback if API is down at coder time: labelled synthetic data per
  portfolio rule (`*_synthetic.json`, git-ignored, `synthetic: true`,
  seed 42) — last resort only; API was healthy and keyless at probe.
  Do not switch city/dataset silently; report a blocker with evidence.

## 5. Fields: fetch / commit / exclude (privacy)

Restaurant name/address/phone are public business data (published by
DOHMH itself for consumer use), so committing them would be lawful
under Local Law 11. **Policy decision: do not commit them anyway.**
The analysis needs none of them; a committed name+address+score table
is exactly the raw material for the unsupported safety ranking this
project refuses to build, and it goes stale/misleading as grades are
adjudicated. Aggregates + a slim CAMIS-keyed sample carry every planned
metric. Note honestly in `data/README.md`: `camis` is a public permit
ID and is re-identifiable via the source dataset — the sample is
pseudonymous, not anonymous; that is accepted because repeat-violation
linkage is the core analysis and the source is public by law.

Fetch and commit (row-level sample): `camis`, `boro`, `zipcode`,
`cuisine_description`, `inspection_date`, `inspection_type`, `action`
(mapped in-pipeline to a short `action_category` —
`violations_cited` / `closed_by_dohmh` / `no_violations` / `reopened` /
`reclosed` / `other` — with the mapping table committed; raw long text
not committed), `violation_code`, `critical_flag`, `score`, `grade`,
`grade_date`. Violation descriptions only via the A8 lookup table.

Never fetch: `dba` (name), `building`, `street`, `phone`, `latitude`,
`longitude`, `location`, `bin`, `bbl`, `nta`, `census_tract`,
`community_board`, `council_district`, `record_date` per-row (record
only its max in `data_source.json`), `:@computed_region_*`.
GIS element is borough/ZIP-level choropleth-style aggregation only —
no point mapping of individual establishments.

## 6. Metric definitions, semantics, quirks, caveats

### Grade/score semantics (DOHMH grading explainer, verified)

Sources: DOHMH "How We Score and Grade" / restaurant-grading FAQ
(https://www.nyc.gov/assets/doh/downloads/pdf/rii/restaurant-grading-faq.pdf)
and OATH restaurant-owner information
(https://www.nyc.gov/assets/oath/downloads/pdf/Small-Business-DOHMH.pdf).

- Score = sum of violation points for that inspection; **lower is
  better**. Bands: **0–13 = A, 14–27 = B, 28+ = C**.
- **Two chances at an A per cycle:** a Cycle *Initial* inspection
  scoring 0–13 earns an A immediately; scoring ≥14 it is **scored but
  ungraded** (grade null in data) and the restaurant is re-inspected
  unannounced, typically within about a month (no sooner than 7 days).
  The *Re-inspection* is the graded one (A/B/C). So grade-null Cycle
  Initial rows are mostly "≥14, awaiting re-inspection", **not**
  missing data — and the graded pool is selected: B/C grades can only
  come from re-inspections, A grades from either. Never pool initial
  and re-inspection scores/grades without labelling the mix.
- B/C at re-inspection → restaurant receives both the grade card and a
  **Grade Pending** card, may post either until its OATH hearing.
  In data: `Z` = Grade Pending, `P` = Grade Pending issued on
  re-opening after a closure-resulting initial inspection,
  `N` = Not Yet Graded (metadata column description). Z/P/N are
  **pending states, not grades** — report them as their own categories,
  never merged into B/C or dropped. Recent inspections are
  disproportionately Z/N/null (right-censoring of grade outcomes):
  grade-mix trend must show the pending share per month alongside
  A/B/C, or restrict graded-mix claims to months with mature follow-up
  and say so.
- **Inspection frequency is outcome-dependent:** better scores → next
  cycle in ~11–13 months; worse cycle scores → next cycle sooner
  (months, not a year), plus compliance/monitoring visits for very
  poor performers. Any per-restaurant or per-group average over
  inspections therefore over-weights poor performers and bad periods.
  State this wherever inspection-grain averages appear.
- Scores in the extract are **post-adjudication** values and change
  over time; a re-fetch will not byte-match. Provenance = fetch
  timestamp + query params + row counts.

### Metric definitions (exact; planner freezes these)

- **Inspection volume trend:** Layer-A monthly citation rows + distinct
  CAMIS (exact), plus sample monthly inspection count (labelled
  sample, n=2,637 establishments). Caveat on chart: rising counts
  partly reflect rolling active-only coverage and outcome-dependent
  re-inspection, not necessarily more restaurants or worse conditions.
- **Grade distribution:** sample, inspection grain, denominator =
  inspections with grade ∈ {A,B,C} in the slice; always report
  Z/P/N/null counts beside it. Split by inspection_type group
  (Cycle Initial / Cycle Re-inspection / Pre-permit / Other) — pooled
  grade mix is a mix artefact. Monthly grade mix only with pending
  share shown (censoring).
- **Score distribution:** sample, inspection grain, only where score
  non-null (Administrative Miscellaneous etc. excluded by construction,
  count disclosed); median + IQR + band shares (0–13/14–27/28+,
  labelled "score band", not grade, for ungraded inspections), split
  Cycle Initial vs Cycle Re-inspection. No mean-score headline
  (right-skew, max 214); if a mean is shown, pair with median.
- **Critical-violation share:** two versions, never conflated:
  (a) citation grain, exact: Critical / (Critical + Not Critical),
  Not Applicable excluded and counted (window: 53.8%);
  (b) inspection grain, sample: share of inspections with ≥1 Critical
  citation, denominator = inspections with ≥1 citation row.
- **Repeat violations:** sample only. A repeat = same `camis` + same
  `violation_code` cited in ≥2 **distinct inspections** in window.
  Report: (i) share of establishments with ≥2 inspections that have
  ≥1 repeat code; (ii) repeat rate per code = establishments with the
  code in ≥2 inspections / establishments with the code in ≥1
  inspection, only for codes with ≥30 sampled establishments;
  (iii) top repeat codes by that rate with denominators shown.
  Caveats: window-truncated (a code cited in Dec 2024 + Feb 2025
  looks non-repeat), more inspections = more chances to repeat
  (report repeats stratified by inspection count, or per-inspection
  repeat-citation share), and a repeat citation is an inspector
  observation, not proof the condition persisted continuously.
- **Time to re-inspection:** sample. For Cycle Initial inspections
  scoring ≥14, days to the next Cycle Re-inspection for the same CAMIS.
  Report median/IQR and share re-inspected within 30/60 days, computed
  only on initials with full follow-up inside the window (initial
  ≤ 2026-10-01 for 60-day share; ≤ 2026-11-01 for 30-day), denominator
  stated; initials with no re-inspection found are counted and
  labelled censored/closed/left-window, never assumed compliant.
  Also descriptive: days from an A-earning initial to next Cycle
  Initial (next-cycle interval), same censoring discipline.
- **Borough / cuisine breakdowns:** counts **and** rates with explicit
  denominators — citations per distinct CAMIS (exact, Layer A),
  critical share (exact), sample inspection-grain grade mix / median
  score with sampled-n shown and n<30 suppressed. No per-capita rates
  (no population denominator verified; restaurant counts per borough
  are the exposure, and cuisine mix / inspection-frequency confound
  borough comparisons — Manhattan's citation volume reflects 10,361
  establishments, not worse kitchens). Cuisine is owner-provided,
  90 noisy values; collapse to top-12 + Other for display, keep full
  table in CSV.
- **Closures:** sample inspection-grain count/share of inspections with
  `action_category = closed_by_dohmh` (and re-opened/re-closed),
  by month and inspection type. Exact Layer-A action row counts are
  reconciliation only. A closure is an enforcement event at a visit,
  not a permanent shutdown; do not label establishments "closed
  restaurants".
- **Data-quality panel (required):** 1900-01-01 rows (4,164 at probe,
  whole table), score-null share by inspection type, grade-null/Z/P/N
  shares, grade↔score-band mismatch count, duplicate
  (camis,date,type,code) groups, `boro='0'` rows, violation_code-null
  rows (no-violation inspections), CAMIS appearing under >1 borough.

### Other quirks

- No-violation inspections are single rows with `violation_code` null
  and `critical_flag` = Not Applicable (window NA = 3,223 rows vs
  code-null = 2,174 — NA also occurs on some cited rows; coder
  cross-tabulates, does not assume 1:1).
- Same CAMIS + same date can carry multiple inspection types (e.g.
  Cycle + Smoke-Free Air Act) — inspection key must include type.
- `grade_date` can differ from `inspection_date` (adjudication);
  grade timing analysis uses `inspection_date`, with lag disclosed if
  `grade_date` is used at all.
- Seasonal inspection scheduling (monthly volume swings, e.g. Dec 2025
  spike 8,983 rows vs Feb 2025 5,385) confounds month-to-month
  comparisons; prefer 3-month rolling views for trend claims and say
  why.

## 7. Gaps / not verified

- Data-dictionary xlsx / "About" docx attachments not opened; full
  allowable-value lists for `inspection_type` (36 observed) and
  violation-code catalogue (141 observed) taken from live group-bys,
  sufficient for planned metrics. If planner wants official code
  category groupings (e.g. 02xx temperature, 04xx pest/certificate),
  that taxonomy is **not** verified here — derive display groupings
  from descriptions and label them as project groupings, or verify
  from the dictionary first.
- Exact inspection-grain counts for the full window (number of
  inspections, exact grade mix) are not obtainable from a single
  group-by count; they come from the CAMIS sample with validation
  against Layer A. Sampling error on sample shares must be reported
  (simple binomial SE on establishment-level shares as a floor;
  cluster structure noted).
- No population / establishment-universe denominator beyond distinct
  CAMIS in-window (inactive establishments are absent by design, so
  even CAMIS counts are "active and inspected in window", not "all
  NYC restaurants").
- Whether CAMIS modulo correlates with borough/cuisine (permit-number
  assignment eras) — mitigated by the sample-vs-exact share validation
  in §4B; if max diff >1 pp, planner/coder must disclose and consider
  `% 10 = 0` alternatives before proceeding, not silently proceed.
- Adjudication lag distribution (grade_date − inspection_date) not
  probed; only needed if planner adds grade-timing analysis.

## 8. Next role (planner) first step

Freeze in `plan.md`: the Jan 2025–Nov 2026 window + Layer A/B queries
above verbatim, the §5 field list and no-name/no-address commit policy,
metric definitions incl. grade-pending/censoring/selection-bias
labelling and the no-safety-ranking rule, exact file tree,
charts/dashboard layout, and the §8 success checklist (incl.
sample-share validation, inspection-grain assertion counts, size
limits, privacy field audit).
