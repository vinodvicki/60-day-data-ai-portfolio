# Checkpoint — Stage 3 (Coder) — Day 34 Hotel Revenue Performance Dashboard

**Stage:** 3 of 6 — Coder
**Date:** 2026-12-11
**Status:** CODER COMPLETE — all gates passed, ready for tester.

## Files produced (52 planned committed files, exactly per plan §4)

- Root (10): `README.md`, `requirements.txt`, `pyproject.toml`,
  `.gitignore`, `.pre-commit-config.yaml`, `LICENSE`,
  `research_brief.md`, `plan.md`, `checkpoint-stage1-researcher.md`,
  `checkpoint-stage2-planner.md`.
- `docs/` (2): `kpi_definitions.md`, `power_bi_measures.md`.
- `data/` (20): `README.md`, `data_source.json`,
  `raw/bookings_slim_2015.csv.gz` (217,918 B, 21,996 rows),
  `raw/bookings_slim_2016.csv.gz` (655,550 B, 56,707 rows),
  `raw/bookings_slim_2017.csv.gz` (487,991 B, 40,687 rows), and 15
  `processed/*.csv` (kpi_summary, daily/weekly/monthly night KPIs,
  arrival_cohort_weekly, cancellation_summary, channel_segment_mix,
  weekday_profile, lead_time_los_summary, cleaning_audit,
  forecast_benchmark, powerbi_fact_daily, dim_hotel, dim_channel,
  dim_segment). Measured `data/` total **1,667,920 bytes**, largest
  file 655,550 bytes. Raw `data/raw/hotels.csv` **deleted** before
  validate; hash recorded in `data_source.json`.
- `notebooks/analysis.ipynb` (20 cells, executed, 0 error cells).
- `src/` (6): `__init__.py`, `data_pipeline.py`, `sql_queries.py`
  (Q1–Q8, Q1–Q6 production path), `make_charts.py`, `app.py`
  (executive dashboard, scenario slider 10–1000), `requirements.txt`.
- `outputs/` (6): `insights_summary.md` + exactly 5 charts
  (01 executive trend, 02 cancellation leakage, 03 channel/segment
  mix, 04 weekday profile, 05 forecast benchmark) — all viewed and
  legible/to scale; chart 03 category alignment and chart 04 ADR-axis
  truncation were caught on viewing and fixed.
- `screenshots/dashboard.png` — real capture, 1,578,208 bytes,
  md5 `a3a96af75240d391aed9623ce2a890ac`, 1440×9200 viewport.
- `tests/` (6): conftest, test_pipeline, test_sql, test_make_charts,
  test_smoke, test_offline.
- `.venv/` with pinned deps (Day 33 pins: pandas 3.1.1, numpy 2.5.5,
  matplotlib 3.11.2, plotly 7.1.0, streamlit 1.67.0, requests 2.34.2,
  pytest 9.2.0, pytest-cov 7.1.0, jupyter 1.1.1, nbformat 5.11.1;
  plus ruff/black/mypy/playwright tooling, playwright screenshot-only
  and not in requirements.txt).

## Verified numbers (exact)

- Live fetch: `hotels.csv` **16,855,599 bytes**, SHA-256
  `7c2ae42a7353905ea136e5c2287f17c92c5435826598bfbb8491c6f0c7b1fc06`.
  Anchors asserted: **119,390 rows × 32 cols**; Resort 40,060, City
  79,330; is_canceled = 1 **44,224 (37.0%)**; Check-Out 75,166 /
  Canceled 43,017 / No-Show 1,207. Live re-download path re-tested to
  /tmp after the build: same size and hash as recorded.
  `data_source.json`: synthetic **false**, seed null, fallback live.
- Headline: Resort **119,887** occupied room-nights, ADR **97.60**
  (118,873 eligible nights), revenue proxy **11,601,914.03**,
  cancellation **27.8%**. City **135,153** room-nights, ADR **107.92**
  (133,386 eligible), revenue proxy **14,394,410.18**, cancellation
  **41.7%**. Both combined 255,040 room-nights, ADR 103.05, 37.0%.
- Occupancy-index reference (95th-percentile daily occupied
  room-nights, 2015-08-01–2017-08-31): **Resort 183, City 224**.
  Max daily occupied: Resort 187, City 226.
- Cleaning (measured): 680 zero-night Check-Out bookings; 1,067
  adr ≤ 0 Check-Out bookings covering 2,781 room-nights (Resort
  1,014, City 1,767); **0 Check-Out bookings with adr > 1000** — the
  single adr = 5,400 booking is Canceled, so excl-extreme ADR equals
  headline (incl-invalid: Resort 96.77, City 106.50). 31,994 exact
  duplicate raw rows kept; 488 country "NULL"; 4 children "NA" filled
  to 0; source week number disagrees with ISO week on 64,054 rows
  (constructed date wins, documented in data/README.md).
- Cancelled: 154,217 room-nights, 16,727,237.12 currency units at
  booked rate (proxy). Lead-time association: Resort 6.5% (0–7d,
  n=8,938) → 41.6% (181+d, n=7,744); City 12.2% (n=10,808) → 64.1%
  (n=16,948). TA/TO share: Resort 72.2% of bookings, City 86.9%.
- Seasonal-naive benchmark (final 52 complete weeks; 108 complete
  weeks per hotel): Resort MAE 109.60 / MAPE 11.6% (t−52) vs 79.23 /
  9.4% (t−1); City MAE 218.13 / MAPE 18.2% vs 104.17 / 9.9%.
- Hand validation (independent stdlib script from slim rows, no
  pipeline functions): anchors 119,390 / 44,224 (37.0%) / 75,166 /
  43,017 / 1,207 exact. **Resort Hotel night-dates 2016-08-01–07:
  occupied 1,269, eligible 1,269, revenue 227,648.97, ADR 179.39 —
  diff vs daily_night_kpis.csv sums = 0 / 0 / 0.0.** References
  recomputed from daily file: Resort 183.0, City 224.0 (762 days).

## Gate results

- **pytest: 42 passed**, coverage **78.36%** (threshold 30,
  `--cov=src --cov-fail-under=30`). ONE pinned figure: **78.36%**
  (in README verbatim). app.py 0% by design (smoke-tested);
  data_pipeline 90%, sql_queries 100%, make_charts 97%.
- **black --check + ruff check:** clean. **mypy src tests** (inside
  day folder): Success, 11 files, no issues.
- **Offline byte-identical:** md5 of all 15 processed CSVs identical
  before/after `python src/data_pipeline.py --offline` (and
  `--use-cache` in tests); `data_source.json` untouched.
- **Notebook:** nbconvert --execute exit 0, 0 error cells,
  `_find_root()` resolves from the notebook location.
- **Streamlit smoke:** fresh port **8502**, GET `/` 200, GET
  `/_stcore/health` 200 ("ok"), real screenshot captured (KPI tiles +
  honesty banner + scenario slider visible: Resort default 190 rooms,
  scenario occupancy 79.0%, scenario RevPAR 75.30), server killed,
  port 8502 verified free.
- **Orchestrator validate: 11/11** (from portfolio root,
  `python agents/orchestrator.py --day 34 validate`, raw deleted;
  data/ = 1668 KB, pytest 42 passed inside validate).
- Synthetic fallback: seed 42, deterministic, schema-identical,
  injected adr ≤ 0 / extreme present; guard refuses to clobber live
  outputs without `--output-dir` (tested). Not used for shipped data.

## Gaps / notes for the tester

- Plan §3.3 says "28 columns" but its own list contains **27** names;
  the list was implemented verbatim (27 columns) and the discrepancy
  is noted in `src/data_pipeline.py` and `data/README.md`. No column
  was invented to reach 28.
- City Hotel year-over-year bases in late 2015 are low (occupied
  room-nights jump from Aug 2015), so early City YoY growth rates are
  base-inflated; flagged in insights limitations. YoY is computed
  only in the Jul 2016–Aug 2017 overlap per plan.
- "Non Refund" deposit slice shows 96–100% cancellation — flagged in
  insights as a likely recording artefact, association only.
- Country category "NA" (Resort top-10) is a country code as
  recorded; readers must use keep_default_na=False (app/charts do).
- Streamlit log shows a `use_container_width` deprecation warning
  (removal after 2025-12-31); app renders correctly on pinned
  streamlit 1.67.0. Optimizer may switch to `width="stretch"`.
- No other gaps. Nothing was pushed; only the publisher touches
  GitHub.

## Next role's first step (Tester, stage 4)

In the coder's `.venv`: re-run `pytest --cov=src --cov-fail-under=30`
(expect 42 passed, 78.36%), repeat the hand validation above
independently, then the mandatory Streamlit smoke on a fresh port
8502+ with a real screenshot, kill + port-free check, and record
everything in `test_report.md`.

> Optimizer note (stage 5, 2026-12-11): after the chart fixes for
> tester Defects 1–3, the final measured coverage is **79.67%**
> (42 passed), superseding the 78.36% pinned above; the `data/`
> total above is corrected to 1,667,920 bytes. See
> `checkpoint-stage5-optimizer.md`.
