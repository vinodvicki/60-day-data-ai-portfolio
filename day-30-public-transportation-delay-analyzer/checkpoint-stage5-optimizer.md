# Checkpoint — Stage 5 (Optimizer): Day 30 Public Transportation Delay Analyzer

**Stage:** 5 of 6 — OPTIMIZER. **Date:** 2026-12-07. **Status:** COMPLETE —
release-ready tree handed to stage 6 (Publisher / reviewer).

Tester verdict carried in: FULL PASS, no defects (test_report.md, 29 passed,
coverage 60.69%). Optimizer fixed the clear gaps only; no refactoring of
working code; no live API fetch re-run (data already verified).

## Files changed by this stage

1. **`src/app.py`** — OBS-2 fix: all 6 `st.dataframe(..., use_container_width=True)`
   calls replaced with `width="stretch"` (lines 108, 134, 158, 160, 175, 191).
   Streamlit 1.67.0 (the venv's installed version) supports `width="stretch"`;
   same API as the Day 28 precedent (`width="stretch"` at app.py:256,312).
   Server log after the change contains **0** `use_container_width` mentions —
   the deprecation warnings are gone.
2. **`outputs/insights_summary.md`** — added the pinned coverage figure to the
   Methods note: "Test coverage: 60.69% (threshold 30)." It was the one of the
   three required surfaces that did not carry the figure (README.md:169 and
   test_report.md already did). No numbers were recomputed or altered.
3. **`screenshots/dashboard.png`** — re-captured by the optimizer on the fresh
   smoke port 8504 (tall viewport 1440×7000) because `src/app.py` changed.
   **647,975 bytes, md5 `a08294c17729d4bf77949c241511cc92`, 1440×7000 px.**
   Pixel-diff vs the tester's capture (md5 `44cfbfd34f47f72655c2b7592313525b`,
   647,977 bytes): **41 of 10,080,000 pixels differ** — anti-aliasing
   nondeterminism only, same content. All sections render (title, KPIs, scorecard,
   both charts, worst/best-10 stops, stop map, hourly profile, naive baseline,
   methodology footer). Note: the first capture attempt (4 s wait after
   `networkidle`) caught the page before its lazy-loaded chart images rendered
   (247,556 bytes, charts missing, lower sections blank); re-captured with a
   stepped scroll-through + wait for all 4 `<img>` elements to load. The
   647,975-byte file is the verified one.
4. **`checkpoint-stage5-optimizer.md`** (this file).

No other files changed. `data/` untouched (offline rebuild not re-run; tester
already verified byte-identical rebuild + `data_source.json` hash unchanged).

## Gate results (all run from inside the day folder, after the changes)

| # | Gate | Result |
|---|---|---|
| 1 | `black --check src tests` | **PASS** — 11 files unchanged |
| 2 | `ruff check src tests` | **PASS** — All checks passed! |
| 3 | `mypy src tests` | **PASS** — Success: no issues found in 11 source files |
| 4 | `pytest --cov=src --cov-fail-under=30 -q` | **PASS — 29 passed, coverage 60.69%** (threshold 30). Module split unchanged: `src/app.py` 0% (109 stmts, smoke-gate exercised — expected), `src/data_pipeline.py` 63%, `src/make_charts.py` 100%, `src/sql_queries.py` 95%. 29 passed in 11.12 s. |
| 5 | Streamlit smoke (mandatory, app.py changed) | **PASS.** Fresh port **8504** (never 8501/8502/8503): `GET /` → **200**, `GET /_stcore/health` → **200**. Screenshot re-captured (see above). Server killed, **port 8504 verified free** afterwards (`ss` shows nothing on 8504, no streamlit processes). |
| 6 | Orchestrator validate | **PASS — 11/11** from inside the day folder (incl. pytest 29 passed in 7.85 s, data/ 3,674 KB, dashboard.png 647,975 bytes). |

## Verification of published numbers (spot-check from the committed CSVs)

Tester's verified figures used verbatim; spot-checks below are from
`data/processed/*.csv` only — no findings recomputed from scratch.

- **Orange on-time:** 892/905 = 98.56% (README, insights, data/README) — tester
  recomputed diff 0. **Red mean delay:** 40.087 min, median 40.317, n=846 —
  exact. **Overall:** on-time 48.27%, mean delay +16.78 min (recomputed from
  `predictions.csv`: 48.2743%, 16.7831 min — exact after rounding).
- **Scorecard** (`route_scorecard.csv`): Orange 905/98.56/+0.934/93.80,
  Mattapan 117/29.06/−2.187/58.12, Blue 363/36.91/+8.101/29.06,
  Red 846/2.01/+40.087/1.00 — matches README sample-output block and insights
  Finding 1 exactly.
- **Hourly** (`hourly_summary.csv`): 08:00 +42.097/0.00% n=270; 09:00 +15.516/
  48.17% n=1,283; 10:00 +9.496/66.20% n=648; 11:00 +0.56/100.00% n=30 — matches
  insights Finding 3 and README exactly.
- **Stops** (`stop_summary.csv`): worst-10 Alewife +47.472 (n=3, low-n),
  Alewife +44.858 (n=2, low-n), Broadway +42.031 (n=23), JFK/UMass +41.697
  (n=13), Andrew +41.516 (n=24), South Station +41.507 (n=23), Davis +41.108
  (n=32), Park Street +40.964 (n=22), Central +40.930 (n=29), Porter +40.866
  (n=31) — matches insights Finding 2 exactly. Best-10 tail: Mattapan −3.823
  (n=8), Valley Road −3.490 (n=8), Capen Street −3.446 (n=8) — "1.5–3.8 min
  early" range confirmed (10th-best Butler −1.548).
- **Naive baseline** (`naive_baseline.csv`): 12 cells, 1 low-n (Blue 08:00,
  n=1, +8.483). Insights Finding 4 cell values match (Red 08:00 +42.222,
  Red 09:00 +40.368, Red 10:00 +36.141; Orange 09:00 +1.33, Orange 10:00
  +0.544; Blue 09:00 +6.68, Blue 10:00 +14.588; Mattapan 09:00 −2.308,
  Mattapan 10:00 −1.766 — all as rounded in the doc).
- **Green lines:** 249 rows, 0 with a computable delay — confirmed from
  `predictions.csv`; stated identically in README, insights, data/README,
  dashboard caption.
- **Coverage figure 60.69% pinned verbatim** in README.md:169,
  outputs/insights_summary.md (Methods note, added this stage), and
  test_report.md. No stale coverage figure anywhere in the day folder
  (scanned all `*.md`; remaining "coverage" mentions are time-of-day coverage
  or the threshold 30, not test coverage).

## Checks confirmed (no change needed)

- **requirements.txt pins** match the venv that actually ran, exactly:
  pandas 3.1.1, numpy 2.5.5, matplotlib 3.11.2, plotly 7.1.0, streamlit 1.67.0,
  requests 2.34.2, pytest 9.2.0, pytest-cov 7.1.0, jupyter 1.1.1,
  nbformat 5.11.1 (verified via `.venv/bin/pip list`). `src/requirements.txt`
  is the forwarding shim (`-r ../requirements.txt`) — no duplicate pins.
- **`.gitignore`** matches plan §5.19 exactly (incl. `.ruff_cache/`,
  `data/raw/*_synthetic.json`); does NOT exclude `data/`.
- **README Visuals section** embeds all 4 charts
  (`outputs/charts/01–04`) + `screenshots/dashboard.png`; all files exist.
- **data/ totals:** 3,673,931 bytes (< 5 MB); largest file 896,952 bytes
  (< 1 MB). `data/data_source.json`: `synthetic: false`, `seed: null`,
  4,383 fetched / 2,593 deduped / 2,231 with delay, join rate 86.04%.
- **Notebook:** not re-run this stage — no chart, data, or notebook change
  was made; tester's nbconvert result stands (exit 0, 13 cells, 0 errors).

## Observations — decisions

- **OBS-1 (wide tables overflow at 1440 px) — LEFT AS-IS.** The
  `width="stretch"` change (OBS-2) is the same full-width behaviour as
  `use_container_width=True`; the scorecard's 12 columns still need a short
  horizontal scroll at 1440 px (visible in the new screenshot: the
  `reliability…` column is cut at the right edge). All data is present and
  reachable via scroll, nothing is lost. No clean low-risk fix exists:
  hiding the index or hand-tuning per-column widths would shrink the tables
  cosmetically while risking truncated values, and is not worth touching a
  verified dashboard for. Recorded for the publisher as a known cosmetic.
- **OBS-2 (server-log warnings) — FIXED, except the watchdog traceback.**
  The `use_container_width` deprecation warnings are gone (0 occurrences in
  the 8504 server log). The single watchdog `OSError: [Errno 28] inotify
  watch limit reached` traceback **recurs in the 8504 log and is left as-is**:
  a VM resource limit, not an app error — the app served 200s throughout.
  Do not chase it.
- **OBS-3 (chart 03 marker on axis edge; chart 04 downtown labels crowd) —
  LEFT AS-IS.** Both charts remain readable with no clipping; regenerating
  charts for cosmetics alone was explicitly out of scope and was not done.
  No chart file was touched; README embeds and notebook references stand.

## Known pipeline gap — LEFT AS-IS (recorded for a future day)

The fallback triggers on a stops-fetch failure even when good snapshots
exist (broader than the plan's "non-200 twice" condition for
`/predictions`). Assessed this stage: the minimal-looking fix — catching the
stops `FetchError` in `_live_fetch` (`src/data_pipeline.py`, `fetch_stops`
call after the snapshot loop) and continuing with `stops=[]` — is **not
clearly safe**. It would silently produce a live dataset with null stop
names/coordinates (broken stop summary and stop map) instead of the
clearly-labelled synthetic fallback, and making that degraded mode honest
would need downstream null-handling, which is no longer a minimal change.
It does not affect the committed data (live, `synthetic: false`, offline
rebuild byte-identical). Left untouched; already documented in
`data/README.md`, `data/data_source.json` (`fetch.note`), and
`checkpoint-stage3-coder.md` caveat 2. No pipeline code was edited.

## Open follow-ups — NOT touched (per instructions)

1. Day 25 coverage mismatch (81.02% vs 81.11%) — untouched.
2. Validator's last-line-only pytest output — untouched.

## Caveats for the publisher

- **Frozen-tree check immediately before pushing** (AGENTS.md): re-verify
  every file the READMEs reference exists — charts, screenshot, CSVs,
  `data/raw/` snapshots — including the re-captured `screenshots/dashboard.png`
  (647,975 bytes, md5 `a08294c17729d4bf77949c241511cc92`).
- **OBS-1** (table horizontal scroll at 1440 px) and **OBS-3** (chart nits)
  are known cosmetics, unchanged from the tester-verified state.
- The watchdog inotify traceback in the Streamlit server log is a VM limit,
  not an app error; expect it to appear again on the publisher's smoke run
  if one is done — it does not block.
- The pipeline fallback gap above is a known gap for a future day, not a
  push blocker: it affects only future live runs, never the committed data.
