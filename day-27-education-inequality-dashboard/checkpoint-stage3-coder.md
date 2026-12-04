# Checkpoint — Stage 3 Coder (Day 27)

- **Stage:** 3 — Coder
- **Day / project:** Day 27 — Education Inequality Dashboard (`day-27-education-inequality-dashboard`)
- **Date:** 2026-12-04 (America/Los_Angeles)

## Files changed

- `src/data_pipeline.py`, `src/stats.py`, `src/classify.py`,
  `src/fairness.py`, `src/sql_queries.py`, `src/make_charts.py`,
  `src/app.py` — written (see `coder_handoff.md` for the full list).
- `data/processed/` — 6 panel CSVs + 6 small CSVs +
  `district_panel.sqlite` (live fetch, `synthetic: false`);
  `data/data_source.json`; `data/README.md`.
- `notebooks/analysis.ipynb` (20 cells), `outputs/charts/` (4 PNGs),
  `outputs/insights_summary.md`, `README.md`, `requirements.txt`,
  `.gitignore`, `tests/` (7 files, incl. `conftest.py`).
- `screenshots/dashboard.png` (real capture).
- `coder_handoff.md` — this file's companion handoff.

## Gate result: PASS

All coder gates pass: black clean, ruff clean, mypy clean
(strict-by-default), pytest **49 passed** with coverage **71.43%**
(threshold 30), notebook executes with 0 error cells (also from a copy
without `data/raw/`), Streamlit smoke on port 8502 (HTTP 200 on `/`
and `/_stcore/health`, real screenshot, server killed, port free),
orchestrator `validate` **11/11**.

## Verified numbers

- WY 2015 complete-district count (rule D2): **47** — PASS.
- Panel: **10,659 district-years**, 2,364 districts, 28 state-years.
- Demeaned Pearson r −0.109; OLS funding coefficient −0.144 pp per
  $1,000 (95% CI −0.238 to −0.051, p = 0.0025, R² = 0.41).
- Classifier test 2019 (n = 1,369): LR full AUC 0.706, tree full AUC
  0.726; funding-only 0.529 / 0.546.
- Fairness: LR full parity diff 0.967, EO diff 0.962.
- Hand validation: CA-2015 cohort-weighted rate 88.2912% by hand,
  matching `summaries.csv` to 0.00001 pp.

## Known gaps / defects

- TX 2019 and WY 2016 return 0 grad-rate rows from the portal
  (verified by direct probe) — panel has 28 state-years; 2019 excludes
  Texas. Documented everywhere it matters.
- SAIPE poverty is returned as a proportion (0–1), not percent —
  converted ×100 in the pipeline; bands from the rounded stored rate.
- Plan §3 synthetic econ-gap sign contradicts the §3.1 definition
  (generator follows the definition, +8); `ols_results.csv` has 13
  rows, not the plan's stated 16 (the plan's own term list sums to 13).
- D4 pooling: WY High (n = 13), FL Low (n = 5) below 30 pooled over
  5 years — documented.
- Day 26 untouched. Day 25 coverage mismatch not bundled in (per
  instructions).

## Next role's first step (Tester)

Run `pytest tests/ -q --cov=src --cov-fail-under=30` in the coder's
`.venv` from inside the day folder, then re-run the Streamlit smoke on
a fresh port and hand-validate one metric from the committed CSVs (see
`coder_handoff.md` for the suggested second metric).
