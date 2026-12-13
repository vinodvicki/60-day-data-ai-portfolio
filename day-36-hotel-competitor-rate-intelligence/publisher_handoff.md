# Day 36 — publisher handoff (staging half; parent pushes)

Staged 2026-12-13 in `~/workspace/day-36-push/` (browser-upload-list.txt,
push-state.json, upload/README.md + upload/CHANGELOG.md byte-identical to
local root files). Expected head before push:
`1b685043423a775bba0b8a0c58333a57cc5306a2` (Day 35 final). Browser route
only, saved login vinodvicki, one commit per group, binaries first.

## Frozen-tree check (immediately before staging): PASS

- All 22 file references in README.md, outputs/insights_summary.md,
  data/README.md, docs/rate_definitions.md, docs/power_bi_measures.md
  (5 charts, screenshot, CSVs, docs, notebook) exist on disk — none missing.
- Inventory: exactly the plan §5 tree, 60 day-folder files, no strays.
  Caches only (.coverage, .ruff_cache/, .mypy_cache/, .pytest_cache/,
  src/tests __pycache__, .venv/) — all git-ignored, not staged.
- Every file < 1 MB (largest data/raw/bookings_slim_2016.csv.gz,
  324,589 B); data/ total 1,004,329 B < 5 MB.
- data/raw/hotels.csv absent; .gitignore ignores it by exact path and
  does not exclude data/.
- Final figures 32 tests / 80.47% coverage in day README, root README,
  root CHANGELOG, test_report addendum. Stale 80.38% remains only as the
  historical tester-stage record (test_report.md body + addendum note,
  checkpoint-stage3/4, checkpoint-stage5 explanation) and as unrelated
  CSV data values — never as the final figure.
- Root staged copies verified: upload/README.md md5
  e0b3e0aa32197b2c4213ad04eacaf3a1 = local root README.md;
  upload/CHANGELOG.md md5 7904f2e56e068a886ad7e1f3de7bc1e6 = local root
  CHANGELOG.md. Diff vs remote-*.md (Day-35-live) = Day 36 additions only.

## Push groups (13 groups, 62 files incl. 2 root) — full list with sizes/md5
## in ~/workspace/day-36-push/browser-upload-list.txt

1. 01-charts (5) — Day 36: competitor rate charts (5 PNGs)
2. 02-screenshot (1) — Day 36: dashboard screenshot
3. 03-root-readme (1) — Day 36: root README (Day 36 done, 37-60 planned)
4. 04-root-changelog (1) — Day 36: CHANGELOG entry
5. 05-data (2) — Day 36: data provenance
6. 06-data-raw (3) — Day 36: slim raw extracts (gzip)
7. 07-data-processed (13) — Day 36: processed rate outputs
8. 08-day-root (16) — Day 36: brief, plan, README, checkpoints, config
9. 09-docs (2) — Day 36: rate definitions + Power BI measures
10. 10-notebook (1) — Day 36: analysis notebook
11. 11-insights (1) — Day 36: insights summary
12. 12-src (8) — Day 36: source code
13. 13-tests (8) — Day 36: tests

## Parent push steps

1. Confirm live head == expected_head in push-state.json; if not, stop and
   re-diff root README/CHANGELOG before uploading.
2. Upload groups 01→13 in order via github.com (saved login vinodvicki),
   one commit per group with the message above; mark each group in
   push-state.json completed as it lands. Day-folder files upload from
   disk; root files from ~/workspace/day-36-push/upload/.
3. Post-push verification: day README renders on GitHub with all 5 charts
   + screenshot visible; root README shows Day 36 ✅ Done and 37–60
   Planned; CHANGELOG Day 36 entry on top; CI run for the push green
   (plan §8 item 12 closes only then); append day-log as LIVE with final
   head SHA and CI result.
