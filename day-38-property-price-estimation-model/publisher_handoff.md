# Day 38 — publisher handoff (staging half; parent pushes)

Staged 2026-12-15 in `~/workspace/day-38-push/` (remote-README.md,
remote-CHANGELOG.md, remote-shas.json, root-README-new.md,
CHANGELOG-new.md, manifest-batch1-data.txt,
manifest-batch2-code-docs.txt, browser-upload-list.txt,
push-state.json, upload/README.md + upload/CHANGELOG.md
byte-identical to root-README-new.md / CHANGELOG-new.md).
**STAGING ONLY — nothing pushed, not live.** Remote root docs fetched
read-only (GitHub connector `get_file_contents`) at expected head
`866c5439757bf2ea033320ad1082bc040150afea` (Day 37 final). Remote blob
SHAs: README.md `ef40e8455cf8a9de9dfdbd8ff15db4d69e25f2fb` (68,478 B),
CHANGELOG.md `2b53e4d4fce2e89ff13b1c7cb117e4f0366f5c2f` (32,308 B).
Root docs built ONLY from those remote copies — local portfolio-root
README/CHANGELOG lag (no Day 37) and were left untouched; staging is
the authority. Browser route only, saved login vinodvicki, one commit
per group, binaries first (Day 37 pattern).

## Frozen-tree check (immediately before staging): PASS

- Light inventory/hash check only (optimizer just ran full gates;
  validate already 11/11 — publisher did not re-run pytest):
  54 day-folder files before this handoff + checkpoint-stage6,
  **56 after** (plan §5 tree exactly), 0 duplicates, no strays.
  `.venv/` kept (git-ignored, not staged); no gate caches present
  (`__pycache__`, `.pytest_cache`, `.mypy_cache`, `.ruff_cache`,
  `.coverage` all absent — nothing to clean).
- Every file referenced by README.md / data/README.md /
  outputs/insights_summary.md / docs/methods_and_caveats.md /
  notebooks/analysis.ipynb exists on disk (5 chart PNGs,
  screenshots/dashboard.png, 10 processed CSVs, slim extract, docs,
  notebook, src modules) — none missing. The only
  referenced-but-absent path is the git-ignored, deleted source
  download `data/raw/ames_housing_source.txt`, by design (exact-path
  ignore; `data/` not excluded generally).
- Committed `data/` = 1,380,224 B total (< 5 MB), largest file
  `data/raw/ames_housing_slim.txt` 915,024 B (< 1 MB); every
  committed file < 1 MB.
- Final verified figures (ONE coverage figure everywhere):
  pytest 32 passed, coverage **91.34%** (pinned verbatim in day
  README, root README headline, CHANGELOG and this handoff; the
  tester's historical 91.31% remains only in stage-3/4/test_report
  bodies, each closed by an optimizer addendum stating 91.34%
  supersedes it — history not rewritten), Streamlit smoke port 8527
  HTTP 200 (`/` + `/_stcore/health`), screenshot
  `screenshots/dashboard.png` 168,256 B md5
  `c4af1b119e94f359561ede2333607a2e` (publisher hash re-verified),
  orchestrator validate **11/11**, charts 01/03/04 regenerated
  (optimizer D1–D3 fixes; 02/05 byte-identical).
- Headlines: Ridge on `log1p(SalePrice)` won 5-fold OOF (n = 2,925)
  with MAE $13,044.34, RMSE $19,455.32, MAPE 7.996891%, median APE
  5.363232%, bias −$613.14, 93.504274% within ±20%, R² 0.938641,
  RMSLE 0.117057; baselines median $55,737.44, $/sq-ft $38,429.73;
  RandomForest $15,663.23, HistGradientBoosting-log $13,686.53,
  raw-target HGB comparator $13,706.86. Error by band is the
  headline: n 237/1,016/798/638/236, winner MAE
  $12,858.18/$9,148.85/$11,184.95/$16,097.84/$28,034.15, bias
  +$8,688 (bottom) → −$11,156 (top). Sector **Housing**,
  Phase 3 — Domain analytics + risk (Days 31–45).
- Caveats carried in root README/CHANGELOG additions: historical
  Ames, Iowa 2006–2010 sample (housing crisis, 2010 partial),
  nominal period dollars, not a valuation/appraisal/listing/
  lending/tax assessment and no prediction is a current price;
  banding by actual price mechanically over-predicts the bottom
  band and under-predicts the top (regression to the mean);
  random-fold OOF flatters generalisation (temporal $14,491.79,
  neighbourhood-GroupKFold $14,735.93); freely-available-with-
  attribution licence basis only, no CC/public-domain claim.
- Root docs built from the live remote copies at the verified
  head: Day 38 row ✅ Done (2026-12-15), planned range 39–60,
  headline paragraph after Day 37's; CHANGELOG
  `## 2026-12-15 — Day 38` above Day 37, all existing entries
  (incl. Unreleased) preserved.
- Manifest partition: manifest-batch1-data.txt 13 data files +
  manifest-batch2-code-docs.txt 37 code/docs files (incl. this
  handoff + checkpoint-stage6) + 6 binary PNGs in
  browser-upload-list.txt = 56 day files, each exactly once.
  Push total with 2 root files = 58 files in 13 groups.

## Push groups (13 groups, 58 files incl. 2 root) — full list with
## sizes/md5 in ~/workspace/day-38-push/browser-upload-list.txt

1. 01-charts (5) — Day 38: property price estimation charts (5 PNGs)
2. 02-screenshot (1) — Day 38: dashboard screenshot
3. 03-root-readme (1) — Day 38: root README (Day 38 done, 39-60 planned)
4. 04-root-changelog (1) — Day 38: CHANGELOG entry
5. 05-data (2) — Day 38: data provenance
6. 06-data-raw (1) — Day 38: slim raw extract
7. 07-data-processed (10) — Day 38: processed model outputs
8. 08-day-root (16) — Day 38: brief, plan, README, checkpoints, config
9. 09-docs (1) — Day 38: methods and caveats
10. 10-notebook (1) — Day 38: analysis notebook
11. 11-insights (1) — Day 38: insights summary
12. 12-src (9) — Day 38: source code
13. 13-tests (9) — Day 38: tests

## Parent push steps

1. Confirm live head == `expected_head` in push-state.json
   (`866c5439757bf2ea033320ad1082bc040150afea`); if it moved, stop
   and re-diff/rebuild root README/CHANGELOG before uploading.
2. Upload groups 01→13 in order via github.com (saved login
   vinodvicki), one commit per group with the message above; mark
   each group in push-state.json `completed` as it lands.
   Day-folder files upload from disk; root files from
   `~/workspace/day-38-push/upload/`.
3. Post-push verification: day README renders on GitHub with all
   5 charts + screenshot visible; root README shows Day 38
   ✅ Done (2026-12-15), sector Housing, 39–60 Planned, headline
   paragraph present; CHANGELOG Day 38 entry above Day 37; CI run
   for the push green (plan §8 item 11 live-render half closes
   only then); append day-log as LIVE with final head SHA and CI
   result. Until then: BUILT, VERIFIED, STAGED FOR PUSH — not live.
