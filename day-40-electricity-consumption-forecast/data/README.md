# Day 40 — Data

**Source:** SMARD, the electricity market data platform of the
Bundesnetzagentur (German Federal Network Agency).
**Attribution:** Bundesnetzagentur | SMARD.de. **Licence:** CC BY 4.0.
Code in this folder is MIT; the data keeps its own licence.

- Series: filter **410** (actual total electricity consumption /
  total grid load), region **DE**, hourly resolution, values in
  **MWh per hour** (numerically mean MW). Filter 411 (TSO forecast)
  is deliberately not used.
- Endpoints (no API key):
  `https://www.smard.de/app/chart_data/410/DE/index_hour.json` and
  `https://www.smard.de/app/chart_data/410/DE/410_DE_hour_{ts}.json`
  (weekly blocks of 168 hours). One block stalled on 2026-12-17 and
  killed a sequential fetch; the pipeline now fetches with 4 workers
  and retry-with-backoff. The committed extract is real
  (`"synthetic": false` in `data_source.json`).
- Window: 2024-01-01 → 2026-12-16 (Europe/Berlin), 25,944 hourly
  rows, 1,081 complete local days (DST 23/25-hour days kept).

## Files

- `raw/smard_de_load_hourly.csv` — slim raw extract
  (`timestamp_utc`, `load_mwh`), < 1 MB, the provenance record.
- `data_source.json` — endpoints, licence, fetch time, row counts,
  backtest winners.
- `processed/daily_load.csv` — Berlin daily total/peak/peak-hour/
  mean/min/hours.
- `processed/hourly_profile.csv` — mean MW by day-of-week × hour.
- `processed/monthly_summary.csv`, `processed/seasonal_indices.csv`.
- `processed/backtest_predictions.csv` / `backtest_metrics.csv` —
  26 origins × 28 horizons × 4 models × 2 series.
- `processed/forecast_28d.csv` — 28-day total + peak forecast with
  80/95% intervals and expected peak hour.
- `processed/interval_coverage.csv` — empirical interval coverage.

Rebuild processed files offline, byte-identically:
`python3 src/data_pipeline.py --offline`.
