# Day 24 — Optimizer handoff (Stage 5 of 6)

**Day:** 24 — Software Adoption Trend Dashboard
**Repo:** `vinodvicki/60-day-data-ai-portfolio`, branch `main` (no GitHub writes made by optimizer)
**Day folder:** `~/workspace/goals/60-day-data-ai-portfolio/day-24-software-adoption-trend-dashboard/`
**Date:** 2026-12-01 · **Tester verdict carried forward:** PASS, NO DEFECTS
**Optimizer verdict: RELEASE-READY.** All three tester observations addressed
(2 fixed, 1 deliberately left as-is — see §1). All gates re-run green after
every change. No live API fetch was run; no data file changed.

## 1. Tester observations — decision per item

### Obs 1 — Chart 03 label crowding (FIXED)
- **Before:** `src/make_charts.py` (and the identical dict in `src/app.py`)
  used Go `(-32, 6)`, Flask `(6, 8)`, Rust `(6, -14)`. The three points sit
  within ~0.16 PC units (Go PC1 −0.128/PC2 −0.225, Rust −0.289/−0.218,
  Flask −0.191/−0.301), so the labels touched slightly.
- **After:** Go `(-40, 12)`, Flask `(10, 12)`, Rust `(10, -18)` — same
  values in both files. Chart 03 regenerated from the frozen CSVs only
  (`~/workspace/day24_regen_chart03.py`); no data or chart values changed.
- **Verified:** new `outputs/charts/03_cluster_scatter.png`, 71,862 bytes
  (was 71,879), md5 `df253127cf3d185dc79d42c028f2b750` (was
  `682cc7fed12ee21b3975d5b8b697b7ec`). Viewed the PNG: Go sits up-left,
  Flask up-right, Rust below — all three labels now clearly separated,
  no touching, no clipping. Charts 01/02/04 byte-identical (md5s
  unchanged: `c5361b87…`, `914c0538…`, `5ab35003…`).

### Obs 2 — Vue-legacy / no-releases sentences (FIXED, notebook + dashboard)
- **Before:** the two facts appeared as numbers only in the notebook and
  dashboard (pushed_at/days_since_push/releases_365 in the printed tables);
  the interpretive sentences existed only in README / insights /
  `data/README.md`.
- **After — notebook** (`notebooks/analysis.ipynb`, cell 7, §4 Flagship
  health markdown only — **no code cell touched**): appended
  "Two facts behind the numbers in the table below: Vue's flagship
  (vuejs/vue) is the legacy Vue 2 repo, last pushed 2024-10-10 — 782 days
  before the reference date. Python, Java, Go, and Django publish no
  GitHub Releases at all, so their release cadence is 0 and their NLP
  corpora are description + topics only."
  (edit script: `~/workspace/day24_nb_opt.py`).
- **After — dashboard** (`src/app.py`, Flagship health caption, ~line 363):
  the same two sentences appended to the existing caption ("Vue's flagship
  (vuejs/vue) is read alongside its topic count, which is a lower bound. …
  last pushed 2024-10-10 — 782 days before the reference date. Python,
  Java, Go, and Django publish no GitHub Releases, so their release
  cadence is 0 and their NLP corpora are description + topics only.").
- **Verified:** notebook re-executed with nbconvert — 15 cells, **0 error
  cells** (output `/tmp/day24_nb_opt.ipynb`, 169,603 bytes). Dashboard
  re-captured on fresh port 8504 (see §3): the new caption renders in
  full under the flagship-health table.

### Obs 3 — Flagship-health table wider than the 1280 px capture (LEFT AS-IS)
- **Decision:** cosmetic only; the table is horizontally scrollable in the
  live app via `st.dataframe`, and every column renders there. The only
  "trivial" fixes would drop a column (changes content) or add
  `st.column_config` width overrides (new code for a non-defect, and it
  would still not fit 10 columns in 1280 px). No change made.

## 2. Other optimizer checks / changes

- **README now states the measured results** (was missing): added to
  README.md "How to run" (line 153): "Verified 2026-12-01: **65 tests
  passed, coverage 57.50%** (threshold 30); black, ruff, and mypy clean;
  orchestrator validate 11/11; notebook executes with 0 error cells."
  Counts unchanged by the optimizer's fixes, so no follow-up count fix
  is needed (Day 9/10 lesson).
- **Published-number spot-check (from the committed CSVs, plain csv/math):**
  TypeScript YoY +99.9% (0.999122), CAGR +65.8% (0.657502), momentum 78.4;
  Flask YoY +44.7% (0.446724); React momentum 74.4; silhouette 0.238722;
  issues-per-1k-stars range 0.079632 (Flask) – 460.439441 (dotnet/runtime),
  published 0.1–460.4; cohort shares 2025 sum to exactly 1.000000 in both
  groups; language 2025 total 23,540,867, framework total 152,211. All
  match README.md and `outputs/insights_summary.md`. (Full 100+ number
  check was the tester's; this is the optimizer's spot-check.)
- **No data changed:** all 5 processed CSV md5s identical to the tester's
  §2 values (`clusters.csv 45aa5a2b…`, `flagship_health.csv 3dde9107…`,
  `indicators.csv 1bd6d6c6…`, `new_repo_counts.csv 751e4d94…`,
  `nlp_terms.csv 1728502a…`). No live API fetch run.
- **Config confirmed:** `requirements.txt` pinned with `==` versions
  (pandas 3.1.1, numpy 2.5.5, scikit-learn 1.9.1, scipy 1.18.1,
  matplotlib 3.11.2, streamlit 1.67.0, requests 2.34.2, pytest 9.2.0,
  pytest-cov 7.1.0, jupyter 1.1.1, nbformat 5.11.1); `.gitignore` does NOT
  exclude `data/` (only `data/raw/*_synthetic.json` + caches/venv/secrets);
  README Visuals section embeds all 4 charts + the dashboard preview.
- **No refactoring:** no working code restructured, no dependencies added,
  no other files touched. Root README.md / CHANGELOG.md untouched.

## 3. Gates re-run after the changes (all exit 0)

| Gate | Command | Result |
|---|---|---|
| pytest (day folder) | `.venv/bin/python -m pytest --cov=src --cov-fail-under=30 -q` | **65 passed in 28.44 s, coverage 57.50%** |
| pytest (repo root) | `day-24-.../.venv/bin/python -m pytest day-24-.../tests --cov=day-24-.../src --cov-fail-under=30 -q` | **65 passed in 16.91 s, coverage 57.50%** |
| black | `.venv/bin/python -m black --check src tests` | clean, 14 files unchanged |
| ruff | `.venv/bin/python -m ruff check src tests` | all checks passed |
| mypy | `.venv/bin/python -m mypy src tests` (inside day folder) | `Success: no issues found in 14 source files` |
| notebook | `nbconvert --to notebook --execute notebooks/analysis.ipynb --output /tmp/day24_nb_opt.ipynb --allow-errors` | 15 cells, **0 error cells** |
| orchestrator validate | `python3 agents/orchestrator.py --day 24 validate` (from portfolio root, run twice — before and after the screenshot swap) | **11/11 checks passed** both times |
| Streamlit smoke (fresh port 8504) | `.venv/bin/python -m streamlit run src/app.py --server.port 8504 --server.headless true` | **HTTP 200 on `/`** and **HTTP 200 on `/_stcore/health`**; server log clean (no error/traceback/exception) |

## 4. Screenshot — re-captured (md5 CHANGED, expected)

`app.py` changed (caption text + cluster label offsets), so the old
capture no longer matches the live app and was re-captured with
`~/workspace/day24_shot.py` (Day 23 venv Python, tall-viewport method):

- **New `screenshots/dashboard.png`: 1280×7828 px, 735,687 bytes,
  md5 `be492dd1b38808018e3af020157577a3`** (old: 1280×7806 px, 720,962
  bytes, md5 `f7da6c878b24da444177a74c18a80758`). The +22 px height is the
  longer flagship-health caption wrapping to an extra line.
- Viewed the new capture: KPI row, trend, momentum table, cluster scatter
  (Go/Flask/Rust labels separated), flagship-health table with the two
  new sentences in its caption, all NLP tables, all 9 sampling
  limitations, footer attribution — all render fully.
- Server killed after capture; **port 8504 verified free** (`ss` shows no
  listener, curl returns 000).

## 5. Files changed by this stage

- `src/make_charts.py` — chart-03 label offsets only (Go/Flask/Rust).
- `src/app.py` — same label offsets + two sentences in the flagship-health
  caption.
- `outputs/charts/03_cluster_scatter.png` — regenerated (new md5 above).
- `notebooks/analysis.ipynb` — cell 7 markdown only (two sentences).
- `README.md` — one verified-results line added (line 153).
- `screenshots/dashboard.png` — re-captured (new md5 above).
- `optimizer_handoff.md` (this file), `checkpoint-stage5-optimizer.md`.
- Supporting scripts (outside the day folder, under `~/workspace/`):
  `~/workspace/day24_nb_opt.py`, `~/workspace/day24_regen_chart03.py`.

Untouched: all 5 processed CSVs, `data/raw/`, `data/data_source.json`,
charts 01/02/04, `outputs/insights_summary.md`, `data/README.md`,
`requirements.txt`, `.gitignore`, `pyproject.toml`, root README/CHANGELOG.

## 6. Known gaps / defects

None. The only deliberately unresolved item is observation 3 (flagship
table wider than the 1280 px capture — cosmetic, scrollable live), recorded
in §1 with the reason.

## 7. Handoff to the publisher/reviewer (Stage 6)

First step: run the frozen-tree check immediately before pushing —
re-verify every file the READMEs reference exists on disk, noting the
**new** screenshot md5 `be492dd1b38808018e3af020157577a3` (1280×7828 px,
735,687 bytes) and the **new** chart-03 md5
`df253127cf3d185dc79d42c028f2b750`. Then push the day folder and verify the
live GitHub page renders, including the README Visuals section (4 charts +
dashboard preview) and the "Verified 2026-12-01: 65 tests passed,
coverage 57.50%" line.
