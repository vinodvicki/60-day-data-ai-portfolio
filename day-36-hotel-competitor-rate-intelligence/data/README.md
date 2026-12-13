# Day 36 data — provenance and slim extract

**Source:** Antonio, N., de Almeida, A. & Nunes, L. (2019). "Hotel booking
demand datasets." *Data in Brief*, 22, 41–49. DOI 10.1016/j.dib.2018.11.126.
Open access **CC BY 4.0**; downloaded from the TidyTuesday mirror
(`https://raw.githubusercontent.com/rfordatascience/tidytuesday/main/data/2020/2020-02-11/hotels.csv`,
16,855,599 bytes, SHA-256 in `data_source.json`). Attribution travels with
the extract. No scraping of any competitor, OTA or website was done; `adr`
is the achieved/booked per-night PMS rate, not a published rack/BAR rate.

**Anchors asserted on live fetch** (fail loudly on drift): 119,390 × 32;
Resort 40,060 / City 79,330; arrivals 2015-07-01–2017-08-31 (26 arrival
months); Check-Out 75,166, Canceled 43,017, No-Show 1,207; `adr` min −6.38,
max 5,400; `adr ≤ 0` 1,960 bookings of which **1,747 Check-Out** (the brief's
1,067 was a miscount — its 2,781 room-nights figure is correct; measured
value asserted, correction documented in README); `adr > 1,000` exactly 1
booking, 0 Check-Out; zero-night 715 (680 Check-Out); TA/TO 97,870; Direct
channel 14,645; GDS 193 (City only); Undefined channel 5, segment 2,
meal 1,169 (all Resort); Non Refund 14,587 (99.36% did not stay);
Refundable 162; exact-duplicate rows 31,994, kept and counted, never
deduplicated.

**Slim extract** (`raw/bookings_slim_{2015,2016,2017}.csv.gz`, each < 1 MB,
gzip `mtime=0`, original row order within year): exactly 14 columns —
`hotel`, `is_canceled`, `reservation_status`, `lead_time`, `arrival_date`
(built from the four arrival-date parts, then dropped),
`stays_in_weekend_nights`, `stays_in_week_nights`, `meal`, `market_segment`,
`distribution_channel`, `reserved_room_type`, `deposit_type`,
`customer_type`, `adr`.

**Dropped, with rationale:** `country`, `agent`, `company`
(fairness/identity — no individual-guest or intermediary pricing);
`assigned_room_type` (settled at/after check-in; the guest-facing comparison
uses `reserved_room_type`); party/history/request/parking/waiting/
booking-changes fields and `reservation_status_date` (not used by any
analysis question — no clutter). `reservation_status` is kept for the
realised/booked population split and audit only.

**Full raw** `raw/hotels.csv` is git-ignored by exact path and deleted after
the live build (before validate); the slim parts are committed (`.gitignore`
must not exclude `data/`). All processed outputs are computed from the slim
extract re-read from disk, so `python src/data_pipeline.py --offline`
rebuilds the 13 processed CSVs byte-identically (floats rounded 6 dp).
`--synthetic` (seed 42) is a labelled fallback only and refuses to clobber
live outputs without `--output-dir`.
