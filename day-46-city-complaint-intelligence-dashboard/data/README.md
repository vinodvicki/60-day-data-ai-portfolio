# Data — Day 46 City Complaint Intelligence Dashboard

Source: NYC Open Data, 311 Service Requests from 2020 to Present
(erm2-nwe9), accessed 2026-12-23; filtering/sampling described here.
Endpoint: `https://data.cityofnewyork.us/resource/erm2-nwe9.json`
(anonymous, no key; optional `SOCRATA_APP_TOKEN` env var only).
NYC Local Law 11 of 2012 makes public datasets available without
registration, licence requirement or usage restrictions; the metadata
licence is null by design. The dataset contains only service requests
that can be directed to specific agencies — not all 311 contacts.

## Cohort and layers

- **Cohort (exact):** 332,631 requests created 2026-11-01 to
  2026-11-30 (`created_date >= '2026-11-01T00:00:00' AND created_date
  < '2026-12-01T00:00:00'`), status/`closed_date` as of the fetch
  instant 2026-12-23T14:04:58Z (2026-12-23 09:04:58 America/New_York).
  Label: "November 2026 cohort, status as of 2026-12-23".
- **Layer A — exact aggregates:** 8 group-by CSVs in `raw/` plus a
  conditional-count data-quality query; every group-by was asserted to
  sum exactly to the cohort count 332,631.
- **Layer B — deterministic 5% sample:** `unique_key::number % 20 = 0`,
  16,621 rows (4.9968% of cohort; asserted equal to the sample count
  query, unique keys, all created in November), in
  `raw/nyc311_nov2026_sample.csv.gz` (434,760 bytes). Sample shares
  were validated against exact shares; maximum absolute difference
  0.363 percentage points (borough BRONX) — see
  `processed/sample_validation.csv`.

The 12 query parameter sets are recorded verbatim in
`data_source.json` (`queries`), with row counts, fetch timestamps and
the data-quality exact counts. NYC corrects records over time, so a
re-fetch will not byte-match this cache; `--offline` reproduces every
processed figure from the cache byte-identically.

## Fields fetched / excluded (privacy)

Sample fields fetched (allowlist, exhaustive): `unique_key`,
`created_date`, `closed_date`, `agency`, `complaint_type`,
`descriptor`, `location_type`, `incident_zip`, `borough`, `status`,
`open_data_channel_type`, `latitude`, `longitude`. Coordinates were
rounded to 3 decimal places (`latitude_r3`/`longitude_r3`, ~100 m)
and raw precision dropped before any file write. `agency_name` comes
only from the lookup aggregate. `unique_key` is committed because it
is the public record ID needed to audit the modulo sample.

Never fetched: `incident_address`, `street_name`, `cross_street_1/2`,
`intersection_street_1/2`, `landmark`, `park_facility_name`, `bbl`,
`location`, `x/y_coordinate_state_plane`, `taxi_pick_up_location`,
`resolution_description`, `descriptor_2`, plus lean skips (`city`,
`address_type`, `facility_type`, `community_board`,
`council_district`, `police_precinct`,
`resolution_action_updated_date`, `due_date` per row — counted only
in the exact data-quality aggregate: 978 present, 0.29%). Spatial
analysis is borough / ZIP / 0.01-degree grid-cell level only; grid
cells with sampled count < 5 are suppressed. No address-level output.

## Files and sizes

`raw/`: 8 aggregate CSVs (89–24,806 bytes) + sample gzip
(434,760 bytes). `processed/`: 15 CSVs (132–15,970 bytes).
`data/` total is under 0.55 MB; every file is under 1 MB, inside the
portfolio data-commit rule (<1 MB/file, <5 MB/day). `.gitignore`
does not exclude any part of `data/`.

## Regeneration

```bash
python src/data_pipeline.py            # live fetch (12 requests) + build
python src/data_pipeline.py --offline  # rebuild processed from cache, no network
```

Offline mode never rewrites `data_source.json`. Timestamps in the
source are naive NYC wall-clock; the fetch instant is stored in UTC
and America/New_York local time for age/duration maths. DST ended
2026-11-01, so durations crossing fall-back are off by at most 1 hour
(negligible at day scale).
