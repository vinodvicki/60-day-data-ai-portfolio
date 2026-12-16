# Day 39 data

Committed slim extracts (provenance record, each <1 MB, total <5 MB;
`.gitignore` does not exclude `data/`):

- `raw/fred_mortgage_rates_weekly.csv` (3,238 B) — Freddie Mac PMMS
  30-yr/15-yr weekly rates via FRED (`MORTGAGE30US`/`MORTGAGE15US`,
  fredgraph.csv, no key), 154 weeks 2024-01-04 → 2026-12-10, fetched
  and verified HTTP 200 on 2026-12-16 (latest 7.23% / 6.51%). Repeat
  live fetches stalled that day (read timeouts), so the extract was
  built from the verified researcher-pass payloads — see
  `data_source.json` notes and `research_brief.md` §3.
- `raw/state_inputs_2025.csv` (1,993 B) — 51 states: Zillow ZHVI
  Dec-2025 typical value + Census ACS 2025 median household income
  (+MOE), the 2025 slice of Day 37's committed processed file
  (original URLs/hashes in Day 37 `data/data_source.json`, copied
  into this day's `data_source.json`).

Processed (`data/processed/`, rebuilt byte-identically offline):
`state_scenarios.csv` (51), `sensitivity_grid.csv` (54),
`tornado_sensitivity.csv` (7), `stress_scenarios.csv` (8),
`amortisation_reference.csv` (31 yearly rows),
`elasticity_regression.csv` (7), `rate_history_summary.csv` (2),
`scenario_comparison.csv` (4), `max_price_by_income.csv` (7),
`assumptions.csv` (10 — every non-data number, labelled).

No synthetic data. Tax/insurance/PMI/HOA are assumptions, not data.
