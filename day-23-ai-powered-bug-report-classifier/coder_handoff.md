# Day 23 — Coder handoff (STAGE 3: COMPLETE)

**Status:** COMPLETE 2026-11-30 ~16:15 PST. Resumed after the planner
amendment (plan §12 item 6: minimum-support 50 → 25, TypeScript
`Suggestion` exact-match → feature) and finished the full build. All
coder gates pass; the build is handed to the tester.

Day folder: `~/workspace/goals/60-day-data-ai-portfolio/day-23-ai-powered-bug-report-classifier/`

## 1. What was produced (exact paths)

- `src/classifier.py` — amended only as directed: feature rule now also
  matches exact `suggestion` (comment updated ≥50 → ≥25).
- `src/data_pipeline.py` — amended only as directed:
  `MIN_CLASS_EXAMPLES` 50 → 25; all ≥50 references updated to ≥25.
  One `--offline` run from the cached raws (no re-fetch, no new API
  calls); `data_source.json` then patched with the per-repo fetch log
  (see §2).
- `src/make_charts.py` — 3 fixes found by viewing the rendered PNGs:
  (a) calibration chart plotted empty bins as (0, 0) points, fabricating
  a diagonal line to the origin — now plots only bins with n > 0;
  (b) chart 01's 5-colour cycle repeated colours across 8 repos — now a
  9-colour distinct palette; (c) the captions on charts 01/03 were
  clipped off the bottom edge — bottom margin added, captions now fully
  visible. Also fixed a bad edit I made in `_save` immediately
  (a stray `plt.subplots()` line); the final file was re-verified by
  re-rendering all 4 charts.
- `src/app.py` — unchanged from the blocked-state build (already per plan).
- `tests/test_pipeline.py` — ≥50 → ≥25 references; the min-support
  fixture now uses a 24-example class (was 49, which clears 25).
- `tests/test_classifier.py` — added regression assertions for the
  amendment: `Suggestion` → feature, and rust's
  `a-suggestion-diagnostics` → None (exact-match only, no misfire).
- `tests/test_smoke.py` — fixed the no-secrets scan: it used bare
  substrings and false-positived on real public issue text ("sk-" inside
  `disk-lru-cache` / `disk-sizelimit` in `data/raw/*.json`). It now uses
  token-shaped regexes (`ghp_…{20,}`, `github_pat_…{20,}`,
  `sk-…{20,}`, `api_key\s*[:=]`), which real issue text does not contain.
- `data/processed/` — the 6 frozen files, built by the `--offline` run:
  `data_source.json`, `issues.csv`, `metrics.csv`, `calibration.csv`,
  `confusion_matrix.csv`, `predictions.csv`.
- `outputs/charts/` — 4 frozen charts (1280×720 each, re-rendered after
  the make_charts fixes).
- `notebooks/analysis.ipynb` — 8 cells, built by `/tmp/day23_notebook.py`
  (the earlier generator was lost with /tmp; rewritten from scratch):
  `_find_root()` from the notebook's own location, processed CSVs only,
  headline numbers, per-class table + confusion matrix + hand-check,
  4 charts inline, both baselines, 5-fold CV. Executed top-to-bottom
  with nbconvert, 0 error cells — also from a copy without `data/raw/`.
- `README.md` — draft README completed (problem, dataset, tools, method,
  key insights, Visuals with all 4 charts + dashboard screenshot
  embedded, how-to-run, limitations, license).
- `data/README.md` — provenance completed: 9-repo list, fetch budget,
  quota incident, per-repo kept counts + raw file bytes/md5, final
  label→category counts (per repo and pooled), dropped classes with
  counts, team coverage + observed area-label patterns for
  vscode/tensorflow/nodejs, amendment record, synthetic-fallback status
  (not used), commit rule, manual-validation note, versions.
- `outputs/insights_summary.md` — 3 findings + 1 recommendation +
  headline-metrics table + limitations.
- `screenshots/dashboard.png` — real full-page capture of the running
  app (port 8502, tall viewport 1280×7500 per Day 10/22 precedent,
  cropped to content: 1280×5505).
- `requirements.txt` — unchanged; verified identical to the venv
  (`pip freeze` diff clean). No re-pin needed — the venv did not change.
- `.venv/` — working venv with pinned deps (tester's; tester provisions
  nothing).

## 2. Verified numbers

### Amendment outcome (one `--offline` run, exit 0)

- Final class set: **bug 323 / feature 46, 369 training rows**
  (295 train / 74 test). Dropped: performance 13, documentation 13,
  question 6. Categorized total 401 of 680 labeled (59.0%);
  279 labeled issues excluded (no category label). Matches the planner's
  amended expectation exactly.
- Headline metrics (held-out test set): **accuracy 0.9189, macro-F1
  0.7898**. Bug P/R/F1 0.940 / 0.969 / 0.955 (support 65); feature
  0.714 / 0.556 / 0.625 (support 9). Confusion: bug→bug 63, bug→feature
  2, feature→bug 4, feature→feature 5.
- Calibration: max gap **0.2277** (>0.15 → limitation flag, reported in
  README + insights + notebook). Share ≥0.80 confidence 31.1% (23/74);
  share <0.50 confidence 0.0% (0/74 — the "uncertain" flag never fired
  on the test set).
- Baselines (notebook): majority-class macro-F1 0.4676, MultinomialNB
  0.6563 — LogisticRegression 0.7898 beats both. 5-fold CV accuracy
  0.9458 ± 0.0127; gap to test accuracy 2.68 points — no >10-point flag.
- Team coverage **55.3%** (204/369). Most common teams: TypeScript Core
  44, TensorFlow Core 41, Compiler Team 32. Coverage 0% for react,
  tensorflow, nodejs. Next.js contributes 0 training rows.

### Per-repo fetch log (now in `data_source.json`)

- 45 core calls, 5 pages × 9 repos, 680 labeled kept; 4,500 items
  fetched, 3,820 dropped as PRs or unlabeled (split unknown).
  `pages_fetched` 5 per repo (known: every repo needed all 5 pages,
  none hit the 120 stop-early); `items_seen` / `prs_dropped` /
  `unlabeled_dropped` recorded as **null (unknown), not zero** — the
  split was lost when `process()` raised on the 1-class model and is not
  recoverable without re-fetching; `labeled_kept` counted from the
  committed raw files; `resumed_from_cache: true`; `fetch_date`
  corrected to `2026-11-30` (was the cache placeholder string);
  `core_remaining_before_fetch` 59. See `data_source.json` `fetch_note`.

### Charts (final render, after the make_charts fixes)

| Chart | Bytes | md5 (first 8) |
|---|---|---|
| `01_class_distribution.png` | 46,657 | f2a8d9d9 |
| `02_confusion_matrix.png` | 27,913 | 40aede38 |
| `03_calibration.png` | 60,753 | 66fa1d80 |
| `04_per_class_performance.png` | 27,415 | 11673748 |

All 1280×720, viewed by the coder: to scale, legible, captions fully
visible, dropped classes named with counts on chart 01.

### Gates (all run from inside the day folder unless noted)

- `black --check src tests`: clean (10 files).
- `ruff check src tests`: clean.
- `mypy src tests`: clean, no issues in 10 source files.
- `pytest --cov=src --cov-fail-under=30`: **24 passed, coverage 59.02%**
  (threshold 30) — from the day folder AND from the repo root
  (24 passed, 59.02% both ways).
- Notebook: `jupyter nbconvert --execute --inplace` exit 0, **0 error
  cells** (8 cells), re-run at final tree state; also exit 0 / 0 error
  cells from a copy without `data/raw/`.
- Streamlit smoke: port **8502** (never 8501), HTTP **200** on `/` and
  **200** on `/_stcore/health`; real full-page screenshot to
  `screenshots/dashboard.png` — **528,426 bytes, md5
  b0e11d3b1ad55cd4222efc6717338745, 1280×5505**, viewed by the coder
  (KPIs 0.790 / 0.919 / 369 / 55.3%, per-class table, repo breakdown,
  all 4 charts, calibration table, sample predictions, API limitations,
  attribution footer all render); server killed and port 8502 verified
  free (connection refused).
- Orchestrator `validate`: **11/11** from the portfolio root
  (`python3 agents/orchestrator.py --day 23 validate`).
- `.gitignore` matches the plan: does NOT exclude `data/`; only
  `data/raw/*_synthetic.json` is ignored (validate confirms).
- Data size rules: raw files each <1 MB (largest 319,860 bytes);
  `data/` total 2,324 KB < 5 MB (validate confirms).
- No `PLACEHOLDER` remains in any deliverable (only hit is the word
  inside the smoke test's own assertion string).

## 3. Known gaps / defects

- **Playwright browser binary mismatch (worked around, not fixed).**
  The venv's Playwright expects
  `chromium_headless_shell-1255`, which is not installed; the cache
  holds build 1187 (`~/.cache/ms-playwright/chromium-1187/`). The
  screenshot was taken by launching Playwright with
  `executable_path` pointing at the 1187 Chromium binary — it rendered
  correctly. `playwright install` was not run (would download a new
  browser build; the tester can run it if a re-capture is ever needed).
  Playwright is NOT in `requirements.txt` (Day 22 precedent).
- **Calibration gap 0.228 exceeds 0.15** — reported as a limitation in
  README, insights, and notebook, per plan §3.1. No recalibration was
  applied (out of scope; no plan change).
- **Feature recall is 0.556 (9 test issues)** and the "uncertain" flag
  never fired on the test set (0 predictions <0.50) — both reported
  honestly; not defects, but the tester should not expect the flag to
  appear in the test-set numbers.
- **Team coverage 0% for react, tensorflow, nodejs** — the plan's area
  sets do not match the area labels actually observed in the fetched
  data (`comp:*` for tensorflow, `v8 engine`/`repl`/`util` for nodejs);
  reported in `data/README.md` as found, no re-mapping made without a
  plan change.
- The `test_offline_rebuild` test passes, so the patched
  `data_source.json` (fetch log + `fetch_note`) survives offline
  rebuilds; a future `--live` run would overwrite it with a fresh live
  record (by design).

## 4. Defects fixed in this resume (3, plus the 3 from the blocked run)

- R-1 Chart 03 plotted empty calibration bins as (0, 0) points,
  fabricating a diagonal line to the origin — now plots only n > 0 bins.
- R-2 Chart 01's 5-colour cycle repeated colours across 8 repos —
  distinct 9-colour palette.
- R-3 Chart 01/03 captions clipped off the bottom edge — bottom margin
  added; captions fully visible.
- R-4 (test) `test_no_secrets_in_tree` false-positived on "sk-" inside
  real public issue text — now token-shaped regexes.
- (Earlier run: D-1 `list()` over sparse matrix in `evaluate_model`;
  D-2 synthetic bodies under 30 words; D-3 shared-session quota fix —
  all still in place, see blocked-state record superseded by this file.)

## 5. Next role's first step

**Tester:** start from `coder_handoff.md` §2 (numbers above) and the
working `.venv/` — do not reinstall deps. First step: re-run
`pytest --cov=src --cov-fail-under=30` in the day venv and confirm
24 passed / ~59% coverage, then run the mandatory smoke gate on a fresh
port (8502+), re-capture the screenshot, and hand-validate one class's
precision from `confusion_matrix.csv` (feature: TP 5 ÷ column total 7
= 0.7143 — see `data/README.md` "Manual validation") and record it in
`test_report.md`.
