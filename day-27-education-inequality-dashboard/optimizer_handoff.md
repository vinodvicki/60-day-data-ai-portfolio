# Optimizer handoff — Day 27 Education Inequality Dashboard

**Stage:** 5 — Optimizer
**Date:** 2026-12-04 (America/Los_Angeles)
**Day folder:** `day-27-education-inequality-dashboard/`
**Venv:** the coder's `.venv` (Python 3.12.3) — used as-is, nothing installed.

## What was fixed (tester's defects, all of them)

### Defect 1 — wrong published number (minor, real error)
- `outputs/insights_summary.md:39`: High–Low poverty-band gap n **6,411 → 6,408**.
- Checked every other surface for the stale n: README, `data/README.md`,
  `src/app.py`, `notebooks/analysis.ipynb` (stored output already shows
  6408), `src/*.py` — **no other occurrence**. The only other mentions of
  6,411 are in the tester's own `test_report.md` / `checkpoint-stage4-
  tester.md`, which are historical records and were left as-is.
- Regression guard added: `tests/test_pipeline.py`
  `test_high_low_gap_n_matches_band_counts` asserts the
  `ttest_high_minus_low_poverty` n in `inference.csv` equals the Low +
  High panel row counts and equals 6,408 (band counts pinned: Low 2,812,
  High 3,596). **pytest count is now 50 (was 49)** — recorded here per the
  Day 9/10 lesson. The day README carries no pytest/coverage counts, so
  there was nothing to update there.

### Deviation D2 — chart 01 annotated pooled r, plan §6.1 says demeaned r
- `src/make_charts.py` `chart_01_funding_vs_graduation`: title now reads
  "Within-state-year demeaned Pearson r = **-0.11** (n=10,659)", computed
  live from the panel via `src.stats.demeaned_r` (state-year groups).
  The pooled OLS fit line is unchanged (plan §6.1 keeps it). Chart
  regenerated: `outputs/charts/01_funding_vs_graduation.png`, 200,723
  bytes, md5 `8253f9f8feeb6cbc36b3745c0fd533f8`. Viewed — legible.
- README Visuals caption for chart 01 updated to match the new
  annotation: "Within-state-year demeaned Pearson r = −0.11 (pooled
  r = −0.17)".

### Deviation D3 — chart 02 lacked the Q5–Q1 95% CI
- `src/make_charts.py` `chart_02_quintile_gap`: title now reads
  "Q5-Q1 gap = -4.6 percentage points (district-mean **-3.3 pp, 95% CI
  -3.8 to -2.8, n=4,267**)", CI read from `inference.csv`
  (`ttest_q5_minus_q1`: effect −3.305032, CI −3.845247 to −2.764817).
  The CI is labelled as belonging to the district-mean difference so it
  cannot be misread as the CI of the −4.6 pp cohort-weighted gap.
  `chart_02_quintile_gap` takes an optional `inference` frame (defaults
  to reading `data/processed/inference.csv`); `main()` passes it.
  Chart regenerated: `outputs/charts/02_quintile_gap.png`, 66,007 bytes,
  md5 `1081f3dee9fc8f9d24983b03d53391af`. Viewed — legible.

### Deviation D4 — chart 03 panel (b) legend had no band n
- `src/make_charts.py` `chart_03_poverty_trends`: panel (b) legend now
  carries the same per-year n-range format as panel (a)
  ("Low (n=501-624/yr)", "Medium (n=575-957/yr)",
  "High (n=240-933/yr)"), using the per-year counts already computed in
  the loop. Chart regenerated: `outputs/charts/03_poverty_trends.png`,
  115,425 bytes, md5 `53f7dcd2a60123aaf22431428cd635e7`. Viewed — legible.
- Using the per-year range (rather than a total n) keeps the app's
  existing text accurate ("Each line is labelled with its band n per
  year"), so `src/app.py` needed no change.

## What was NOT changed (observations, left as-is per the task)
- Streamlit inotify watch-limit traceback (VM limit, server serves fine).
- Dashboard tables scrolling horizontally at 1280 px (cosmetic).
- p-values stored rounded to 6 dp in the CSVs.
- No refactoring, no new dependencies, no live re-fetch. `data/` untouched;
  `data_source.json` untouched; notebook untouched (its stored outputs
  already carry the correct n = 6408).

## Published-number verification (recomputed from the committed CSVs)
- Script: `~/workspace/day27_optimizer/verify_numbers.py`
  (independent recomputation with pandas, no `src` imports).
- **75/75 checks passed, 0 mismatches.** Coverage: panel counts
  (10,659 rows, 2,364 districts, 28 state-years, per-state and
  per-state-year table cells), band counts, funding median/mean/range,
  state mean funding and cohort-weighted graduation rates, band
  cohort-weighted rates, Q1/Q5 rates and gap, econ/race gap means, ns
  and ranges, coverage shares, total cohort, CA-2015 hand-check
  (88.2912%), all 7 `inference.csv` rows, OLS poverty/log-enrolment
  coefficients, all 4 classifier rows (AUCs, confusion counts), all 6
  brief fairness-table rows, and the presence of every rounded published
  figure in README, `outputs/insights_summary.md`, `data/README.md`
  and the notebook stored outputs.
- The only mismatch found in the whole verification was Defect 1
  (6,411 → 6,408, fixed above). No other number was wrong.

## Gate results (after the fix — all re-run)
| Gate | Result |
|---|---|
| pytest, day folder: `pytest tests/ -q --cov=src --cov-fail-under=30` | **50 passed, 1 warning, coverage 71.51%** (threshold 30) |
| pytest, repo root | **50 passed, 1 warning, coverage 71.51%** |
| `black --check src tests` | Clean — 16 files unchanged |
| `ruff check src tests` | Clean — all checks passed |
| `mypy src tests` (day folder) | Clean — "Success: no issues found in 16 source files" |
| Orchestrator `validate --day 27` (day folder) | **11/11** |
| Charts | Regenerated deterministically — md5s identical after pytest's own `test_make_charts` re-run (01 `8253f9f8…`, 02 `1081f3de…`, 03 `53f7dcd2…`, 04 unchanged `fb02f868…`) |
| Notebook | Not re-run: stored outputs unchanged (the n fix is in `insights_summary.md`, not the notebook); tester verified 20 cells, 0 errors |
| Screenshot | `screenshots/dashboard.png` present, **744,870 bytes, md5 `f34ecc92fffcdf37c4e659d8edcc744c`** — identical to the tester-verified file. `app.py` unchanged, so no re-capture was needed |

The one pytest warning is the pre-existing `ConstantInputWarning` in
`tests/test_stats.py::test_demeaned_r_removes_group_means` (harmless,
noted by the tester).

## Files changed by this stage
- `outputs/insights_summary.md` (line 39: 6,411 → 6,408)
- `src/make_charts.py` (chart 01/02/03 annotations + `inference` param)
- `outputs/charts/01_funding_vs_graduation.png`,
  `02_quintile_gap.png`, `03_poverty_trends.png` (regenerated)
- `README.md` (chart-01 Visuals caption only)
- `tests/test_pipeline.py` (1 new regression test)
- `optimizer_handoff.md` (this file), `checkpoint-stage5-optimizer.md`
- `~/workspace/day27_optimizer/verify_numbers.py` (verification script)

## Known gaps / nothing left open
- None. All tester defects fixed, all gates green, screenshot verified.
- Day 26 untouched; Day 25 coverage mismatch (81.02% vs 81.11%) not
  bundled (separate publisher decision).

## Next role's first step (Publisher)
Frozen-tree check immediately before pushing, then push the day folder
per the browser route (stage PNGs first, then text push — STAGING ONLY
in this run, no GitHub writes). Verify the live GitHub page renders.
