# Day 24 — Publisher handoff (Stage 6 of 6, STAGING ONLY)

**Day:** 24 — Software Adoption Trend Dashboard
**Repo:** `vinodvicki/60-day-data-ai-portfolio`, branch `main`
**Day folder:** `~/workspace/goals/60-day-data-ai-portfolio/day-24-software-adoption-trend-dashboard/`
**Date:** 2026-12-01 · **Tester verdict carried forward:** PASS, NO DEFECTS
**Optimizer verdict carried forward:** RELEASE-READY
**Publisher verdict: STAGED — READY FOR THE PARENT TO RESUME.** No GitHub
writes were made in this run. All staging artefacts are under
`~/workspace/day-24-push/`; the driver is `~/workspace/day-24-push-root.py`
(NOT run).

## 1. Frozen-tree check: PASS

Run immediately before staging; every file the READMEs reference exists on
disk. Byte sizes + md5s below (all verified 2026-12-01).

### Charts + screenshot (README Visuals section)

| File | Bytes | md5 |
|---|---|---|
| `outputs/charts/01_trend_new_repos.png` | 139,202 | `c5361b8779826e70303705ffa4ac3a30` |
| `outputs/charts/02_momentum_ranking.png` | 71,234 | `914c05387ab16da186da8709f5759bc5` |
| `outputs/charts/03_cluster_scatter.png` | 71,862 | `df253127cf3d185dc79d42c028f2b750` |
| `outputs/charts/04_nlp_top_terms.png` | 92,844 | `5ab350030eb7bcfc8fb0fe09dd052002` |
| `screenshots/dashboard.png` | 735,687 | `be492dd1b38808018e3af020157577a3` |

Chart 03 is the optimizer's regenerated version (new md5
`df253127…`, was `682cc7fe…`); `screenshots/dashboard.png` is the
optimizer's re-capture: **1280×7828 px** (was 1280×7806), 735,687 bytes,
md5 `be492dd1…` (was `f7da6c87…`). Both match the optimizer handoff exactly.

### Processed data + provenance

| File | Bytes | md5 |
|---|---|---|
| `data/data_source.json` | 3,266 | `c8b976811b2c5a3308211e0123b57328` |
| `data/processed/new_repo_counts.csv` | 4,852 | `751e4d9433a0f854df1528187bb94f6e` |
| `data/processed/indicators.csv` | 1,874 | `1bd6d6c65420e67bef67be7909e77d27` |
| `data/processed/flagship_health.csv` | 1,956 | `3dde910750d3e5c7d594b3ff4cffe547` |
| `data/processed/clusters.csv` | 2,010 | `45aa5a2b51c2f573cd2110d15f707cee` |
| `data/processed/nlp_terms.csv` | 7,730 | `1728502a4b65fa19d6460a1f0ffd1c50` |

All 5 processed CSV md5s are identical to the tester's §2 values — no data
changed after the tester verified it.

### Raw data (18 files, all present)

| File | Bytes | md5 |
|---|---|---|
| `data/raw/angular_meta.json` | 158,735 | `5f62a1d98a8bc358e5e7eb763c6bb1a5` |
| `data/raw/csharp_meta.json` | 140,162 | `d524ca2d5a2bc85ec1231f06a3a8fc4f` |
| `data/raw/django_meta.json` | 567 | `925e5096feeda94310323cf4432eca10` |
| `data/raw/flask_meta.json` | 22,945 | `80909efa45e0d691ecc06fed35b3cf18` |
| `data/raw/go_meta.json` | 477 | `85eef8ee5d1c542d23bf19d7251e6c1e` |
| `data/raw/java_meta.json` | 482 | `c84ecd76770f74e0d09be68847c71d60` |
| `data/raw/javascript_meta.json` | 210,354 | `d90f4b9ad94e174d569e43229b940cd3` |
| `data/raw/kotlin_meta.json` | 195,723 | `373bc62cf03c237c067691a3a35727f2` |
| `data/raw/laravel_meta.json` | 41,082 | `1884a7172393d7c4f2a3096799a6d335` |
| `data/raw/nextjs_meta.json` | 117,352 | `2cfeb4a645d6270a56a1d012aba74ed9` |
| `data/raw/python_meta.json` | 424 | `9e6f7f2b7410ce9202ecabe84c784cca` |
| `data/raw/react_meta.json` | 121,160 | `6de504abadbcd08759febf5e7dffee96` |
| `data/raw/rust_meta.json` | 170,652 | `ab5574b929936afddf4ccb8331bcb297` |
| `data/raw/search_counts.json` | 8,720 | `6e6e28ec5f50c8426de02dec6f2d45bf` |
| `data/raw/spring-boot_meta.json` | 215,324 | `6734e0daf100208cba0a74c575b4f5fc` |
| `data/raw/swift_meta.json` | 21,475 | `32983ba5810f365bccb7baa945eaf502` |
| `data/raw/typescript_meta.json` | 99,230 | `75647a0235a294ac22d3ed1ed2455051` |
| `data/raw/vue_meta.json` | 67,975 | `094b7050c0d01cfde7ad018c8e1a7e4f` |

Note: `python_meta.json` (424 bytes) and `django_meta.json` (567 bytes)
are small because those flagships publish no releases. No raw file is
synthetic; no `*_synthetic.json` exists. Largest raw file 215,324 bytes
(< 1 MB); `data/` total ≈ 1.63 MB (< 5 MB).

### Other README-referenced files (all present)

`README.md`, `data/README.md`, `outputs/insights_summary.md`,
`requirements.txt`, `LICENSE`, `notebooks/analysis.ipynb` — all exist.
The day README embeds all 4 charts + the dashboard preview
(`](outputs/charts/…)` / `](screenshots/dashboard.png)` verified in the
file). `.gitignore` does NOT exclude `data/` (only
`data/raw/*_synthetic.json` + caches/venv/secrets) — confirmed by the
optimizer.

## 2. Remote head verified live (read-only)

- **Live head at staging (2026-12-01):**
  `b550b856a320a6b351798a1cc9966c240c01f639` — the Day 23 head, **unchanged
  from the expected value**. Head commit: "Day 23: AI-Powered Bug Report
  Classifier — code, docs, tests (TF-IDF + logistic regression classifier,
  charts, dashboard)", 2026-11-30T16:54:00Z.
- **Day-24 folder absent remotely:** `get_file_contents` on
  `day-24-software-adoption-trend-dashboard` at that head returns
  "The path does not point to a file or directory" — confirmed, no
  overwrite risk.
- GitHub connector status: `connected`, authenticated (checked before any
  read). All GitHub calls in this run were read-only (`list_commits`,
  `get_file_contents`).

## 3. Root README / CHANGELOG built from the REMOTE blobs

- **Remote blob SHAs (verified live at head b550b856):**
  - `README.md` — `6db8858306e1e083479d7737d4c4a4933457df7e`
  - `CHANGELOG.md` — `6709d2039baa26516329d591442c7418ba5d5340`
- **Local root copies are STALE — not used as the base (Day 15/20
  lesson).** Local `README.md` (28,548 bytes, md5
  `c4a3770ddb7575da5c73ae5e9926e63a`) and local `CHANGELOG.md` (6,066 bytes,
  md5 `0caad29515f3a8f6679567701267a0b6`) stop at Day 18; the remote blobs
  contain Days 19–23 (table rows + headline paragraphs + changelog
  sections). The staged edits were built from the remote blobs
  (`remote-README.md` 37,325 bytes, `remote-CHANGELOG.md` 9,231 bytes,
  saved under `~/workspace/day-24-push/`).
- **Root README edit:** Day 24 row added after the Day 23 row (✅ Done
  (2026-12-01), pytest 65/65, coverage 57.50%); planned range
  `23–60` → `24–60`; Day 24 headline-findings paragraph added before
  `## Roadmap phases`.
- **CHANGELOG edit:** `## 2026-12-01 — Day 24: Software Adoption Trend
  Dashboard` section added before the Day 23 section, with the headline
  findings and the coverage figure (pytest 65/65, coverage 57.50%,
  validate 11/11). The CHANGELOG "Coverage" table is the frozen
  2026-11-18 Days 01–12 measurement — Day 23 added no row there either,
  so no row was added for Day 24; the coverage figure is carried inside
  the Day 24 section bullet, following the Day 23 pattern exactly.
- **Commit messages (staged in the args JSONs):**
  - README: "Day 24: Software Adoption Trend Dashboard — TypeScript +99.9%
    YoY (CAGR +65.8%), momentum 78.4; Flask +44.7%; React momentum 74.4;
    silhouette 0.2387; pytest 65/65"
  - CHANGELOG: "Day 24: Software Adoption Trend Dashboard — changelog entry
    (pytest 65/65, coverage 57.50%)"
  - Batch A (data): "Day 24: Software Adoption Trend Dashboard — data
    (GitHub REST API, 17 items, fetched 2026-12-01; 34 core + 51 search
    calls; 18 raw JSONs; processed trend tables)"
  - Batch B (code/docs): "Day 24: Software Adoption Trend Dashboard — code,
    docs, tests (momentum composite, k-means clustering, NLP word
    frequencies, charts, dashboard)"

## 4. Test results (tester's verified figures, used verbatim)

- **pytest: 65 passed** (day folder and repo root), **coverage 57.50%**
  (threshold 30). `src/app.py` 0% (161 stmts, exercised by the smoke test,
  not pytest — expected); `indicators.py` 97%, `nlp.py` 98%,
  `clustering.py` 89%, `make_charts.py` 86%, `data_pipeline.py` 53%.
- **black** clean (14 files), **ruff** clean, **mypy** clean
  (`Success: no issues found in 14 source files`).
- **Orchestrator validate: 11/11** (run twice by the optimizer — before and
  after the screenshot swap).
- **Notebook:** 15 cells, **0 error cells** (in place and from a copy
  without `data/raw/`).
- **Offline pipeline:** reproduces all 5 processed CSVs byte-identically;
  `data_source.json` untouched.
- **Streamlit smoke:** tester port 8503, optimizer re-capture port 8504 —
  **HTTP 200 on `/` and on `/_stcore/health`** on both; clean server logs;
  servers killed and ports verified free.
- **Manual validation (tester, independent recomputation, plain csv/math):**
  TypeScript CAGR 0.657502 (diff 0.000000); TypeScript YoY 0.999122;
  Python YoY 0.701328 (diff 0.0 pp); Flask YoY 0.446724; React issues per
  1k stars 6.5295; silhouette 0.238722; cohort shares sum to exactly
  1.000000 in all six group×year combinations.

## 5. Findings (exact numbers, from the committed CSVs)

- **2025 new-repo flow:** languages 23,540,867; frameworks 152,211.
  Top-2 languages (JavaScript 31.1% + Python 29.2%) hold 60.3% of language
  flow; top-2 frameworks (React 43.2% + Next.js 23.2%) hold 66.4%.
- **Growth:** TypeScript +99.9% YoY / CAGR +65.8%; Python +70.1% / +46.2%;
  Flask +44.7% / +24.1%; React +26.1% / −1.8%; Django −6.4% / −10.9%;
  Angular −5.3% / −13.6%; Swift +3.4% / −4.2%; Vue +7.4% / −12.6%.
- **Momentum (within group, weights 0.40/0.25/0.20/0.15):** languages —
  TypeScript 78.4, Python 67.2, JavaScript 66.5 … Swift 18.4; frameworks —
  React 74.4, Next.js 71.1, Flask 63.4 … Vue 10.8. Computed for all 17 items.
- **Clustering:** k-means k=3, `random_state=42`, **silhouette 0.2387 —
  weakly separated** (< 0.25). High-volume incumbents (JS, Python, TS,
  React); Fast risers (Go, Rust, Next.js, Spring Boot, Flask, Django,
  Laravel, Angular, Vue); Steady niche (Java, C#, Kotlin, Swift).
- **Flagship health:** React most stars (253,006), fewest C# (18,478);
  issues per 1k stars 0.1 (Flask) – 460.4 (dotnet/runtime); 15 active
  flagships; Flask quiet (32 days); Vue stale (782 days, legacy Vue 2 repo,
  topic count a lower bound). Python, Java, Go, Django publish no GitHub
  Releases (cadence 0; NLP corpora description + topics only).
- **NLP:** corpus 1,004 documents / 81,190 tokens; pooled top terms
  `https` 7,034, `com` 6,422, `https com` 5,833 (URL-fragment artefact,
  disclosed). Per-item top terms + corpus sizes in `nlp_terms.csv`.
- **3 findings + 1 recommendation** in `outputs/insights_summary.md`:
  flow is concentrating; growth and momentum disagree on who is "winning";
  the clusters are weak and the release notes agree; recommendation — check
  a second non-GitHub source before choosing a stack, read `vuejs/core`
  for Vue 3, treat momentum as a shortlist not a verdict.

## 6. Staged-file inventory (~/workspace/day-24-push/)

Staged by `stage_day24.py` (run 2026-12-01, exit 0; frozen-tree check
PASS inside the script). Sizes below are the staged files' byte sizes.

| Staged file | Bytes | Contents |
|---|---|---|
| `remote-README.md` | 37,325 | Remote root README blob at head b550b856 (SHA `6db88583…`) |
| `remote-CHANGELOG.md` | 9,231 | Remote CHANGELOG blob at head b550b856 (SHA `6709d203…`) |
| `root-README-new.md` | 39,743 | Remote README + Day 24 row, `24–60`, headline paragraph |
| `CHANGELOG-new.md` | 9,897 | Remote CHANGELOG + Day 24 section |
| `root-readme-args.json` | 662 | README push args (path, blob SHA, message, content file) |
| `changelog-args.json` | 723 | CHANGELOG push args (path, blob SHA, message, content file) |
| `manifest-batch1-data.txt` | 1,634 | 24 NUL-delimited data paths, ends in NUL (1,614,527 bytes of data files) |
| `manifest-batch2-code-docs.txt` | 2,197 | 36 NUL-delimited code/docs paths, ends in NUL (473,951 bytes of files) |
| `browser-upload-list.txt` | 942 | The 5 PNGs with sizes + md5s (see §9 step 1) |
| `push-state.json` | 85 | `{"expected_head": "b550b856…", "completed": []}` — TO BE RE-SEEDED after the browser PNG upload |
| `stage_day24.py` | 13,562 | The script that built all of the above (audit trail) |

Batch 1 = 24 files (18 raw JSONs + `data/data_source.json` + 5 processed
CSVs). Batch 2 = 36 files (README, brief, plan, 6 checkpoints, 4 handoffs,
`data/README.md`, notebook, 7 `src/` files + `src/requirements.txt`, 7 test
files, insights, `pyproject.toml`, `requirements.txt`, `.gitignore`,
`.pre-commit-config.yaml`, `LICENSE`). No PNGs, no `__pycache__`, no
`.venv`/`.mypy_cache`/`.ruff_cache`/`.pytest_cache` in either manifest.
Driver: `~/workspace/day-24-push-root.py` (8,333 bytes, compiles clean;
reads path/sha/message/content from the staged args JSONs and cross-checks
the SHAs; re-checks the live head before every step and refuses if it
moved).

## 7. Final gate — plan.md §8 (11 items, re-checked against the staged tree)

| # | Criterion | Result |
|---|---|---|
| 1 | Problem statement + audience written (README) | PASS — README has Problem + Audience sections |
| 2 | Data provenance documented (data/README.md: 17-item list, fetch budget, quota state, per-item kept counts, flagship-verification outcomes) | PASS — all present in `data/README.md` |
| 3 | 2+ labelled charts produced (4 produced) | PASS — 4 PNGs, all embedded in the day README |
| 4 | 3 findings + 1 actionable recommendation (`outputs/insights_summary.md`) | PASS — Findings 1–3 + Recommendation present |
| 5 | README with setup instructions, sample outputs, limitations | PASS — How to run, Visuals, Limitations (§7, all 9) |
| 6 | No credentials in the repo; no huge files committed (raw JSONs < 1 MB each, day total < 5 MB) | PASS — tester secret scan clean; largest raw 215,324 bytes; `data/` ≈ 1.63 MB |
| 7 | One metric manually validated and recorded (tester hand-check, `test_report.md`) | PASS — TypeScript CAGR 0.657502, diff 0.0; Python YoY re-checked, diff 0.0 pp |
| 8 | Pipeline runs end-to-end (`--live` re-downloads; `--offline` replays byte-identically) | PASS — `--offline` reproduces all 5 CSVs byte-identically, `data_source.json` untouched |
| 9 | Notebook runs top-to-bottom without errors (reads processed CSVs only; also from a copy without `data/raw/`) | PASS — 15 cells, 0 error cells, both runs |
| 10 | Momentum formula exactly as specified (0.40/0.25/0.20/0.15, growth clipped [−0.50, +2.00], min–max within group, ranking within-group only); clustering k=3, `random_state=42`, silhouette reported; NLP descriptive-only | PASS — formula verified by tester against `indicators.csv`; silhouette 0.2387 reported; NLP labelled descriptive-only on every surface |
| 11 | Sampling limitations disclosed on every surface (README, insights summary, notebook, dashboard) | PASS — all 9 limitations on all 4 surfaces (tester disclosure audit §7; optimizer added the two prose sentences to notebook + dashboard) |

**Final gate: 11/11 PASS.**

## 8. Known gaps / defects

None blocking. Carried from the optimizer (cosmetic, deliberately left
as-is): the flagship-health table is wider than the 1280 px screenshot
capture — it is horizontally scrollable in the live app via
`st.dataframe`, and every column renders there. Data facts (not defects):
Vue's flagship is the legacy Vue 2 repo (782 days stale); Python/Java/Go/
Django publish no GitHub Releases; pooled NLP top terms are URL
fragments; clusters are weakly separated (silhouette 0.2387). All are
disclosed in the README, insights summary, notebook, and dashboard.

## 9. EXACT resume steps for the parent

Do these in order. **Do NOT run the driver before step 2.**

1. **Upload the 5 PNGs via the GitHub website first** (Day 13 lesson —
   the connector cannot push binary files through `push-files`).
   Repo `vinodvicki/60-day-data-ai-portfolio`, branch `main`, signed in as
   `vinodvicki`. Paths, sizes and md5s are in
   `~/workspace/day-24-push/browser-upload-list.txt`:
   - `day-24-software-adoption-trend-dashboard/outputs/charts/01_trend_new_repos.png` — 139,202 bytes — md5 `c5361b8779826e70303705ffa4ac3a30`
   - `day-24-software-adoption-trend-dashboard/outputs/charts/02_momentum_ranking.png` — 71,234 bytes — md5 `914c05387ab16da186da8709f5759bc5`
   - `day-24-software-adoption-trend-dashboard/outputs/charts/03_cluster_scatter.png` — 71,862 bytes — md5 `df253127cf3d185dc79d42c028f2b750`
   - `day-24-software-adoption-trend-dashboard/outputs/charts/04_nlp_top_terms.png` — 92,844 bytes — md5 `5ab350030eb7bcfc8fb0fe09dd052002`
   - `day-24-software-adoption-trend-dashboard/screenshots/dashboard.png` — 735,687 bytes — md5 `be492dd1b38808018e3af020157577a3`
   Upload each to the matching path above (the website creates one commit
   per file, as on Days 21–23).
2. **Re-seed the driver head AFTER the upload (Day 22 lesson).** The
   browser upload creates its own commits, so the live head WILL have moved
   from the seeded `b550b856…`. Re-read the live head with
   `/opt/hatch/bin/github call-read-tool --name list_commits
   --arguments-json '{"owner":"vinodvicki","repo":"60-day-data-ai-portfolio","branch":"main","per_page":1}'`
   and write it into `~/workspace/day-24-push/push-state.json` as
   `{"expected_head": "<post-upload head>", "completed": []}`.
   Do NOT edit `SEED_HEAD` in the driver to paper over a moved head.
3. **Run the driver steps in order** (one at a time; a pending approval
   card makes the CLI wait — do not run a second copy in parallel):
   - `python3 /home/hatch/workspace/day-24-push-root.py README.md`
   - `python3 /home/hatch/workspace/day-24-push-root.py CHANGELOG.md`
   - `python3 /home/hatch/workspace/day-24-push-root.py batch-a`
   - `python3 /home/hatch/workspace/day-24-push-root.py batch-b`
   The driver re-checks the live head before every step and REFUSES if the
   head moved; after each successful step it records the new head in
   `push-state.json`. It reads its content from the staged args JSONs and
   manifests — never a literal placeholder.
4. **Verify live:** open
   `https://github.com/vinodvicki/60-day-data-ai-portfolio/tree/main/day-24-software-adoption-trend-dashboard`
   and confirm the README renders with the 4 charts + dashboard preview
   and the "Verified 2026-12-01: 65 tests passed, coverage 57.50%" line;
   confirm the root README shows the Day 24 row and the planned range
   `24–60`; check the CI run for the push (`.github/workflows/ci.yml`)
   and report its result.

## 10. Handoff to the next stage (none — publisher is last)

This is the final stage. The only remaining work is the parent's resume
steps in §9. If any step fails, the driver refuses or stops before writing;
re-read the live head and rebuild the staged files from the fresh remote
blobs rather than forcing a push.
