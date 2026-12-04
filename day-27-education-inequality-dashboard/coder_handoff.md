# Coder handoff — Day 27 Education Inequality Dashboard

## What was produced

Day folder: `~/workspace/goals/60-day-data-ai-portfolio/day-27-education-inequality-dashboard/`
(venv `.venv/` with pinned deps; `requirements.txt` pinned to the
venv-verified versions, incl. statsmodels 0.15.0, new this day).

- `src/data_pipeline.py` — live fetch (120 requests, fresh session per
  page, ≥ 1 s apart, timeout retries), panel build, summaries /
  inference / OLS / classifier / fairness, integer-scaled SQLite,
  SQL verification, synthetic fallback (seed 42, unused), CLI
  `--live | --offline | --use-cache`.
- `src/stats.py`, `src/classify.py`, `src/fairness.py`,
  `src/sql_queries.py` (5 canonical queries), `src/make_charts.py`
  (4 charts), `src/app.py` (Streamlit dashboard).
- `data/processed/` — panel_ca/tx/ny/fl/ma/wy.csv (20 cols),
  equity_gaps.csv, summaries.csv, inference.csv, ols_results.csv,
  classifier_metrics.csv, fairness.csv, district_panel.sqlite
  (712,704 bytes); `data/data_source.json` (`synthetic: false`);
  `data/README.md` (full provenance + counts).
- `notebooks/analysis.ipynb` — 20 cells, executes with 0 error cells,
  also from a copy without `data/raw/`.
- `outputs/charts/` — 4 PNGs, viewed for legibility;
  `outputs/insights_summary.md` (3 findings + 1 recommendation).
- `README.md` (4 chart images embedded in Visuals + dashboard preview),
  `tests/` — 7 files, 49 tests, `conftest.py` sys.path bootstrap.
- `screenshots/dashboard.png` — real capture, 744,870 bytes,
  md5 `f34ecc92fffcdf37c4e659d8edcc744c`.
- `.gitignore` (does NOT exclude `data/`; only
  `data/raw/panel_synthetic.csv`), `pyproject.toml` (strict-by-default
  mypy, coverage threshold 30), `LICENSE`, `.pre-commit-config.yaml`.

## Verified numbers

- **WY 2015 complete-district count (rule D2 first step): 47** (≥ 30 — PASS).
- **Panel: 10,659 district-years** (2,364 districts) across **28
  state-years** — CA 2,028; TX 3,830; NY 3,154; FL 335; MA 1,124;
  WY 188. Smallest state-year n = 47 (WY).
- Per-state-year counts reconcile exactly: 22,225 finance rows −
  3,328 sentinel − 868 enrolment < 100 − 6,431 no grad match − 939 no
  SAIPE match = 10,659.
- Demeaned Pearson r = **−0.109**; pooled r = −0.172. OLS funding
  coefficient **−0.144 pp per $1,000** (95% CI −0.238 to −0.051,
  p = 0.0025, R² = 0.4076). Q5–Q1 cohort-weighted gap −4.6 pp
  (district-mean −3.3 pp). High–Low poverty gap −6.3 pp. Mean econ gap
  **+4.3 pp** (n = 7,082); mean race gap **+8.5 pp** (n = 4,171).
- Classifier (train 2015–2018, test 2019, n = 1,369): LR full AUC
  0.706 / funding-only 0.529; tree full AUC 0.726 / funding-only 0.546.
  Full beats funding-only on AUC for both models.
- Fairness (test 2019): LR full parity diff 0.967, EO diff 0.962; tree
  full 0.586 / 0.511. Bands: Low n = 554, Medium n = 575, High n = 240.
- **Hand validation:** CA-2015 cohort-weighted graduation rate
  recomputed by hand from `panel_ca.csv` (plain `csv` module): 420 rows,
  cohort 418,448 → **88.2912%**, matching `summaries.csv` to 0.00001 pp.

## Gates (all pass)

- `black --check` clean; `ruff check` clean; `mypy src tests` clean
  (strict-by-default, run from inside the day folder).
- `pytest --cov=src --cov-fail-under=30`: **49 passed, coverage 71.43%**
  (also 49 passed from the repo root).
- Notebook: `nbconvert --execute` exit 0, 0 error cells; also from a
  copy without `data/raw/`.
- Streamlit smoke: port **8502**, HTTP **200** on `/` and on
  `/_stcore/health`, real screenshot to `screenshots/dashboard.png`
  (744,870 bytes), server killed, port verified free.
- Orchestrator `validate`: **11/11** from inside the day folder.
- Offline rebuild verified by test (deterministic CSVs byte-identical,
  model CSVs micro-unit tolerance, SQLite content-based);
  `data_source.json` not clobbered by `--offline`.

## Known gaps / defects (found in-stage, all disclosed)

1. **TX 2019 and WY 2016 have no grad-rate data in the source.**
   The portal returns `{"count":0}` for both (verified by direct probe),
   so the panel has 28 state-years, not 30, and 2019 excludes Texas
   (test n = 1,369). Recorded in `data_source.json` notes, `data/README.md`,
   README, insights, notebook, and chart 03's footnote. Tests assert 28.
2. **SAIPE poverty is a proportion, not a percent.** The field
   `est_population_5_17_poverty_pct` returns 0–1 values (e.g. 0.112583);
   the pipeline multiplies values ≤ 1 by 100. Bands are computed from the
   rounded stored percent so they reproduce from the CSVs (3 rows flipped
   Low→Medium on a rounding boundary; panels patched to the fixed
   pipeline's exact output, downstream rebuilt `--offline`).
3. **Plan §3 synthetic econ-gap sign contradicts §3.1.** The synthetic
   params list econ gap ~ N(−8, 3), but the §3.1 definition (all minus
   econ-disadvantaged) makes the live mean +4.3 pp. The generator uses
   +8 to match the definition. Synthetic path unused (live data).
4. **Plan arithmetic note:** `ols_results.csv` has **13 rows**, not the
   16 the plan states (const + 3 slopes + 5 state + 4 year dummies = 13;
   the plan's own term list sums to 13).
5. **D4 pooling:** WY High (n = 13) and FL Low (n = 5) pooled over 5
   years fall below 30 — pooled with the adjacent band wherever a
   per-state band rate is reported (documented; no surface currently
   reports per-state band rates).
6. **Fetch fragility (documented, worked around):** the egress path is
   variably very slow (1–60 s/request); a shared keep-alive session
   stalls on paginated second pages (TX grad-rates 2015 p.2 timed out
   4× at 300 s, 2 s on a fresh session). The pipeline now opens a fresh
   session per page and retries timeouts up to 5 times. One $0-expenditure
   district-year is dropped (would divide by zero in share metrics).
7. **Chart 01 footnote:** matplotlib `$` triggers mathtext and mangled
   the first render; footnote now uses "USD" wording (verified visually).

## Tester's first step

Run `pytest tests/ -q --cov=src --cov-fail-under=30` from inside the
day folder in the coder's `.venv`, then re-run the Streamlit smoke on a
fresh port (8502+) and hand-validate one metric from the committed
CSVs (the coder's hand-check — CA-2015 88.2912% — is recorded above
and in `data/README.md`; pick a different one, e.g. the TX state
cohort-weighted rate 91.0382%).
