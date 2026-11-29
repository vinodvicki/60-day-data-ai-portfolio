# Optimizer handoff — Day 22 GitHub Open-Source Trends Analyzer

**From:** Optimizer (stage 5). **To:** Publisher / reviewer (stage 6).
**Date:** 2026-11-29. **Status: RELEASE-READY — all gates green.**

## What was changed (exact files/lines)

Five fixes, all minimal. No refactoring, no metric-definition or weight
changes, no live fetch re-run (data already verified).

**O-1 — REAL error, `outputs/insights_summary.md` (per-repo briefs table,
vercel/next.js row).** The "Most notable signal" said next.js had the
"Highest stars/year growth proxy after react". Recomputed stars/year
ranking from `repo_summary.csv`: react 18,712; tensorflow 18,247;
vscode 17,425; next.js 14,172 — next.js is **4th**, not 2nd.
- Old: `Highest stars/year growth proxy after react`
- New: `4th-highest stars/year growth proxy (14,172) after react, tensorflow and vscode`

**O-2 — REAL error, `outputs/insights_summary.md` (Finding 3).** Said
nodejs "keeps the smallest open queue (626 open of 21,262 total, 97.1%
closure)". Tensorflow has 402 open issues — fewer than nodejs's 626 —
so "smallest" is wrong.
- Old: `nodejs shipped 63 releases and keeps the smallest open queue (626 open of 21,262 total, 97.1% closure)`
- New: `nodejs shipped 63 releases and keeps a small open queue (626 open of 21,262 total, 97.1% closure)`

**O-3 — REAL error, `notebooks/analysis.ipynb` (§4 markdown).** Said
TensorFlow had "the second-highest lifetime issue closure rate
(99.0%)". Recomputed closure rates: tensorflow 0.9904 is the
**highest** (next: nodejs 0.9706, kubernetes 0.9626).
- Old: `the second-highest lifetime issue closure rate (99.0%)`
- New: `the highest lifetime issue closure rate (99.0%)`

**O-4 — REAL error, `data/README.md` ("Raw-file trimming" section).**
Said "data/ totals 413,459 bytes"; actual on-disk total is 420,926
bytes (`du -sb data`, tester-confirmed). The largest-file claim
(sqlite 20,480 bytes) was already correct.
- Old: `data/ totals 413,459 bytes`
- New: `data/ totals 420,926 bytes`

**O-5 — Typo, `notebooks/analysis.ipynb` (§2 markdown).**
- Old: `holds the tables in four tables`
- New: `holds the data in four tables`

**Tester observation 1 — FIXED (code).** `python3
src/data_pipeline.py --offline` raised `ModuleNotFoundError: No module
named 'src'`. The gap was in the code, not the docs: AGENTS.md
documents the script form as a working invocation, and other days
bootstrap `sys.path`. Added a 4-line bootstrap to
`src/data_pipeline.py` immediately before the `from src.analysis
import ...` block (runs only when `__package__` is `None`/`""`, i.e.
script form; the module form is untouched):
```python
if __package__ in (None, ""):
    # Allow running as a script: ``python3 src/data_pipeline.py ...``
    # (the module form ``python -m src.data_pipeline`` needs no fix).
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
```
Verified: script form now exits 0, module form still exits 0, and both
rebuilds are byte-identical to the pre-change snapshot (md5sum 7/7 OK)
with `data_source.json` untouched (`"source": "live"`,
`"synthetic": false`). No README change needed — the module form it
documents (line 137) was already correct.

**Tester observation 2 — NO CHANGE (decision recorded).** The watchdog
`inotify` ENOSPC traceback is an environment file-watch limit, not a
code defect: it appears in the coder's log, the tester's log, and my
own smoke log (10 mentions in
`~/workspace/runs/day22-optimizer-streamlit.log`), and the app served
HTTP 200 and rendered correctly in all three runs. Nothing to fix in
code or docs.

**Tester observation 3 — FIXED (small, safe change).** Added a caption
under the KPI row in `src/app.py` (after the four `col*.metric`
calls), using the already-loaded `median_close_n` value:
`Median days to close is from the newest 100 issues (n=<n> closed
non-PR issues for this repo; thin where n<5 — react and tensorflow
have n=0, so no median).` Because `app.py` changed, the dashboard
screenshot was re-captured on a fresh port (see below) — the new
`screenshots/dashboard.png` shows the caption live (kubernetes view:
"Median days to close 0.0" with "(n=1 closed non-PR issues for this
repo; thin where n<5 …)").

No other files changed. No new dependencies.

## What was verified (numbers checked against the committed CSVs)

Spot-checks recomputed from `data/processed/*.csv` (and the raw top-100
JSONs for the bot claims); everything below matched the published
numbers except the five corrections above.

- **Totals:** total stars 1,438,725 ✓; total releases 12mo 258 ✓;
  mean lifetime issue closure rate 0.9179 ✓ (recomputed from the 10
  per-repo rates).
- **Momentum ranking:** rust 95.3, nodejs 95.1, next.js 94.4, vscode
  92.5, pytorch 88.5, kubernetes 88.0, pandas 87.9, typescript 78.3,
  react 73.0, tensorflow 61.2 ✓ — all four sub-scores per repo match
  `momentum.csv` in both the README and `insights_summary.md`.
- **README headlines:** react 252,931 stars / 73.0 / 9th ✓; tensorflow
  201,827 stars / 61.2 / 1 release (v2.21.0, 268 days ago) ✓; vscode 70
  releases (one every ~5 days: 365/70 = 5.21), 8,214 opened in 90 days
  ✓; nodejs 63 releases ✓; pytorch top-10 share 35.6% ✓; rust 9,087
  contributors ✓.
- **Insights per-repo briefs (all 10 rows, field by field):** stars,
  stars/year (rounded), closure %, median + n, releases 12mo, momentum
  + sub-scores — all match the CSVs. Verified superlatives: vscode
  most releases (70) and most issues (260,079) ✓; pytorch lowest
  lifetime closure rate (76.9%) and lowest top-10 share (35.6%) ✓;
  kubernetes the only top-6 repo not pushed in the last day (push age
  2d) ✓; pandas fewest stars (50,663) and slowest stars/year (3,115)
  ✓; typescript 3 releases, latest stable 101 days old ✓.
- **Bot claims (from raw `*_contributors_top100.json`):**
  tensorflower-gardener 60,620 ✓; k8s-ci-robot 27,325 ✓; bors 49,317
  ✓; pytorchmergebot is pytorch's top contributor ✓.
- **Finding 1:** top three all pushed within the last day, 12+
  releases, responsiveness 100.0 ✓; react 9th / tensorflow 10th ✓.
- **Finding 3 (after fix):** vscode 70 / 8,214 / 260,079 ✓; nodejs 63 /
  626 open of 21,262 / 97.1% ✓; tensorflow 1 release / 99.0% ✓;
  TypeScript 3 releases / 101 days / responsiveness 100.0 ✓.
- **Recommendation:** TypeScript 493 opened in 90 days ✓; React
  responsiveness 42.8 on n=0 ✓.
- **Notebook:** headline numbers 1,438,725 / 95.3 / 258 / 0.9179 ✓;
  momentum table ✓; Q1/Q2 SQL outputs ✓; 9 cells, 0 error cells on
  re-execution.
- **`summary_stats.csv`:** top momentum rust-lang/rust 95.3,
  total_stars 1,438,725, median_days_to_close_across_repos 0.1, total
  releases 258, mean closure 0.9179, repos 10, fetch 2026-11-29 ✓.
- **Requirements pinned:** all 9 `==` versions in `requirements.txt`
  match the venv exactly (pandas 3.1.1, numpy 2.5.4, matplotlib 3.11.2,
  streamlit 1.66.1, requests 2.34.2, pytest 9.2.0, pytest-cov 7.1.0,
  jupyter 1.1.1, nbformat 5.11.1).
- **`.gitignore`:** does NOT exclude `data/`; only
  `data/raw/*_synthetic.json` ignored ✓ (validate check passes).
- **README Visuals:** all 4 charts + dashboard image embedded ✓;
  chart files 62,778 / 78,654 / 63,526 / 72,124 bytes (tester-verified
  sizes, unchanged).
- **Data sizes:** `data/` 420,926 bytes total, largest file
  `github_trends.sqlite` 20,480 bytes; every raw file < 1 MB, day total
  < 5 MB ✓.
- **No secrets** in tree (validate check passes) ✓.

## Decisions on the tester's 3 observations

1. Script-form `ModuleNotFoundError` — **fixed in code** (sys.path
   bootstrap in `data_pipeline.py`); both invocation forms now work,
   outputs byte-identical.
2. Watchdog inotify ENOSPC traceback — **no change**; environment
   watch limit, present in all three runs' logs, app unaffected.
3. KPI "Median days to close 0.0" without caveat — **fixed** (caption
   under the KPI row in `app.py`); screenshot re-captured.

## Gates after the optimizer changes (re-run)

- `pytest --cov=src --cov-fail-under=30`: **25 passed, coverage
  63.97%** (threshold 30). Note: tester measured 64.10%; the 0.13 pp
  dip is the 3 added bootstrap lines in `data_pipeline.py` (691 vs 688
  total statements) — uncovered script-form code, not a regression.
- `black --check src tests`: clean, 10 files unchanged.
- `ruff check src tests`: clean, 0 errors.
- `mypy src tests`: clean, "Success: no issues found in 10 source
  files".
- Notebook `nbconvert --execute`: exit 0, 9 cells, 0 error cells
  (output to `/tmp/day22-optimizer-notebook.ipynb`).
- Offline pipeline, both forms: exit 0, 7/7 processed files
  byte-identical to pre-change snapshot, `data_source.json` untouched.
- Streamlit smoke, fresh port **8504**: `GET /` → HTTP **200**,
  `GET /_stcore/health` → HTTP **200** (`ok`); new screenshot
  **84,203 bytes**, md5 `6dd8554d37c3ddb9047f6f07d7a006e9`, viewed and
  rendering correctly (title, formula disclaimer, repo selector, KPI
  row + new median caption, momentum table with all four sub-scores).
  Server killed afterwards; **port 8504 verified free**. Log:
  `~/workspace/runs/day22-optimizer-streamlit.log`; screenshot script:
  `~/workspace/runs/day22-optimizer-screenshot.py` (adapted from the
  tester's script, port 8504).
- `orchestrator validate` (`python3 ../agents/orchestrator.py --day 22
  validate` from the day folder): **11/11** (re-run after the
  screenshot swap).
- Plan §8 success checklist: all items pass.

## Publisher text (use verbatim — stage from the REMOTE blobs, as Day 21 did)

Note: the local workspace root README table still ends at Day 18 and
the local CHANGELOG has no Day 19–21 sections — Days 19–21 were staged
from the remote blobs in `~/workspace/day-19-push/` etc. Build the Day
22 root updates from the fresh remote blobs, not from the local files.

**Root README — Progress-table row (add after the Day 21 row; change
the planned-range row `| 21–60 |` → `| 22–60 |`):**

`| [22](day-22-github-open-source-trends-analyzer/) | GitHub Open-Source Trends Analyzer — GitHub REST API, fetched 2026-11-29, 10 flagship repos (100 calls, all HTTP 200): momentum rust-lang/rust 95.3, nodejs/node 95.1, vercel/next.js 94.4; react most stars (252,931) but 9th on momentum (73.0), tensorflow last (61.2) with 1 release in 12 months; total stars 1,438,725, 258 releases in 12 months, pytest 25/25 | Technology & Software | ✅ Done (2026-11-29) |`

**Root README — headline-findings paragraph (add after the Day 21
paragraph):**

`Day 22 headline findings (GitHub REST API, fetched 2026-11-29, unauthenticated, 10 flagship repos; 50 core + 50 search calls, all HTTP 200):`

`Maintenance momentum (fixed-weight formula 0.30 push recency + 0.25 release cadence + 0.25 issue responsiveness + 0.20 contributor breadth, always shown with all four sub-scores) concentrates in the runtimes and the Rust toolchain: rust-lang/rust 95.3, nodejs/node 95.1 and vercel/next.js 94.4 top the ranking — all pushed within the last day and all with 12+ stable releases in the last 12 months. Stars and maintenance diverge: react/react has the most stars (252,931) but ranks 9th on momentum (73.0), and tensorflow/tensorflow is second on stars (201,827) but last on momentum (61.2) with 1 stable release in 12 months (v2.21.0, 268 days ago). vscode shipped the most releases (70, one every ~5 days) and opened 8,214 issues in 90 days; nodejs shipped 63 releases and keeps a small open queue (626 open of 21,262 total, 97.1% closure). pytorch is the broadest ecosystem (top-10 share 35.6% of top-100 contributions) and rust has the largest contributor base (9,087), but the top-contributor tables are bot-heavy (tensorflower-gardener 60,620, bors 49,317, k8s-ci-robot 27,325). Median days to close is a thin-sample estimate (n=0–8 closed non-PR issues in the newest 100; react and tensorflow have n=0, so no median). Total stars 1,438,725; 258 stable releases in 12 months; mean lifetime issue closure rate 0.9179. Node's latest "stable" release is the tag v27.0.0-alpha.0.2.0 because GitHub marks it prerelease=false. Tests 25/25 pass, coverage 63.97%. Full detail in`

`[Day 22](day-22-github-open-source-trends-analyzer/) →`

`[`outputs/insights_summary.md`](day-22-github-open-source-trends-analyzer/outputs/insights_summary.md).`

**CHANGELOG — new section (insert before the Day 21 section):**

`## 2026-11-29 — Day 22: GitHub Open-Source Trends Analyzer`

`- GitHub REST API (10 flagship repos, fetched 2026-11-29; 50 core + 50 search calls, all HTTP 200): maintenance-momentum composite (fixed-weight formula 0.30/0.25/0.25/0.20, always with all four sub-scores) tops out at rust-lang/rust 95.3, nodejs/node 95.1, vercel/next.js 94.4; react/react has the most stars (252,931) but ranks 9th (73.0) and tensorflow/tensorflow last (61.2) with 1 stable release in 12 months. Total stars 1,438,725; 258 stable releases in 12 months; mean lifetime issue closure rate 0.9179. Median days to close is a thin-sample estimate (n=0–8 closed non-PR issues in the newest 100). pytest 25/25, coverage 63.97%.`

## Next role's first step (publisher, staging only — NO GitHub writes)

Run the frozen-tree check immediately (every file the READMEs
reference must exist on disk — 4 charts, `screenshots/dashboard.png`
now 84,203 bytes / md5 `6dd8554d37c3ddb9047f6f07d7a006e9`, 7 processed
files, notebook), stage under `~/workspace/day-22-push/` from the
REMOTE root README/CHANGELOG blobs using the verbatim text above, and
write `publisher_handoff.md`. Do NOT attempt any GitHub write in this
run.
