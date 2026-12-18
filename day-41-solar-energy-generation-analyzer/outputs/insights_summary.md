# Day 41 insights — Solar Energy Generation Analyzer

Window 2024-01-01 to 2026-12-17 (1,082 Berlin days). Measured PV
feed-in (SMARD 4068, excludes self-consumption) vs modelled ERA5
weather/city yield (PR 0.80 assumed). All numbers from the committed
processed CSVs.

## Findings

1. **Radiation is the story; cloud is mostly radiation in disguise.**
   Daily feed-in vs 5-city mean radiation r = 0.970 pooled,
   0.981/0.977/0.978 per year (2024/2025/2026). Daytime cloud
   r = −0.636 alone, but its standardised ridge coefficient is only
   −9.21 GWh/SD vs radiation's +120.25. Temperature r = 0.770 and a
   small positive ridge coefficient (+0.55 GWh/°C) reflect summer
   confounding, not a physical benefit of heat.
2. **Modelled yield: Munich 2.900 vs Hamburg 2.518 kWh/kWp/day**
   (PR 0.80), a 15.2% north–south gap; Frankfurt 2.773, Berlin
   2.671, Cologne 2.669. PR 0.75/0.85 rescales every city
   proportionally (Munich 2.719/3.081) and never changes the ranking
   — the comparison is weather-only, and no city-level measured
   generation exists to validate it against.
3. **The fleet grows into the same sun.** Realised yield rose
   54.75 → 59.63 → 65.92 GWh per kWh/m² (2024/2025/2026-partial;
   2026 flattered by missing late-December days). Trailing P99
   hourly output grew 36.19 → 51.27 GW (+41.7%); mean CF proxy
   0.189 → 0.194 → 0.206. Any raw generation trend that ignores
   capacity growth overstates weather effects by roughly this much.
4. **Weather models beat last year; last year exposes growth.**
   Holdout (test 2026-05-15 to 2026-12-17, seasonally narrow):
   ridge WAPE 9.17% (MAE 24.36 GWh, R² 0.959, bias −10.69),
   radiation-only OLS 12.78% (bias −29.81), seasonal-naïve lag-364
   29.99% (bias −47.89). Ridge trend +14.44 GWh/day/yr ≈ 7.7% of
   the train mean — implied fleet growth, with curtailment and
   self-consumption drift folded in.
5. **Shape:** summer mean peak 37.43 GW at 13:00 Berlin; winter
   11.71 GW at 12:00. Peak day 2026-05-28: 524.95 GWh, peak hour
   57.67 GW. Window mean 203.88 GWh/day.

## Implications

- For yield comparisons, city weather differences (~15%) are smaller
  than the PR assumption's leverage (±6.25% per 0.05 PR) — quote PR
  sensitivity with every kWh/kWp figure.
- For generation forecasting, a radiation term plus an explicit
  capacity trend is the minimum viable model; last-year baselines
  will keep under-predicting while the fleet grows.
- Cloud cover adds little once radiation is measured/modelled well;
  spend data effort on radiation quality and capacity data instead.

## Limitations

Feed-in excludes self-consumption (total production is higher and
its share may drift) · ERA5 modelled GHI, not panel-plane, grid-cell
not rooftop · unweighted 5-city mean vs south/east-heavy fleet ·
PR assumed · CF proxy is trailing-P99, not nameplate CF · 2026
partial year · holdout test block seasonally narrow · no curtailment
or price data.

## Next actions

- Add a sourced installed-capacity series to replace the P99 proxy
  with a true capacity factor.
- Fleet-weighted weather (capacity by region) instead of the simple
  5-city mean.
- Rolling-origin holdout across all seasons before quoting skill.
