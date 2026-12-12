# Power BI Pack — Day 35 Cancellation Risk

Data: Antonio, N., de Almeida, A. & Nunes, L. (2019), *Hotel booking demand
datasets*, Data in Brief 22, 41–49 (CC BY 4.0), via TidyTuesday.
No fabricated .pbix: Power BI cannot run in this repo/CI. The deliverable is
a star-schema-ready fact CSV plus DAX definitions a BI analyst can paste in.

## Fact table
`data/processed/powerbi_fact_risk_daily.csv` — one row per
arrival_date × hotel × period: `bookings`, `did_not_stay`,
`mean_predicted_risk` (test period only; blank for train rows so in-sample
scores are never presented as predictions), `observed_rate`.
Suggested dimensions: DimDate (arrival_date), DimHotel (hotel),
DimPeriod (train/test). Join `risk_tiers.csv` and
`segment_performance.csv` as small reference tables for tier/segment pages.

## DAX measures (paste-ready)
```dax
Bookings = SUM ( FactRiskDaily[bookings] )
Did Not Stay = SUM ( FactRiskDaily[did_not_stay] )
Did-Not-Stay Rate = DIVIDE ( [Did Not Stay], [Bookings] )
Mean Predicted Risk =
    AVERAGEX ( FactRiskDaily, FactRiskDaily[mean_predicted_risk] )
Calibration Gap = [Did-Not-Stay Rate] - [Mean Predicted Risk]
Expected Stays (test period) =
    SUMX ( FactRiskDaily, FactRiskDaily[bookings]
        * ( 1 - FactRiskDaily[mean_predicted_risk] ) )
```
Notes: filter `period = "test"` for any predicted-risk visual; label every
predicted visual "day-prior score, Jan–Aug 2017 test period"; never build a
guest-level page from this pack — it is aggregate by construction.
