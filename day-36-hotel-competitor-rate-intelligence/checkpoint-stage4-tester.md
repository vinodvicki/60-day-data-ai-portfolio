# Day 36 — checkpoint stage 4 (tester)

## What was produced

- `test_report.md` (this stage's only deliverable besides this checkpoint).
  No code/docs edited; coder's `screenshots/dashboard.png` (211,244 B) kept —
  tester's own capture (211,241 B, port 8503) was materially identical, so
  no replacement. Live fetch not re-run; nothing provisioned (existing
  `.venv`, Python 3.12.3; screenshot used pre-existing Playwright chromium
  1248 executable after venv's expected 1259 build was absent).

## Verified numbers (independent re-runs)

- py_compile / black --check / ruff / mypy (15 files): all exit 0.
- pytest (day folder): **32 passed, coverage 80.38%**. From portfolio root:
  collection fails `ModuleNotFoundError: src` (conftest.py:10, exit 4) —
  same as Day 35; CI/orchestrator cd into day folder (D-1, minor).
- Offline rebuild byte-identical: sha256 of all 13 processed CSVs +
  `data_source.json` unchanged; source live (`synthetic: false`).
- Notebook re-executed offline: 14 cells, 0 error cells.
- Streamlit smoke port 8503: HTTP 200 `/` + `/_stcore/health` ("ok"),
  screenshot viewed (KPIs 97.60/94.7, 107.92/104.7, caveat banner),
  server killed, port verified free. Log clean except sandbox inotify
  watch-limit noise in file watcher.
- Manual validation: City TA/TO crude parity recomputed from slim =
  88.622215 (CSV 88.622215, diff 0); City drift pooled MAPE from backtest
  = 10.566504% (CSV 10.566503).
- Headlines all trace to CSVs: Resort ADR 97.60 (28,270 / 118,873 rn,
  index 94.7), City 107.92 (45,149 / 133,386, 104.7), combined 103.05;
  sensitivity 96.77/106.50; forecast MAPE Resort drift 6.91% winner,
  City drift 10.57% vs HW 10.59% tie rule; Sep–Dec 2017 Resort
  108.52/75.94/58.99/84.14, City 144.51/134.90/117.28/117.31.
- Flagged items confirmed: `adr≤0` Check-Out **1,747** (City 1,079 +
  Resort 668, 2,781 rn) from slim — brief's 1,067 wrong; duplicates
  31,994 provenance-recorded on full raw (slim-only count 38,612, not
  comparable); City Nov/Dec point forecasts above interval highs
  (117.28>115.49, 117.31>113.66), documented + charted honestly;
  Undefined standardised parity suppressed (NaN, small-n).
- Orchestrator validate from portfolio root: **11/11**. Frozen-tree
  prerequisites pass: all README-referenced files exist; `data/`
  1,004,329 B, max file 256,166 B; `.gitignore` does not exclude `data/`.
- §8.1 caveats present (README above first chart, insights, rate
  definitions, dashboard banner/methods); no €/$ ADR labelling;
  RevPAR/ARI only as negations; realised/booked labelled.

## Known gaps / defects

PASS — no blocking defects. Minor only (detail in test_report.md):
D-1 root-invoked pytest collection failure (pre-existing pattern, supported
invocation passes); D-2 chart 04 `n=` is total bookings, unlabelled as such;
D-3 chart 03 hatched Undefined crude bar from n=1 (honest but prominent).

## Next role's first step

Optimizer: read `test_report.md`, decide on D-2/D-3 caption/bar tweaks only
if touching charts anyway (else leave), then root README/CHANGELOG updates
per plan §9 using the verified numbers above verbatim. Do not re-run live
fetch; re-run pytest + mypy after any change.
