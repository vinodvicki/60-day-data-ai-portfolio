# Publisher handoff — Day 55 (2027-01-01, STAGING ONLY)

Repo `vinodvicki/60-day-data-ai-portfolio`, branch `main`. NOT pushed
by Stage 6; parent uploads via the browser route, one commit per
numbered group in order, binaries first, repo-relative paths
preserved. Staged at `~/workspace/day-55-push/` (13 group dirs +
`PUSH_PLAN.md`, `browser-upload-list.txt`, `push-state.json`,
`manifest.json`, root-new README+CHANGELOG copies, `upload/`
copies); the staging dir itself is NOT uploaded. Groups 03–04
replace existing root files; all others are new. Expected live
head (verified read-only via the GitHub connector `list_commits`,
2027-01-01): Day 54 tests commit
`fe22b73d2b3f493def0d0ed0fd84978331d10929` ("Day 54: tests (33
passed, coverage 82.77%)"). Day 55 folder confirmed absent live
(`get_file_contents` on
`day-55-data-analyst-job-market-intelligence`: path does not
exist). Live root README/CHANGELOG blob SHAs match the local
pre-edit files byte-for-byte (README
`fff04343ed3f2fd9029d29cf26142b040acd7433`, 121,048 B; CHANGELOG
`87b78de83412a7e1557528c01950ec9c9301f638`, 75,392 B), so live
root shows Day 54 Done / 55–60 Planned and the staged root files
are a clean Day 55 superset. Parent must re-confirm the live head
before uploading, then verify the live Day 55 page renders + CI.
Do not claim live until verified.

**Total: 13 groups, 57 files (55 day files + root README +
CHANGELOG), 1,540,562 bytes.** Every staged file <1 MB and
md5-verified byte-identical to source (see `manifest.json`).
Dotfiles `.gitignore` + `.pre-commit-config.yaml` are in group
08 — include them. **Group 06 (`06-data-raw`) is intentionally
EMPTY (0 files, no commit):** the raw Jobicy snapshot JSON
(670,245 B) is gitignored by exact path
`data/raw/jobicy_snapshot.json` and must NOT be staged/uploaded;
the plan specifies no placeholder, and the pipeline creates
`data/raw/` on fetch. Parent therefore makes 12 upload commits
across the 13 group dirs — skip 06, do not invent a file for it.
Checkpoints 2/3/5, research brief, plan and test report are
staged in group 08; `checkpoint-stage1-researcher.md` and a
stage-4 checkpoint file are absent from the folder
(`research_brief.md` and `test_report.md` carry those stages) —
noted, not fabricated. No checkpoint-stage6 — this handoff is
the Stage 6 record, staged in group 08 and copied at the
staging root.

## Licence / attribution — confirmed, no STOP

Job listings data: Jobicy (https://jobicy.com) via its public
Jobs API (https://jobicy.com/jobs-rss-feed). Listings are a dated
historical snapshot and may be expired — check Jobicy for current
status. Jobicy's fair-use terms (verbatim quotes in
`data/README.md`, read 2027-01-01) expressly permit storing,
caching, processing, redistributing and AI-analysing listings to
extract skills, with Jobicy credited and per-listing links to
the original Jobicy URL; listings must not be presented as own
postings. Attribution is present in the day README, insights,
`data/README.md`, methods, dashboard source and notebook;
dashboard link text is "View on Jobicy (snapshot listing, may
be expired)", never "Apply now". Raw snapshot SHA-256
`4ba1f442c90fb22ad4031ccf74f7cb129d4d4b219fe395fcd6618340e5022639`
(670,245 B, pinned in `data/data_source.json`, gitignored by
exact path by project choice, not a licence restriction; no
description text committed). Code is MIT (`LICENSE`, code only);
listing terms are Jobicy's, not MIT.

## Frozen-tree check (PASS)

Script-checked every relative markdown link in the day folder's
markdown files: 5 relative refs, 0 missing (day README embeds
screenshot + charts 01/02/03; charts 04/05, all 9 processed
CSVs, lexicon/reference inputs and aggregates present on disk).
Exactly 9 processed CSVs + 5 charts + real dashboard screenshot
(163,732 B). Raw snapshot absent from the staged set; no
`.venv/`, caches (`.mypy_cache`/`.pytest_cache`/`.ruff_cache`),
`.coverage` or `__pycache__` staged; secret scan clean.
`.gitignore` ignores the exact raw path only, without excluding
`data/` or the committed extract/aggregates. Both
`requirements.txt` copies identical, pinned `==`.

## Gates (final numbers)

- pytest **28 passed, coverage 81.11%** — the single publish
  figure (day README, root README, root CHANGELOG). Earlier
  stage figures in `test_report.md` (27 passed, 80.49%,
  pre-optimizer) are historical and superseded by
  `checkpoint-stage5-optimizer.md`.
- Orchestrator validate **11/11**; black/ruff/mypy strict clean
  (17 files, mypy from inside the day folder); notebook 16
  cells, 0 error outputs; offline rebuild from the pinned raw
  cache byte-identical 9/9 processed tables; Streamlit smoke
  port 8502, HTTP 200 `/` and `/_stcore/health`, real
  screenshot, port verified free after.
- Headline, stated plainly: funnel 72 at every stage, but
  Analyst family n=11 (Data Analyst 4 + BI Analyst 0 + Other
  Analyst 7) vs Data Scientist 10 — DA n=4 is counts + intervals
  only, never a bare percentage. Universe SQL 50/72, Python
  49/72; family Dashboards & reporting/SQL 9/11, Python 3/11;
  DS Python/SQL 10/10, Machine learning 7/10; exactly 3
  differences clear both-n≥10 + non-overlapping Wilson
  intervals. Eligible in USA 36/72 (multi-label eligibility,
  not location); salary disclosed 38/72, USD-yearly n=26 median
  midpoint $166,185, Q1 $126,250, Q3 $224,488; gap top Data
  quality / Experimentation 4/11 vs the labelled illustrative
  profile. R false positives documented (universe R 4/72 =
  1 true + 3 "with R&D"; family 0/11), pattern not retuned.

## CI expectations (parent, after push)

Fresh CI has no raw cache, so expect pytest **27 passed + 1
skipped** (the `test_offline.py` full byte-compare `skipif`,
explicit reason) rather than the local 28/28 — that skip is
designed, not a failure. CI also runs ruff/black/mypy,
`orchestrator.py --day 55 validate` (expect 11/11), chart
regeneration from committed CSVs, and notebook execution
(processed CSVs only). Coverage gate `--cov-fail-under=30`.
CI never calls Jobicy.
