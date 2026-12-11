# Publisher Handoff — Day 34 Hotel Revenue Performance Dashboard

**Date:** 2026-12-11. **Stage:** 6 of 6 — PUBLISHER / REVIEWER (staging only).
**Status:** STAGED — tree frozen and verified; nothing pushed yet. The parent
does the browser push. No GitHub write was attempted in this stage.

## Remote state (verified live 2026-12-11, read-only)

- **Repo:** `vinodvicki/60-day-data-ai-portfolio`, branch `main`.
- **Remote head:** `f0cbe290a835e82ae08c2ec680d8f8df91063b87` — "Day 33:
  regression test for extreme-months tie-break (CI #439)". Matches the brief
  exactly; verified via the authenticated read-only GitHub connector
  (`list_commits`, `get_file_contents`).
- **Remote blob SHAs:**
  - `README.md` — `cb9ac7bb2429e7cb5e4e4b404cfd6692315d9f0a` (56,504 bytes)
  - `CHANGELOG.md` — `84e273449d4169e0e781a24275917b4775078820` (23,625 bytes)
- **Day-34 folder confirmed ABSENT remotely** at that head (contents call →
  "does not exist").
- Remote README is current through Day 33 (planned range 34–60); remote
  CHANGELOG newest day section is Day 33, with Day 31 + Day 32 sections
  present (restored in the Day 33 push — verified, nothing to backfill).
  Staged edits were built from these remote blobs only; local root copies
  were not used.

## Frozen-tree check — PASS (58 day files + 2 root docs = 60 repo paths)

- Plan §4 tree = **52 files**; later-stage files add 6
  (`checkpoint-stage3/4/5/6`, `test_report.md`, `publisher_handoff.md`) =
  **58 distinct day files**, 0 duplicates. With root `README.md` +
  `CHANGELOG.md`: **60 repo paths** touched, each covered exactly once:
  manifest-batch1 **20** + manifest-batch2 **32** + browser list **6** +
  root docs **2** = 60.
- Every Markdown link in `README.md`, `data/README.md`, `docs/*.md`,
  `outputs/insights_summary.md` resolves (8 links, 0 missing: 5 charts,
  screenshot, both docs). Every backtick path reference exists, except
  `data/raw/hotels.csv` and `data/raw/bookings_synthetic.json`, which are
  documented as git-ignored and intentionally absent (raw deleted before
  validate, plan §3.2; synthetic fallback not used).
- Excluded explicitly, per precedent: `.venv/`, `__pycache__/`,
  `.mypy_cache/`, `.pytest_cache/`, `.ruff_cache/`, `.coverage`, raw
  `hotels.csv` (absent). No 0-byte `.gitkeep` exists in the tree, so none
  is pushed; no `*.sqlite`/`*.db` deliverable (SQL is in-memory stdlib
  sqlite3). Only duplicate content is `src/requirements.txt` mirroring
  `requirements.txt` (plan §4 scaffold artefact, kept as on Days 31–33).
- `data/` = **1,667,920 bytes** across 20 files (largest
  `data/raw/bookings_slim_2016.csv.gz`, 655,550 bytes) — inside the
  1,000,000 B/file and 5,000,000 B total caps. No orchestrator exemption
  needed or requested.
- Coverage figure: **79.67%** is the one final figure (day README, root
  README headline, CHANGELOG, optimizer checkpoint). Historical **78.36%**
  remains only in the coder/tester records, each carrying an optimizer
  addendum stating 79.67% supersedes it — root docs publish 79.67% only,
  so no confusion at the root; a reader landing mid-checkpoint could see
  78.36% before its addendum, which is the honest run record.
- Plan §8 success checklist: **24/24** (tester/optimizer verified the
  functional items; frozen-tree is the last, passed above).

## Pinned figures (verified against the committed CSVs by the publisher)

- pytest **42 passed**, coverage **79.67%** (threshold 30); black/ruff/mypy
  clean; orchestrator validate **11/11**; notebook nbconvert exit 0,
  0 error cells; Streamlit smoke fresh port 8504, HTTP 200 + health 200.
- `kpi_summary.csv`: Resort **119,887** occupied room-nights, ADR **97.60**
  (118,873 eligible), revenue proxy 11,601,914.03, cancellation **27.8%**;
  City **135,153**, ADR **107.92** (133,386), 14,394,410.18, **41.7%**;
  combined **255,040**, ADR **103.05**, 37.0%. Occupancy-index references
  **183 / 224**. Cancelled **154,217** room-nights /
  **16,727,237.12** at booked rate.
- `cancellation_summary.csv` lead-time buckets: Resort **6.5%** (0–7 days,
  n=8,938) → **41.6%** (181+, n=7,744); City **12.2%** (n=10,808) →
  **64.1%** (n=16,948).
- `forecast_benchmark.csv` summary rows (52 weeks): seasonal-naive MAPE
  Resort **11.6%** vs naive t−1 9.4%; City **18.2%** vs 9.9% — worse than
  t−1 at both hotels.
- Scenario (labelled, assumed rooms): Resort, night-dates
  2015-08-01–2017-08-31 (762 days, 114,411 room-nights, revenue proxy
  10,901,720 from `daily_night_kpis.csv`), assumed **190 rooms** →
  **79.0%** scenario occupancy, **75.30** scenario RevPAR. Occupancy and
  RevPAR are not observed anywhere; money is currency units as recorded.
- Screenshot `screenshots/dashboard.png`: 1,696,062 bytes, md5
  `deb79475d4239461480764244679ed5a`.

## Browser-upload list (upload FIRST via the GitHub website)

- `day-34-hotel-revenue-performance-dashboard/outputs/charts/01_executive_kpi_trend.png` — 260,143 bytes — md5 `2b46072db5a81a52bf88032b651930e3`
- `day-34-hotel-revenue-performance-dashboard/outputs/charts/02_cancellation_leakage.png` — 366,777 bytes — md5 `ff0c139dcd9d87e7afd15964bc344e4a`
- `day-34-hotel-revenue-performance-dashboard/outputs/charts/03_channel_segment_mix.png` — 254,676 bytes — md5 `150da3cdab3ebad0982a6d3b4b35b284`
- `day-34-hotel-revenue-performance-dashboard/outputs/charts/04_weekday_profile.png` — 210,286 bytes — md5 `866960f72f2be1baeb0d15673e6d18e9`
- `day-34-hotel-revenue-performance-dashboard/outputs/charts/05_forecast_benchmark.png` — 237,280 bytes — md5 `35761ce491fb6c0709a7b68a51395e32`
- `day-34-hotel-revenue-performance-dashboard/screenshots/dashboard.png` — 1,696,062 bytes — md5 `deb79475d4239461480764244679ed5a`
- No sqlite for Day 34 (confirmed). The 3 slim `.csv.gz` parts are binary
  data files in manifest-batch1 / group 5 below, not in this PNG list
  (Day 33 precedent: browser list = charts + screenshot); upload them via
  the website folder flow like the other groups so no text-mode transfer
  can corrupt them.

## Staged files (~/workspace/day-34-push/)

| File | Contents |
|---|---|
| `remote-README.md` | Remote README blob (sha `cb9ac7bb…`, 56,504 bytes) |
| `remote-CHANGELOG.md` | Remote CHANGELOG blob (sha `84e27344…`, 23,625 bytes) |
| `remote-shas.json` | Remote blob SHAs as fetched |
| `root-README-new.md` | Day 34 row (✅ Done 2026-12-11, sector Hospitality) + headline paragraph; planned 34–60 → 35–60 (59,223 bytes) |
| `root-readme-args.json` | README push args (sha + expected head + commit message) |
| `CHANGELOG-new.md` | New `## 2026-12-11 — Day 34` section above Day 33, all existing sections preserved incl. Day 31/32/33 (25,764 bytes) |
| `changelog-args.json` | CHANGELOG push args (sha + expected head + commit message) |
| `manifest-batch1-data.txt` | **20** data files (data/README.md, data_source.json, 3 slim gzip parts, 15 processed CSVs) |
| `manifest-batch2-code-docs.txt` | **32** code/doc/test files (incl. this handoff + checkpoint-stage6) |
| `browser-upload-list.txt` | 6 PNGs with sizes + full md5s (5 charts + dashboard.png; no sqlite) |
| `push-state.json` | Seeded head `f0cbe290…`, `completed: []` |
| `upload/README.md` | Byte-identical copy of `root-README-new.md` |
| `upload/CHANGELOG.md` | Byte-identical copy of `CHANGELOG-new.md` |

Root-doc diffs verified: README diff is exactly the Day 34 row, planned
range 35–60, and the Day 34 headline paragraph; CHANGELOG diff is exactly
the Day 34 section. Sector label "Hospitality" matches the remote README
Roadmap phases table (Phase 3, days 31–45: Climate · Hospitality · …); the
day README expands it to "Hospitality & Revenue Management".

## Per-folder upload groupings (mechanical browser upload, in order)

Binaries first (groups 1–2), then root docs, then the rest folder by
folder. 12 groups, **60 files total** (58 day files + 2 root docs), every
file exactly once. Local sources: day files under
`~/workspace/goals/60-day-data-ai-portfolio/day-34-hotel-revenue-performance-dashboard/` at the same relative
path; root docs from `~/workspace/day-34-push/upload/` (final names,
because GitHub's upload flow cannot rename a staged file). Intermediate
CI runs on the partial tree are expected to fail validate until the last
group lands (Day 13/14/15 pattern).

### 1. outputs/charts — BINARIES FIRST (5 files)

Suggested commit message: `Day 34: Hotel Revenue Performance Dashboard — charts (5 PNGs)`

- `day-34-hotel-revenue-performance-dashboard/outputs/charts/01_executive_kpi_trend.png`
- `day-34-hotel-revenue-performance-dashboard/outputs/charts/02_cancellation_leakage.png`
- `day-34-hotel-revenue-performance-dashboard/outputs/charts/03_channel_segment_mix.png`
- `day-34-hotel-revenue-performance-dashboard/outputs/charts/04_weekday_profile.png`
- `day-34-hotel-revenue-performance-dashboard/outputs/charts/05_forecast_benchmark.png`

### 2. screenshots — BINARY (1 file)

Suggested commit message: `Day 34: Hotel Revenue Performance Dashboard — dashboard screenshot`

- `day-34-hotel-revenue-performance-dashboard/screenshots/dashboard.png`

### 3. repo root (2 files — upload the staged copies under their final names)

Suggested commit message: `README: see root-readme-args.json message; CHANGELOG: see changelog-args.json message (two separate commits, README first)`

- `README.md`
- `CHANGELOG.md`

### 4. data (2 files)

Suggested commit message: `Day 34: Hotel Revenue Performance Dashboard — data provenance (README + data_source.json)`

- `day-34-hotel-revenue-performance-dashboard/data/README.md`
- `day-34-hotel-revenue-performance-dashboard/data/data_source.json`

### 5. data/raw (3 files — slim gzip parts, binary data)

Suggested commit message: `Day 34: Hotel Revenue Performance Dashboard — slim booking extract (3 gzip parts)`

- `day-34-hotel-revenue-performance-dashboard/data/raw/bookings_slim_2015.csv.gz`
- `day-34-hotel-revenue-performance-dashboard/data/raw/bookings_slim_2016.csv.gz`
- `day-34-hotel-revenue-performance-dashboard/data/raw/bookings_slim_2017.csv.gz`

### 6. data/processed (15 files)

Suggested commit message: `Day 34: Hotel Revenue Performance Dashboard — processed KPI CSVs (15 files)`

- `day-34-hotel-revenue-performance-dashboard/data/processed/arrival_cohort_weekly.csv`
- `day-34-hotel-revenue-performance-dashboard/data/processed/cancellation_summary.csv`
- `day-34-hotel-revenue-performance-dashboard/data/processed/channel_segment_mix.csv`
- `day-34-hotel-revenue-performance-dashboard/data/processed/cleaning_audit.csv`
- `day-34-hotel-revenue-performance-dashboard/data/processed/daily_night_kpis.csv`
- `day-34-hotel-revenue-performance-dashboard/data/processed/dim_channel.csv`
- `day-34-hotel-revenue-performance-dashboard/data/processed/dim_hotel.csv`
- `day-34-hotel-revenue-performance-dashboard/data/processed/dim_segment.csv`
- `day-34-hotel-revenue-performance-dashboard/data/processed/forecast_benchmark.csv`
- `day-34-hotel-revenue-performance-dashboard/data/processed/kpi_summary.csv`
- `day-34-hotel-revenue-performance-dashboard/data/processed/lead_time_los_summary.csv`
- `day-34-hotel-revenue-performance-dashboard/data/processed/monthly_night_kpis.csv`
- `day-34-hotel-revenue-performance-dashboard/data/processed/powerbi_fact_daily.csv`
- `day-34-hotel-revenue-performance-dashboard/data/processed/weekday_profile.csv`
- `day-34-hotel-revenue-performance-dashboard/data/processed/weekly_night_kpis.csv`

### 7. day root (16 files, incl. dotfiles)

Suggested commit message: `Day 34: Hotel Revenue Performance Dashboard — README, plan, checkpoints, test report`

- `day-34-hotel-revenue-performance-dashboard/.gitignore`
- `day-34-hotel-revenue-performance-dashboard/.pre-commit-config.yaml`
- `day-34-hotel-revenue-performance-dashboard/LICENSE`
- `day-34-hotel-revenue-performance-dashboard/README.md`
- `day-34-hotel-revenue-performance-dashboard/checkpoint-stage1-researcher.md`
- `day-34-hotel-revenue-performance-dashboard/checkpoint-stage2-planner.md`
- `day-34-hotel-revenue-performance-dashboard/checkpoint-stage3-coder.md`
- `day-34-hotel-revenue-performance-dashboard/checkpoint-stage4-tester.md`
- `day-34-hotel-revenue-performance-dashboard/checkpoint-stage5-optimizer.md`
- `day-34-hotel-revenue-performance-dashboard/checkpoint-stage6-publisher.md`
- `day-34-hotel-revenue-performance-dashboard/plan.md`
- `day-34-hotel-revenue-performance-dashboard/publisher_handoff.md`
- `day-34-hotel-revenue-performance-dashboard/pyproject.toml`
- `day-34-hotel-revenue-performance-dashboard/requirements.txt`
- `day-34-hotel-revenue-performance-dashboard/research_brief.md`
- `day-34-hotel-revenue-performance-dashboard/test_report.md`

### 8. docs (2 files)

Suggested commit message: `Day 34: Hotel Revenue Performance Dashboard — KPI definitions + Power BI measures`

- `day-34-hotel-revenue-performance-dashboard/docs/kpi_definitions.md`
- `day-34-hotel-revenue-performance-dashboard/docs/power_bi_measures.md`

### 9. notebooks (1 file)

Suggested commit message: `Day 34: Hotel Revenue Performance Dashboard — analysis notebook`

- `day-34-hotel-revenue-performance-dashboard/notebooks/analysis.ipynb`

### 10. outputs (1 file; charts already uploaded in group 1)

Suggested commit message: `Day 34: Hotel Revenue Performance Dashboard — insights summary`

- `day-34-hotel-revenue-performance-dashboard/outputs/insights_summary.md`

### 11. src (6 files)

Suggested commit message: `Day 34: Hotel Revenue Performance Dashboard — source (pipeline, SQL, charts, dashboard)`

- `day-34-hotel-revenue-performance-dashboard/src/__init__.py`
- `day-34-hotel-revenue-performance-dashboard/src/app.py`
- `day-34-hotel-revenue-performance-dashboard/src/data_pipeline.py`
- `day-34-hotel-revenue-performance-dashboard/src/make_charts.py`
- `day-34-hotel-revenue-performance-dashboard/src/requirements.txt`
- `day-34-hotel-revenue-performance-dashboard/src/sql_queries.py`

### 12. tests (6 files)

Suggested commit message: `Day 34: Hotel Revenue Performance Dashboard — tests (42 passed, coverage 79.67%)`

- `day-34-hotel-revenue-performance-dashboard/tests/conftest.py`
- `day-34-hotel-revenue-performance-dashboard/tests/test_make_charts.py`
- `day-34-hotel-revenue-performance-dashboard/tests/test_offline.py`
- `day-34-hotel-revenue-performance-dashboard/tests/test_pipeline.py`
- `day-34-hotel-revenue-performance-dashboard/tests/test_smoke.py`
- `day-34-hotel-revenue-performance-dashboard/tests/test_sql.py`

## Exact pending steps for the parent

1. Re-check the live head is still `f0cbe290a835e82ae08c2ec680d8f8df91063b87`
   before starting; if it moved, re-stage root docs from the new blobs.
2. Upload groups 1–12 above in order via the GitHub website (signed in as
   vinodvicki, branch main), one commit per group (root docs: two commits,
   README then CHANGELOG, messages in the args JSONs).
3. Verify live: day folder lists 58 files (root 16, data 2 + raw 3 +
   processed 15, docs 2, notebooks 1, outputs 1 + charts 5, screenshots 1,
   src 6, tests 6); day README renders with all 5 charts + dashboard image;
   root README Day 34 row + headline render, planned 35–60; CHANGELOG
   Day 34 section on top of Day 33; CI green on the final head.

## Caveats (not blockers)

- Historical 78.36% coverage / 1,661,441-byte data total remain in the
  coder/tester records with optimizer addenda superseding them
  (79.67% / 1,667,920 bytes are final and the only figures in root docs).
- Plan §3.3 says 28 slim columns; its list has 27 and 27 are implemented
  (noted by coder/tester/optimizer).
- `outputs/insights_summary.md` methods note says SQL Q1–Q6 while the day
  README says Q1–Q8; plan §8 requires Q1–Q6 as the production path. Flagged
  for a possible one-line doc fix after push — not edited in staging
  (frozen tree).
- No orchestrator exemption, no `agents/orchestrator.py` change in this
  push.
