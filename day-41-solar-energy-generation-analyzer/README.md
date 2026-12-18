# Day 41 — Solar Energy Generation Analyzer

How strongly do sun exposure, cloud and temperature explain Germany's
measured solar PV feed-in once the fleet itself is growing — and how
much modelled yield (kWh/kWp) separates five German cities?

**Measured vs modelled, never conflated.** National generation is
*measured* grid feed-in (SMARD filter 4068, Bundesnetzagentur); it
excludes behind-the-meter self-consumption, so total PV production is
higher. City yield is *modelled* (ERA5 weather via Open-Meteo × an
assumed performance ratio PR = 0.80). Neither is a site survey, a
production guarantee, or grid-operation advice.

![Dashboard](screenshots/dashboard.png)

## Data

- **SMARD (Bundesnetzagentur), filter 4068** = realised PV generation,
  region DE, hourly MWh, CC BY 4.0 ("Bundesnetzagentur | SMARD.de"),
  no key. 2023 fetched as warm-up for the capacity-factor proxy;
  analysis window **2024-01-01 to 2026-12-17** (last complete
  Europe/Berlin day present in both sources), **1,082 daily rows**,
  34,728 committed hourly rows. Daily totals cross-checked against
  SMARD day-resolution blocks for 2024-06-15, 2025-06-15 and
  2026-06-15: difference 0.00% on all three.
- **Open-Meteo archive (ERA5 reanalysis, modelled)**, hourly
  shortwave radiation (GHI, W/m²), cloud cover and temperature for
  Hamburg, Berlin, Cologne, Frankfurt and Munich, requested with
  `timezone=UTC` and aggregated to Europe/Berlin days in pandas (the
  API's fixed +01:00 "Berlin" offset would shift summer days by one
  hour). CC BY 4.0, attribution to Open-Meteo, free tier
  non-commercial. 5,410 committed city-daily rows; raw hourly JSON is
  a gitignored cache (SHA-256 in `data/data_source.json`).
- `synthetic: false` — all data is real, fetched live once on
  2026-12-18. Provenance, exact URLs and snapped grid coordinates are
  in [`data/data_source.json`](data/data_source.json); layout and
  licences in [`data/README.md`](data/README.md).

## Headline findings

1. **Radiation explains generation; cloud adds little once radiation
   is in.** Pooled Pearson r of daily feed-in vs 5-city mean radiation
   is **0.970** (n = 1,082), vs daytime cloud **−0.636** and vs
   temperature **0.770**. Per year, radiation r is 0.981 (2024),
   0.977 (2025) and 0.978 (2026) — the pooled figure is flattered by
   shared seasonality and fleet growth. Per city, Frankfurt radiation
   correlates best with national feed-in (r = 0.947), Munich least
   (0.908), which says more about fleet geography than about Munich's
   sun. In the ridge model the standardised cloud coefficient is only
   −9.21 GWh per SD against radiation's +120.25: cloud's signal is
   mostly already inside radiation (collinearity). Temperature takes
   a small *positive* coefficient (+0.55 GWh/°C) — summer confounding,
   not panel physics; reported as estimated.
2. **Munich leads modelled yield by 15.2% over Hamburg.** Mean
   modelled specific yield at PR 0.80 (assumed): Munich **2.900**,
   Frankfurt 2.773, Berlin 2.671, Cologne 2.669 and Hamburg
   **2.518 kWh/kWp/day** — a Munich–Hamburg gap of 0.382 kWh/kWp/day
   (≈1,059 vs ≈920 kWh/kWp annualised). At PR 0.75/0.85 Munich is
   2.719/3.081 and Hamburg 2.360/2.675; the ranking never changes,
   because PR is a single assumed multiplier, not measured per city.
3. **Realised national yield rises with the fleet.** Measured feed-in
   per unit 5-city radiation: **54.75 GWh per kWh/m² in 2024,
   59.63 in 2025 (+8.9%) and 65.92 in 2026** (partial year to
   2026-12-17, seasonally flattered — late-December low days are
   missing). The trailing-365-day P99 hourly output behind the
   capacity-factor proxy grew from 36.19 GW to 51.27 GW (+41.7%);
   mean CF proxy rose 0.189 → 0.194 → 0.206 despite the normaliser
   chasing the fleet. Mean daily feed-in over the window is
   203.88 GWh; the peak day is 2026-05-28 at 524.95 GWh
   (peak hour 57.67 GW).
4. **Weather beats last year on the holdout.** Chronological 80/20
   split (train 865 days to 2026-05-14, test 217 days
   2026-05-15 to 2026-12-17; test block is seasonally narrow, not
   annual-average skill). Winner by pre-registered lowest WAPE:
   **ridge (radiation + cloud + temperature + trend + Fourier K=2,
   alpha 1.0) at WAPE 9.17%**, MAE 24.36 GWh, R² 0.959, bias
   −10.69 GWh. Radiation-only OLS: WAPE 12.78%, bias −29.81 GWh.
   Seasonal-naïve (lag 364): WAPE 29.99%, bias −47.89 GWh — it
   under-predicts by design, which is fleet growth made visible.
   The ridge trend term is +14.44 GWh/day per year, ≈7.7% of the
   train mean (188.37 GWh/day): implied fleet growth, also absorbing
   curtailment, self-consumption share and efficiency drift.
5. **The diurnal shape is a summer story.** Mean hourly feed-in peaks
   at 13:00 Berlin in summer (37.43 GW) versus 12:00 in winter
   (11.71 GW).

## Charts

![Daily generation and CF proxy](outputs/charts/01_daily_generation_cf_proxy.png)

![Monthly modelled yield by city](outputs/charts/02_monthly_yield_by_city.png)

![Radiation vs generation by year](outputs/charts/03_radiation_vs_generation_by_year.png)

![Holdout actual vs predicted](outputs/charts/04_holdout_actual_vs_predicted.png)

![Diurnal profile by season](outputs/charts/05_diurnal_profile_by_season.png)

## Methods in brief

- **Capacity-growth confound, handled two ways:** (1) CF proxy =
  daily MWh / (24 × P99 of hourly MWh over the trailing 365 Berlin
  days, inclusive; 2023 warm-up gives a full window from day one).
  It is a proxy — P99 hourly output is weather-dependent and below
  nameplate — never "the capacity factor" unqualified. (2) A linear
  trend term in the ridge, reported as implied %/yr with caveats.
  The year-coloured scatter (chart 03) shows the confound directly.
- **City yield** = radiation (kWh/m²/day) × PR, PR = 0.80 assumed,
  0.75/0.85 sensitivity in the CSVs. Weather-only comparison; no
  city-level measured generation exists.
- **Holdout models** are closed-form numpy (OLS via `lstsq`, ridge
  with train-standardised features, unpenalised intercept, alpha
  frozen at 1.0; no tuning on test, no sklearn models). Metrics:
  MAE, RMSE, WAPE, R², bias (mean predicted − actual).
- Full detail and caveats: [`docs/methods_and_caveats.md`](docs/methods_and_caveats.md).
  Findings summary: [`outputs/insights_summary.md`](outputs/insights_summary.md).
  Notebook: [`notebooks/analysis.ipynb`](notebooks/analysis.ipynb)
  (executed, reproduces headlines from committed CSVs).

## Caveats

Feed-in excludes self-consumption · ERA5 is modelled reanalysis
(GHI, not panel-plane) · 5-city mean is unweighted while the fleet
is concentrated south/east · PR is assumed, not measured · CF is a
trailing-P99 proxy · 2026 is a partial year · holdout test block is
seasonally narrow · night floor ≈53 MWh/h in SMARD is metering
noise, kept as-is.

## Run it

```bash
/usr/bin/python3 -m venv .venv
.venv/bin/pip install -r requirements.txt -r ../requirements-dev.txt
.venv/bin/python src/data_pipeline.py --offline   # rebuild from committed raw, no network
.venv/bin/python src/data_pipeline.py             # live fetch (SMARD + Open-Meteo)
.venv/bin/python src/make_charts.py               # 5 charts
.venv/bin/streamlit run src/app.py --server.port 8502
.venv/bin/python -m pytest --cov=src --cov-fail-under=30
```

`--offline` (alias `--use-cache`) rebuilds every processed CSV from
the committed raw CSVs byte-identically and never touches
`data/data_source.json`. Tests: **36 passed**, coverage **76.17%**
of `src/` (Streamlit `app.py` is exercised by the smoke test, not
pytest). Black, ruff and mypy (`mypy src tests` inside this folder)
are clean.

Code is MIT ([`LICENSE`](LICENSE)); data keeps its CC BY 4.0
licences as attributed above.
