# Day 40 — Research brief (Stage 1 Researcher, 2026-12-17)

Roadmap entry: **Electricity Consumption Forecast** — "Forecast energy use
with seasonal variables and compare against a naive baseline. GitHub
deliverable: Peak-demand forecast and accuracy report." Energy phase starts.

## Source chosen: SMARD (Bundesnetzagentur), Germany total load

Verified live 2026-12-17 with one lean probe per endpoint (no API key):

- Index: `https://www.smard.de/app/chart_data/410/DE/index_hour.json`
  → HTTP 200, `{"timestamps": [...]}` weekly block starts (epoch ms),
  625 blocks from 2014-12-28T23:00Z to 2026-12-13T23:00Z.
- Block: `https://www.smard.de/app/chart_data/410/DE/410_DE_hour_{ts}.json`
  → HTTP 200, `{"series": [[epoch_ms, value_mwh], ...]}`, 168 hourly
  points per block. Probe values 44,963–77,534 MWh per hour for the
  most recent three blocks — the right magnitude for German national
  load (mean power ≈ 45–78 GW).
- Filter **410** = actual total electricity consumption / total grid
  load for region **DE** (filter 411 is the TSO forecast and is *not*
  used — forecasting it would be circular).
- Licence: **CC BY 4.0**, attribution "Bundesnetzagentur | SMARD.de".
  Code is MIT; the data keeps its own licence.
- No key, no registration. Be polite: sequential requests, descriptive
  User-Agent, small retry with backoff, cache to disk, `--offline`
  thereafter.

## Alternatives checked and rejected

- **EIA API v2** (US): probe returned HTTP 403 `API_KEY_MISSING` —
  needs a registered key. Rejected.
- **ENTSO-E Transparency**: needs a personal security token. Rejected.
- **UK NESO CKAN**: `package_search?q=historic demand` returned HTTP 200
  (17 datasets, NESO Open Data Licence) — viable fallback, but SMARD's
  hourly blocks are simpler and need no resource-id archaeology.
- UCI household power / Ember / OPSD: static or coarser; SMARD is live
  official TSO data with hourly resolution and a decade of history.

## Definitions and traps

- Values are **MWh consumed in that hour**; numerically equal to mean
  MW over the hour. Daily total = sum of the local day's hours (GWh);
  daily peak = max hourly value (MW) and its local hour.
- Timestamps are epoch ms (UTC). All calendar seasonality (hour,
  day-of-week, month) is computed in **Europe/Berlin** local time.
  DST days have 23/25 local hours — kept as-is, counted in `hours`,
  never silently padded.
- The newest block contains future hours with `null` values; trim to
  the last complete Berlin day and drop nulls. Never overwrite real
  data with synthetic; synthetic fallback (seed 42) only if the live
  fetch fails entirely, labelled in `data_source.json`.
- Window: **2024-01-01 → last complete day** (~2.95 years, ~1,080
  daily / ~25,900 hourly rows). Raw slim CSV stays < 1 MB.
- No weather/temperature series is bundled: seasonal variables are
  calendar-based only (hour, day-of-week, day-of-year Fourier terms,
  fixed German holidays, Christmas period). Movable holidays (Easter,
  Pentecost, Corpus Christi regionally) are **not** modelled — a stated
  limitation that will show up in backtest errors.
- This is national aggregate load, not a household, feeder, or price
  forecast; no causal claims. A 28-day statistical forecast is a
  planning baseline, not a grid-operation tool.

## Metrics (accuracy report)

Rolling-origin backtest, horizon 28 days, origins every 7 days over
the final 26 origins; models: naïve (last value), seasonal naïve
(lag-7 repeat), additive Holt–Winters (period 7, grid-searched,
implemented from scratch in numpy — statsmodels is not in the pinned
deps), ridge regression on seasonal variables (trend + day-of-week +
annual Fourier K=3 + holiday dummies, closed-form). Report MAE, RMSE,
MAPE, WAPE pooled and by horizon band; 80%/95% prediction intervals
from backtest residuals with empirical coverage. Winner per series
(daily total, daily peak) chosen by pooled WAPE, pre-registered here
before seeing results; losers published too.

## Handoff to planner

Exact endpoints/params above; reuse, do not re-search. First step:
freeze the file tree and success checklist in `plan.md`.
