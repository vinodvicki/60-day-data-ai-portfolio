# Checkpoint — Stage 3 (Coder): PASSED

**Stage:** 3 — coder (resume after the planner amendment, plan §12 item
6). **Date:** 2026-11-30. **Result:** PASSED — full build complete,
all coder gates green.

## Files changed (this stage, resume run)

- `src/classifier.py` — feature rule extended: exact-match `suggestion`
  → feature; ≥50 comment → ≥25.
- `src/data_pipeline.py` — `MIN_CLASS_EXAMPLES` 50 → 25; all ≥50
  references → ≥25.
- `src/make_charts.py` — calibration chart plots only bins with n > 0
  (was fabricating a (0, 0) diagonal); chart 01 gets a distinct
  9-colour palette (was a repeating 5-colour cycle); captions no longer
  clipped (bottom margin added).
- `tests/test_pipeline.py` — ≥50 → ≥25; min-support fixture now a
  24-example class.
- `tests/test_classifier.py` — regression assertions: `Suggestion` →
  feature; `a-suggestion-diagnostics` → None.
- `tests/test_smoke.py` — no-secrets scan now uses token-shaped regexes
  (bare "sk-" false-positived on real issue text like `disk-lru-cache`).
- `data/processed/` (6 frozen files, new) — from one `--offline` run,
  no re-fetch. `data_source.json` patched with the per-repo fetch log
  (pages 5/repo; items/PR/unlabeled counts null = unknown, not zero;
  fetch_date 2026-11-30).
- `outputs/charts/` (4 PNGs, new) — 1280×720, viewed and legible.
- `notebooks/analysis.ipynb` (new, 8 cells) — processed CSVs only;
  baselines + 5-fold CV; 0 error cells, also from a copy without
  `data/raw/`.
- `README.md`, `data/README.md`, `outputs/insights_summary.md` (new
  content, placeholders replaced).
- `screenshots/dashboard.png` (new) — real full-page capture, port 8502,
  528,426 bytes, 1280×5505.
- `coder_handoff.md` (overwritten — blocked-state record replaced with
  the completed build).

Unchanged from the blocked-state build: `src/app.py`,
`data/raw/<slug>_issues.json` × 9, `requirements.txt` (verified identical
to the venv — no re-pin needed), `.venv/`.

## Gate result

- black clean (10 files); ruff clean; mypy clean (10 source files,
  from inside the day folder).
- `pytest --cov=src --cov-fail-under=30`: **24 passed, coverage 59.02%**
  — from the day folder AND from the repo root.
- Notebook: nbconvert exit 0, **0 error cells**; also exit 0 / 0 errors
  from a copy without `data/raw/`.
- Streamlit smoke: port **8502**, HTTP **200** on `/` and on
  `/_stcore/health`, real screenshot captured, server killed, port
  verified free.
- Orchestrator `validate`: **11/11**.
- Final class set: **bug 323 / feature 46, 369 rows**; dropped
  performance 13, documentation 13, question 6. Accuracy **0.9189**,
  macro-F1 **0.7898**; max calibration gap **0.228** (>0.15, reported
  as a limitation); team coverage **55.3%**.

## Known gaps

- Playwright in the venv expects Chromium build 1255, not installed;
  the screenshot used the cached build 1187 via `executable_path`
  (rendered correctly). `playwright install` not run.
- Calibration gap 0.228 exceeds 0.15 — reported as a limitation, no
  recalibration (out of scope).
- Team coverage 0% for react, tensorflow, nodejs (plan area sets do not
  match observed area labels) — reported in `data/README.md`, no
  re-mapping without a plan change.
