# Day 36 — Hotel Competitor Rate Intelligence: Build Plan

**Status:** PLANNER COMPLETE — 2026-12-13.
**Source of truth:** `research_brief.md` (stage 1, 2026-12-13, reusing Day 34
§1 / Day 35 §1 verified facts) + this plan. If brief and plan disagree, the
plan wins and the difference is noted (§11). No extra web searches, no
scraping, no live fetch in this stage.
**Roadmap entry (verbatim):** "DAY 36 | Hotel Competitor Rate Intelligence —
Problem/analysis: Compare legally accessible published rates and historical
snapshots by date, room type, and booking conditions. GitHub deliverable:
Market pricing comparison dashboard and caveats. Core skills: Power BI,
operational KPIs, SQL, forecasting. Suggested data: Public hotel booking
demand dataset; synthetic hotel operating data."
**Descriptive / associational + one labelled forecast scenario ONLY — no
causal claims, no individual-guest pricing, no competitor-set overclaim.**
Language is "achieved a higher ADR in this slice", "associated with", never
"causes / drives / pricing above its competitors". The honesty core (brief
§2.2) governs every chart, table and sentence: `adr` is the achieved/booked
per-night rate recorded in the PMS — **not** a published rack/BAR rate, not
scraped or live competitor pricing, not a future quote; the two properties
(Resort, Algarve vs City, Lisbon) are in different markets and are a
two-property comparison, not a comp set; there is no occupancy denominator,
so no RevPAR and no MPI/ARI/RGI; currency is unstated ("currency units as
recorded", never € or $).

## 1. Problem

A revenue manager's rate-intelligence question — "where does our achieved
rate sit against the market, and how does it vary by date, room type and
booking conditions?" — can only be answered honestly here in a weaker form:
for the two anonymised Portuguese properties in the public dataset (Resort
40,060 bookings; City 79,330; arrivals 2015-07-01–2017-08-31; 119,390
bookings), how did the per-night rate actually achieved on completed stays
position each property against their combined two-property average over
time, how did it vary by arrival date/season, reserved room type and booking
conditions, and what would a cautious, backtested scenario for Sep–Dec 2017
look like if past seasonal/trend patterns repeated? The deliverable is a
market pricing comparison dashboard (Streamlit) + Power BI-ready pack (fact
CSVs + DAX, no fabricated `.pbix`) + SQL Q1–Q8 with pandas parity + monthly
ADR forecast scenario, with caveats visible above the first chart, not in a
footnote.

Questions the analysis / dashboard answers:

1. **Rate positioning over time.** Monthly realised ADR per hotel (26
   arrival months), combined-market ADR, and rate index vs combined = 100
   (whole-window index too); calendar-month seasonality profile (≤3 obs per
   month, count printed); YoY change on the 14 matched months only
   (Jul 2016–Aug 2017 vs prior year); booked-ADR monthly line as labelled
   sensitivity (SQL Q1–Q2).
2. **Room-type premiums.** Within-hotel realised ADR by `reserved_room_type`
   code and premium % vs the hotel's modal base code (§2.2); codes are
   anonymised/property-specific — no product ranking, no cross-hotel
   same-letter comparison (SQL Q3).
3. **Channel parity and segment.** Channel parity index vs Direct = 100 per
   hotel, crude and arrival-month-standardised (§2.3); segment ADR table
   shown alongside, taxonomies never merged; gross achieved-rate gaps only —
   no commission/net-revenue reading (SQL Q4–Q5).
4. **Lead-time pricing curve.** Realised vs booked ADR and did-not-stay rate
   by lead-time band (0–7, 8–30, 31–90, 91–180, 181–365, 366+ days); the
   realised curve is a survivor curve, the gap at long lead is largely
   cancellation selection, not a pricing lever (SQL Q6).
5. **Other booking conditions.** Deposit type (booked ADR is the informative
   cut; realised Non Refund rests on ~1% of its bookings — flagged, never
   compared naively), meal plan, customer type, weekend exposure
   (all-weekend / mixed / all-weekday, booking-level — a booking's single
   `adr` is never split into invented nightly prices), length-of-stay bands
   (1, 2, 3, 4–5, 6–7, 8–14, 15+ nights) (SQL Q7–Q8).
6. **Forecast scenario.** Monthly realised ADR per hotel, Sep–Dec 2017
   (h = 1–4): seasonal-naive-with-drift vs damped Holt-Winters on log ADR,
   rolling-origin backtest, headline = pre-registered winner (§2.4),
   empirical backtest-residual intervals, labelled "scenario, not promise"
   everywhere. Never a pricing recommendation.

Every cut: per hotel first, combined second; headline = room-night-weighted
realised ADR (§2.2) with booking n, eligible bookings, realised room-nights,
did-not-stay rate and median booking ADR printed; small slices flagged
(§2.2), never ranked.

## 2. Audience / decision-maker

- **Primary:** hotel revenue/operations manager who wants the rate-positioning
  method (index vs market = 100, channel parity vs Direct, room-type
  premiums, lead-time curve) demonstrated on real achieved rates, with the
  limits stated plainly enough to transfer the method — not the numbers — to
  a true comp set.
- **Secondary:** data reader checking weighting discipline (room-night vs
  booking-weighted), survivor-selection visibility, standardisation
  sensitivity, SQL/pandas parity, and a backtested (not asserted) forecast.
- **Portfolio audience:** operational KPIs, SQL window functions, Power BI
  star-schema facts + DAX, forecasting with rolling-origin evaluation.

### 2.1 What is NOT built (scope guardrails)

- **No scraping / rate shopping** of any competitor, OTA or website; the only
  rates are the CC BY 4.0 historical PMS records. No wording may imply live
  competitor shopping was done.
- **No comp-set / ARI / MPI / RGI / RevPAR / occupancy claim** (no true comp
  set, no available-room denominator). The index is named exactly "rate
  index vs combined two-property market (=100)".
- **No causal claims** and no "shift mix to channel/segment/deposit X to
  raise ADR" wording; every comparison is composition-confounded unless the
  stated standardisation (§2.3) is applied, and even then associational.
- **No individual-guest pricing** use; `country`, `agent`, `company` are
  dropped from the slim extract (fairness/identity, Day 35 precedent).
  `assigned_room_type` is also dropped (settled at/after check-in; the
  guest-facing comparison uses `reserved_room_type`).
- **No currency symbol; no annual-total comparisons** across partial years
  (2015 = Jul–Dec, 2017 = Jan–Aug); YoY matched months only.
- **No `.pbix` claim; no synthetic primary data; no new dependency** —
  forecast is numpy-only, so scikit-learn/scipy are dropped (§7).
- **No winsorising/capping** in headline numbers; eligibility filter + audit
  counts instead (§2.2).

### 2.2 Definitions (FIXED — coder implements exactly these)

- **Grain: arrival-cohort booking grain.** Each booking (all its nights and
  its single `adr`) is attributed to its arrival month, 2015-07 … 2017-08
  (26 complete arrival months). Monthly ADR therefore differs slightly from
  Day 34's night-date-grain ADR (City 107.92 / Resort 97.60 / combined
  103.05, magnitude check only — never forced to match, never presented as
  matching). State this in README and `docs/rate_definitions.md`.
- `nights = stays_in_weekend_nights + stays_in_week_nights`; rooms-revenue
  proxy = `adr × nights` (rooms only; no taxes/fees/F&B/commissions).
- **Headline ADR (room-night-weighted):** `Σ(adr × nights) / Σ(nights)` over
  the slice — the only mean ADR used for index, premiums and parity.
  **Booking-weighted mean** `mean(adr)` and **median booking ADR**
  `median(adr)` are secondary, always labelled, never shown alone; medians
  do not aggregate — SQL/Power BI carry sums/counts, median is a precomputed
  reference column in processed CSVs only, never a SQL/DAX aggregation.
- **Primary population = realised:** `reservation_status = "Check-Out"`
  (75,166 before rate filters). **Sensitivity population = booked:** all
  119,390 bookings, same filters; cancelled/no-show `adr` was never
  realised. Booked is reported alongside realised only where the gap is
  informative (monthly trend, lead-time curve, deposit type), labelled every
  time; the two are never averaged. Realised ADR is a survivor rate: slice
  booking n, realised n and did-not-stay rate print next to every slice ADR.
- **Eligibility (both populations, numerator and denominator alike):**
  `nights > 0 AND 0 < adr ≤ 1,000`. Audit in `cleaning_audit.csv` per
  hotel × population: bookings/room-nights excluded by each condition and by
  the combined filter, excluded share, plus the cross-tab of the three
  conditions (overlaps exist — never sum the marginal counts). Known
  anchors: `adr ≤ 0` 1,960 bookings (1,067 Check-Out); `adr > 1,000` exactly
  1 booking, 0 Check-Out (so the upper bound cannot move headline realised
  ADR — say so, do not present it as trimming the headline); zero-night 715
  (680 Check-Out). Exact-duplicate rows kept and counted (Day 35: 35,129),
  never deduplicated.
- **Include-`adr ≤ 0` sensitivity (published, one line):** whole-window
  realised ADR per hotel including `adr ≤ 0` stays (`nights > 0 AND
  adr ≤ 1,000`), in `cleaning_audit.csv` and one labelled sentence in
  README/insights. Not in charts, not in the dashboard headline. Segment
  cuts additionally print eligible share (a Complementary "ADR" over its few
  positive-rate bookings is meaningless without it).
- **Rate index:** `100 × hotel monthly ADR / combined monthly ADR`, combined
  = room-night-weighted across both hotels that month (= 100 by
  construction; it sits closer to whichever property sold more room-nights —
  monthly room-nights print alongside). Whole-window index likewise.
  Identity (unit-tested): room-night-weighted average of the two hotel
  indices = 100 every month, within rounding.
- **Channel parity:** `100 × ADR_channel / ADR_Direct` per hotel
  (`distribution_channel`: TA/TO, Direct, Corporate, GDS, Undefined);
  Direct = 100 by construction (unit-tested). GDS exists only at City (193
  bookings) — Resort GDS is reported as absent, never 0. Undefined channel
  (5 bookings) stays in audit/tables flagged-small, excluded from parity
  ranking.
- **Room-type premium:** `100 × (ADR_code / ADR_base − 1)` per hotel, where
  **base = the hotel's most frequent `reserved_room_type` among eligible
  realised bookings** (coder reports the code, never assumes "A"; tie →
  alphabetically smallest code, tie reported). Base premium = 0% by
  construction (unit-tested). Within-hotel only.
- **Lead-time bands:** 0–7, 8–30, 31–90, 91–180, 181–365, 366+ days (Day 35
  bands, reused exactly). `lead_time` = days from booking entering the PMS to
  arrival (documented range 0–737).
- **Small-slice flag:** `< 100` eligible realised bookings (booked-population
  slices: `< 100` eligible booked bookings) → `small_n = true`, shown with
  its n, greyed/hatched in charts, excluded from every ranking and from
  headline sentences. Applies to room-type codes, channels, segments, meal,
  deposit, customer type, weekend/LOS cells. (Non Refund realised and
  Refundable overall, 162 bookings, will flag — that is the point.)

### 2.3 Month-standardised channel parity (INCLUDED — decision §11.3)

Crude parity mixes date/room-type/lead-time composition. One labelled
sensitivity is published next to crude parity in `channel_parity.csv`,
chart 03 caption and dashboard tab 4: **direct standardisation to the pooled
monthly room-night distribution, per hotel** —
`ADR_std(channel) = Σ_m w_m × ADR(channel, m)`, where `w_m` = hotel's
eligible realised room-nights in month m ÷ hotel's total over the window,
and months where the channel has zero eligible room-nights are dropped with
weights renormalised over the remaining months (months dropped + weight
covered printed per channel; Undefined/GDS-Resort therefore have no
standardised value — reported as such, never imputed). Standardised parity =
`100 × ADR_std(channel) / ADR_std(Direct)`. It removes arrival-month mix
only — room-type/lead-time mix remains — and the caption says exactly that.
Gross-rate caveat (§8 list item 6) applies to crude and standardised alike.

### 2.4 Forecast (FIXED)

- **Target/series:** monthly room-night-weighted realised ADR per hotel, 26
  arrival months (2015-07–2017-08). **Horizon:** Sep–Dec 2017, h = 1–4,
  labelled scenario everywhere. Sep–Dec each have 2 historical observations;
  Jul/Aug 3, other months 2 — the interval must show the thin base.
- **Candidate A — seasonal-naive with drift:** forecast(h) =
  `ADR(origin + h − 12) × (1 + drift)`, drift = mean YoY growth
  `ADR(t)/ADR(t−12) − 1` over all matched months t with t ≤ origin (both
  months in training). Plain seasonal-naive (drift = 0) is computed and
  reported as the no-trend reference in the backtest scores, but is **not**
  eligible to be headline.
- **Candidate B — damped Holt-Winters on log ADR** (additive seasonality on
  the log scale = multiplicative on the level; original numpy-only code in
  `src/forecast.py`, no statsmodels/sklearn). Error-correction form, period
  12: `ŷ_t = l + φ·b + s_{m(t)}`; `e_t = y_t − ŷ_t`;
  `l += φ·b + α·e_t`; `b = φ·b + β·e_t`; `s_{m(t)} += γ·e_t`.
  Initialisation from the first 12 training months only: seasonal indices
  `s_m = y_m − mean(y_0..y_11)` (centred to sum 0), level `l = mean(y_0..y_11)`,
  trend `b` = (mean deseasonalised y over months 6–11 − mean over months
  0–5) / 6. Recursions run from t = 12. Grid (bounded, exhaustive):
  α ∈ {0.05, 0.10, …, 0.95}, β ∈ {0.01, 0.05, 0.10, 0.20, 0.30},
  γ ∈ {0.01, 0.05, 0.10, 0.20, 0.30, 0.50}, φ ∈ {0.80, 0.85, 0.90, 0.95,
  0.98, 1.00}; chosen per hotel per origin by minimum one-step SSE on log ADR
  over t ≥ 12 within training. h-step forecast:
  `exp(l + (φ + φ² + … + φ^h)·b + s_{m(origin+h)})` — no lognormal bias
  correction (state it: exponentiated log forecast, approximately a median).
  Chosen parameters per origin + final fit are published in
  `forecast_scores.csv` / insights.
- **Backtest (rolling origin, expanding window):** origin = last training
  month; origins Aug 2016 (14 training months, first forecast Sep 2016)
  through Apr 2017 (h = 4 lands Aug 2017) — **9 origins** (brief §5 said
  "≤8"; corrected here, §11). Horizons h = 1–4 scored separately and pooled,
  per hotel per method (plain seasonal-naive included as reference row).
  Metrics: MAE, RMSE, MAPE, sMAPE — all published; **primary metric =
  pooled-horizon MAPE** (all origin × h cells pooled, per hotel).
- **Winner rule (pre-registered):** headline method per hotel = lower pooled
  MAPE of A vs B; if the gap is < 0.1 percentage points, headline = A
  (simpler method wins ties). The loser's scores and Sep–Dec 2017 forecasts
  are published too — no cherry-picking, no refitting the choice after
  seeing the scenario outputs. Final scenario = winner refit on all 26
  months; both methods' final forecasts in `forecast_monthly.csv` with
  `is_headline` flag.
- **Intervals:** empirical 80% interval from backtest percentage residuals
  `r = (actual − forecast) / forecast`, per hotel × method × h (9 residuals
  per cell): low = `forecast × (1 + q10(r))`, high =
  `forecast × (1 + q90(r))`, quantiles by linear interpolation (numpy
  default). Labelled "backtest-residual interval (9 origins)" everywhere;
  README states the construction implies ≈80% coverage on the backtest
  residuals themselves and is indicative, not validated coverage. No
  interval is ever shown without its point forecast and method name.

## 3. Data plan

- Live fetch of the TidyTuesday CSV (brief §2.1 URL, reused — do not
  re-search): one download, retry with backoff, stop after 3 failed
  attempts; record SHA-256 + byte size + row count in
  `data/data_source.json`; flag, never silently accept, a changed hash on
  re-fetch. Assert anchors on first run, fail loudly, never adjust silently:
  shape 119,390 × 32; Resort 40,060 / City 79,330; arrivals within
  2015-07-01–2017-08-31; 26 arrival months; `is_canceled` = 44,224 (37.0%)
  = Canceled 43,017 + No-Show 1,207; Check-Out 75,166; `is_canceled = 0` ⇔
  Check-Out; Resort did-not-stay 11,122 (27.8%), City 33,102 (41.7%);
  `adr` min −6.38, max 5,400; §2.2 filter anchors; TA/TO 97,870; Direct
  channel 14,645; GDS 193 (City only); Undefined channel 5, segment 2;
  Non Refund 14,587 at 99.36% did-not-stay; Refundable 162. Meal `Undefined`
  count and modal reserved code per hotel are unmeasured — coder audits and
  reports them. Any drift from an anchor is reported, not forced.
- **Slim extract (exact columns, 14):** `hotel`, `is_canceled`,
  `reservation_status`, `lead_time`, `arrival_date` (built from the four
  arrival-date parts, which are then dropped), `stays_in_weekend_nights`,
  `stays_in_week_nights`, `meal`, `market_segment`, `distribution_channel`,
  `reserved_room_type`, `deposit_type`, `customer_type`, `adr`.
  **Dropped, with rationale recorded in `data/README.md`:** `country`,
  `agent`, `company` (fairness/identity — no individual-guest or
  intermediary pricing); `assigned_room_type` (settled at/after check-in,
  not the guest-facing booked type); party/history/request/parking/waiting/
  booking-changes fields and `reservation_status_date` (not used by any
  §1 question — no clutter). `reservation_status` is kept for the
  realised/booked population split and audit only. Exact-duplicate count is
  measured on the full raw frame before slimming and recorded in
  `cleaning_audit.csv` + `data_source.json`.
- Split by arrival year → `data/raw/bookings_slim_{2015,2016,2017}.csv.gz`,
  each < 1 MB, committed `data/` total < 5 MB, deterministic (gzip
  `mtime=0`, original row order preserved within year, stable column order).
  Full raw `data/raw/hotels.csv` (16,855,599 B) git-ignored by exact path
  and **deleted before validate** (Day 34/35 precedent; no orchestrator
  exemption). Attribution (Antonio, de Almeida & Nunes 2019, DOI
  10.1016/j.dib.2018.11.126, CC BY 4.0, TidyTuesday mirror) travels with the
  extract in `data/README.md` and README.
- All processed outputs computed **from the slim extract re-read from disk**,
  so live and `--offline` builds are byte-identical (floats rounded 6 dp,
  sorted outputs). CLI: `python src/data_pipeline.py` (live),
  `--offline`/`--use-cache` (committed slim, no network), `--synthetic`
  (labelled fallback only if fetch fails after 3 attempts and no cache:
  seed 42, `data_source.json` `synthetic: true` + `seed: 42`, output to
  `data/raw/*_synthetic.json` git-ignored, **refuses to clobber live
  outputs** without an explicit `--output-dir`, never presented as
  findings). Not expected: route is verified live and keyless.

## 4. Processed outputs (exact)

`data/processed/` (13 files, floats 6 dp):

1. `monthly_adr_index.csv` — grain arrival_month × hotel (Resort Hotel /
   City Hotel / Combined): eligible realised/booked bookings, room-nights,
   realised ADR (headline), booked ADR, booking-weighted mean, median,
   did-not-stay rate, rate index vs combined, YoY % (14 matched months,
   blank elsewhere).
2. `seasonality_profile.csv` — calendar month (1–12) × hotel: mean monthly
   realised ADR over available years, observation count (Jul/Aug 3, else 2),
   mean index.
3. `room_type_premiums.csv` — hotel × reserved code: bookings, eligible
   realised bookings, room-nights, share, ADR, median, premium % vs base,
   `is_base`, `small_n`.
4. `channel_parity.csv` — hotel × channel: n, room-nights, ADR, median,
   did-not-stay rate, crude parity vs Direct, standardised ADR + parity
   (§2.3, with months dropped / weight covered), `small_n`.
5. `segment_adr.csv` — hotel × market_segment: as (4) minus parity, plus
   eligible share.
6. `lead_time_curve.csv` — hotel × lead-time band: bookings, realised n,
   room-nights, realised ADR, booked ADR, did-not-stay rate, median.
7. `booking_conditions.csv` — long table, hotel × dimension
   (deposit_type / meal / customer_type / weekend_exposure / los_band) ×
   category: bookings, eligible realised n, room-nights, realised ADR,
   booked ADR, did-not-stay rate, eligible share, median, `small_n`.
8. `forecast_monthly.csv` — month × hotel × method (seasonal_naive_drift /
   holt_winters_log; plain seasonal-naive reference rows in-sample only):
   actual ADR (2015-07–2017-08), forecast ADR + interval low/high
   (2017-09–2017-12), `is_forecast`, `is_headline`.
9. `forecast_backtest.csv` — origin × h × hotel × method (incl. plain
   seasonal-naive reference): forecast month, actual, forecast, error,
   abs % error.
10. `forecast_scores.csv` — hotel × method × horizon (1–4 + pooled): n
    cells, MAE, RMSE, MAPE, sMAPE; winner flag; final-fit Holt-Winters
    parameters + drift value per hotel.
11. `cleaning_audit.csv` — §2.2 audit (per hotel × population exclusions +
    cross-tab + shares), duplicate count, meal-Undefined count, modal base
    codes, include-`adr ≤ 0` sensitivity line.
12. `powerbi_fact_rate_monthly.csv` — §5.1 rate fact (additive sums,
    `population` column).
13. `powerbi_fact_forecast_monthly.csv` — §5.1 forecast fact.

## 5. File tree (exact — build only this)

```
day-36-hotel-competitor-rate-intelligence/
  research_brief.md  plan.md  README.md  test_report.md
  publisher_handoff.md
  checkpoint-stage1-researcher.md … checkpoint-stage6-publisher.md
  pyproject.toml  requirements.txt  .gitignore  .pre-commit-config.yaml
  LICENSE
  data/README.md  data/data_source.json
  data/raw/bookings_slim_{2015,2016,2017}.csv.gz
  data/processed/monthly_adr_index.csv  seasonality_profile.csv
  data/processed/room_type_premiums.csv  channel_parity.csv
  data/processed/segment_adr.csv  lead_time_curve.csv
  data/processed/booking_conditions.csv  forecast_monthly.csv
  data/processed/forecast_backtest.csv  forecast_scores.csv
  data/processed/cleaning_audit.csv
  data/processed/powerbi_fact_rate_monthly.csv
  data/processed/powerbi_fact_forecast_monthly.csv
  docs/rate_definitions.md  docs/power_bi_measures.md
  notebooks/analysis.ipynb
  outputs/charts/01_monthly_adr_index.png 02_room_type_premium.png
                 03_channel_parity_segment.png 04_lead_time_curve.png
                 05_adr_forecast.png
  outputs/insights_summary.md
  screenshots/dashboard.png
  src/__init__.py src/data_pipeline.py src/rate_metrics.py src/forecast.py
  src/sql_queries.py src/make_charts.py src/app.py src/requirements.txt
  tests/conftest.py tests/test_pipeline.py tests/test_rate_metrics.py
  tests/test_forecast.py tests/test_sql.py tests/test_make_charts.py
  tests/test_offline.py tests/test_smoke.py
```

Per-file responsibilities: `rate_metrics.py` — eligibility filter, weighted
ADR / booking-weighted mean / median, index, parity (crude + standardised),
premiums, bands (lead-time / LOS / weekend exposure), small-n flagging; one
shared implementation used by pipeline, app, charts and tests (no
train/serve-style drift). `forecast.py` — seasonal-naive(+drift), damped
Holt-Winters on log ADR (grid search), rolling-origin backtest, winner rule,
residual intervals; pure numpy/pandas, deterministic, no I/O.
`data_pipeline.py` — fetch + anchor asserts, slim extract, audit, orchestrate
all processed CSVs (SQL tables cross-checked via `sql_queries.py`).
`sql_queries.py` — Q1–Q8 (stdlib sqlite3, in-memory, over the slim extract).
`make_charts.py` — 5 charts from processed CSVs (offline). `app.py` —
Streamlit dashboard (§6). `src/requirements.txt` — same pins as root
`requirements.txt` (Day 34/35 precedent; header must say Day 36 — Day 35's
copy still said Day 34, do not repeat that). Notebook: narrative walkthrough
reading processed CSVs + slim, 0 errors under nbconvert, root resolved from
the notebook file's own location (`_find_root()`, AGENTS.md lesson (e)),
never `Path.cwd()` alone. `docs/rate_definitions.md` — §2.2 definitions,
population/filter audit summary, full caveats list (§8), forecast method
note. `docs/power_bi_measures.md` — §5.1.

`.gitignore`: Day 35 list verbatim in substance — caches, `.venv/`, `.env`,
`*.key`, `*.log`, `.streamlit/secrets.toml`, `.ipynb_checkpoints/`,
`data/raw/hotels.csv` (exact path, with the slim-parts-are-committed
comment), `data/raw/*_synthetic.json`, `.coverage`, `.mypy_cache/`,
`.ruff_cache/`. It must NOT exclude `data/` generally (AGENTS.md lesson (d)).

### 5.1 SQL Q1–Q8 and Power BI pack (FIXED)

SQL: stdlib `sqlite3`, in-memory over the slim extract; every query filters
the §2.2-eligible realised population unless stated, and returns booking n
and room-nights with every ADR. **Parity requirement:** each query has a
pandas twin (via `rate_metrics.py`) cross-checked in `tests/test_sql.py` —
counts and room-nights exact, ADR/index/parity/premium absolute tolerance
1e-4 currency units / index points. Median ADR is pandas-only (§2.2).

| ID | Query |
|---|---|
| Q1 | Monthly ADR + rate index per hotel (combined-month ADR via `SUM(...) OVER (PARTITION BY month)`) |
| Q2 | YoY matched-month ADR change (`LAG(adr, 12) OVER (PARTITION BY hotel ORDER BY month)`, matched months only) |
| Q3 | Reserved-room-type ADR + premium vs hotel base code — **base code passed as a bound parameter** per hotel (computed once in pandas, §2.2 rule; SQL never re-derives it differently) |
| Q4 | Channel parity index vs Direct per hotel (Direct ADR via conditional aggregate; crude parity — standardised parity is pandas-only, documented as such) |
| Q5 | Market-segment ADR + eligible share + did-not-stay rate |
| Q6 | Lead-time band curve: booked ADR, realised ADR, did-not-stay rate (`CASE` bands, §2.2) |
| Q7 | Booking-conditions long table: deposit / meal / customer type ADR + n + did-not-stay rate |
| Q8 | Weekend-exposure × length-of-stay-band ADR (`CASE` categories, §1 Q5) |

Power BI (no `.pbix` built, tested or claimed): **one rate fact with a
`population` column** (`realised` / `booked`), grain arrival_month × hotel ×
distribution_channel × market_segment × reserved_room_type, additive columns
only — `bookings`, `eligible_bookings`, `room_nights`, `sum_adr_nights`
(Σ adr×nights), `sum_adr` (Σ adr), `did_not_stay_bookings`. **No precomputed
ADR measure-source column** — ADR derives from sums so slicers stay correct;
every DAX measure filters `population` explicitly. **Forecast fact:**
month × hotel × method — actual ADR, forecast ADR, interval low/high,
`is_forecast`, `is_headline`, backtest pooled MAPE reference; actual and
forecast never in one unlabelled column. **Dimensions** (DimDate month,
DimHotel, DimChannel, DimSegment, DimRoomType "anonymised code") are
documented as derivable from fact columns in `docs/power_bi_measures.md` —
no dimension CSVs (no clutter). **DAX measures to define** (paste-ready,
each with its caveat line): Realised ADR
(`DIVIDE(SUM(sum_adr_nights), SUM(room_nights))` + population filter),
Booking-Weighted Mean ADR, Rate Index vs Market (hotel filter removed, same
month), Channel Parity vs Direct (`CALCULATE`, channel = "Direct"),
Room-Type Premium vs Base (base code as documented constant per hotel), YoY
ADR % (`DATEADD` −12 months, matched-month note), Did-Not-Stay Rate,
Eligible Share. Median ADR is explicitly documented as non-additive and
absent from the fact.

## 6. Charts (5) and dashboard (FIXED)

Charts (PNG, legible, to scale, n printed, "currency units as recorded" on
every ADR axis/caption, small-n slices flagged not hidden):

1. `01_monthly_adr_index.png` — monthly realised ADR per hotel + combined
   (top panel) and rate index vs combined = 100 with 100 reference line
   (bottom panel); booked-ADR dashed sensitivity in top panel, labelled.
2. `02_room_type_premium.png` — within-hotel room-type premium % vs base
   code, diverging bars per hotel, base = 0% marked, small-n codes hatched
   with n.
3. `03_channel_parity_segment.png` — channel parity index vs Direct = 100
   per hotel (crude bars + standardised markers) and segment ADR panel;
   gross-rate / not-net caption.
4. `04_lead_time_curve.png` — realised vs booked ADR by lead-time band per
   hotel with did-not-stay rate overlay (selection effect visible).
5. `05_adr_forecast.png` — monthly realised ADR history + Sep–Dec 2017
   headline scenario forecast with 80% backtest-residual interval per hotel;
   method name + backtest pooled MAPE annotated; "scenario, not promise" in
   title or caption.

Dashboard (`src/app.py`, Streamlit): caveat banner above the first chart on
every tab (ADR ≠ published rate; two properties, different markets; currency
units as recorded). Tabs — (1) Overview: KPI tiles (realised ADR per hotel,
whole-window rate index, eligible bookings/room-nights, did-not-stay rate)
+ monthly ADR/index chart; (2) Date & forecast: seasonality profile, YoY
table (14 matched months), Sep–Dec 2017 scenario with intervals + backtest
scores for both methods; (3) Room type: premium table/chart per hotel;
(4) Booking conditions: channel parity (crude + standardised), segment,
lead-time curve, deposit/meal/customer/weekend/LOS tables; (5) Methods &
caveats: §2.2 definitions, population/filter audit, full §8 caveats list.
Filters: hotel, population (realised headline / booked sensitivity with an
on-screen warning when booked is selected), month range. Every ADR display
shows n/room-nights and "currency units as recorded"; small-n rows flagged.
**Screenshot gate:** tester captures a real full-page screenshot of the
running app to `screenshots/dashboard.png` (fresh port ≥ 8502, HTTP 200 on
`/` and `/_stcore/health`, clean log, server killed, port verified free —
AGENTS.md workflow refinement); optimizer/publisher re-verify the file
exists; a composite, if ever used, must be explicitly flagged as such.

## 7. Quality gates

Pinned venv (Python 3.12.3 precedent); black + ruff + mypy (strict,
`disallow_untyped_defs`, run from inside the day folder:
`python -m mypy src tests`) clean; pytest passing with coverage recorded as
ONE final figure everywhere it is quoted, gate
`pytest tests/ -q --cov=src --cov-report=term-missing --cov-fail-under=30`
(threshold 30 = current CI floor in `.github/workflows/ci.yml`, same as Day
35 plan §7; Day 35 measured 72.87%, Day 34 79.67% — the floor is not raised
for one day, but coverage materially below the Day 34/35 range must be
explained in `test_report.md`, with `app.py` 0%-by-design smoke-tested as
the expected largest uncovered share). No fixed pytest count target — count
is whatever the §8 checklist needs; every §8 item that can be a test is a
test. Pipeline offline rebuild byte-identical; notebook nbconvert 0 errors;
Streamlit smoke + screenshot per §6; one metric hand-validated by tester
from committed CSVs (e.g. one month's rate index or one channel parity
recomputed independently from `powerbi_fact_rate_monthly.csv` sums);
orchestrator `validate` 11/11 from portfolio root (raw `hotels.csv` deleted
first); publisher frozen-tree check immediately before pushing (every file
README/`data/README.md`/insights reference exists on disk) + live GitHub
page render check.

**Pinned dependencies** (reuse Day 35 `requirements.txt` versions, minus
scikit-learn/scipy — forecast is numpy-only, §2.4; coder verifies the exact
installed versions in the venv and pins those, reporting any drift):
pandas==3.1.1, numpy==2.5.5, matplotlib==3.11.2, plotly==7.1.0,
streamlit==1.67.0, requests==2.34.2, pytest==9.2.0, pytest-cov==7.1.0,
jupyter==1.1.1, nbformat==5.11.1. Dev tools (ruff 0.17.4, black 26.10.1,
mypy, pytest-cov) stay pinned once in portfolio-root `requirements-dev.txt`.
`pyproject.toml` mirrors Day 35 (ruff/black line-length 88, pytest
testpaths, coverage source `src`, mypy strict-by-default).

## 8. Success checklist

- [ ] 1. Anchors asserted (§3); slim parts < 1 MB each, `data/` < 5 MB;
      raw `hotels.csv` git-ignored by exact path and deleted before validate.
- [ ] 2. Eligibility filter `nights > 0 AND 0 < adr ≤ 1,000` applied to both
      populations; `cleaning_audit.csv` exclusions + cross-tab + shares;
      include-`adr ≤ 0` sensitivity line published; duplicates kept/counted.
- [ ] 3. Headline ADR room-night-weighted realised everywhere; booking-
      weighted mean/median labelled secondary; slice n + room-nights +
      did-not-stay rate printed with every slice ADR; small-n (< 100) flagged
      and unranked.
- [ ] 4. Monthly ADR + index vs combined = 100 (identity test), seasonality
      with obs counts, YoY 14 matched months only, booked sensitivity labelled.
- [ ] 5. Room-type premiums vs modal base code (base reported, 0% identity
      test), within-hotel only; channel parity vs Direct = 100 (identity
      test) crude + month-standardised; segment table separate; GDS-Resort
      absent-not-zero; Undefined categories flagged, unranked.
- [ ] 6. Lead-time curve (realised vs booked + did-not-stay), deposit/meal/
      customer/weekend/LOS tables with selection/small-n warnings (Non
      Refund realised flagged).
- [ ] 7. Forecast: both candidates + plain seasonal-naive reference,
      9-origin rolling backtest h = 1–4, MAE/RMSE/MAPE/sMAPE published,
      winner by pre-registered pooled-MAPE rule, Sep–Dec 2017 scenario with
      80% backtest-residual intervals, loser published, "scenario, not
      promise" labelling.
- [ ] 8. SQL Q1–Q8 parity with pandas (counts exact, ADR/index tol 1e-4);
      Power BI facts additive-only with `population` column + DAX doc with
      per-measure caveats; no `.pbix` claimed.
- [ ] 9. Five named charts (§6) legible/to scale/n printed; dashboard tabs +
      filters + caveat banner; real screenshot via smoke gate (fresh port
      ≥ 8502, HTTP 200 + health, server killed, port free); notebook 0 errors.
- [ ] 10. black/ruff/mypy clean; pytest green with coverage ≥ 30 gate and one
      coverage figure quoted consistently; offline rebuild byte-identical;
      synthetic fallback (seed 42) refuses to clobber live outputs (tested).
- [ ] 11. Caveats wording (§8.1) present in substance in README (above first
      chart), dashboard methods tab + banner, insights summary and
      `docs/rate_definitions.md`; attribution CC BY 4.0 present; every
      published number traces to a committed CSV.
- [ ] 12. Orchestrator `validate` 11/11; publisher frozen-tree check passes;
      live GitHub page renders (publisher stage).

### 8.1 Caveats wording requirements (must appear, in substance)

1. Two properties only, in different markets (Algarve resort vs Lisbon city)
   — not a competitor set; cross-property gaps mix market, property and mix
   effects. Index named "rate index vs combined two-property market (=100)",
   never ARI/MPI/RGI.
2. `adr` is the achieved/booked per-night rate from PMS records — not a
   published rack/BAR rate, not scraped/live competitor pricing, not a future
   quote. No scraping was done. (README/dashboard wording, above first chart.)
3. Cancelled/no-show rates were never realised; booked ADR is an on-books
   sensitivity. Realised ADR is a survivor rate — selection differs by slice
   (lead time, segment, channel, deposit).
4. No occupancy denominator → no occupancy %, no RevPAR, no MPI/ARI/RGI.
5. Currency unstated — "currency units as recorded"; no €/$ anywhere.
6. No taxes/fees/commissions/F&B/refunds — channel gaps are gross achieved-
   rate gaps, never net revenue or profit. (Wherever parity appears.)
7. 2015-07–2017-08 vintage, partial years 2015/2017, ≤3 observations per
   calendar month; forecast is a backtested scenario on 26 points, not a
   promise or pricing recommendation.
8. Room-type codes anonymised/property-specific — within-hotel premiums
   only, no product ranking, no cross-hotel same-letter comparison.
9. Rate filters exclude `adr ≤ 0` / zero-night / `adr > 1,000` bookings from
   ADR with audited counts; complimentary-type stays sit in the excluded set;
   the `adr > 1,000` bound excludes zero realised bookings.
10. Associations only — no causal claim that changing channel, segment,
    deposit, lead-time or meal mix would change ADR; no individual-guest
    pricing use. Arrival-cohort grain stated; Day 36 monthly ADR is not
    Day 34 night-grain ADR.

## 9. Root docs + staging (publisher, staging only — parent pushes)

Root README (Day 36 row Done with date, planned 37–60, headline paragraph)
and CHANGELOG (`## <date> — Day 36` above Day 35, preserve all) built from
the latest local staged copies after verifying they are current against the
remote head. Stage the push folder per task spec; day-log append: BUILT,
VERIFIED, STAGED FOR PUSH (not live) until the parent confirms the push.
Only the publisher role touches GitHub staging; no role pushes directly.

## 10. Risks

Holt-Winters grid + mypy strictness on numpy types (typed wrappers, `Any`
only at boundaries); forecast over-interpretation (mitigated by §2.4 winner
rule + interval labelling, checked at review); standardised-parity weight
renormalisation edge cases (channel absent early months — covered-weight
column + test); byte-identical floats (6 dp rounding + sorted outputs +
gzip mtime=0); dashboard filter states showing booked ADR without warning
(smoke screenshot + code review); small-n slices leaking into headline
sentences (flag column + insights checklist).

## 11. Planner decisions on brief §11 + differences from brief

1. **Eligibility:** confirmed exactly as brief §3.3 recommended
   (`nights > 0 AND 0 < adr ≤ 1,000`, both populations, full audit).
   Include-`adr ≤ 0` sensitivity **published** as one labelled whole-window
   line per hotel (§2.2), not charted.
2. **Small-slice threshold / base code:** flag `< 100` eligible realised
   bookings (booked slices `< 100` eligible booked), never ranked (§2.2).
   Base = modal reserved code among eligible realised bookings per hotel,
   tie → alphabetically smallest, reported never assumed.
3. **Month-standardised channel parity:** **included** (§2.3), direct
   standardisation to pooled monthly room-night weights per hotel, published
   next to crude parity with renormalisation disclosed.
4. **Forecast:** log-ADR damped Holt-Winters (additive seasonality on log
   scale), grid bounds + initialisation fixed in §2.4; primary metric =
   pooled-horizon MAPE; winner tie (< 0.1 pp) → seasonal-naive-with-drift;
   80% empirical interval from h-specific backtest percentage-residual
   quantiles. Plain seasonal-naive is a reference row, not headline-eligible.
5. **SQL / Power BI:** Q3 base code passed as bound parameter (pandas
   computes it once); standardised parity pandas-only, documented. One rate
   fact with `population` column (realised + booked); dimensions documented
   as derivable, no dimension CSVs; median absent from fact (non-additive).
6. **Slim extract / file tree / checklist:** 14 exact columns (§3, fairness
   drops recorded), split by arrival year; file tree §5 mirrors Day 34/35
   layout with `rate_metrics.py` + `forecast.py` replacing
   `features.py`/`model.py`, `docs/rate_definitions.md` replacing
   `docs/model_card.md`, tests add `test_rate_metrics.py` +
   `test_forecast.py`; success checklist §8.
7. **Differences from brief (plan wins):** (a) backtest origins = **9**
   (Aug 2016–Apr 2017 origins, ≥14 training months, h = 4 in-sample), not
   brief §5's "≤8 origins" — interval label reads "(9 origins)";
   (b) processed set fixed at the 13 files in §5 tree (brief §10 listed
   categories, not exact files); (c) scikit-learn/scipy dropped from pins
   (brief §10 already recommended this; confirmed, §7). No other substantive
   differences.
