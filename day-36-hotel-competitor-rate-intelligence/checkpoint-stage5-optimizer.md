# Day 36 — checkpoint stage 5 (optimizer)

## What was produced / changed

- **D-2 fixed** (`src/make_charts.py`, chart 04 regenerated + viewed): `n=`
  labels now eligible realised bookings (e.g. Resort 366+ n=232, City 366+
  n=770 — matches `lead_time_curve.csv` `eligible_realised_bookings` and the
  README/insights n=232), caption states "n = eligible realised bookings per
  band (not total bookings)".
- **D-3 fixed** (`src/make_charts.py`, chart 03 regenerated + viewed):
  small-n channel crude-parity bars suppressed — the Resort Undefined bar
  (94.03 from 1 eligible realised booking; City 0) is no longer drawn;
  caption states Undefined parity not charted, values in
  `channel_parity.csv`, unranked. CSV row untouched. Segment panel small-n
  hatching unchanged.
- Regression assertions added inside the existing chart test
  (`tests/test_make_charts.py`: `lead_time_n_label(232)=="n=232"`,
  `charted_crude_parity` NaN for small-n, unchanged otherwise) — test count
  deliberately stays 32.
- All 5 charts regenerated via `python src/make_charts.py`; 03/04 re-viewed,
  legible, captions correct. Dashboard does not embed chart PNGs (app builds
  its own plots; no chart-file references in `src/app.py`), so
  `screenshots/dashboard.png` (211,244 B, 1400×2200, <1 MB) is still current
  and was not re-captured.
- Day `README.md`: pytest line now carries the final figure (below).
  `test_report.md`: optimizer addendum appended noting D-2/D-3 fixes and that
  final coverage supersedes the tester-stage figure. Insights carry no
  pytest/coverage figure (nothing stale). Published numbers spot-checked
  against CSVs (channel parity, lead-time n/ADR) — no concrete gaps; tester
  cell-by-cell verification stands. No live re-fetch, pipeline untouched, so
  no offline-rebuild re-check needed (tester byte-identical result stands).
- **D-1 left as-is** per instructions (root-invoked pytest collection failure,
  same as Day 35; CI/orchestrator cd into the day folder).

## Verified numbers / gates (re-run after changes, day folder unless stated)

- `black --check src tests` clean (15 files); `ruff check src tests` clean;
  `python -m mypy src tests` clean (15 files).
- **Final: pytest 32 passed, coverage 80.47%**
  (`pytest tests/ -q --cov=src --cov-report=term-missing --cov-fail-under=30`;
  app.py 22% smoke-tested, make_charts 97%, sql 100%). This one figure is now
  in day README, root README headline, root CHANGELOG, and here; the earlier
  80.38% in stage-3/4 checkpoints is the pre-optimizer stage record,
  superseded by the test_report addendum.
- Orchestrator from portfolio root: `python3 agents/orchestrator.py --day 36
  validate` → **11/11** (incl. its pytest re-run, 32 passed;
  dashboard.png 211,244 B; data/ 1,004 KB).
- `requirements.txt` pinned `==` (pandas 3.1.1, numpy 2.5.5, matplotlib
  3.11.2, plotly 7.1.0, streamlit 1.67.0, requests 2.34.2, pytest 9.2.0,
  pytest-cov 7.1.0, jupyter 1.1.1, nbformat 5.11.1; no sklearn/scipy);
  `.gitignore` per plan (exact-path `data/raw/hotels.csv` +
  `data/raw/*_synthetic.json`, does NOT exclude `data/`).

## Root docs status

- Local root `README.md`/`CHANGELOG.md` were already byte-identical to the
  Day-35-live staged copies (`~/workspace/day-35-push/root-README-new.md`,
  `CHANGELOG-new.md`, also `upload/` copies; md5 README
  b3c41bbf58831ce3b597982e0de0e0de, CHANGELOG 3e41ec8fa29aa443ab94a4c1e3d7359d)
  — no stale sync needed, verified by diff (empty) before editing.
- Added Day 36 table row (✅ Done 2026-12-13, pytest 32/32), planned range
  now 37–60, and Day 36 headline paragraph after Day 35; CHANGELOG
  `## 2026-12-13 — Day 36: Hotel Competitor Rate Intelligence` above Day 35,
  all prior entries preserved. Numbers are tester-verified figures only
  (ADR 97.60/107.92/103.05, indices 94.7/104.7, parity, MAPE 6.91%/10.57%,
  scenario values, 32/32, 80.47%).
- Staging copies in `~/workspace/day-36-push/`: `remote-README.md` +
  `remote-CHANGELOG.md` (Day-35-live versions) and `root-README-new.md` +
  `CHANGELOG-new.md` (new versions, identical to local root files).

## Known gaps

None blocking. D-1 documented above. City Nov/Dec scenario points above
interval highs remain documented/charted honestly (tester-confirmed).

## Publisher's first step

Frozen-tree check on the day folder (every README-referenced chart/CSV/doc
exists — prerequisites already verified by tester + validate 11/11), then
stage the push using `~/workspace/day-36-push/root-README-new.md` and
`CHANGELOG-new.md` as the root files (diff against `remote-*.md` there shows
only the Day 36 additions). Do not use the stage-3/4 80.38% figure anywhere;
final is 32 passed, 80.47%.
