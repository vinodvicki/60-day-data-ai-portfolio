# Day 40 — Insights summary

Germany total electricity load (SMARD filter 410, CC BY 4.0),
hourly 2024-01-01 → 2026-12-16; 1,081 Berlin days; mean daily total
1,280 GWh, mean daily peak 60.9 GW, observed max peak 78.2 GW
(2026-01-29 11:00). Calendar seasonality only — no weather.

1. **Seasonal ridge wins both series** in the 26-origin, 28-day
   rolling backtest: WAPE 3.25% (daily total) and 3.35% (daily peak)
   vs naïve 7.84%/7.92%, seasonal naïve 5.00%/4.88%, Holt–Winters
   4.39%/4.13%. MAE 40.8 GWh on daily total; 1.98 GW on daily peak.
2. **Forecast peak: 72.4 GW on 2027-01-13 ~11:00 Berlin**
   (80% 69.1–76.3 GW). Christmas trough 1,065 GWh on 2026-12-26.
3. **Shape:** Wed heaviest day (index 1.063), Sun lightest (0.855);
   Jan heaviest month (1.131), Aug lightest (0.899); mean load
   63.6 GW Wed 10:00 vs 38.7 GW Sun 03:00; weekday peak hour 11:00,
   Sunday 18:00.
4. **Effects (ridge):** Sunday −202 GWh/day vs Monday, Christmas
   period −149 GWh/day, fixed holiday −124 GWh/day, trend
   +10.5 GWh/day per year (small; not a structural claim).
5. **Intervals:** nominal 80%/95% residual-quantile bands cover
   79.4%/94.5% of backtest actuals (calibration check).
6. **Failure mode is weather:** worst errors are the 2026-12-07 cold
   day (~11.5% under) and mild 2026-08-21 (~11.7% over). Movable
   holidays unmodelled; national aggregate only; not for grid
   operation.
