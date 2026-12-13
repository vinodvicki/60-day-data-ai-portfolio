# Day 36 — Power BI pack: facts + DAX (no `.pbix` built or claimed)

Power BI cannot run in this repo/CI; the deliverable is star-schema-ready
CSVs plus paste-ready DAX. **No `.pbix` is built, tested or claimed.**
All ADR values are currency units as recorded; `adr` is achieved PMS rate,
not a published rack/BAR rate; two properties in different markets are not
a competitor set; channel gaps are gross (no commissions), never net.

## Facts

**`data/processed/powerbi_fact_rate_monthly.csv`** — one rate fact with a
`population` column (`realised` / `booked`), grain arrival_month × hotel ×
distribution_channel × market_segment × reserved_room_type. Additive columns
only: `bookings`, `eligible_bookings`, `room_nights`, `sum_adr_nights`
(Σ adr×nights over eligible), `sum_adr` (Σ adr over eligible),
`did_not_stay_bookings`. **No precomputed ADR measure-source column** — ADR
derives from sums so slicers stay correct; every DAX measure filters
`population` explicitly. Median ADR is non-additive and absent from the fact
(precomputed reference in the other processed CSVs only).

**`data/processed/powerbi_fact_forecast_monthly.csv`** — month × hotel ×
method: `actual_adr`, `forecast_adr`, `interval_low`, `interval_high`,
`is_forecast`, `is_headline`, `backtest_pooled_mape_pct`. Actual and
forecast are never in one unlabelled column. Sep–Dec 2017 is a scenario,
not a promise.

**Dimensions** are derivable from fact columns (no dimension CSVs, no
clutter): DimDate (arrival_month), DimHotel, DimChannel, DimSegment,
DimRoomType (anonymised code — label it exactly that; within-hotel only).

## DAX measures (paste-ready; each carries its caveat)

```dax
-- Realised ADR: headline, room-night-weighted. Currency units as recorded.
Realised ADR =
CALCULATE (
    DIVIDE ( SUM ( FactRate[sum_adr_nights] ), SUM ( FactRate[room_nights] ) ),
    FactRate[population] = "realised"
)

-- Booked ADR: on-books sensitivity only; cancelled rates were never realised.
Booked ADR =
CALCULATE (
    DIVIDE ( SUM ( FactRate[sum_adr_nights] ), SUM ( FactRate[room_nights] ) ),
    FactRate[population] = "booked"
)

-- Booking-weighted mean ADR: secondary, always labelled, never shown alone.
Booking-Weighted Mean ADR =
CALCULATE (
    DIVIDE ( SUM ( FactRate[sum_adr] ), SUM ( FactRate[eligible_bookings] ) ),
    FactRate[population] = "realised"
)

-- Rate Index vs Market: hotel filter removed, same month. Two-property
-- market (=100), never ARI/MPI/RGI (no comp set, no occupancy).
Rate Index vs Market =
VAR HotelADR = [Realised ADR]
VAR MarketADR =
    CALCULATE ( [Realised ADR], REMOVEFILTERS ( FactRate[hotel] ) )
RETURN
    DIVIDE ( HotelADR, MarketADR ) * 100

-- Channel Parity vs Direct: gross achieved-rate gap, never net revenue.
Channel Parity vs Direct =
VAR ChannelADR = [Realised ADR]
VAR DirectADR =
    CALCULATE (
        [Realised ADR],
        REMOVEFILTERS ( FactRate[distribution_channel] ),
        FactRate[distribution_channel] = "Direct"
    )
RETURN
    DIVIDE ( ChannelADR, DirectADR ) * 100

-- Room-Type Premium vs Base: base code A at both hotels (measured modal
-- code among eligible realised bookings; documented constant per hotel).
-- Anonymised codes: within-hotel only, no cross-hotel comparison.
Room-Type Premium vs Base =
VAR CodeADR = [Realised ADR]
VAR BaseADR =
    CALCULATE (
        [Realised ADR],
        REMOVEFILTERS ( FactRate[reserved_room_type] ),
        FactRate[reserved_room_type] = "A"
    )
RETURN
    ( DIVIDE ( CodeADR, BaseADR ) - 1 ) * 100

-- YoY ADR %: matched months only (14); partial years never compared.
-- Requires a contiguous DimDate month column related to arrival_month.
YoY ADR % =
VAR CurrentADR = [Realised ADR]
VAR PriorADR =
    CALCULATE ( [Realised ADR], DATEADD ( DimDate[Month], -12, MONTH ) )
RETURN
    ( DIVIDE ( CurrentADR, PriorADR ) - 1 ) * 100

-- Did-Not-Stay Rate: selection visibility next to every realised ADR.
Did-Not-Stay Rate =
CALCULATE (
    DIVIDE ( SUM ( FactRate[did_not_stay_bookings] ), SUM ( FactRate[bookings] ) ),
    FactRate[population] = "booked"
)

-- Eligible Share: share of realised bookings entering ADR (complimentary-
-- type stays sit in the excluded set; see cleaning_audit.csv).
Eligible Share =
CALCULATE (
    DIVIDE ( SUM ( FactRate[eligible_bookings] ), SUM ( FactRate[bookings] ) ),
    FactRate[population] = "realised"
)
```

Median ADR is explicitly non-additive: it cannot be a DAX aggregation over
this fact and is published only as a precomputed reference column in
`monthly_adr_index.csv` / slice tables.
