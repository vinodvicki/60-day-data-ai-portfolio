# Day 23 — Tester report (STAGE 4: VERIFIED, NO DEFECTS)

**Status:** VERIFIED 2026-11-30 ~16:30 PST. All gates pass. No defects found.
**Day folder:** `~/workspace/goals/60-day-data-ai-portfolio/day-23-ai-powered-bug-report-classifier/`
**Venv:** coder's `.venv/` used as-is; nothing installed.

## 1. Verified numbers

| Check | Command / method | Result |
|---|---|---|
| `py_compile` src + tests | `.venv/bin/python -m py_compile src/*.py tests/*.py` | exit 0 |
| pytest, day folder | `.venv/bin/python -m pytest --cov=src --cov-fail-under=30 -q` | **24 passed, coverage 59.02%** (threshold 30), 26.72 s |
| pytest, repo root | `python -m pytest day-23-ai-powered-bug-report-classifier --cov=day-23-ai-powered-bug-report-classifier/src --cov-fail-under=30 -q` | **24 passed, coverage 59.02%**, 22.23 s |
| black | `.venv/bin/python -m black --check src tests` | clean, 10 files unchanged, exit 0 |
| ruff | `.venv/bin/python -m ruff check src tests` | clean, exit 0 |
| mypy | `.venv/bin/python -m mypy src tests` (inside day folder) | clean, no issues in 10 source files, exit 0 |
| Pipeline `--offline` | `.venv/bin/python src/data_pipeline.py --offline` | exit 0; "369 labeled issues, classes=['bug', 'feature'], macro-F1=0.7898, accuracy=0.9189"; dropped performance 13, documentation 13, question 6 |
| Pipeline reproducibility | `md5sum -c` on pre-run hashes of all 6 processed files | **all 6 byte-identical** (calibration, confusion_matrix, data_source, issues, metrics, predictions); `data_source.json` diff empty — `synthetic: false`, fetch log + `fetch_note` intact |
| Streamlit smoke | `streamlit run src/app.py --server.port 8503` | HTTP **200** on `/`, HTTP **200** on `/_stcore/health` ("ok"); server killed, port 8503 verified free (no listener, connection refused) |
| Screenshot | Playwright, cached Chromium 1187 via `executable_path` (venv expects build 1255, not installed — same workaround as coder) | `screenshots/dashboard.png`: **1280×5485, 528,188 bytes, md5 53a1e44537bac2a7f28624215cc78829** — differs from coder's (1280×5505, 528,426 B, md5 b0e11d3b1ad55cd4222efc6717338745) because it is a fresh capture (different session/port) with a 20 px crop-margin difference; content identical (KPIs, tables, all 4 charts, calibration, limitations, attribution footer all render) |
| Hand validation (no src imports) | from `data/processed/confusion_matrix.csv`: feature precision = TP 5 ÷ predicted-feature column total 7 | **0.7142857142857143**, matches `metrics.csv` exactly; diff vs published rounded 0.7143 = 1.4e-05 (rounding only) |
| Notebook | `jupyter nbconvert --to notebook --execute --inplace notebooks/analysis.ipynb` | exit 0, **8 cells, 0 error cells** |
| Notebook, no-raw copy | same command in a copy without `data/raw/` | exit 0, **8 cells, 0 error cells** |
| Orchestrator validate | `python3 agents/orchestrator.py --day 23 validate` (portfolio root) | **11/11** (README, data/README, 4 charts, insights 3 findings + 1 recommendation, 4 test files, pinned deps, .gitignore, no secrets, data 2324 KB, screenshot 528188 B, pytest 24 passed) |

## 2. Chart legibility (all 4 viewed)

- **01_class_distribution.png** (46,657 B, md5 f2a8d9d9…): 8 distinct repo colours, no repeats; totals 323 / 46; caption fully visible — "Training pool after the >=25-example rule. Dropped classes: documentation (n=13), performance (n=13), question (n=6)." The 3 coder-fixed defects all confirmed fixed.
- **02_confusion_matrix.png** (27,913 B, md5 40aede38…): 63 / 2 / 4 / 5, to scale, legible.
- **03_calibration.png** (60,753 B, md5 66fa1d80…): only n>0 bins plotted (n=7, 18, 26, 23); no fabricated (0,0) diagonal points; caption "Max |confidence − accuracy| gap: 0.228." fully visible.
- **04_per_class_performance.png** (27,415 B, md5 11673748…): precision/recall/F1 per class, legible, to scale.

All 4 chart md5s match the coder's claimed values exactly.

## 3. Docs spot-check vs committed CSVs / notebook (no mismatches)

- Accuracy 0.9189 → published 0.919; macro-F1 0.7898 → 0.790; bug P/R/F1 0.940/0.969/0.955 (n=65); feature 0.714/0.556/0.625 (n=9); confusion 63/2/4/5 — all match `metrics.csv` + `confusion_matrix.csv` (3-decimal rounding).
- Class counts bug 323 / feature 46, 369 rows (295 train / 74 test), dropped performance 13 / documentation 13 / question 6 — match `issues.csv` (369 data rows by csv module; raw-line count 18,160 is multi-line bodies, not rows) and `data_source.json`.
- Team coverage 55.3% (204/369 = 0.5528) — matches `data_source.json`; repo counts in `issues.csv` match `data_source.json` `per_repo_kept` exactly (rust 81, kubernetes 64, pandas 37, react 14, TypeScript 97, vscode 26, tensorflow 41, nodejs 9, next.js 0).
- Calibration gap 0.2277 → published 0.228; share ≥0.80 = 31.1% (23/74); share <0.50 = 0.0% (0/74) — match `calibration.csv` + `data_source.json`. README's "0.6–0.7 bin right 88.9% while claiming 66.1%" matches `calibration.csv` (accuracy 0.8889, mean confidence 0.6612).
- Baselines + CV (notebook-only numbers): majority macro-F1 0.4676 → 0.468; MultinomialNB 0.6563 → 0.656; 5-fold CV 0.9458 ± 0.0127 → 0.946 ± 0.013 — match the re-executed notebook cell outputs.
- `data/README.md` per-repo table: every labeled-kept count, byte size and md5 (first 8) matches the actual `data/raw/*.json` files and `data_source.json`; totals 680 / 1,542,711 bytes; largest raw 319,860 bytes (typescript). Independent count of labeled non-PR items in each raw file equals the claimed kept count for all 9 repos.
- `requirements.txt`: all 11 pins match installed venv versions exactly (checked per-package via `importlib.metadata`).
- Amendment verified in code: `MIN_CLASS_EXAMPLES = 25` (`src/data_pipeline.py:77`); Suggestion regression test present (`tests/test_classifier.py:25-27`, `Suggestion` → feature, `a-suggestion-diagnostics` → None) and passing as part of the 24.
- No `PLACEHOLDER` in any deliverable (only mention is inside `coder_handoff.md` itself). `.gitignore` ignores only `data/raw/*_synthetic.json`; `data/` is committed.

## 4. Defects

**None. No D-1… entries.** Every coder-claimed number reproduced exactly (pytest count, coverage, metrics, counts, chart md5s, validate 11/11).

## 5. Observations (not defects)

- **O-1 — Streamlit log shows a watchdog inotify watch-limit traceback** (`OSError: [Errno 28] inotify watch limit reached`, watchdog `inotify_c.py`) during the smoke run. The app still served HTTP 200 and rendered fully — this is an environment limit, not a code defect. The optimizer may consider `--server.fileWatcherType none` for smoke runs, but no change is required.
- **O-2 — First screenshot attempt was blank.** `networkidle` + 4 s is not enough for Streamlit to deliver content; the retry waiting for the "Bug Report Classifier" title rendered fully. Tester-method note: always wait for app content, not just network idle.
- **O-3 — Coder's "pip freeze diff clean" is loose wording.** A raw `pip freeze` lists ~140 packages (dev tools, jupyter, etc.) vs 11 pins in `requirements.txt`, so a literal diff is not clean. The substantive check passes: every pin in `requirements.txt` matches the installed version exactly. No action needed.
- **O-4 — Known limitations carried forward (reported honestly, not defects):** calibration gap 0.228 > 0.15; feature recall 0.556 (n=9); "uncertain" flag never fired on test set (0 predictions <0.50); team coverage 0% for react/tensorflow/nodejs; Playwright venv expects Chromium build 1255, cache holds 1187 (screenshot via `executable_path` worked).

## 6. Next role's first step

**Optimizer:** start from this report — no code fixes are needed. Verify the re-captured `screenshots/dashboard.png` (1280×5485, md5 53a1e44537bac2a7f28624215cc78829) is the file the README embeds, confirm the frozen tree (charts, CSVs, screenshot) is intact, and proceed to release-ready checks; optionally note O-1/O-3 in the optimizer handoff. Do not re-run a live fetch.
