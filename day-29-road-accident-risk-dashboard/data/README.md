# Data provenance — Day 29 Road Accident Risk Dashboard

## Source

- **Provider:** NYC Open Data — Motor Vehicle Collisions – Crashes (NYPD, Socrata dataset `h9gi-nx95`).
- **Dataset page:** https://data.cityofnewyork.us/d/h9gi-nx95
- **API endpoint:** https://data.cityofnewyork.us/resource/h9gi-nx95.json
- **Secondary source:** Borough Boundaries (`gthc-hcne`), https://data.cityofnewyork.us/resource/gthc-hcne.json — 5 rows, fetched once, map backdrop only. (The commonly cited id `7t3b-ywvw` is HTTP 404 — do not use it.)
- **Access date:** 2026-12-06. **Data as of:** 2026-12-02 (build-time verified `max(crash_date)`; data lag ~4 days).
- **Keyless:** no API key / app token needed.
- **Attribution:** "Source: NYC Open Data, NYPD Motor Vehicle Collisions – Crashes (data.cityofnewyork.us), accessed 2026-12-06. Data as of 2026-12-02."
- **Licence:** NYC Open Data, public open data, City of New York. No fee, no key, no registration.
- **TLC data not fetched:** the crash dataset alone covers the roadmap problem ("crashes by time, location, and context"); NYC TLC trip records were not needed (brief §6, plan §12 item 8).

## Window (rule C6)

- **Window:** 2025-12-03 → 2026-12-02 — the 12 months ending at the build-time verified `max(crash_date)` (2026-12-02, re-checked at build time; no newer data existed).
- **Window count query:** `?$select=count(*)&$where=crash_date between '2025-12-03T00:00:00.000' and '2026-12-02T23:59:59.999'` → **84,509**.

## Fetch outcome

- **Mode:** live (not synthetic). **Rows fetched: 84,509. Unique `collision_id`s: 84,509** — the fetch is provably complete (unique count equals the window count query exactly).
- **Fetch design — 2-day chunks, not the plan's `$order` paging.** The plan's paged fetch (`$limit=1000` + `$offset` + `$order=collision_id`) could not be run as specified, with evidence:
  - An ordered mid-window page timed out (> 90 s, curl exit 000) and ordered fetches returned HTTP 503, while the identical unordered page returned HTTP 200 in ~8 s.
  - `$order=crash_date` worked but took ~48 s per page (≈70 min for 85 pages).
  - Unordered `$offset` paging is NOT stable: a full 85-page unordered fetch returned 84,509 rows but only 84,418 unique `collision_id`s — 91 rows lost to order shifts between pages.
  - Fix: 183 two-day chunks (busiest day in the window holds 325 crashes, so a 2-day chunk holds at most ~650 rows and always fits one page), no `$order`, no `$offset`, 0.5 s pause between chunks. Completeness is verified by the unique-`collision_id` count against the window count query; a mismatch would have triggered targeted re-fetches of the short chunks (0 repair rounds needed).
- **Fetch record:** 183 chunks, 183 queries, 0 repair rounds, **45 retries** (transient Socrata "Service unavailable" / HTTP 503, each retried with backoff), **duration 1,210.3 s (~20 min)**.
- **Earlier attempts:** three full `--live` runs failed first (two on ordered paging with HTTP 503 after retries, one on the unordered-paging count mismatch) and fell back to the labelled synthetic file per the plan; the fourth run, with 2-day chunks, succeeded. The synthetic file `data/raw/crashes_synthetic.json` (3,329,630 bytes, git-ignored) remains on disk from those attempts and was never used in the final build.
- **Borough boundaries:** fetched once (`?$limit=5`), saved to git-ignored `data/raw/borough_boundaries.json` (3,328,785 bytes), simplified with Douglas–Peucker at tolerance **0.0001** to `data/processed/borough_geo.json` (**377,737 bytes**, all 5 boroughs present).

## Row counts and coverage

- **Rows fetched:** 84,509. **Rows kept:** 84,509.
- **Dropped rows:** 0 in every category — 0 outside window, 0 duplicate `collision_id`, 0 null `collision_id`, 0 unparseable `crash_date`, 0 unparseable `crash_time`.
- **Rows without usable coordinates: 2,570 (3.04%)** — 595 NULL latitude/longitude plus **1,975 rows whose latitude/longitude are the string `"0"`** (Socrata's placeholder for "no recorded location"). The `"0"` rows are treated exactly like NULL coordinates (rule C2): they stay in every temporal/factor/severity metric but are excluded from the map and hotspot counts. The researcher's probe (594 NULL) did not see the `"0"` placeholders; the combined figure is the verified one.
- **Rows with blank borough: 2,671 (3.16%)** — grouped as "Unknown", never dropped (rule C3).
- **Rows with `Unspecified` / `Does Not Apply` contributing factor: 52,945 (62.65%)** — reported as "unknown factor", never ranked as a cause (rule C4). Composition of the 52,945: 52,621 `Does Not Apply` + 324 blank `factor_1`; no row carries the literal value `Unspecified` as factor 1 (verified against the archived raw fetch).
- **Rows with blank `on_street_name`: 27,037 (32.00%)** — excluded from the top-10 streets ranking (a blank street is not a street); they stay in all other metrics.
- **Populated grid cells:** 905. **Hotspot cells (z ≥ 2.0 and ≥ 5 crashes):** 46.
- **Top hotspot cell:** centre (40.755, −73.985), 514 crashes, z = 4.963, most common street W 42 ST.
- **Totals:** 84,509 crashes; 50,388 persons injured; 223 persons killed.
- **Monthly rows: 13, not 12.** The 12-month window (2025-12-03 → 2026-12-02) touches 13 calendar months — Dec 2025 (Dec 3–31) and Dec 2026 (Dec 1–2) are stubs. The plan's "12 rows" assumes a month-aligned window; all 13 calendar months are kept so the monthly sums still equal the 84,509 total. **2026-12 covers Dec 1–2 only (397 crashes)** — do not read it as a full month.
- **Staten Island extent:** the plan's nominal bbox (lon −74.05–−73.70) understates the city — Staten Island's west shore reaches lon −74.26 and its southern tip lat 40.499 (4,424 genuine crashes fall outside the nominal box, 3,080 of them Staten Island). Those rows keep their real coordinates and enter the map; the corrected bbox used by the code is lat 40.49–40.92, lon −74.26–−73.70.

## Commit rule for data files

- Small raw data IS committed: files under 1 MB each (under 5 MB per day folder) are part of the deliverable — `.gitignore` must NOT exclude `data/`. Anything larger must be `.gitignore`d and regenerated by the pipeline.
- **Committed:** `data/raw/crashes_sample.json` (500 rows, 347,290 bytes — first 500 rows in fetch/chunk order); all files under `data/processed/` (aggregates only, 511,933 bytes total, largest `borough_geo.json` 377,737 bytes, `crashes.sqlite` 90,112 bytes); `data/data_source.json`.
- **Git-ignored (regenerated by `python -m src.data_pipeline --live`):** `data/raw/crashes.json` (58,845,671 bytes, full 84,509-row fetch), `data/raw/borough_boundaries.json`, `data/raw/crashes_synthetic.json`.
- **Committed `data/` total: 869,549 bytes** (processed 511,933 + sample 347,290 + `data_source.json` 2,035 + this README 8,291) — well under 5 MB. No orchestrator exemption is needed for this day.
- **Note on the validator:** `agents/orchestrator.py validate` counts every file under `data/` on disk, including git-ignored ones, so the three git-ignored raw files must NOT sit in `data/` at validation/push time. They are archived with md5s at `~/workspace/day29_raw_backup/` (see its README.md); copy `crashes.json` back to `data/raw/` to re-enable `--use-cache`, or re-run `--live` to regenerate it. The committed tree is unaffected.
- **Reproduce:** `python -m src.data_pipeline --live` (full fetch, ~20 min) or `--use-cache` (rebuild from `data/raw/crashes.json`, no network) or `--offline` (rebuild DB/charts/insights from the committed aggregates, no network, never rewrites `data_source.json`).

## Manual validation (one metric, by hand)

Total crash count, summed by hand from `monthly_counts.csv` (coder, 2026-12-06):

6,874 + 6,774 + 6,494 + 6,763 + 6,671 + 7,466 + 7,451 + 6,942 + 6,881 + 6,990 + 7,829 + 6,977 + 397 = **84,509** — matches `data_source.json` `total_crashes` exactly. (The tester re-does this hand-check independently and records it in `test_report.md`.)

## Versions used for this build

- Python 3.12.3; pandas 3.1.1, numpy 2.5.5, matplotlib 3.11.2, plotly 7.1.0, streamlit 1.67.0, requests 2.34.2, pytest 9.2.0, pytest-cov 7.1.0, jupyter 1.1.1, nbformat 5.11.1 (see `requirements.txt`).
- Dev tools: ruff 0.17.4, black 26.10.1, mypy 2.4.1.
