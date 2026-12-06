# Test report — Day 29 Road Accident Risk Dashboard

**Stage:** 4 of 6 — Tester. **Date:** 2026-12-06. **Tester venv:** the coder's
`.venv` (Python 3.12.3, present — no deps installed from scratch).
**Gate result: NOT FULLY PASS — one specific defect (D1, plan §5.1
incident-summaries severity) blocks full sign-off; every other gate verified
green.** No source code was edited. No live fetch was run. No push to GitHub.

## 1. Lint / type / compile (from inside the day folder)

| Command | Result |
|---|---|
| `.venv/bin/python -m compileall -q src tests` | exit 0 |
| `.venv/bin/python -m black --check src tests` | exit 0 — "14 files would be left unchanged" |
| `.venv/bin/python -m ruff check src tests` | exit 0 — "All checks passed!" |
| `.venv/bin/python -m mypy src tests` | exit 0 — "Success: no issues found in 14 source files" |

## 2. Tests — pytest (coder's venv, `--cov=src --cov-fail-under=30`)

- **From the day folder:** `.venv/bin/python -m pytest --cov=src
  --cov-fail-under=30 -q` → **49 passed in 42.12 s, exit 0**,
  **coverage 56.19%** (TOTAL 881 stmts, 386 missed; `src/app.py` 0% as
  expected — exercised by the smoke test, not pytest; `src/hotspot.py`
  and `src/sql_queries.py` 100%, `src/geo.py` 96%, `src/make_charts.py`
  99%, `src/data_pipeline.py` 47%).
- **From the repo root** (`~/workspace/goals/60-day-data-ai-portfolio`):
  `day-29-road-accident-risk-dashboard/.venv/bin/python -m pytest
  day-29-road-accident-risk-dashboard/tests
  --cov=day-29-road-accident-risk-dashboard/src --cov-fail-under=30 -q`
  → **49 passed in 42.20 s, exit 0, coverage 56.19%** — identical figure.
- Coder's claimed 49 passed / 56.19% **confirmed exactly**. The single
  coverage figure 56.19% matches README.md, CHANGELOG.md (Day 29 draft
  entry) and `coder_handoff.md`.

## 3. Pipeline — offline rebuild

- Command: `.venv/bin/python -m src.data_pipeline --offline` → exit 0,
  "Charts written to outputs/charts/ / Offline rebuild complete: DB,
  charts, and insights regenerated."
- Reproduction check: md5s of all 9 processed CSVs + `borough_geo.json` +
  `crashes.sqlite` + `data/data_source.json` were snapshotted before the
  run; **all 12 files byte-identical after** (`md5sum -c` → OK on every
  file, including the SQLite DB).
- `data_source.json` **unchanged** by the offline run (diff empty);
  `fetch.mode` still `"live"`, `synthetic: false`, `total_crashes`
  84,509. No live fetch was run; the raw full fetch was not needed.
- Raw files in the day folder: only `data/raw/crashes_sample.json`
  (347,290 bytes) — the three git-ignored raw files are **not** in the
  day folder. They exist at `~/workspace/day29_raw_backup/` with md5s
  matching its README (`crashes.json` 244a11bb328c6019c1fd08768c0d5890,
  `borough_boundaries.json` aba23b8f9f02767422f2d1639c87b3bc,
  `crashes_synthetic.json` 1557ea34d687d2a20b762293a144fc3f) and are not
  needed for the offline run or for `validate`.

## 4. Mandatory smoke gate (fresh port 8503)

- Server: `.venv/bin/python -m streamlit run src/app.py --server.port
  8503 --server.headless true` (port 8503; coder used 8502, never 8501).
- **HTTP 200 on `/`** and **HTTP 200 on `/_stcore/health`** (body `ok`).
- Screenshot: `.venv/bin/python ~/workspace/day29_shot.py 8503
  screenshots/dashboard.png` (Day 10 tall-viewport method) → exit 0,
  stMain scrollHeight stable at 4,144 px. New screenshot:
  **611,364 bytes, md5 09287dce806cd376e4f9f224ac948d9c — byte-identical
  to the coder's screenshot** (same size, same md5), so the coder's file
  was overwritten with a real capture of identical content.
- The screenshot shows the full dashboard rendering: header + KPI row
  (84,509 / 50,388 / 223 / 97.0% geocoded / 46 / 905 / 16:00 Fri),
  hotspot map, temporal and context panels, borough table, incident
  summaries table, top streets, severity split, methodology panel,
  footer attribution. No blank/error panel.
- Server killed; port 8503 verified free (`curl` → connection refused,
  no listener on 8503).
- Server-log note (environment, not a code defect): one watchdog
  traceback appears in the log — `OSError: [Errno 28] inotify watch
  limit reached` when Streamlit tries to schedule its hot-reload file
  watcher. The app served HTTP 200 and rendered fully regardless;
  hot-reload watching is unavailable in this VM, which does not affect
  the delivered dashboard.

## 5. Hand-validation (one metric, computed independently)

Total crash count, summed by hand from `data/processed/monthly_counts.csv`
(13 rows):

6,874 + 6,774 + 6,494 + 6,763 + 6,671 + 7,466 + 7,451 + 6,942 + 6,881 +
6,990 + 7,829 + 6,977 + 397 = **84,509**

`data_source.json` `total_crashes` = **84,509. Difference 0 — PASS.**
Cross-checks from the same CSVs (computed, not copied): dow total
84,509; hourly total 84,509; borough total 84,509; monthly injured
50,388; monthly killed 223 — all consistent.

## 6. Published numbers verified against the committed CSVs

All headline figures in README.md, `outputs/insights_summary.md` and the
root CHANGELOG.md Day 29 entry check out:

| Figure (published) | Source CSV | Verified |
|---|---|---|
| 84,509 crashes | monthly/dow/hourly/borough sums | 84,509 each |
| 50,388 injured, 223 killed | monthly + borough + severity_summary | exact |
| 905 populated cells, 46 hotspots | hotspot_cells.csv (905 rows, 46 `is_hotspot`=1) | exact |
| Top cell (40.755, −73.985), 514 crashes, z = 4.963, W 42 ST | hotspot_cells.csv row 1 | exact |
| Top-10 cells + z-scores in insights (4.96, 4.52, 4.41, 3.66, 3.59, 3.56, 3.22, 3.21, 3.21, 3.17) | hotspot_cells.csv rows 1–10, rounded to 2 dp | exact |
| Peak hour 16:00, 5,243 | hourly_counts.csv grouped by hour | 16 → 5,243 |
| Peak day Friday, 13,036 | dow_counts.csv | Friday 13,036 |
| Top factor Driver Inattention/Distraction 9,558 (11.31%) | factors.csv; 9,558/84,509 = 11.31% | exact |
| Top vehicle Station Wagon/SUV 25,052 (29.64%) | vehicles.csv | exact |
| Top street BELT PARKWAY (Brooklyn) 976 / 877 injured / 4 killed | top_streets.csv row 1 | exact |
| Brooklyn 26,953 (31.89%) | borough_counts.csv | exact |
| Unknown factor 62.65% (52,945) | data_source.json; 52,945/84,509 = 62.65% | exact (see note O3) |
| Pedestrians 9,251 injured / 102 killed; cyclists 4,719 / 8; motorists 32,572 / 74 | severity_summary.csv | exact |
| 2,570 missing coordinates (3.04%) = 595 NULL + 1,975 `"0"` | data_source.json cleaning_counts | exact — independently confirmed from the archived raw fetch (see §9) |
| Worst full month 2026-10 (7,829); quietest full month 2026-02 (6,494) | monthly_counts.csv | exact |

## 7. Chart legibility (all 5 charts + dashboard screenshot opened and viewed)

- **01_hotspot_map.png** — drawn to scale on lon/lat axes with borough
  outlines, colour bar "Crashes per cell" 0–500, title with window /
  905 cells / 46 hotspots / top cell 514. Legible; the Manhattan
  cluster labels (W 42 ST, E 34 ST, W 34 ST, 5 AVE, CANAL ST,
  TILLARY ST, FLATBUSH AVE) are crowded but readable at full size, no
  truncation. Minor polish note only (see O1).
- **02_hourly_profile.png** — weekday/weekend lines + Mon–Sun bars,
  peak 16:00 (5,243) and peak Friday annotated, n = 84,509 on both
  panels. Legible; the peak annotation sits on the line but remains
  readable.
- **03_monthly_trend.png** — monthly bars + injured/killed lines, worst
  month 2026-10 (7,829) annotated; the Dec 2026 2-day stub (397) is
  visible as a near-zero bar. Legible, no truncation.
- **04_contributing_factors.png** — top-10 factors and top-10 vehicles,
  "Unknown factor share: 62.6% — not ranked as a cause" annotated
  beside the factor panel. Legible, no truncation.
- **05_top_streets.png** — top-10 streets with borough and
  "N crashes · N injured · N killed" beside each bar. Fully legible.
- **Dashboard screenshot** — renders completely (see §4). The embedded
  chart thumbnails in the temporal/context panels are small at
  full-page scale, but the standalone chart files are the legible
  versions and the README embeds those, not the thumbnails.
- **README Visuals section** embeds all 5 charts
  (`outputs/charts/01–05`) plus the dashboard preview
  (`screenshots/dashboard.png`) — 5 chart embeds + 1 preview confirmed
  by grep; all referenced files exist.

## 8. Notebook (spot-check beyond the task list)

`jupyter nbconvert --to notebook --execute notebooks/analysis.ipynb`
from a copy **without `data/raw/`** → exit 0, **19 cells, 0 error
cells**. Coder's claim confirmed.

## 9. Independent cross-check from the archived raw fetch (read-only)

The backup at `~/workspace/day29_raw_backup/crashes.json` (58,845,671
bytes, md5 verified against its README) was summed directly — this is
an independent check of the pipeline's aggregates, not a copy of the
coder's figures:

- 84,509 rows; injured 50,388; killed 223; pedestrian 9,251/102;
  cyclist 4,719/8; motorist 32,572/74 — **all match the committed
  aggregates exactly**.
- Missing coordinates 2,570 (595 NULL + 1,975 `"0"`); blank borough
  2,671 — **match exactly**.
- Note: pedestrian + cyclist + motorist injured sum to 46,542, not
  50,388 (killed 184, not 223). This is a property of the source data
  itself (4,846 injured / 39 killed are not classified into those
  three road-user groups in the NYPD fields), confirmed in the raw
  file — **not** a pipeline error. No defect.

## 10. Coder deviations — judged

| Deviation | Verdict |
|---|---|
| Fetch by 183 two-day chunks instead of plan `$limit`+`$offset`+`$order=collision_id` paging | **Acceptable.** The plan's paging is evidenced unworkable in `data/README.md` (ordered page times out / 503s; unordered `$offset` paging lost 91 rows: 84,509 rows but 84,418 unique `collision_id`s). The chunked fetch verifies completeness by unique-`collision_id` count = window count query (84,509 = 84,509, 0 repair rounds), and the aggregates independently reproduce from the archived raw file (§9). |
| `monthly_counts.csv` has 13 rows, not the plan §4 "12 rows" | **Acceptable.** The 12-month window 2025-12-03 → 2026-12-02 touches 13 calendar months; Dec 2026 is a 2-day stub (397 crashes). Dropping it would break the monthly sum = 84,509. Documented in `data/README.md`, README and insights; the insights summary compares full months only for the quietest month. |
| Staten Island bbox correction (lon −74.26, lat 40.49 instead of plan nominal −74.05 / 40.55) | **Acceptable.** The plan's nominal box understates the city; 4,424 genuine crashes fall outside it (3,080 Staten Island). Corrected constants in `src/geo.py` lines 18–24 with comment; test `test_cell_centres_inside_nyc_bbox` documents the correction. |
| 1,975 `"0"` placeholder coordinates treated as missing (2,570 / 3.04% total missing) | **Acceptable.** Verified independently from the raw backup (§9): exactly 1,975 `"0"` + 595 NULL. Treated as missing per rule C2 (excluded from map only, kept in all other metrics). The researcher's probe saw only the 595 NULLs; the combined figure is the verified one. |
| Git-ignored raw files moved to `~/workspace/day29_raw_backup/` | **Acceptable.** Confirmed not in the day folder; `--offline` and `validate` do not need them; `--use-cache` restore path is documented. No orchestrator exemption was added, per plan §3.4. |
| Incident-summaries table lacks per-cell injured/killed | **DEFECT D1 — see §11.** |

## 11. Defects

### D1 — SPECIFIC DEFECT: incident-summaries table has no per-cell persons injured/killed (plan §5.1 requirement unmet)

- **File/line:** `src/app.py` lines 266–270 — the incident-summaries
  table is built as
  `hotspots.head(10)[["cell_lat", "cell_lon", "crashes", "zscore",
  "is_hotspot", "top_street"]]`. Caption lines 271–275 likewise lists
  only centre / count / z-score / flag / street.
- **What is missing:** persons injured and persons killed **in each
  cell** — the plan §5.1 requires the table to show "centre lat/lon,
  crash count, z-score, most common street, **persons injured/killed
  in the cell**" (plan.md line 642). The same gap is in
  `outputs/insights_summary.md` (top-10 list gives centre, crashes,
  z-score, street only).
- **Root cause:** the frozen `hotspot_cells.csv` schema (plan §4) has
  only `cell_lat, cell_lon, crashes, zscore, is_hotspot, top_street` —
  no severity columns — and the DB must mirror the CSV exactly, so the
  app cannot show what the file does not carry. This is a genuine
  plan §5.1 vs §4 tension, exactly as the coder flagged; the coder
  followed §4 and disclosed it in the README limitations, but the
  plan is the source of truth and §5.1 is explicit.
- **Roadmap-deliverable judgement:** the roadmap deliverable ("crash
  hotspot map with incident summaries") is met in a minimal sense — a
  hotspot map and a top-10 summaries table exist — but the plan's
  concrete definition of those summaries includes per-cell severity,
  and the current table does not deliver it. A safety analyst using
  the table cannot tell which hotspot cells carry the most severe
  outcomes, which is the point of an incident summary.
- **Fix path (for the optimizer to send back to the coder/planner —
  NOT fixed here):** a planner call is needed: either (a) extend the
  frozen `hotspot_cells.csv` schema with `persons_injured` and
  `persons_killed` per cell (recomputable from the archived raw fetch
  via `--use-cache` after restoring `crashes.json`, or via `--live`),
  and update `src/data_pipeline.py` (aggregate builder ~lines
  535–544), `src/sql_queries.py` SQL query 4, `src/app.py` lines
  266–270, the insights top-10 list, and the tests; or (b) the planner
  explicitly waives the §5.1 per-cell severity requirement and the
  waiver is recorded in the plan. Do not silently drop the requirement.
- **Severity:** blocking for full sign-off on plan §8 ("Interactive
  hotspot map + incident summaries delivered"), but the only blocking
  defect found; all data, tests, gates and other deliverables pass.

### D2 — Minor defect: stale committed `data/` total in `data/README.md`

- **File/line:** `data/README.md` line 51: "Committed `data/` total:
  **864,400 bytes** (processed 507,412 + sample 347,290 +
  `data_source.json` 2,035 + this README)".
- **Actual (measured by the tester):** **864,845 bytes** — processed
  507,412 + sample 347,290 + `data_source.json` 2,035 + README **8,108**
  (not 7,663 as the published arithmetic implies). The same stale
  864,400 figure appears in `coder_handoff.md` line 54.
- **Impact:** none on any gate — still well under the 5 MB limit
  (orchestrator validate reports data/ = 865 KB and passes). Fix by
  updating the figure to 864,845 in `data/README.md` (optimizer can do
  this; no code change needed).

## 12. Observations (not defects)

- **O1 — Chart 01 label crowding (cosmetic):** the top-10 street
  labels cluster tightly around Midtown Manhattan in
  `01_hotspot_map.png`; all remain readable at full size. Polish only.
- **O2 — Streamlit inotify warning:** see §4; environment limit, not
  a code defect.
- **O3 — "Unknown factor" wording nuance:** the 52,945 unknown-factor
  rows are 52,621 `Does Not Apply` + **324 blank** `factor_1` rows
  (pipeline line 388 treats `""` as unknown) — verified from the raw
  backup, where **zero** rows carry the literal value `Unspecified`
  as factor 1. The published 52,945 / 62.65% figure is correct under
  the pipeline's definition; the docs' label "Unspecified / Does Not
  Apply" does not mention the 324 blanks. Wording only; no number
  changes.
- **O4 — Borough table horizontal scroll:** in the dashboard
  screenshot the borough comparison table extends past the viewport
  (later columns need horizontal scrolling in the Streamlit
  dataframe). Normal Streamlit behaviour, not a defect.
- Day 25 coverage mismatch (81.02% vs 81.11%) remains open and was
  not touched, per plan §9.

## 13. Plan §8 success checklist — tester verdict

- Problem + audience in README: PASS. Provenance in `data/README.md`:
  PASS. 5 labelled charts: PASS. 3 findings + 1 recommendation:
  PASS. README setup/limitations: PASS. No credentials, no huge files
  (data/ 864,845 bytes < 5 MB, largest file `borough_geo.json`
  377,737 bytes < 1 MB): PASS. One metric hand-validated: PASS (§5).
  Pipeline end-to-end (`--offline` reproduces; `--live` not re-run per
  instructions): PASS. Notebook runs top-to-bottom, also without
  `data/raw/`: PASS (§8). SQL queries match CSVs within tolerance
  (covered by passing pytest `test_sql.py`): PASS. Hotspot rules C1–C6
  enforced (pytest + §9 cross-check): PASS. **Interactive hotspot map
  + incident summaries: PARTIAL — map PASS, summaries missing per-cell
  severity (D1).** Limitations disclosed on every surface: PASS.

## Files changed by the tester

- `test_report.md` (this file, new).
- `checkpoint-stage4-tester.md` (new).
- `screenshots/dashboard.png` — overwritten with a fresh real capture
  on port 8503; byte-identical to the coder's file (611,364 bytes,
  md5 09287dce806cd376e4f9f224ac948d9c).
- No source, test, data, chart or doc file was edited. The `--offline`
  run regenerated charts/insights/DB with byte-identical content for
  all data files (verified by md5, §3).


---

# Stage 4b — D1/D2 re-verification (tester, 2026-12-06)

**Stage:** 4 of 6 — Tester (re-verification round on coder stage 3b).
**Gate result: FULL PASS — D1 PASS and D2 PASS; every coder claim in
`coder_handoff_3b.md` verified exactly, no new defect found.** No source
code was edited. No live fetch was run. No push to GitHub. The transient
pytest failure the coder reported (`test_offline_rebuild_reproduces_processed_files`,
once, cause not captured) did **not** recur in three full pytest runs
below (two by the tester, one inside orchestrator `validate`).

## 4b.1 Lint / type / compile (from inside the day folder)

| Command | Result |
|---|---|
| `.venv/bin/python -m compileall -q src tests` | exit 0 |
| `.venv/bin/python -m black --check src tests` | exit 0 — "14 files would be left unchanged" |
| `.venv/bin/python -m ruff check src tests` | exit 0 — "All checks passed!" |
| `.venv/bin/python -m mypy src tests` | exit 0 — "Success: no issues found in 14 source files" |

## 4b.2 Tests — pytest (coder's venv, `--cov=src --cov-fail-under=30`)

- **Run 1, day folder:** `.venv/bin/python -m pytest --cov=src
  --cov-fail-under=30 -q` → **49 passed in 68.30 s, exit 0,
  coverage 56.31%** (TOTAL 888 stmts, 388 missed).
- **Run 2, day folder:** same command → **49 passed in 41.72 s,
  exit 0, coverage 56.31%** (888 stmts, 388 missed) — identical.
- **Run 3, repo root** (`~/workspace/goals/60-day-data-ai-portfolio`):
  `day-29-road-accident-risk-dashboard/.venv/bin/python -m pytest
  day-29-road-accident-risk-dashboard/tests
  --cov=day-29-road-accident-risk-dashboard/src --cov-fail-under=30 -q`
  → **49 passed in 42.95 s, exit 0, coverage 56.31%** — identical figure.
- Coder's claimed 49 passed / **56.31% confirmed exactly** (moved from
  56.19%: +7 statements, test count unchanged at 49). The single
  coverage figure **56.31%** is pinned verbatim in `README.md:146`,
  `../CHANGELOG.md:16` ("pytest 49/49, coverage 56.31%"),
  `coder_handoff_3b.md` and `checkpoint-stage3b-coder-d1.md`.
- **Stale 56.19% figures — flagged, historical records only:** the
  string `56.19` still appears in `coder_handoff.md` (lines 57, 59,
  139), `checkpoint-stage3-coder.md` (lines 37, 66), the stage-4
  section of this file (§2, §13), and `checkpoint-stage4-tester.md`
  (line 24) — all of these are the original stage-3/stage-4 records
  of the pre-fix figure, plus the "moved from 56.19% → 56.31%"
  mentions in `coder_handoff_3b.md` / `checkpoint-stage3b-coder-d1.md`.
  No live doc (README, CHANGELOG, current handoff/checkpoint) still
  pins 56.19% as the current figure. No action needed; do not rewrite
  the historical records.

## 4b.3 D1 re-verification — per-cell severity (plan §5.1) — PASS

- **`src/app.py` lines 266–284 (read, not edited):** the
  incident-summaries table selects the §5.1 columns in exact order
  `cell_lat, cell_lon, crashes, persons_injured, persons_killed,
  zscore, is_hotspot, top_street`; the caption names "persons injured
  and killed in the cell". Matches amended plan §4/§5.1 exactly.
- **`data/processed/hotspot_cells.csv`:** header is exactly
  `cell_lat,cell_lon,crashes,persons_injured,persons_killed,zscore,is_hotspot,top_street`
  (8 columns, exact order); 905 rows; `persons_injured` /
  `persons_killed` are INTEGER (`int64`, no nulls, non-negative).
  46 rows have `is_hotspot = 1`.
- **SQLite mirror:** `crashes.sqlite` `hotspot_cells` table has the
  same 8-column schema (`persons_injured INTEGER, persons_killed
  INTEGER`); 905 rows; top row (40.755, −73.985, 514, 267, 0, 4.963,
  1, W 42 ST); sums 49,151 injured / 207 killed — matches the CSV.
- **`src/sql_queries.py` lines 29–33:** `SQL_HOTSPOT_CELLS` is the plan
  §3.1 query 4 column list (with `persons_injured, persons_killed`),
  `WHERE is_hotspot = 1 ORDER BY crashes DESC LIMIT 10`.
- **`outputs/insights_summary.md` lines 8–19:** top-10 list now carries
  per-cell injured/killed and matches the CSV rows 1–10 exactly
  (e.g. row 1: "514 crashes, 267 injured, 0 killed, z = 4.96,
  most common street: W 42 ST").
- **Independent hand-validation from the raw backup
  (`~/workspace/day29_raw_backup/crashes.json`, read-only, plain
  pandas, no pipeline imports; script kept at `/tmp/day29_d1_validate.py`):**
  - Raw file: 84,509 rows, 0 duplicates by `collision_id`.
  - Headline totals recomputed: **84,509 crashes / 50,388 injured /
    223 killed — unchanged, exact.**
  - Missing coordinates 2,570 (1,975 `"0"` + 595 NULL); geocoded
    81,939 rows: **49,151 injured / 207 killed**.
  - Pipeline-exact floor binning (`latitude // 0.01`, `+0.005` centre):
    905 populated cells; **all-cell severity sums 49,151 injured /
    207 killed = geocoded raw totals exactly**; remainder 1,237
    injured / 16 killed sits in the 2,570 coordinate-less crashes,
    as rule C2 requires.
  - **Top cell (40.755, −73.985, W 42 ST): 514 crashes / 267 injured /
    0 killed — exact match with `hotspot_cells.csv` row 1.**
  - **Full-table comparison:** all 905 recomputed cells vs the
    committed CSV — **0 mismatches** on crashes, persons_injured and
    persons_killed. Top-10 rows match the coder's claimed values
    exactly (514/267/0, 476/241/1, 467/180/1, 403/201/0, 397/191/2,
    394/233/0, 365/228/0, 364/193/1, 364/230/3, 361/226/0).
  - **Frozen-grid caveat confirmed, not a counting error:** a naive
    interval check (`40.75 <= lat < 40.76`, `−73.99 <= lon < −73.98`)
    gives 515 rows / 268 injured. The difference is exactly one crash
    at latitude exactly 40.75, longitude −73.988655, 1 injured:
    float floor division (`40.75 // 0.01` = 4074.999… → 4074) bins it
    into cell centre 40.745, so it is counted in the 40.745 cell by
    the frozen grid, not in 40.755. (A second row at lat exactly
    40.75, lon −73.76057, 0 injured, belongs to a different cell and
    does not affect the count.) The cell's crash count (514) and its
    severity sums (267/0) use the same binning, so they agree.
- **D1 verdict: PASS.** Plan §5.1 is now met: the incident-summaries
  table, the frozen CSV schema, the SQLite mirror, the §3.1 query 4,
  the notebook and the insights top-10 all carry per-cell severity.

## 4b.4 D2 re-verification — committed `data/` total — PASS

- Measured by the tester: **`du -sb data` = 869,366 bytes.**
  Breakdown: processed 511,933 (`borough_geo.json` 377,737 +
  `crashes.sqlite` 90,112 + 9 CSVs) + sample 347,290 +
  `data_source.json` 2,035 + `data/README.md` 8,108 = **869,366**.
- `data/README.md:51` states **869,366 bytes**; line 49 states
  processed 511,933. Both correct and self-consistent.
- **Stale 864,400 figures — flagged, historical records only:** the
  old total still appears in `coder_handoff.md:54`, the stage-4
  section of this file (§11 D2), and `checkpoint-stage4-tester.md`
  (line 63), plus the "still carries the stale figure" mentions in
  `coder_handoff_3b.md` / `checkpoint-stage3b-coder-d1.md`. These are
  historical stage records, intentionally not rewritten. The live
  figure is 869,366 in `data/README.md:51` and `coder_handoff_3b.md`.
- **D2 verdict: PASS.**

## 4b.5 Pipeline — `--offline` rebuild

- Command: `.venv/bin/python -m src.data_pipeline --offline` →
  exit 0, "Offline rebuild complete: DB, charts, and insights
  regenerated."
- Reproduction check: md5s of all 9 processed CSVs +
  `borough_geo.json` + `crashes.sqlite` + `data/data_source.json` +
  `outputs/insights_summary.md` + 5 charts were snapshotted before
  the run; **all 18 files byte-identical after** (`md5sum -c` → OK
  on every file, including the SQLite DB).
- `data_source.json` **unchanged** by the offline run; md5
  `3d390f7aea70d3a24ee761a557fbcc9a` — identical to the coder's
  claimed pre-rebuild md5. `fetch.mode` still `"live"`,
  `synthetic: false`, `total_crashes` 84,509. No live fetch was run.
- Raw files in the day folder: only `data/raw/crashes_sample.json`
  (347,290 bytes) — unchanged.

## 4b.6 Mandatory smoke gate (fresh port 8505)

- Server: `.venv/bin/python -m streamlit run src/app.py
  --server.port 8505 --server.headless true` (port 8505; coder used
  8504, tester 8503).
- **HTTP 200 on `/`** and **HTTP 200 on `/_stcore/health`** (body `ok`).
- Screenshot: `.venv/bin/python ~/workspace/day29_shot.py 8505
  screenshots/dashboard.png` → exit 0, stMain scrollHeight stable at
  4,144 px. New screenshot: **618,374 bytes, md5
  30a7da7517f972080d913b220268674e — byte-identical to the coder's
  screenshot** (same size, same md5), so the coder's file was
  overwritten with a real capture of identical content.
- The screenshot was viewed: the incident-summaries table visibly
  shows **all eight §5.1 columns in order** (`cell_lat, cell_lon,
  crashes, persons_injured, persons_killed, zscore, is_hotspot,
  top_street`), top row 40.755 / −73.985 / 514 / 267 / 0 / 4.963 /
  1 / W 42 ST. The wider table renders legibly with no truncation.
  KPI row still 84,509 / 50,388 / 223 / 97.0% / 46 / 905 / 16:00 Fri;
  no blank/error panel.
- Server killed; port 8505 verified free (`curl` → connection
  refused, no streamlit process remains, no listener on 8505).
- Server-log note (environment, not a code defect): the same
  `OSError: [Errno 28] inotify watch limit reached` traceback from
  Streamlit's hot-reload watcher appears in the log; the app served
  HTTP 200 and rendered fully regardless.

## 4b.7 Notebook

- `jupyter nbconvert --to notebook --execute
  notebooks/analysis.ipynb` → exit 0, **19 cells, 0 error cells**.
  Coder's claim confirmed.

## 4b.8 Orchestrator validate

- `python3 ../agents/orchestrator.py --day 29 validate` (from inside
  the day folder) → **11/11 checks passed** (data/ = 869 KB; pytest
  49 passed in 37.61 s inside validate). Coder's claim confirmed.

## 4b.9 Chart legibility re-check

- Only the dashboard screenshot changed in this round; the 5 charts
  are byte-identical to the stage-4 versions (verified by md5 in
  §4b.5), so the stage-4 legibility verdict stands unchanged.
- The dashboard screenshot was viewed in full (§4b.6): the wider
  incident-summaries table renders legibly, no truncation; all other
  panels render as in stage 4.

## 4b.10 Scope check — no files changed beyond the D1/D2 scope

- No git repo exists under this workspace copy, so the check is by
  file mtime (D1 work ran 2026-12-06 ~16:01–16:15; tester runs
  ~16:16–16:22).
- Files with mtimes in the D1 window: `src/app.py`,
  `src/sql_queries.py`, `src/data_pipeline.py`,
  `tests/test_sql.py`, `tests/test_pipeline.py`,
  `notebooks/analysis.ipynb`, `data/processed/hotspot_cells.csv`,
  `data/processed/crashes.sqlite`, `outputs/insights_summary.md`,
  `README.md`, `data/README.md`, `screenshots/dashboard.png` — all
  inside the declared D1/D2 scope. The other processed files and the
  5 charts carry 16:02/16:13 mtimes from the coder's `--use-cache`
  rebuild but are byte-identical content (verified §4b.5);
  `data_source.json` mtime moved but md5 is identical to the
  coder's claimed pre-rebuild value.
- `plan.md` (15:57) is the planner's own stage-2b amendment, not a
  coder edit.
- Untouched (pre-D1 mtimes): `src/geo.py`, `src/hotspot.py`,
  `src/make_charts.py`, `research_brief.md`, `requirements.txt`,
  `pyproject.toml`, `.gitignore`, `tests/test_geo.py`,
  `tests/test_hotspot.py`, `tests/test_make_charts.py`,
  `tests/test_smoke.py`, `tests/conftest.py`.
- Tester-run artefacts only: `.coverage` (regenerated by pytest),
  `screenshots/dashboard.png` (fresh real capture, §4b.6),
  `crashes.sqlite` / charts / insights (regenerated byte-identical
  by the `--offline` run, §4b.5).
- **No unexpected change found.**

## 4b.11 Defects

- **None.** D1 and D2 are both fixed and verified. No new defect was
  found in this round. The coder's unreproduced transient pytest
  failure did not recur (3 full runs, all green).
- Standing notes carried forward (unchanged from stage 4): O1 chart-01
  label crowding (cosmetic), O2 inotify warning (environment), O3
  "unknown factor" wording nuance, O4 borough-table horizontal scroll.
  Day 25 coverage mismatch (81.02% vs 81.11%) remains open and was
  not touched, per plan §9.

## 4b.12 Plan §8 success checklist — tester verdict (updated)

- All stage-4 items still PASS. **Interactive hotspot map +
  incident summaries: now PASS** — the map and the top-10 summaries
  table both deliver per-cell severity (D1 fixed and verified §4b.3,
  §4b.6). Limitations disclosed on every surface: PASS (the obsolete
  README limitations bullet about missing per-cell severity was
  removed by the coder).

## Files changed by the tester (stage 4b)

- `test_report.md` (this file — new §4b section appended; the stage-4
  section above was not rewritten).
- `checkpoint-stage4b-tester-d1.md` (new).
- `screenshots/dashboard.png` — overwritten with a fresh real capture
  on port 8505; byte-identical to the coder's file (618,374 bytes,
  md5 30a7da7517f972080d913b220268674e).
- No source, test, data, chart or doc file was edited. The `--offline`
  run regenerated charts/insights/DB with byte-identical content for
  all 18 checked files (verified by md5, §4b.5).
