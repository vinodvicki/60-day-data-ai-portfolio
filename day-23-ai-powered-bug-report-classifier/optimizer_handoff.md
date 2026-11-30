# Day 23 — Optimizer handoff (STAGE 5: RELEASE-READY, NO CODE CHANGES)

**Status:** RELEASE-READY 2026-11-30. Tester report verified verbatim; no code
fixes were needed and none were made. No live fetch re-run.
**Day folder:** `~/workspace/goals/60-day-data-ai-portfolio/day-23-ai-powered-bug-report-classifier/`

## 1. What was checked (exact paths)

- `screenshots/dashboard.png` — tester's re-capture confirmed on disk:
  **1280×5485, 528,188 bytes, md5 53a1e44537bac2a7f28624215cc78829**
  (`file` + PIL both report 1280×5485). It is the file the README embeds:
  `README.md:108` `![Dashboard](screenshots/dashboard.png)`. The README cites
  no size/md5 for the screenshot, so there was no stale reference to correct
  and the README was left untouched. (The coder's superseded capture —
  1280×5505, 528,426 B, md5 b0e11d3b… — is cited only in the historical
  `coder_handoff.md:131-132`; that file is a stage record, not a deliverable,
  so it was left as written.)
- Frozen tree intact — all 4 charts (`outputs/charts/01`–`04`, md5s
  f2a8d9d9 / 40aede38 / 66fa1d80 / 11673748, sizes 46,657 / 27,913 / 60,753 /
  27,415 B, matching the tester exactly), the dashboard screenshot above,
  all 6 processed files (`data/processed/`:
  `data_source.json`, `issues.csv`, `metrics.csv`, `calibration.csv`,
  `confusion_matrix.csv`, `predictions.csv`), all 9 raw JSONs, the notebook
  (`notebooks/analysis.ipynb`, 8 cells), and every README-referenced file.
- `.gitignore` matches plan §11: ignores only `data/raw/*_synthetic.json`
  (plus standard `__pycache__/`, `.venv/`, `.env`, `*.key`, `*.log`,
  `.streamlit/secrets.toml`, `.pytest_cache/`, `.ipynb_checkpoints/`,
  `.coverage`, `.mypy_cache/`); `data/` is NOT excluded.
- `requirements.txt`: all 11 pins match the venv exactly
  (pandas 3.1.1, numpy 2.5.5, matplotlib 3.11.2, scikit-learn 1.9.1,
  scipy 1.18.1, streamlit 1.67.0, requests 2.34.2, pytest 9.2.0,
  pytest-cov 7.1.0, jupyter 1.1.1, nbformat 5.11.1 — checked per-package via
  `importlib.metadata`). `src/requirements.txt` forwards with
  `-r ../requirements.txt`; no version listed twice.
- `src/app.py` spot-check: try-it box shows top-2 classes, the
  "uncertain — needs human triage" flag below 0.50 (line 161), and the team
  labelled a rule-based suggestion, "not a model output" (line 165).

## 2. Verified numbers (optimizer re-runs, this stage)

| Check | Result |
|---|---|
| pytest (day folder) | **24 passed, coverage 59.02%** (threshold 30), 22.74 s |
| black | clean, 10 files unchanged |
| ruff | clean |
| mypy (inside day folder) | clean, no issues in 10 source files |
| Orchestrator validate (portfolio root) | **11/11** (pytest 24 passed in 12.15 s; data/ 2324 KB; screenshot 528,188 B) |
| Day-folder size excl. venv/caches | 3,666,624 B (< 5 MB); largest raw 319,860 B (< 1 MB) |

No code changed, so no Streamlit smoke re-run was required (app.py
unchanged; tester's port-8503 smoke stands). No live fetch re-run.

## 3. Number spot-checks vs committed CSVs (tester figures reused verbatim)

- `metrics.csv`: accuracy 0.9189189 → published 0.919; macro-F1 0.7897727 →
  0.790; bug P/R/F1 0.940/0.969/0.955 (n=65); feature 0.714/0.556/0.625
  (n=9). All match README + `outputs/insights_summary.md` at 3-decimal
  rounding.
- `confusion_matrix.csv`: bug→bug 63, bug→feature 2, feature→bug 4,
  feature→feature 5 — matches both docs.
- `issues.csv` (csv module): 369 rows; bug 323 / feature 46; split
  train 295 / test 74.
- `predictions.csv`: 74 rows, 68 correct (accuracy 0.9189); confidence
  ≥0.80: 23 (31.1%); <0.50: 0 (0.0%); `uncertain` true on 0 rows.
- `calibration.csv`: max gap 0.2277 (0.6–0.7 bin: mean confidence 0.6612,
  accuracy 0.8889) → published 0.228; 0.7–0.8 bin accuracy 0.9615 vs
  confidence 0.7503 — matches insights Finding 3 (96.2% / 75.0%).
  Bug share of test set 65/74 = 87.8% — matches Finding 1.
- `data_source.json`: `synthetic: false`; team coverage 0.5528 → 55.3%
  (204/369); `per_repo_kept` matches the README/data/README per-repo
  counts (TypeScript 97, rust 81, kubernetes 64, tensorflow 41, pandas 37,
  vscode 26, react 14, nodejs 9, next.js 0).
- Notebook (`notebooks/analysis.ipynb`, 8 cells): CV 0.9458 and baselines
  majority 0.4676 / MultinomialNB 0.6563 present in executed outputs —
  match published 0.946 ± 0.013 / 0.468 / 0.656.
- `data/README.md` per-repo table: all 9 byte sizes and md5 (first 8)
  re-checked against the raw files on disk — all match; totals
  680 labeled / 1,542,711 bytes re-summed exactly.
- Secret grep: only `GITHUB_TOKEN` env-var references in code (never a
  value); no credentials in the tree.

## 4. Plan §8 success checklist (11/11)

1. Problem + audience in README — PASS.
2. Data provenance in `data/README.md` (9-repo list, fetch budget, quota
   incident, per-repo kept counts, label→category counts) — PASS.
3. 2+ labelled charts — PASS (4).
4. 3 findings + 1 recommendation in `outputs/insights_summary.md` — PASS
   (validate confirms).
5. README with setup, sample outputs, limitations — PASS.
6. No credentials; no huge files (data/ 2324 KB, largest raw 319,860 B) —
   PASS.
7. One metric manually validated (tester: feature precision 5/7 =
   0.7142857, recorded in `test_report.md`) — PASS.
8. Pipeline end-to-end (`--live` coder run; `--offline` tester re-run
   byte-identical on all 6 processed files) — PASS.
9. Notebook runs top-to-bottom, 0 error cells, also from a copy without
   `data/raw/` — PASS (tester).
10. Simple ticket classifier with confidence scores live in the dashboard
    (category + confidence % + top-2 + "uncertain" flag + rule-based team) —
    PASS.
11. Final class set by the ≥25-example rule only (bug 323 / feature 46;
    dropped performance 13, documentation 13, question 6, all reported);
    team suggestion labelled a transparent rule, not a model output, on
    every surface — PASS.

## 5. Files changed

**None.** No source, test, chart, CSV, screenshot or doc file was edited in
this stage — every check passed as found. Only new files written:
`optimizer_handoff.md` (this file) and `checkpoint-stage5-optimizer.md`.

## 6. Known gaps / carried observations (not defects)

- O-1 (tester): Streamlit log shows a watchdog inotify watch-limit
  traceback (`OSError: ENOSPC`) during smoke runs; app still serves HTTP
  200 and renders fully — environment limit, not a code defect. No change.
- O-3 (tester): coder's "pip freeze diff clean" is loose wording (raw
  freeze lists ~140 packages vs 11 pins); the substantive per-pin check
  passes 11/11 (see §1). No action.
- Known limitations, reported honestly in README + insights: calibration
  gap 0.228 > 0.15; feature recall 0.556 (n=9); "uncertain" flag never
  fired on the test set (0 predictions <0.50); team coverage 0% for react /
  tensorflow / nodejs; Playwright venv expects Chromium build 1255, cache
  holds 1187 (screenshot via `executable_path` worked).
- `data/processed/data_source.json` per-repo `items_seen` / `prs_dropped` /
  `unlabeled_dropped` are null (unknown, not zero) — recorded as such in
  `data/README.md`; totals (4,500 fetched, 680 kept, 3,820 dropped) are
  known. Not recoverable without a re-fetch; documented, not a defect.

## 7. Next role's first step

**Publisher:** frozen-tree check immediately before pushing — re-verify
every file the READMEs reference exists on disk (4 charts, dashboard
screenshot 528,188 B md5 53a1e445…, 6 processed files, 9 raw JSONs), then
push per the Day 22 pattern (binaries first via the browser, then text
batches). Do NOT touch `~/workspace/day-23-push/` — the publisher builds
it. Remote head at Day 22 live: 578d7726, CI #207 green.
