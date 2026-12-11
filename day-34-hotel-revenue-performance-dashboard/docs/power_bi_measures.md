# Power BI-ready pack — Day 34

This pack is **import-ready and was not run in Power BI; no .pbix file
is built or claimed**. Power BI cannot run in this repo/CI, so the
deliverable is the Streamlit executive dashboard plus this star-schema
CSV pack with DAX measure definitions mirroring
`docs/kpi_definitions.md`.

Data: Antonio, N., de Almeida, A. & Nunes, L. (2019). Hotel booking
demand datasets. *Data in Brief*, 22, 41–49. DOI 10.1016/j.dib.2018.11.126
(CC BY 4.0), via the TidyTuesday mirror (2020-02-11). ADR and revenue
are in currency units as recorded. Occupancy and RevPAR are not observed in this dataset (no room inventory); only the labelled occupancy index and scenario measures below are defined.

## Star schema (data/processed/)

| File | Grain | Keys / notes |
|---|---|---|
| `powerbi_fact_daily.csv` | Day × hotel (night-date grain) | `date_key` (YYYYMMDD), `hotel_key`; measures: occupied_room_nights, adr_eligible_room_nights, revenue_proxy, adr, occupancy_index, is_edge_truncated |
| `dim_hotel.csv` | Hotel | `hotel_key`, hotel, occupancy_reference_daily (Resort 183, City 224), reference window |
| `dim_channel.csv` | Distribution channel | `channel_key`, distribution_channel |
| `dim_segment.csv` | Market segment | `segment_key`, market_segment |

The fact table is generated from the same frame as
`daily_night_kpis.csv`; a test asserts their occupied-room-night and
revenue totals agree, so the pack cannot drift from the dashboard.
Channel/segment dimensions describe the arrival-cohort mix tables
(`channel_segment_mix.csv`); the daily fact is night-date grain, so
channel/segment slicing of daily measures is not offered — the grains
are kept separate on purpose.

## Import steps

1. Get Data → Text/CSV for each of the four files above.
2. Relate `powerbi_fact_daily[hotel_key]` → `dim_hotel[hotel_key]`
   (many-to-one, single direction).
3. Mark `powerbi_fact_daily[night_date]` as the date column (or build
   a date table on `date_key`).
4. Create the measures below. Filter `is_edge_truncated = FALSE` for
   headline pages.
5. Add a what-if parameter `Assumed Rooms` (10–1000, step 10) for the
   scenario measures; label every visual using them
   "scenario — assumes N rooms (not in source data)".

## DAX measures

```dax
Occupied Room Nights =
SUM ( powerbi_fact_daily[occupied_room_nights] )

ADR Eligible Room Nights =
SUM ( powerbi_fact_daily[adr_eligible_room_nights] )

Rooms Revenue Proxy =
SUM ( powerbi_fact_daily[revenue_proxy] )

ADR =
DIVIDE ( [Rooms Revenue Proxy], [ADR Eligible Room Nights] )

Occupancy Reference Daily =
-- Per-hotel constant from dim_hotel (Resort 183, City 224);
-- 95th-percentile daily occupied room-nights, 2015-08-01..2017-08-31.
SELECTEDVALUE ( dim_hotel[occupancy_reference_daily] )

Days In Selection =
DISTINCTCOUNT ( powerbi_fact_daily[night_date] )

Occupancy Index =
-- 95th-percentile day = 100. Not observed occupancy: the source has
-- no room inventory. Never average across hotels (references differ).
DIVIDE (
    100 * [Occupied Room Nights],
    [Occupancy Reference Daily] * [Days In Selection]
)

Scenario Occupancy =
-- Assumption-driven: Assumed Rooms is a what-if parameter, not data.
DIVIDE (
    [Occupied Room Nights],
    [Assumed Rooms Value] * [Days In Selection]
)

Scenario RevPAR =
-- Assumption-driven. Not exactly ADR x scenario occupancy, because
-- ADR excludes adr <= 0 nights while occupied room-nights include them.
DIVIDE (
    [Rooms Revenue Proxy],
    [Assumed Rooms Value] * [Days In Selection]
)

Max Daily Occupied Room Nights =
MAXX (
    VALUES ( powerbi_fact_daily[night_date] ),
    CALCULATE ( [Occupied Room Nights] )
)

Scenario Assumption Impossible =
-- TRUE when assumed rooms are below the busiest observed day, so
-- scenario occupancy would exceed 100% on that day.
[Assumed Rooms Value] < [Max Daily Occupied Room Nights]
```

Arrival-cohort measures (cancellation rate, channel/segment shares)
come from `cancellation_summary.csv` and `channel_segment_mix.csv` as
pre-aggregated tables; import them as separate summary tables and use
simple share measures, e.g.
`Cancellation Rate = DIVIDE(SUM(cancellation_summary[canceled_or_no_show_n]), SUM(cancellation_summary[n]))`
filtered to one dimension at a time, with `n` shown beside every rate.
