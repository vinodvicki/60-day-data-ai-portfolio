# Day 36 — Hotel Competitor Rate Intelligence — test report (Role 4, tester)

Verdict: **PASS** (no blocking defects; 3 minor observations D-1…D-3 for the
optimizer, none requiring a coder rework). All checks re-run independently in
the coder's `.venv` (Python 3.12.3); nothing provisioned, no code/docs edited,
live fetch NOT re-run. Coder's `screenshots/dashboard.png` NOT replaced (see §5).

## Verified results

| # | Gate | Result |
|---|---|---|
| 1 | `py_compile src/*.py tests/*.py`; `black --check src tests`; `ruff check src tests`; `python -m mypy src tests` (inside day folder) | All exit 0. Black: 15 files unchanged. Ruff: all checks passed. Mypy: no issues, 15 source files. |
| 2a | `pytest tests/ -q --cov=src --cov-fail-under=30` (day folder) | **32 passed, coverage 80.38%** (app.py 22% smoke-tested; sql 100%, rate_metrics 98%, forecast/make_charts 97%, data_pipeline 77%). Matches coder claim exactly. |
| 2b | Same suite invoked from portfolio root (`pytest day-36-…/tests/`) | **Fails at collection, exit 4**: `tests/conftest.py:10 ModuleNotFoundError: No module named 'src'`. See D-1 — same pattern as Day 35; CI (`.github/workflows/ci.yml:105`) and orchestrator both `cd` into the day folder first, so the supported invocation passes. |
| 3 | Offline rebuild: sha256 of 13 processed CSVs + `data_source.json` before/after `python src/data_pipeline.py --offline` | **Byte-identical** (diff empty), exit 0. `data_source.json` untouched, `"synthetic": false`, SHA-256 `7c2ae42a…fc06`, 119,390 rows. |
| 4 | Notebook re-executed offline via nbconvert (copy to /tmp) | 14 cells, **0 error cells**; committed notebook also 14 cells / 0 errors. |
| 5 | Streamlit smoke, fresh port **8503** | HTTP **200** on `/` and `/_stcore/health` ("ok"). Own real screenshot captured (211,241 B, 1400×2200) and viewed: caveat banner, 5 tabs, KPIs Resort 97.60 / index 94.7 (28,270 bookings, 118,873 rn), City 107.92 / 104.7 (45,149, 133,386 rn) — materially identical to coder's `screenshots/dashboard.png` (211,244 B), so coder's file kept, not replaced. Server killed, **port 8503 verified free**, no streamlit process left. Log clean apart from sandbox inotify watch-limit OSError in the file watcher (also noted by coder; app rendered correctly throughout — environment noise, not an app defect). First screenshot attempt failed on Playwright browser-build mismatch (venv expects chromium_headless_shell-1259, cache has 1248); used existing 1248 executable directly, provisioned nothing. |
| 6 | Manual metric validation (independent, different from coder's Aug 2017 index) | See below — diff 0. |
| 7 | Chart legibility (all 5 + dashboard viewed) | Legible, labelled axes/legends, n printed, small-n hatched, currency-units captions, booked vs realised distinguished. Spot values match CSVs (chart 02 H n=350/G n=937/C n=601; chart 03 Corporate Resort crude ≈45 vs standardised diamond ≈67; chart 05 MAPE titles 6.91%/10.57%). Minor notes D-2, D-3. |
| 8 | Headline numbers README + insights vs processed CSVs, cell-by-cell | All verified (detail below). §8.1 caveats present in substance in README above first chart (all 10 points), insights header, `docs/rate_definitions.md`, dashboard banner + Methods tab (`src/app.py:40,118,159,217,239,275,294-303`). No €/$ labelling of ADR (only "no € or $" statements); RevPAR/ARI/MPI/RGI appear only as explicit negations; realised vs booked labelled everywhere checked. CC BY 4.0 attribution present. |
| 9 | Flagged items | See below — coder's flags confirmed. |
| 10 | `python agents/orchestrator.py --day 36 validate` from portfolio root; frozen-tree prerequisites | **11/11 checks passed** (incl. its own pytest re-run, 32 passed). Every README-referenced file exists on disk (5 charts, dashboard.png, data/README, data_source.json, forecast_monthly.csv, both docs, notebook, insights, sql_queries.py, test_sql.py, requirements.txt). `data/` = 1,004,329 B total (<5 MB); largest file `powerbi_fact_rate_monthly.csv` 256,166 B (<1 MB); slim parts 105,506 / 324,589 / 238,671 B. `.gitignore` excludes only exact-path `data/raw/hotels.csv` + `data/raw/*_synthetic.json`, does NOT exclude `data/`. |

## Manual validation (§6) — two independent recomputations

**City TA/TO crude channel parity** (from committed slim extract, eligibility
`Check-Out AND nights>0 AND 0<adr≤1000`, room-night-weighted):
TA/TO n=37,391, room-nights 113,927, Σ(adr×nights)=12,207,639.31 →
ADR 107.153171. Direct n=5,072, room-nights 13,873, Σ=1,677,385.22 →
ADR 120.910057. Parity = 100 × 107.153171 / 120.910057 = **88.622215**,
matching `channel_parity.csv` `crude_parity_vs_direct` 88.622215 (diff 0;
README/insights round to 88.6).

**City seasonal-naive-drift pooled MAPE** (from `forecast_backtest.csv`,
36 cells = 9 origins × h1–4): mean(|actual−forecast|/actual)×100 =
**10.566504%**, matching `forecast_scores.csv` pooled `mape_pct` 10.566503
(diff <1e-5, rounding). Tie rule vs Holt-Winters 10.588797 (gap 0.022 pp
< 0.1 pp) confirmed.

## Headline numbers verified (§8, against CSVs)

- Whole-window realised ADR recomputed from `powerbi_fact_rate_monthly.csv`
  sums: Resort 11,601,914.03/118,873 = **97.599236 → 97.60**, index 94.71→94.7;
  City 14,394,410.18/133,386 = **107.915450 → 107.92**, index 104.72→104.7;
  combined **103.054100 → 103.05**; eligible bookings 28,270 / 45,149.
  Include-`adr≤0` sensitivity 96.77 / 106.50 (`cleaning_audit.csv`).
- Seasonality: Resort Aug mean ADR 174.91, index 120.5, 3 obs; Jan 49.43,
  72.4, 2 obs; City Nov index 123.4 (ADR 85.29), Aug 77.3 (113.20) —
  `seasonality_profile.csv` exact.
- YoY: 14 matched months each; mean Resort +13.09%→+13.1%, City
  +20.24%→+20.2%; Aug 2017 Resort 195.42 (+10.48%), City 135.18 (+13.00%).
- Room premiums (base A both, Resort n=16,567 / City n=34,529): Resort
  H +145.12% (n=350), G +109.53% (937), C +107.03% (601), F +79.08% (891);
  City G +130.32% (313), F +91.85% (1,060), E +59.07% (1,011), D +29.67%
  (7,513), B −7.97% (717). Small-n B/L/P Resort, C/P City flagged.
- Channel parity: TA/TO Resort 79.47→80.67 std, City 88.62→88.89;
  Corporate Resort 45.33→67.24, City 73.99→73.45; GDS City only 104.60→107.11
  (n=152, 7 months dropped, weight 0.818), Resort GDS absent (`absent=True`,
  NaN — not zero). Direct ADR Resort 119.86 (n=6,309), City 120.91 (5,072).
- Segment: Direct 128.80/121.67, Online TA 113.56/116.70, Groups 67.92/87.74
  (did-not-stay 42.4%/68.9%), Complementary eligible share 16.1%/6.5%,
  ADR 27.59/39.19 small-n — all match `segment_adr.csv`.
- Lead time: City 366+ realised 110.67 vs booked 82.88, did-not-stay 71.1%;
  0–7 realised 109.25 vs booked 109.57, 12.2%; Resort 0–7 81.94, 31–180
  ≈103.5, 366+ 66.76 (n=232 of 444) — match `lead_time_curve.csv`.
- Booking conditions: Non Refund 14,587 bookings, 99.36% did-not-stay
  overall (93 realised: Resort 72.25 n=69, City 101.41 n=24, both small-n;
  booked 66.96/96.37); meal HB Resort 118.82 vs BB 88.70, Undefined 1,169
  all Resort ADR 100.29; weekend mixed Resort 99.28 / all-weekday 90.93 /
  all-weekend 84.04, City ≈107.5–108.8; LOS Resort 15+ 67.42 (n=148),
  City 15+ 94.48 small-n — match `booking_conditions.csv`.
- Forecast: pooled MAPE Resort drift 6.91% / HW 8.64% / plain 10.60%;
  City drift 10.57% / HW 10.59% / plain 14.11%; Sep–Dec 2017 headline
  Resort 108.52/75.94/58.99/84.14, City 144.51/134.90/117.28/117.31 with
  intervals as printed in insights (checked cell-by-cell vs
  `forecast_monthly.csv`); final drift Resort +13.09%, City +20.23%;
  loser (Holt-Winters) forecasts published alongside. "Scenario, not
  promise" labelling present.

## Flagged items (§9)

1. **`adr ≤ 0` Check-Out = 1,747 — CONFIRMED from slim data** (City 1,079 +
   Resort 668; 2,781 room-nights). Brief's 1,067 was wrong; coder's measured
   value is correct and documented in README/insights/audit. Eligibility
   rule unchanged.
2. **Exact duplicates 31,994** — recorded in `cleaning_audit.csv`
   (`exact_duplicate_rows_kept`, "measured on full raw frame before
   slimming") and `data_source.json` anchors. Cannot be independently
   re-derived from the committed slim extract (14 cols; slim-only duplicate
   count is 38,612 by construction, since dropped columns distinguished
   rows). Accepted as provenance-recorded; not a defect. Duplicates kept,
   never deduplicated, as planned.
3. **City Nov/Dec 2017 point forecasts above interval highs** — confirmed in
   CSV (Nov 117.28 > high 115.49; Dec 117.31 > high 113.66; Sep/Oct inside),
   documented in insights, and chart 05 shows it honestly (points visibly
   above the shaded band). Construction-faithful; no fix wanted.
4. **Undefined channel parity suppression** — Resort Undefined: 1 eligible
   realised booking, crude parity 94.03 printed in CSV but standardised
   ADR/parity NaN (25 months dropped, weight covered 0.045, `small_n=True`);
   City Undefined 0 eligible, all NaN. Matches plan intent; insights say
   "no standardised value, unranked". See D-3 for the chart bar.
5. Room code P: zero eligible realised bookings both hotels, NaN premium,
   small-n flagged, chart 02 caption notes it. Confirmed.

## Defects / observations (none blocking)

- **D-1 (minor, pre-existing pattern):** pytest invoked from portfolio root
  fails collection (`tests/conftest.py:10`, `ModuleNotFoundError: src`,
  exit 4). Identical in Day 35; CI and orchestrator both run from inside
  the day folder, where the suite passes 32/32. Optimizer: leave as-is for
  consistency, or note the supported invocation in root docs — do not
  restructure imports for one day.
- **D-2 (minor, chart labelling):** chart 04 `n=` labels are total bookings
  per lead-time band (e.g. Resort 366+ n=444), not eligible realised
  bookings (232). Values are correct per `lead_time_curve.csv` `bookings`,
  but the chart doesn't say which n. Optimizer may add "(bookings)" to the
  caption if touching charts anyway; not worth a rebuild alone.
- **D-3 (minor, chart emphasis):** chart 03 draws a hatched crude-parity bar
  (≈94) for Resort Undefined from a single booking. It is hatched and the
  caption flags small-n, and no standardised diamond is drawn, so it is
  honest — but a bar that tall from n=1 invites misreading. Acceptable;
  optimizer's call whether to suppress the bar like the standardised value.

No other defects found. Plan §8 items 1–11 verified as above; item 12
(orchestrator 11/11 done; frozen-tree prerequisites pass; live GitHub render
is publisher stage).

Optimizer addendum (2026-12-13, stage 5): D-2 fixed (chart 04 n = eligible
realised bookings, labelled in caption) and D-3 fixed (chart 03 small-n
Undefined parity bar suppressed, CSV row kept, caption states n). Regression
assertions added inside the existing chart test, so the count stays 32;
final coverage is **80.47%** (supersedes the 80.38% tester-stage figure
above). D-1 left as-is per instructions. See
`checkpoint-stage5-optimizer.md`.
