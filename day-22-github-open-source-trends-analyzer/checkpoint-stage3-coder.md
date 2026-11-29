# Checkpoint — Stage 3 (Coder), Day 22 GitHub Open-Source Trends Analyzer

**Stage:** 3 — Coder. **Date:** 2026-11-29. **Status:** COMPLETE, all gates passed.

## What was built

Full Day 22 project per `plan.md` (frozen tree, no extra files):

- `src/__init__.py`, `src/data_pipeline.py` (live fetch + offline rebuild +
  synthetic fallback), `src/analysis.py` (pure metric functions, no ML),
  `src/make_charts.py` (4 charts), `src/app.py` (Streamlit dashboard).
- `data/raw/` — 60 raw JSONs (6 × 10 repos, plan's exact filenames);
  `data/processed/` — exactly the 7 frozen files
  (`data_source.json`, `repo_summary.csv`, `issue_activity.csv`,
  `releases.csv`, `momentum.csv`, `summary_stats.csv`,
  `github_trends.sqlite`).
- `notebooks/analysis.ipynb` (9 cells, executed in place, 0 error cells;
  ≥3 SQL queries; `_find_root()` from the notebook location).
- `tests/` — `conftest.py` (sys.path bootstrap) + 4 test files, 25 tests.
- `README.md` (4 charts + dashboard screenshot embedded),
  `data/README.md`, `outputs/insights_summary.md`,
  `outputs/charts/` (4 PNGs, 1280×720), `screenshots/dashboard.png`
  (real capture), `requirements.txt` (pinned), `pyproject.toml`
  (scaffold strict mypy), `.gitignore`, `.pre-commit-config.yaml`,
  `LICENSE` (scaffold, unchanged).

## Live fetch (2026-11-29, unauthenticated)

- **100 calls, all HTTP 200: 50 core + 50 search, ~6 minutes**
  (search paced ≥ 7 s, core ~1 s). No 403/429, no quota stop, no retry.
- Both brief-§6 unverified items verified on first use:
  search date qualifiers (`created:>=` / `closed:>=`) returned 200 for
  all 10 repos (no fallback needed); `contributors?per_page=100`
  returned the standard `login` + `contributions` array.
- No synthetic data anywhere (`data_source.json`: `"source": "live"`,
  `"synthetic": false`). Rejected repos stayed rejected.

## Defects found and fixed in-stage

1. **Data size 19.06 MB / 3 files over 1 MB** (full release bodies
   ~10.7 MB, issue bodies ~7.2 MB). The plan's stated fallback
   (git-ignore the issues lists) would only remove ~7.2 MB, leaving
   ~11.9 MB — still over the limit — so raw files instead store only
   the fields the metrics consume (releases: tag/published/prerelease/
   draft; issues: number/created/closed + `pull_request` marker;
   contributors: login/contributions), trimmed at fetch time by
   `trim_releases` / `trim_issues` / `trim_contributors` in
   `src/data_pipeline.py`. Applied to the fetched files with no
   re-fetch (quota spent). **Result: data/ = 420,926 bytes, largest
   file `github_trends.sqlite` (20,480 bytes).** Recorded in
   `data/README.md`.
2. **Median days to close used date-only precision**, producing exact
   0.0 for 6 of 10 repos. Switched `median_days_to_close` to full
   timestamp precision (fractional days); medians are now 0.00–0.50
   days. Momentum scores unchanged (close-speed bands unchanged).
3. **`make_charts._save` passed `figsize` to `savefig`** (TypeError).
   Fixed to `fig.set_size_inches(12.8, 7.2)` before saving.
4. **Chart 02 right panel** showed empty rows for react/tensorflow
   (no closed issue in the newest-100 sample) with no explanation.
   Now annotates every bar with value + n, and "no closed issue in
   sample (n=0)" where there is no median.
5. **First dashboard screenshot caught Streamlit's loading skeleton**
   (headless `--screenshot` with virtual-time-budget). Re-captured
   with Playwright: wait for the title text + 4 s settle, full-page
   screenshot (82,375 bytes, verified rendered).
6. **Smoke test self-match:** `test_no_secrets_in_tree` flagged its
   own token-pattern literals; the test now skips itself. Its
   gitignore assertion also matched `data/raw/*_synthetic.json` as a
   broad exclusion; now checks exact broad patterns line by line.
7. **Lint/type nits:** unused import, `datetime.UTC` alias, SIM401,
   FURB162 `fromisoformat` Z-handling, mypy literal-type annotations
   in `test_analysis.py`.

## Gate results (exact numbers)

| Gate | Result |
|---|---|
| `black --check src tests` | clean (10 files) |
| `ruff check src tests` | clean, 0 errors |
| `mypy src tests` (from day folder) | clean, no issues in 10 files |
| `pytest --cov=src --cov-fail-under=30` | **25 passed**, coverage **64.10%** (threshold 30) |
| Notebook nbconvert (in place) | exit 0, **0 error cells** |
| Streamlit smoke, port **8502** | HTTP **200** on `/`, HTTP **200** on `/_stcore/health`; real screenshot `screenshots/dashboard.png` **82,375 bytes**; server killed, port 8502 verified free |
| Orchestrator validate (from day folder, `python3 ../agents/orchestrator.py --day 22 validate`) | **11/11** |
| Hand-validation | rust-lang/rust momentum **95.3, diff 0** (all four sub-scores match); react/react closure rate **diff 0.0** |
| Data sizes | each raw file < 1 MB; day data total **420,926 bytes** (< 5 MB) |

Note on the validate path: the task text says
`python3 ../../agents/orchestrator.py`, but from the day folder the
orchestrator lives at `../agents/orchestrator.py` (verified by
`ls ../agents/`); the `../../` path does not exist.

## Headline numbers (verified)

- Top momentum: rust-lang/rust **95.3**, nodejs/node **95.1**,
  vercel/next.js **94.4**; bottom: tensorflow/tensorflow **61.2**.
- Total stars 10 repos: **1,438,725**; total stable releases 12mo: **258**.
- Most stars: react/react **252,931** (momentum rank 9, 73.0).
- Mean lifetime issue closure rate: **0.9179**.
- Median days to close across repos: **0.1** (thin samples, n=0–8).

## Known gaps / defects (for the tester)

- Median time-to-close samples are thin by construction (newest 100
  issues are mostly PRs; react and tensorflow n=0, no median). Flagged
  `median_close_thin` in `issue_activity.csv` and noted on every
  surface — not a code defect, a property of the brief's definition.
- Node's latest "stable" release is the tag `v27.0.0-alpha.0.2.0`
  because GitHub marks it `prerelease: false`; shown as returned, per
  the brief's flag rule. Noted in README / data/README.md / insights.
- `src/app.py` is 0% covered by pytest (expected — exercised by the
  smoke test, not by pytest). `src/data_pipeline.py` live-fetch paths
  (fetch_repo, main --live) are uncovered — they ran once live and are
  not re-runnable without quota.
- Playwright 1.55.0 was installed into the day venv only, for the
  smoke screenshot; it is NOT in `requirements.txt` (not a runtime
  dependency).
