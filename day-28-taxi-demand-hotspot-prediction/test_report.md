# Test report — Day 28: Taxi Demand Hotspot Prediction

**Role:** Tester (role 4 of 6). **Date:** 2026-12-05. **Status:** PASS with
one known major defect (data size, expected — see D1). All other gates
pass. Nothing was edited: no code, data, or docs were changed by the
tester. The only file overwritten is `screenshots/dashboard.png`, by a
fresh smoke-test capture that turned out byte-identical to the coder's.

**Pinned coverage figure for this day (single figure, Day 25 lesson):
41.54%** — measured by the tester, from inside the day folder and from
the portfolio root (identical). The README points here for the figure.

## 1. Verified results

All commands run 2026-12-05 in the coder's venv (`.venv`, Python
3.12.3) — no dependencies were installed.

| Gate | Command / method | Result |
|---|---|---|
| py_compile | `.venv/bin/python -m py_compile src/*.py tests/*.py` | exit 0 |
| black | `black --check src tests` | clean, 16 files unchanged, exit 0 |
| ruff | `ruff check src tests` | clean, exit 0 |
| mypy | `mypy src tests` (from inside the day folder) | "Success: no issues found in 16 source files", exit 0 |
| pytest (day folder) | `pytest --cov=src --cov-fail-under=30 -q` | **50 passed** in 39.18 s, coverage **41.54%**, exit 0 |
| pytest (repo root) | `pytest day-28-... --cov=day-28-.../src --cov-fail-under=30 -q` | **50 passed** in 35.13 s, coverage **41.54%**, exit 0 |
| Coverage by module | from pytest report | forecast 97%, make_charts 88%, geo 71%, hotspot 48%, sql_queries 100%, data_pipeline 0% (subprocess only), app 0% (smoke test, expected) |
| Offline rebuild | `python -m src.data_pipeline --offline` | exit 0, "offline rebuild OK" |
| Notebook | `jupyter nbconvert --to notebook --execute notebooks/analysis.ipynb` (output to /tmp, original untouched) | exit 0, **17 cells, 0 error cells**, "ALL CONSISTENCY CHECKS PASSED" |
| Orchestrator validate | `python3 ../agents/orchestrator.py --day 28 validate` (from inside the day folder) | **10/11** — only the data-size check fails (see D1); exit 1 |

### Offline rebuild — byte-level comparison

md5s snapshotted before the run (`data/processed/*` +
`data/data_source.json`); after the run every file matched
(`md5sum -c`: all OK), including `forecasts.csv`, `metrics.csv` and
`taxi_hotspots.sqlite` — i.e. **byte-identical, stronger than the
tolerance/content-based comparison the plan requires**. Pre-run md5s:
`forecasts.csv 221a75aa98582c22eda4f9f462873463`,
`hotspot_summary.csv d476265c84a7a4ecd317bf5e5ef3bb32`,
`metrics.csv d5ebae2b3953fc57fd33e47f85c6d74e`,
`taxi_hotspots.sqlite 8a1fbbd0f0935103f4568480cc912261`,
`zone_geo.json f240e219df2515df52e907df06c200ac`,
`zone_hour.csv 59d91227834d0dc6ada74da3f8ef18f4`,
`zones.csv c24717a583b8f3f1f21636cf147f2ad8`.
`data_source.json` was **not** rewritten by the offline run (mtime
unchanged, 2026-12-05 14:45:46 UTC, md5 unchanged).

### Streamlit smoke gate (mandatory, fresh port 8503)

- Server: `streamlit run src/app.py --server.port 8503`, started
  15:50:51 UTC, served until killed.
- HTTP **200** on `/`, HTTP **200** on `/_stcore/health` (body "ok").
- Vendored topojson served: `GET /app/static/un/world_110m.json`
  HTTP **200**, `application/json` (285,045 bytes on disk).
- Screenshot: tall-viewport method (`~/workspace/day28_shot.py`,
  adapted from `day24_shot.py` with wait text "Methodology and
  limitations"), `stMain scrollHeight` stable at 3,496 px →
  `screenshots/dashboard.png`, **1280×3496, 533,665 bytes, md5
  `de7094acc0e48685428278e12a2eae10`** — **byte-identical to the
  coder's screenshot** (same md5/size), confirming a deterministic
  render.
- **The map renders.** The full NYC choropleth is visible with zone
  boundaries, Manhattan hotspots in red, top-10 markers, and the
  0–700 colour scale. The blank-map bug is fixed in this environment:
  the vendored topojson + `config={"topojsonURL": "/app/static/un/"}`
  + `.streamlit/config.toml` (`enableStaticServing = true`) path is
  confirmed working end-to-end (the topojson URL returns 200 JSON,
  not Streamlit's index.html).
- Server killed afterwards; port 8503 verified free (curl HTTP 000,
  exit 7; no listener). Server log otherwise clean except the two
  observations in §3 (inotify watch limit — environment; and the
  `use_container_width` deprecation warnings — see D4).

### Hand validation (tester recomputation, independent script)

Two metrics recomputed from the committed CSVs/SQLite (not from the
coder's numbers):

1. **Zone 237 total pickups = 172,832, diff 0** — three ways:
   `zone_hour.csv` sum for `location_id=237` = 172,832;
   `hotspot_summary.csv` total for 237 = 172,832; SQLite
   `SELECT SUM(pickups) FROM zone_hour WHERE location_id=237` =
   172,832. (The coder's third way was the raw Parquet group-by; the
   raw Parquet has been removed from the tree, so SQLite is the
   tester's third independent source.)
2. **Citywide seasonal-naive MAE = 557.3869, diff 0.0000** —
   recomputed by hand from `forecasts.csv` (mean |actual −
   predicted_seasonal_naive| over the 168 CITYWIDE test hours) =
   557.3869, matching `metrics.csv` exactly. Profile MAE also
   recomputed: 493.6558, matching exactly.

### Published-number spot-check (README / insights_summary / data/README vs CSVs)

All headline numbers verified against the committed files — **no
mismatch** except the minor fetch-time inconsistency D2:

- 3,876,044 loaded; 3,870,742 kept; 22 spillover + 5,280 zones
  264/265 dropped; 0 null drops — matches `data_source.json`
  cleaning counts and `zone_hour.csv` total (sum = 3,870,742).
- 100,653 non-zero zone-hours; 259 zones with pickups, 4 with zero;
  720 distinct hours (2026-09-01T00:00 to 2026-09-30T23:00); no
  zones 264/265 in `zone_hour.csv`; `is_holiday=1` only on
  2026-09-07 (3,521 rows that day).
- Top zone 237 Upper East Side South 172,832; top-10 share 33.10%
  (33.1%); Manhattan share 87.39% (87.4%); JFK 132 #3 with 151,618;
  LaGuardia 138 100,039, rank 12.
- Busiest zone-hour: zone 79 East Village, 2026-09-13T01:00, 794.
- Hotspots (z ≥ 2.0 AND pickups ≥ 50): 1,410 of 189,360 (0.74%);
  zone 255 Williamsburg (North Side) 43 h, 5.9722% (5.97%);
  top-10 hotspot hours/shares in `insights_summary.md` match
  `hotspot_summary.csv` row-for-row (237: 7/0.97%, 236: 4/0.56%,
  132: 17/2.36%, 161: 41/5.69%, 186: 9/1.25%, 142: 19/2.64%,
  162: 33/4.58%, 68: 22/3.06%, 79: 37/5.14%, 230: 31/4.31%).
- Forecast citywide (n=168): seasonal naive MAE 557.3869, RMSE
  740.9112, bias −50.8988; profile MAE 493.6558, RMSE 741.4489,
  bias +250.7927; flat mean MAE 2455.2484 — all match `metrics.csv`
  exactly. Seasonal naive beats flat mean by 77.3% — success bar
  passes. Profile beats seasonal naive in **15 of 21** series
  (recomputed from `metrics.csv`).
- Per-zone seasonal-naive MAE range: min 17.0 (zone 48 Clinton
  East), max 62.2202 (zone 161 Midtown Center) — matches.
- Hourly profile (inclusive 3-hour windows, verified): weekday
  17:00–19:00 = 8,941.0, weekday 07:00–09:00 = 5,470.3, Saturday
  00:00–02:00 = 5,987.8 (≈5,988), Sunday 04:00–06:00 = 1,751.4 —
  all match the published figures exactly. Weekday mean 5,361.1 vs
  weekend 5,417.0 — matches. Citywide hourly mean 5,376.0; peak
  hour Sep 17 19:00, 11,747; trough hour-of-day 04:00 mean 1,073.5
  (≈1,074) — match.
- Labor Day: Sep 7 total 95,915; Sep 14 121,806; Sep 21 106,524;
  Sep 28 114,284 — match. Sep 14 lag-168 diagnostic recomputed
  from `zone_hour.csv` (forecast = Sep 7 actuals): MAE **1,591.7**,
  bias **+1,078.8** — matches; Sep 21 MAE 833.8, Sep 28 MAE 877.0 —
  match.

### Coder deviations — verified

1. **Schema (21 columns):** confirmed. `data_source.json`
   `parquet_columns` lists 21 columns including `Airport_fee`
   (capital A) and `request_source`; `airport_fee` (lowercase) is
   listed absent. Pipeline asserts only the 5 needed columns.
2. **Forecasts table form:** confirmed — one row per (zone, hour),
   both predictions present, `method="both"` for every row;
   44,352 rows = 264 series (263 zones + CITYWIDE) × 168 hours.
   `forecasts.csv` is the 21-series subset: 3,528 rows, 168 h each.
3. **Raw files removed:** confirmed — `data/raw/` contains only
   `taxi_zone_lookup.csv` (12,331 bytes); the Parquet and the
   shapefile ZIP are gone from the tree, both git-ignored and
   re-fetchable with `--live`. The offline rebuild still works
   from the committed tree (see above).
4. **GeoJSON:** 186,807 bytes (< 1 MB), 263 features per
   `data_source.json`/`data/README.md`; simplification tolerance
   0.0005.
5. **`.gitignore` vs plan:** passes — does NOT exclude `data/` as a
   whole; only `data/raw/yellow_tripdata_2026-09.parquet`,
   `data/raw/taxi_zones.zip`,
   `data/raw/yellow_tripdata_2026-09_synthetic.csv` are ignored.

### Chart legibility (all 4 inspected at full size)

- `01_hotspot_map.png` (1280×720, 202,821 bytes): legible; title,
  subtitle, lat/lon axes, 0–700 colour bar all readable; top-10
  zones outlined in red in Manhattan. No defect.
- `02_hourly_profile.png` (1280×900, 105,936 bytes): legible; both
  panels, legend ("Weekday n=22 days", "Weekend n=8 days"), heatmap
  with Labor Day annotated in the title. No defect.
- `03_top_zones.png` (1280×640, 89,393 bytes): legible; all 10 zone
  names, totals and hotspot shares readable, no truncation. No defect.
- `04_forecast.png` (1280×900, 173,659 bytes): legible; panel (a)
  legend (Actual / seasonal naive MAE 557 / profile MAE 494 /
  flat-mean MAE 2455) and panel (b) per-zone MAE bars both
  readable. No defect.

## 2. Defects

### D1 — MAJOR (known, expected): data-size rule breached — validate 10/11

- `data/processed/zone_hour.csv` = **4,739,417 bytes** (> 1,000,000);
  `data/processed/taxi_hotspots.sqlite` = **7,536,640 bytes**
  (> 1,000,000); `data/` total = **12,690,749 bytes** (validator
  reports 12,691 KB; limit 5,000,000). The orchestrator's data-size
  check is the only failing check. No rows were dropped — correct
  per the plan.
- **Tester assessment — is there a legitimate way to meet the rule
  without dropping rows?** Measured, not assumed:
  - `zone_hour.csv` averages **47.09 bytes/row** over 100,653 rows.
    The ISO hour string alone is 25 bytes/row → 2,516,325 bytes for
    the hour column alone, already 2.5× the validator's 1,000,000-byte
    file cap. **No representation in the frozen 8-column schema can
    fit.** (The coder's claim in `data/README.md` is verified true.)
  - Even breaking the frozen schema: a minimal 3-column CSV
    (`location_id`, hour-index 0–719, `pickups` — no zscore, no
    dow/hour_of_day/is_weekend/is_holiday, hour as an integer index)
    measures **1,009,976 bytes** — still fails the validator's
    1,000,000-byte cap by **9,976 bytes**, and it destroys the
    frozen schema (ISO hour, zscore) the plan mandates. So **no full
    CSV representation of all 100,653 rows passes**, schema or not.
  - A format change does fit: the same 8-column frame as Snappy
    Parquet is **424,389 bytes** (gzip: 319,772) — but the plan
    mandates CSV as the committed format, so that is a plan change,
    not a tester/optimizer fix.
  - SQLite: `dbstat` shows the `zone_hour` table alone is
    **5,283,840 bytes** and `forecasts` **2,228,224 bytes** (no
    indexes, freelist 0, page size 4,096) — ~52 bytes/row for
    `zone_hour`. The frozen 4-table schema cannot fit under 1 MB.
  - `data/` total: even deleting the SQLite file entirely, `data/`
    would be **5,154,109 bytes** — still over the 5,000,000 cap.
    Meeting the total requires dropping/compressing at least one of
    the two big files, or an exemption.
- **Recommendation for the optimizer (do not fix by dropping rows):**
  either (a) seek a **named-file exemption in
  `agents/orchestrator.py`** — precedent exists (Days 4/6
  `data/raw/videos_details.json`, 2.1 MB each, exempted because the
  offline pipeline needs the file); or (b) propose a **plan change**
  to commit `zone_hour` as Parquet (424 KB) instead of CSV. Option
  (a) is the smaller change and keeps the frozen schema intact.

### D2 — MINOR: fetch-time figures disagree between data/README.md and data_source.json

- `data/README.md` ("Files fetched" table) says the Parquet took
  **5.3 s**, the lookup CSV **0.5 s**, the shapefile ZIP **0.9 s**.
  `data_source.json` (`fetch.*.seconds`, the pipeline-written
  record) says **20.7 s**, **0.6 s**, **1.3 s** respectively. One set
  is wrong; the `data_source.json` record is the pipeline's own
  measurement, so the README figures look stale. Fix: align the
  README table to `data_source.json`.

### D3 — MINOR (cosmetic, coder-noted remainder): KPI label truncates in the dashboard

- In `screenshots/dashboard.png`, the KPI label reads "Zone-hours
  in hotspot s…" — truncated. Value (0.74%) is fully visible.
  Cosmetic only; shorten the label (e.g. "Hotspot zone-hours").

### D4 — MINOR: app.py uses deprecated Streamlit `use_container_width`

- `src/app.py` lines **256** and **312** pass
  `use_container_width=True`. The smoke-test server log prints the
  Streamlit 1.67 deprecation warning twice: "Please replace
  `use_container_width` with `width`. `use_container_width` will be
  removed after 2025-12-31." Works today; will break on a future
  Streamlit upgrade. Fix: `width="stretch"`.

## 3. Observations (not defects)

- **O1:** The smoke-test server log shows a traceback at 15:51:10 —
  `OSError: [Errno 28] inotify watch limit reached` from Streamlit's
  file watcher (`event_based_path_watcher.py`). This is a sandbox
  environment limit (inotify watches exhausted), not an app bug: the
  app kept serving (HTTP 200s, full screenshot rendered). No action.
- **O2:** The sidebar "Boroughs" multiselect offers "EWR" (zone 1,
  Newark Airport) and "Unknown" (zone 264) as filter values. Harmless
  — zones 264/265 are excluded from ranking — but "Unknown" in a
  user-facing filter is slightly odd. Optional cleanup only.

## 4. Not touched (per instructions)

Day 27 (live, head f934115) untouched; the Day 25 coverage mismatch
(81.02% vs 81.11%) and the validator's last-line-only pytest output
were not touched — separate follow-ups.

## 5. Next role's first step (Optimizer)

Decide D1 first — it is the only validate failure: either add a
named-file exemption for `data/processed/zone_hour.csv` and
`data/processed/taxi_hotspots.sqlite` in `agents/orchestrator.py`
(Days 4/6 precedent), or propose the Parquet plan change; do not
drop rows. Then apply the small fixes D2 (align README fetch times
to `data_source.json`), D3 (shorten the hotspot KPI label) and D4
(`width="stretch"` at `src/app.py:256,312`), re-run pytest
(coverage must stay ≥ 30; pinned figure is **41.54%**) and mypy, and
re-verify `screenshots/dashboard.png` still shows the rendered map.
