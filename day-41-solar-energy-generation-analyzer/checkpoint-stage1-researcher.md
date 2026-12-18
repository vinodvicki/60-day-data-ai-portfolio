# Checkpoint — Stage 1 Researcher (Day 41, 2026-12-18)

## What was produced
- `day-41-solar-energy-generation-analyzer/research_brief.md` (only file
  besides this checkpoint; folder created fresh, nothing else touched).

## Verified numbers (small probes, 2026-12-18, no full fetch)
- SMARD filter **4068** = realised PV generation, DE (125 = forecast,
  do not use). `index_hour`/`index_quarterhour`: HTTP 200, 625 weekly
  blocks 2014-12-28T23:00Z→2026-12-13T23:00Z. `index_day`: HTTP 200,
  12 yearly blocks; 2025 block 365 daily points, 9,092.5–477,677.25
  MWh/day. Hour block from 2025-06-15T22:00Z: 168/168 non-null,
  52.75–52,132.25 MWh/h (night floor ≈53). Latest block 110/168
  non-null (future nulls — trim to last complete Berlin day).
  CC BY 4.0 "Bundesnetzagentur | SMARD.de", no key.
- Open-Meteo archive probe (Munich 2025-06-15→17): HTTP 200, 72 hourly
  rows; shortwave_radiation W/m² (preceding-hour mean, max 807),
  cloud_cover %, temperature_2m °C; snapped 48.119507,11.55.
  **Timezone trap verified:** `Europe/Berlin` applies fixed +01:00
  even in June (peak 11:00 UTC → labelled 12:00, true CEST 13:00) —
  request `timezone=UTC`, convert in pandas. Multi-location daily
  call verified: returns JSON list per location (fallback only).
  CC BY 4.0 attribution, free tier non-commercial, <600/min,
  5,000/hr, 10,000/day; ERA5 ~5-day lag binds window end.
- EIA avoided (key required, Day 40: 403 API_KEY_MISSING); ENTSO-E
  needs token; PVGIS/model-only kept as labelled fallback.

## Design decisions handed to planner
- Window 2024-01-01→last day in both sources (≈1,075 daily rows);
  SMARD hourly from 2023-01-01 as CF-proxy warm-up (recommended).
- Capacity confound: trailing-365d P99-hourly CF proxy + regression
  trend term + year-coloured scatter; window restriction alone rejected.
- 5 cities (Hamburg/Berlin/Cologne/Frankfurt/Munich), simple mean =
  national weather proxy, unweighted limitation stated; ERA5 modelled,
  SMARD = measured feed-in excl. self-consumption.
- Yield comparison split: modelled city kWh/kWp (radiation × PR 0.80
  assumed) vs realised national GWh per kWh/m² per year — never mixed.
- Holdout: chronological 80/20; seasonal-naïve (lag 364) vs
  radiation-only OLS vs full ridge; winner by WAPE, pre-registered.
- Size rule: raw hourly weather JSON ~1.1 MB/city → cache-only,
  gitignored; commit slim daily CSVs + `data_source.json` (URLs,
  hashes); `--offline` from committed CSVs.

## Known gaps
- SMARD installed-capacity filter id not verified (deliberately not
  guessed); CF proxy replaces it. Exact window end, snapped coords
  for the other 4 cities, and raw-cache hashes are the coder's to
  freeze at fetch time. No code/plan/push done (by design).

## Next role's first step
Planner: freeze file tree + §8 success checklist in `plan.md` from the
brief, explicitly confirming warm-up year, chart list, CSV layout.
