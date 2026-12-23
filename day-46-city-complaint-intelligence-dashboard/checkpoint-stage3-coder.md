# Checkpoint — Stage 3 Coder (Day 46, 2026-12-23)

Live NYC 311 fetch succeeded; no synthetic fallback. No GitHub push,
no root README/CHANGELOG edits, no day-log append (later roles).

## What was produced

58 files in the day folder (plan §5 tree of 62 minus the four
later-role files: `test_report.md`, `publisher_handoff.md`,
`checkpoint-stage4-tester.md`, `checkpoint-stage5-optimizer.md`),
plus a working per-day `.venv` (hardlink-copy of Day 45 venv;
Python 3.12.3, pip 24.0; pandas 3.1.1, numpy 2.5.5, matplotlib
3.11.2, plotly 7.1.0, streamlit 1.67.0, requests 2.34.2, pytest
9.2.0, scikit-learn 1.9.1, scipy 1.18.1; ruff 0.17.4, black 26.10.1,
mypy 2.4.1 — all verified by import/version commands).

- Config: `README.md` (banner before metrics, screenshot + 5 charts
  embedded, §10 caveats verbatim), `LICENSE`, `pyproject.toml`,
  `requirements.txt` + `src/requirements.txt` (Day 45 pins verbatim),
  `.gitignore` (mirrors Day 45, no `data/` pattern),
  `.pre-commit-config.yaml`.
- `src/`: `data_pipeline.py` (12 frozen SoQL queries, assertions,
  live fetch, `--offline` byte-identical rebuild that never touches
  `data_source.json`), `metrics.py` (pure functions), `make_charts.py`
  (exactly 5 charts), `app.py` (Streamlit, plan §6 sections/filters),
  `__init__.py`, `requirements.txt`.
- `data/`: `README.md`, `data_source.json` (source live,
  `synthetic: false`, fetched 2026-12-23T14:04:58Z /
  2026-12-23T09:04:58 America/New_York, 12 queries verbatim, row
  counts, exact DQ counts), `raw/` 8 aggregate CSVs + sample
  `nyc311_nov2026_sample.csv.gz` (434,760 B, no split needed),
  `processed/` 15 CSVs. Data total 541,497 B; max file 434,760 B
  (<1 MB/file, <5 MB/day).
- `outputs/charts/` 5 PNGs (123,412 / 133,808 / 182,029 / 167,238 /
  258,779 B, all inspected visually, legible),
  `outputs/insights_summary.md`, `docs/methods_and_caveats.md`,
  `notebooks/analysis.ipynb` (23 cells, executed, 0 errors, root via
  `_find_root()`), `screenshots/dashboard.png` (406,528 B, real
  capture), `tests/` conftest + 5 test files.

## Verified numbers

- Fetch: 12 anonymous requests, all assertions passed — every
  Layer A group-by sums exactly to cohort 332,631; sample fetched
  16,621 == sample count query; sample share 4.9968% (in
  [4.5%, 5.5%]); unique keys, all `unique_key % 20 = 0`, all created
  in November 2026; sample columns == privacy allowlist, coordinates
  ≤3 dp. Both unprobed SoQL forms worked first try
  (`date_trunc_ymd` daily, `sum(case(...))` DQ) — no plan §9.1
  fallback needed. No agency-name variants (14 lookup rows).
- Validation: max |sample share − exact share| = 0.363 pp (borough
  BRONX), inside the 1.0 pp gate; published in
  `sample_validation.csv`, README, insights, dashboard.
- Headlines: NYPD 139,471 (41.9%) + HPD 97,225 (29.2%) = 71.2%
  exact; Illegal Parking 57,299 (17.2%), HEAT/HOT WATER 44,522
  (13.4%, merged 38,635+5,887), Noise - Residential 31,456 (9.5%)
  exact, 180 raw → 167 normalised types; Closed 295,336 (88.8%),
  backlog 37,295 (11.2%) exact, HPD backlog 19,767 (53.0% of all
  backlog); sample median response 0.29d / p90 8.74d (valid-closed
  n=14,796), closure ≤1d 54.2%, ≤14d 83.7%, 30d subset 88.3%
  (created ≤2026-11-23, sampled n=12,469); sampled backlog median
  age 35.9d (n=1,805); Brooklyn 106,383 (32.0%) exact, top ZIP 11226
  (6,547), hottest grid cell (40.72, −73.99) 201 sampled, 570 cells
  kept / 218 suppressed; ONLINE 55.4% exact; daily peak 2026-11-16
  (13,524), trough 2026-11-28 (9,189).
- DQ exact: Closed-before-created 371 (status-Closed definition,
  see gaps), Closed-no-date 1, not-Closed-with-date 4,241,
  closed-after-fetch 0, null latitude 4,723, null ZIP 3,113,
  due_date present 978 (0.29%), borough Unspecified 350.
- Gates (all pass): `black --check src tests` clean;
  `ruff check src tests` clean; `python -m mypy src tests` clean
  from inside the day folder (11 files); `pytest --cov=src
  --cov-fail-under=30` — **30 passed, coverage 70.14%** (metrics
  100%, make_charts 92.25%, data_pipeline 72.90%, app 22.82% —
  app exercised by smoke, as planned).
- Offline: sha256 of all 15 processed CSVs + `data_source.json`
  identical before/after `python src/data_pipeline.py --offline`;
  test also monkeypatches network to raise.
- Hand validation from committed CSVs: HPD % still open =
  19,767 / 97,225 = 0.203312 (CSV 0.203312); overall closure ≤1d =
  9,010 / 16,621 = 0.542085 (CSV 0.542085). README/insights numbers
  cross-checked against CSVs by script.
- Streamlit smoke: fresh port 8503 (8502 also used, both verified
  free first), HTTP 200 on `/`, `ok` + HTTP 200 on
  `/_stcore/health`; real screenshot via headless Chromium CDP,
  1400×3200, 18 s real wait, `screenshots/dashboard.png` 406,528 B,
  inspected visually (banner, KPIs 332,631 / 88.8% / 37,295 /
  16,621 / 0.29 days, agency table/charts render); server and
  Chromium killed, ports 8502/8503/9223 verified free.

## Known gaps / decisions for tester

- Exact closed-before-created (371) is defined for `status='Closed'`
  records to match the response-validity classes; the researcher's
  probe figure 418 used an all-statuses definition. Disclosed in
  `docs/methods_and_caveats.md`; do not "correct" it to 418.
- Dashboard sample explorer reads the committed sample gzip for
  filtered aggregates only (no raw rows shown); exact headline
  sections read processed CSVs and stay unfiltered. This implements
  plan §6's filter spec, which processed aggregates alone cannot
  cross-filter; disclosed in `src/app.py` docstring.
- Literal ZIP values `N/A`/`n/a`/`00083` are kept as data (only
  empty = null → `Unknown` 3,113); 243 non-null ZIP values + Unknown
  = 244 rows in `zip_summary.csv`.
- `data_quality.csv` encodes the validation max difference as
  `sample_validation_max_abs_diff_pp_x1000 = 363` (0.363 pp) to keep
  the count column integral; note column explains the ×1000.
- Overall sample median response (0.29d) is computed from the sample
  in the app/README; per-agency medians are in
  `agency_sample_metrics.csv`. TLC/DCWP/OOS/EDC/OTI sample stats are
  suppressed per n<30 where applicable — exact counts still shown.

## Next role's first step

Tester: in this `.venv`, re-run pytest+coverage, black/ruff/mypy,
`--offline` byte-identity, Streamlit smoke on a fresh port (8502+)
with screenshot check, hand-validate one metric from the committed
CSVs, inspect the 5 charts; report defects with exact numbers, do
not edit code.
