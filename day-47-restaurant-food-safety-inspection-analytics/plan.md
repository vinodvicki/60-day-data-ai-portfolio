# Day 47 — Restaurant Food Safety Inspection Analytics: Build Plan

Role 2 (Planner), 2026-12-24. Source of truth for the coder: this plan
plus `research_brief.md` (frozen design; endpoints/params copied, never
re-searched). Where plan and brief differ, this plan wins and the
difference is listed in §9. Build **only** the files in §5 — no clutter.

Roadmap scope: review repeat violations and inspection trends while
avoiding unsupported safety rankings. Deliverable: **inspection trend
dashboard + repeat-issue summary**. Phase 4 Government & Public
Services; skills: public data APIs, GIS (borough/ZIP aggregation only,
§9.1), dashboards, KPI analysis. No ML model, no population rates, no
individual-restaurant ranking of any kind.

**Headline caveat (dashboard banner, README top, insights top — never
buried):** an inspection score/grade is a point-in-time
sanitary-inspection result for one visit, under a system that
re-inspects worse performers sooner and more often. This project
describes inspection-system patterns in aggregate. It does **not**
rank individual restaurants by safety, does not estimate
foodborne-illness risk, and must never publish a "worst restaurants"
list, a safest/worst borough or cuisine league table, or any
name/address-level output.

## 1. Problem, audience, research questions

Audience: a public-health / city-operations reader (DOHMH-adjacent
analyst, civic data reader, restaurant operator in aggregate) asking
how inspection volume and outcomes moved over Jan 2025–Nov 2026, which
violations recur, how quickly poor initial inspections get
re-inspected, and where volume sits — with grain, selection and
censoring made impossible to miss.

Window (frozen): inspections dated **2025-01-01 ≤ `inspection_date` <
2026-12-01** — 23 complete months, extract as of the coder's fetch
timestamp, **active establishments only** (rolling ~3-year,
active-only source; §10). December 2026 is incomplete and excluded;
1900-01-01 sentinel rows (permit applicants never inspected) are
excluded by the window and counted in the data-quality panel. No
COVID-era or pre-2024 trend claims — the source cannot support them
(brief §1: 2020 = 116 rows vs 2025 = 83,684, survivorship artefact).
Every figure is labelled "inspections dated Jan 2025–Nov 2026, extract
as of <fetch date>, active establishments only".

- **Q1 (trend/mix):** How did monthly citation volume, distinct
  establishments inspected, and inspection-type mix move across the
  23 months? (Exact Layer A; sample inspection counts labelled.)
- **Q2 (grades/scores):** What do grade and score distributions look
  like at **inspection grain**, split Cycle Initial vs Cycle
  Re-inspection, with Grade Pending (Z/P), Not Yet Graded (N) and
  ungraded shares shown beside A/B/C? (Sample.)
- **Q3 (critical violations):** What share of citations is Critical
  (exact, citation grain) and what share of inspections carries ≥1
  Critical citation (sample, inspection grain) — never conflated —
  and which violation codes dominate volume? (Exact + sample.)
- **Q4 (repeats):** How often does the same establishment get cited
  for the same code in ≥2 distinct inspections, overall, stratified
  by inspection count, and per code (denominators shown)? (Sample;
  the repeat-issue summary deliverable.)
- **Q5 (follow-up/closures):** For Cycle Initial inspections scoring
  ≥14, how long until the paired Cycle Re-inspection (median/IQR,
  within-30/60-day shares on full-follow-up subsets, censored count),
  and how frequent are DOHMH closure / re-opening / re-closure
  actions at inspection grain? (Sample.)
- **Q6 (place/cuisine):** How do borough, ZIP and cuisine compare on
  counts **and** per-CAMIS rates with explicit denominators
  (citations per distinct CAMIS, critical share, sample median score
  / grade mix with n shown, n<30 suppressed)? Counts ≠ rates; no
  safety league table. (Exact + sample.)

Comparison rule: boroughs/cuisines are compared on volume, per-CAMIS
rates, critical share and sample score/grade mix **together**, sorted
by volume by default — never sorted or labelled best/worst on score
or grade. Cuisine mix, establishment size and outcome-dependent
inspection frequency confound every such comparison (§10).

## 2. Data design (frozen from brief §4–§5)

Source: `https://data.cityofnewyork.us/resource/43nn-pn8j.json`
("DOHMH New York City Restaurant Inspection Results", dataset
`43nn-pn8j`), anonymous, no key (optional `X-App-Token` from env var
`SOCRATA_APP_TOKEN` only, never hard-coded). Attribution everywhere:
"Source: NYC Open Data, DOHMH New York City Restaurant Inspection
Results (43nn-pn8j), accessed <fetch date>; window/sampling/filtering
described in data/README.md" (NYC Local Law 11 of 2012; metadata
licence is null by design).

**Grain warning (applies to every number):** one source row = one
violation citation. Score/grade/action repeat on every citation row
of an inspection. A row count is a citation count, never an
inspection or restaurant count, unless explicitly deduplicated (§4).

Two layers, same endpoint, same window `$where`:
`inspection_date >= '2025-01-01T00:00:00' AND inspection_date < '2026-12-01T00:00:00'`

- **Layer A — exact SoQL aggregates** over the full window (174,133
  citation rows, 26,272 distinct CAMIS at 2026-12-24 probe; re-count
  at fetch — daily updates/adjudication drift it slightly, recorded).
  Headline volume/mix/citation findings come from here; no sampling
  error.
- **Layer B — deterministic CAMIS-cluster sample** for
  inspection-grain analysis (grade/score distribution, repeats,
  time-to-reinspection, closure events): window `$where` plus
  `AND camis::number % 10 = 0` (cast required — `camis % 10` and
  `like` return HTTP 400), `$order=inspection_date ASC, camis ASC,
  inspection_type ASC, violation_code ASC`, `$limit=50000` (single
  page; 17,684 rows / 2,637 CAMIS at probe = 10.2% of rows, 10.0% of
  establishments). Modulo on CAMIS keeps **all** rows of sampled
  establishments, preserving repeat/re-inspection linkage. Every
  sample-derived figure is labelled "10% CAMIS-cluster sample
  (n=… establishments / … inspections)" wherever it appears. It is
  deterministic and reproducible, **not** a designed random sample
  (§4 validation).

Fields fetched/committed for Layer B (allowlist, exhaustive):
`camis`, `boro`, `zipcode`, `cuisine_description`, `inspection_date`,
`inspection_type`, `action` (fetched, mapped in memory to
`action_category` before any file/log write — raw long text is
**not** committed in the sample; §4), `violation_code`,
`critical_flag`, `score`, `grade`, `grade_date`, plus derived
`source_row` (sequential index in fetch `$order`, assigned before any
filtering/mapping; committed so every row is traceable to fetch
order). Violation descriptions only via the Layer A lookup table.

Never fetched (privacy/no-ranking allowlist, enforced by test, §7):
`dba` (name), `building`, `street`, `phone`, `latitude`, `longitude`,
`location`, `bin`, `bbl`, `nta`, `census_tract`, `community_board`,
`council_district`, per-row `record_date` (only its max is recorded
in `data_source.json`), `:@computed_region_*`. Name/address/phone are
public business data, but are not fetched or committed anyway: the
analysis needs none of them and a committed name+address+score table
is exactly the raw material for the unsupported safety ranking this
project refuses to build. Spatial analysis at borough/ZIP level
only; no point mapping, no row-level (CAMIS-level) browsing in the
dashboard. `camis` is committed (public permit ID, re-identifiable
via the source — pseudonymous, not anonymous; disclosed in
`data/README.md`; accepted because repeat linkage is the core
analysis).

Null handling: Socrata omits null fields from JSON rows — build
records against the fixed allowlist schema, never from the first
row's keys. Dates are naive `calendar_date` at midnight, no
timezone, no time-of-day; durations are whole days only. `camis` is
kept as text end-to-end (modulo validated via `int(camis) % 10 == 0`
in-pipeline).

## 3. Pipeline spec (`src/data_pipeline.py`)

CLI: default = live fetch + build processed; `--offline` = rebuild
processed from committed raw cache, **no network**, byte-identical
processed output, does not touch `data_source.json` (Day 45/46
precedent). Determinism pins: stable sorts (`kind="mergesort"`) on
every output with `source_row` as the final tie-break for sample
rows, floats at fixed 6 dp in processed CSVs, gzip `mtime=0`, JSON
`sort_keys=True`, single-threaded code path only (no
multiprocessing/joblib/parallel groupby), no dict-order or
`PYTHONHASHSEED` dependence.

Live fetch = **18 distinct requests** (<20 budget; retries on
429/5xx, max 3 with backoff, do not add new query shapes). Every
query sets `$limit=50000` explicitly (default 1,000 silently
truncates) and `$order` on its group keys. Queries 1–14 and 17–18
share the §2 window `$where`; 15–16 are whole-table provenance counts.

| # | Query | Raw output |
|---|---|---|
| 1 | `count(*)` rows + `count(distinct camis)` | (assertion + `data_source.json`) |
| 2 | A1 `date_trunc_ym(inspection_date)` month, rows, distinct camis | `data/raw/monthly_counts.csv` |
| 3 | A2 `$group=boro` rows, distinct camis | `data/raw/borough_counts.csv` |
| 4 | A3 `$group=boro,critical_flag` rows | `data/raw/borough_critical.csv` |
| 5 | A4 `$group=inspection_type` rows, `count(score)`, `count(grade)` | `data/raw/inspection_type_counts.csv` |
| 6 | A5 `$group=grade` rows (citation-row grain, reconciliation only) | `data/raw/grade_row_counts.csv` |
| 7 | A6 `$group=critical_flag` rows | `data/raw/critical_flag_counts.csv` |
| 8 | A7 `$group=action` rows | `data/raw/action_counts.csv` |
| 9 | A8 `$group=violation_code,critical_flag` rows | `data/raw/violation_code_counts.csv` |
| 10 | A8b `$group=violation_code,violation_description,critical_flag` rows (lookup; keep all rows if a code has >1 description/flag, flag it) | `data/raw/violation_lookup.csv` |
| 11 | A9 `$group=cuisine_description` rows, distinct camis | `data/raw/cuisine_counts.csv` |
| 12 | A10 `$group=zipcode` rows, distinct camis | `data/raw/zip_counts.csv` |
| 13 | A11 month × `critical_flag` rows | `data/raw/month_critical.csv` |
| 14 | A12 month × `inspection_type` rows (full table; tail <1% collapsed to "Other inspection types" in display only) | `data/raw/month_inspection_type.csv` |
| 15 | whole-table `count(*)` where `inspection_date = '1900-01-01T00:00:00'` (sentinel) | (data-quality panel + `data_source.json`) |
| 16 | whole-table `max(record_date)` | (`data_source.json` only) |
| 17 | sample `count(*)` + `count(distinct camis)` (modulo `$where`) | (assertion) |
| 18 | sample rows, slim `$select` (§2) | `data/raw/nyc_restaurant_inspections_sample.csv.gz` |

Derived, no extra requests: overall critical/grade/action totals are
sums of the Layer A tables; score-present total = sum of A4
`count(score)`, grade-present = sum of A4 `count(grade)`.

Assertions (fail loudly, write nothing partial):
- Each Layer A group-by (queries 2–14) row-count column sums
  **exactly** to query 1's window row count (null groups included —
  e.g. null grade, null violation_code, null cuisine, null ZIP are
  rows in the group-by, not dropped). Distinct-CAMIS columns do
  **not** sum to the window distinct total (a CAMIS can appear under
  >1 borough/cuisine over time) — assert borough distinct sum ≥
  window distinct and disclose the excess in `data_quality.csv`,
  never force a partition.
- Sample rows fetched == query 17 count; sample row share and
  establishment share of the window each in [9%, 11%] (probe 10.2% /
  10.0%); every `int(camis) % 10 == 0`; all `inspection_date` inside
  the window; `source_row` is exactly `0..n-1` in fetch order.
- Sample columns == allowlist + `action_category` + `source_row`
  exactly; no excluded field present in any `$select` or output
  schema; `camis`/`zipcode` kept as text.
- Size budget: every committed data file <1 MB, `data/` total <5 MB
  (sample est. 0.35–0.6 MB gzipped, aggregates <0.3 MB — coder
  verifies and reports actuals). **Only** pre-authorised deviation:
  if the sample gzip exceeds 1 MB, drop `grade_date`, then `zipcode`,
  from the **committed** sample (still fetched; recorded as
  fetched-not-committed in `data_source.json`) before touching the
  sample fraction — never shrink the sample silently; if it still
  exceeds 1 MB, stop and report to the orchestrator.
- `.gitignore` must not exclude any part of `data/` (Day 1 lesson d);
  it mirrors Day 46 exactly. Synthetic fallback is a last resort
  only if the API is down: `*_synthetic.json` git-ignored,
  `synthetic: true`, seed 42, and a blocker report — never switch
  city/dataset silently. (That pattern is **not** added to
  `.gitignore` unless the fallback actually triggers; if it does,
  note the change.)

`data/data_source.json` fields: `dataset`, `dataset_id`
(`43nn-pn8j`), `endpoint`, `attribution`, `window` (bounds + label),
`fetched_at_utc`, `record_date_max`, `sentinel_1900_rows`,
`window_rows`, `window_distinct_camis`, `sample_rule`,
`sample_rows`, `sample_distinct_camis`, `sample_row_share`,
`sample_establishment_share`, `queries` (the 18 query parameter sets
verbatim), `fields_fetched`, `fields_committed`,
`fields_excluded_privacy`, `synthetic: false`, `licence_note`,
`known_drift_note` (scores are post-adjudication and change over
time; a re-fetch will not byte-match). Offline mode reads it, never
rewrites it.

Environment (Day 46 precedent): **per-day `.venv`**, created by the
coder — hardlink-copy the Day 46 venv (`cp -al`) or
`python3.12 -m venv .venv` + install pins — then verify imports and
exact versions before building. Pins verbatim Day 46, in both
`requirements.txt` and `src/requirements.txt`: `pandas==3.1.1
numpy==2.5.5 matplotlib==3.11.2 plotly==7.1.0 streamlit==1.67.0
requests==2.34.2 pytest==9.2.0 pytest-cov==7.1.0 jupyter==1.1.1
nbformat==5.11.1 scikit-learn==1.9.1 scipy==1.18.1`
(scikit-learn/scipy unused — no ML — kept for pin consistency, noted
in README; `requests` is used for the Socrata fetch). Dev tools in
the venv: ruff 0.17.4, black 26.10.1, mypy 2.4.1. `pyproject.toml`
mirrors Day 46 (ruff/black line-length 88, pytest testpaths, coverage
source `src`, mypy strict-by-default `disallow_untyped_defs`; mypy
run from inside the day folder as `python -m mypy src tests`).
Tester works in the coder's venv and provisions nothing — missing
venv = "blocked: no venv" (AGENTS.md).

## 4. Metric definitions (exact formulas)

Notation: window rows N and distinct CAMIS C from query 1 at fetch.
"Exact" = Layer A full window (citation-row grain unless stated);
"sample" = Layer B CAMIS-cluster sample. Suppression: any
sample-based group statistic whose denominator n < 30 is
suppressed/flagged `n<30` (value withheld, n still shown). Every
published share states its denominator in the same table/chart/
sentence. No mean-score headline (right-skew, max 214 at probe); a
mean, if shown at all, is paired with the median.

**Inspection-grain derivation (sample, in `metrics.py`).** One
inspection = distinct (`camis`, `inspection_date`,
`inspection_type`) — type is in the key because the same CAMIS+date
can carry multiple types (e.g. Cycle + Smoke-Free Air Act).
`inspection_type_group` mapping (pure function, tested):
`Cycle Inspection / Initial` → `cycle_initial`;
`Cycle Inspection / Re-inspection` → `cycle_reinspection`;
`Pre-permit … / Initial` → `prepermit_initial`;
`Pre-permit … / Re-inspection` → `prepermit_reinspection`
(prefix `Pre-permit` + suffix match, exact strings vary);
everything else (incl. Administrative Miscellaneous, Reopening,
Compliance, Smoke-Free Air Act, null type) → `other`.
Within an inspection group, `score`/`grade`/`action_category`/
`boro`/`cuisine_description`/`zipcode`/`grade_date` should be
constant: count groups with >1 distinct non-null value per field
into `data_quality.csv`; on conflict take the most frequent value,
ties broken by smallest value (lexicographic; numeric for score),
set `has_field_conflict=true` on the inspection row — never silently
`first`. Derived per inspection: `n_citation_rows` (rows with
non-null `violation_code`), `n_distinct_codes`, `n_critical_rows`,
`has_critical` (≥1 Critical coded row), `is_no_violation`
(`n_citation_rows == 0`). A code-null row coexisting with coded rows
in one inspection is counted in `data_quality.csv` (no-violation
inspections are normally a single code-null / Not Applicable row;
window NA rows 3,223 vs code-null rows 2,174 at probe — cross-tab
reported, 1:1 never assumed).

**Duplicate citation rows.** A duplicate group = (`camis`,
`inspection_date`, `inspection_type`, `violation_code`) with non-null
code and count >1 (probe: max group size 2, one fully duplicated
inspection). Duplicates are **kept as published** in raw and in all
headline metrics so sample reconciles with exact Layer A; repeat
logic uses distinct inspections so a within-inspection duplicate
cannot create a repeat. Duplicate-group count and extra-row count go
to `data_quality.csv` with the inflation note (§9.2).

**Action mapping** (prefix rules, applied in this order, in memory
before writing the sample): `Violations were cited…` →
`violations_cited`; `Establishment Closed by DOHMH…` →
`closed_by_dohmh`; `No violations were recorded…` → `no_violations`;
`Establishment re-opened…` → `reopened`; `Establishment re-closed…`
→ `reclosed`; anything else incl. null → `other` (null-action count
in `data_quality.csv`). `processed/action_mapping.csv` publishes
rule → category → exact Layer A row count (from A7 raw strings) →
sample inspection count.

**Category hygiene.** `boro = '0'` (72 window rows at probe) is kept
as its own category, display label `Unknown (coded 0)` — never
dropped or remapped. Null `boro`/`cuisine_description`/`zipcode`
become `Unknown (null)` in processed output (ZIP null excluded from
ZIP ranking, count footnoted). Cuisine display grouping: top 12 by
exact citation rows + `Other cuisines` (full ~90-value table kept in
`cuisine_summary.csv` with a `display_group` column; cuisine is
owner-provided and noisy — `Other` / `Not Listed/Not Applicable`
kept as recorded). Violation codes are shown individually with the
A8b description; no official code-category taxonomy is claimed
(§9.7); code→critical-flag consistency is verified from A8/A8b and
exceptions reported (probe: 06C 5,528 Critical vs 13 other), never
assumed. Unexpected `grade` values (outside A/B/C/Z/P/N/null) are
kept as their own row in `grade_distribution.csv` and counted in
`data_quality.csv`.

- **Volume trend (exact + sample):** monthly citation rows and
  distinct CAMIS (exact, A1; 23 months zero-filled Jan 2025–Nov
  2026 in processed), citations per distinct CAMIS per month
  (rows / distinct CAMIS that month — a within-month ratio, CAMIS
  repeat across months), 3-month trailing mean of rows (min 1 month
  at the left edge, labelled; seasonal scheduling confounds
  month-to-month reads, brief §6). Sample monthly inspection count
  published alongside, labelled sample. Caveat on chart: rising
  counts partly reflect rolling active-only coverage and
  outcome-dependent re-inspection, not necessarily more restaurants
  or worse conditions. Inspection-type mix: exact rows by type (A4,
  A12) with `count(score)`/`count(grade)` presence shares
  (denominator = rows of that type; score nulls are structural —
  0% present for Administrative Miscellaneous vs 100% Cycle/Pre-permit
  at probe, never treated as missing-at-random).
- **Grade distribution (sample, inspection grain):** by
  `inspection_type_group` and overall: counts of A/B/C/Z/P/N/null
  (plus any unexpected value), denominator for A/B/C shares =
  inspections with grade ∈ {A,B,C} in the slice; Z/P/N/null counts
  and their share of **all** inspections in the slice always beside
  it. Z = Grade Pending, P = Grade Pending on re-opening, N = Not
  Yet Graded — pending states, not grades; never merged into B/C or
  dropped. Pooled grade mix is a mix artefact (B/C can only come
  from re-inspections; A from either — two-chances-at-an-A rule) and
  is labelled as such wherever the overall row appears. Monthly
  grade mix (`monthly_grade_mix.csv`) shows A/B/C shares (denominator
  = graded that month) **and** pending+ungraded share (denominator =
  all sample inspections that month) — recent months are
  right-censored (disproportionately Z/N/null); no graded-mix trend
  claim without the pending share beside it.
- **Score distribution (sample, inspection grain):** only where
  score non-null (excluded count disclosed per slice); median, IQR
  (p25/p75, linear interpolation, pandas default — state it), and
  score-band shares 0–13 / 14–27 / 28+ (denominator = scored
  inspections with score ≥ 0 in the slice; negative scores, if any,
  counted as invalid in `data_quality.csv` and excluded from band
  denominator), split `cycle_initial` vs `cycle_reinspection`
  headline, other groups in table. Bands are labelled "score band",
  not grade, for ungraded inspections (a Cycle Initial ≥14 is scored
  but ungraded, awaiting re-inspection — grade-null there is mostly
  "≥14, pending re-inspection", not missing data). Grade↔score-band
  mismatches (post-adjudication score updates; probe: grade B rows
  span score 7–34) are counted in `data_quality.csv`; grade is never
  "corrected" from score or vice versa.
- **Critical-violation share (two versions, never conflated):**
  (a) citation grain, exact: `Critical / (Critical + Not Critical)`
  from A6 (window 53.8% at probe), Not Applicable excluded from the
  denominator and counted beside it; monthly version from A11,
  borough version from A3, same denominator rule.
  (b) inspection grain, sample: share of inspections with
  `has_critical`, denominator = inspections with ≥1 coded citation
  row (`n_citation_rows ≥ 1`), overall and by type group.
  `critical_summary.csv` carries a `grain` column (`citation_exact` /
  `inspection_sample`) so the two can never be silently averaged.
  Top violation codes: exact rows/share of N by code (A8 summed over
  flags), modal critical flag, description from A8b.
- **Repeat violations (sample only; repeat-issue summary).** A
  repeat = same `camis` + same `violation_code` cited in ≥2
  **distinct inspections** in window. Scopes: `all_types` (primary)
  and `cycle_only` (cycle_initial + cycle_reinspection inspections
  only), both in `repeat_summary.csv`. Report:
  (i) share of establishments with ≥2 inspections (in scope) that
  have ≥1 repeat code — denominator = sampled establishments with
  ≥2 inspections in scope;
  (ii) the same stratified by inspection count **2 / 3 / 4+**
  (denominator = establishments in the stratum; more inspections =
  more chances to repeat, so the pooled share is never quoted
  without the strata);
  (iii) repeat-citation share = coded citation rows whose
  camis+code appears in ≥2 distinct inspections / all coded citation
  rows in scope;
  (iv) per code (`repeat_by_code.csv`): repeat rate =
  establishments with the code in ≥2 inspections / establishments
  with the code in ≥1 inspection, only for codes with denominator
  ≥30 sampled establishments (codes below threshold listed with
  denominator and `n<30` flag, rate withheld), with exact Layer A
  citation count for the code as context.
  Establishment-level shares carry a simple binomial SE
  `sqrt(p(1−p)/n)` labelled "SE floor (ignores cluster/modulo
  design)"; no p-values. Caveats verbatim (§10): window-truncated
  (Dec 2024 + Feb 2025 looks non-repeat), inspection-count
  confounding, repeat citation ≠ condition persisted continuously.
- **Time to re-inspection (sample).** Index event: `cycle_initial`
  inspection with score ≥14 (score non-null). Paired outcome: first
  `cycle_reinspection` for the same CAMIS with date **strictly
  after** the initial and **before** that CAMIS's next
  `cycle_initial` (if a next initial comes first, no paired
  re-inspection); same-day re-inspections are not paired and are
  counted in `data_quality.csv`. Days = whole-day difference.
  Full-follow-up subsets (window ends 2026-11-30): within-60-day
  share on initials dated ≤ 2026-10-01, within-30-day share on
  initials dated ≤ 2026-11-01 — denominator = initials in the
  subset, numerator = paired re-inspection within ≤60 / ≤30 days.
  Median/IQR days computed on the ≤2026-10-01 subset's observed
  pairs (denominator = observed pairs, stated); initials in that
  subset with no paired re-inspection by 2026-11-30 are counted and
  labelled censored/closed/left-window — never assumed compliant.
  An all-window observed-pairs row is included labelled
  "observed only, recent initials under-observed". Descriptive
  companion: A-earning initial (score 0–13) → next `cycle_initial`
  interval: share with next initial within 365 days on the
  full-follow-up subset initials ≤ 2025-11-30 (denominator = that
  subset), median/IQR among observed pairs in that subset, censored
  count — labelled outcome-dependent scheduling (~11–13 months after
  good scores, sooner after poor; §10). `reinspection_intervals.csv`
  carries one row per (cohort, subset) with every denominator.
- **Borough / cuisine / ZIP (exact + sample).** Exact: citation
  rows, distinct CAMIS, citations per distinct CAMIS (rows /
  distinct CAMIS in group — group CAMIS overlap disclosed, §3),
  critical share (A3 denominator rule; cuisine critical share from
  sample citation rows only if exact cross-tab unavailable — label
  grain; primary cuisine table is exact rows/CAMIS + sample
  inspection metrics). ZIP: exact rows + distinct CAMIS counts
  only, no rates without a denominator beyond CAMIS, null ZIP as
  `Unknown (null)` excluded from ranking. Sample per borough/cuisine
  display group: inspection n, median score for `cycle_initial` and
  `cycle_reinspection` separately (each n<30-suppressed on its own
  scored denominator), A share of graded inspections (denominator =
  A/B/C inspections in group, shown), pending+ungraded share
  (denominator = all sample inspections in group). No per-capita
  rates (no population denominator verified; distinct CAMIS is
  "active and inspected in window", not "all NYC restaurants").
  Manhattan's citation volume reflects 10,361 establishments at
  probe, not worse kitchens — counts beside every rate.
- **Closures (sample, inspection grain).** Count and share of
  inspections with `action_category` in {`closed_by_dohmh`,
  `reclosed`, `reopened`} by month and by type group, denominator =
  all sample inspections in the slice (n<30 suppression on share).
  Exact Layer A action row counts (A7) are reconciliation only —
  closure rows ≠ closure events. A closure is an enforcement event
  at a visit, not a permanent shutdown; establishments are never
  labelled "closed restaurants".
- **Data-quality panel (required, `data_quality.csv`):** sentinel
  1900-01-01 rows (whole table, query 15); score-null and grade-null
  shares by inspection type (exact, A4); grade Z/P/N shares (sample
  inspection grain + exact row grain labelled); grade↔score-band
  mismatch count (sample inspections, graded A/B/C whose band
  disagrees); duplicate (camis,date,type,code) groups + extra rows
  (sample); within-inspection field-conflict counts per field
  (sample); `boro='0'` rows (exact A2 + sample); violation_code-null
  rows and Not Applicable rows and their cross-tab (exact A8/A6 +
  sample); CAMIS under >1 borough (sample count + exact distinct-sum
  excess); code→flag/description inconsistency count (A8b); null
  action / null cuisine / null ZIP counts (exact); score >100 rows
  (sample count; exact not queried — labelled sample); same-day
  initial/re-inspection pairs; negative scores. Each row: metric,
  value, denominator, grain/layer label.
- **Sample-vs-exact validation (mandatory, published):** citation-row
  shares, sample vs exact, for borough, `inspection_type` (all
  types), `critical_flag`, and cuisine top-10 (by exact rows);
  per-group difference (pp) and the **maximum absolute difference**
  in `sample_validation.csv`, README and insights. Expect <1 pp;
  if max >1.0 pp, stop and report to the orchestrator before
  publishing sample-based findings (possible CAMIS-modulo bias —
  brief §7). Descriptive comparison only; no p-value theatre on a
  deterministic sample.

## 5. File tree (exact, mirrors Day 46)

```
day-47-restaurant-food-safety-inspection-analytics/
├── README.md  LICENSE  pyproject.toml  requirements.txt
├── .gitignore  .pre-commit-config.yaml
├── research_brief.md  plan.md  test_report.md  publisher_handoff.md
├── checkpoint-stage1-researcher.md … checkpoint-stage5-optimizer.md
├── data/
│   ├── README.md  data_source.json
│   ├── raw/ monthly_counts.csv  borough_counts.csv
│   │        borough_critical.csv  inspection_type_counts.csv
│   │        grade_row_counts.csv  critical_flag_counts.csv
│   │        action_counts.csv  violation_code_counts.csv
│   │        violation_lookup.csv  cuisine_counts.csv
│   │        zip_counts.csv  month_critical.csv
│   │        month_inspection_type.csv
│   │        nyc_restaurant_inspections_sample.csv.gz
│   └── processed/ monthly_trend.csv  inspection_type_summary.csv
│       grade_distribution.csv  score_distribution.csv
│       monthly_grade_mix.csv  critical_summary.csv
│       violation_summary.csv  repeat_summary.csv
│       repeat_by_code.csv  reinspection_intervals.csv
│       borough_summary.csv  cuisine_summary.csv  zip_summary.csv
│       closures_summary.csv  sample_validation.csv
│       data_quality.csv  action_mapping.csv
│       inspections_sample.csv.gz
├── docs/methods_and_caveats.md
├── notebooks/analysis.ipynb (executed, 0 errors)
├── outputs/insights_summary.md
├── outputs/charts/01_monthly_trend.png
│   02_grade_score_by_inspection_type.png
│   03_critical_violations.png 04_repeat_violations.png
│   05_reinspection_and_closures.png        (exactly 5)
├── screenshots/dashboard.png (real Streamlit capture, <1 MB)
├── src/__init__.py  data_pipeline.py  metrics.py
│   make_charts.py  app.py  requirements.txt
└── tests/conftest.py  test_metrics.py  test_pipeline.py
    test_offline.py  test_make_charts.py  test_smoke.py
```

70 files in the final tree (excluding `.venv`/caches). Per-file
responsibilities:

- `src/data_pipeline.py`: SoQL query builders (18 queries, §3), live
  fetch with assertions, action mapping before sample write, raw
  writing, processed-CSV building (via `metrics.py`),
  `data_source.json`, CLI default/`--offline`.
- `src/metrics.py`: pure functions — type-group and action mapping,
  inspection-grain derivation + conflict counting, grade/score/
  critical/repeat/re-inspection/closure/borough/cuisine metrics with
  §4 denominators, n<30 suppression, sample-vs-exact validation. No
  I/O, no network; this is the unit-test surface.
- `src/make_charts.py`: exactly 5 charts (§6) from processed CSVs only.
- `src/app.py`: Streamlit dashboard (§6) from processed CSVs only; no
  network, no CAMIS-level row display.
- Processed CSVs: `monthly_trend` = exact monthly rows/CAMIS/
  citations-per-CAMIS/3-month mean + sample monthly inspections;
  `inspection_type_summary` = exact type rows + score/grade presence;
  `grade_distribution` / `score_distribution` / `monthly_grade_mix`
  = sample inspection grain (§4); `critical_summary` = both grains,
  `grain` column; `violation_summary` = exact per-code volume +
  modal flag + description; `repeat_summary` = scopes × strata;
  `repeat_by_code` = per-code repeat rates with denominators;
  `reinspection_intervals` = cohort × subset rows, all denominators;
  `borough_summary` / `cuisine_summary` / `zip_summary` = exact +
  sample group metrics (cuisine full table + `display_group`);
  `closures_summary` = sample by month × type group;
  `inspections_sample.csv.gz` = derived inspection-grain sample (one
  row per inspection: camis, date, type, type group, boro, cuisine,
  zipcode, score, grade, grade_date, action_category,
  n_citation_rows, n_distinct_codes, n_critical_rows, has_critical,
  is_no_violation, has_field_conflict) for dashboard aggregation and
  notebook use — aggregated only in the app, never displayed as rows
  (§9.5); if it exceeds 1 MB, drop `zipcode`/`grade_date` columns,
  report it, never shrink the sample.
- `notebooks/analysis.ipynb`: executed, 0 errors, root resolved from
  the notebook's own location (`_find_root()` checking for
  `data/processed/monthly_trend.csv`; Day 1 lesson e) — never
  `Path.cwd()` alone. Sections mirror Q1–Q6 + validation + caveats.
- `README.md` (Day 46 shape): title; no-ranking / selection /
  censoring / coverage banner **before** any metric; dashboard
  screenshot; Data (source, window, two layers, sample rule, privacy
  exclusions, sizes); Headline findings (exact vs sample labelled,
  counts beside shares, denominators stated); Charts (5, embedded);
  Methods in brief; How to run (venv, pipeline, `--offline`, app,
  tests); Limitations (§10); License. `data/README.md`: provenance,
  queries, field allowlist/exclusions, pseudonymity note,
  regeneration. `outputs/insights_summary.md`: Q1–Q6 answers (the
  repeat-issue summary is Q4) with exact/sample labels and
  denominators. `docs/methods_and_caveats.md`: full metric
  definitions, grade semantics, selection/censoring, dedup/conflict
  rules, validation, privacy, drift.

## 6. Charts (exactly 5) and dashboard

Charts (matplotlib, processed CSVs only; every chart titled with
window + fetch date + exact/sample layer; denominators labelled on
the chart; counts annotated; share axes start at 0, no truncated
axes without a break mark; legible at README width):

1. `01_monthly_trend.png` — Q1, **exact**. Two stacked panels, shared
   month axis (Jan 2025–Nov 2026): citation rows (bars) + 3-month
   trailing mean (line); distinct CAMIS inspected (line). Caption:
   rolling active-only coverage + outcome-dependent re-inspection
   confound the rise; December 2026 excluded (incomplete).
2. `02_grade_score_by_inspection_type.png` — Q2, **sample inspection
   grain**. Panel A: 100% stacked grade mix (A/B/C/Z/P/N/null) by
   type group, denominator = all sample inspections in group, n
   labelled. Panel B: score-band shares (0–13 / 14–27 / 28+) for
   Cycle Initial vs Cycle Re-inspection, denominator = scored
   inspections, n + median labelled. Caption: two-chances-at-an-A —
   B/C only from re-inspections; Z/P/N are pending, not grades.
3. `03_critical_violations.png` — Q3, **exact citation grain**.
   Panel A: monthly critical share line, denominator = Critical +
   Not Critical citations that month (Not Applicable excluded,
   counted in caption). Panel B: top 10 violation codes by exact
   citation rows, horizontal bars coloured Critical / Not Critical
   (modal flag), count + share of N annotated, code + truncated
   description labels. Caption: citation grain — an inspection with
   8 violations contributes 8 rows; inspection-grain critical share
   is in the dashboard/insights, not this chart.
4. `04_repeat_violations.png` — Q4, **sample**. Panel A: repeat
   share by inspection-count stratum (2 / 3 / 4+, all-types scope),
   bars with establishment denominators annotated. Panel B: top 10
   codes by repeat rate (denominator ≥30 sampled establishments),
   rate bars with denominators annotated. Caption: window-truncated;
   more inspections = more chances to repeat; repeat citation ≠
   condition persisted.
5. `05_reinspection_and_closures.png` — Q5, **sample**. Panel A:
   time-to-re-inspection distribution (bins ≤7 / 8–14 / 15–30 /
   31–60 / 61–90 / 91+ days) for observed pairs in the
   ≤2026-10-01 full-follow-up subset, share of observed pairs,
   within-30/60-day shares + censored count annotated with subset
   denominator. Panel B: monthly closure-action inspections
   (stacked counts: closed / re-closed / re-opened), denominator =
   sample inspections that month in caption. Caption: closure =
   enforcement event at a visit, not permanent shutdown.

Borough/cuisine/ZIP visuals are dashboard/notebook only — the 5 PNGs
cover trend, grades/scores, critical violations, repeats, and
follow-up/closures (the roadmap deliverable themes).

Dashboard (`src/app.py`, Plotly + Streamlit, processed only):
(1) banner: window, fetch date, active-only coverage, exact-vs-sample
legend, and the no-ranking / outcome-dependent re-inspection /
grade-pending censoring / counts≠rates caveats before any number;
(2) KPI cards: window citation rows (exact), distinct CAMIS (exact),
sample establishments/inspections, critical share of applicable
citations (exact, denominator shown), repeat share among
establishments with ≥2 inspections (sample, denominator shown),
median days to re-inspection (sample, subset labelled);
(3) Trend: monthly rows/CAMIS + type mix (exact), sample monthly
inspections;
(4) Grades & scores: grade mix by type group with pending shares,
score bands + median/IQR initial vs re-inspection, monthly grade mix
with pending share (sample);
(5) Violations & repeats: critical share both grains (labelled,
never averaged), top codes (exact), repeat strata + per-code table
with denominators (sample);
(6) Follow-up & closures: re-inspection intervals with subset
denominators + censored count, closure counts/shares by month/type
(sample);
(7) Borough / cuisine / ZIP: tables sorted by volume (exact counts,
citations per CAMIS, critical share; sample median scores, A share,
pending share, n flags) + top-ZIP table (exact counts) —
counts≠rates caveat, no best/worst labelling;
(8) Sample validation + data-quality table (max share difference,
exclusion/conflict counts);
(9) Methods & caveats expander (link to docs).
Sidebar filters — borough, cuisine display group, type group, month
range — apply to a clearly-labelled **sample explorer** panel
(aggregates from `inspections_sample.csv.gz`; filtered inspection +
establishment n always shown; n<30 suppression message; aggregates
only, no CAMIS rows ever displayed); exact headline sections stay
unfiltered and labelled exact, so filters can never silently turn an
exact figure into a sample figure. Must render with no network.

## 7. Tests (pytest, coverage `--cov=src --cov-fail-under=30`)

Threshold 30 (portfolio floor for this day; `app.py` is exercised by
the smoke gate, not pytest — expected, stated in test report). Unit
tests use small synthetic fixtures in `conftest.py` — never the live
API, never the committed sample as a fixture dependency for logic.

- `test_metrics.py`: type-group mapping (cycle/pre-permit/other,
  null); action prefix mapping incl. null→other; inspection-grain
  derivation (multi-type same day = 2 inspections, code-null
  no-violation row, code-null+coded coexistence); field-conflict
  counting + deterministic pick; duplicate-group counting with
  duplicates kept; grade shares denominator A/B/C with Z/P/N/null
  beside; score bands + median/IQR on known vectors, negative-score
  exclusion; critical share both grains, denominators distinct;
  repeat detection (same code twice in one inspection ≠ repeat,
  across inspections = repeat), strata 2/3/4+, per-code ≥30 rule;
  re-inspection pairing (strictly-after, next-initial-first blocks
  pairing, same-day excluded), full-follow-up subset boundaries
  (2026-10-01 / 2026-11-01 inclusive), censored counting; A-initial
  next-cycle subset; closures share denominator; boro `'0'` and null
  category handling; n<30 suppression; validation max-diff.
- `test_pipeline.py`: query builders produce the 18 frozen parameter
  sets (window, `camis::number % 10 = 0` cast, `$limit=50000`,
  `$order`); privacy allowlist — no excluded field (`dba`, `building`,
  `street`, `phone`, `latitude`, `longitude`, …) in any `$select` or
  output schema; null-field record building against fixed schema;
  assertion helpers (group sum ≠ window rows raises; sample count
  mismatch raises; share outside [9%, 11%] raises); action mapped
  before sample write (no raw action text in sample schema);
  `source_row` sequential; camis/ZIP as text.
- `test_offline.py`: `--offline` on a tmp copy of committed raw
  rebuilds processed byte-identically (incl. gzip outputs) and leaves
  `data_source.json` untouched; no network calls (fetch functions
  monkeypatched to raise).
- `test_make_charts.py`: 5 chart files produced from fixture
  processed CSVs, non-empty, PNG signature.
- `test_smoke.py`: processed CSV schemas/columns as specified;
  `app.py` imports without side effects; committed sample header
  contains no excluded field; data files <1 MB, `data/` <5 MB;
  `.gitignore` contains no `data/` pattern.

## 8. Success checklist (§8 quality gates)

Roadmap deliverable: **inspection trend dashboard + repeat-issue
summary**, avoiding unsupported safety rankings.

- [ ] No-ranking banner + selection/censoring/coverage/counts≠rates
      caveats present before any metric in README, dashboard,
      insights, methods doc; no worst/best list, no name/address/
      phone/lat-long anywhere in tree or outputs
- [ ] Window/fetch labelling everywhere; exact vs sample + grain
      (citation vs inspection) labelled on every figure; every share
      states its denominator
- [ ] Live fetch: 18 requests, all assertions §3 pass (Layer A group
      sums == window rows; sample fetched == sample count; shares in
      [9%, 11%]); actual file sizes reported, each <1 MB, `data/`
      <5 MB; `data_source.json` complete (§3 fields, incl.
      `record_date_max`, sentinel count)
- [ ] Privacy audit: no excluded field fetched/committed (test +
      manual column check of sample header); borough/ZIP aggregation
      only; no CAMIS-level display in dashboard
- [ ] Sample-vs-exact validation published with max abs difference;
      ≤1.0 pp or escalated before sample findings ship
- [ ] Metrics per §4 exactly (inspection-grain dedup + conflict
      counts, grade denominator A/B/C with pending beside, critical
      grains never conflated, repeat distinct-inspection rule +
      strata + per-code ≥30, re-inspection full-follow-up subsets +
      censored count, borough/cuisine per-CAMIS rates + n<30
      suppression, closures as events, data-quality panel complete);
      one metric hand-validated by tester from committed CSVs (diff
      ~0, exact numbers in `test_report.md`)
- [ ] Exactly 5 charts (§6), legible at README size, denominators and
      exact/sample layers labelled on-chart, share axes from 0
- [ ] Notebook executed, 0 errors, root from notebook location
- [ ] `pytest` passes, `--cov=src --cov-fail-under=30`, single final
      coverage figure quoted everywhere
- [ ] `black --check` + `ruff check` clean; `mypy src tests` clean
      from inside the day folder; orchestrator validate 11/11 passes
- [ ] Streamlit smoke (tester, coder's venv): fresh port 8502+ (never
      8501), HTTP 200 on `/` and `/_stcore/health`, clean log, real
      `screenshots/dashboard.png` <1 MB, server killed, port verified
      free; port/statuses/screenshot size in `test_report.md`
- [ ] `--offline` rebuild byte-identical, no network,
      `data_source.json` untouched (offline never clobbers it)
- [ ] Coder handoff: working `.venv` (pinned deps + dev tools
      verified), draft README / `data/README.md` / insights;
      checkpoints per role; frozen-tree check before push (publisher
      only; root README Day 47 Done, 48–60 Planned; CHANGELOG section
      above Day 46)

## 9. Differences from research brief / researcher defects flagged

Brief passed overall (source, window, two-layer design, grade
semantics, privacy, caveats all sound; no send-back). Gaps resolved
here (plan wins); coder does not re-decide them:

1. **No choropleth.** Brief §5 allowed "borough/ZIP-level
   choropleth-style aggregation"; no boundary geometry source was
   verified and lat/long is never fetched, so place output is
   borough/cuisine/ZIP bars + tables (counts and per-CAMIS rates),
   not a map. GIS skill is exercised as spatial aggregation with
   denominators, honestly labelled.
2. **Duplicate handling frozen.** Brief required a rule but did not
   pick one: duplicates kept as published (reconciliation with exact
   Layer A), repeat logic on distinct inspections, duplicate counts
   disclosed (§4). Dropping duplicates would break sample-vs-exact
   reconciliation.
3. **Action text.** Raw `action` is fetched, mapped to
   `action_category` in memory, and only the category is committed
   in the sample; raw strings survive only as generic category labels
   in exact `action_counts.csv` + `action_mapping.csv` (brief §5
   intent, made explicit).
4. **`source_row` committed.** Brief required assigning it; plan
   commits it as a derived sample column (fetch-order traceability,
   determinism tie-break).
5. **Inspection-grain processed file added.**
   `inspections_sample.csv.gz` was not in the brief; it lets the
   dashboard sample explorer aggregate without touching raw citation
   rows and gives the notebook/tester a hand-validation surface.
   Aggregates only in the app; size contingency in §5.
6. **Two provenance queries added** (15 sentinel count, 16
   `max(record_date)`; total 18 <20). `date_trunc_ym`,
   `count(distinct …)` and the modulo cast were probe-verified;
   `max(record_date)` and A4 `count(score)`/`count(grade)` are
   standard SoQL but were not individually probed — first live run
   is the verification: if either errors, record the field as null
   with the error noted in `data_source.json` / derive presence
   shares from the sample labelled sample-based, and report it in
   the coder checkpoint; do not invent values or add query shapes.
7. **No code taxonomy.** Official violation-code category groupings
   were not verified (dictionary attachment unopened); codes are
   shown individually with A8b descriptions, truncated labels are
   display only, no project-invented category is presented as
   official.
8. **Display bases frozen where brief was silent:** cuisine top-12
   by exact citation rows; repeat primary scope all-types with
   cycle-only companion row; borough/cuisine sample grade metric is
   A share of graded + pending share of all (not a pooled B/C mix);
   re-inspection median/IQR on the 60-day full-follow-up subset.
9. **Sample-size estimate unverified** (0.35–0.6 MB gzip is an
   estimate). Coder reports actuals; >1 MB triggers only the
   pre-authorised `grade_date`/`zipcode` committed-column drop (§3),
   reported in the coder checkpoint.

## 10. Risks and caveat wording (use verbatim where quoted)

- **No ranking:** "This dashboard describes inspection-system
  patterns in aggregate. It does not rank individual restaurants by
  safety, does not estimate foodborne-illness risk, and publishes no
  'worst restaurants' list. A score/grade is a point-in-time result
  for one visit."
- **Selection:** "Inspection frequency is outcome-dependent: better
  scores return in ~11–13 months, worse scores sooner, plus
  compliance visits. Averages over inspections therefore over-weight
  poor performers and bad periods. B/C grades can only come from
  re-inspections (two chances at an A per cycle), so pooled grade mix
  is a mix artefact — read Initial and Re-inspection separately."
- **Pending/censoring:** "Z (Grade Pending), P (Grade Pending on
  re-opening) and N (Not Yet Graded) are pending states, not grades.
  Recent inspections are disproportionately pending/ungraded, so
  monthly A/B/C mix is shown with the pending share beside it.
  Initial inspections with no re-inspection found are censored/
  closed/left-window, never assumed compliant."
- **Coverage:** "The source is a rolling, active-establishments-only
  extract (citations up to three years prior to each active
  restaurant's most recent inspection). Closed/inactive restaurants
  drop out entirely, history included. Rising monthly counts partly
  reflect coverage, not necessarily more restaurants or worse
  conditions; long-run and COVID-era trends are not supported."
- **Grain:** "One source row is one violation citation; score and
  grade repeat on every citation row of an inspection. Citation-row
  counts and inspection counts are different quantities and are
  labelled as such on every figure."
- **Counts ≠ rates:** "No population denominator is used. Borough/
  ZIP/cuisine counts reflect how many establishments are active and
  inspected there and how often poor performers are re-inspected —
  a high count is not a high rate, and cuisine is owner-provided."
- **Repeats:** "A repeat citation means the same code was cited at
  ≥2 distinct inspections in Jan 2025–Nov 2026. It is window-
  truncated, more likely the more inspections an establishment had,
  and is not proof the condition persisted continuously."
- **Sample labelling:** "Inspection-grain figures (grades, scores,
  repeats, re-inspection timing, closures) come from a deterministic
  10% CAMIS-cluster sample (`camis::number % 10 = 0`, n=…
  establishments), validated against exact window shares (max
  difference … pp). Volume/mix/citation figures are exact
  full-window counts."
- **Drift/provenance:** "Scores are updated after adjudication and
  the extract updates daily; a re-fetch will not byte-match the
  committed cache. Provenance is the fetch timestamp, queries and
  row counts in `data/data_source.json`; `--offline` reproduces every
  processed figure from the cache."
- Risks: API throttle/down at fetch (18 anonymous requests, retry
  policy §3; synthetic only as labelled last resort); CAMIS-modulo
  bias (validation gate §4); sample/inspection-file gzip size
  (contingencies §3/§5); dashboard filter confusion between exact
  and sample figures (structural separation §6); grade-mix
  misreading as safety trend (pending share + selection caveats
  structural in chart 02 and dashboard §4). No licence, credential
  or PII blockers under the §2 allowlist.

## Amendment — validation gate (2026-12-24)

The §4/§8 gate above (max sample-vs-exact diff ≤1.0 pp or
escalate) was triggered: max diff 1.785 pp (Queens). Per the
tester adjudication in `test_report.md` and coordinator decision,
the gate is amended to **max standardized diff |diff|/SE ≲2**
(cluster-robust SEs; observed max |z|=1.73 across 51 diffs,
Queens SE 1.175 pp, exact share inside the 95% interval) and
sample findings ship with the published uncertainty in
`docs/methods_and_caveats.md`. No redesign, re-fetch or
modulo-digit change. Original gate text above is left unchanged
as the frozen record; this note is the amendment.
