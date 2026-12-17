# Checkpoint — Stage 1 Researcher (Day 40, 2026-12-17)
- Source verified live, no key: SMARD filter 410 (DE total load, hourly
  MWh), index + weekly block endpoints HTTP 200; CC BY 4.0
  (Bundesnetzagentur | SMARD.de). EIA probe 403 API_KEY_MISSING;
  ENTSO-E needs token; NESO CKAN viable fallback, not needed.
- Window 2024-01-01 → last complete Berlin day; Europe/Berlin calendar
  seasonality; DST 23/25-hour days kept and counted.
- Pre-registered: rolling-origin backtest h=28, 26 origins; naïve,
  seasonal-naïve, Holt–Winters (from scratch), seasonal ridge; winner
  by pooled WAPE per series; intervals from backtest residuals.
- Next (planner): freeze file tree + §8 success checklist in plan.md.
