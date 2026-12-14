# Day 37 — publisher handoff (staging half; parent pushes)

Staged 2026-12-14 in `~/workspace/day-37-push/` (remote-README.md,
remote-CHANGELOG.md, remote-shas.json, root-README-new.md,
root-readme-args.json, CHANGELOG-new.md, changelog-args.json,
manifest-batch1-data.txt, manifest-batch2-code-docs.txt,
browser-upload-list.txt, push-state.json, upload/README.md +
upload/CHANGELOG.md byte-identical to root-README-new.md /
CHANGELOG-new.md). **STAGING ONLY — nothing pushed, not live.**
Verified remote head before staging (read-only GitHub connector
`list_commits` + `get_file_contents` at that SHA):
`616a552b435a30bada16cd718a850993e7f1dab3` ("Day 36: tests",
2026-12-13) — head had not moved. Remote blob SHAs: README.md
`672ecc5c4cad1d7e721844a6c9450ca965f395e6` (65,773 B),
CHANGELOG.md `b9230a0635534d29a8f7970df648192e9c5e4b12` (30,192 B).
Browser route only, saved login vinodvicki, one commit per group,
binaries first (Day 36 pattern).

## Frozen-tree check (immediately before staging): PASS

- Inventory: 52 day-folder files before this handoff +
  checkpoint-stage6, 54 after (plan §5 tree exactly), 0 duplicates,
  no strays. `.venv/` kept (git-ignored, not staged); gate caches
  (`.pytest_cache/`, `src/tests __pycache__`) recreated by the
  publisher validate re-run were cleaned after it.
- Every file referenced by README.md / data/README.md /
  outputs/insights_summary.md / docs/affordability_definitions.md
  exists on disk (5 chart PNGs, screenshots/dashboard.png,
  data/README.md, data/data_source.json,
  data/raw/zhvi_state_monthly.csv,
  docs/affordability_definitions.md, src/sql_queries.py,
  src/tile_map.py) — none missing.
- Committed `data/` = 1,383,751 B total (< 5 MB), largest file
  `data/raw/fhfa_state_hpi_slim.csv` 509,595 B (< 1 MB); every
  committed file < 1 MB.
- All 13 large downloads absent from disk (2 metro full CSVs, FHFA
  master, 10 ACS `.dat`) and git-ignored by exact path; `.gitignore`
  does not exclude `data/` generally.
- Final verified figures (ONE coverage figure everywhere):
  pytest 30 passed, coverage **82.57%**, Streamlit smoke port 8504
  HTTP 200 (`/` + `/_stcore/health`), screenshot
  `screenshots/dashboard.png` 211,107 B md5
  `ec8d78b7066121f8342e7b59a819bd46`, orchestrator validate
  **11/11** (re-run by publisher 2026-12-14, no exemption).
- Headlines: 2025 median state price-to-income 4.10 (Hawaii 7.89
  highest, West Virginia 2.80 lowest); median-state
  rent-to-income 19.89% in 2025 vs 18.73% in 2021 (Florida 27.70%
  highest); 2021→2025 median-state ZHVI +16.54%, ACS income
  +22.84%, gross rent +34.65% nominal, price-to-income rose in
  29/51 states; FHFA−ZHVI growth gap median +6.47 pp (Vermont
  +18.42 pp, California −2.46 pp); metro price-to-rent 2026-10
  U.S. 15.87, San Francisco 27.29 highest, Chicago 13.96 lowest.
  Sector **Housing**, Phase 3 — Domain analytics + risk
  (Days 31–45).
- Caveats carried in root README/CHANGELOG additions: ZHVI typical
  home value ≠ median sale price; ZORI market rent ≠ ACS gross
  rent (never spliced/ranked together); screening ratios ≠
  mortgage affordability, no buy/rent advice; rent-to-income is
  an all-household-denominator proxy ≠ renter burden, 30%
  threshold does not apply.
- Root docs built from the live remote copies at the verified
  head: Day 37 row ✅ Done (2026-12-14), planned range 38–60,
  headline paragraph after Day 36's; CHANGELOG
  `## 2026-12-14 — Day 37` above Day 36, all existing entries
  preserved. Day 31–36 CHANGELOG sections all present on remote
  (2026-12-08 Day 31 … 2026-12-13 Day 36) — none missing, nothing
  backfilled.
- Manifest partition: manifest-batch1-data.txt 13 data files +
  manifest-batch2-code-docs.txt 35 code/docs files (incl. this
  handoff + checkpoint-stage6) + 6 binary PNGs in
  browser-upload-list.txt = 54 day files, each exactly once.
  Push total with 2 root files = 56 files in 13 groups.

## Push groups (13 groups, 56 files incl. 2 root) — full list with
## sizes/md5 in ~/workspace/day-37-push/browser-upload-list.txt

1. 01-charts (5) — Day 37: housing affordability charts (5 PNGs)
2. 02-screenshot (1) — Day 37: dashboard screenshot
3. 03-root-readme (1) — Day 37: root README (Day 37 done, 38-60 planned)
4. 04-root-changelog (1) — Day 37: CHANGELOG entry
5. 05-data (2) — Day 37: data provenance
6. 06-data-raw (4) — Day 37: slim raw extracts
7. 07-data-processed (7) — Day 37: processed affordability outputs
8. 08-day-root (16) — Day 37: brief, plan, README, checkpoints, config
9. 09-docs (1) — Day 37: affordability definitions
10. 10-notebook (1) — Day 37: analysis notebook
11. 11-insights (1) — Day 37: insights summary
12. 12-src (8) — Day 37: source code
13. 13-tests (8) — Day 37: tests

## Parent push steps

1. Confirm live head == `expected_head` in push-state.json
   (`616a552b435a30bada16cd718a850993e7f1dab3`); if it moved, stop
   and re-diff/rebuild root README/CHANGELOG before uploading.
2. Upload groups 01→13 in order via github.com (saved login
   vinodvicki), one commit per group with the message above; mark
   each group in push-state.json `completed` as it lands.
   Day-folder files upload from disk; root files from
   `~/workspace/day-37-push/upload/`.
3. Post-push verification: day README renders on GitHub with all
   5 charts + screenshot visible; root README shows Day 37
   ✅ Done (2026-12-14), sector Housing, 38–60 Planned, headline
   paragraph present; CHANGELOG Day 37 entry on top of day
   entries; CI run for the push green (plan §8 item 11 live-render
   half closes only then); append day-log as LIVE with final head
   SHA and CI result. Until then: BUILT, VERIFIED, STAGED FOR
   PUSH — not live.
