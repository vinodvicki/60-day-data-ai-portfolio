# Day 24 — Coder handoff (Stage 3 of 6)

**Status:** COMPLETE — all coder gates pass. Day folder:
`~/workspace/goals/60-day-data-ai-portfolio/day-24-software-adoption-trend-dashboard/`

## What was produced

Full project tree per plan §4 (no extra files beyond gitignored caches):

- `src/data_pipeline.py` — live fetch (34 core + 51 search calls, paced,
  one shared session; `/rate_limit` gate first), trimming at fetch time,
  builds the 5 frozen processed CSVs + `data/data_source.json`; CLI
  `--live | --offline | --use-cache | --synthetic`.
- `src/indicators.py` — YoY, CAGR, cohort share (mixed-group guard),
  growth clip, min–max norm, momentum formula (0.40/0.25/0.20/0.15),
  recency score/band, issues per 1k stars.
- `src/clustering.py` — 7 features, k-means k=3 `random_state=42`,
  silhouette, centroid-derived labels, PCA 2-D (display only).
- `src/nlp.py` — tokenise + English/project stopwords, unigram/bigram
  frequencies, corpus builder (draft/prerelease excluded).
- `src/make_charts.py` — the 4 frozen PNGs from processed CSVs only.
- `src/app.py` — Streamlit trend explorer per plan §5.1 (group toggle,
  item multi-select, metric selector, KPI row, trend, momentum ranking,
  clusters, flagship health, NLP, limitations always visible, footer
  attribution).
- `data/raw/` — 17 trimmed `<slug>_meta.json` + `search_counts.json`
  (51 records). `data/processed/` — the 5 frozen CSVs.
  `data/data_source.json` (at `data/`, per plan §12 item 8).
- `notebooks/analysis.ipynb` — 15 cells, reads processed CSVs only,
  `_find_root()` from the notebook location.
- `outputs/charts/` — 4 PNGs; `outputs/insights_summary.md` — 3 findings
  + 1 recommendation, all 9 limitations in short form.
- `README.md` (4 charts + dashboard preview embedded), `data/README.md`
  (provenance, fetch outcome, stopword list, hand validation).
- `tests/` — conftest + 6 test files (65 tests), `pyproject.toml`
  (strict-by-default mypy), `requirements.txt` (pinned),
  `.gitignore` (identical to Day 23's; does NOT exclude `data/`), `LICENSE`.

Supporting scripts (outside the day folder, kept under `~/workspace/`):
`~/workspace/day24_shot.py` (Playwright tall-viewport screenshot),
`~/workspace/day24_notebook_gen.py` (notebook generator),
`~/workspace/day24_live_fetch.log` (live-fetch transcript).

## Verified numbers

- **Live fetch (run once, 2026-12-01):** core quota 59 remaining before,
  55 after (hourly window rolled over mid-fetch); search 10/min, no 403s,
  no 429s. All 17 flagships **verified** on first fetch; **0 unresolved**.
  51 search counts fetched; exit code 0. Fetched counts match the probe
  to within a few dozen (Python 2025: 6,865,420 fetched vs 6,865,435
  probed — the expected `total_count` estimate shift).
- **Row counts:** `new_repo_counts.csv` 51 rows; `indicators.csv` 17;
  `flagship_health.csv` 17; `clusters.csv` 17; `nlp_terms.csv` 174
  (159 per-item + 15 overall). All 17 items retained — no threshold rule
  applied (plan §0).
- **Cohort totals (fetched):** languages 2025 = 23,540,867; frameworks
  2025 = 152,211. Shares computed from these at build time (the brief's
  printed 23,297,469 total is wrong — see `data/README.md`).
- **Headlines:** TypeScript YoY +99.9% (CAGR +65.8%), Python +70.1%
  (CAGR +46.2%); momentum leaders TypeScript 78.4 (languages), React
  74.4 (frameworks); silhouette **0.2387** (weakly separated, < 0.25);
  clusters: High-volume incumbents (JS, Python, TS, React), Fast risers
  (Go, Rust, Next.js, Spring Boot, Flask, Django, Laravel, Angular, Vue),
  Steady niche (Java, C#, Kotlin, Swift).
- **Venv:** `.venv` works; pinned versions verified by `pip freeze`:
  pandas 3.1.1, numpy 2.5.5, scikit-learn 1.9.1, scipy 1.18.1,
  matplotlib 3.11.2, streamlit 1.67.0, requests 2.34.2, pytest 9.2.0,
  pytest-cov 7.1.0, jupyter 1.1.1, nbformat 5.11.1; ruff 0.17.4,
  black 26.10.1, mypy 2.4.1.
- **Gates (all exit 0):**
  - `black --check src tests` — clean (14 files).
  - `ruff check src tests` — clean.
  - `mypy src tests` (from inside the day folder) — clean, 14 files.
  - `pytest --cov=src --cov-fail-under=30` — **65 passed** from the day
    folder (coverage **57.50%**) and **65 passed** from the repo root
    (coverage 57.50%).
  - Notebook `nbconvert --execute` — exit 0, **0 error cells** (15 cells,
    169,337 bytes); also 0 error cells from a copy without `data/raw/`.
  - `python -m src.data_pipeline --offline` — reproduces all 5 processed
    files **byte-identically** (md5-verified) and leaves
    `data_source.json` untouched.
  - Streamlit smoke on port **8502**: HTTP **200** on `/` and on
    `/_stcore/health`, clean server log; real full-page screenshot
    `screenshots/dashboard.png` — **1280×7806, 720,962 bytes,
    md5 f7da6c878b24da444177a74c18a80758** (tall-viewport method);
    server killed by PID and port 8502 verified free afterwards.
  - Orchestrator validate — **11/11** (run from the portfolio root:
    `python3 agents/orchestrator.py --day 24 validate`; the task's
    `../../agents/orchestrator.py` path does not exist from the day
    folder — the correct invocation is from the portfolio root).
- **Hand-validated metric (coder):** Python YoY 2024→2025 recomputed by
  hand from `new_repo_counts.csv`: (6,865,420 − 4,035,331) / 4,035,331 =
  0.701328 → **+70.1%**, matching `indicators.csv` `yoy_2025 = 0.701328`
  exactly (diff 0.0 pp). Cross-checks: JavaScript +19.2%, TypeScript
  +99.9% — both match. Recorded in `data/README.md`.
- **Data sizes:** largest raw file 215 KB (`spring-boot_meta.json`);
  `data/` total 1.54 MB; day folder total 3.4 MB excl. `.venv`/caches.
  No committed file over 1 MB.

## Known gaps / defects

1. **Vue flagship is the legacy Vue 2 repo** (`vuejs/vue`, per the plan's
   canonical list): description "This is the repo for Vue 2. For Vue 3,
   go to https://github.com/vuejs/core", last pushed 2024-10-10 — 782
   days before the reference date, band "stale", recency component 0,
   momentum 10.8 (lowest). Disclosed in README, insights, notebook,
   dashboard. Not a bug — the plan fixes this flagship.
2. **Four flagships publish no GitHub Releases** — Python, Java, Go,
   Django return `[]` from `/releases` (verified live with direct API
   calls after the fetch). Their `releases_365` is 0 and their NLP
   corpora are description + topics only (Python: 1 doc / 3 tokens).
   Real data fact, disclosed everywhere.
3. **NLP top terms dominated by URL fragments** (`https` 7,034; `com`
   6,422; `https com` 5,833) from links inside release bodies — an
   artefact of the frozen tokenisation/stopword list. Disclosed in README
   and insights; the list was not changed after the fact.
4. **Clusters weakly separated** — silhouette 0.2387 < 0.25; the "Fast
   risers" cluster contains two decliners (Django −6.4%, Angular −5.3%).
   The label describes the cluster-centroid average (+18.5% growth);
   disclosed in the insights summary and notebook.
5. **Bugs found and fixed during the build** (no longer present):
   `data_source.json` `items` list was overwritten by the summary dict's
   `items` count — renamed the summary key to `item_count`, then re-ran
   `--live` (resumed from cache, no re-fetch) to rewrite it; only
   `clusters.csv` (z-column names → the plan §4 names) and
   `data_source.json` changed, the other 4 CSVs verified byte-identical.
   Notebook had two errors (Series `.date`, exact float equality vs the
   6-decimal CSV) — fixed in the generator, re-executed clean.
   First screenshot attempt caught a 900 px loading screen (false-stable
   height) — the shot script now waits for "Sampling limitations" text
   before measuring; the committed PNG is the full 7,806 px retake.
6. **Playwright version note:** the Day 23 venv's Playwright expects
   `chromium_headless_shell-1255`, which is not in the browser cache —
   `~/workspace/day24_shot.py` pins the cached `chromium-1187`
   executable explicitly. The tester should reuse that script.

## Next role's first step (tester)

Re-run `pytest --cov=src --cov-fail-under=30` in the coder's `.venv`
(never install the project's own deps from scratch), then run the
mandatory smoke gate on a fresh port (8502+, never 8501): HTTP 200 on
`/` and `/_stcore/health`, real full-page screenshot to
`screenshots/dashboard.png` (reuse `~/workspace/day24_shot.py` with the
Day 23 venv's Python), kill the server, verify the port is free. Then
hand-validate **one different metric** from the committed CSVs (the
coder already validated Python YoY +70.1% — try TypeScript CAGR +65.8%
or React issues-per-1k-stars 6.5) and record it in `test_report.md`.
