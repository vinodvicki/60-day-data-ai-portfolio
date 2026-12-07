# Test Report — Day 30 Public Transportation Delay Analyzer (Stage 4, Tester)

**Date:** 2026-12-07. **Tester:** stage 4 of 6. **Verdict: FULL PASS — no defects.**
All gates pass. Three minor observations (OBS-1…OBS-3) are recorded at the end;
none blocks the optimizer or the push.

All commands run from inside
`day-30-public-transportation-delay-analyzer/` unless noted. Venv used:
the coder's `.venv` (Python 3.12.3) — present, no deps installed from scratch.

## Gate results

| # | Gate | Command / method | Result |
|---|---|---|---|
| 1 | py_compile | `.venv/bin/python -m py_compile src/*.py` | **PASS**, exit 0 |
| 2 | pytest + coverage | `.venv/bin/python -m pytest --cov=src --cov-fail-under=30 -q` | **PASS — 29 passed, coverage 60.69%** (threshold 30). Exact match to the coder's pinned figure 60.69% (README.md line 169 also says 60.69%). Coverage by module: `src/__init__.py` 100%, `src/app.py` 0% (109 stmts, exercised by the smoke gate, not pytest — expected per AGENTS.md), `src/data_pipeline.py` 63%, `src/make_charts.py` 100%, `src/sql_queries.py` 95%. 29 passed in 12.60 s. |
| 3 | Lint / types | `.venv/bin/python -m black --check src tests` / `ruff check src tests` / `mypy src tests` | **PASS**, all exit 0. black: 11 files unchanged. ruff: "All checks passed!". mypy: "Success: no issues found in 11 source files". |
| 4 | Offline pipeline | `.venv/bin/python src/data_pipeline.py --offline` | **PASS**, exit 0. Output: "offline rebuild: 2593 rows, 2231 with delay". All 5 processed CSVs **byte-identical** to the pre-run copies (max numeric diff 0.0, non-numeric columns exact): `predictions.csv` (2593×13), `route_scorecard.csv` (4×12), `stop_summary.csv` (129×10), `hourly_summary.csv` (4×4), `naive_baseline.csv` (12×5). SQLite compared **by content**: `predictions` 2593 rows + `route_scorecard` 4 rows, identical. `data_source.json` md5 unchanged before/after (verified with `md5sum -c`). |
| 5 | Streamlit smoke (mandatory) | `streamlit run src/app.py --server.port 8503` (fresh port, never 8501/8502) | **PASS.** `GET /` → **200**, `GET /_stcore/health` → **200**. Screenshot captured with Playwright tall viewport 1440×7000 to `screenshots/dashboard.png`: **1440×7000 px, 647,977 bytes, md5 `44cfbfd34f47f72655c2b7592313525b`**. Coder's file was 647,977 bytes, md5 `f4a1c64f2bc103c836360d707d4ef8a4` — **not byte-identical, but only 10 of 10,080,000 pixels differ** (rows 3126–3217, stop-map area; anti-aliasing nondeterminism). Same size, same content. Server killed (`pkill`), **port 8503 verified free** afterwards (`ss` shows nothing on 8503, no streamlit processes). Dashboard renders all sections: title + morning banner, KPIs (4 routes, 2,231 predictions, 48.3% on-time, +16.78 min), scorecard table, both charts, worst/best-10 stop tables, stop map, hourly profile, naive-baseline panel, methodology + limitations footer. Server-log note: see OBS-2. |
| 6 | Notebook | `jupyter nbconvert --to notebook --execute notebooks/analysis.ipynb --output /tmp/day30_nb_test.ipynb --allow-errors` | **PASS**, exit 0, **13 cells, 0 error cells**. Copy executed from `/tmp` (no `data/` above it) fails with the clear `FileNotFoundError: "Could not find data/processed/predictions.csv above the notebook location"` in cell 1 (later NameErrors are the expected cascade) — Day 1 lesson (e) behaviour confirmed. |
| 7 | Orchestrator validate | `python3 ~/workspace/goals/60-day-data-ai-portfolio/agents/orchestrator.py --day 30 validate` (from inside the day folder) | **PASS — 11/11.** README 8,364 bytes; data/README.md provenance; 4 charts; insights (3 findings + 1 recommendation); 5 test files; pinned requirements; `.gitignore` does not exclude `data/`; no credentials; data/ 3,674 KB (< 5 MB, no file > 1 MB); dashboard.png 647,977 bytes; pytest 29 passed in 7.65 s. |
| 8 | Manual validation | Independent recomputation from `data/processed/predictions.csv` (see below) | **PASS — diff 0.** Orange on-time 892/905 = 98.5635%, exact. Red mean delay 40.0866 min, median 40.3167 min, n=846, exact. |
| 9 | Chart legibility | Opened all 4 PNGs in `outputs/charts/` | **PASS.** All to scale, titles + axis labels + units readable, no clipping. Minor notes: see OBS-3. |
| 10 | README embeds + frozen tree | `grep` README.md embeds; checked every referenced file on disk | **PASS.** README.md lines 124–132 embed all 4 charts + `screenshots/dashboard.png`; all exist. Every file referenced by README.md / `outputs/insights_summary.md` / `data/README.md` exists on disk (`data/README.md`, `data/data_source.json`, `data/raw/stops.json`, all 4 charts, dashboard screenshot, all processed CSVs, `outputs/insights_summary.md`). The only absent reference is `data/raw/mbta_predictions_synthetic.json`, which is the **conditional fallback filename** (git-ignored, correctly absent because the live fetch was used). |

## Manual validation detail (gate 8)

Independent recomputation with pandas from `data/processed/predictions.csv`
(2,593 rows; on-time iff −1 ≤ delay ≤ +5, per plan §2.2):

- **Orange on-time %:** n with computable delay = **905**, on-time = **892**,
  892/905 = **98.5635%**. Coder claim: 892/905 = 98.56%.
  **Diff: 0.000000 pp; count diff 0, n diff 0.**
- **Red mean delay (spot-check 2):** n = **846**, mean = **40.0866 min**,
  median = **40.3167 min**. Coder claim: mean 40.087, median 40.317, n=846.
  **Exact after rounding.**
- **Overall (spot-check 3):** n = 2,231, on-time = 1,077, **48.27%**,
  mean delay **+16.78 min**. Matches coder claim exactly.
- **Reliability-score formula (spot-check 4, plan §2.2):**
  `0.5·on_time_pct + 0.3·max(0,100−10·mean_abs_delay) + 0.2·max(0,100−5·p90_delay)`
  recomputed from `route_scorecard.csv` for all 4 routes:
  Orange 93.79 vs file 93.80, Mattapan 58.12 vs 58.12, Blue 29.06 vs 29.06,
  Red 1.00 vs 1.00 — all within **±0.005** (rounding only).
- Scorecard file contents verified against the CSVs (Orange 905/98.56/+0.934,
  Mattapan 117/29.06/−2.187, Blue 363/36.91/+8.101, Red 846/2.01/+40.087).

## Known coder caveats — tester verdicts

- **(a) Transient fetch failure + synthetic fallback recovery — no synthetic
  data remains: CONFIRMED.** `data_source.json`: `"synthetic": false`,
  `"seed": null`. No `data/raw/*_synthetic.json` file exists in the tree.
  `predictions.csv`: 101 distinct real stop names (Alewife, Airport,
  Andrew, …), **0** names matching the synthetic pattern
  `"<Route> Station <n>"`, 0 null `stop_name`, 0 null coordinates.
  All 8 routes present; Green-B/C/D/E rows = 249 with **0** computable
  delays (ADDED trips, as documented).
- **(b) Pipeline fallback triggers on stops-fetch failure even with good
  snapshots: CONFIRMED present, does NOT affect the committed data.**
  The gap is documented in `data_source.json` (fetch note) and
  `data/README.md`; the committed data is live (`synthetic: false`) and the
  offline rebuild reproduces it byte-identically. Left for the optimizer
  (flagged in the coder checkpoint); no action taken here.
- **(c) Raw snapshots are trimmed JSON:API records: VERIFIED lossless.**
  The offline rebuild from the committed trimmed raw files reproduces all
  5 processed CSVs **byte-identically** (gate 4) and the SQLite
  content-identically, so every aggregation reproduces from the committed
  raw files. Trimmed sizes 896,952 / 870,253 / 851,700 bytes (each < 1 MB);
  `data/` total 3,674 KB (< 5 MB).
- **(d) pd.concat sparse-index bug fix — regression test exists and passes:
  CONFIRMED.** `tests/test_pipeline.py:188`
  `test_aggregations_align_on_sparse_index` exists; run explicitly:
  **1 passed in 0.11 s**. The published Orange on-time (98.56%) is the
  post-fix value and was independently recomputed above (gate 8).
- **(e) Red +40 min is what the feed reports — internally consistent:
  CONFIRMED.** Red mean 40.087, median 40.317, p90 47.292, p95 48.629,
  97.99% late, 97.99% severely late, n=846 — all mutually consistent and
  recomputed from the CSVs. The limitation stands and is stated in
  `outputs/insights_summary.md` and the dashboard footer: from the feed
  alone it cannot be determined whether this is a real service meltdown
  or an unmeetable schedule.

## Observations (minor, non-blocking — for the optimizer)

- **OBS-1 — Wide dashboard tables overflow horizontally at 1440 px.**
  In the smoke screenshot, the reliability-scorecard table and the
  worst/best-10 stop tables are wider than the viewport; the rightmost
  columns (`reliability…`, `low_n`) require horizontal scrolling. Data is
  present and reachable, not lost. (Streamlit wide-dataframe behaviour;
  same in the coder's capture.)
- **OBS-2 — Streamlit server log is not fully clean.**
  One watchdog traceback: `OSError: [Errno 28] inotify watch limit
  reached` (`watchdog/observers/inotify_c.py`) — a VM resource limit, not
  an app error; the app served 200s throughout. Plus repeated
  `use_container_width` deprecation warnings ("will be removed after
  2025-12-31" — that date has passed; the parameter still works in
  streamlit 1.67.0). Suggested optimizer fix: replace
  `use_container_width=` with `width='stretch'` in `src/app.py`.
- **OBS-3 — Chart nits, both still readable.** Chart 03
  (`03_hourly_profile.png`): the 11:00 on-time marker sits exactly on the
  top axis edge (100%). Chart 04 (`04_stop_map.png`): the downtown label
  cluster (Park Street / South Station / Broadway) crowds slightly.
  No clipping; all labels decipherable.

## Defects

**None.** No code was edited (tester role: verification only).

## Files produced by this stage

- `test_report.md` (this file)
- `checkpoint-stage4-tester.md`
- `screenshots/dashboard.png` re-captured by the tester on port 8503
  (647,977 bytes, md5 `44cfbfd34f47f72655c2b7592313525b`; coder's original
  preserved at `/tmp/day30_coder_screenshot.png` for the record — 10
  pixels differ, content identical)
