# Day 40 — Methods and caveats

## Aggregation
Hourly MWh (SMARD filter 410, DE) → Europe/Berlin calendar days:
`total_mwh` = sum of the local day's hours, `peak_mw` = max hourly
value, `peak_hour_local` = its local hour, plus mean/min and the
hour count. DST days have 23 or 25 hours (3 of each in window) and
are kept as-is; their totals are therefore not directly comparable
to 24-hour days — a small, disclosed distortion (6 of 1,081 days).

## Models (all original code, numpy/pandas)
- **Naïve:** last observed value repeated.
- **Seasonal naïve:** last 7 days tiled.
- **Holt–Winters:** additive level/trend/weekly-seasonal, smoothing
  parameters grid-searched on one-step SSE per training window
  (full-sample fit: α=0.5, β=0.05, γ=0.3 for daily total).
  Implemented from scratch because statsmodels is not in the pinned
  dependencies. Weekly seasonality only — no annual wave, no
  holidays — which is why it degrades by horizon.
- **Seasonal ridge:** closed-form ridge (λ=10, intercept
  unpenalised) on trend (years), day-of-week dummies, annual Fourier
  K=3 on day-of-year, fixed-holiday dummy (Jan 1, May 1, Oct 3,
  Dec 25–26), Christmas-period dummy (Dec 24–Jan 1). All features
  are known for future dates; no leakage.

## Backtest and intervals
Expanding window, 26 origins spaced 7 days (last training days
2026-05-27 → 2026-11-18), horizon 28, both series. Winner per
series by pooled WAPE, registered before results. Intervals are
quantiles of backtest residuals (actual − predicted) within horizon
bands 1–7 / 8–14 / 15–28. Empirical coverage (79.4% at 80%, 94.5%
at 95%) reuses those residuals, so it checks calibration, not
out-of-sample validity. Expected peak hour is the median historical
peak hour for that day-of-week (11:00 weekdays, 18:00 Sundays) — a
typical time, not a prediction for a specific day.

## Caveats
- No temperature/weather: the dominant driver of winter peaks is
  absent by design; worst backtest errors are weather days.
- Movable holidays (Easter, Pentecost, regional days) unmodelled.
- National aggregate; no regional/household inference; no causal
  claims from ridge coefficients (calendar associations).
- December seasonal index mixes two full Decembers with partial
  Dec 2026 (16 days).
- SMARD/TSO values may be revised after publication; committed raw
  extract freezes the vintage used here.
- Not for grid operation, trading, or capacity decisions.
