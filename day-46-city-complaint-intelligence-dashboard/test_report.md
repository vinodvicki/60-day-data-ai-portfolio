# Test Report — Day 46 City Complaint Intelligence Dashboard (Stage 4 Tester, 2026-12-23)

Independent verification in the coder's `.venv` (Python 3.12.3; nothing
provisioned, no code edited). Every coder claim was re-run, not trusted.
**Verdict: PASS with 2 minor defects** (both cosmetic; optimizer fixes).

## Gate results

| Gate | Result | Evidence |
|---|---|---|
| py_compile src+tests | PASS | `python -m py_compile src/*.py tests/*.py` exit 0 |
| pytest + coverage | PASS | **30 passed in 13.37s, coverage 70.14%** (`--cov=src --cov-fail-under=30`; metrics 100%, make_charts 92.25%, data_pipeline 72.90%, app 22.82% — app via smoke, as planned). Matches coder claim exactly |
| black / ruff / mypy | PASS | `black --check src tests` 11 files unchanged; `ruff check` all checks passed; `python -m mypy src tests` (inside day folder) no issues in 11 files |
| Cohort/sample exactness | PASS | Every raw group-by sums to **332,631** (agency_status, borough_status, daily_created, zip_counts, channel_counts, agency_complaint_raw, borough_complaint_raw — recomputed from committed CSVs). Sample gzip: **16,621 rows**, unique keys, all `unique_key % 20 = 0`, created 2026-11-01T00:02:26–2026-11-30T23:55:41 |
| Sample validation | PASS | `sample_validation.csv` max abs diff **0.363 pp** (borough BRONX, 0.363340), inside 1.0 pp gate |
| Notebook | PASS | Re-executed via `jupyter nbconvert --execute` to `/tmp/d46_nb_executed.ipynb`: 23 cells, **0 errors**, all 16 text outputs identical to committed; committed notebook sha256 unchanged (d04c8ae3…) |
| Offline reproduction | PASS | sha256 of 15 processed CSVs + `data_source.json` before/after `python src/data_pipeline.py --offline`: **byte-identical** (diff empty), exit 0 |
| Streamlit smoke (own port) | PASS | Fresh port **8504** (verified free first): `GET /` HTTP 200 (7,863 B), `GET /_stcore/health` → `ok` HTTP 200, log clean (no error/exception). Own CDP screenshot `/tmp/d46_dashboard_tester.png` **406,677 B** (1400×3200, 20 s real wait), visually inspected: banner caveats before numbers, KPIs 332,631 / 88.8% / 37,295 / 16,621 / 0.29 days, agency table + charts render, matches committed `screenshots/dashboard.png` (406,528 B). Server killed (pid 4976), **8504 and CDP 9224 verified free**, health unreachable after kill |
| Hand validation | PASS | See below — two metrics independent of coder's |
| Charts (5 PNGs) | PASS w/ 1 minor defect | All viewed; see below |
| README/insights numbers | PASS | Every headline spot-checked against CSVs; see below |
| Privacy | PASS | Sample columns == allowlist (13 cols); no excluded field (`incident_address`, `street_name`, `landmark`, `bbl`, `resolution_description`, …) in any committed CSV header; lat/long max 3 dp (241 nulls each); descriptors are categories ("1 or 2", "3 or More"), no addresses/names; grid min sampled_n = 5 (570 cells, <5 suppressed) |
| File sizes | PASS | Largest committed file sample gzip 434,760 B <1 MB; `data/` total 541,497 B <5 MB; screenshot 406,528 B <1 MB; charts 123,412–258,779 B |
| data_source.json | PASS | `synthetic: false`, fetched 2026-12-23T14:04:58Z / 09:04:58 America/New_York, 12 queries verbatim with `$limit=50000`, cohort_rows 332631, sample_rows 16621, sample_share 0.049968, DQ exact counts, raw row counts, privacy exclusions, licence/drift notes |
| Plan compliance / tree | PASS | 58 coder files = plan §5 tree (62) minus 4 later-role files (`test_report.md`, `checkpoint-stage4-tester.md` — this stage; `publisher_handoff.md`, `checkpoint-stage5-optimizer.md` pending). No clutter/duplicates (only gitignored `.coverage`/caches extra). `.gitignore` has no `data/` pattern. requirements.txt == src/requirements.txt, all `==` pinned |

## Hand validation (independent, from committed CSVs/sample)

Different metrics from the coder's HPD % open (also re-verified:
19,767/97,225 = 0.203312 ✓):

1. **Backlog share (exact):** agency_summary backlog sums to 37,295;
   37,295 / 332,631 = **0.112121 → 11.2%** ✓ (README/insights/dashboard).
   NYPD+HPD: (139,471+97,225)/332,631 = **0.711587 → 71.2%** ✓.
   HPD share of backlog: 19,767/37,295 = **0.530017 → 53.0%** ✓.
2. **Sample median response (recomputed from raw sample gzip):**
   valid-closed (Closed, closed ≥ created) n=**14,796**, median
   **0.289936 d → 0.29 d**, p90 **8.741047 d → 8.74 d** ✓;
   ≤1 d 9,010/16,621 = 0.542085 → 54.2% ✓; ≤14 d 0.836833 → 83.7% ✓;
   30-day subset (created ≤2026-11-23T09:04:58) 11,013/12,469 =
   0.883230 → 88.3% ✓. Sampled backlog n=1,805, median age
   35.88 d → 35.9 d ✓.

## README + insights number audit (all vs committed CSVs)

Agency (NYPD 139,471/41.9%, HPD 97,225/29.2%, DSNY/DOT/DEP, tail
OOS 345/EDC 320/OTI 29) ✓; complaints (Illegal Parking 57,299,
HEAT/HOT WATER 44,522 = 38,635+5,887 in mapping, Noise-Residential
31,456, Blocked Driveway 16,848, UNSANITARY 12,851, top-12 = 210,543
= 63.3%, 180→167 types) ✓; within-agency/borough leaders (Illegal
Parking 41.1% of NYPD, HEAT 45.8% of HPD, Noise 37.7% DEP, Encampment
55.5% DHS; Bronx HEAT 21.8%, Manhattan 14.9%, Brooklyn/Queens/Staten
Island Illegal Parking 22.8/21.5/13.3%) ✓; response medians/p90/n and
exact % still open for all 10 unsuppressed agencies + TLC suppression
(n=21, 81.0% open) ✓; backlog counts/shares (EDC 100%, TLC 81.0%,
OOS 73.0%, DOHMH 45.1%, DPR 43.6%, DOB 38.3%, NYPD 5, DHS 0; agency
median ages 32.4 DOT–37.9 DPR; >45 d 13–25% where n≥30) ✓; spatial
(borough counts/shares, Manhattan 13.5% still open highest named,
ZIP 11226 6,547, 10467/10458/10468, hottest cell (40.72,−73.99) 201
sampled ≈4,020, 570 cells) ✓; channel (ONLINE 184,305/55.4%, MOBILE
18.7%, PHONE 18.0%, UNKNOWN 6.9%, OTHER 1.0%) ✓; daily (mean 11,088,
peak Mon 2026-11-16 13,524, trough Sat 2026-11-28 9,189, weekday
11,443 vs weekend 10,258) ✓; DQ (371/1/4,241/0/4,723/3,113/978=0.29%)
✓; validation 0.363 pp ✓. Test count/coverage single consistent
figure: **30 passed, 70.14%** in README (only place quoted) ✓.
Caveats (censoring, seasonality, counts≠rates, "descriptive
benchmarks, not NYC SLA targets", not-a-league-table) present in
README, insights, methods doc and dashboard banner ✓.

## Chart legibility (all 5 + dashboard viewed)

01 exact log volume + % still open, counts annotated, log disclosed ✓.
02 top-12 counts+shares, HEAT merge footnoted ✓. 03 sample median/p90
log days, n + exact % still open per agency, censoring caption ✓
(one clipped label, defect 1). 04 stacked age buckets, exact backlog
+ sampled n at bar end, below-threshold agencies captioned with exact
counts ✓. 05 grid heat-scatter, counts≠rates in title+caption, sample
n and 241 null-coordinate exclusions captioned, colourbar labelled ✓.
Dashboard screenshot: banner/KPIs/tables/charts legible (defect 2).

## Defects (optimizer fixes; no code edited by tester)

1. **Minor — chart 03 annotation clipped:** `outputs/charts/03_response_time_by_agency.png`,
   DCWP label "med 30.31d / p90 33.3d" runs off the right figure edge
   (last characters cut). Fix: extend x-limit / right margin in
   `src/make_charts.py` and regenerate chart 03 only; re-verify size.
2. **Minor — dashboard screenshot not full-page:** `screenshots/dashboard.png`
   (406,528 B, 1400×3200) cuts off at the "Response and backlog"
   heading; plan §6 sections 5–9 (response/backlog detail, space,
   daily/channel, validation/DQ, methods expander, sample explorer)
   are not visible. App itself runs clean (whole script executes;
   log clean), so this is capture height only. Fix: recapture taller
   (e.g. 1400×6000+) on a fresh port, keep <1 MB, visually verify
   lower sections, kill server, verify port free.

No other defects. Known coder-disclosed items accepted as documented
(not defects): closed-before-created 371 uses status-Closed definition
(disclosed in methods doc); sample explorer reads committed sample
gzip for filtered aggregates only, no raw rows (plan §6 filter spec);
literal ZIPs `N/A`/`00083` kept as data; validation max-diff encoded
×1000 in data_quality.csv with explanatory note.

## Gaps / notes for optimizer

- Later-role files pending as expected: `checkpoint-stage5-optimizer.md`,
  `publisher_handoff.md`; root README/CHANGELOG/day-log are publisher's.
- `app.py` coverage 22.82% is by design (smoke gate); quote 70.14% total.

## Optimizer first step

Fix defect 1 (chart 03 right margin + regenerate), recapture the
full-page dashboard screenshot (defect 2), then re-run
`pytest --cov=src --cov-fail-under=30` + `mypy src tests` and confirm
30 passed / 70.14% before release prep.
