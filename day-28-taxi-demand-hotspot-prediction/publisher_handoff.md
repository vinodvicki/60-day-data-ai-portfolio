# Publisher / reviewer handoff — Day 28: Taxi Demand Hotspot Prediction

**Role:** Publisher / reviewer (role 6 of 6). **Date:** 2026-12-05.
**Status:** STAGED ONLY — nothing pushed to GitHub, driver NOT run.
Staging lives in `~/workspace/day-28-push/`; the driver is
`~/workspace/day-28-push-root.py`.

## 1. Verified remote state (read-only GitHub checks, 2026-12-05)

- Current remote head: `f934115bd9095dd54ca96ff63c7f6b9f6f43cc18`
  (Day 27 batch-b, 2026-12-04T17:56:49Z) — same head as the day log;
  re-verified live via `list_commits`, not assumed.
- `day-28-taxi-demand-hotspot-prediction/` is absent remotely
  (`get_file_contents` on its README returns "file does not exist").
- Remote root README blob SHA `f42c60c4b58e9b35e38e70baf11b3ec3bc369275`
  and remote CHANGELOG blob SHA
  `64891fd5b2e14ab339a5de67a473ffd5a0be9ae6` — the staged edits were
  built from these remote blobs (the local root README/CHANGELOG are
  stale). Remote README is byte-identical to the Day 27 staged
  version, so no intervening change.

## 2. Frozen-tree check (run immediately before staging)

17 files the READMEs reference, **0 missing**. All exist on disk:

| File | Size (bytes) | md5 |
|---|---|---|
| outputs/charts/01_hotspot_map.png | 202,821 | 854aa5c06e476b4a82983e1e906fcae8 |
| outputs/charts/02_hourly_profile.png | 105,936 | 7255e4d29f365cb36f84e99a5e6b1d18 |
| outputs/charts/03_top_zones.png | 89,393 | 07e25b5e4a78a5cbc05cc87d3fb1615f |
| outputs/charts/04_forecast.png | 173,659 | 3ab5cc3d0179f91388958711df1c2adc |
| screenshots/dashboard.png | 533,561 | d5f14fde3ab0200e0925b95884de0ecc |
| data/processed/zone_hour.csv | 4,739,417 | 59d91227834d0dc6ada74da3f8ef18f4 |
| data/processed/forecasts.csv | 164,431 | 221a75aa98582c22eda4f9f462873463 |
| data/processed/metrics.csv | 3,335 | d5ebae2b3953fc57fd33e47f85c6d74e |
| data/processed/hotspot_summary.csv | 23,085 | d476265c84a7a4ecd317bf5e5ef3bb32 |
| data/processed/zones.csv | 10,993 | c24717a583b8f3f1f21636cf147f2ad8 |
| data/processed/zone_geo.json | 186,807 | f240e219df2515df52e907df06c200ac |
| data/processed/taxi_hotspots.sqlite | 7,536,640 | 8a1fbbd0f0935103f4568480cc912261 |
| data/data_source.json | — | cbc701a719bb3bf349aaceff769a9e99 |
| data/README.md | — | (text, in batch-b) |
| src/static/un/world_110m.json | 285,045 | 0e2123ccdd11302864757cc96a1939fd |
| .streamlit/config.toml | — | (text, in batch-b) |
| notebooks/analysis.ipynb | — | (in batch-b) |

Coverage is EXACTLY ONCE across the push sets: 54 on-disk repo files
(all except `.coverage`) = 6 browser binaries + 8 batch-a data files +
40 batch-b code/docs files. No duplicates, nothing uncovered.

## 3. Pinned figures (reused verbatim, not recomputed)

pytest **50/50 passed, coverage 41.54%** (threshold 30) — the single
pinned figure everywhere (README → test_report.md; coder_handoff,
test_report, both stage checkpoints all state 41.54%). black + ruff +
mypy clean; notebook 17 cells, 0 errors; orchestrator validate
**11/11** from inside the day folder (after the D1 exemption).
Smoke gates: coder port 8502, tester 8503, optimizer 8504 — all
HTTP 200 on `/` and `/_stcore/health`, ports verified free.
Hand validation: zone 237 total 172,832 diff 0; citywide
seasonal-naive MAE 557.3869 diff 0.0000.

Headline findings: 3,870,742 Sep 2026 pickups kept; 100,653 non-zero
zone-hours; 259 zones with pickups; top zone 237 Upper East Side
South 172,832; top-10 share 33.1%; Manhattan 87.4%; busiest zone-hour
zone 79 East Village 2026-09-13T01:00, 794 pickups; hotspots 1,410 of
189,360 (0.74%); forecast test week Sep 24–30: seasonal naive MAE
557.3869, profile 493.6558, flat-mean 2455.2484.

## 4. The D1 exemption — `agents/orchestrator.py` (read the diff)

The optimizer's Day 28-only named-file exemption is staged as its own
driver step (it lives outside the day folder, so it cannot go in the
day-folder manifests — see `manifest-orchestrator.txt`, one file:
`agents/orchestrator.py`). I diffed local vs the remote blob
(SHA `c9824077888ecb9da6e07bfdb18a23c6a9d372ef`): the change ONLY
adds the Day 28 exemption (`day == 28` →
`data/processed/zone_hour.csv` + `data/processed/taxi_hotspots.sqlite`,
exempt from the per-file cap AND the day total) plus the pre-existing
Days 4/6 entries, a restructured exemption comment, and a validate
detail line that still prints the true total
(`data/ = 12691 KB; counted 415 KB (exempt: [...])`). The validator
is NOT weakened globally. **This file MUST be pushed with this day —
CI runs the repo's `orchestrator.py`, so CI validate would fail on
Day 28 without it.**

## 5. Routing decisions (recorded)

- `src/static/un/world_110m.json` (285,045 bytes, valid UTF-8 JSON)
  goes in **batch-b manifest**, NOT the browser list: push-files
  takes UTF-8 only and this file is UTF-8 text; the app needs it at
  runtime. Browser upload is reserved for true binaries (4 PNGs +
  sqlite).
- `data/processed/taxi_hotspots.sqlite` goes via **browser upload**
  (push-files takes UTF-8 only — Day 21/22/25/26/27 precedent); the
  driver therefore uses `manifest-batch1-data-no-sqlite.txt`.
- `.streamlit/config.toml` is in **batch-b**: the day README
  references it explicitly (static serving must be enabled for the
  vendored topojson to load) and the app needs it at runtime. Note:
  it is NOT in the plan §4 file tree — a plan-tree gap, recorded
  here, not silently fixed.
- `data/raw/taxi_zone_lookup.csv` (12,331 bytes) IS committed, per
  `.gitignore` + plan §4 — it is in batch-a. The raw Parquet and
  shapefile ZIP are git-ignored and not on disk; nothing to stage.
- Planned-range note: the remote root README's planned row reads
  `27–60` (Day 27 staging left it un-updated; the task brief assumed
  `28–60`). The staged edit changes it to `29–60`.

## 6. Staged contents (`~/workspace/day-28-push/`)

- `remote-README.md` / `remote-CHANGELOG.md` — remote blobs at head
  f934115 (SHAs above).
- `root-README-new.md` + `root-readme-args.json` — Day 28 table row
  (✅ Done 2026-12-05, Transport & Logistics), planned range → 29–60,
  Day 28 headline-findings paragraph after the Day 27 paragraph.
- `CHANGELOG-new.md` + `changelog-args.json` — new Day 28 section
  (pytest 50/50, coverage 41.54%, validate 11/11, headline findings,
  D1 exemption note).
- `manifest-batch1-data.txt` (9 files incl. sqlite) +
  `manifest-batch1-data-no-sqlite.txt` (8 files — the driver uses
  this one) — all data/ files with the sqlite variant split out.
- `manifest-batch2-code-docs.txt` (40 files) — src/ (incl. the
  vendored topojson), tests/, notebook, outputs docs, READMEs,
  checkpoints, handoffs, pyproject.toml, requirements.txt,
  .gitignore, LICENSE, .pre-commit-config.yaml,
  .streamlit/config.toml.
- `manifest-orchestrator.txt` (1 file) — `agents/orchestrator.py`.
- `browser-upload-list.txt` — 6 binaries with md5s + sizes (4 charts
  + dashboard.png + sqlite).
- `push-state.json` — seeded with head f934115, completed: [].

## 7. Parent's exact next steps (in order)

1. **Browser upload FIRST** (one fresh browser task): the 6 files in
   `browser-upload-list.txt` via the GitHub website, into
   `day-28-taxi-demand-hotspot-prediction/`. This moves the head.
2. **Re-seed** `~/workspace/day-28-push/push-state.json`
   `expected_head` from the live head (`list_commits`, per_page 1)
   — Day 22 lesson: the driver refuses against a stale seeded head.
   Do NOT edit SEED_HEAD in the driver.
3. Run the driver, one step at a time, in order:
   `python3 ~/workspace/day-28-push-root.py README.md`,
   `... CHANGELOG.md`, `... orchestrator.py`, `... batch-a`,
   `... batch-b`, `... verify`. Each step re-checks the head first
   and refuses if it moved; one fresh browser task per batch
   (64-input-grant limit lesson from Day 26).
4. Verify live: the Day 28 GitHub page renders, the dashboard
   preview image shows, and CI goes green on the new head.

## 8. Not touched

Day 27 untouched. Day 25 coverage mismatch (81.02% vs 81.11%) and the
validator's last-line-only pytest output untouched — separate
follow-ups, as instructed. No day-folder code, data, or docs were
edited by this role (the frozen-tree check found no missing
referenced file, so no defect to report). No GitHub writes made, no
driver runs made.
