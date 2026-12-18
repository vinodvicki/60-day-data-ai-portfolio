# Day 41 data — provenance and layout

All data is real (`synthetic: false` in `data_source.json`), fetched
live once on 2026-12-18. Analysis window **2024-01-01 to
2026-12-17** Europe/Berlin days (1,082 rows) — the last complete
Berlin day present in both sources. SMARD hourly additionally covers
2023 as warm-up for the capacity-factor proxy only.

## Sources and licences

- **SMARD (Bundesnetzagentur)**, filter 4068 (realised PV generation,
  DE), hourly. CC BY 4.0, attribution "Bundesnetzagentur | SMARD.de".
  Measured grid feed-in; excludes behind-the-meter self-consumption.
  Index: `https://www.smard.de/app/chart_data/4068/DE/index_hour.json`;
  blocks: `.../4068_DE_hour_{ts}.json`. Values are MWh per hour
  (= mean MW), epoch-ms UTC interval start. Future null hours in the
  newest block are trimmed; the ≈53 MWh/h night floor is metering
  noise, kept as-is. Daily totals cross-checked against SMARD
  day-resolution blocks (2024-06-15, 2025-06-15, 2026-06-15):
  0.00% difference on all three.
- **Open-Meteo archive (ERA5 reanalysis — modelled, not station
  observations)**, hourly `shortwave_radiation` (GHI, W/m²,
  preceding-hour mean), `cloud_cover` (%), `temperature_2m` (°C) for
  Hamburg, Berlin, Cologne, Frankfurt, Munich. CC BY 4.0,
  attribution to Open-Meteo; free tier non-commercial. Always
  requested with `timezone=UTC` (the API's `Europe/Berlin` option
  applies a fixed +01:00 offset and shifts summer days by one hour);
  Berlin-day aggregation is done in pandas. The request starts
  2023-12-31 UTC so Berlin 2024-01-01 (which begins 2023-12-31
  23:00 UTC) is complete. API-snapped coordinates, elevations, exact
  URLs and raw-cache SHA-256 hashes are in `data_source.json`.

## Committed files (each <1 MB, total <5 MB)

Raw (`data/raw/`):

- `smard_de_pv_hourly_{2023,2024,2025,2026}.csv` — hourly feed-in
  split by Berlin year (34,728 rows total):
  `timestamp_utc,generation_mwh`.
- `openmeteo_city_daily_weather.csv` — 5,410 city-days:
  `date,city,radiation_kwh_m2_day,daytime_cloud_pct,temp_mean_c,hours`.
  Radiation = Σ hourly W/m² / 1000; daytime cloud = mean cloud % over
  hours with radiation > 0; DST days keep 23/25 hours in `hours`.

Processed (`data/processed/`, rebuilt byte-identically by
`python src/data_pipeline.py --offline`):

- `daily_solar.csv` — national daily feed-in (MWh/GWh, peak MW and
  Berlin peak hour, hours), CF proxy + trailing P99, and the
  unweighted 5-city mean weather.
- `city_daily_yield.csv` — per-city weather plus modelled yield
  kWh/kWp/day at PR 0.75/0.80/0.85 (PR assumed).
- `monthly_yield_by_city.csv` — monthly mean daily and total
  modelled yield by city (partial months carry a `days` count).
- `annual_realised_yield.csv` — per-year realised GWh per kWh/m²
  (totals ratio + regression slope), correlation, mean CF proxy.
  2026 is partial (351 days).
- `hourly_profile.csv` — mean/median MW by season and Berlin hour.
- `correlations.csv` — Pearson r pooled, per year, per city.
- `regression_coefficients.csv` — OLS/ridge coefficients, raw and
  standardised.
- `holdout_metrics.csv`, `holdout_predictions.csv` — chronological
  80/20 holdout (train to 2026-05-14, test 2026-05-15 to
  2026-12-17), MAE/RMSE/WAPE/R²/bias, winner flagged.

## Cache and regeneration

Raw hourly weather JSON (`data/raw/openmeteo_hourly_*.json`,
~0.8 MB/city) is cache-only and gitignored by exact pattern; it is
regenerable from the URLs in `data_source.json`, whose SHA-256
hashes pin the fetched bytes. The fetched cache was removed from
the day tree after aggregation (the orchestrator's data-size check
walks `data/` without honouring `.gitignore`); a live pipeline run
recreates it. `--offline`/`--use-cache` rebuilds all
processed CSVs from the committed raw CSVs with no network and does
not modify `data_source.json`. A labelled synthetic fallback
(seed 42, `data/raw/*_synthetic.json`, gitignored) exists only if a
live fetch fails with no committed raw data; it did not fire.
