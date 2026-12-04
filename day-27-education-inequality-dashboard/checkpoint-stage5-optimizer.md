# Checkpoint — Stage 5 Optimizer (Day 27)

- **Stage:** 5 — Optimizer
- **Day / project:** Day 27 — Education Inequality Dashboard (`day-27-education-inequality-dashboard`)
- **Date:** 2026-12-04 (America/Los_Angeles)

## Files changed

- `outputs/insights_summary.md:39` — High–Low poverty-band gap n 6,411 → **6,408**
  (the only stale occurrence; README, `data/README.md`, `src/app.py`,
  notebook stored outputs already correct).
- `src/make_charts.py` — chart 01 annotates the demeaned r (−0.11) per
  plan §6.1; chart 02 title carries the Q5–Q1 95% CI (−3.8 to −2.8,
  district-mean −3.3 pp, n=4,267) per §6.2; chart 03 panel (b) legend
  carries band n ranges per §6.3.
- `outputs/charts/01_funding_vs_graduation.png` (200,723 bytes,
  md5 `8253f9f8feeb6cbc36b3745c0fd533f8`),
  `02_quintile_gap.png` (66,007 bytes, md5 `1081f3dee9fc8f9d24983b03d53391af`),
  `03_poverty_trends.png` (115,425 bytes, md5 `53f7dcd2a60123aaf22431428cd635e7`)
  — regenerated, all three viewed for legibility; 04 unchanged.
- `README.md` — chart-01 Visuals caption updated to the demeaned r.
- `tests/test_pipeline.py` — new regression test
  `test_high_low_gap_n_matches_band_counts` (pins n = 6,408).
- `optimizer_handoff.md` (full detail) and this checkpoint.

## Gate result: PASS — all tester defects fixed, all gates green

- pytest **50 passed** (49 + 1 new regression test), **coverage 71.51%**
  (threshold 30), from the day folder and from the repo root.
- black clean, ruff clean, mypy clean (16 source files, day folder).
- Orchestrator `validate --day 27`: **11/11**.
- Published-number verification: **75/75 checks passed, 0 mismatches**
  (script `~/workspace/day27_optimizer/verify_numbers.py`); the only
  wrong number in the tree was Defect 1, now fixed.
- Screenshot `screenshots/dashboard.png` present, 744,870 bytes,
  md5 `f34ecc92fffcdf37c4e659d8edcc744c` — identical to the
  tester-verified file; `app.py` unchanged, no re-capture needed.
- Charts regenerate deterministically (same md5s after pytest's own
  re-run). Notebook not re-run (stored outputs unchanged by this stage).

## Observations left as-is (per the task)

Streamlit inotify watch-limit traceback (VM limit); dashboard tables
scrolling horizontally at 1280 px; p-values stored rounded to 6 dp.

## Next role's first step (Publisher)

Frozen-tree check immediately before pushing, then push per the browser
route (stage PNGs first, then text push — STAGING ONLY in this run).
Day 26 untouched; Day 25 coverage mismatch not bundled.
