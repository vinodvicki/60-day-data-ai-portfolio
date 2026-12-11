# Data — Day 34 Hotel Revenue Performance Dashboard

## Source and licence

Data: Antonio, N., de Almeida, A. & Nunes, L. (2019). Hotel booking
demand datasets. *Data in Brief*, 22, 41–49. DOI 10.1016/j.dib.2018.11.126
(CC BY 4.0), via the TidyTuesday mirror (2020-02-11).

- Primary fetch (canonical, keyless):
  `https://raw.githubusercontent.com/rfordatascience/tidytuesday/main/data/2020/2020-02-11/hotels.csv`
- Fetched 2026-12-11: **16,855,599 bytes**, SHA-256
  `7c2ae42a7353905ea136e5c2287f17c92c5435826598bfbb8491c6f0c7b1fc06`.
  Full fetch record: `data/data_source.json` (measured values only).
- Shape/anchors asserted on fetch: **119,390 rows × 32 columns** =
  Resort Hotel 40,060 + City Hotel 79,330; arrivals 2015-07-01–2017-08-31;
  is_canceled = 1 total **44,224 (37.0%)**; reservation_status Check-Out
  75,166 / Canceled 43,017 / No-Show 1,207.
- Provenance fallback (only if the primary fetch fails after 3
  attempts): Europe PMC supplementary zip for PMC6297060 — unzip,
  identify H1/H2, reconcile 40,060/79,330 before use. Synthetic
  (seed 42) only after both real routes fail; it is labelled, written
  to `data/raw/bookings_synthetic.json` (git-ignored), and refuses to
  clobber live outputs without an explicit `--output-dir`.

Occupancy and RevPAR are not observed in this dataset (no room
inventory); occupancy index and scenario figures are labelled as
defined in `docs/kpi_definitions.md`. ADR and revenue are in currency
units as recorded (currency not stated in the source).
ADR/revenue phrase: currency units as recorded.

## Raw-data decision (why hotels.csv is not in this folder)

Committed data must stay under 1,000,000 bytes per file and 5,000,000
bytes per `data/` total. The raw file is 16,855,599 bytes, so:

1. The pipeline downloads it to `data/raw/hotels.csv`, which
   `.gitignore` lists by exact path (never a broad `data/` exclude).
2. The first transform writes the committed **slim extract** below —
   the offline source of truth. All processed aggregates are computed
   from the slim extract re-read from disk, so live and offline builds
   are identical by construction.
3. **`data/raw/hotels.csv` is deleted from the working tree before
   validation** (the validator walks `data/` ignoring `.gitignore`).
   It is re-fetchable with one command (below) and the recorded
   SHA-256 proves what was used. If a re-fetch hash differs from the
   recorded hash, flag it — never silently accept changed upstream
   data.

Re-fetch / rebuild:

```bash
python src/data_pipeline.py            # live: download, slim, aggregates
rm data/raw/hotels.csv                 # before validate (see above)
python src/data_pipeline.py --offline  # rebuild processed from slim parts
python src/data_pipeline.py --use-cache  # alias of --offline
```

Offline rebuilds never rewrite `data_source.json` (a rebuild is not a
fetch) and reproduce every processed CSV byte-identically.

## Slim extract (committed)

Split by arrival year, gzip with `mtime=0`, rows sorted by
(hotel, arrival_date, booking_id), adr written at 2 dp:

| File | Rows | Bytes |
|---|---|---|
| `raw/bookings_slim_2015.csv.gz` | 21,996 | 217,918 |
| `raw/bookings_slim_2016.csv.gz` | 56,707 | 655,550 |
| `raw/bookings_slim_2017.csv.gz` | 40,687 | 487,991 |

Total slim rows = 119,390 (asserted; no rows dropped). Columns (the 27
listed in plan §3.3, in order): booking_id (0-based original row
index), hotel, is_canceled, lead_time, arrival_date (constructed ISO
date), stays_in_weekend_nights, stays_in_week_nights, adults,
children, babies, meal, country, market_segment,
distribution_channel, is_repeated_guest, previous_cancellations,
reserved_room_type, assigned_room_type, booking_changes, deposit_type,
days_in_waiting_list, customer_type, adr,
required_car_parking_spaces, total_of_special_requests,
reservation_status, reservation_status_date.

Dropped vs raw: arrival_date_year/month/week_number/day_of_month
(folded into arrival_date after validation), previous_bookings_not_canceled,
agent, company (unused; NULL-string IDs).

Validation notes (measured): the constructed arrival date is a real
calendar date for every row; the source `arrival_date_week_number`
disagrees with the ISO week of the constructed date on **64,054** rows
(the source convention is not ISO), so the constructed date wins and
all weeks in this project are ISO weeks derived from it. `children`
contains 4 "NA" strings, filled to 0 and counted. `country` contains
488 "NULL" strings, kept as the category "NULL".

## Processed files (data/processed/, 15 files)

| File | Grain |
|---|---|
| `kpi_summary.csv` | Hotel (+ both-hotels-combined row) |
| `daily_night_kpis.csv` | Hotel × night-date (806 dates × 2, edge rows flagged) |
| `weekly_night_kpis.csv` | Hotel × ISO week (night grain; WoW + 4-week rolling, complete weeks) |
| `monthly_night_kpis.csv` | Hotel × month (night grain; YoY in Jul 2016–Aug 2017 overlap only) |
| `arrival_cohort_weekly.csv` | Hotel × ISO arrival week (cohort grain) |
| `cancellation_summary.csv` | Hotel × slice dimension × category (cohort grain, n + small_n) |
| `channel_segment_mix.csv` | Hotel × taxonomy × category (channel, segment, top-10 country + Other) |
| `weekday_profile.csv` | Hotel × weekday (night grain, non-edge dates) |
| `lead_time_los_summary.csv` | Hotel (+ channel rows) |
| `cleaning_audit.csv` | Check × hotel |
| `forecast_benchmark.csv` | Hotel × backtest week (52 × 2) + summary rows |
| `powerbi_fact_daily.csv` | Day × hotel with date/hotel keys |
| `dim_hotel.csv`, `dim_channel.csv`, `dim_segment.csv` | Dimension rows |

Formatting: deterministic sorts with explicit tie-breaks, LF endings,
ISO dates, counts as integers, ADR/revenue at 2 dp, rates/shares as
proportions at 6 dp, no timestamps inside processed CSVs. Measured
`data/` total with the raw file deleted: **1,667,920 bytes** (largest
file 655,550 bytes) — inside the 1 MB/file and 5 MB total caps.

## Grains, cleaning, edge truncation

Night-date grain vs arrival-cohort grain, the pre-registered cleaning
rules with measured counts (680 zero-night Check-Out bookings; 1,067
adr ≤ 0 Check-Out bookings covering 2,781 room-nights; 0 Check-Out
bookings with adr > 1000 — the single adr = 5,400 booking is Canceled),
edge truncation (night-dates before 2015-08-01 / after 2017-08-31
flagged), and the occupancy-index reference (Resort 183, City 224
occupied room-nights/day) are defined in `docs/kpi_definitions.md`.
