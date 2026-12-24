# Data — Day 47 Restaurant Food Safety Inspection Analytics

Source: NYC Open Data, DOHMH New York City Restaurant Inspection
Results (43nn-pn8j), accessed 2026-12-24; window/sampling/filtering
described below. Endpoint:
`https://data.cityofnewyork.us/resource/43nn-pn8j.json` (anonymous, no
key; optional `X-App-Token` from env var `SOCRATA_APP_TOKEN` only).

**Licence:** NYC Local Law 11 of 2012 — public datasets are available
without registration, licence requirement or usage restrictions; the
metadata licence is null by design. Attribute the source and describe
the window/sampling/filtering (this file).

## Window and layers

Inspections dated Jan 2025–Nov 2026 (23 complete months,
`2025-01-01 <= inspection_date < 2026-12-01`), extract as of
2026-12-24, **active establishments only** (rolling ~3-year,
active-only source; closed/inactive restaurants drop out entirely,
history included). December 2026 is incomplete and excluded.
1900-01-01 sentinel rows (permit applicants never inspected; 4,164
whole-table at fetch) are excluded by the window.

**Grain warning:** one source row = one violation citation.
Score/grade/action repeat on every citation row of an inspection. A
row count is a citation count, never an inspection or restaurant
count, unless explicitly deduplicated.

- **Layer A — exact SoQL aggregates** over the full window:
  174,133 citation rows, 26,272 distinct CAMIS at fetch
  (2026-12-24T14:16:58Z, `record_date` max 2026-12-23). Headline
  volume/mix/citation findings come from here; no sampling error.
- **Layer B — deterministic CAMIS-cluster sample** for
  inspection-grain analysis: window plus `camis::number % 10 = 0`,
  ordered by `inspection_date, camis, inspection_type,
  violation_code`, single page (`$limit=50000`): 17,684 citation
  rows (10.16% of window rows) / 2,637 CAMIS (10.04% of
  establishments), collapsing to 5,463 inspections. Modulo on CAMIS
  keeps all rows of sampled establishments, preserving
  repeat/re-inspection linkage. It is deterministic and
  reproducible, **not** a designed random sample. Sample-vs-exact
  citation-share validation max difference is 1.785 pp (borough
  Queens), above the plan's 1.0 pp gate — published in
  `processed/sample_validation.csv` and flagged wherever sample
  borough/cuisine comparisons appear.

Live fetch = 18 requests (queries verbatim in `data_source.json`):
window count, 13 Layer A group-bys, sentinel count,
`max(record_date)`, sample count, sample rows. Every Layer A
group-by sums exactly to the window row count (asserted in the
pipeline); sample rows fetched equal the sample count query.

## Fields: allowlist and privacy exclusions

Fetched/committed for the sample (exhaustive): `camis`, `boro`,
`zipcode`, `cuisine_description`, `inspection_date`,
`inspection_type`, `action` (mapped in memory to `action_category`
before any file write — raw long text is **not** committed in the
sample), `violation_code`, `critical_flag`, `score`, `grade`,
`grade_date`, plus derived `source_row` (sequential index in fetch
order, committed for traceability). Violation descriptions come
only via the Layer A lookup table (`raw/violation_lookup.csv`).

Never fetched: `dba` (name), `building`, `street`, `phone`,
`latitude`, `longitude`, `location`, `bin`, `bbl`, `nta`,
`census_tract`, `community_board`, `council_district`, per-row
`record_date` (only its max is recorded), computed-region fields.
Name/address/phone are public business data, but are not fetched or
committed anyway: the analysis needs none of them and a committed
name+address+score table is exactly the raw material for the
unsupported safety ranking this project refuses to build. Spatial
analysis is borough/ZIP aggregation only; no point mapping, no
CAMIS-level browsing in the dashboard.

`camis` is committed (public permit ID, re-identifiable via the
source — **pseudonymous, not anonymous**; accepted because repeat
linkage is the core analysis). `camis`/`zipcode` are text end-to-end.

## Files

- `data_source.json` — provenance: dataset, endpoint, attribution,
  window, fetch timestamp, `record_date_max`, sentinel count, window
  and sample counts/shares, the 18 query parameter sets verbatim,
  fields fetched/committed/excluded, `synthetic: false`, licence and
  drift notes. Offline mode reads it, never rewrites it.
- `raw/` — 13 Layer A aggregate CSVs (`monthly_counts`,
  `borough_counts`, `borough_critical`, `inspection_type_counts`,
  `grade_row_counts`, `critical_flag_counts`, `action_counts`,
  `violation_code_counts`, `violation_lookup`, `cuisine_counts`,
  `zip_counts`, `month_critical`, `month_inspection_type`) plus
  `nyc_restaurant_inspections_sample.csv.gz` (186,706 bytes).
- `processed/` — 17 CSVs + `inspections_sample.csv.gz`
  (83,887 bytes; one row per sample inspection, aggregates only in
  the app, never displayed as rows). See `docs/methods_and_caveats.md`
  for definitions and denominators.

Sizes at fetch: every committed data file < 1 MB; `data/` total
441,286 bytes (< 5 MB). No column-drop contingency was needed.

## Regeneration

```bash
python src/data_pipeline.py            # live fetch (18 requests) + processed
python src/data_pipeline.py --offline  # rebuild processed from raw cache
```

`--offline` needs no network, rebuilds processed files
byte-identically (stable sorts with `source_row` tie-break, 6-dp
floats, gzip `mtime=0`), and does not touch `data_source.json`.
Scores are updated after adjudication and the extract updates daily;
a live re-fetch will not byte-match the committed cache. Provenance
is the fetch timestamp, queries and row counts in
`data_source.json`.
