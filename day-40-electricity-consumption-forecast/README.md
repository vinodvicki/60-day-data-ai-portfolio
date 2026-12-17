# Day 40 — Electricity Consumption Forecast

**How well can Germany's daily electricity consumption — and its daily
peak demand — be forecast 1–28 days ahead from calendar seasonality
alone, and does a seasonal model actually beat a naïve baseline?**
Real official data: SMARD (Bundesnetzagentur) filter 410, DE total
load, hourly MWh, **2024-01-01 → 2026-12-16** (25,944 hours, 1,081
Berlin calendar days), CC BY 4.0. **Calendar seasonality only — no
temperature or weather inputs. A planning baseline, not a
grid-operation tool.**

## Headline findings

- **Seasonal variables win decisively.** Rolling-origin backtest
  (26 origins, horizon 28 days, origins 2026-05-27 → 2026-11-18):
  ridge regression on trend + day-of-week + annual Fourier terms +
  holiday dummies reaches **WAPE 3.25%** on daily total and **3.35%**
  on daily peak, versus naïve **7.84% / 7.92%**, seasonal naïve
  **5.00% / 4.88%**, and additive Holt–Winters **4.39% / 4.13%**.
  The winner rule (lowest pooled WAPE per series) was registered in
  `research_brief.md` before results were seen; losers are published.
- **Peak-demand forecast:** the highest forecast daily peak in the
  next 28 days is **72.4 GW on 2027-01-13 at ~11:00 Berlin**
  (80% interval 69.1–76.3 GW, 95% 67.4–78.7 GW), just above
  2026-12-23 (72.1 GW). Both are ordinary winter weekdays, well below
  the observed maximum peak of **78.2 GW on 2026-01-29** — the model
  forecasts the seasonal shape, not cold snaps.
- **The Christmas trough is the biggest predictable event:**
  forecast daily total falls to **1,065 GWh on 2026-12-26** (peak
  49.2 GW) from 1,530 GWh on 2026-12-23. In the ridge fit, the
  Christmas-period dummy is **−149 GWh/day** and a fixed holiday
  **−124 GWh/day**; Sunday is **−202 GWh/day** versus Monday.
- **Seasonal shape:** Wednesday is the heaviest day (index 1.063),
  Sunday the lightest (0.855); January is the heaviest month
  (1.131), August the lightest (0.899). Mean load peaks at
  **63.6 GW on Wednesdays 10:00** and bottoms at **38.7 GW on
  Sundays 03:00**. The modal daily peak hour is **11:00** on weekdays
  and **18:00** on Sundays.
- **Accuracy decays gently for the winner:** ridge WAPE on daily
  total is 2.83% at horizon 1–7, 3.20% at 8–14, 3.48% at 15–28.
  Holt–Winters degrades faster (2.86% → 5.31%) because weekly
  seasonality alone cannot see the annual wave or holidays.
  Backtest-residual intervals cover **79.4%** at nominal 80% and
  **94.5%** at nominal 95% (both series) — a calibration check on
  the same residuals, not an out-of-sample guarantee.
- **Where it fails is weather:** the worst ridge backtest errors are
  a cold day, 2026-12-07 (actual 1,627 GWh vs forecast ~1,440 GWh,
  ~11.5% low), and a mild August Friday (2026-08-21, ~11.7% high).
  That is exactly the missing temperature variable, stated plainly.
- Scale check: mean daily total **1,280 GWh**, mean daily peak
  **60.9 GW**; 2024 and 2025 each consumed ~465.5 TWh in this series.

## Accuracy report (pooled backtest, n = 728 per model/series)

| Series | Model | MAE | RMSE | MAPE | WAPE | Bias |
|---|---|---:|---:|---:|---:|---:|
| Daily total (MWh) | Naïve | 98,438 | 130,396 | 8.50% | 7.84% | +51,160 |
| Daily total (MWh) | Seasonal naïve | 62,716 | 79,038 | 4.92% | 5.00% | −32,134 |
| Daily total (MWh) | Holt–Winters | 55,129 | 71,038 | 4.43% | 4.39% | −23,602 |
| Daily total (MWh) | **Seasonal ridge** | **40,798** | **53,620** | **3.23%** | **3.25%** | −4,127 |
| Daily peak (MW) | Naïve | 4,698 | 6,326 | 8.67% | 7.92% | +2,407 |
| Daily peak (MW) | Seasonal naïve | 2,895 | 3,614 | 4.83% | 4.88% | −1,540 |
| Daily peak (MW) | Holt–Winters | 2,452 | 3,244 | 4.21% | 4.13% | −1,024 |
| Daily peak (MW) | **Seasonal ridge** | **1,985** | **2,558** | **3.41%** | **3.35%** | +199 |

## Charts

![Daily total and 28-day forecast](outputs/charts/01_daily_total_forecast.png)
![Hour by day-of-week heatmap](outputs/charts/02_hour_dow_heatmap.png)
![Backtest WAPE by model](outputs/charts/03_backtest_wape.png)
![Seasonal indices](outputs/charts/04_seasonal_indices.png)
![Peak-demand forecast](outputs/charts/05_peak_demand_forecast.png)

## Dashboard

![Streamlit dashboard](screenshots/dashboard.png)

## Methods in one paragraph

Hourly SMARD load is aggregated to Europe/Berlin calendar days
(DST 23/25-hour days kept and counted: 3 of each). Four original
models — naïve, seasonal naïve (lag 7), additive Holt–Winters
(period 7, grid-searched; statsmodels is not in the pinned deps),
and ridge on calendar seasonal variables (trend, day-of-week,
annual Fourier K=3, fixed German holidays, Christmas period) —
are compared in an expanding-window rolling-origin backtest.
Intervals are backtest-residual quantiles by horizon band.
Full detail: [`docs/methods_and_caveats.md`](docs/methods_and_caveats.md).

## Caveats (front and centre)

- **No weather.** Temperature is the main driver of winter peaks;
  without it, cold-snap peaks will be under-forecast (see
  2026-12-07 above). Do not use for grid operation or trading.
- **Movable holidays not modelled** (Easter, Pentecost, regional
  Corpus Christi); fixed holidays and the Christmas period are.
- **National aggregate** for Germany only; no regional, feeder, or
  household inference. December month index uses partial Dec 2026.
- SMARD values can be revised by the TSOs after publication; the
  committed raw extract is the provenance record for these numbers.
- Trend in the ridge fit is small (+10.5 GWh/day per year on daily
  total) and is not a structural demand-growth claim.

## Run it

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python3 src/data_pipeline.py --offline   # rebuild from committed raw
python3 src/make_charts.py               # regenerate 5 charts
streamlit run src/app.py                 # dashboard
pytest tests/ -q                         # 26 tests, coverage 84.58%
```

Live refresh: `python3 src/data_pipeline.py` re-fetches SMARD
(no API key; ~155 weekly blocks, 4 workers, retry with backoff).

## Data and licence

Data: Bundesnetzagentur | SMARD.de, CC BY 4.0 — see
[`data/README.md`](data/README.md) and `data/data_source.json`.
Code: MIT (see `LICENSE`).
