# Checkpoint — Stage 2: Planner (Day 22)

**Day:** 22 — GitHub Open-Source Trends Analyzer
**Stage:** 2 of 6 (Planner) — complete
**Date:** Sunday 2026-11-29 (America/Los_Angeles)
**Roadmap entry:** "Assess issue activity, releases, stars, contributors, and maintenance momentum across projects. Deliverable: Developer ecosystem trends dashboard." Sector: Technology & Software, Phase 2.

## Files changed

- `plan.md` — written (placeholder replaced): problem, audience, questions, exact frozen file tree, per-file responsibilities, metric definitions copied from the brief (§3.1), pipeline design (live fetch within the brief's budget, per-repo raw JSON cache, `--offline` rebuild, labelled-synthetic fallback seed 42), Streamlit dashboard design, test plan, §8 success checklist, quality gates (§11), brief-vs-plan differences (§12).
- `checkpoint-stage2-planner.md` — this file.
- No other files touched. No code, tests, or READMEs written (other roles' work). `research_brief.md` not edited.

## Gate result: PASS

### Plan summary

- **Source of truth:** `research_brief.md` read in full; Day 21 `plan.md` used as structure/template reference only (sections, §8 checklist shape), no Day 21 content carried over.
- **File tree frozen:** 60 raw JSONs (6 per repo × 10 repos) under `data/raw/`; 7 frozen processed files (`data_source.json`, `repo_summary.csv`, `issue_activity.csv`, `releases.csv`, `momentum.csv`, `summary_stats.csv`, `github_trends.sqlite`); `src/` with `data_pipeline.py`, `analysis.py`, `make_charts.py`, `app.py`; `notebooks/analysis.ipynb`; 4 charts; 5 test files; `screenshots/dashboard.png`.
- **Charts (exact names):** `01_stars_and_growth.png`, `02_issue_activity.png`, `03_release_cadence.png`, `04_maintenance_momentum.png`.
- **Metrics:** copied verbatim from brief §3 — issue activity (search-based counts, 90-day window from 2026-08-31, median days to close from newest 100 issues, PRs excluded), releases (12-mo stable count from 2025-11-29, cadence 365/count), stars (point-in-time + stars/year proxy), contributors (Link-header total, top-10 share of top-100), maintenance momentum 0–100 with fixed weights 0.30 / 0.25 / 0.25 / 0.20 and explicit sub-score bands, always reported with all four sub-scores.
- **Gates stated in plan §11:** black + ruff clean; `mypy src tests` strict-by-default from inside the day folder; `pytest --cov=src --cov-fail-under=30` (threshold 30 confirmed from workspace-root `CHANGELOG.md` "Coverage" section — lowest day Day 08 at 34.94%, rounded down to nearest 5); notebook nbconvert exit 0; Streamlit smoke on fresh port 8502+, HTTP 200 on `/` and `/_stcore/health`, real screenshot, server killed + port verified free; orchestrator validate 11/11 from inside the day folder; `tests/conftest.py` adds the day folder to `sys.path`.
- **Data-commit rule:** raw files < 1 MB each, day total < 5 MB; `.gitignore` must NOT exclude `data/` (only `data/raw/*_synthetic.json` is ignored). Chart images embedded in the README Visuals section at build time.
- **No ML model.** No analyses beyond the roadmap entry.

### Brief-vs-plan differences (plan wins, recorded in plan §12)

1. SQLite DB (`github_trends.sqlite` + ≥3 SQL queries in the notebook) added — brief defines CSVs only; storage format, no new analysis.
2. Raw-file naming fixed to exact 6 filenames per repo (60 files), with the 5 search calls consolidated into one `<repo-slug>_search.json` per repo.
3. Explicit data-size fallback added (git-ignore per-repo issues lists if the day total exceeds 5 MB, recorded in `data/README.md`).
4. No other differences — repo list, formulas, weights, budget, pacing, synthetic rules, attribution copied unchanged.

### Carried forward (from the brief, for the coder)

1. Search date qualifiers (`created:>=` / `closed:>=`) not probe-executed — verify on first use; fallback is unfiltered total + issues-list sample.
2. `contributors?per_page=100` shape not probe-executed — standard array, low risk.
3. Canonical-name rule: use `full_name` from the metadata response in every later call (`react/react`, not `facebook/react`).
4. `microsoft/typescript` displays API-returned `"language": "Go"` as-is; its releases filter to stable `^v\d` tags.
5. The 5 rejected repos stay rejected (brief §1.4).

## Next role's first step (Coder)

Read `research_brief.md` + `plan.md`, set up the venv with the pinned `requirements.txt`, then build `src/data_pipeline.py` first — live fetch within the brief's budget (50 core / 60 per hour, 50 search at ≥7 s pacing, page 1 only), writing the 60 per-repo raw JSONs before any analysis code.
