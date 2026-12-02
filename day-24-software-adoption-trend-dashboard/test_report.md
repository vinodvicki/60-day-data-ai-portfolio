# Day 24 — Tester report (Stage 4 of 6)

**Day:** 24 — Software Adoption Trend Dashboard
**Repo:** `vinodvicki/60-day-data-ai-portfolio`, branch `main` (no GitHub writes made by tester)
**Day folder:** `~/workspace/goals/60-day-data-ai-portfolio/day-24-software-adoption-trend-dashboard/`
**Date:** 2026-12-01 · **Tester venv:** the coder's `.venv` (Python 3.12.3) — no dependencies installed from scratch
**Verdict: PASS — no defects.** All coder claims re-verified independently. Two minor cosmetic observations (not defects, no rework required) are listed in §9.

## 1. Gates re-run (every command, exit code, exact figure)

All commands run inside the day folder unless stated otherwise.

| Gate | Command | Exit | Result |
|---|---|---|---|
| py_compile | `.venv/bin/python -m py_compile src/*.py tests/*.py` | 0 | all src + tests files compile |
| black | `.venv/bin/python -m black --check src tests` | 0 | clean, 14 files would be left unchanged |
| ruff | `.venv/bin/python -m ruff check src tests` | 0 | all checks passed |
| mypy | `.venv/bin/python -m mypy src tests` (inside day folder) | 0 | `Success: no issues found in 14 source files` |
| pytest (day folder) | `.venv/bin/python -m pytest --cov=src --cov-fail-under=30 -q` | 0 | **65 passed in 34.11 s, coverage 57.50%** (threshold 30) |
| pytest (repo root) | `day-24-.../.venv/bin/python -m pytest day-24-software-adoption-trend-dashboard/tests --cov=day-24-software-adoption-trend-dashboard/src --cov-fail-under=30 -q` | 0 | **65 passed in 12.64 s, coverage 57.50%** |
| orchestrator validate | `python3 agents/orchestrator.py --day 24 validate` (from portfolio root) | 0 | **11/11 checks passed** (README, provenance, 4 charts, insights 3+1, 6 test files, pinned deps, .gitignore, no credentials, data 1624 KB, screenshot 720962 bytes, pytest 65 passed) |
| notebook (in place) | `.venv/bin/python -m jupyter nbconvert --to notebook --execute notebooks/analysis.ipynb --output /tmp/day24_nb_out.ipynb --allow-errors` | 0 | 15 cells, **0 error cells** (169,272 bytes output) |
| notebook (copy, no `data/raw/`) | copy of notebook + `src/` + `data/` (raw removed) to `/tmp/day24_nbcopy2`, nbconvert --execute | 0 | 15 cells, **0 error cells** |
| offline pipeline | `.venv/bin/python -m src.data_pipeline --offline` | 0 | reproduces all 5 processed CSVs **byte-identically** (md5-verified, see §2); prints `offline: keeping existing data_source.json (live record)`; `data_source.json` md5 unchanged |

Coverage breakdown (both runs identical): `src/app.py` 0% (161 stmts, exercised by the smoke test, not pytest — expected per AGENTS.md); `clustering.py` 89%, `data_pipeline.py` 53%, `indicators.py` 97%, `make_charts.py` 86%, `nlp.py` 98%; TOTAL 913 stmts, 388 miss, 57.50%.

### Notebook copy note (harness artefact, not a defect)
My first copy attempt placed only the notebook + `data/` (no `src/`) in `/tmp` and produced 2 error cells (10, 14): `ModuleNotFoundError: No module named 'src'` (cell 10 imports `from src.clustering import …`) and the consequent `NameError: name 'silhouette' is not defined` (cell 14). That is a copy-harness artefact — the notebook legitimately imports the project's `src` package, so any runnable copy must include `src/`. Repeating the copy **with `src/` included and `data/raw/` removed** gives 0 error cells, confirming the coder's claim. The notebook never touches `data/raw/` (it reads only `data/processed/` + `data/data_source.json`).

## 2. Data integrity — row counts, totals, offline reproducibility

| Check | Expected (coder) | Verified |
|---|---|---|
| `new_repo_counts.csv` rows | 51 | **51** (52 lines incl. header) |
| `indicators.csv` rows | 17 | **17** |
| `flagship_health.csv` rows | 17 | **17** |
| `clusters.csv` rows | 17 | **17** |
| `nlp_terms.csv` rows | 174 (159 per-item + 15 ALL) | **174** (159 + 15) |
| All 17 items retained | 17 | **17** — no item dropped by any threshold |
| Language 2025 total | 23,540,867 (NOT the brief's printed 23,297,469) | **23,540,867** — sum of the 9 fetched counts |
| Framework 2025 total | 152,211 | **152,211** |
| Offline reproducibility | byte-identical, `data_source.json` untouched | **byte-identical** — md5s before/after `--offline`: clusters `45aa5a2b…`, flagship_health `3dde9107…`, indicators `1bd6d6c6…`, new_repo_counts `751e4d94…`, nlp_terms `1728502a…`, data_source.json `c8b97681…` — all `OK` on `md5sum -c` |
| Vue flagship | last pushed 2024-10-10, 782 days, stale | **confirmed** in `flagship_health.csv` (`pushed_at 2024-10-10T07:24:15Z`, `days_since_push 782`, `recency_band stale`) |
| Zero-release flagships | Python, Java, Go, Django return `[]` from `/releases` | **confirmed** in raw JSONs: `python/java/go/django_meta.json` each contain 0 releases. (Vue also has `releases_365 = 0`, but its raw file holds 100 releases, latest 2023-12-24 — its 0 is staleness, not "no releases". The coder's "four flagships" wording is correct.) |

## 3. Mandatory smoke gate (fresh port 8503)

- Server: `.venv/bin/python -m streamlit run src/app.py --server.port 8503 --server.headless true` (coder's venv).
- **HTTP 200 on `/`** and **HTTP 200 on `/_stcore/health`** (curl, after ~8 s startup).
- Server log (`/tmp/day24_smoke8503.log`): **clean** — no `error`/`traceback`/`exception`.
- Screenshot: re-captured independently with `~/workspace/day24_shot.py 8503 /tmp/day24_shot8503.png` (Day 23 venv Python, Playwright, tall-viewport method; waited for "Sampling limitations" text, `stMain scrollHeight` stable at 7806 px).
  - My capture: **1280×7806 px, 720,962 bytes, md5 `f7da6c878b24da444177a74c18a80758`**.
  - Coder's committed `screenshots/dashboard.png`: 1280×7806 px, 720,962 bytes, md5 `f7da6c878b24da444177a74c18a80758`.
  - **Byte-identical** — the committed screenshot is exactly my independent re-capture, so it was left in place (overwriting would be a no-op). The dashboard renders fully: KPI row (23,540,867; TypeScript +99.9% YoY; momentum 78.4; median flagship stars 78,505), trend chart, momentum table, cluster scatter, flagship-health table, per-item NLP tables, all 9 sampling limitations always visible, footer attribution.
- Server killed (`pkill` of the Streamlit process) and **port 8503 verified free** afterwards (`ss` shows no listener, no Streamlit process, curl returns 000).

## 4. Manual validation — independent recomputation (no `src` imports)

Recomputed from the committed CSVs with plain `csv`/`math` only:

| Metric | Independent recomputation | Committed value | Diff |
|---|---|---|---|
| **TypeScript CAGR 2023→2025** (chosen metric, different from coder's Python YoY) | (4,500,427 / 1,638,119)^0.5 − 1 = **0.657502** | `indicators.csv` `cagr_3y = 0.657502` | **0.000000** |
| TypeScript YoY 2024→2025 | (4,500,427 − 2,251,202) / 2,251,202 = 0.999122 | 0.999122 | 0.0 |
| Python YoY 2024→2025 (coder's metric, re-checked) | (6,865,420 − 4,035,331) / 4,035,331 = 0.701328 | 0.701328 | **0.0 pp** |
| Flask YoY 2024→2025 | (12,057 − 8,334) / 8,334 = 0.446724 | 0.446724 | 0.0 |
| React issues per 1k stars | 1000 × 1,652 / 253,006 = 6.5295 | 6.529489 | 0.00001 (rounding) |
| Silhouette (all 17 rows) | single value 0.238722 | 0.2387 (rounded) | — |
| Issues-per-1k-stars range | min 0.079632 (Flask), max 460.439441 (dotnet/runtime) | published 0.1–460.4 | matches at 1 decimal |

**Planner's catch — cohort shares sum to 100% (±0.1 pp), computed from the fetched counts:**

| Group | 2023 | 2024 | 2025 |
|---|---|---|---|
| Languages | 100.00% | 100.00% | 100.00% |
| Frameworks | 100.00% | 100.00% | 100.00% |

Shares in `indicators.csv` sum to exactly 1.000000 in all six group×year combinations. PASS.

## 5. Chart legibility (all 4 PNGs viewed, not just checked for existence)

| Chart | Verdict | Notes |
|---|---|---|
| `01_trend_new_repos.png` (139,202 bytes) | **PASS** | Two panels (languages/frameworks), log-scale y-axis labelled, all 17 2025 values annotated and matching the CSVs (JS 7,322,546; Python 6,865,420; TS 4,500,427; React 65,705; Vue 4,321 …). Caption states flow-not-stock and the Vue lower-bound flag. No clipped text; legend does not hide any data point. |
| `02_momentum_ranking.png` (71,234 bytes) | **PASS** | Two ranked panels, 0–100 axis, all 17 scores annotated and matching `indicators.csv` (TS 78.4, Python 67.2, JS 66.5 … React 74.4 … Vue 10.8). Caption carries weights (0.40/0.25/0.20/0.15), the relative-ranking note, and "All 17 items have a momentum score." |
| `03_cluster_scatter.png` (71,879 bytes) | **PASS with minor note** | All 17 items labelled, cluster legend + silhouette 0.239 in title, small-n caveat in caption. Minor: the Go / Flask / Rust labels crowd together near the centre (three points within ~0.3 PC units) — labels are still readable, no text is clipped. See §9 observation 1. |
| `04_nlp_top_terms.png` (92,844 bytes) | **PASS** | Top 15 pooled terms with counts annotated, matching `nlp_terms.csv` ALL rows (https 7,034; com 6,422; https com 5,833; rust 2,182 … boot 966). Footnote lists all 17 per-item corpus sizes (verified against the CSV in §6) and the descriptive-only framing. No overlap or clipping. |

No fabricated data in any chart: every annotated value traces to a committed CSV row.

## 6. Published-number verification (README.md + outputs/insights_summary.md vs committed CSVs)

**Result: 0 mismatches.** Checked programmatically (plain `csv`/`math`/`statistics`, no `src`):

- **All 17 cohort shares 2025** (README + insights): PASS — JS 31.1, Python 29.2, TS 19.1, Java 11.2, C# 4.6, Go 1.7, Kotlin 1.5, Rust 1.0, Swift 0.6; React 43.2, Next.js 23.2, Spring Boot 9.0, Flask 7.9, Django 5.5, Laravel 4.4, Angular 3.9, Vue 2.8.
- **All 17 YoY + all 17 CAGR values** in the insights growth table: PASS (e.g. TS +99.9% / +65.8%; Python +70.1% / +46.2%; Flask +44.7% / +24.1%; React +26.1% / −1.8%; Vue +7.4% / −12.6%; Django −6.4% / −10.9%).
- **All 17 momentum scores + both rankings**: PASS (TS 78.4, Python 67.2, JS 66.5 … Swift 18.4; React 74.4, Next.js 71.1, Flask 63.4 … Vue 10.8).
- **Stars/forks:** React 253,006 (most), C# 18,478 (fewest), Vue 212,564, Go 140,022, JS 124,114, React forks 51,900 — PASS. Group medians: stars languages 78,505 / frameworks 96,755; forks languages 14,521 / frameworks 33,154 — PASS.
- **Issues per 1k stars, all 16 published values:** PASS — dotnet/runtime 460.4, Swift 137.2, Python 119.4, Rust 103.1, Go 71.3, TS 47.3, Next.js 28.9, Java 18.1, Kotlin 10.5, JS 10.4, Angular 9.7, React 6.5, Django 5.8, Vue 3.0, Laravel 0.4, Flask 0.1.
- **Recency:** 15 active flagships; 14 pushed on the reference date or the day before (12 at 0 days, 2 at 1 day); Laravel 6 days; Flask quiet at 32 days; Vue stale at 782 — PASS.
- **Release cadence, all 12 published values:** PASS — JS 65, Angular 69 (lower bound, exactly 100 releases returned), Next.js 12 (lower bound), Spring Boot 24, Laravel 21, Rust 16, Swift 11, Kotlin 8, TS 5, React 31, Vue 0, Flask 1. Lower-bound flags confirmed in `flagship_health.csv` (`releases_365_lower_bound = True` for Angular and Next.js only).
- **NLP:** corpus total 1,004 documents / 81,190 tokens — PASS. All 17 per-item corpus sizes (docs/tokens) in the chart-04 footnote and insights — PASS (JS 108/14,598 … Python 1/3). All 15 pooled top terms — PASS. Per-item top-3 spot checks (JS node 1,623; React https 1,022; Vue closes 223; Python language 1) — PASS.
- **Cluster centroids** (insights): PASS — Cluster 2 High-volume incumbents mean log10 N = 6.29, mean growth +53.8%; Cluster 0 Fast risers 4.32 / +18.5%; Cluster 1 Steady niche 5.80 / +10.0%; memberships match `clusters.csv`.
- **Finding 1 concentration:** top-2 languages 60.3% (31.1 + 29.2), top-2 frameworks 66.4% (43.2 + 23.2) — PASS.
- **Headline findings:** TS +99.9% YoY / CAGR +65.8% / momentum 78.4; Flask +44.7%; React momentum 74.4; silhouette 0.2387; ips range 0.1–460.4 — all PASS.

## 7. Disclosure audit (every surface)

| Caveat | README | insights_summary.md | notebook | dashboard (app.py + live screenshot) | data/README.md |
|---|---|---|---|---|---|
| Vue flagship staleness — `vuejs/vue` last pushed 2024-10-10, 782 days, stale | ✓ explicit ("legacy Vue 2 repo", date + 782 days) | ✓ explicit (Vue flag section) | ✓ numbers visible in printed flagship-health table (`pushed_at 2024-10-10`, 782, band stale); "legacy Vue 2" wording not in notebook prose | ✓ numbers visible in flagship-health table (days_since_push 782, band stale) when Frameworks selected; "legacy Vue 2" wording not in dashboard prose | ✓ explicit |
| Python/Java/Go/Django publish no GitHub Releases (cadence 0, thin NLP corpora) | ✓ explicit | ✓ explicit | ✓ numbers visible (releases_365 = 0 in printed table; corpora 1 doc/3 tokens etc.); the sentence "publish no GitHub Releases" not in notebook prose | ✓ numbers visible (releases_365 = 0 in table; corpus sizes beside NLP terms); the sentence not in dashboard prose | ✓ explicit |
| Pooled NLP top terms are URL fragments (https 7,034 / com 6,422) | ✓ explicit | ✓ explicit | ✓ terms visible in printed tables; artefact discussed in §6 prose | ✓ terms visible in Top-15 table (https/com on top); "URL fragments" callout not in dashboard prose | ✓ explicit |
| Silhouette 0.2387, weakly separated | ✓ (0.239) | ✓ (0.2387) | ✓ printed `silhouette score: 0.2387` + "WEAKLY SEPARATED (silhouette < 0.25)" | ✓ "Silhouette score: 0.239" + small-n caveat beside cluster panel | ✓ (0.2387) |
| 9 sampling limitations | ✓ full text (Limitations §, all 9) | ✓ short form (all 9) | ✓ short form, all 9 (cell 13, §7) | ✓ short form, all 9, always visible (Limitations panel in screenshot) | ✓ (referenced; full list in README) |
| Vue topic count is a lower bound | ✓ | ✓ | ✓ (in §7 limitation 4 + chart caption) | ✓ (3 places: limitation text, trend caption, flagship-health note) | ✓ |

**No surface is missing a disclosure.** The only gap is prose-level: the notebook and dashboard show the underlying *numbers* for the Vue-legacy and no-releases facts but do not spell out the two sentences ("legacy Vue 2 repo", "publish no GitHub Releases") in their own text. Recorded as observation 2 in §9, not a defect — the plan mandates the 9 limitations on every surface (present everywhere) and the Vue lower-bound flag (present everywhere).

## 8. Data-commit rule + secrets

- Largest committed file: `screenshots/dashboard.png` 720,962 bytes (< 1 MB). Largest raw file: `spring-boot_meta.json` 215,324 bytes. **No file ≥ 1 MB** (excluding `.venv`/caches).
- `data/` total: **1,623,815 bytes (1.55 MB)** < 5 MB. Day-folder total excl. `.venv`/caches ≈ 3.4 MB, as claimed.
- `.gitignore` does **NOT** exclude `data/` — it excludes only `data/raw/*_synthetic.json` (plus standard caches/venv/secrets). ✓
- Secrets spot-check (`grep -rInE` for `api_key`/`password`/`ghp_`/`github_pat_`/`PRIVATE KEY`/long token assignments, excluding `.venv`/caches): **no secrets found**. The single grep hit is `tests/test_smoke.py:19`, which is the test's own *detection regex* for `github_pat_`, not a credential. `GITHUB_TOKEN` appears only as `os.environ.get("GITHUB_TOKEN")` in `src/data_pipeline.py` (env var, never logged, never written to a file). Orchestrator validate's no-credentials check also passed.

## 9. Defect list

**No defects.** All gates pass; every published number verified; all disclosures present.

Minor observations for the optimizer (cosmetic, no rework required, no file/line defect to send back):

1. **Chart 03 label crowding** (`outputs/charts/03_cluster_scatter.png`): the Go / Flask / Rust point labels sit within ~0.3 PC units of each other near the centre and touch slightly. All three remain readable; no text is clipped. Optional: nudge the three labels apart at optimizer time.
2. **Notebook + dashboard prose** (`notebooks/analysis.ipynb`, `src/app.py`): the "legacy Vue 2 repo" and "Python/Java/Go/Django publish no GitHub Releases" facts are visible as numbers (pushed_at/days_since_push/releases_365/corpus sizes in the printed tables) but the two interpretive sentences appear only in README / insights / `data/README.md`. Optional: add one sentence each to the notebook §7 and the dashboard flagship-health caption.
3. **Dashboard flagship-health table** (`src/app.py`, rendered table): at the 1280 px capture width the table is wider than the viewport, so the `releases_365` column is cut at the right edge in the static screenshot (it is horizontally scrollable in the live app via `st.dataframe`). Cosmetic only; all columns render in the live app.

## 10. Files produced by this stage

- `test_report.md` (this file) — full verified report.
- `checkpoint-stage4-tester.md` — short checkpoint.
- No code, data, or documentation files were edited. The only file written by the tester into the day folder is this report + the checkpoint; the smoke screenshot was captured to `/tmp/day24_shot8503.png` first and found byte-identical to the committed `screenshots/dashboard.png`, which was therefore left untouched.

## 11. Handoff to the optimizer (Stage 5)

First step: pick up from this report — all gates are green, no code changes are needed. Optionally address the three cosmetic observations in §9 (chart-03 label nudge; one Vue-legacy + one no-releases sentence in the notebook and dashboard). Do not re-run a live API fetch; the committed CSVs are the frozen record. Re-run `pytest --cov=src` and `mypy src tests` after any change, and re-verify `screenshots/dashboard.png` is still the 1280×7806 capture (md5 `f7da6c878b24da444177a74c18a80758`).
