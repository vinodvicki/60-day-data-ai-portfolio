# Day 46 — City Complaint Intelligence Dashboard

Where did November 2026 NYC 311 demand land, which agencies carry the
backlog, how fast did closed work actually close, and where do
requests cluster? This dashboard answers with **agency-level
findings** from a live NYC Open Data fetch: exact full-cohort
aggregates for volume/mix/backlog, plus a deterministic 5% sample for
response-time, backlog-age and grid distributions.

**Read this first — cohort, censoring, seasonality.** November 2026
cohort, status as of 2026-12-23 (332,631 requests created
2026-11-01–2026-11-30). November is heating-season onset (HEAT/HOT
WATER is the #2 complaint type). This cohort describes November, not
a typical month or a year. Response times cover only requests
already Closed at 2026-12-23. Still-open requests —
disproportionately the slow ones — have no response time yet, so
median-among-closed flatters slow agencies. Read it beside % still
open and backlog age. No population denominator is used: a high-count
borough/ZIP/grid cell is not necessarily a high-rate one, and who
reports to 311 (channel mix, reporting propensity) shapes the map.
Agencies handle different work. Compare mix, closure share, response
and backlog age together — this is not a best/worst league table.

![Dashboard](screenshots/dashboard.png)

## Data (live, `synthetic: false`)

- Source: NYC Open Data, 311 Service Requests from 2020 to Present
  (erm2-nwe9), accessed 2026-12-23; filtering/sampling described in
  [`data/README.md`](data/README.md). Anonymous Socrata fetch, 12
  requests, every group-by asserted to sum to the cohort count.
  Only requests directable to an agency are in this dataset — not
  all 311 contacts.
- **Layer A (exact):** SoQL aggregates over all 332,631 requests —
  agency × status, agency/borough × complaint type, borough ×
  status, daily counts, ZIP, channel, agency lookup, data-quality
  conditional counts. Headline volume/mix/backlog shares have no
  sampling error.
- **Layer B (5% sample):** `unique_key % 20 = 0`, n=16,621
  (4.9968%), for response percentiles, backlog age and grid cells.
  Distributions (response percentiles, backlog age, grid cells) come
  from a deterministic 5% sample (`unique_key % 20 = 0`, n=16,621),
  validated against exact cohort shares (max difference 0.363 pp).
  Volume/mix/backlog-share figures are exact full-cohort counts.
- **Privacy:** exact addresses were never fetched (allowlist in
  `data/README.md`); coordinates rounded to 3 dp (~100 m) before any
  write, mapped only as 0.01° grid cells with sampled count <5
  suppressed; no row-level browsing in the dashboard.
- Committed data: 8 aggregate CSVs + sample gzip (434,760 bytes) in
  `data/raw/`, 15 processed CSVs in `data/processed/`, every file
  <1 MB and `data/` under 0.55 MB total. Provenance (fetch
  timestamps, 12 queries verbatim, row counts) in
  [`data/data_source.json`](data/data_source.json). NYC corrects
  records over time; a re-fetch will not byte-match the committed
  cache. `--offline` reproduces every processed figure from the
  cache byte-identically.

## Headline findings (exact unless labelled sample)

1. **Two agencies carry the month (exact).** NYPD 139,471 (41.9%)
   and HPD 97,225 (29.2%) together are 236,696 requests, 71.2% of
   the cohort. Next: DSNY 22,174 (6.7%), DOT 19,613 (5.9%), DEP
   16,363 (4.9%). The tail is tiny: OOS 345, EDC 320, OTI 29.
2. **Parking and heat dominate the mix (exact, case-normalised).**
   Illegal Parking 57,299 (17.2%), HEAT/HOT WATER 44,522 (13.4%;
   merged case variants 38,635 + 5,887), Noise - Residential 31,456
   (9.5%), Blocked Driveway 16,848 (5.1%), UNSANITARY CONDITION
   12,851 (3.9%). Top 12 types = 63.3% of the cohort; 180 raw types
   merge to 167 normalised types (mapping published).
3. **Most work closed fast; the tail is agency-specific (sample).**
   Overall sampled median response 0.29 days, p90 8.74 days
   (valid-closed n=14,796); 54.2% closed within 1 day and 83.7%
   within 14 days (full sampled denominator; descriptive
   benchmarks, not NYC SLA targets — see Limitations). NYPD median
   0.05d/p90 0.25d with 0.0% still open (exact); HPD median
   3.20d/p90 17.52d with 20.3% still open; DOHMH 5.10d/22.35d with
   45.1% still open; DCWP 30.31d/33.29d with 32.0% still open
   (valid-closed n=61). TLC response is suppressed (valid-closed
   n=21) while 81.0% of its cohort is still open — the censoring
   trap in one row.
4. **Backlog is concentrated (exact) and old (sample).** 37,295
   requests (11.2%) were not Closed at fetch; HPD holds 19,767 of
   them (53.0% of all backlog). Backlog share: EDC 100% (320/320),
   TLC 81.0%, OOS 73.0%, DOHMH 45.1%, DPR 43.6%, DOB 38.3%; NYPD
   has 5 open of 139,471 and DHS 0 of 7,814. Sampled backlog median
   age 35.9 days (n=1,805); agency medians 32.4–37.9 days where
   sampled n≥30.
5. **Space is a count map, not a rate map (exact + sample grid).**
   Brooklyn 106,383 (32.0%), Queens 76,298 (22.9%), Manhattan
   71,179 (21.4%), Bronx 67,495 (20.3%), Staten Island 10,926
   (3.3%). Top ZIP 11226 (6,547), then Bronx ZIPs 10467/10458/
   10468. Hottest 0.01° cell (40.72, −73.99): 201 sampled requests.
   HEAT/HOT WATER leads in the Bronx (21.8% of Bronx) and Manhattan
   (14.9%); Illegal Parking leads in Brooklyn, Queens and Staten
   Island.
6. **Channels and daily pattern (exact).** ONLINE 55.4%, MOBILE
   18.7%, PHONE 18.0%, UNKNOWN 6.9%, OTHER 1.0%. Daily mean
   11,088; peak Mon 2026-11-16 (13,524), trough Sat 2026-11-28
   (9,189); weekday mean 11,443 vs weekend 10,258.

## Charts

![Agency volume and backlog](outputs/charts/01_agency_volume_open.png)

![Complaint mix](outputs/charts/02_complaint_mix.png)

![Response time by agency](outputs/charts/03_response_time_by_agency.png)

![Backlog age](outputs/charts/04_backlog_age.png)

![Grid hotspots](outputs/charts/05_grid_hotspots.png)

## Methods in brief

Complaint types are case-normalised (`upper(trim(...))`, display
label = most frequent raw variant, mapping published). Response time
counts only `status = 'Closed'` with `created ≤ closed ≤ fetch`;
exclusions are counted in `data/processed/data_quality.csv` (exact
Closed-before-created 371, not-Closed-with-date 4,241, due_date
present 978 = 0.29%). Closure-within-1/3/7/14-day shares use the
full sampled group as denominator; the 30-day share (88.3%) uses
only the subset created ≤2026-11-23 (sampled n=12,469) and is
labelled as such everywhere. Backlog = not Closed at fetch; age
buckets ≤30/31–45/>45 days. Sample statistics with n<30 and grid
cells with sampled count <5 are suppressed. Full definitions:
[`docs/methods_and_caveats.md`](docs/methods_and_caveats.md);
Q1–Q6 answers: [`outputs/insights_summary.md`](outputs/insights_summary.md).

## How to run

```bash
python3.12 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python src/data_pipeline.py --offline  # rebuild processed, no network
.venv/bin/python src/data_pipeline.py            # live re-fetch (12 requests)
.venv/bin/python src/make_charts.py              # 5 charts
.venv/bin/streamlit run src/app.py --server.port 8502
.venv/bin/python -m pytest --cov=src --cov-fail-under=30
```

Pins are Day 45 verbatim; `requests` is used for the Socrata fetch,
scikit-learn/scipy are unused (no ML in this project) and kept for
pin consistency. Notebook: `notebooks/analysis.ipynb` (executed,
0 errors). Tests: 30 passed, coverage 70.14% (`--cov=src
--cov-fail-under=30`; `app.py` is exercised by the Streamlit smoke
gate, not pytest).

## Limitations

- Censoring: "Response times cover only requests already Closed at
  2026-12-23. Still-open requests — disproportionately the slow
  ones — have no response time yet, so median-among-closed flatters
  slow agencies. Read it beside % still open and backlog age."
- Seasonality: "November is heating-season onset (HEAT/HOT WATER is
  the #2 complaint type). This cohort describes November, not a
  typical month or a year."
- Counts ≠ rates: "No population denominator is used. A high-count
  borough/ZIP/grid cell is not necessarily a high-rate one, and who
  reports to 311 (channel mix, reporting propensity) shapes the
  map."
- Benchmarks: "1/3/7/14-day closure shares are descriptive
  benchmarks chosen for this dashboard, not NYC SLA targets. No
  official SLA was verified; `due_date` is populated for 0.29% of
  the cohort."
- Sample labelling: "Distributions (response percentiles, backlog
  age, grid cells) come from a deterministic 5% sample
  (`unique_key % 20 = 0`, n=16,621), validated against exact cohort
  shares (max difference 0.363 pp). Volume/mix/backlog-share
  figures are exact full-cohort counts."
- Agency fairness: "Agencies handle different work. Compare mix,
  closure share, response and backlog age together — this is not a
  best/worst league table."
- Drift/provenance: "NYC corrects records over time; a re-fetch will
  not byte-match the committed cache. Provenance is the fetch
  timestamp, queries and row counts in `data/data_source.json`;
  `--offline` reproduces every processed figure from the cache."
- Scope: only agency-directable requests are in the dataset; naive
  NYC timestamps crossing the 2026-11-01 DST fall-back are off by
  ≤1 hour; small agencies (OTI/OOS/EDC) support exact counts only.

## License

MIT — see [`LICENSE`](LICENSE). Data attribution: Source: NYC Open
Data, 311 Service Requests from 2020 to Present (erm2-nwe9),
accessed 2026-12-23; filtering/sampling described in
`data/README.md`.
