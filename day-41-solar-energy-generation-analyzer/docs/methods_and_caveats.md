# Day 41 methods and caveats

## What is measured, what is modelled

- **Measured:** SMARD filter 4068 realised PV generation for Germany
  (hourly MWh = mean MW), Bundesnetzagentur, CC BY 4.0. This is grid
  **feed-in**: behind-the-meter self-consumption is not in it, so it
  understates total PV production, and a rising self-consumption
  share would masquerade as slower fleet growth. Night floor
  ≈53 MWh/h is metering noise, kept as-is. Filter 125 is the
  forecast and is never used (it would be circular).
- **Modelled:** Open-Meteo archive ERA5 reanalysis weather at five
  city grid cells (Hamburg, Berlin, Cologne, Frankfurt, Munich),
  CC BY 4.0. Radiation is global horizontal irradiance (GHI), not
  panel-plane irradiance; ERA5 is reanalysis, not station data.
  City yield is derived modelling on top of modelled weather.

## Timezone handling (a verified trap)

Open-Meteo is always requested with `timezone=UTC`. Its
`Europe/Berlin` option applies a fixed +01:00 offset even in summer,
labelling the 11:00 UTC radiation peak 12:00 instead of the true
13:00 CEST and shifting daily aggregates by one hour. All Berlin-day
aggregation is done in pandas from UTC timestamps; DST days keep
their 23/25 hours (counted in `hours`, never padded). The weather
request starts 2023-12-31 UTC so Berlin 2024-01-01 is complete.
SMARD timestamps are epoch-ms UTC interval starts, aggregated the
same way. Daily totals match SMARD day-resolution blocks to 0.00%
on three spot-checked days.

## Capacity-growth confound

German PV capacity grows fast enough that raw generation trends up
even in identical weather. Two handlings, both mandatory:

1. **Capacity-factor proxy:**
   `cf_proxy = daily_MWh / (24 × P99 of hourly MWh over the trailing
   365 Berlin days ending that day, inclusive)` (numpy percentile,
   linear interpolation; 2023 warm-up fetch gives a full window from
   2024-01-01; 180-day minimum-history guard retained). Labelled a
   proxy always: P99 hourly output is weather-dependent and below
   nameplate, so the proxy overstates true capacity factor and lags
   fleet growth. No future lookahead.
2. **Trend term** `days_since_start / 365.25` in the ridge, reported
   as implied %/yr fleet growth (+14.44 GWh/day/yr ≈ 7.7% of the
   train mean) with the caveat that it also absorbs curtailment,
   self-consumption share and efficiency drift.

The radiation-vs-generation scatter coloured by year shows the
confound directly instead of hiding it.

## Yield definitions (two quantities, never mixed)

- **Modelled city specific yield:** `kWh/kWp/day = radiation
  (kWh/m²/day) × PR`, **PR = 0.80 assumed and labelled** everywhere,
  with 0.75/0.85 sensitivity columns. Weather-only comparison; no
  city-level measured generation exists. Not a site survey or
  production estimate: tilt, azimuth, shading, inverter and soiling
  losses are all inside the single assumed PR.
- **Realised national yield:** per-year totals ratio and regression
  slope of daily GWh per kWh/m² of 5-city mean radiation, plus the
  CF proxy. 2026 is a partial year (to 2026-12-17) and its mean
  radiation/yield are seasonally flattered.

The 5-city weather mean is a simple unweighted mean. The PV fleet is
concentrated in the south/east, so this is a proxy for
fleet-weighted irradiance, not the thing itself; no weights were
invented without a sourced capacity-by-region table. Station-vs-fleet
mismatch is why per-city correlations (Frankfurt 0.947 highest,
Munich 0.908 lowest) must not be read as city yield rankings.

## Correlations and holdout

Pearson r of daily GWh vs radiation/daytime-cloud/temperature:
pooled, per calendar year (detrended read), and per-city radiation;
n stated in `correlations.csv`. Daytime cloud = mean cloud % over
hours with radiation > 0.

Holdout is a chronological 80/20 split (train 865 days,
2024-01-01 to 2026-05-14; test 217 days, 2026-05-15 to
2026-12-17). The test block is seasonally narrow (late spring into
winter), so metrics are not annual-average skill. Models, all
closed-form numpy: (a) seasonal-naïve = generation 364 days earlier;
(b) radiation-only OLS; (c) ridge with radiation + daytime cloud +
temperature + trend + annual Fourier K=2, features standardised on
train only, alpha = 1.0 frozen, intercept unpenalised. No tuning on
test; scikit-learn is pinned for portfolio parity only and fits
nothing. Metrics: MAE, RMSE, WAPE, R², bias (mean predicted −
actual). Winner = lowest WAPE, pre-registered; ties within 0.05 pp
go to the simpler model. Coefficient signs are reported as estimated
(cloud shrinks toward zero next to radiation; temperature is small
and positive here) — no story is forced.

## What this is not for

Not a rooftop/site yield estimate, not a production guarantee, not
grid-operation or trading advice, and not a measure of total German
PV production (self-consumption excluded). Reproducibility:
`python src/data_pipeline.py --offline` rebuilds every processed CSV
from committed raw data byte-identically; provenance (URLs, snapped
coordinates, hashes, window) is in `data/data_source.json`.
