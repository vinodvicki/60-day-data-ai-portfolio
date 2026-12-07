# Day 30 — Public Transportation Delay Analyzer: Build Plan

**Status:** PLANNER COMPLETE — 2026-12-07 (Mon, ~06:00 PST).
**Source of truth:** `research_brief.md` (stage 1, verified 2026-12-07) + this plan.
**Rule:** If brief and plan disagree, the plan wins and the difference is noted
(§11). **No extra web searches** — the coder reuses the brief + this plan only.
**Roadmap entry (verbatim):** Day 30 | Public Transportation Delay Analyzer —
"Quantify delays by routes, stops, and time of day from a public transit feed
or archived dataset." GitHub deliverable: reliability scorecard and route
comparison. Core skills: GIS, temporal analytics, SQL, prediction.
**Suggested data (roadmap):** NYC TLC trip records; municipal open-data portals
— **rejected with evidence, see §3.1.** Source is the MBTA V3 API (Boston).

## 1. Problem

Boston's MBTA subway runs on a published schedule, but riders experience the
live railway, not the timetable. This project quantifies, from one morning's
live MBTA feed, **how late the trains actually are — by route, by stop, and by
time of day — and which routes a rider can rely on.**

Questions the dashboard / analysis answers:

1. **Which subway routes are most and least reliable this morning?** Ranked
   reliability scorecard (score, on-time %, mean / p90 delay) for the 8
   subway/light-rail routes, with the best-vs-worst gap in minutes and
   percentage points.
2. **Which stops are the worst for delays?** Worst-10 and best-10 stops by
   mean delay (with observation counts; stops with < 5 observations flagged
   "low-n").
3. **How does delay vary by time of day?** Mean delay and on-time % by
   scheduled hour bin across the sampled morning window (~09:00–12:00 EST).
4. **What delay should a rider naively expect for route R in hour H?** A
   clearly-labelled naive baseline (route × hour mean delay from this same
   snapshot) — a baseline, **not a forecast**, with no accuracy claim (§2.4).

## 2. Audience / decision-maker

- **Primary: a Boston commuter / MBTA rider** choosing between routes and
  departure times on a weekday morning — the scorecard tells them which line
  to trust and which stops to avoid.
- **Secondary: a transit-operations reader** (illustrative) — the stop-level
  and hour-level tables show where lateness concentrates.
- **Portfolio audience:** the project demonstrates GIS, temporal analytics,
  SQL, and honest handling of the "prediction" skill on snapshot data.

### 2.1 What is NOT built (scope guardrails)

- No bus, commuter rail, or ferry routes (8 subway/light-rail routes only —
  brief §1.2 scope decision; do not "fix" this by adding ~170 bus routes).
- No full-day coverage claim: the sample is a **morning point-in-time
  sample** (~09:00–12:00 EST, fetch date 2026-12-07). Every surface (README,
  dashboard, notebook, insights) labels it as such.
- **No trained delay forecast / no ML model.** The live feed is a real-time
  snapshot with no history, so no trained forecast is supportable. Do not
  force one.

### 2.2 Metric definitions (copied VERBATIM from research_brief.md §2)

Definitions (all in minutes unless stated; delay > 0 = late):

- **`delay_minutes = predicted_time − scheduled_time`**, per prediction, on
  arrival time if present else departure time. Computed after joining
  prediction → schedule.
- **On-time threshold:** a trip is **on time iff −1 ≤ delay_minutes ≤ +5**
  (industry-standard transit window; MBTA's own bus standard is 1 min early
  to 5 min late). Also report the stricter **±3 min** window as a sensitivity
  column. Early beyond −1 min counts as "early", late beyond +5 min as "late".
- **On-time %** = on-time predictions ÷ predictions with a computable delay,
  × 100.
- **Mean / median delay** (minutes) per route, per stop, per hour-of-day bin.
- **p90 / p95 delay** (minutes) per route — the tail that passengers actually
  feel.
- **% late (> 5 min)** and **% severely late (> 10 min)** per route.
- **Reliability score (scorecard, 0–100)** — formula FIXED by this plan (the
  brief offered it as a candidate; §11.1):
  `score = 0.5 × on_time_pct + 0.3 × max(0, 100 − 10 × mean_abs_delay) + 0.2 × max(0, 100 − 5 × p90_delay)`,
  where `mean_abs_delay` is the mean of |delay| and all terms are 0–100.
  Rationale: half the weight on the headline on-time %, the rest split
  between typical and tail lateness. The scorecard must show the raw
  components, never the score alone.
- **Route comparison:** rank the 8 routes by reliability score, on-time %,
  mean delay, p90 delay; best vs worst route with the gap in minutes and
  percentage points.
- **Stop-level:** worst-10 stops by mean delay (min. 5 observations per stop,
  else flagged "low-n"); best-10 stops likewise. Stop ranking must carry the n.
- **Time-of-day:** mean delay and on-time % by scheduled hour bin (09:00,
  10:00, 11:00, … as covered by the snapshot); note the coverage window
  explicitly.
- **SQL:** the analysis must include at least one SQL query (SQLite over the
  fetched frame — §11.2) producing the route scorecard — the roadmap lists
  SQL as a core skill. GIS: stop lat/lon map of mean delay by stop.

### 2.3 "Prediction" skill — honest scope (verbatim from brief §2)

The live feed is a real-time snapshot with no history, so **no trained delay
forecast is supportable**. Do not force an ML model. The honest deliverable
is descriptive quantification + scorecard. The only defensible forward-looking
element is a **naive baseline**: "expected delay for route R in hour H = the
snapshot's mean delay for R in H", labelled as a same-sample baseline, not a
forecast, with no accuracy claim. (A genuine forecast would need days of
archived GTFS-RT, which no keyless source in this probe provides.)

This plan INCLUDES that naive baseline (§11.5): `data/processed/naive_baseline.csv`
(route × scheduled-hour mean delay, with n per cell) + a labelled dashboard
panel. Cells with n < 3 are flagged "low-n — do not use".

### 2.4 Attribution (required in README + dashboard + notebook — verbatim)

"Data: MBTA V3 API (api-v3.mbta.com), © Massachusetts Bay Transportation
Authority / MassDOT, used under the MassDOT Developers License Agreement.
Real-time snapshot taken 2026-12-07 (morning, America/New_York); not an
MBTA publication and not a full-day sample."

## 3. Data

### 3.1 Source decision — NYC TLC REJECTED, MBTA V3 API CHOSEN (brief §0)

NYC TLC trip records are taxi / for-hire-vehicle trip records, not a transit
feed: pickup/drop-off datetimes, taxi zones, distance and fare, but **no
route, no stop/station, and no scheduled time**, so `delay = actual − scheduled`
cannot be computed for any route, stop, or time of day. Confirmed by NYC Open
Data catalog search 2026-12-07. No transit-delay dataset exists on NYC Open
Data either (brief §1.3). Do not re-litigate; do not re-probe MTA GTFS-RT.

### 3.2 Primary source — MBTA V3 API (verified live 2026-12-07, keyless)

| Item | Value (from brief §1.1–1.2 — copy, do not re-verify) |
|---|---|
| Base URL | `https://api-v3.mbta.com` |
| Docs | `https://www.mbta.com/developers/v3-api`; Swagger at `https://api-v3.mbta.com/docs/swagger/index.html` |
| Auth | **None required.** No key is used. No credentials, no secrets. |
| Format | JSON:API (`application/vnd.api+json`), UTF-8, ISO-8601 datetimes with `-05:00` offset |
| Rate limit (keyless) | **20 requests/minute** (`x-ratelimit-limit: 20` in live headers). With a free key: 1,000/min — not used. 429 = stop and back off. |
| Polite-use rule | ≤ 1 request per 3 s; ≤ ~15 requests per fetch run; retry transient failures with exponential backoff (max 3 attempts); stop on 429. Paginate with `page[limit]` (max 1000) + `page[offset]`. |
| Stop condition | If `/predictions` returns non-200 twice in a row, stop and use the labelled-synthetic fallback (§3.5). |

**Endpoints (all HTTP 200 keyless, verified 2026-12-07):**

| Endpoint | Use |
|---|---|
| `GET /routes?filter[type]=1&page[limit]=2` | Route metadata (id, `long_name`, `short_name`, `color`, `type`, `direction_names`, `direction_destinations`) |
| `GET /predictions?filter[route]=Red,Orange,Blue,Green-B,Green-C,Green-D,Green-E,Mattapan&page[limit]=1000&include=schedule` | **Main fetch** — live predictions + joined schedule in one call |
| `GET /schedules?filter[route]=Red&filter[date]=2026-12-07&page[limit]=1&include=stop` | Spot-check only; not needed for the main fetch (`include=schedule` already joins it) |
| `GET /stops?page[limit]=2` | Stop metadata (id, `name`, `latitude`, `longitude`, `municipality`) — fetch stop coordinates once and cache them |

**Join key:** prediction `relationships.schedule.data.id` → included `schedule`
object; both share `route`, `stop`, `trip`.
`delay_minutes = predicted − scheduled` on the same field (arrival preferred,
else departure). Predictions with `arrival_time: null` and only a
`departure_time` are normal (terminal/origin stops) — use whichever of arrival
/ departure is present, preferring arrival.

**Scope:** 8 subway/light-rail routes only: `Red`, `Orange`, `Blue`, `Green-B`,
`Green-C`, `Green-D`, `Green-E`, `Mattapan`. Do NOT use
`filter[route_type]` on `/predictions` — it returns HTTP 400 unless combined
with another filter; use `filter[route]=<comma-separated ids>` (verified 200).

**Fetch plan (FIXED by this plan, §11.4):** exactly **3 snapshots spaced
~20 min apart** (3 × 1–2 calls, well under the 20/min limit), then union them
and **dedupe by prediction id**. Total expected analysis frame: **~1,500–4,000
rows** (probe: one call returned 100 rows on the first page; ~500–1,500 joined
rows per snapshot once paged fully; 87/100 probed predictions joined to a
schedule). **Do not hard-code a row count** — the coder measures the real count
on fetch and records it in `data_source.json`.

**Time-of-day coverage (honest limit):** predictions only cover the next few
hours from fetch time. The coder runs ~06:00 PST = 09:00 EST, so bins will
cover roughly **09:00–12:00 EST** (morning peak → midday). Label this as a
**morning point-in-time sample**, not a full-day picture, on every surface.

**GIS:** stop `latitude`/`longitude` via `/stops` (or `include=stop`); fetch
once, cache to `data/raw/stops.json`.

### 3.3 Data rules

- **Small raw committed:** raw files < 1 MB each, < 5 MB per folder. Live raw
  JSONs ARE committed (provenance record) — `.gitignore` must NOT exclude
  `data/` (Day 1 lesson d).
- **Synthetic fallback output is git-ignored:** `data/raw/*_synthetic.json`
  is never committed and must never overwrite a live fetch.
- **`data_source.json` is the fetch record:** source, endpoints, access date
  (2026-12-07), snapshot times, rows fetched / joined / deduped, per-snapshot
  counts, `synthetic: true/false` + `seed` (42 if synthetic, else null),
  attribution, and the measured (not estimated) row counts. It is written by
  the live/synthetic fetch only — **offline rebuilds must NOT clobber it**
  (see §3.4).
- **No credentials anywhere.** No API key is used; none may appear in code,
  data, docs, or tests.

### 3.4 Offline reproducibility (Day 26 CI-flake lessons — apply from the start)

- `python src/data_pipeline.py --offline` (alias `--use-cache`) rebuilds ALL
  processed files from the committed `data/raw/` cache with **no network**,
  and must reproduce the processed files **byte-identically, or
  tolerance-identically where justified** (floating-point CSVs: compare with
  an absolute tolerance, e.g. `1e-6`, and document the tolerance in the test;
  never claim byte-identity for a file that cannot be byte-identical).
- **SQLite is compared by content, not bytes** — dump/query both databases
  and compare rows; never compare `delays.sqlite` files byte-for-byte
  (SQLite files embed nondeterministic header/freelist bytes).
- **Tolerance-based comparison for forecast/baseline CSVs** — the naive
  baseline CSV (`naive_baseline.csv`) is compared with a numeric tolerance,
  not exact string equality.
- **Version-stamp test stamps a DIFFERENT version from the file's own** —
  the test operates on a tmp copy of `data_source.json` and stamps a version
  string different from the file's recorded version, asserting the stamp
  lands; it never rewrites `data/data_source.json` in place.
- Offline mode must not rewrite `data_source.json` (it records the fetch;
  a rebuild is not a fetch). If the pipeline writes it at all in offline
  mode, it must write identical content.

### 3.5 Synthetic fallback (verbatim parameters from brief §4)

If `/predictions` is unreachable or returns non-200 twice (after backoff),
the coder switches to a **labelled-synthetic** dataset — never silent, never
presented as real:

- **Seed:** 42. **Rows:** 1,200. **Schema (identical to the live frame):**
  `route` (8 subway routes), `stop_id`, `stop_name`, `direction_id`,
  `scheduled_time`, `predicted_time`, `delay_minutes`, `trip_id`,
  `fetched_at` (all 2026-12-07 morning EST).
- **Generation:** scheduled times on a 09:00–12:00 EST grid; per-route base
  delay drawn from a Normal(mean, sd) with route means Red +2.5, Orange +1.8,
  Blue +0.8, Green-B +3.5, Green-C +3.0, Green-D +2.2, Green-E +2.8,
  Mattapan +1.2 minutes (sd 3.0), clipped to [−5, +25]; 5% of rows get a
  +10–20 min disruption spike. Stop names: generic `"<Route> Station <n>"`
  with plausible Boston lat/lon jitter around 42.35, −71.06 (the station names
  themselves mark it synthetic).
- **Labelling (mandatory):** file `data/raw/mbta_predictions_synthetic.json`;
  `data_source.json` records `synthetic: true, seed: 42`; README, dashboard
  and notebook all carry a visible "SYNTHETIC — live MBTA feed unavailable"
  banner. Synthetic output goes to `data/raw/*_synthetic.json` and is
  git-ignored per the portfolio data-commit rule; it must never overwrite a
  live fetch.

## 4. File tree (exact — mirrors Day 29)

```
day-30-public-transportation-delay-analyzer/
├── README.md
├── requirements.txt
├── pyproject.toml
├── .gitignore
├── .pre-commit-config.yaml
├── LICENSE
├── research_brief.md
├── plan.md
├── checkpoint-stage1-researcher.md
├── checkpoint-stage2-planner.md
├── data/
│   ├── README.md
│   ├── data_source.json
│   ├── raw/
│   │   ├── mbta_predictions_snapshot_1.json
│   │   ├── mbta_predictions_snapshot_2.json
│   │   ├── mbta_predictions_snapshot_3.json
│   │   └── stops.json
│   └── processed/
│       ├── predictions.csv
│       ├── route_scorecard.csv
│       ├── stop_summary.csv
│       ├── hourly_summary.csv
│       ├── naive_baseline.csv
│       └── delays.sqlite
├── notebooks/
│   └── analysis.ipynb
├── src/
│   ├── __init__.py
│   ├── data_pipeline.py
│   ├── make_charts.py
│   ├── sql_queries.py
│   ├── app.py
│   └── requirements.txt
├── outputs/
│   ├── insights_summary.md
│   └── charts/
│       ├── 01_route_scorecard.png
│       ├── 02_delay_distribution.png
│       ├── 03_hourly_profile.png
│       └── 04_stop_map.png
├── screenshots/
│   └── dashboard.png
└── tests/
    ├── conftest.py
    ├── test_pipeline.py
    ├── test_make_charts.py
    ├── test_sql.py
    ├── test_smoke.py
    └── test_offline.py
```

Notes on the tree:

- `src/requirements.txt` is a scaffold artefact (mirrors the root
  `requirements.txt`); keep it, as on Day 29.
- Raw snapshot filenames are FIXED by this plan (§11.6); the synthetic file,
  if used, is `data/raw/mbta_predictions_synthetic.json` (git-ignored).
- `data/processed/delays.sqlite` holds the `predictions` table (the joined
  frame) plus a `route_scorecard` table written from the SQL query result.
- Exactly **4 charts** (§6). CI accepts 2+; this day ships 4.
- No extra files beyond this tree without a plan change. No `geo.py` /
  `hotspot.py` equivalents: stop-map logic lives in `make_charts.py`, SQL in
  `sql_queries.py`.

## 5. Per-file responsibilities and function signatures

All `src/` functions are fully type-annotated (mypy strict-by-default,
`disallow_untyped_defs = true`; test functions at least `-> None`, helpers
fully typed). `src/` is a package (`src/__init__.py`); mypy runs from inside
the day folder — `(cd <day> && python -m mypy src tests)` — never from inside
`src/`, never with `mypy_path = "src"` (AGENTS.md tooling note).

### 5.1 `src/data_pipeline.py` — fetch, join, clean, aggregate, persist

Owns the MBTA fetch, the prediction→schedule join, delay computation, all
aggregations, the SQLite write, the synthetic fallback, and offline rebuild.
CLI: `python src/data_pipeline.py [--offline | --use-cache] [--synthetic]`
(default = live fetch). `--offline`/`--use-cache` = rebuild from committed
`data/raw/` with no network (§3.4). `--synthetic` = force the labelled
synthetic fallback (for testing the fallback path only).

```python
ROUTES: list[str]  # ["Red", "Orange", "Blue", "Green-B", "Green-C", "Green-D", "Green-E", "Mattapan"]
BASE_URL: str  # "https://api-v3.mbta.com"
SNAPSHOT_INTERVAL_MINUTES: int  # 20

def fetch_predictions(session: requests.Session, routes: list[str], limit: int = 1000) -> list[dict]: ...
def fetch_routes(session: requests.Session) -> list[dict]: ...
def fetch_stops(session: requests.Session) -> list[dict]: ...
def parse_predictions(payload: dict, included: list[dict], fetched_at: str) -> pd.DataFrame: ...
def compute_delay(df: pd.DataFrame) -> pd.DataFrame: ...
def build_route_scorecard(df: pd.DataFrame) -> pd.DataFrame: ...
def build_stop_summary(df: pd.DataFrame, min_n: int = 5) -> pd.DataFrame: ...
def build_hourly_summary(df: pd.DataFrame) -> pd.DataFrame: ...
def build_naive_baseline(df: pd.DataFrame, min_n: int = 3) -> pd.DataFrame: ...
def generate_synthetic(seed: int = 42, n: int = 1200) -> pd.DataFrame: ...
def write_sqlite(df: pd.DataFrame, scorecard: pd.DataFrame, path: Path) -> None: ...
def write_data_source(path: Path, record: dict[str, Any]) -> None: ...
def main(argv: list[str] | None = None) -> int: ...
```

Rules: ≤ 1 request per 3 s; ≤ ~15 requests per fetch run; exponential backoff
(max 3 attempts); stop on 429; stop condition §3.2 (non-200 twice →
synthetic). Dedupe the 3 snapshots by prediction id. `compute_delay` uses
arrival if present else departure, on both predicted and scheduled sides.
`build_route_scorecard` implements §2.2 verbatim (on-time %, mean/median,
p90/p95, % late, % severely late, ±3 min sensitivity column, reliability
score). `build_stop_summary` carries `n` on every row and flags `low-n`
below `min_n`. `build_naive_baseline` returns route × scheduled-hour mean
delay with `n`, flagging cells with n < `min_n` as low-n.

### 5.2 `src/sql_queries.py` — SQL scorecard (roadmap SQL skill)

The route scorecard is produced by SQL over the SQLite `predictions` table
as well as in pandas; the two must agree (test asserts equality within
tolerance).

```python
ROUTE_SCORECARD_SQL: str  # one query: per-route n, on-time %, mean/median delay, p90, % late, % severely late
STOP_SUMMARY_SQL: str  # per-stop n, mean delay (for the stop table cross-check)

def route_scorecard(conn: sqlite3.Connection) -> pd.DataFrame: ...
def stop_summary(conn: sqlite3.Connection, min_n: int = 5) -> pd.DataFrame: ...
def build_database(predictions: pd.DataFrame, db_path: Path) -> sqlite3.Connection: ...
```

Note: p90 in SQLite has no built-in percentile — implement it in Python from
the per-route delay arrays returned by SQL, or via a SQL `ntile`-free
approximation documented in the module docstring. Do not add DuckDB as a
dependency (§11.2).

### 5.3 `src/make_charts.py` — the 4 charts (§6)

```python
def chart_route_scorecard(scorecard: pd.DataFrame, out: Path) -> Path: ...
def chart_delay_distribution(df: pd.DataFrame, out: Path) -> Path: ...
def chart_hourly_profile(hourly: pd.DataFrame, out: Path) -> Path: ...
def chart_stop_map(stop_summary: pd.DataFrame, out: Path) -> Path: ...
def make_all_charts(processed_dir: Path, charts_dir: Path) -> list[Path]: ...
```

All charts: matplotlib, labelled axes, units in minutes, title + source line
("MBTA V3 API, morning snapshot 2026-12-07"), legible at README width
(≥ 1000 px wide, no clipped labels). `make_all_charts` reads only
`data/processed/*.csv` and writes exactly the 4 files in §6.

### 5.4 `src/app.py` — Streamlit dashboard

Reads ONLY `data/processed/*.csv` (+ `delays.sqlite` for the SQL-backed
scorecard view) and `outputs/charts/*.png`; never calls the live API.
Sections, in order: (1) title + morning-sample banner + attribution (§2.4)
(+ synthetic banner if `data_source.json` says `synthetic: true`); (2) KPI
row (routes, predictions with computable delay, overall on-time %, overall
mean delay); (3) reliability scorecard table (ranked, with raw components —
never the score alone) + best-vs-worst gap callout; (4) route comparison
chart + delay-distribution chart; (5) worst-10 / best-10 stops tables with n
+ stop map; (6) time-of-day profile (hourly chart + table, coverage window
stated); (7) naive-baseline panel — labelled "Same-sample baseline, NOT a
forecast — no accuracy claim", route × hour table, low-n cells flagged;
(8) methodology + limitations footer (snapshot-only, morning window,
87%-join note from the probe is replaced by the measured join rate).
Route filter (multiselect, default all 8) and hour filter apply to the
tables/charts that support them. Must render without error on the smoke
gate (§7).

### 5.5 `src/__init__.py` — package marker

Empty (docstring only), as on Day 29. Makes `src.*` imports canonical for
mypy/pytest.

### 5.6 `tests/conftest.py` — sys.path bootstrap + fixtures

Adds the day folder to `sys.path` so `src.*` imports resolve when pytest
runs from the repo root too (Day 17 fix). Provides small seeded synthetic
fixtures (test-only, clearly labelled synthetic, never written to `data/`):
a ~40-row predictions frame spanning all 8 routes with known delays
(including early, on-time, late, severely-late, null-arrival, and
departure-only rows), plus a tmp `data_source.json` fixture. All fixtures
typed.

### 5.7 `tests/test_pipeline.py` — delay + aggregation correctness

Tests: `compute_delay` arrival-preferred / departure-fallback / null handling;
on-time window boundaries (−1.0 and +5.0 on time; −1.01 early; +5.01 late);
±3 min sensitivity column; reliability-score formula against a hand-computed
case; stop-summary `min_n` flagging; hourly binning; dedupe by prediction id;
synthetic generator determinism (seed 42 → identical frame twice) and route
means within tolerance of the brief's parameters.

### 5.8 `tests/test_make_charts.py` — charts exist and are real images

Tests: `make_all_charts` on fixture processed CSVs produces exactly the 4
files in §6, each a non-empty valid PNG (header check + size > 10 KB);
chart functions handle an empty/low-n input without crashing.

### 5.9 `tests/test_sql.py` — SQL scorecard agrees with pandas

Tests: `route_scorecard(conn)` equals `build_route_scorecard(df)` within
tolerance (on-time %, mean delay, p90, % late) on the fixture frame; SQL
runs against the committed `delays.sqlite` schema; stop-summary SQL returns
n per stop.

### 5.10 `tests/test_smoke.py` — README embeds, no secrets, provenance

Tests (mirror Day 29's smoke tests): README Visuals section embeds all 4
chart images (`outputs/charts/<name>`) AND `screenshots/dashboard.png`, and
those files exist; README + dashboard carry the MBTA attribution line and
the morning-sample label; `data/README.md` documents the endpoint, window,
and fetch record; no secrets anywhere in the day folder (same secret
patterns as Day 29: AWS keys, `sk-`, `ghp_`, `github_pat_`, `api_key = "..."`,
`password = "..."`, private-key headers) — excluding `.venv`, `__pycache__`.

### 5.11 `tests/test_offline.py` — offline reproducibility (Day 26 lessons)

Tests: `--offline` rebuild from committed `data/raw/` reproduces processed
CSVs byte-identically or tolerance-identically (tolerance documented in the
test; baseline CSV tolerance-based); SQLite compared **by content, not
bytes** (row-for-row query comparison); offline run does **not** clobber
`data_source.json` (hash before/after identical); the version-stamp test
stamps a **DIFFERENT version from the file's own** on a tmp copy and asserts
it lands.

### 5.12 `notebooks/analysis.ipynb` — narrative analysis

Runs top-to-bottom with `nbconvert --execute`, exit 0, 0 error cells.
Resolves the project root from the notebook file's own location (`_find_root()`
checking for `data/processed/predictions.csv`); never from `Path.cwd()` alone
(Day 1 lesson e). Contents: load processed frame → recompute the scorecard
from the CSV (independent check of the pipeline) → route comparison → stop
ranking → hourly profile → naive-baseline table → limitations + attribution.
Every finding quoted in `outputs/insights_summary.md` must be traceable to a
cell output.

### 5.13 `data/README.md` — provenance

Source, endpoints used, fetch date + snapshot times, window (2026-12-07
morning EST, ~09:00–12:00), row counts (measured), join rate (measured),
the NYC TLC rejection note (one paragraph, with the evidence: no route/stop/
scheduled time), the synthetic-fallback parameters, the size rule
(< 1 MB each / < 5 MB per folder), and the attribution line.

### 5.14 `data/data_source.json` — fetch record (written by the pipeline)

Fields: `source` ("MBTA V3 API"), `base_url`, `endpoints` (the two fetch
URLs), `access_date` ("2026-12-07"), `snapshot_times` (3 ISO timestamps,
America/New_York), `routes` (the 8 ids), `rows_fetched`, `rows_joined`,
`rows_deduped`, `rows_kept`, `join_rate_pct`, `synthetic` (bool), `seed`
(42 or null), `attribution`, `fetch` (mode, requests, retries, duration).
Row counts are MEASURED, never the brief's estimates.

### 5.15 `outputs/insights_summary.md` — findings

3+ findings + 1 actionable recommendation, every number verified against the
committed CSVs (optimizer/publisher re-check; never recompute from scratch).
Structure: headline (best/worst route + gap), finding 1 (route ranking),
finding 2 (worst stops), finding 3 (time-of-day pattern), finding 4 (naive
baseline, labelled as baseline), recommendation (one concrete rider action,
e.g. which route/hour to prefer), limitations (morning sample, snapshot-only,
no forecast), methods note (delay definition, on-time window, score formula).

### 5.16 `README.md` — day README

Title, problem, audience, setup (`python -m venv .venv`, `pip install -r
requirements.txt`), how to run the pipeline (live / `--offline` /
`--synthetic`), how to run the dashboard (`streamlit run src/app.py`),
**Visuals section embedding all 4 chart images** (at build time — the coder
writes the embeds, the smoke test asserts them) + the dashboard screenshot,
sample outputs (scorecard table excerpt), the attribution line, the
morning-sample label, limitations, and the coverage figure (30 — §7).

### 5.17 `requirements.txt` — pinned dependencies

Pinned `==` versions, verified in the build venv by the coder (target pins
below, taken from Day 29's verified pins — the coder confirms each in the
Day 30 venv and records the verified set; no new runtime dependency without
a plan change):

```
pandas==3.1.1
numpy==2.5.5
matplotlib==3.11.2
plotly==7.1.0
streamlit==1.67.0
requests==2.34.2
pytest==9.2.0
pytest-cov==7.1.0
jupyter==1.1.1
nbformat==5.11.1
```

No `duckdb`, no `gtfs-realtime-bindings`, no new runtime dependency.
Dev tools (ruff, black, mypy) are pinned once in the portfolio-root
`requirements-dev.txt`, shared by all days.

### 5.18 `pyproject.toml` — strict mypy + coverage threshold 30

Mirror Day 29's config verbatim: ruff line-length 88, target py312; black
line-length 88; pytest `testpaths = ["tests"]`; coverage `source = ["src"]`,
`show_missing = true`; mypy `python_version = "3.12"`,
`ignore_missing_imports = true`, `check_untyped_defs = true`,
`disallow_untyped_defs = true`, `warn_return_any = true`,
`warn_unused_ignores = true`, `show_error_codes = true`.
**Coverage threshold is 30** — stated identically (verbatim "30") in this
plan (§7/§8), the day README, and the test report. ONE measured figure,
pinned verbatim everywhere; CI enforces `--cov-fail-under=30`.

### 5.19 `.gitignore` — standard list (mirror Day 29)

```
__pycache__/
*.pyc
.pytest_cache/
.venv/
venv/
.env
*.key
*.log
.streamlit/secrets.toml
.ipynb_checkpoints/
# Synthetic fallback output is never committed; live data/raw/*.json IS committed
data/raw/*_synthetic.json
.coverage
.mypy_cache/
.ruff_cache/
```

Must NOT exclude `data/` (Day 1 lesson d). Diff `.gitignore` against this
list before sign-off.

### 5.20 `.pre-commit-config.yaml` — scaffold copy

Copied from the orchestrator scaffold (same content as the portfolio root):
ruff v0.17.4, black 26.10.1, local orchestrator-validate hook. Notebooks
excluded from the ruff hook (CI lints `src/` + `tests/` only).

## 6. Charts (exactly 4 — CI accepts 2+)

| # | File | Content |
|---|---|---|
| 1 | `outputs/charts/01_route_scorecard.png` | Horizontal bar chart of reliability score by route, ranked best → worst, annotated with on-time % and mean delay per bar |
| 2 | `outputs/charts/02_delay_distribution.png` | Delay distribution by route (one panel per route or grouped box/violin), delay in minutes, on-time window (−1…+5) shaded |
| 3 | `outputs/charts/03_hourly_profile.png` | Mean delay (line/bars) and on-time % by scheduled hour bin across the sampled morning window, coverage window labelled on the axis |
| 4 | `outputs/charts/04_stop_map.png` | GIS scatter map of stops (longitude × latitude) coloured/sized by mean delay, worst-10 stops labelled; Boston basemap context via coastline-free lat/lon axes with route colours |

All 4 are embedded in the day README Visuals section at build time (§5.16);
the smoke test asserts every embed (§5.10). Chart titles carry the morning
snapshot date; axes are labelled with units (minutes).

## 7. Quality gates (all must pass before the tester starts)

- **venv:** coder hands off with a working `.venv` with pinned deps
  installed (tester provisions nothing; a missing venv = "blocked: no venv").
- **Lint/format:** `black --check src tests` and `ruff check src tests`
  clean (line length 88).
- **Types:** `python -m mypy src tests` run from INSIDE the day folder,
  strict-by-default, every `src` function annotated, no errors.
- **Tests:** `pytest --cov=src --cov-fail-under=30` passes; coverage **≥ 30**
  (ONE measured figure, pinned verbatim everywhere — §5.18). Record the exact
  coverage number in the handoff and test report.
- **Notebook:** `nbconvert --execute notebooks/analysis.ipynb` exit 0,
  0 error cells.
- **Streamlit smoke (mandatory, tester gate):** `streamlit run src/app.py`
  on a **fresh port 8502+** (never 8501); HTTP 200 on `/` and on
  `/_stcore/health` with a clean server log; real full-page dashboard
  screenshot via tall-viewport capture to `screenshots/dashboard.png`;
  server killed; port verified free afterwards. Port, HTTP statuses and
  screenshot size recorded in `test_report.md`.
- **Orchestrator validate:** `orchestrator validate` **11/11**, run from
  INSIDE the day folder.
- **`tests/conftest.py` sys.path bootstrap** so pytest works from the repo
  root too (§5.6).
- **Manual validation:** one metric (e.g. one route's on-time % or mean
  delay) recomputed by hand from `data/processed/predictions.csv` and
  recorded in `test_report.md` with the exact numbers.
- **Frozen-tree check (publisher, immediately before pushing):** re-verify
  every file the READMEs reference exists on disk — charts, screenshots,
  CSVs — **INCLUDING `data/raw/`** (every file tests/pipeline/dashboard read:
  raw snapshots, `stops.json`, processed CSVs, SQLite, charts, screenshot).
  A missing asset blocks the push.

## 8. Success criteria checklist (from the roadmap — all must pass)

- [ ] Problem statement + audience written (README)
- [ ] Data provenance documented (data/README.md)
- [ ] 2+ labelled charts produced (this day: exactly 4, §6)
- [ ] 3 findings + 1 actionable recommendation (outputs/insights_summary.md)
- [ ] README with setup instructions, sample outputs, limitations
- [ ] No credentials in the repo; no huge files committed (raw < 1 MB each, < 5 MB per folder; synthetic git-ignored)
- [ ] One metric manually validated and recorded (test_report.md)
- [ ] Pipeline runs end-to-end from a clean checkout (`--offline` from committed raw)
- [ ] Notebook runs top-to-bottom without errors (nbconvert exit 0, 0 error cells)
- [ ] Reliability scorecard + route comparison delivered (route_scorecard.csv, dashboard §5.4)
- [ ] SQL scorecard produced and agreeing with pandas within tolerance (test_sql.py)
- [ ] GIS stop map delivered (chart 04)
- [ ] Naive baseline delivered, labelled as baseline not forecast (naive_baseline.csv + dashboard panel)
- [ ] Morning point-in-time sample labelled on README, dashboard, notebook, insights
- [ ] Coverage ≥ 30 (ONE figure, pinned verbatim everywhere)
- [ ] Streamlit smoke passed on a fresh port 8502+ with real screenshot (screenshots/dashboard.png)
- [ ] Orchestrator validate 11/11 from inside the day folder
- [ ] Frozen-tree check passed immediately before push, including data/raw/

## 9. Risks & mitigations

| Risk | Mitigation |
|---|---|
| Live API down / non-200 twice at fetch time | Labelled-synthetic fallback (§3.5, seed 42, 1,200 rows) with mandatory banner; never silent |
| Rate limit 20/min keyless | ≤ 1 req/3 s, ≤ ~15 requests/run, backoff max 3, stop on 429; 3 snapshots × 1–2 calls is far under the limit |
| Only ~09:00–12:00 EST coverage | Label as morning point-in-time sample everywhere; never claim full-day coverage |
| 87% schedule-join rate (probe) | Measure the real join rate; rows without a computable delay are excluded from on-time % denominators and the exclusion is counted in `data_source.json` |
| `filter[route_type]` HTTP 400 trap | Use `filter[route]=…` only (§3.2) |
| SQLite byte-comparison flake (Day 26) | Compare SQLite by content, not bytes (§3.4, §5.11) |
| CSV float-comparison flake (Day 26) | Tolerance-based comparison for processed/baseline CSVs (§3.4) |
| Version-stamp test clobbering the real record (Day 26) | Stamp a DIFFERENT version on a tmp copy; never rewrite `data/data_source.json` in place (§3.4, §5.11) |
| Notebook cwd trap (Day 1 lesson e) | `_find_root()` from the notebook file's location (§5.12) |
| Screenshot/port collision (Day 1 lessons b–c) | Fresh port 8502+, kill server, verify port free (§7) |
| Temptation to add an ML forecast | Forbidden (§2.1): naive baseline only, labelled, no accuracy claim |

## 10. Build order

1. Coder: venv + pinned deps → `src/data_pipeline.py` (live fetch, 3
   snapshots) → verify `data/raw/` + `data_source.json` → processed CSVs +
   SQLite.
2. `src/sql_queries.py` → SQL scorecard agrees with pandas.
3. `src/make_charts.py` → 4 charts → README Visuals embeds.
4. `notebooks/analysis.ipynb` → `outputs/insights_summary.md` (numbers from
   the committed CSVs only).
5. `src/app.py` → smoke gate (fresh port 8502+, real screenshot).
6. `tests/` (conftest bootstrap first) → black/ruff → mypy from inside the
   day folder → pytest with coverage ≥ 30 → nbconvert → orchestrator
   validate 11/11 → handoff to tester.
7. Tester → optimizer → publisher (frozen-tree check incl. `data/raw/`).

## 11. Plan vs brief — differences (plan wins)

1. **Reliability score FIXED.** The brief offered the weighted formula as a
   "candidate" with the alternative `score = on_time_pct` alone. This plan
   fixes the weighted formula (§2.2) as the scorecard score, with raw
   components always shown alongside it.
2. **SQL engine FIXED to SQLite.** The brief said "e.g. DuckDB/SQLite". This
   plan fixes SQLite (stdlib, no extra dependency); p90 is computed in
   Python from SQL-returned delay arrays (§5.2). No DuckDB dependency.
3. **Chart count FIXED to exactly 4.** The brief/CI require 2+; this plan
   fixes the 4 named charts in §6 (scorecard, distribution, hourly, stop
   map).
4. **Fetch plan FIXED to exactly 3 snapshots ~20 min apart**, dedupe by
   prediction id (§3.2). The brief "recommended" 3 snapshots; the plan makes
   it the fixed procedure.
5. **Naive baseline INCLUDED.** The brief said "if the planner wants" a
   forward-looking element. This plan includes it: `naive_baseline.csv`
   (route × hour mean delay) + a labelled dashboard panel, with no accuracy
   claim and low-n cells flagged (§2.3, §5.1).
6. **Raw filenames FIXED.** The brief named only the synthetic file. This
   plan fixes live raw names `mbta_predictions_snapshot_{1,2,3}.json` and
   `stops.json` (§4).
7. **GIS deliverable FIXED as chart 04** (stop lat/lon map of mean delay,
   worst-10 labelled). The brief said a map is "supported"; the plan makes
   it a named chart.
8. **No other differences.** Source, endpoints, rate limit, metric
   definitions, fallback seed/rows/route means, and attribution are copied
   verbatim from the brief and are NOT changed by this plan.
