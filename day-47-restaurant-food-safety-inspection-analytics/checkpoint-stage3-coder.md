# Checkpoint — Stage 3 Coder (Day 47, 2026-12-24)

## What was produced

Full project per plan.md §5 (66 files now; 70 in final tree after
test_report, publisher_handoff, checkpoint-stage4/5). Nothing pushed
to GitHub; root README/CHANGELOG/day-log untouched.

- Config: `.venv` (hardlink-copy of Day 46 venv, versions verified:
  Python 3.12.3, pandas 3.1.1, numpy 2.5.5, matplotlib 3.11.2,
  plotly 7.1.0, streamlit 1.67.0, requests 2.34.2, pytest 9.2.0,
  pytest-cov 7.1.0, jupyter 1.1.1, nbformat 5.11.1, scikit-learn
  1.9.1, scipy 1.18.1; dev ruff 0.17.4, black 26.10.1, mypy 2.4.1),
  `pyproject.toml`, `requirements.txt` + `src/requirements.txt`
  (identical, all `==` pinned), `.gitignore` (mirrors Day 46, no
  `data/` pattern), `.pre-commit-config.yaml`, `LICENSE`.
- `src/`: `data_pipeline.py` (18 frozen SoQL queries, assertions,
  action mapped in memory before sample write, `--offline`),
  `metrics.py` (pure §4 metrics), `make_charts.py` (exactly 5
  charts), `app.py` (Streamlit, exact sections unfiltered, sample
  explorer aggregates only), `__init__.py`, `requirements.txt`.
- `data/`: `data_source.json` (synthetic:false, Local Law 11,
  18 queries verbatim), `README.md`, 14 raw files (13 Layer A
  aggregate CSVs + sample csv.gz 186,706 B), 18 processed files
  (17 CSVs + inspections_sample.csv.gz 83,205 B). Every data file
  <1 MB; `data/` total 441,286 B (<5 MB); no column-drop
  contingency needed.
- `outputs/charts/` 5 PNGs (168,194 / 165,397 / 212,164 / 178,919 /
  173,375 B, all inspected visually, denominators + layer on-chart,
  share axes from 0), `outputs/insights_summary.md` (Q1–Q6),
  `docs/methods_and_caveats.md`, `notebooks/analysis.ipynb`
  (32 cells, executed, 0 error cells, root via `_find_root()`),
  `screenshots/dashboard.png` (310,573 B, real capture),
  `README.md` draft (banner before metrics, screenshot + 5 charts
  embedded), `tests/` conftest + 5 files.

## Verified numbers

- Live fetch 2026-12-24T14:16:58Z, 18 anonymous requests, all §3
  assertions passed: window 174,133 citation rows / 26,272 distinct
  CAMIS (every Layer A group-by sums exactly to 174,133);
  sentinel 1900-01-01 rows 4,164; `record_date_max` 2026-12-23
  (both unprobed SoQL forms worked, no fallback needed); sample
  17,684 rows (10.16%) / 2,637 CAMIS (10.04%), fetched == count
  query, all `camis % 10 == 0`, `source_row` 0..17,683; sample
  collapses to 5,463 inspections.
- **Sample validation max abs difference 1.785 pp** (borough
  Queens: exact 26.30% vs sample 24.52% of citation rows), then
  Caribbean cuisine 1.081 pp, Italian 0.839 pp. **This exceeds the
  plan §4/§8 1.0 pp escalation gate** — see Known gaps. Published
  in `sample_validation.csv`, README, insights, methods, notebook
  and dashboard banner; exact figures unaffected.
- Headlines (exact unless labelled sample): monthly citation rows
  6,652 (Jan 2025) → peak 9,539 (Aug 2026); Nov 2026 7,532.
  Critical share citation-exact 91,984/170,910 = 53.8% (3,223 Not
  Applicable excluded); inspection-sample 4,172/5,256 coded = 79.4%.
  Top code 10F 24,480 rows (14.1%); top-10 codes 64.6% of rows.
  Sample Cycle Initial median score 13 (IQR 9–24, n=2,752), 57.8% A
  / 41.2% null of all; Cycle Re-inspection median 13 (IQR 10–23,
  n=989), A 68.5% of 904 graded. Repeat (sample, all types):
  1,080/1,571 = 68.7% pooled, strata 54.9% (479/872) / 80.4%
  (320/398) / 93.4% (281/301); top per-code rate 08A 32.7%
  (311/952). Re-inspection (sample, poor initials ≤2026-10-01,
  n=997): within-30d 6.7% (67/997), within-60d 27.7% (276/997),
  median 85 days (IQR 45–182, 738 observed pairs), 259 censored.
  Closures (sample): 218/5,463 = 4.0% (110 closed / 24 re-closed /
  84 re-opened). Borough citations/CAMIS: Manhattan 6.19, Queens
  7.71, Brooklyn 6.37, Bronx 7.16, Staten Island 5.20 (counts beside
  rates, no ranking). DQ: duplicates 34 groups/34 extra rows kept;
  field conflicts 0/5,463; grade↔band mismatches 11/2,905 graded;
  code-null 2,174 exact vs Not Applicable 3,223 exact.
- Gates: `black --check src tests` clean (11 files); `ruff check
  src tests` clean; `python -m mypy src tests` from inside the day
  folder clean (11 files); `pytest --cov=src --cov-fail-under=30`
  **38 passed, coverage 76.88%** (app.py 11.70% — smoke-gate
  exercised, expected). `--offline` rebuild sha256-verified
  byte-identical for all 18 processed files and `data_source.json`
  untouched (hash before/after). Privacy: sample header ==
  allowlist, no excluded field in any `$select`/schema (test +
  manual check; only "street" hit is inside a violation
  description). Notebook executed 0 errors.
- Streamlit smoke (coder): port 8502 verified free first, then
  re-run on fresh port 8503 after a KPI-layout fix (both verified
  free before and after; 9223 CDP also free). HTTP 200 on `/` and
  `ok` + HTTP 200 on `/_stcore/health`, clean server log, real
  screenshot via headless Chromium CDP (1400×3200, 22 s real wait)
  to `screenshots/dashboard.png` (310,573 B), inspected visually:
  caveat banner before numbers, KPIs 174,133 / 26,272 / 2,637 /
  5,463 / 53.8% / 68.7% / 85, trend chart, tables and grade-mix
  chart render, no crash. Servers killed, ports verified free.

## Known gaps / decisions for tester

1. **Validation gate breach (plan §4: >1.0 pp = stop and report
   before publishing sample findings).** Max diff is 1.785 pp
   (Queens). Coder completed the local build and flagged it in
   every surface instead of hiding it; nothing is published/pushed.
   Orchestrator/optimizer/publisher must decide whether sample
   findings ship with the published bias caveat or the design
   changes (e.g. different modulo residue would be a plan change,
   not a coder deviation — not done). Exact Layer A findings are
   unaffected either way.
2. Live `inspection_type` strings carry an " Inspection" suffix
   ("Cycle Inspection / Initial Inspection") vs plan §4 shorthand;
   mapping uses prefix+suffix match (plan's "exact strings vary"
   note) and handles both spellings — unit-tested.
3. Repeat-citation share: pooled `all_ge2` row uses all coded rows
   in scope as denominator (plan §4 iii); stratum rows use coded
   rows of establishments in the stratum. Documented in methods.
4. A-initial observed median (458 days) reflects longer follow-up
   for early initials; labelled as observed-pairs median, not a
   scheduling guarantee.
5. No other plan deviations: file tree, 18 queries, denominators,
   suppression, determinism and size rules all as planned;
   synthetic fallback not triggered.

## Next role's first step

Tester: in this `.venv`, re-run pytest+coverage, black/ruff/mypy,
`--offline` byte-identity, Streamlit smoke on a fresh port (8502+)
with own screenshot, hand-validate one metric from committed CSVs,
inspect the 5 charts; report defects with exact numbers, do not
edit code. Note the 1.785 pp validation breach above when judging
sample-based findings.
