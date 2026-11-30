# Checkpoint — Stage 2: Planner (Day 23)

**Stage:** 2 of 6 — Planner
**Date:** 2026-11-30 (Monday)
**Day folder:** `~/workspace/goals/60-day-data-ai-portfolio/day-23-ai-powered-bug-report-classifier/`

## Files changed

- `plan.md` — **rewritten** (was the scaffold placeholder): problem, audience, questions, data + definitions (§3/§3.1 copied from brief §2), exact file tree (§4, mirrors Day 22 shape), per-file responsibilities with function signatures (§5), 4 named charts (§6), classifier brief (§7), 11-point §8 success checklist, risks (§9), build order (§10), quality gates (§11), brief-vs-plan differences (§12, plan wins), token note (§13).
- This file (`checkpoint-stage2-planner.md`) — created.
- No other day's files touched; `~/workspace/day-23-push/` untouched (not mine). No live fetch, no GitHub writes, no re-probe.

## Gate result: PASS

Plan is the source of truth for the build. Day 22 patterns carried over: file-tree shape (src/, notebooks/analysis.ipynb, outputs/charts/ 4 charts, tests/ with conftest.py sys.path bootstrap, data/raw + data/processed, screenshots/dashboard.png, README.md, data/README.md, outputs/insights_summary.md, pyproject.toml strict mypy + coverage threshold 30, requirements.txt pinned at optimizer time, .gitignore must NOT exclude data/).

### Decisions locked in the plan

- **Final class set decided ONLY by the brief's ≥50-example rule, at build time.** The 5 candidate categories (bug, feature, documentation, question, performance) are not a promised 5-class model — a 3-class outcome (bug/feature/docs) is acceptable and reportable; never invent labels.
- **Quota-conflict resolution order carried verbatim (§3):** check `/rate_limit` first, fetch only when core `remaining` ≥ 45 (else wait for `reset`); `GITHUB_TOKEN` fallback; synthetic (seed 42) only if both fail. Coder confirms vscode/tensorflow/nodejs on the first fetched page via the <20-labeled-in-5-pages drop rule.
- **Fetch budget:** ≤5 pages/repo × 9 repos = ≤45 core calls, stop early at 120 labeled/repo, body truncated to 2,000 chars, 9 fields kept, no search calls in the coder fetch.
- **Frozen processed set (6 files):** `data_source.json`, `issues.csv`, `metrics.csv`, `calibration.csv`, `confusion_matrix.csv`, `predictions.csv`. No serialized model file (app/notebook retrain in-memory from `issues.csv`, cached with `st.cache_resource`); no SQLite DB this day (roadmap asks for a classifier, not a database).
- **Charts (4):** 01 class distribution (dropped classes named in caption), 02 confusion-matrix heatmap, 03 10-bin calibration (max gap annotated), 04 per-class precision/recall/F1 with support.
- **Dashboard:** KPI row (macro-F1, test accuracy, pooled labeled issues, team coverage %), live try-it classifier (title + body → category, confidence %, top-2, "uncertain — needs human triage" flag < 0.50, rule-based team suggestion), per-class metrics table, charts, limitations, attribution footer.
- **Tester hand-validation:** recompute one class's precision by hand from `confusion_matrix.csv` (TP ÷ column total), recorded in `test_report.md`.
- **Coder gates (§11):** venv with pinned deps; black + ruff clean; mypy `src tests` from inside the day folder, strict-by-default; pytest coverage ≥ 30 from the day folder AND repo root; notebook nbconvert exit 0, 0 error cells, also from a copy without `data/raw/`; Streamlit smoke on fresh port 8502+, HTTP 200 on `/` and `/_stcore/health`, real full-page screenshot, server killed and port verified free; orchestrator validate 11/11; `tests/conftest.py` sys.path bootstrap.

## Brief-vs-plan differences noted (plan wins, §12)

1. No serialized model file — in-memory retrain from `issues.csv` (brief silent on persistence).
2. No SQLite DB — no SQL item in this day's §8 (unlike Day 22).
3. Frozen processed files fixed as 6 CSVs/JSON (brief defines metrics, not on-disk form).
4. Chart set fixed to 4 named charts (brief requires confusion matrix plotted; plan names all four).
5. Final class set explicitly unfrozen — 3, 4, or 5 classes possible per the ≥50 rule.

## Known gaps / defects

1. Issues samples for vscode / tensorflow / nodejs not probe-verified (quota 403s) — coder confirms on first fetched page (§3 drop rule).
2. Label inventories for react / vscode / pytorch / tensorflow / rust not probe-verified (quota 403s) — final label→category counts come from fetched issues, recorded in `data/README.md`.
3. `question` / `performance` may fall under the 50-example rule and be dropped — acceptable, reportable outcome.
4. pytorch stays rejected — do not re-add without a fresh labels probe.

## Next role's first step (Coder)

Read `research_brief.md` + `plan.md` (§3 first: quota-conflict resolution order — check `/rate_limit` and fetch only when core `remaining` ≥ 45), then set up the venv and build `src/data_pipeline.py` per §5, fetching the 9 accepted repos within the ≤45-call budget.
