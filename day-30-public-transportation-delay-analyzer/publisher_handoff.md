# Publisher Handoff — Day 30 Public Transportation Delay Analyzer

**Date:** 2026-12-07. **Stage:** 6 of 6 — PUBLISHER / REVIEWER (staging only).
**Status:** STAGED — tree frozen and verified; nothing pushed yet. The parent
does the browser push.

## Remote state (verified live 2026-12-07)

- **Repo:** `vinodvicki/60-day-data-ai-portfolio`, branch `main`.
- **Remote head:** `de0a15ca4b49fb92f698d37da2a6cb8bdcdc23f0` (Day 29 CI-fix record;
  CI run #334 GREEN).
- **Remote blob SHAs:**
  - `README.md` — `eff0eb660b279b63018da656bc910614a53f1398`
  - `CHANGELOG.md` — `7fe41b475f6292633bdef25277946f8c02e88c83`
- **Day-30 folder confirmed ABSENT remotely** at that head
  (`get_file_contents` → "file does not exist").
- The remote README/CHANGELOG are already current through Day 29 (byte-identical
  to the Day 29 staged files). The local root README/CHANGELOG are STALE —
  do not use them. Staged edits were built from the remote blobs above.

## Frozen-tree check — PASS

Every file the READMEs reference exists on disk; every file the
tests/pipeline/dashboard read (including `data/raw/`) is named in a push
manifest. Verified 2026-12-07, immediately before staging:

- README Visuals embeds: `outputs/charts/01–04` + `screenshots/dashboard.png` —
  all exist.
- README references `data/README.md`, `data/data_source.json`,
  `outputs/insights_summary.md` — all exist.
- `data/README.md` references `data/data_source.json`,
  `data/processed/predictions.csv` — exist. Its only absent reference is
  `data/raw/mbta_predictions_synthetic.json`, the **conditional fallback
  filename** — correctly absent (live fetch used, `synthetic: false`),
  git-ignored, never to be pushed.
- `outputs/insights_summary.md` references `data/processed/naive_baseline.csv`
  — exists.
- Pipeline/tests/dashboard read: `data/raw/` (3 snapshots + `stops.json`),
  `data/processed/` (5 CSVs + `delays.sqlite`), `data/data_source.json`,
  `outputs/charts/*.png` — all exist and all are in the manifests.
- Plan §4 tree matches the disk tree exactly (plus git-ignored `.coverage`
  and `__pycache__/` dirs, which are NOT pushed).
- `data/` total 3,673,931 bytes (< 5 MB); largest file 896,952 bytes
  (< 1 MB). No data-size exemption needed; no orchestrator change.

## Plan §8 success checklist — all pass

- Problem + audience in README ✓; provenance in `data/README.md` ✓;
  exactly 4 labelled charts ✓; 3 findings + 1 recommendation in
  `outputs/insights_summary.md` ✓ (actually 4 findings + recommendation);
  README has setup, sample outputs, limitations ✓; no credentials, no huge
  files ✓; one metric manually validated and recorded (test_report.md gate 8,
  Orange 98.5635% diff 0; Red mean 40.0866 diff 0) ✓; pipeline runs
  end-to-end from clean checkout (`--offline` byte-identical rebuild) ✓;
  notebook nbconvert exit 0, 13 cells, 0 errors ✓; reliability scorecard +
  route comparison delivered ✓; SQL scorecard agrees with pandas within
  tolerance ✓; GIS stop map (chart 04) ✓; naive baseline labelled as
  baseline, not forecast ✓; morning point-in-time sample labelled on README,
  dashboard, notebook, insights ✓; coverage ≥ 30 (60.69% pinned verbatim in
  README.md:169, insights_summary.md, test_report.md) ✓; Streamlit smoke on
  fresh ports 8502/8503/8504, HTTP 200, real screenshot ✓; orchestrator
  validate 11/11 ✓; frozen-tree check passed incl. `data/raw/` ✓ (this file).

## Test results (tester-verified, optimizer re-verified)

- **pytest: 29 passed, coverage 60.69%** (threshold 30). Module split:
  `src/app.py` 0% (109 stmts, smoke-gate exercised — expected),
  `src/data_pipeline.py` 63%, `src/make_charts.py` 100%,
  `src/sql_queries.py` 95%.
- **black + ruff + mypy clean** (11 files).
- **Notebook:** nbconvert exit 0, 13 cells, 0 errors.
- **Orchestrator validate: 11/11.**
- **Smoke:** ports 8502/8503/8504, `GET /` → 200, `/_stcore/health` → 200.
- **Final screenshot:** `screenshots/dashboard.png`, 647,975 bytes,
  md5 `a08294c17729d4bf77949c241511cc92` (optimizer re-capture after the
  `width="stretch"` fix; 41/10,080,000 pixels differ from the tester's
  capture — anti-aliasing only).

## Findings (verbatim from the tester/optimizer, spot-checked from the CSVs)

- Live MBTA V3 API, morning snapshot 2026-12-07: 4,383 fetched, 2,593
  deduped, **2,231 with a computable delay** (join rate 86.04%),
  `data/data_source.json` `synthetic: false`, `seed: null`.
- **Orange 93.8 score (98.56% on-time, 892/905)** — the line to trust.
  **Red 1.0 score (2.01% on-time, mean +40.1 min, median +40.3 min)** —
  98.0% of Red trips >5 min late; a fresh live check at 09:55 EST showed
  Red still +45.7 min (sustained failure, not a sampling artefact).
- **Overall on-time 48.27%, mean delay +16.78 min.**
- Worst stops all Red Line (Broadway +42.0 min, n=23); best stops run
  1.5–3.8 min early (Mattapan −3.8, n=8). Delay peaks 08:00 (+42.1 min,
  0.00% on time) and eases to +0.6 min by 11:00 (100% on time, n=30).
- Green lines: 249 rows, 0 with a computable delay (ADDED trips).

## Staged files (~/workspace/day-30-push/)

| File | Contents |
|---|---|
| `remote-README.md` | Remote README blob (sha `eff0eb66…`) |
| `remote-CHANGELOG.md` | Remote CHANGELOG blob (sha `7fe41b47…`) |
| `root-README-new.md` | Day 30 row + headline paragraph; planned range 30–60 → 31–60 (49,757 chars) |
| `root-readme-args.json` | README push args (sha + expected head) |
| `CHANGELOG-new.md` | New `## 2026-12-07 — Day 30` section (15,831 chars) |
| `changelog-args.json` | CHANGELOG push args (sha + expected head) |
| `manifest-batch1-data.txt` | **12** data files (incl. sqlite — reference only) |
| `manifest-batch1-data-no-sqlite.txt` | **11** data files (driver uses this one) |
| `manifest-batch2-code-docs.txt` | **30** code/doc/test files |
| `browser-upload-list.txt` | 6 binaries with sizes + md5s |
| `push-state.json` | Seeded head `de0a15ca…`, `completed: []` |

Driver: `~/workspace/day-30-push-root.py` (NOT run). Re-checks head before
every step, refuses if head moved. Steps: README → CHANGELOG → batch-a →
batch-b → verify.

## Browser-upload list (upload FIRST via the GitHub website)

- `outputs/charts/01_route_scorecard.png` — 64,543 bytes — md5 `d7918edf60b42b734f7ad52fc4e08b39`
- `outputs/charts/02_delay_distribution.png` — 52,843 bytes — md5 `0624645b26feccfbb5b12699c1ac4e40`
- `outputs/charts/03_hourly_profile.png` — 84,388 bytes — md5 `19b48b637f7839cbede1b9b9f1d9992c`
- `outputs/charts/04_stop_map.png` — 117,441 bytes — md5 `6dc007fb90fd9341c6e67b5502b978c7`
- `screenshots/dashboard.png` — 647,975 bytes — md5 `a08294c17729d4bf77949c241511cc92`
- `data/processed/delays.sqlite` — 512,000 bytes — md5 `e23a5d49addd5be245cf02700872082d`

## Exact pending steps for the parent (in order)

1. **Browser upload (GitHub website, signed in as vinodvicki, branch main):**
   upload the 6 binaries above into
   `day-30-public-transportation-delay-analyzer/` at their listed paths.
   Verify each landed (size/md5 match where the UI shows size).
2. **Re-seed the head (Day 22 lesson):** the browser upload moves the head,
   so before running the driver, re-read the live head
   (`list_commits`, per_page 1) and write it into
   `~/workspace/day-30-push/push-state.json` as `expected_head`
   (keep `"completed": []`). Do NOT edit `SEED_HEAD` in the driver.
3. **Run the driver, one step at a time, in order:**
   `python3 ~/workspace/day-30-push-root.py README.md` →
   `CHANGELOG.md` → `batch-a` → `batch-b` → `verify`.
   Each step re-checks the head and records the new head in
   `push-state.json`. A pending approval card makes the CLI wait — do not
   run a second copy in parallel.
4. **Verify live:** the driver's `verify` step fetches
   `day-30-public-transportation-delay-analyzer/README.md` and the root
   `README.md` from main. Then confirm the live GitHub page renders
   (charts + dashboard image) and CI is green on the new head.

## Caveats (carried from optimizer — not blockers)

- **OBS-1:** scorecard / stop tables need a short horizontal scroll at
  1440 px (12-column scorecard). Data present via scroll; left as-is.
- **OBS-3:** chart 03's 11:00 marker sits on the top axis edge; chart 04's
  downtown labels crowd slightly. Readable, no clipping; left as-is.
- **Watchdog inotify traceback** (`OSError: [Errno 28]`) recurs in Streamlit
  server logs — a VM resource limit, not an app error; the app served 200s
  throughout. Do not chase it.
- **Known pipeline gap (future day):** the fallback triggers on a
  stops-fetch failure even when good snapshots exist. Does not affect the
  committed data (live, `synthetic: false`, offline rebuild byte-identical).
  Documented in `data/README.md`, `data/data_source.json` (`fetch.note`),
  and `checkpoint-stage3-coder.md` caveat 2.
- **Red +40 min is what the feed reports** — stated as a limitation in
  insights and the dashboard footer; the feed alone cannot say whether it
  is a real meltdown or an unmeetable schedule.

## Open follow-ups — NOT touched (per instructions)

1. Day 25 coverage mismatch (81.02% vs 81.11%).
2. Validator's last-line-only pytest output.
