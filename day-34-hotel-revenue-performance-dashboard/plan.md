# Day 34 — Hotel Revenue Performance Dashboard: Build Plan

**Status:** PLANNER COMPLETE — 2026-12-11.
**Source of truth:** `research_brief.md` (stage 1, verified 2026-12-11) + this
plan. **Rule:** if brief and plan disagree, the plan wins and the difference is
noted (§11). **No extra web searches** — the coder reuses the brief + this plan
only; the data source is verified, do not re-search it.
**Roadmap entry (verbatim, from brief header):** "Hotel Revenue Performance
Dashboard — Calculate occupancy, ADR, RevPAR, cancellations, channel mix, and
changes by day/week. GitHub deliverable: Hotel executive dashboard with KPI
definitions." Block skills: Power BI, operational KPIs, SQL, forecasting.
Suggested data: public hotel booking demand dataset; synthetic hotel operating
data.
**Descriptive operational KPIs ONLY — no causal claims, no ML model.** A
channel / segment / deposit type / lead-time bucket *associated with* higher
cancellations is not thereby shown to *cause* them; no cancellation-prediction
model is built (the dataset was created for that purpose — Day 34 is a KPI
dashboard). One labelled seasonal-naive benchmark is included (§2.6), capped
exactly as specified there. **The occupancy/RevPAR honesty rule (§2.2) governs
every chart, table, tile and sentence in the day folder.**

## 1. Problem

A revenue manager at two real hotels — a resort hotel in the Algarve (H1,
40,060 bookings) and a city hotel in Lisbon (H2, 79,330 bookings), arrivals
2015-07-01–2017-08-31, 119,390 bookings total — needs to see how occupied
room-nights, ADR, rooms-revenue proxy, cancellations and channel/market mix
move by day and week, and where demand leaks (cancellations, channel
dependence, weak weekdays) so pricing, channel and staffing decisions rest on
numbers, not gut feel. The catch this project must handle honestly: booking
data records rooms **sold**, never rooms **available** — there is no
room-inventory column and no total-rooms figure for either hotel in the data
or the paper, so true occupancy % and true RevPAR are **not observable**
(§2.2). The deliverable is therefore an executive dashboard whose headline is
what is observed (occupied room-nights, night-weighted ADR, revenue proxy,
cancellation rate, mix), plus a clearly labelled occupancy *index* and an
explicitly assumption-driven scenario occupancy/RevPAR — with a
KPI-definitions document that makes the distinction impossible to miss.

Questions the analysis / dashboard answers:

1. **How much demand did each hotel actually realise, and at what rate?**
   Daily/weekly/monthly occupied room-nights, night-weighted ADR and
   rooms-revenue proxy per hotel (night-date grain, §2.3), with the occupancy
   index (§2.2) showing each day/week against the hotel's own peak-period
   reference.
2. **How do KPIs change by day and week?** Week-over-week % change and 4-week
   rolling averages on weekly room-nights/ADR/revenue; weekday-vs-weekend
   profile; year-over-year only inside the Jul 2016–Aug 2017 overlap (§2.5).
3. **Where does demand leak?** Cancellation rate by arrival cohort (split
   Canceled vs No-Show), cancelled room-nights and their booked-rate value,
   and cancellation rate by channel, segment, deposit type and lead-time
   bucket — association only, slice n always printed.
4. **Which channels and segments carry the business?** Shares of bookings,
   occupied room-nights and revenue proxy by `distribution_channel` and by
   `market_segment` (both taxonomies, never merged), plus top origin
   countries.
5. **What would occupancy/RevPAR look like under a stated capacity
   assumption?** Scenario occupancy and scenario RevPAR for an explicit
   assumed-rooms input (dashboard slider + scenario table), labelled as
   assumption-driven everywhere, with impossible assumptions flagged (§2.2).
6. **How predictable is weekly demand from last year alone?** A labelled
   seasonal-naive (t−52) benchmark for weekly occupied room-nights per hotel,
   backtested on the final 52 complete weeks against a naive t−1 benchmark
   (MAE/MAPE) — a benchmark, not a forecasting model (§2.6).

## 2. Audience / decision-maker

- **Primary: a hotel revenue manager / general manager** reviewing weekly
  trading: room-nights and ADR trend, cancellation leakage, channel
  dependence, weak weekdays. The executive dashboard (§5.3) is the decision
  surface; `docs/kpi_definitions.md` is what makes every tile defensible.
- **Secondary: a data reader** checking that occupancy/RevPAR are not
  fabricated from booking data, and that ADR is night-weighted with the
  cleaning rule stated before results are seen.
- **Portfolio audience:** the project demonstrates operational-KPI
  definition under a real data limitation, SQL KPI queries with a pandas
  parity test (stdlib `sqlite3`), an honest Power BI mapping (star-schema
  CSVs + DAX definitions, no fabricated `.pbix`), and a capped forecasting
  benchmark.

### 2.1 What is NOT built (scope guardrails)

- **No observed occupancy % or RevPAR, anywhere.** No chart, tile, table,
  README sentence or notebook cell may present an occupancy % or RevPAR as
  measured from this data. Only the three labelled forms in §2.2 exist.
- **No causal claims.** Language is "associated with", "ran higher/lower
  among…", never "caused / drives / leads to" for channel, segment, deposit
  or lead-time effects on cancellations or ADR (§2.7 language rule + smoke
  grep).
- **No cancellation-prediction ML model, no pricing model, no forecast
  product.** The only forward-looking element is the labelled seasonal-naive
  benchmark (§2.6).
- **No currency symbol.** The paper does not state a currency; ADR/revenue
  are reported in "currency units as recorded" — never € or $ (§2.4).
- **No annual-total comparisons across 2015/2016/2017** (2015 = Jul–Dec,
  2017 = Jan–Aug). YoY only in the Jul 2016–Aug 2017 overlap (§2.5).
- **No `.pbix` claim.** Power BI cannot run in this repo/CI; the deliverable
  is the Streamlit dashboard + Power BI-ready pack (§2.8).
- **No synthetic primary data.** Real, legally clean, keyless data is
  verified (brief §1a); synthetic is fallback-only (§3.8).
- **No new runtime dependency.** SQL is stdlib `sqlite3`; no duckdb, no
  sqlalchemy, no scipy, no scikit-learn.

### 2.2 Occupancy and RevPAR — honesty core (CONFIRMED planner decisions)

Booking data records rooms sold, never rooms available; neither hotel's room
count is in the dataset or the paper (brief §2.1). Exactly three forms are
allowed, with these fixed definitions:

| Form | Fixed definition | Labelling rule |
|---|---|---|
| **(a) Occupied room-nights (observed — headline)** | Per hotel per night-date: count of Check-Out bookings covering that night (§2.3), all such bookings with `nights > 0` regardless of `adr` (a comp/zero-rate room is still occupied) | "occupied room-nights". This is the observed demand volume and the dashboard headline |
| **(b) Occupancy index (proxy — reference FIXED)** | `100 × occupied_room_nights(period) / (reference_daily × days_in_period)`, where **`reference_daily` = the hotel's 95th-percentile daily occupied room-nights over night-dates 2015-08-01–2017-08-31 inclusive** (numpy percentile, linear interpolation), computed per hotel and printed wherever the index appears. The reference window excludes the truncated edges (§2.3): night-dates before 2015-08-01 (pre-window arrivals missing) and after 2017-08-31 (departure tail). The index may exceed 100 on peak days — that is expected and stated | "occupancy index (95th-percentile day = 100)". Never "% occupancy", never bare "occupancy". No combined two-hotel index (references differ per hotel) |
| **(c) Scenario occupancy / scenario RevPAR (assumption-driven)** | For an explicit assumed room count `R` and a period of `D` days: scenario occupancy `= occupied_room_nights / (R × D)`; scenario RevPAR `= headline_revenue_proxy / (R × D)`. Note scenario RevPAR ≈ ADR × scenario occupancy but is not identical, because headline ADR's denominator excludes `adr ≤ 0` nights (§2.4) while occupied room-nights include them — both formulas are printed, the difference is explained, neither is silently forced to match | Every instance labelled "scenario — assumes R rooms (not in source data)". If `R` < max daily occupied room-nights in the selected period, scenario occupancy exceeds 100% on that day and the dashboard **must flag the assumption as impossible** for that hotel/period |

`docs/kpi_definitions.md` (§5.13) carries this table in substance, plus:
"true occupancy/RevPAR would require daily available-room inventory per hotel
(rooms in service, out-of-order rooms), which this dataset does not contain."

### 2.3 Time grains — two, kept separate (FIXED)

- **Night-date grain** (occupied room-nights, ADR, revenue proxy, occupancy
  index, scenario KPIs): expand each Check-Out booking over nights
  `[arrival_date, arrival_date + nights)`; each covered date gets 1 occupied
  room-night and (if ADR-eligible, §2.4) `adr` currency units of revenue
  proxy. Month-boundary stays are attributed to the nights actually stayed.
- **Arrival-cohort grain** (bookings, cancellations, lead time, channel/
  segment mix of demand, length of stay): group by arrival date/week/month.
  Cancellation rate by arrival cohort answers "of bookings due to arrive that
  week, how many never stayed?" No series mixes the two grains; every file,
  chart and tile names its grain. A cut by `reservation_status_date` is
  **not** built (scope cap; the cohort cut is the headline).
- **Weeks are ISO weeks (Monday start)** everywhere; weekly files carry
  `iso_year`, `iso_week`, `week_start` (Monday) and `is_partial_week`
  (True for the first week, starting Wed 2015-07-01, and the last, ending
  Thu 2017-08-31, and any week not fully inside the night-date/cohort
  window). Partial weeks are plotted flagged/hatched or excluded from
  WoW/rolling/forecast computations — never silently compared with full
  weeks.
- **Edge truncation:** night-dates `< 2015-08-01` are flagged
  `is_edge_truncated` (stays that began before 2015-07-01 are absent, so
  early-July room-nights undercount) and night-dates `> 2017-08-31` are
  flagged likewise (only the departure tail of late-August arrivals).
  Headline daily/weekly series and the §2.2(b) reference use
  2015-08-01–2017-08-31; the daily file still contains the edge rows,
  flagged, so nothing is hidden.
- `arrival_date` is constructed from `arrival_date_year` +
  `arrival_date_month` (English month name → month number via a fixed map,
  never sorted by name) + `arrival_date_day_of_month`, and validated:
  constructed date must be a real calendar date and its ISO week must be
  consistent with `arrival_date_week_number` within the documented
  convention; mismatches are counted in the cleaning audit, not silently
  dropped (coder reports the count; if > 0, the constructed date wins and
  the discrepancy is documented in `data/README.md`).

### 2.4 KPI definitions — exact formulas and grains (FIXED)

Notation: `nights = stays_in_weekend_nights + stays_in_week_nights`;
Check-Out ⇔ `is_canceled = 0` ⇔ `reservation_status = "Check-Out"`;
`is_canceled = 1` = Canceled (43,017 documented) + No-Show (1,207 documented).

**Pre-registered cleaning rules (confirmed before any results are seen —
brief §2.3 recommendation adopted verbatim, with counts always printed):**

| Rule | Headline treatment | Reporting |
|---|---|---|
| Check-Out, `nights = 0` | 0 occupied room-nights; excluded from every per-night denominator | Count in `cleaning_audit.csv`; still counted in booking counts |
| Check-Out, `nights > 0`, `adr ≤ 0` (documented min −6.38; zeros exist) | Room-night **counts as occupied**; excluded from headline ADR numerator **and** denominator and from headline revenue proxy | Count + share of occupied room-nights printed wherever ADR appears; sensitivity ADR including them (below) |
| Check-Out, `adr > 1000` (documented max 5,400, threshold fixed in advance) | **Stays in headline** ADR/revenue — no winsorising, no capping | Labelled sensitivity ADR excluding `adr > 1000` (numerator and denominator), with count |
| Cancelled / No-Show bookings | Zero occupied room-nights, zero revenue proxy | Their `Σ adr × nights` (nights > 0, adr > 0) reported separately as "cancelled room-night value at booked rate (proxy)" — booked value, not realised revenue |
| Exact duplicate rows | Kept (identical-looking rows can be legitimate separate bookings) | Exact-duplicate count reported in cleaning audit; never deduplicated |
| `NULL` strings in `country` (and dropped `agent`/`company`) | Parsed deliberately as the category `"NULL"`/not-applicable, never as float NaN | Category preserved in mix tables; counts in audit |
| Party-size outliers (adults max 55 etc.) | Kept | Noted in limitations; median party size reported alongside the mean-based KPI |

**KPI table (every KPI the dashboard/README/notebook may show):**

| KPI | Exact formula | Grain / population |
|---|---|---|
| Occupied room-nights | Count of Check-Out bookings covering the night-date (`nights > 0`, any `adr`) | Night-date × hotel (daily/weekly/monthly sums) |
| ADR-eligible room-nights | Occupied room-nights from Check-Out bookings with `adr > 0` | Night-date × hotel |
| Rooms-revenue proxy (headline) | `Σ adr` over ADR-eligible room-nights (= `Σ adr × nights` over eligible Check-Out bookings, attributed per night) | Night-date × hotel; rooms only — never "total revenue" |
| **ADR (headline)** | `headline_revenue_proxy / ADR-eligible room-nights` — night-weighted, never the plain mean of booking `adr` | Any slice; slice eligible-nights printed |
| ADR sensitivity (incl. invalid) | `Σ(adr × nights) / Σ nights` over all Check-Out bookings with `nights > 0` (incl. `adr ≤ 0`) | Hotel total + monthly |
| ADR sensitivity (excl. extreme) | Headline formula additionally excluding `adr > 1000` | Hotel total + monthly |
| Median booking ADR | Median of booking-level `adr`, Check-Out, `nights > 0`, `adr > 0` | Arrival cohort × hotel (robustness figure) |
| Occupancy index | §2.2(b) | Night-date period × hotel |
| Scenario occupancy / RevPAR | §2.2(c) | Selected period × hotel × assumed `R` |
| Bookings / arrivals | Count of bookings by arrival date | Arrival cohort × hotel |
| Cancellation rate | `mean(is_canceled)`; split: Canceled rate, No-Show rate via `reservation_status` | Arrival cohort × hotel (and slices below) |
| Cancelled room-nights | `Σ nights` over `is_canceled = 1` bookings | Arrival cohort × hotel |
| Cancelled value at booked rate (proxy) | `Σ adr × nights`, `is_canceled = 1`, `nights > 0`, `adr > 0` | Arrival cohort × hotel |
| Channel mix | Shares of (i) bookings, (ii) occupied room-nights generated by the cohort (`Σ nights`, Check-Out), (iii) headline revenue proxy (`Σ adr × nights`, eligible) by `distribution_channel`; same three shares by `market_segment` | Arrival cohort (full window + by year-of-arrival for 2016 vs Jul2016–Aug2017 overlap only if labelled); both taxonomies, never merged |
| Cancellation rate by slice | `mean(is_canceled)` within `distribution_channel` / `market_segment` / `deposit_type` / lead-time bucket (0–7, 8–30, 31–90, 91–180, 181+ days) / `customer_type`; slice `n` printed; slices with `n < 100` flagged `small_n` | Arrival cohort × hotel |
| Lead time | Median + IQR of `lead_time` (mean also shown, labelled skewed) | Arrival cohort × hotel, and by channel |
| Length of stay | Median + mean `nights`, Check-Out; weekend-night share `Σ stays_in_weekend_nights / Σ nights` | Arrival cohort × hotel |
| Guests per occupied room | `Σ (adults+children+babies) × nights / occupied room-nights`, Check-Out (party counted per night stayed) | Arrival cohort × hotel |
| Repeat-guest share; special requests / parking per booking | `mean(is_repeated_guest)`; `mean(total_of_special_requests)`; `mean(required_car_parking_spaces)` | Arrival cohort × hotel |
| Room-type change share | Share of Check-Out bookings with `assigned_room_type ≠ reserved_room_type` — labelled "room-type change", never "upgrade" (code ordering anonymised) | Arrival cohort × hotel |
| Top origin countries | Booking share and occupied-room-night share by `country`, top 10 + Other, deterministic tie-break (share desc, country asc) | Arrival cohort × hotel |
| Weekday profile | Mean daily occupied room-nights, ADR and occupancy index by weekday (Mon–Sun) over non-edge night-dates; weekend (Sat/Sun) vs weekday split | Night-date × hotel |
| WoW % change; 4-week rolling mean | On complete ISO weeks only: `100 × (x_t − x_{t−1}) / x_{t−1}` with base `x_{t−1}` printed; rolling mean over weeks `t−3…t` | Weekly night-grain × hotel |
| YoY % change | Same ISO week / calendar month vs prior year, **only** for Jul 2016–Aug 2017 overlap, base printed | Weekly/monthly × hotel |
| Seasonal-naive benchmark | §2.6 | Weekly occupied room-nights × hotel |

Combined two-hotel totals are allowed only for additive quantities (bookings,
occupied room-nights, revenue proxy) and night-weighted ADR / overall
cancellation rate; **no combined occupancy index and no combined scenario
occupancy** (different references/capacities). Every combined figure is
labelled "both hotels combined" and per-hotel figures always appear beside it.

### 2.5 Changes by day/week (roadmap requirement, FIXED)

- Daily series per hotel (night grain): occupied room-nights, ADR, revenue
  proxy, occupancy index. Daily cohort series: arrivals, cancellation rate
  with 7-day rolling mean (daily rate alone is noisy).
- Weekly series: same KPIs by ISO week; WoW % change + 4-week rolling
  average (complete weeks only, §2.3); weekday-vs-weekend split.
- YoY restricted to Jul 2016–Aug 2017 and labelled; seasonality statements
  carry "at most two observations of each calendar month" (README/dashboard
  limitations).
- Every % change prints its base (room-nights/bookings) so small-base swings
  are visible.

### 2.6 Forecasting — scope decision: INCLUDED, capped at the benchmark

The block skill is satisfied by exactly one labelled benchmark and nothing
more: **seasonal-naive forecast of weekly occupied room-nights per hotel,
`forecast(t) = actual(t − 52)`**, on complete ISO weeks, backtested over the
**final 52 complete weeks** of the window, reporting **MAE and MAPE**
(MAPE denominator = actual; actual > 0 for every complete week) for (a) the
seasonal-naive benchmark and (b) a naive `forecast(t) = actual(t − 1)`
reference. Labelled "seasonal-naive benchmark, not a forecasting model" on
every surface. No future-dated forecast is published, no drivers, no ML, no
prediction intervals. If the coder finds fewer than 104 complete weeks, the
backtest window shrinks to `complete_weeks − 52` and the actual window is
recorded — the t−52 definition does not change. (Window ≈113 weeks, so the
full 52-week backtest is expected.)

### 2.7 Hard rules (planner's additions — §11)

- **Honesty rule:** §2.2 labelling enforced by a smoke test grepping for
  bare "occupancy %" / "% occupancy" / unlabelled "RevPAR" outside the
  approved scenario/index phrasing and the negation/limitation sentences.
- **Association-language rule:** "caused", "causes", "drives cancellations",
  "effect of … on cancellations" must not appear except in a sentence that
  explicitly negates them; smoke test greps (§5.9).
- **Currency rule:** no €/$ symbol attached to ADR/revenue anywhere; the
  phrase "currency units as recorded" appears in README, dashboard,
  `docs/kpi_definitions.md` and chart source lines.
- **Grain rule:** every processed file, chart and dashboard section names
  its grain (night-date vs arrival cohort) in its title/header/README row.
- **Cleaning-transparency rule:** excluded `adr ≤ 0` / zero-night counts
  appear in `cleaning_audit.csv`, README, dashboard KPI-definitions section
  and insights — ADR is never shown without its eligible-nights base
  available on the same surface.

### 2.8 SQL and Power BI — honest mapping (FIXED)

- **SQL:** stdlib `sqlite3`, in-memory database built from the committed
  slim extract (§3). Queries live as named, versioned string constants in
  **`src/sql_queries.py`** (Day 31 precedent — roadmap lists SQL as a core
  skill, so the module is justified; loose `.sql` files are not used, §11).
  SQL is the **production path** for the aggregates in §5.2's query list;
  pandas recomputes the same aggregates independently in tests (parity test
  on a fixture, tolerance 1e-6) so the SQL is verified, not decorative. No
  `.sqlite` file is committed (size + determinism).
- **Power BI:** no `.pbix` is built or claimed. Deliverable = Streamlit
  executive dashboard + Power BI-ready pack: star-schema CSVs
  (`powerbi_fact_daily.csv` at day×hotel grain with `hotel_key`/`date_key`,
  `dim_hotel.csv`, `dim_channel.csv`, `dim_segment.csv` — §4) +
  `docs/power_bi_measures.md` with DAX measure definitions for every KPI in
  §2.4, including scenario occupancy/RevPAR with the assumed-rooms parameter
  explicit, mirroring §2.2. The README states plainly that the pack is
  import-ready and was not run in Power BI.

### 2.9 Attribution (required in README + dashboard + notebook + data/README)

"Data: Antonio, N., de Almeida, A. & Nunes, L. (2019). Hotel booking demand
datasets. *Data in Brief*, 22, 41–49. DOI 10.1016/j.dib.2018.11.126 (CC BY
4.0), via the TidyTuesday mirror (2020-02-11)." Plus: "Occupancy and RevPAR
are not observed in this dataset (no room inventory); occupancy index and
scenario figures are labelled as defined in `docs/kpi_definitions.md`. ADR
and revenue are in currency units as recorded (currency not stated in the
source)."

## 3. Data

### 3.1 Source decision — TidyTuesday mirror of Antonio, Almeida & Nunes (2019); synthetic NOT primary

Verified by the researcher 2026-12-11 (brief §1); copied here once, never
re-searched:

- **Primary fetch (canonical):**
  `https://raw.githubusercontent.com/rfordatascience/tidytuesday/main/data/2020/2020-02-11/hotels.csv`
  — HTTP 200, **16,855,599 bytes**, no account/key. One download; timeout
  ≥ 60 s; retry with backoff, max 3 attempts; then §3.8 fallback order.
- **Expected shape (coder asserts after fetch): 119,390 rows × 32 columns**
  = Resort Hotel 40,060 + City Hotel 79,330; arrivals 2015-07-01–2017-08-31.
  Anchors to assert/report: `is_canceled = 1` total 44,224 (Resort 11,122 /
  27.8%, City 33,102 / 41.7%, combined 37.0%); reservation_status Check-Out
  75,166 / Canceled 43,017 / No-Show 1,207. Any mismatch stops the build and
  is reported — never silently accepted.
- **Licence:** paper CC BY 4.0 (Antonio, de Almeida & Nunes 2019, *Data in
  Brief* 22:41–49, DOI 10.1016/j.dib.2018.11.126, PMC6297060); TidyTuesday
  repo CC0. Comply with the stricter: attribution in README, `data/README.md`,
  dashboard and notebook (§2.9). The slim extract is a redistributed subset
  of CC BY data — the citation travels with it.
- **Provenance fallback (only if primary fails):** Europe PMC supplementary
  zip `https://www.ebi.ac.uk/europepmc/webservices/rest/PMC6297060/supplementaryFiles`
  (HTTP 200, zip; contents/sizes unverified — coder would unzip, identify
  H1/H2, reconcile 40,060/79,330 before use). PMC direct `mmc*.zip` links are
  **not scriptable** (HTML proof-of-work interstitial) — never fetch them.
  No Kaggle (account-gated, unnecessary), no anonymous mirrors.
- **Columns:** the 32 verified in brief §1d. Quirks (brief §1e) are handled
  by §2.3–2.4: no-shows inside `is_canceled = 1`; `adr` range −6.38…5,400;
  zero-night bookings; currency unstated; `NULL` strings; cancelled-booking
  attributes are as-recorded-before-arrival; partial years/edge truncation;
  duplicates kept and counted.

### 3.2 Raw-data decision (FIXED — no orchestrator exemption)

Portfolio rule: committed data < 1,000,000 bytes/file and < 5,000,000 bytes
per `data/` total. Orchestrator `validate` walks `data/` **ignoring
`.gitignore`**, caps are 1,000,000 / 5,000,000 bytes, exemptions are named
per-day (4, 6, 28, 31, 32) — **none for Day 34, and none is requested.**
Design (brief §3 adopted):

1. Raw download → `data/raw/hotels.csv` (16,855,599 bytes). `.gitignore`
   lists that **exact path** (plus `data/raw/*_synthetic.json`) — never a
   broad `data/` or `data/raw/*` exclude. URL, byte size, SHA-256, row/
   column counts and fetch date recorded in `data/data_source.json`. If a
   re-fetch hash differs from the recorded hash, flag it; never silently
   accept changed upstream data.
2. The pipeline's first transform writes the **committed slim extract**
   (§3.3) — the offline source of truth — gzip-compressed, split by arrival
   year. All processed aggregates are computed **from the slim extract
   re-read from disk**, not from the raw frame, so live and offline builds
   are identical by construction.
3. **Delete `data/raw/hotels.csv` from the working tree before tester /
   `orchestrator validate`** (Day 33 pattern). Because validate ignores
   `.gitignore`, leaving the 16.9 MB raw file in `data/` fails validation
   even though git would never commit it. The file is re-fetchable by the
   documented one command; the recorded hash proves what was used.
   `data/README.md` documents the delete/re-fetch step so a clean checkout +
   `--offline` run works with no network and no raw file.

### 3.3 Slim extract — exact columns, sort, formatting (FIXED)

Files: `data/raw/bookings_slim_2015.csv.gz`, `bookings_slim_2016.csv.gz`,
`bookings_slim_2017.csv.gz` (split by arrival year). **Contingency:** if any
part measures ≥ 950,000 bytes, split that year by hotel instead
(`bookings_slim_<resort|city>_<year>.csv.gz`); offline discovery is by sorted
glob `bookings_slim_*.csv.gz`, never a hard-coded file list, and
`data_source.json` records the actual parts with sizes/hashes. Splitting is
the fix — never an exemption request.

Columns (28, in this order): `booking_id` (0-based original row index in
`hotels.csv` — audit/determinism key), `hotel`, `is_canceled`, `lead_time`,
`arrival_date` (constructed ISO `YYYY-MM-DD`, §2.3 — replaces the four
arrival pieces after validation), `stays_in_weekend_nights`,
`stays_in_week_nights`, `adults`, `children`, `babies`, `meal`, `country`,
`market_segment`, `distribution_channel`, `is_repeated_guest`,
`previous_cancellations`, `reserved_room_type`, `assigned_room_type`,
`booking_changes`, `deposit_type`, `days_in_waiting_list`, `customer_type`,
`adr`, `required_car_parking_spaces`, `total_of_special_requests`,
`reservation_status`, `reservation_status_date`.
Dropped vs raw: `arrival_date_year/month/week_number/day_of_month` (folded
into `arrival_date` after validation), `previous_bookings_not_canceled`,
`agent`, `company` (unused; `NULL`-string IDs). No rows dropped: slim row
count must equal 119,390 (asserted; per-year counts recorded).

Determinism (Day 33 CI lesson — deterministic sorts/tie-breaks everywhere):
rows sorted by (`hotel` asc, `arrival_date` asc, `booking_id` asc) within
each part; `adr` written `%.2f` (round-trip asserted within 0.005 — aggregates
are computed from the re-read slim values, so this is the canonical value);
integers as integers; `\n` line endings; gzip `mtime=0`, `compresslevel=9`,
empty stored filename. Re-running the slim step on the same raw file produces
byte-identical parts (test asserts on a fixture).

### 3.4 Committed data files and expected sizes (FIXED budget)

| File | Grain | Expected size |
|---|---|---|
| `data/raw/bookings_slim_2015.csv.gz` | booking (Jul–Dec arrivals) | ~200–450 KB |
| `data/raw/bookings_slim_2016.csv.gz` | booking (full year) | ~350–700 KB |
| `data/raw/bookings_slim_2017.csv.gz` | booking (Jan–Aug arrivals) | ~250–500 KB |
| `data/processed/kpi_summary.csv` | hotel (+ combined row) | < 5 KB |
| `data/processed/daily_night_kpis.csv` | hotel × night-date (~800 dates × 2) | < 250 KB |
| `data/processed/weekly_night_kpis.csv` | hotel × ISO week (~113 × 2) | < 60 KB |
| `data/processed/monthly_night_kpis.csv` | hotel × month (26 × 2) | < 20 KB |
| `data/processed/arrival_cohort_weekly.csv` | hotel × ISO arrival week | < 60 KB |
| `data/processed/cancellation_summary.csv` | hotel × slice dimension × slice value | < 30 KB |
| `data/processed/channel_segment_mix.csv` | hotel × taxonomy × category | < 20 KB |
| `data/processed/weekday_profile.csv` | hotel × weekday (7 × 2) | < 5 KB |
| `data/processed/lead_time_los_summary.csv` | hotel (+ channel rows) | < 10 KB |
| `data/processed/cleaning_audit.csv` | check × hotel | < 10 KB |
| `data/processed/forecast_benchmark.csv` | hotel × backtest week (52 × 2) + summary rows | < 30 KB |
| `data/processed/powerbi_fact_daily.csv` | day × hotel with keys | < 250 KB |
| `data/processed/dim_hotel.csv` / `dim_channel.csv` / `dim_segment.csv` | dimension rows | < 5 KB total |
| `data/data_source.json`, `data/README.md` | — | < 30 KB |

Budget: every file < 1,000,000 bytes; **`data/` total < 5,000,000 bytes with
the raw file deleted**, expected ≈ 1.5–2.5 MB. Coder measures and records
actual sizes in the handoff; estimates above are not reported as results.
Slim sizes are estimates (brief §3) — if a part breaches 950,000 bytes, apply
the §3.3 hotel×year split. `powerbi_fact_daily.csv` is generated from the
same frame as `daily_night_kpis.csv` (keys added); a test asserts their
occupied-room-night and revenue totals agree, so the pack cannot drift.

Processed-CSV formatting (all files): sorted by their grain keys with
explicit tie-breaks (hotel asc, date/week asc, category asc; top-N tables
value desc then name asc); `index=False`; `\n` endings; ISO dates; counts as
integers; ADR/revenue 2 dp; rates stored as proportions 0–1 at 6 dp (display
% is a presentation choice); index/WoW/YoY % at 2 dp; no timestamps or run
metadata inside processed CSVs.

### 3.5 Data rules

- `.gitignore` must NOT exclude `data/` itself (Day 1 lesson d) — only the
  exact raw path and synthetic pattern (§5.17).
- `data/data_source.json` is the fetch record (§5.12), written by the live/
  synthetic fetch only — **offline rebuilds must not clobber it** (§3.6).
- No credentials anywhere; no API key is used or may appear.
- Anchors (§3.1) asserted on live fetch; failure = stop and report, not
  silent continuation.

### 3.6 Offline reproducibility (byte-identical design)

`python src/data_pipeline.py --offline` (alias `--use-cache`) rebuilds **all**
processed files from the committed `data/raw/bookings_slim_*.csv.gz` with no
network and no raw file, and must reproduce them **byte-identically**
(deterministic sorts/tie-breaks §3.3–3.4, gzip `mtime=0`, fixed float
formatting, no timestamps in outputs, SQL `ORDER BY` on every query,
percentile/rolling computations on explicitly sorted frames). Offline mode
does not rewrite `data_source.json` (a rebuild is not a fetch) and does not
touch the slim parts. The offline test hashes processed files before/after
an offline run into a tmp output dir and asserts byte-identity; the
version-stamp test stamps a **different** version from the file's own on a
tmp copy of `data_source.json` (Day 26 lesson) and never rewrites the real
record in place. Charts/dashboard read only processed CSVs, so they are
offline-safe by construction; PNG byte-identity is not claimed.

### 3.7 Synthetic fallback (only if live fetch fails after 3 retries)

Labelled synthetic, **seed 42**, same slim schema (§3.3) so the identical
pipeline runs; parameters from brief §4: two hotels, arrivals
2015-07-01–2017-08-31, ~40k/80k bookings, seasonal arrival intensity (resort
summer peak, city flatter), lead time log-normal-ish (median ≈ 60–75 days,
clipped 0–737), nights 0–14 with weekend/week split by arrival weekday,
channel/segment mix roughly matching documented shares, cancellation
probability varying by hotel/channel/lead time landing near 28%/42%, `adr`
log-normal around 75/100 median by hotel with seasonal lift, a handful of
injected `adr ≤ 0` and one extreme value so cleaning rules are exercised.
Rules: output to `data/raw/bookings_synthetic.json` (git-ignored pattern
`*_synthetic.json`); `data_source.json` records `synthetic: true, seed: 42`;
**synthetic mode must never clobber live data** — `--synthetic` refuses to
overwrite processed outputs if `data_source.json` exists with
`synthetic: false`, unless an explicit tmp `--output-dir` is given (tests use
tmp); every chart/README/dashboard surface then carries "SYNTHETIC —
illustrative only". Fallback order: primary URL (3 attempts) → Europe PMC
route (§3.1, reconcile counts) → synthetic. **Not expected to be used.**

## 4. File tree (exact — mirrors Day 33, plus `src/sql_queries.py`, `tests/test_sql.py`, `docs/`)

```
day-34-hotel-revenue-performance-dashboard/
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
├── docs/
│   ├── kpi_definitions.md
│   └── power_bi_measures.md
├── data/
│   ├── README.md
│   ├── data_source.json
│   ├── raw/
│   │   ├── bookings_slim_2015.csv.gz
│   │   ├── bookings_slim_2016.csv.gz
│   │   ├── bookings_slim_2017.csv.gz
│   │   ├── hotels.csv                  (git-ignored exact path; DELETED before validate, §3.2)
│   │   └── bookings_synthetic.json     (git-ignored; only if §3.7 fallback used)
│   └── processed/
│       ├── kpi_summary.csv
│       ├── daily_night_kpis.csv
│       ├── weekly_night_kpis.csv
│       ├── monthly_night_kpis.csv
│       ├── arrival_cohort_weekly.csv
│       ├── cancellation_summary.csv
│       ├── channel_segment_mix.csv
│       ├── weekday_profile.csv
│       ├── lead_time_los_summary.csv
│       ├── cleaning_audit.csv
│       ├── forecast_benchmark.csv
│       ├── powerbi_fact_daily.csv
│       ├── dim_hotel.csv
│       ├── dim_channel.csv
│       └── dim_segment.csv
├── notebooks/
│   └── analysis.ipynb
├── src/
│   ├── __init__.py
│   ├── data_pipeline.py
│   ├── sql_queries.py
│   ├── make_charts.py
│   ├── app.py
│   └── requirements.txt
├── outputs/
│   ├── insights_summary.md
│   └── charts/
│       ├── 01_executive_kpi_trend.png
│       ├── 02_cancellation_leakage.png
│       ├── 03_channel_segment_mix.png
│       ├── 04_weekday_profile.png
│       └── 05_forecast_benchmark.png
├── screenshots/
│   └── dashboard.png
└── tests/
    ├── conftest.py
    ├── test_pipeline.py
    ├── test_sql.py
    ├── test_make_charts.py
    ├── test_smoke.py
    └── test_offline.py
```

Notes on the tree:

- `src/requirements.txt` is a scaffold artefact (mirrors root
  `requirements.txt`); keep it, as on Day 31/32/33.
- `src/sql_queries.py` + `tests/test_sql.py` are justified by the roadmap SQL
  skill (Day 31 precedent); `docs/` holds the two roadmap-named definition
  deliverables. No other extra files without a plan change — no loose `.sql`
  files, no `.pbix`, no committed `.sqlite`.
- Exactly **5 charts** (§6). CI accepts 2+; this day ships 5.
- Slim-part contingency (§3.3) may replace a year part with two hotel×year
  parts; that is the only permitted tree variation, recorded in
  `data_source.json` and the coder handoff.
- Later-stage files (`checkpoint-stage3…6`, `test_report.md`,
  `publisher_handoff.md`) are added by their roles, as on Day 33.

## 5. Per-file responsibilities and function signatures

All `src/` functions fully type-annotated (mypy strict-by-default,
`disallow_untyped_defs = true`; test functions at least `-> None`, helpers
fully typed). `src/` is a package; mypy runs from inside the day folder —
`(cd <day> && python -m mypy src tests)` — never from inside `src/`, never
with `mypy_path = "src"` (AGENTS.md tooling note).

### 5.1 `src/data_pipeline.py` — fetch, slim, clean, aggregate, persist

Owns the download, anchor assertions, slim-extract write/read, cleaning
audit, night expansion, pandas KPI aggregates, Power BI pack, synthetic
fallback and offline rebuild. SQL-produced aggregates come from
`src/sql_queries.py` (§5.2); the pipeline writes all processed CSVs.
CLI: `python src/data_pipeline.py [--offline | --use-cache] [--synthetic]
[--output-dir PATH]` (default = live download → slim → aggregates;
`--offline` = rebuild processed from committed slim parts, no network, no
`data_source.json` rewrite; `--synthetic` = §3.7 guardrails).

```python
SOURCE_URL: str        # TidyTuesday hotels.csv (brief §1a, §3.1)
EXPECTED_ROWS: int     # 119_390; EXPECTED_COLS: int = 32
EXPECTED_BY_HOTEL: dict[str, int]   # {"Resort Hotel": 40_060, "City Hotel": 79_330}
TIMEOUT_SECONDS: int   # 60
MAX_ATTEMPTS: int      # 3
SLIM_COLUMNS: tuple[str, ...]       # §3.3, 28 columns in order
ADR_EXTREME_THRESHOLD: float        # 1000.0 (§2.4, fixed in advance)
REFERENCE_START: str   # "2015-08-01"  (§2.2b reference window)
REFERENCE_END: str     # "2017-08-31"
EDGE_START: str        # "2015-08-01"  (night-dates before = edge-truncated)
LEAD_TIME_BUCKETS: tuple[tuple[int, int | None, str], ...]  # §2.4 buckets

def download_raw(url: str, dest: Path) -> Path: ...        # 3 attempts, backoff, timeout
def load_raw(path: Path) -> pd.DataFrame: ...              # NULL strings kept as category; dtypes explicit
def construct_arrival_date(frame: pd.DataFrame) -> pd.DataFrame: ...  # month-name map; validate vs week number; count mismatches
def assert_anchors(frame: pd.DataFrame) -> dict[str, int]: ...        # §3.1 counts; raise on mismatch
def build_slim(frame: pd.DataFrame) -> pd.DataFrame: ...   # §3.3 columns/sort/booking_id
def write_slim_parts(slim: pd.DataFrame, raw_dir: Path) -> list[Path]: ...  # gzip mtime=0; hotel×year split if >=950_000 B
def read_slim_parts(raw_dir: Path) -> pd.DataFrame: ...    # sorted glob; concat; sort §3.3
def cleaning_audit(slim: pd.DataFrame) -> pd.DataFrame: ...  # §2.4 counts per hotel + combined
def expand_nights(slim: pd.DataFrame) -> pd.DataFrame: ...   # Check-Out only; one row per occupied room-night; adr_eligible flag
def occupancy_reference(daily: pd.DataFrame) -> dict[str, float]: ...  # §2.2b 95th pct per hotel, reference window
def build_kpi_summary(slim: pd.DataFrame, daily: pd.DataFrame) -> pd.DataFrame: ...
def build_monthly_kpis(daily: pd.DataFrame) -> pd.DataFrame: ...       # + YoY in overlap only
def build_arrival_cohort_weekly(slim: pd.DataFrame) -> pd.DataFrame: ...  # bookings, canc. rate split, cancelled RN/value
def build_weekday_profile(daily: pd.DataFrame) -> pd.DataFrame: ...
def build_lead_time_los(slim: pd.DataFrame) -> pd.DataFrame: ...
def seasonal_naive_benchmark(weekly: pd.DataFrame) -> pd.DataFrame: ...  # §2.6 t-52 vs t-1, MAE/MAPE
def build_powerbi_pack(daily: pd.DataFrame, slim: pd.DataFrame, out_dir: Path) -> list[Path]: ...
def generate_synthetic(seed: int = 42) -> pd.DataFrame: ...  # §3.7, slim schema
def write_data_source(path: Path, record: dict[str, Any]) -> None: ...
def write_processed(frame: pd.DataFrame, path: Path) -> Path: ...  # §3.4 formatting/sort contract
def main(argv: list[str] | None = None) -> int: ...
```

Rules: aggregates computed from the slim frame re-read from disk (§3.2);
every groupby/sort has explicit keys and tie-breaks; no function emits an
unlabelled occupancy/RevPAR column (column names are `occupancy_index`,
`scenario_occupancy`, `scenario_revpar` only).

### 5.2 `src/sql_queries.py` — SQL KPI queries (production path) + parity surface

Builds an in-memory SQLite DB from the slim frame (table `bookings`, plus a
`night_offsets` table 0…max_nights−1 for night expansion in SQL) and runs
named queries. Every query has explicit `ORDER BY` (determinism). Queries:

| # | Constant | Produces |
|---|---|---|
| Q1 | `DAILY_NIGHT_KPIS_SQL` | `daily_night_kpis.csv` core: hotel × night-date occupied room-nights, eligible nights, revenue proxy, ADR (night expansion via `night_offsets` join on Check-Out bookings) |
| Q2 | `WEEKLY_NIGHT_KPIS_SQL` | `weekly_night_kpis.csv`: ISO-week sums + ADR + WoW % change (`LAG()`) + 4-week rolling mean (`AVG() OVER (… ROWS BETWEEN 3 PRECEDING AND CURRENT ROW)`), complete weeks flagged |
| Q3 | `CANCELLATION_BY_HOTEL_SQL` | Cancellation / Canceled / No-Show rates + cancelled room-nights/value by hotel (arrival cohort) |
| Q4 | `CANCELLATION_BY_SLICE_SQL` | `cancellation_summary.csv` rows by channel / segment / deposit / lead-time bucket / customer type, with `n` and `small_n` flag (parameterised dimension via a `UNION ALL` over the five dimensions — dimension values never string-interpolated from user input) |
| Q5 | `CHANNEL_SEGMENT_MIX_SQL` | `channel_segment_mix.csv`: booking / room-night / revenue shares for both taxonomies |
| Q6 | `TOP_COUNTRIES_SQL` | Top-10 + Other origin countries per hotel (share desc, country asc tie-break) — rows land in `channel_segment_mix.csv` under taxonomy `country` (their one home) |
| Q7 | `WEEKDAY_PROFILE_SQL` | Weekday means cross-check for `weekday_profile.csv` (parity surface; pandas writes the file) |
| Q8 | `ADR_SENSITIVITY_SQL` | Headline / incl-invalid / excl-extreme ADR per hotel (parity surface for `kpi_summary.csv`) |

```python
def build_sqlite(slim: pd.DataFrame) -> sqlite3.Connection: ...   # in-memory; bookings + night_offsets
def run_query(conn: sqlite3.Connection, sql: str, params: tuple[Any, ...] = ()) -> pd.DataFrame: ...
def daily_night_kpis(conn: sqlite3.Connection) -> pd.DataFrame: ...       # Q1 (+ index/edge flags added in pipeline)
def weekly_night_kpis(conn: sqlite3.Connection) -> pd.DataFrame: ...      # Q2
def cancellation_summary(conn: sqlite3.Connection) -> pd.DataFrame: ...    # Q3 + Q4
def channel_segment_mix(conn: sqlite3.Connection) -> pd.DataFrame: ...     # Q5 + Q6
```

Parity: `tests/test_sql.py` recomputes Q1–Q6 aggregates in pandas on a small
hand-built fixture and asserts agreement within 1e-6 (counts exact). The
pipeline additionally asserts SQL daily totals equal pandas `expand_nights`
totals on the full data before writing — a mismatch stops the build.

### 5.3 `src/app.py` — Streamlit executive dashboard

Reads ONLY `data/processed/*.csv`, `data/data_source.json` and
`outputs/charts/*.png`; never fetches. Sections in order:
(1) title + attribution (§2.9) + honesty banner ("occupancy/RevPAR not
observed — index and scenario figures labelled") (+ SYNTHETIC banner if
`data_source.json` says so);
(2) filters: hotel selector (Resort / City / both-combined where allowed),
date-range over night-dates (default 2015-08-01–2017-08-31);
(3) KPI tiles for the selection: occupied room-nights, ADR (with eligible
nights + excluded `adr ≤ 0` count), revenue proxy, cancellation rate
(arrival cohort in range, labelled), occupancy index vs printed reference;
(4) trend section: chart 01 + weekly table with WoW % and 4-week rolling;
(5) cancellation leakage: chart 02 + slice table (channel/segment/deposit/
lead-time, n printed, association wording);
(6) channel/segment mix: chart 03 + mix table (both taxonomies);
(7) weekday profile: chart 04;
(8) **scenario section:** assumed-rooms slider per hotel (range 10–1000,
step 10, default = reference_daily rounded up to nearest 10, labelled
"illustrative starting point — not the hotel's actual size"), scenario
occupancy + scenario RevPAR for the selection with §2.2(c) formulas printed,
impossible-assumption flag when assumed rooms < max daily occupied
room-nights in selection;
(9) forecast benchmark: chart 05 + MAE/MAPE table, "benchmark, not a model";
(10) KPI definitions section (condensed §2.2/§2.4 table + link to
`docs/kpi_definitions.md`), SQL + Power BI pack note (§2.8, no `.pbix`
claim), cleaning-audit counts;
(11) methodology + limitations footer (grains, cleaning rules, partial
years, currency unstated, association-not-causation, seasonality n≤2).
Must render without error on the smoke gate (§7); slider/filter interactions
must not crash on empty selections (guard + message).

### 5.4 `src/__init__.py` — package marker
Empty (docstring only), as on Day 31/32/33.

### 5.5 `src/make_charts.py` — the 5 charts (§6)
```python
def chart_executive_kpi_trend(weekly: pd.DataFrame, out: Path) -> Path: ...
def chart_cancellation_leakage(cohort_weekly: pd.DataFrame, slices: pd.DataFrame, out: Path) -> Path: ...
def chart_channel_segment_mix(mix: pd.DataFrame, out: Path) -> Path: ...
def chart_weekday_profile(profile: pd.DataFrame, out: Path) -> Path: ...
def chart_forecast_benchmark(benchmark: pd.DataFrame, out: Path) -> Path: ...
def make_all_charts(processed_dir: Path, charts_dir: Path) -> list[Path]: ...
```
Matplotlib only; reads only processed CSVs; writes exactly the 5 files in §6;
every chart: title naming grain + window, labelled axes with units
(room-nights, currency units as recorded, %), source line (§2.9 short form),
legible at README width (≥1000 px, no clipped labels), partial/edge weeks
flagged where plotted, no unlabelled occupancy/RevPAR, no causal wording.

### 5.6 `tests/conftest.py` — sys.path bootstrap + fixtures
Adds day folder to `sys.path` (pytest from repo root works). Typed fixtures,
test-only, never written to `data/`: a hand-built slim-schema booking frame
(~30 rows: both hotels; Check-Out/Canceled/No-Show; `adr ≤ 0`, zero-night and
`adr = 5400` cases; month-boundary stay; `NULL` country; known hand-computed
occupied room-nights/ADR/cancellation values), a weekly frame with known
t−52 benchmark errors, tmp `data_source.json` fixture.

### 5.7 `tests/test_pipeline.py` — cleaning + KPI correctness
Arrival-date construction (month names, leap/invalid handling, week-number
mismatch counting); anchor assertion raises on wrong counts; slim column
order/sort/`booking_id`; gzip determinism (same frame → identical bytes,
`mtime=0`); night expansion across month boundary; ADR headline vs
incl-invalid vs excl-extreme on hand-computed fixture (5400 stays in
headline; `adr ≤ 0` room-night occupied but ADR-excluded; zero-night
excluded); occupancy reference = 95th percentile over reference window only
(edge rows excluded); index formula; scenario occupancy/RevPAR formulas +
impossible-assumption condition; cancellation split Canceled vs No-Show;
channel mix shares sum to 1 per taxonomy/hotel (tolerance); guests-per-room
night-weighted formula; seasonal-naive MAE/MAPE hand-computed; synthetic
determinism (seed 42 twice → identical) + schema + injected invalid ADR
present; synthetic guard refuses to clobber live record.

### 5.8 `tests/test_sql.py` — SQL/pandas parity
Q1–Q6 on the conftest fixture vs independent pandas computation: counts
exact, floats within 1e-6; WoW `LAG()` and rolling-window values
hand-checked on a small weekly fixture; top-countries tie-break
deterministic; every query result ordering stable across two runs.

### 5.9 `tests/test_make_charts.py` + `tests/test_smoke.py`
Charts: `make_all_charts` on fixture processed CSVs produces exactly the 5
files, each valid PNG > 10 KB; empty/low-n input handled without crash.
Smoke (mirror Day 31/32/33): README Visuals embeds all 5 charts +
`screenshots/dashboard.png`, files exist; README/dashboard/docs carry
attribution (§2.9), honesty banner, currency phrase, grain labels;
**honesty grep:** bare "% occupancy" / "occupancy %" / unlabelled "RevPAR"
absent outside approved phrasing/negations; **causal grep:** §2.7 phrases
absent outside negation; both greps scoped to shipped surfaces (README,
`docs/`, `outputs/`, `src/app.py`, notebook) — `plan.md`,
`research_brief.md` and checkpoints discuss the rules and are excluded; `docs/kpi_definitions.md` contains §2.2 table
substance + cleaning rules; `docs/power_bi_measures.md` contains DAX for
scenario measures with assumed-rooms parameter and the no-`.pbix` statement;
no secrets (Day 31/32/33 patterns, excluding `.venv`/`__pycache__`);
data-size guard: every file under `data/` < 1,000,000 bytes and total
< 5,000,000 (raw `hotels.csv` absent — this test fails if the coder forgets
§3.2 step 3).

### 5.10 `tests/test_offline.py` — offline reproducibility
`--offline` rebuild into tmp dir from committed slim parts reproduces
processed CSVs **byte-identically** (hash compare); offline run does not
clobber `data_source.json`; version-stamp test stamps a DIFFERENT version on
a tmp copy and asserts it lands.

### 5.11 `notebooks/analysis.ipynb` — narrative analysis
Runs top-to-bottom, `nbconvert --execute` exit 0, 0 error cells. Resolves
root from the notebook file's own location (`_find_root()` checking for
`data/processed/kpi_summary.csv`), never `Path.cwd()` alone (Day 1 lesson e).
Contents: load slim parts + processed → anchor check (119,390; 37.0%
cancellations) → cleaning audit read → headline KPIs per hotel (independent
recompute of one ADR + one cancellation rate from slim) → weekly trend/WoW →
cancellation slices → channel/segment mix → weekday profile → scenario
illustration at stated assumed rooms → seasonal-naive benchmark read →
limitations + attribution. Every number in `outputs/insights_summary.md`
traceable to a cell output or processed CSV.

### 5.12 `data/README.md` + `data/data_source.json` — provenance
`data/README.md`: source + URL, licence/attribution, fetch date, raw size +
SHA-256, shape/anchors, slim design (§3.3 columns dropped and why, parts +
sizes), raw-delete/re-fetch step (§3.2), grains, cleaning rules with counts,
edge truncation, currency limitation, synthetic-fallback parameters,
offline-rebuild contract. `data/data_source.json` fields: `source`,
`source_url`, `access_date`, `raw_bytes`, `raw_sha256`, `rows`, `columns`,
`rows_by_hotel`, `arrival_window`, `anchors` (cancellation/status counts),
`slim_parts` (name, bytes, sha256, rows each), `slim_columns`,
`dropped_columns`, `cleaning_counts` (adr≤0, zero-night, adr>1000,
duplicates, week mismatches), `occupancy_reference_daily` per hotel +
reference window, `raw_data_decision` (§3.2 summary), `synthetic` (bool),
`seed` (42 or null), `fallback_route` (`live`/`europepmc`/`synthetic`),
`attribution`, `fetch` (mode, attempts, duration). Measured values only,
never brief estimates.

### 5.13 `docs/kpi_definitions.md` + `docs/power_bi_measures.md`
`kpi_definitions.md`: the roadmap deliverable — §2.2 table in substance,
every §2.4 KPI with formula/grain/population, cleaning rules with measured
counts, grains diagram in words, what true occupancy/RevPAR would require,
currency note. `power_bi_measures.md`: star-schema description (fact/dims,
keys, grains), import steps, DAX measure per KPI (occupied room-nights,
ADR, revenue proxy, cancellation rate, occupancy index with reference as a
measure constant per hotel, scenario occupancy/RevPAR with assumed-rooms
what-if parameter), explicit "not run in Power BI; no .pbix" statement.

### 5.14 `outputs/insights_summary.md` — findings
3+ findings + 1 actionable recommendation, every number verified against
committed CSVs. Structure: headline (per-hotel room-nights/ADR/cancellation
with bases), finding 1 (trend/seasonality/WoW + weekday profile), finding 2
(cancellation leakage: cohort rate, cancelled room-nights/value, slice
associations with n), finding 3 (channel/segment mix + dependence),
finding 4 (scenario illustration + benchmark error), recommendation (one
concrete revenue-management action the numbers support, association-framed),
limitations (§2.7 + brief §1e), methods note (grains, cleaning, index
reference). No causal wording; no unlabelled occupancy/RevPAR.

### 5.15 `README.md` — day README
Title, problem, audience, setup (venv + pinned install), run pipeline
(live/`--offline`/`--synthetic`), run dashboard, **Visuals embedding all 5
charts + dashboard screenshot**, sample KPI table (per hotel, with bases),
KPI-definitions summary + link to `docs/kpi_definitions.md`, SQL + Power BI
pack note (§2.8), attribution (§2.9), honesty/currency/grain wording,
limitations, coverage threshold statement (§7 — threshold only; the ONE
measured coverage figure is pinned by coder/tester verbatim everywhere once
measured, not invented here). **Sector label for the root README row:
"Hospitality & Revenue Management".**

### 5.16 `requirements.txt` — pinned dependencies
Mirror Day 33's verified pins; coder confirms each in the Day 34 venv and
records the verified set; no new runtime dependency without a plan change:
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
SQL is stdlib `sqlite3` — no pin. No duckdb/scipy/scikit-learn. Dev tools
(ruff, black, mypy) pinned once in portfolio-root `requirements-dev.txt`.

### 5.17 `pyproject.toml` + `.gitignore` + `.pre-commit-config.yaml`
`pyproject.toml` mirrors Day 33 verbatim: ruff line-length 88 target py312;
black 88; pytest `testpaths=["tests"]`; coverage `source=["src"]`,
`show_missing=true`; mypy strict-by-default (`disallow_untyped_defs=true`
etc.). **Coverage threshold is 30** (CI `--cov-fail-under=30`, verified in
`.github/workflows/ci.yml`); stated identically in plan/README/test report;
the measured figure is pinned later by coder/tester (§5.15).
`.gitignore` = Day 33 standard list with the raw line replaced:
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
# Raw hotels.csv (16,855,599 B) is a local build cache — re-downloaded,
# never committed, and DELETED before validate (plan §3.2); slim parts ARE committed
data/raw/hotels.csv
data/raw/*_synthetic.json
.coverage
.mypy_cache/
.ruff_cache/
```
Must NOT exclude `data/` or the slim parts. `.pre-commit-config.yaml`:
scaffold copy (ruff v0.17.4, black 26.10.1, orchestrator-validate hook;
notebooks excluded from ruff hook).

## 6. Charts (exactly 5 — CI accepts 2+)

| # | File | Data | Message |
|---|---|---|---|
| 1 | `01_executive_kpi_trend.png` | `weekly_night_kpis.csv` | **Executive trend (roadmap deliverable surface).** Two panels (Resort / City): weekly occupied room-nights (bars) + ADR (line, secondary axis), complete ISO weeks 2015-08-03–2017-08-27 (week starts 2015-08-03…2017-08-21), partial/edge weeks flagged; occupancy-index reference value annotated per panel. Shows seasonality and rate/volume co-movement per hotel — never pooled |
| 2 | `02_cancellation_leakage.png` | `arrival_cohort_weekly.csv` + `cancellation_summary.csv` | Weekly cancellation rate by arrival cohort (7-day/4-week rolling) per hotel with Canceled vs No-Show split, plus cancelled room-nights; annotated overall rates vs documented anchors (27.8% / 41.7%). Where demand leaks, and how much of it is no-show |
| 3 | `03_channel_segment_mix.png` | `channel_segment_mix.csv` + `cancellation_summary.csv` | Channel and segment shares (bookings vs room-nights vs revenue proxy) with cancellation rate by segment/channel (n printed). Dependence on intermediaries vs direct, association-framed |
| 4 | `04_weekday_profile.png` | `weekday_profile.csv` | Mean daily occupied room-nights + ADR + occupancy index by weekday per hotel; weekend vs weekday contrast. Which weekdays are structurally weak — the day-of-week pricing/staffing surface |
| 5 | `05_forecast_benchmark.png` | `forecast_benchmark.csv` | Backtest actual vs seasonal-naive (t−52) weekly occupied room-nights, final 52 complete weeks, per hotel, with MAE/MAPE for t−52 and t−1 printed. "Seasonal-naive benchmark, not a forecasting model" on the chart |

All 5 embedded in README Visuals at build time; smoke test asserts embeds.
Titles name grain + window; axes carry units; source line §2.9 short form.

## 7. Quality gates (all must pass before the tester starts)

- **venv:** coder hands off with working `.venv`, pinned deps installed
  (tester provisions nothing; missing venv = "blocked: no venv").
- **Lint/format:** `black --check src tests`, `ruff check src tests` clean.
- **Types:** `python -m mypy src tests` from INSIDE the day folder, strict,
  no errors.
- **Tests:** `pytest --cov=src --cov-fail-under=30` passes; **≥ 28 tests**;
  coverage **≥ 30** (threshold only in this plan — ONE measured figure pinned
  verbatim in handoff/README/test report by coder/tester).
- **Notebook:** `nbconvert --execute` exit 0, 0 error cells.
- **Streamlit smoke (mandatory tester gate):** `streamlit run src/app.py` on
  **fresh port 8502+** (never 8501); HTTP 200 on `/` and `/_stcore/health`,
  clean log; real full-page screenshot to `screenshots/dashboard.png`;
  server killed, port verified free; port/statuses/screenshot size in
  `test_report.md`. Screenshot must show KPI tiles + honesty banner.
- **Orchestrator validate 11/11** from inside the day folder — **with
  `data/raw/hotels.csv` deleted** (§3.2); no Day-34 exemption exists or is
  requested.
- **Hand-validation target (coder records, tester repeats independently):**
  (i) anchors — 119,390 bookings, `is_canceled=1` = 44,224 (37.0%), status
  split 75,166/43,017/1,207, from the slim parts; (ii) one hotel-week by
  hand from slim rows — **Resort Hotel, night-dates 2016-08-01–2016-08-07**:
  occupied room-nights, eligible nights, revenue proxy and ADR recomputed
  with an independent one-off script (not pipeline functions) and matched
  to `daily_night_kpis.csv` sums; (iii) occupancy reference per hotel
  recomputed from `daily_night_kpis.csv` (95th percentile, reference window).
  Exact numbers in handoff + `test_report.md`.
- **Frozen-tree check (publisher, immediately before push):** every file
  READMEs/docs reference exists — charts, screenshot, processed CSVs, slim
  parts, `docs/*.md`. Git-ignored raw/synthetic files are NOT push assets
  and must be absent from `data/` at validate time (raw) — a missing asset
  or a present raw file blocks the push.

## 8. Success criteria checklist (roadmap — all must pass)

- [ ] Problem statement + audience written (README)
- [ ] Data provenance + licence documented (data/README.md, attribution §2.9)
- [ ] Executive dashboard delivered (Streamlit, §5.3 sections incl. scenario slider)
- [ ] KPI definitions delivered (`docs/kpi_definitions.md` + dashboard section)
- [ ] Occupied room-nights / ADR / revenue proxy by day/week/month per hotel (night grain)
- [ ] Occupancy index with fixed 95th-percentile reference printed; no observed occupancy % anywhere
- [ ] Scenario occupancy/RevPAR only with explicit assumed rooms, labelled, impossible assumptions flagged
- [ ] Cancellations: cohort rate split Canceled/No-Show, cancelled room-nights/value, slice rates with n
- [ ] Channel mix + segment mix (bookings/room-nights/revenue shares, both taxonomies)
- [ ] Day/week changes: WoW %, 4-week rolling, weekday profile, YoY in overlap only, bases printed
- [ ] ADR night-weighted; cleaning rules pre-registered (§2.4) with counts + both sensitivities
- [ ] SQL KPI queries production path (`src/sql_queries.py` Q1–Q6) with pandas parity test
- [ ] Power BI-ready pack (star CSVs + DAX definitions), no `.pbix` claim
- [ ] Seasonal-naive t−52 benchmark backtested (MAE/MAPE vs t−1), labelled not-a-model
- [ ] 5 labelled charts (§6) embedded in README; 3+ findings + 1 recommendation (insights)
- [ ] No causal claims; no currency symbol on ADR/revenue; grains named everywhere
- [ ] Data sizes: each file < 1,000,000 B, `data/` total < 5,000,000 B, raw deleted before validate, no exemption
- [ ] Offline rebuild byte-identical from committed slim parts; `data_source.json` not clobbered
- [ ] Synthetic fallback labelled seed 42, cannot clobber live data (tested, not necessarily used)
- [ ] One metric hand-validated (§7 target) and recorded in test_report.md
- [ ] Notebook runs top-to-bottom (nbconvert exit 0); pipeline runs end-to-end offline from clean checkout
- [ ] Coverage ≥ 30 (ONE measured figure pinned verbatim); ≥ 28 tests passing
- [ ] Streamlit smoke passed on fresh port 8502+ with real screenshot
- [ ] Orchestrator validate 11/11 from inside day folder; frozen-tree check before push

## 9. Risks & mitigations

| Risk | Mitigation |
|---|---|
| Occupancy/RevPAR fabricated or misread as observed | §2.2 three-form rule + honesty grep + banner + KPI-definitions doc |
| Raw 16.9 MB file left in `data/` fails validate (validator ignores .gitignore) | §3.2 delete-before-validate + data-size smoke test + §7/§8 checklist |
| Slim gzip part ≥ 1,000,000 B | §3.3 hotel×year split contingency; coder measures; no exemption |
| ADR distorted by −6.38 / 0 / 5,400 values | §2.4 pre-registered rules + sensitivities + counts on every ADR surface |
| Night vs cohort grains mixed | §2.3 grain rule; separate files; grain in every title |
| Partial years / edge weeks compared as full periods | §2.3 flags; YoY overlap only; complete-week computations |
| SQL decorative or drifting from pandas | SQL is production path for Q1–Q6; parity test + full-data totals assert |
| Power BI overclaimed | §2.8 pack + explicit no-`.pbix` statement; smoke grep |
| Forecast scope creep into ML/causal drivers | §2.6 cap: t−52 benchmark only, labelled, no future forecast published |
| Causal language on channel/deposit effects | §2.7 rule + smoke grep; association wording in charts/insights |
| Currency assumed €/$ | §2.7 currency rule + grep-adjacent smoke checks |
| Offline rebuild not byte-identical (sort/tie-break/float drift) | §3.3–3.6 determinism contract + hash test (Day 33 CI lesson) |
| Synthetic overwriting live data | §3.7 refusal guard + tmp output dir + test |
| Upstream file changes silently | SHA-256 recorded; re-fetch mismatch flagged, anchors asserted |
| Screenshot/port collision; dashboard crash invisible to pytest | Fresh port 8502+, kill + verify free, real screenshot (Day 1 lessons b–c) |
| Notebook cwd trap | `_find_root()` from notebook location (Day 1 lesson e) |

## 10. Build order

1. Coder: venv + pinned deps → `src/data_pipeline.py` fetch/slim/audit →
   assert anchors, measure slim parts + `data/` budget, **delete raw** →
   `src/sql_queries.py` Q1–Q6 → processed CSVs + Power BI pack →
   `data_source.json` + `data/README.md`.
2. `docs/kpi_definitions.md` + `docs/power_bi_measures.md` (measured counts
   filled from cleaning audit).
3. `src/make_charts.py` → 5 charts → README Visuals embeds.
4. `notebooks/analysis.ipynb` → `outputs/insights_summary.md` (numbers from
   committed CSVs only).
5. `src/app.py` → smoke gate (fresh port 8502+, real screenshot).
6. `tests/` (conftest first) → black/ruff → mypy inside day folder → pytest
   coverage ≥ 30 (≥ 28 tests) → nbconvert → offline byte-identity check →
   orchestrator validate 11/11 (raw deleted) → handoff to tester.
7. Tester (hand-validation §7, smoke gate) → optimizer → publisher
   (frozen-tree check incl. slim parts + processed + docs; raw absent).

## 11. Plan vs brief — differences (plan wins)

1. **Occupancy-index reference FIXED (§2.2b):** per-hotel 95th-percentile
   daily occupied room-nights over night-dates 2015-08-01–2017-08-31
   (edge-truncated dates excluded from the reference), numpy linear
   interpolation, printed wherever the index appears; no combined index.
   The brief offered reference options; this is the decision.
2. **ADR cleaning CONFIRMED (§2.4):** brief §2.3 recommendation adopted as
   pre-registered rule — `adr ≤ 0`/zero-night excluded from headline ADR
   numerator+denominator with counts printed; `adr > 1000` sensitivity;
   5,400 stays in headline; `adr ≤ 0` room-nights still count as occupied
   (clarification), so scenario RevPAR ≠ ADR × scenario occupancy exactly
   and both formulas are printed (§2.2c).
3. **SQL in `src/sql_queries.py`, not loose `.sql` files (§2.8/§5.2):**
   named query constants, Day 31 precedent; SQL is production path for
   Q1–Q6 with pandas parity. Brief said "versioned `.sql` queries" — same
   versioning, module form, no package-data path risk, mypy/coverage apply.
4. **Forecasting INCLUDED but capped (§2.6):** seasonal-naive t−52 weekly
   room-nights, final-52-complete-week backtest, MAE/MAPE vs t−1. Brief
   allowed dropping it; plan keeps it as the block-skill deliverable at
   exactly this scope.
5. **Guests-per-occupied-room formula corrected (§2.4):**
   `Σ guests × nights / occupied room-nights` (party counted per night);
   brief §2.4's unweighted numerator would understate multi-night stays.
6. **Slim extract fixed (§3.3):** 28 columns incl. `booking_id` and
   constructed `arrival_date`; split by arrival year with hotel×year
   contingency at ≥950,000 B; aggregates computed from re-read slim parts.
7. **`data_source.json` location fixed at `data/data_source.json`** (Day
   31/32/33 layout), not `data/processed/`.
8. **Processed file set + Power BI pack fixed (§3.4/§4):** 15 processed
   files incl. star-schema fact/dims; `docs/kpi_definitions.md` +
   `docs/power_bi_measures.md` as named deliverables; chart count fixed to
   exactly 5 (§6); sector label "Hospitality & Revenue Management".
9. **No `reservation_status_date` cancellation cut** (brief allowed it
   labelled; plan caps scope to the arrival-cohort headline).
10. **Coverage threshold 30 stated; no measured figure in plan** — ONE
    figure pinned later by coder/tester verbatim everywhere (§5.15/§7).
11. **No other differences.** Source URL/size, anchors, licence, grains,
    KPI definitions (except items above), synthetic seed/parameters and
    the delete-raw-before-validate rule are copied from the verified brief
    and are not changed by this plan.
