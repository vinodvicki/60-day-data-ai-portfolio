# Test Report — Day 31: Air Quality Intelligence Dashboard (Stage 4, Tester)

**Date:** 2026-12-08. **Stage:** 4 of 6 (tester). **Verdict: CONDITIONAL PASS —
all gates pass except two published numbers (D-1, D-2: 0.01 AQI-point
mismatches in `outputs/insights_summary.md`).** No code was edited; every
gate below was re-run independently by the tester in the coder's `.venv`.

## 1. Compile / lint / types

| Gate | Command (from inside the day folder) | Result |
|---|---|---|
| py_compile | `.venv/bin/python -m py_compile src/*.py tests/*.py` | PASS — no errors |
| black | `.venv/bin/python -m black --check src tests` | PASS — 11 files unchanged |
| ruff | `.venv/bin/python -m ruff check src tests` | PASS — all checks passed |
| mypy | `.venv/bin/python -m mypy src tests` | PASS — no issues in 11 source files |

## 2. pytest (with coverage — the ONE figure)

Command: `.venv/bin/python -m pytest --cov=src --cov-fail-under=30 -q`

**PASS — 64 passed in 10.26 s, total coverage 67.56%** (threshold 30).
Per-module: `src/data_pipeline.py` 78%, `src/make_charts.py` 92%,
`src/sql_queries.py` 90%, `src/app.py` 0% (exercised by the smoke test, not
pytest — expected per AGENTS.md). Matches the coder's handoff exactly
(64 passed, 67.56%).

## 3. Notebook

- In-project: `jupyter nbconvert --to notebook --execute
  notebooks/analysis.ipynb` → **exit 0, 13 cells, 0 error cells**.
- Copy executed from outside the project
  (`/home/hatch/workspace/day31_tester_nbcopy/analysis.ipynb`) → cell 1
  fails with a clear `FileNotFoundError: Could not find
  data/processed/pm25_daily.csv above the notebook location` (downstream
  cells fail only as a cascade of that first failure). Per the Day 1
  lesson, this is the required behaviour, not a bug.

## 4. Pipeline — offline reproducibility

Hashes recorded before the run (md5): all 6 processed CSVs, `pm25.sqlite`
(`f845062c…`), `data/data_source.json` (`fd5c1b2d…`).

`.venv/bin/python src/data_pipeline.py --offline` → exit 0,
"offline rebuild: 8062 rows, 12 sites".

**PASS — all 6 processed CSVs byte-identical after the rebuild; `pm25.sqlite`
md5 unchanged; `data_source.json` md5 unchanged** (offline run does not
clobber the fetch record). SQLite row counts re-checked: `pm25_daily`
8,062 rows, `site_scorecard` 12 rows.

## 5. Streamlit smoke gate (fresh port 8503 — never 8501/8502)

Script: `/home/hatch/workspace/day31_tester_smoke.py` (Playwright, tall
1440×7000 viewport, waits for "Air Quality Intelligence" text before
capturing).

- `GET /_stcore/health` → **200**; `GET /` → **200**.
- Full-page screenshot captured to `screenshots/dashboard.png`:
  **992,460 bytes, 1440×7000 px** — byte-identical (md5 `a1150e33…`) to the
  coder's capture, i.e. an independently reproduced real render.
- Screenshot viewed (top / middle / bottom crops): all 8 sections render —
  title + two-year banner, KPI row (12 sites, 8,062 / 8,772 days, pooled
  9.97 µg/m³ / 45.7 AQI, dirtiest Bakersfield), site scorecard + gap callout
  (7.07 µg/m³, 22.7 AQI points), ranking + seasonal charts, monthly table,
  site map, worst-5 / best-5 coverage tables, naive-baseline panel with
  NOT-a-forecast banner, methodology + attribution footer. No traceback
  visible in the rendered page.
- Server killed; **port 8503 verified free** (`ss -ltn`).
- Note: the captured server-log tail shows a watchdog `OSError: [Errno 28]
  inotify watch limit reached` during the `Stopping...` teardown after
  terminate — see D-3. It did not affect serving or rendering.

## 6. Manual validation (independent recomputation from committed CSVs)

Primary pick — **Oakland annual mean PM2.5**, recomputed by hand with `awk`
from `data/processed/pm25_daily.csv` (column 11 = `pm25_mean`):

- Oakland: n = 726, sum = 4551.54, mean = 6.2693 → **6.27, diff 0.00**
  vs `site_scorecard.csv`.
- Cross-checks (same method): Bakersfield n = 720, sum = 9601.90,
  mean = 13.3360 → **13.34, diff 0.00**; San Bernardino coverage
  232/731 = 31.7373% → **31.74%, diff 0.00**.

## 7. Published-number verification (README / insights / data README vs CSVs)

Recomputed independently from `data/processed/pm25_daily.csv`,
`site_scorecard.csv`, `monthly_summary.csv`, `aqi_category_summary.csv`,
`naive_baseline.csv`. All figures below check out **except D-1 / D-2**.

| Figure (as published) | Verified value | Status |
|---|---|---|
| Bakersfield 13.34, Oakland 6.27, gap 7.07 µg/m³ | 13.34 / 6.27 / 7.07 | ✓ |
| Gap 22.7 AQI points (55.07 − 32.41 = 22.66) | 22.7 | ✓ |
| Pooled mean PM2.5 9.97, mean AQI 45.7 | 9.9736 → 9.97; 45.6964 → 45.7 | ✓ |
| 2,200 / 8,062 days > 12.0 µg/m³ (27.3%) | 2,200 (27.29%) | ✓ |
| 84 days > 35.0 µg/m³; 77 USG-or-worse | 84; 77 | ✓ |
| Categories Good 4,266 / Moderate 3,719 / USG 62 / Unhealthy 15 / VH 0 / Haz 0 | identical in `aqi_category_summary.csv` totals and scorecard sums | ✓ |
| December worst month both years (2023: 15.10; 2024: 18.74); March cleanest (6.35 / 5.72) | 15.10 / 18.74 / 6.35 / 5.72 | ✓ |
| Winter 11.68 / AQI 48.9 vs summer 10.10 / 47.8; gaps 1.58 µg/m³, 1.1 AQI | 11.68 / 48.89 / 10.10 / 47.76; gaps 1.58 / 1.14 | ✓ |
| Jan 9.53, Feb 8.41, Jul 11.37, Sep 10.90 (pooled months) | 9.53 / 8.41 / 11.37 / 10.90 | ✓ |
| YoY pooled 9.84 → 10.11 (+0.27); USG-or-worse 30 → 47 | 9.84 / 10.11 / 30 / 47 | ✓ |
| San Bernardino 232/731 = 31.74% coverage | 31.7373% → 31.74% | ✓ |
| Worst-5 / best-5 coverage lists | match scorecard exactly | ✓ |
| Partial days 849 / 8,062 (10.5%) | 849 (10.53%) | ✓ |
| Full-days % SF 81.29% … SB/LB 100.00%; mean Obs% 97.12%–100.00% | match scorecard | ✓ |
| Max day Rubidoux 2023-07-05, 73.4 µg/m³, AQI 164 | 73.4 / 164 | ✓ |
| Naive baseline 144 cells, 0 low-n | 144 cells, min n ≥ 10 | ✓ |
| Bakersfield baseline Dec 31.26 / Jul 14.81 / Mar 6.02; SF Dec 8.97 / Jul 5.87 / Mar 4.27 / Sep 10.36; Fresno Dec 22.85 | all match `naive_baseline.csv` | ✓ |
| Bakersfield Dec 2024 monthly 32.20 (n=31); Fresno Dec 2024 23.71 | 32.2 / 23.71 | ✓ |
| File AQI on 7,939 rows, computed on 123; cross-check 100.0% (pre-2024 table 1.25%) | `data_source.json`: 7,939 implied, `aqi_computed_rows` 123, match 100.0, pre-2024 1.25 | ✓ |
| Insights Finding 1 table: all mean PM2.5, n, exceedance and USG-or-worse columns for all 12 sites | all match `site_scorecard.csv` | ✓ |
| Insights Finding 1 table: mean AQI column | 10 of 12 match; **Sacramento and San Francisco do not — D-1, D-2** | ✗ (2 cells) |
| README "64 tests, coverage 67.56% (>= 30)" | 64 passed, 67.56% (this run) | ✓ |

## 8. Chart legibility (all 4 PNGs viewed)

- `01_site_ranking.png` (1492×920, 157,738 B): legible; all 12 bars ranked,
  annotations (mean, mean AQI, coverage %, n) readable, no truncation.
- `02_monthly_seasonal.png` (1492×844, 117,912 B): legible; 2023 vs 2024
  lines, winter/summer bands, legend clear.
- `03_aqi_category_share.png` (1488×920, 102,742 B): legible; stacked
  shares, legend outside right, n annotated per site, no truncation.
- `04_site_map.png` (1388×995, 122,527 B): legible; colour scale, red-ring
  low-coverage markers, all 12 labels readable. **Oakland/Stockton labels
  touch slightly in the Bay Area cluster** (known gap (e)) — judged
  acceptable: both labels remain fully readable, no text is obscured.
  No other overlap or truncation in any chart.

## 9. Frozen-tree prerequisites

- Every file the READMEs reference exists on disk: 4 charts ✓,
  `screenshots/dashboard.png` ✓, all 7 `data/processed/` files ✓
  (pm25_daily 8,062 rows; sites 12; scorecard 12; monthly 432;
  category 72; baseline 144; sqlite 8,062 + 12 rows),
  `data/data_source.json` ✓, `data/README.md` ✓.
- `.gitignore` does **not** exclude `data/`; it excludes only
  `data/raw/*.zip` and `data/raw/*_synthetic.csv` (plus standard caches).
- Committed data sizes: `pm25_daily.csv` 889,530 B (< 1 MB); total counted
  committed data **1,838 KB** (< 5 MB) per orchestrator validate, with the
  two git-ignored EPA ZIPs exempted (Day 31 named exemption in
  `agents/orchestrator.py`, Day 4/6 and Day 28 precedents).

## 10. Orchestrator validate (from inside the day folder)

`python3 ../agents/orchestrator.py --day 31 validate` → **11/11 checks
passed** (README 6,798 B; provenance; 4 charts; insights 3 findings +
1 recommendation; 5 test files; pinned requirements; no credentials;
data 1,838 KB counted; dashboard.png 992,460 B; pytest 64 passed in
6.90 s).

## 11. Plan §8 success checklist (tester view)

All 18 items pass except the two 0.01-point cells in D-1/D-2 (item
"README with … sample outputs" is unaffected — the errors are in
`outputs/insights_summary.md`, not the README).

## Defect list

- **D-1 (minor — published number mismatch):**
  `outputs/insights_summary.md:29` — Finding 1 table, Sacramento row:
  mean AQI printed as **41.50**, but `data/processed/site_scorecard.csv`
  says **41.49**, and independent recomputation from
  `data/processed/pm25_daily.csv` gives exactly **41.4938 → 41.49**
  (n=721). Fix: change 41.50 → 41.49.
- **D-2 (minor — published number mismatch):**
  `outputs/insights_summary.md:30` — Finding 1 table, San Francisco row:
  mean AQI printed as **33.39**, but `site_scorecard.csv` says **33.38**,
  and independent recomputation gives exactly **33.3845 → 33.38**
  (n=684). Fix: change 33.39 → 33.38.
  (Both are 0.01-point rounding slips; no ranking, gap, or conclusion
  changes. The other 10 mean-AQI cells and every other column in the
  table match the scorecard exactly.)
- **D-3 (minor observation — server log at shutdown, non-blocking):**
  the Streamlit server log tail captured during shutdown contains a
  watchdog traceback `OSError: [Errno 28] inotify watch limit reached`
  (`watchdog/observers/inotify_c.py`, during the `Stopping...` teardown
  after terminate). The app served HTTP 200 on `/` and
  `/_stcore/health` and rendered all 8 sections before shutdown, so this
  is an environment inotify-watch-limit issue, not an app defect. No fix
  required in the day folder; noted so the "clean server log" claim is
  not overstated.

## Known gaps / defects carried from the coder (each confirmed, none a defect)

- (a) Two documented plan deviations: 2024 revised AQI breakpoints
  (100.0% file-AQI match vs 1.25% for the plan's pre-2024 table — both
  rates in `data_source.json` and `data/README.md`) and the per-site-day
  row-type merge (mean/AQI from 24-HR BLK AVG, max/completeness from
  1 HOUR). Measured, documented, tested.
- (b) AQI band-gap bug (−130) fixed by truncating to 1 decimal first;
  regression test `test_compute_aqi_truncates_to_band_precision`
  (`tests/test_pipeline.py:52`) exists and passes.
- (c) Dashboard-crash bug (bare column `n`) fixed to
  `observed_days AS n`; regression test
  `test_dashboard_sql_query_runs_against_committed_sqlite`
  (`tests/test_sql.py:139`) exists and passes.
- (d) `monthly_summary.csv` `year` reads back as strings
  (`'2023'`/`'2024'`/`'pooled'`) — confirmed; code handles it.
- (e) San Bernardino / Long Beach full-days % = 100.0 by construction
  (BLK/24HOUR fallback rows) — confirmed in scorecard; documented.
- (f) Committed `pm25_daily.csv` has 16 columns, not the plan's 15
  (`aqi` added per §2.3) — confirmed; documented in `data/README.md`.
- (g) Riverside → Rubidoux substitution — confirmed in
  `data_source.json` (`substitutions`) and `sites.csv`.
- (h) Map Oakland/Stockton labels touch slightly — confirmed, acceptable
  (§8 above).
- (i) Wide dashboard tables need horizontal scroll at 1440 px —
  confirmed in the smoke screenshot (scorecard right columns cut off
  at the viewport edge; Streamlit behaviour, same as Day 30).
- (j) Playwright is installed in the day `.venv` only as a local smoke
  tool — confirmed absent from `requirements.txt` and
  `src/requirements.txt`.
- (k) Shared-tooling edit: Day 31 named exemption for the two
  git-ignored EPA ZIPs in `agents/orchestrator.py` (line ~729) —
  confirmed; without it validate was 10/11, with it 11/11.
