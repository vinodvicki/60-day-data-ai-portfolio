# Day 46 — City Complaint Intelligence Dashboard: Build Plan

Role 2 (Planner), 2026-12-23. Source of truth for the coder: this plan
plus `research_brief.md` (frozen design; endpoints/params copied, never
re-searched). Where plan and brief differ, this plan wins and the
difference is listed in §9. Build **only** the files in §5 — no clutter.

Roadmap scope: NYC 311 issue types, response times, spatial clusters,
service backlogs; deliverable is a 311 issue dashboard with
**agency-level findings**. Skills: public data APIs, GIS, dashboards,
KPI analysis. No ML model, no population rates (§9.6), no official-SLA
claims (none verified; `due_date` present for only 0.29% of the cohort).

## 1. Problem, audience, research questions

Audience: a city-operations reader (agency manager / civic analyst)
asking where November 2026 demand landed, which agencies carry the
backlog, how fast closed work actually closed, and where requests
cluster — with sampling and censoring made impossible to miss.

Cohort (frozen): all requests **created 2026-11-01 (Sun) to 2026-11-30
(Mon)** in NYC Open Data `erm2-nwe9`, status/`closed_date` **as of the
coder's fetch timestamp**. Every figure is labelled "November 2026
cohort, status as of <fetch date>" — never "2026" or "annual".
November is heating-season onset; the mix is seasonal (§10).

- **Q1 (agency load):** Which agencies carry November volume, and how
  concentrated is it? (Exact counts/shares; NYPD+HPD ≈71% at probe.)
- **Q2 (issue mix):** What are the top complaint types overall and
  within each major agency/borough, after case-normalisation? (Exact.)
- **Q3 (response):** Among validly closed requests, what are median and
  p90 response times by agency, and what share closed within
  1/3/7/14 days (30 days on the fully-observed subset only)? (Sample,
  always paired with % still open — censoring, §4.)
- **Q4 (backlog):** How much of each agency's cohort is still not
  Closed at fetch, and how old is that backlog? (Exact counts/shares;
  sample age distribution.)
- **Q5 (space):** Where do requests cluster — borough, ZIP, grid cell —
  in **counts** (not rates; no denominator, reporting-propensity bias)?
  (Exact borough/ZIP; sample grid.)
- **Q6 (channels/daily):** How did requests arrive (channel mix) and
  how did daily volume move across November (weekday/weekend, trend)?
  (Exact.)

Agency comparison rule: compare agencies on mix, closure share, median
response (with censoring caveat) and backlog age **together**. No
"best/worst agency" league table without complaint-mix context —
agencies handle different work.

## 2. Data design (frozen from brief §4–§5)

Source: `https://data.cityofnewyork.us/resource/erm2-nwe9.json`,
anonymous, no key (optional `X-App-Token` from env var
`SOCRATA_APP_TOKEN` only, never hard-coded). Attribution everywhere:
"Source: NYC Open Data, 311 Service Requests from 2020 to Present
(erm2-nwe9), accessed <fetch date>; filtering/sampling described in
data/README.md" (NYC Local Law 11 of 2012; metadata licence is null by
design). Scope caveat: only requests directable to an agency are in
this dataset — not all 311 contacts.

Two layers, same endpoint, same November `$where` window
`created_date >= '2026-11-01T00:00:00' AND created_date < '2026-12-01T00:00:00'`:

- **Layer A — exact SoQL aggregates** over the full cohort (332,631
  rows at 2026-12-23 probe; re-count at fetch, small drift from record
  corrections is expected and recorded). Headline volume/mix/backlog
  shares come from here; no sampling error.
- **Layer B — deterministic 5% row sample** for distributions
  (response-time percentiles, backlog age, grid cells):
  `AND unique_key::number % 20 = 0`, `$order=created_date ASC,
  unique_key ASC`, `$limit=50000` (single page; 16,621 rows at probe).
  Every sample-derived figure is labelled "5% sample (n=…)" wherever
  it appears — chart, dashboard, README, insights. It is deterministic
  and reproducible, **not** a designed random sample (§4 validation).

Fields fetched/committed for Layer B (allowlist, exhaustive):
`unique_key`, `created_date`, `closed_date`, `agency`,
`complaint_type`, `descriptor`, `location_type`, `incident_zip`,
`borough`, `status`, `open_data_channel_type`, plus derived
`latitude_r3`/`longitude_r3` (raw `latitude`/`longitude` fetched,
rounded to 3 dp ≈ 100 m, raw precision dropped **before any file or
log write**). `agency_name` only via the lookup table. One deviation
from brief §5: `due_date` is **not** fetched (0.29% populated, no
metric uses it — §9.4).

Never fetched (privacy allowlist is enforced by test, §7):
`incident_address`, `street_name`, `cross_street_1/2`,
`intersection_street_1/2`, `landmark`, `park_facility_name`, `bbl`,
`location`, `x/y_coordinate_state_plane`, `taxi_pick_up_location`,
`resolution_description`, `descriptor_2`, and the brief's redundant/
lean skips (`city`, `address_type`, `facility_type`, `community_board`,
`council_district`, `police_precinct`,
`resolution_action_updated_date`, vehicle/bridge/park fields,
`:@computed_region_*`). Spatial analysis at borough / ZIP / grid-cell
level only; no address-level mapping, no row-level browsing in the
dashboard. `unique_key` is committed (public record ID; needed to
audit the modulo sample).

Null handling: Socrata omits null fields from JSON rows — build records
against the fixed allowlist schema, never from the first row's keys.
Timestamps are naive NYC wall-clock; the fetch instant is recorded in
UTC and converted to `America/New_York` naive local for all age/
duration maths. DST ended 2026-11-01: durations crossing fall-back
are off by ≤1 h, negligible at day scale, noted in methods.

## 3. Pipeline spec (`src/data_pipeline.py`)

CLI: default = live fetch + build processed; `--offline` = rebuild
processed from committed raw cache, **no network**, byte-identical
processed output, does not touch `data_source.json` (Day 45 precedent).
Determinism: stable sorts on every output, floats at fixed 6 dp in
processed CSVs, gzip `mtime=0`, no dict-order or `PYTHONHASHSEED`
dependence.

Live fetch = **12 distinct requests** (<15 budget; retries on
429/5xx, max 3 with backoff, do not add new query shapes). Every query
sets `$limit=50000` explicitly (default 1,000 silently truncates) and
`$order` on its group keys. All share the November `$where` (§2):

| # | Query | Raw output |
|---|---|---|
| 1 | `count(*)` cohort total | (assertion + `data_source.json`) |
| 2 | `$group=agency,status` count | `data/raw/agency_status.csv` |
| 3 | `$group=agency,complaint_type` count | `data/raw/agency_complaint_raw.csv` |
| 4 | `$group=borough,complaint_type` count | `data/raw/borough_complaint_raw.csv` |
| 5 | `$group=borough,status` count | `data/raw/borough_status.csv` |
| 6 | daily created counts (see §9.1) | `data/raw/daily_created.csv` |
| 7 | `$group=incident_zip` count | `data/raw/zip_counts.csv` |
| 8 | `$group=open_data_channel_type` count | `data/raw/channel_counts.csv` |
| 9 | `$group=agency,agency_name` count | `data/raw/agency_lookup.csv` |
| 10 | data-quality conditional counts (see §9.1) | `data/processed/data_quality.csv` (exact rows) |
| 11 | sample `count(*)` (modulo `$where`) | (assertion) |
| 12 | sample rows, slim `$select` (§2) | `data/raw/nyc311_nov2026_sample.csv.gz` |

Derived, no extra requests: overall complaint/borough/agency/status
totals are sums of the Layer A tables above (after §4 normalisation).

Assertions (fail loudly, write nothing partial):
- Each Layer A group-by (queries 2–8) sums **exactly** to query 1's
  cohort count. Query 9 sums to cohort count too (before name-variant
  resolution, §9.3).
- Sample rows fetched == query 11 count; sample share of cohort in
  [4.5%, 5.5%] (probe: exactly 5.00%); `unique_key` unique in sample;
  every `unique_key % 20 == 0`; all `created_date` inside November.
- Sample columns == allowlist exactly; no excluded field present;
  `latitude_r3`/`longitude_r3` have ≤3 dp; ZIP kept as text.
- Size budget: every committed data file <1 MB, `data/` total <5 MB
  (sample est. 0.4–0.6 MB gzipped, aggregates <0.5 MB — coder verifies
  and reports actuals). **Only** pre-authorised tree deviation: if the
  sample gzip exceeds 1 MB, split into
  `nyc311_nov2026_sample_part1.csv.gz` / `_part2` by half-month
  (created < / ≥ 2026-11-16), report it, never shrink the sample.
- `.gitignore` must not exclude any part of `data/` (Day 1 lesson d);
  it mirrors Day 45 exactly. Synthetic fallback (brief §4B) is a last
  resort only if the API is down: `*_synthetic.json` git-ignored,
  `synthetic: true`, seed 42, and a blocker report — never switch
  city/dataset silently. (That pattern is **not** added to `.gitignore`
  unless the fallback actually triggers; if it does, note the change.)

`data/data_source.json` fields: `dataset`, `dataset_id` (`erm2-nwe9`),
`endpoint`, `attribution`, `cohort` (window + label), `fetched_at_utc`,
`fetched_at_america_new_york`, `cohort_rows`, `sample_rule`,
`sample_rows`, `sample_share`, `queries` (the 12 query parameter sets
verbatim), `fields_fetched`, `fields_excluded_privacy`,
`coordinate_rounding_dp: 3`, `synthetic: false`, `licence_note`,
`known_drift_note` (re-fetch will not byte-match; records corrected
over time). Offline mode reads it, never rewrites it.

Environment (Day 45 precedent, verified in its checkpoint): **per-day
`.venv`**, created by the coder — hardlink-copy the Day 45 venv
(`cp -al`) or `python3.12 -m venv .venv` + install pins — then verify
imports and exact versions before building. Pins verbatim Day 45, in
both `requirements.txt` and `src/requirements.txt`: `pandas==3.1.1
numpy==2.5.5 matplotlib==3.11.2 plotly==7.1.0 streamlit==1.67.0
requests==2.34.2 pytest==9.2.0 pytest-cov==7.1.0 jupyter==1.1.1
nbformat==5.11.1 scikit-learn==1.9.1 scipy==1.18.1` (scikit-learn/
scipy unused — no ML — kept for pin consistency, noted in README;
`requests` is used for the Socrata fetch). Dev tools in the venv:
ruff 0.17.4, black 26.10.1, mypy 2.4.1. `pyproject.toml` mirrors
Day 45 (ruff/black line-length 88, pytest testpaths, coverage source
`src`, mypy strict-by-default `disallow_untyped_defs`; mypy run from
inside the day folder as `python -m mypy src tests`). Tester works in
the coder's venv and provisions nothing — missing venv = "blocked: no
venv" (AGENTS.md).

## 4. Metric definitions (exact formulas)

Notation: cohort N = query 1 count at fetch; fetch instant F
(America/New_York naive). "Exact" = Layer A full cohort; "sample" =
Layer B. Suppression: any sample-based group statistic with sampled
n < 30 is suppressed/flagged `n<30` (rare agencies e.g. OTI, exact
n=29 at probe, get exact-count treatment only). Grid cells with
sampled count < 5 are suppressed from the map/table.

- **Complaint-type normalisation (exact + sample):** key =
  `upper(trim(complaint_type))` (same for `descriptor` if grouped);
  raw variants merge into the key (probe: `HEAT/HOT WATER` 38,635 +
  `Heat/Hot Water` 5,887). Display label = raw variant with the highest
  exact count, ties broken alphabetically. `complaint_mapping.csv`
  publishes raw → key → display with exact counts; merged counts are
  disclosed wherever a merged type is headlined. Normalisation is
  applied **after** fetching raw group-bys (SoQL groups raw values);
  distinct normalised types will be < the 180 raw at probe.
- **Volume / mix shares (exact):** `share = group_count / N` for
  agency, complaint (normalised), borough, ZIP, channel; within-agency
  and within-borough complaint shares use the agency/borough total as
  denominator and say so. Borough `Unspecified` (350 at probe) and
  channel `UNKNOWN` are kept as their own categories, never dropped.
  Null ZIP (≈0.9%) becomes category `Unknown` in processed output,
  excluded from ZIP ranking, count footnoted. ZIP group-by returns
  243 non-null ZIPs + 1 null group at probe (§9.2) — assert, don't
  assume.
- **Daily trend (exact):** created count per calendar date
  2026-11-01…30 (30 rows, zero-fill any missing date), share of N,
  7-day trailing mean (min 1 day at the left edge, labelled), weekday
  label. No forecasting.
- **Response time (sample):** `duration_days = (closed_date −
  created_date) / 86400` **only** where `status = 'Closed'` AND
  `closed_date` non-null AND `created_date ≤ closed_date ≤ F`.
  Excluded and counted in `data_quality.csv`: closed-before-created
  (418 exact at probe), Closed without `closed_date` (1),
  not-Closed with `closed_date` present (4,241 — status is
  authoritative, never treated as resolved), `closed_date > F`
  (future junk; full table max is 2033, Nov cohort had none at probe —
  re-check at fetch). Per agency (and overall, top complaint types):
  valid-closed n, median, p90 (linear interpolation, pandas default —
  state it), mean for reference only. **Censoring:** still-open
  requests have no response time; median-among-closed is biased
  downward for slow agencies. Every response figure is published
  beside that agency's exact **% still open** and backlog age; no
  response ranking stands alone.
- **Closure-within-threshold (sample, descriptive benchmarks — NOT
  NYC SLA targets; label verbatim):** for t ∈ {1, 3, 7, 14} days:
  `share_t = #(valid closed with duration_days ≤ t) / #(all sampled
  in group)`. Denominator is the full sampled group (open and invalid
  records count as not-closed-within-t; invalid count disclosed).
  1/3/7/14 d are fully observed for all of November once F ≥
  2026-12-14. **30 d is not fully observed until 2026-12-30**: compute
  it only on the subset `created_date ≤ F − 30 days`, denominator =
  that subset, labelled "30-day share, subset created ≤ <date>
  (n=…)" everywhere. Never present 30 d as full-cohort.
- **Backlog (exact + sample):** backlog = status ∈ {Open, In Progress,
  Assigned, Pending, Unspecified} at F (i.e. not Closed; 37,295 =
  11.2% at probe). Exact per agency: backlog count, `% still open =
  backlog / agency cohort`. Sample per agency: backlog age
  `age_days = (F − created_date) / 86400` — median, p90, and buckets
  **≤30 d / 31–45 d / >45 d** (anchored to the fetch lag: at a
  2026-12-23 fetch, November ages run 23–52 d, so younger buckets
  would be structurally empty — §9.5). Bucket shares use sampled
  backlog n as denominator.
- **Spatial (exact borough/ZIP; sample grid):** borough and ZIP
  counts/shares exact. Grid: aggregate `latitude_r3`/`longitude_r3`
  to 0.01° cells (≈1.1 km × 0.84 km at NYC latitude; §9.5 — 100 m
  cells are too sparse at n≈16.6k), cell value = sampled count
  (labelled sample count, optionally ×20 "≈ cohort scale" only with
  the approximation stated), cells with count <5 suppressed, null
  coordinates (≈1.4%) excluded with count disclosed. **Counts are
  not rates**: no population denominator in this design (§9.6);
  high-count ≠ high-rate; reporting-propensity/channel bias stated.
- **Channel mix (exact):** counts/shares by `open_data_channel_type`
  (probe: ONLINE 55.4%, MOBILE 18.7%, PHONE 18.0%, UNKNOWN 6.9%,
  OTHER 1.0%); cross-read with spatial caveat, no causal claim.
- **Sample-vs-exact validation (mandatory, published):** for agency,
  borough, status, channel and top-10 normalised complaint types,
  compare sample share vs exact share; publish per-group difference
  (pp) and the **maximum absolute difference** in
  `sample_validation.csv`, README and insights. Expect <0.5 pp;
  if max >1.0 pp, stop and report to orchestrator before publishing
  sample-based findings (possible modulo bias — brief §7). Descriptive
  comparison only; no p-value theatre on a deterministic sample.

## 5. File tree (exact, mirrors Day 45)

```
day-46-city-complaint-intelligence-dashboard/
├── README.md  LICENSE  pyproject.toml  requirements.txt
├── .gitignore  .pre-commit-config.yaml
├── research_brief.md  plan.md  test_report.md  publisher_handoff.md
├── checkpoint-stage1-researcher.md … checkpoint-stage5-optimizer.md
├── data/
│   ├── README.md  data_source.json
│   ├── raw/ agency_status.csv  agency_complaint_raw.csv
│   │        borough_complaint_raw.csv  borough_status.csv
│   │        daily_created.csv  zip_counts.csv  channel_counts.csv
│   │        agency_lookup.csv  nyc311_nov2026_sample.csv.gz
│   └── processed/ agency_summary.csv  agency_sample_metrics.csv
│       complaint_summary.csv  complaint_mapping.csv
│       agency_top_complaints.csv  borough_summary.csv
│       borough_top_complaints.csv  zip_summary.csv
│       daily_trend.csv  channel_summary.csv
│       closure_thresholds.csv  backlog_age_by_agency.csv
│       grid_cells.csv  sample_validation.csv  data_quality.csv
├── docs/methods_and_caveats.md
├── notebooks/analysis.ipynb (executed, 0 errors)
├── outputs/insights_summary.md
├── outputs/charts/01_agency_volume_open.png 02_complaint_mix.png
│   03_response_time_by_agency.png 04_backlog_age.png
│   05_grid_hotspots.png            (exactly 5)
├── screenshots/dashboard.png (real Streamlit capture, <1 MB)
├── src/__init__.py  data_pipeline.py  metrics.py
│   make_charts.py  app.py  requirements.txt
└── tests/conftest.py  test_metrics.py  test_pipeline.py
    test_offline.py  test_make_charts.py  test_smoke.py
```

Per-file responsibilities:

- `src/data_pipeline.py`: SoQL query builders (12 queries, §3), live
  fetch with assertions, raw writing, processed-CSV building (via
  `metrics.py`), `data_source.json`, CLI default/`--offline`.
- `src/metrics.py`: pure functions — normalisation + display-label
  resolution, response-time validity/duration, closure thresholds
  (incl. 30-day subset rule), backlog age/buckets, shares, grid
  aggregation + suppression, sample-vs-exact validation. No I/O, no
  network; this is the unit-test surface.
- `src/make_charts.py`: exactly 5 charts (§6) from processed CSVs only.
- `src/app.py`: Streamlit dashboard (§6) from processed CSVs only; no
  network, no raw-row browsing.
- Processed CSVs: `agency_summary` = exact agency volume/status/
  % still open + agency name; `agency_sample_metrics` = sample
  response/backlog-age per agency (n<30 flagged); `complaint_summary`
  / `agency_top_complaints` (top 5 per agency) /
  `borough_top_complaints` (top 5 per borough) = normalised exact;
  `closure_thresholds` = overall + per-agency 1/3/7/14 d + labelled
  30-day subset; `grid_cells` = 0.01° cells post-suppression with
  suppressed-cell count in `data_quality.csv`.
- `notebooks/analysis.ipynb`: executed, 0 errors, root resolved from
  the notebook's own location (`_find_root()` checking for
  `data/processed/agency_summary.csv`; Day 1 lesson e) — never
  `Path.cwd()` alone. Sections mirror Q1–Q6 + validation + caveats.
- `README.md` (Day 45 shape): title; cohort/censoring/seasonality
  banner **before** any metric; dashboard screenshot; Data (source,
  cohort, two layers, sample rule, privacy exclusions, sizes);
  Headline findings (agency-level, exact vs sample labelled, counts
  beside shares); Charts (5, embedded); Methods in brief; How to run
  (venv, pipeline, `--offline`, app, tests); Limitations (§10);
  License. `data/README.md`: provenance, queries, field allowlist/
  exclusions, regeneration. `outputs/insights_summary.md`: Q1–Q6
  answers with exact/sample labels. `docs/methods_and_caveats.md`:
  full metric definitions, censoring, normalisation, validation,
  privacy, DST, drift.

## 6. Charts (exactly 5) and dashboard

Charts (matplotlib, processed CSVs only; every chart titled with
cohort + fetch date + exact/sample layer; counts annotated; no
truncated axes without a break mark):

1. `01_agency_volume_open.png` — Q1/Q4, **exact**. All 14 agencies,
   horizontal bars sorted by volume, log x-axis (NYPD 139k vs OTI 29 —
   linear would erase the tail; log disclosed on-axis, counts
   annotated), paired panel: % still open per agency, same order.
2. `02_complaint_mix.png` — Q2, **exact**. Top 12 normalised complaint
   types, horizontal bars, count + share of cohort annotated, merged
   case-variants footnoted (HEAT/HOT WATER).
3. `03_response_time_by_agency.png` — Q3, **sample**. Per agency
   (sampled valid-closed n ≥ 30 only): median dot + p90 whisker,
   log days axis, n labelled, exact % still open annotated beside
   each agency (censoring pairing is part of the chart, not a footnote
   alone).
4. `04_backlog_age.png` — Q4, **sample age + exact counts**. Stacked
   100% age buckets (≤30 / 31–45 / >45 d) per agency with sampled
   backlog n ≥ 30, exact backlog count labelled at bar end; agencies
   below threshold listed in caption with exact counts only.
5. `05_grid_hotspots.png` — Q5, **sample**. 0.01° grid-cell counts as
   a lon/lat heat-scatter (no basemap tiles — offline-reproducible;
   axes labelled, north up, aspect corrected for latitude), colour =
   sampled count, cells <5 suppressed, caption states counts≠rates,
   no denominator, sample n and null-coordinate exclusions.

Daily trend and channel mix are dashboard/notebook visuals (exact),
not PNG charts — the 5 PNGs cover the roadmap themes.

Dashboard (`src/app.py`, Plotly + Streamlit, processed only):
(1) banner: cohort, fetch date, exact-vs-sample legend, censoring +
seasonality + counts≠rates caveats before any number;
(2) KPI cards: cohort N (exact), % Closed / % still open (exact),
sample n, median response among valid closed (sample, labelled),
backlog count (exact);
(3) Agency explorer: table (exact volume, % still open, top complaint;
sample median/p90 response, median backlog age, n flags) + chart 01/03
equivalents;
(4) Issue mix: top complaints overall / by selected agency / borough
(exact);
(5) Response & backlog: closure-within-1/3/7/14 d (+ labelled 30-day
subset) and backlog age buckets, "descriptive benchmarks, not NYC
SLA targets" verbatim;
(6) Space: grid map (sample), borough + top-ZIP tables (exact),
counts≠rates caveat;
(7) Daily trend + channel mix (exact);
(8) Sample validation + data quality table (max share difference,
exclusion counts);
(9) Methods & caveats expander (link to docs).
Sidebar filters — agency, borough, complaint type (top 20 + Other),
status, channel — apply to a clearly-labelled **sample explorer**
panel (filtered sampled n always shown; aggregates only, no raw rows);
exact headline sections stay unfiltered and labelled exact, so filters
can never silently turn an exact figure into a sample figure.
Must render with no network.

## 7. Tests (pytest, coverage `--cov=src --cov-fail-under=30`)

Threshold 30 (portfolio floor for this day; `app.py` is exercised by
the smoke gate, not pytest — expected, stated in test report). Unit
tests use small synthetic fixtures in `conftest.py` — never the live
API, never the committed sample as a fixture dependency for logic.

- `test_metrics.py`: normalisation merge (case/whitespace variants,
  display-label tie-break); response validity (closed-before-created,
  Closed-no-date, not-Closed-with-date, closed-after-fetch, zero
  duration, DST-crossing); median/p90 on known vectors; closure
  thresholds incl. 30-day subset denominator; backlog set + age
  buckets at boundaries (30/45 d); n<30 suppression; grid aggregation
  + <5 suppression; share maths; validation max-diff.
- `test_pipeline.py`: query builders produce the 12 frozen parameter
  sets (window, modulo, `$limit=50000`, `$order`); privacy allowlist —
  no excluded field in any `$select` or output schema; null-field
  record building against fixed schema; assertion helpers (group sum
  ≠ cohort raises; sample count mismatch raises); coordinate rounding
  ≤3 dp; ZIP-as-text; agency name-variant resolution.
- `test_offline.py`: `--offline` on a tmp copy of committed raw
  rebuilds processed byte-identically and leaves `data_source.json`
  untouched; no network calls (fetch functions monkeypatched to raise).
- `test_make_charts.py`: 5 chart files produced from fixture processed
  CSVs, non-empty, PNG signature.
- `test_smoke.py`: processed CSV schemas/columns as specified;
  `app.py` imports without side effects; data files <1 MB, `data/`
  <5 MB; `.gitignore` contains no `data/` pattern.

## 8. Success checklist (§8 quality gates)

- [ ] Cohort/fetch labelling everywhere; exact vs sample labelled on
      every figure; censoring, seasonality, counts≠rates and
      "descriptive benchmarks, not NYC SLA targets" caveats present
      in README, dashboard, insights, methods doc
- [ ] Live fetch: 12 requests, all assertions §3 pass (group sums ==
      cohort count; sample fetched == sample count; share in
      [4.5%, 5.5%]); actual file sizes reported, each <1 MB,
      `data/` <5 MB; `data_source.json` complete (§3 fields)
- [ ] Privacy audit: no excluded field fetched/committed (test +
      manual column check); coordinates ≤3 dp; grid suppression <5;
      no address-level output anywhere
- [ ] Sample-vs-exact validation published with max abs difference;
      ≤1.0 pp or escalated before sample findings ship
- [ ] Metrics per §4 exactly (valid-closed rule, threshold
      denominators, 30-day subset label, backlog set/buckets, n<30
      suppression); one metric hand-validated by tester from committed
      CSVs (diff ~0, exact numbers in `test_report.md`)
- [ ] Exactly 5 charts (§6), legible at README size, log scales and
      sample layers disclosed on-chart
- [ ] Notebook executed, 0 errors, root from notebook location
- [ ] `pytest` passes, `--cov=src --cov-fail-under=30`, single final
      coverage figure quoted everywhere
- [ ] `black --check` + `ruff check` clean; `mypy src tests` clean
      from inside the day folder; orchestrator validate passes
- [ ] Streamlit smoke (tester, coder's venv): fresh port 8502+ (never
      8501), HTTP 200 on `/` and `/_stcore/health`, clean log, real
      `screenshots/dashboard.png` <1 MB, server killed, port verified
      free; port/statuses/screenshot size in `test_report.md`
- [ ] `--offline` rebuild byte-identical, no network, `data_source.json`
      untouched
- [ ] Coder handoff: working `.venv` (pinned deps + dev tools verified),
      draft README / `data/README.md` / insights; checkpoints per role;
      frozen-tree check before push (publisher only; root README Day 46
      Done, 47–60 Planned; CHANGELOG section above Day 45)

## 9. Differences from research brief / researcher defects flagged

Brief passed overall (source, cohort, two-layer design, privacy,
censoring all sound; no send-back). Defects/gaps found, resolved here
(plan wins); coder does not re-decide them:

1. **Unverified query mechanics.** Brief probed group-bys, modulo and
   counts, but not (a) the daily aggregation expression or (b)
   conditional-count DQ aggregates. Plan: query 6 uses
   `$select=date_trunc_ymd(created_date) as day,count(*) as n&$group=day`
   and query 10 uses `sum(case(...))` conditional counts — standard
   SoQL, but coder treats first live run as the verification: if
   either errors, fallback is (a) derive daily counts from 30
   single-day `count(*)` queries **only** with orchestrator approval
   (breaks the <15 budget), otherwise report blocker with the error;
   (b) compute DQ counts from the sample and label them sample-based
   in `data_quality.csv` (exact probe values from the brief may be
   quoted as probe-time reference, never as fetch-time fact).
2. **ZIP null group.** "243 distinct zips" excludes nulls; the group-by
   will return an extra null-ZIP row (≈3,113). Handled as `Unknown`
   category (§4); assertion is on the sum, not the row count.
3. **Agency-name variants.** `$group=agency,agency_name` may return
   >14 rows if a code has name variants. Query 9 therefore includes
   counts; processed lookup picks the highest-count name per agency
   (tie: alphabetical) and any variant rows are disclosed in
   `data_quality.csv`.
4. **`due_date` dropped** from the sample field list (brief §5 listed
   it; §6 shows 0.29% populated and no metric uses it). Exact
   due-date-present count stays in query 10 / `data_quality.csv`.
5. **Grid/bucket anchoring.** Brief's ~100 m grid is the coordinate
   rounding, not a usable map cell at n≈16.6k — map aggregates to
   0.01° cells (§4). Backlog-age buckets anchored to fetch lag
   (≤30/31–45/>45 d); generic 0–7/8–14 d buckets would be empty.
6. **No population denominator** (brief left it to planner): not added.
   No Census source was verified in the researcher pass, ZIP≠ZCTA
   makes ZIP rates misleading, and counts-with-caveat answers Q5
   honestly. Borough per-capita rates are a possible future day, not
   a silent add-on here.
7. **30-day threshold** (roadmap/task wording vs brief censoring):
   subset-only computation with explicit label (§4). 14-day threshold
   added to the fully-observed set per brief §6.
8. **Sample-size estimate unverified** (0.4–0.6 MB gzip is an estimate;
   `descriptor`/`location_type` cardinality unprobed). Coder reports
   actuals; >1 MB triggers only the pre-authorised half-month split
   (§3), reported in the coder checkpoint.
9. **Duration cap made exact:** brief said "cap/flag absurd durations"
   without a rule — §4 fixes validity as `created ≤ closed ≤ F`, with
   each exclusion class counted. No winsorising of valid durations.

## 10. Risks and caveat wording (use verbatim where quoted)

- **Censoring:** "Response times cover only requests already Closed
  at <fetch date>. Still-open requests — disproportionately the slow
  ones — have no response time yet, so median-among-closed flatters
  slow agencies. Read it beside % still open and backlog age."
- **Seasonality:** "November is heating-season onset (HEAT/HOT WATER
  is the #2 complaint type). This cohort describes November, not a
  typical month or a year."
- **Counts ≠ rates:** "No population denominator is used. A
  high-count borough/ZIP/grid cell is not necessarily a high-rate
  one, and who reports to 311 (channel mix, reporting propensity)
  shapes the map."
- **Sample labelling:** "Distributions (response percentiles, backlog
  age, grid cells) come from a deterministic 5% sample
  (`unique_key % 20 = 0`, n=…), validated against exact cohort shares
  (max difference … pp). Volume/mix/backlog-share figures are exact
  full-cohort counts."
- **Benchmarks:** "1/3/7/14-day closure shares are descriptive
  benchmarks chosen for this dashboard, not NYC SLA targets. No
  official SLA was verified; `due_date` is populated for 0.29% of the
  cohort."
- **Agency fairness:** "Agencies handle different work. Compare mix,
  closure share, response and backlog age together — this is not a
  best/worst league table."
- **Drift/provenance:** "NYC corrects records over time; a re-fetch
  will not byte-match the committed cache. Provenance is the fetch
  timestamp, queries and row counts in `data/data_source.json`;
  `--offline` reproduces every processed figure from the cache."
- Risks: API throttle/down at fetch (12 anonymous requests, retry
  policy §3; synthetic only as labelled last resort); modulo bias
  (validation gate §4); descriptor cardinality inflating the sample
  gzip (split contingency §3); dashboard filter confusion between
  exact and sample figures (structural separation §6). No licence,
  credential or PII blockers under the §2 allowlist.
