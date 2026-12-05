# Checkpoint — Stage 4: Tester — Day 28 Taxi Demand Hotspot Prediction

**Stage:** 4 — Tester. **Date:** 2026-12-05. **Status:** PASS with one
known major defect (data size, expected).

## Files changed (by this stage)

- `test_report.md` (created — full verified results, defects, hand
  validation, size assessment).
- `checkpoint-stage4-tester.md` (this file).
- `screenshots/dashboard.png` (overwritten by the tester's fresh
  smoke-test capture on port 8503 — byte-identical to the coder's:
  533,665 bytes, md5 `de7094acc0e48685428278e12a2eae10`).

No code, data, or other docs were edited.

## Gate result

- py_compile: exit 0. black: clean (16 files). ruff: clean. mypy:
  clean (16 source files).
- pytest: **50 passed**, coverage **41.54%** (threshold 30) — measured
  identically from inside the day folder and from the portfolio root.
  This 41.54% is the single pinned coverage figure for the day.
- Offline pipeline rebuild: exit 0; all processed files **byte-identical**
  (md5-verified, including forecasts/metrics CSVs and the SQLite DB);
  `data_source.json` not rewritten.
- Notebook: nbconvert exit 0, 17 cells, 0 errors, "ALL CONSISTENCY
  CHECKS PASSED".
- Streamlit smoke (fresh port **8503**): HTTP 200 on `/` and
  `/_stcore/health`; vendored topojson served 200 JSON; screenshot
  1280×3496, byte-identical to the coder's; **the NYC choropleth map
  renders** (Manhattan hotspots, top-10 markers, 0–700 scale). Server
  killed, port 8503 verified free.
- Hand validation: zone 237 total = 172,832 (three ways, diff 0);
  citywide seasonal-naive MAE = 557.3869 recomputed from
  `forecasts.csv` (diff 0.0000 vs `metrics.csv`).
- Orchestrator validate (from inside the day folder): **10/11** — only
  the data-size check fails.
- All 4 charts legible; all headline numbers in README /
  insights_summary / data/README verified against the committed CSVs
  (no mismatch except defect D2).

## Defects (see test_report.md for exact numbers)

- **D1 (major):** `zone_hour.csv` 4,739,417 bytes and
  `taxi_hotspots.sqlite` 7,536,640 bytes exceed 1 MB; `data/`
  12,690,749 bytes exceeds 5 MB. Tester assessment: no full CSV
  representation of 100,653 rows can pass (frozen-schema hour column
  alone is 2.5 MB; even a minimal 3-column CSV is 1,009,976 bytes vs
  the 1,000,000 cap). Recommend a named-file orchestrator exemption
  (Days 4/6 precedent) or a Parquet plan change — do not drop rows.
- **D2 (minor):** fetch times disagree — data/README.md says Parquet
  5.3 s vs data_source.json 20.7 s (lookup 0.5 vs 0.6 s, ZIP 0.9 vs
  1.3 s).
- **D3 (minor, cosmetic):** dashboard KPI label "Zone-hours in
  hotspot s…" truncates.
- **D4 (minor):** `src/app.py:256,312` uses deprecated
  `use_container_width` (Streamlit warns removal after 2025-12-31).

## Next role's first step (Optimizer)

Decide D1 first (exemption vs Parquet plan change), then apply D2–D4,
re-run pytest (coverage ≥ 30; pinned 41.54%) and mypy, and re-verify
`screenshots/dashboard.png` still shows the rendered map.
