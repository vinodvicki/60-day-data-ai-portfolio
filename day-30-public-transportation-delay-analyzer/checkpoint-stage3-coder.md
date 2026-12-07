# Checkpoint — Stage 3 (Coder): Day 30 Public Transportation Delay Analyzer

**Stage:** 3 of 6 — CODER. **Date:** 2026-12-07. **Status:** COMPLETE, all
quality gates pass. Handoff to stage 4 (Tester).

## What was produced

Working project in `day-30-public-transportation-delay-analyzer/`, built only
from `research_brief.md` + `plan.md` (no extra web searches; the only live
calls are the MBTA API fetches the plan specifies plus one fresh-check
re-read of the same `/predictions` endpoint to confirm the Red Line result).

- `src/data_pipeline.py` — live fetch (3 snapshots), prediction→schedule
  join, delay, scorecard/stop/hourly/baseline aggregations, SQLite, synthetic
  fallback (seed 42), offline rebuild.
- `src/sql_queries.py` — SQL route scorecard + stop summary over SQLite
  (p90 computed in Python from SQL-returned delay arrays; no DuckDB).
- `src/make_charts.py` — exactly 4 charts (`outputs/charts/01–04`).
- `src/app.py` — Streamlit dashboard reading processed CSVs/SQLite only.
- `tests/` — conftest.py (sys.path bootstrap + fixtures), test_pipeline.py,
  test_make_charts.py, test_sql.py, test_smoke.py, test_offline.py
  (29 tests total).
- `notebooks/analysis.ipynb` — 13 cells, executed top-to-bottom, 0 errors.
- `data/` — 3 live raw snapshots (trimmed, see below) + `stops.json`,
  6 processed files, `data_source.json` (live, `synthetic: false`),
  `data/README.md`.
- `README.md` (all 4 charts + dashboard screenshot embedded),
  `outputs/insights_summary.md` (4 findings + 1 recommendation),
  `screenshots/dashboard.png` (real capture).
- `requirements.txt` (pinned, verified in the venv), `pyproject.toml`,
  `.gitignore` (matches plan §5.19 exactly, incl. `.ruff_cache/`).

## Verified numbers (gates, all run from inside the day folder)

- **venv:** `.venv` (Python 3.12.3) with pinned deps installed
  (pandas 3.1.1, numpy 2.5.5, matplotlib 3.11.2, plotly 7.1.0,
  streamlit 1.67.0, requests 2.34.2, pytest 9.2.0, pytest-cov 7.1.0,
  jupyter 1.1.1, nbformat 5.11.1). Playwright 1.55.0 installed as a
  dev/test-only screenshot tool (NOT in requirements.txt).
- **black --check src tests:** clean (11 files unchanged).
- **ruff check src tests:** clean.
- **mypy src tests:** clean, no issues in 11 source files.
- **pytest --cov=src --cov-fail-under=30:** **29 passed, coverage 60.69%**
  (threshold 30; the ONE figure, also in README.md).
- **Notebook:** `nbconvert --execute` exit 0, 13 cells, **0 error cells**.
  A copy executed from /tmp (no `data/` above it) fails with a clear
  `FileNotFoundError` ("Could not find data/processed/predictions.csv
  above the notebook location") — Day 1 lesson (e) verified.
- **Streamlit smoke:** port **8502**, `GET /` → **200**,
  `GET /_stcore/health` → **200**; tall-viewport (1440×7000) capture to
  `screenshots/dashboard.png`, **647,977 bytes**,
  md5 `f4a1c64f2bc103c836360d707d4ef8a4`; server killed, port 8502 verified
  free. Dashboard renders all sections + all 4 charts (verified visually).
- **Offline reproducibility:** `python src/data_pipeline.py --offline`
  rebuilds all processed files (2,593 rows, 2,231 with delay); CSVs
  tolerance-identical (1e-6), SQLite content-identical, `data_source.json`
  hash unchanged. Covered by `tests/test_offline.py`.
- **Orchestrator validate:** **11/11** from inside the day folder.
- **Manual validation (one metric, by hand):** Orange on-time % recomputed
  from `data/processed/predictions.csv`: 892/905 = **98.56%**, matching
  `route_scorecard.csv`. Red mean delay recomputed: **40.087 min**
  (median 40.317), n=846, also matching. Recorded in `data/README.md`.

## Findings summary (from the committed CSVs)

- **Data:** 4,383 predictions fetched (snapshots 09:08, 09:28, 09:53 EST),
  2,593 after dedupe by prediction id, **2,231 with a computable delay**
  (join rate **86.04%** over deduped predictions). Overall on-time 48.27%,
  overall mean delay +16.78 min. Scheduled hours 08:00–11:00 EST.
- **Route ranking (reliability score):** Orange 93.80 (on-time 98.56%,
  mean +0.93 min, n=905) > Mattapan 58.12 (29.06%, −2.19 min, n=117) >
  Blue 29.06 (36.91%, +8.10 min, n=363) > Red 1.00 (2.01%, +40.09 min,
  n=846). Best-vs-worst gap: 92.8 score points, 96.5 pp on-time,
  39.15 min mean delay.
- **Green lines unscored:** all 249 Green-B/C/D/E predictions are ADDED
  trips with no joined schedule — no delay computable for them.
- **Worst stops (all Red):** Alewife platforms +47.5/+44.9 min (low-n),
  Broadway +42.0 (n=23), JFK/UMass +41.7, Andrew +41.5, South Station +41.5.
  Best stops are all Mattapan, running 1.5–3.8 min early.
- **Time of day:** 08:00 +42.1 min (0% on-time, n=270) → 09:00 +15.5 min
  (48.2%) → 10:00 +9.5 min (66.2%) → 11:00 +0.6 min (100%, n=30).
- **Naive baseline:** 12 route×hour cells, 1 low-n (Blue 08:00, n=1);
  labelled as a same-sample baseline, NOT a forecast, no accuracy claim.

## Deviations / caveats (all documented in data/README.md too)

1. **Transient fetch failure + recovery.** The initial live run fetched
   snapshots 1–2, then snapshot 3 and the stops call both hit read
   timeouts (~09:48 EST) and the pipeline fell back to synthetic. The API
   was healthy again within minutes, so snapshot 3 + stops were re-fetched
   by a recovery script and processed files rebuilt from the 3 live
   snapshots; the synthetic files were discarded and its raw file deleted.
   No synthetic data remains in the build.
2. **Known pipeline gap (not fixed mid-build):** the synthetic fallback
   triggers on a stops-fetch failure even when good snapshots already
   exist, which is broader than the plan's "non-200 twice" stop condition.
   Flagged for the optimizer; it affects only future live runs, not the
   delivered (offline-reproducible) data.
3. **Raw-file trimming (size rule).** Live `/predictions` responses are
   ~1.7 MB per snapshot, over the plan's < 1 MB/file rule. Committed
   snapshots are trimmed JSON:API records keeping every field the analysis
   uses (id, times, direction, route/stop/trip/schedule relationships)
   and dropping display-only fields. Verified lossless: post-trim offline
   rebuild reproduces all delay/aggregation values identically
   (route_scorecard/hourly/naive_baseline byte-identical to the pre-trim
   rebuild). Trimmed sizes: 896,952 / 870,253 / 851,700 bytes; total
   `data/` 3.6 MB.
4. **Stops fix.** The first stops fetch (`filter[route]`) returned parent
   stations (`place-*` ids) that do not match prediction stop ids, so all
   stop names/coords were initially null. `stops.json` was rebuilt by
   fetching the 202 platform stop ids actually referenced, via
   `filter[id]` in batches of 50. All 202 resolved.
5. **Real bug found and fixed during the build (regression-tested).**
   `_on_time_flags` kept the input series' sparse post-dedupe index, so
   `pd.concat` with the reset frame misaligned rows and padded the frame
   with NaN rows — a phantom NaN stop group (n=776 in-memory) and biased
   on-time percentages (e.g. Orange showed 52.14% on-time instead of the
   correct 98.56%). Fixed by building the flags frame with a fresh
   RangeIndex; added `test_aggregations_align_on_sparse_index`. All
   published numbers are post-fix and were re-verified against a fresh
   live check at 09:55 EST (Red +45.7, Orange +0.6, Blue +14.6,
   Mattapan −2.1 min — same pattern as the snapshot).
6. **Red Line +40 min is what the feed reports.** It is line-wide, all
   morning, and confirmed by the fresh live check. Whether it reflects a
   real service meltdown or an unmeetable schedule is not determinable
   from the feed alone — stated as a limitation in the insights summary.
7. **Scorecard covers 4 routes, not 8** (Green lines have no computable
   delay — see above). Dashboard, README and insights all say this
   plainly; the dashboard KPI reads "Routes scored: 4".

## Files changed (vs scaffold)

New: `src/data_pipeline.py`, `src/sql_queries.py`, `src/make_charts.py`,
`src/app.py`, `tests/conftest.py`, `tests/test_pipeline.py`,
`tests/test_make_charts.py`, `tests/test_sql.py`, `tests/test_offline.py`,
`data/data_source.json`, `data/raw/*.json`, `data/processed/*`,
`outputs/charts/*.png`, `screenshots/dashboard.png`,
`checkpoint-stage3-coder.md`.
Rewritten: `README.md`, `data/README.md`, `outputs/insights_summary.md`,
`notebooks/analysis.ipynb`, `tests/test_smoke.py`, `requirements.txt`
(verified pins).
Edited: `.gitignore` (added `.ruff_cache/` to match plan §5.19),
`src/data_pipeline.py` (join-rate basis = deduped predictions).
Unchanged: `plan.md`, `research_brief.md`, `pyproject.toml`,
`.pre-commit-config.yaml`, `LICENSE`, `src/__init__.py`,
`src/requirements.txt`.

## Next role's first step (Tester)

Run the mandatory smoke gate yourself on a fresh port (8503+): start
`streamlit run src/app.py`, confirm HTTP 200 on `/` and
`/_stcore/health`, re-capture `screenshots/dashboard.png` (tall viewport
1440×7000 — the app's MAIN element is ~6,700 px; `full_page` fails on
Streamlit's scrolling MAIN and `document.body.scrollHeight` reads ~0),
kill the server, verify the port is free. Then re-run
`pytest --cov=src` and manually validate one metric from
`data/processed/predictions.csv` (suggested: Orange on-time 98.56%,
892/905) for `test_report.md`.
