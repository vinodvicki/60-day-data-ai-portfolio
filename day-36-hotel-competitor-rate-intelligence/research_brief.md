# Day 36 — Hotel Competitor Rate Intelligence: Research Brief

**Status:** VERIFIED — researcher stage complete, 2026-12-13. Source facts
reused from Day 34 `research_brief.md` §1 (verified 2026-12-11, one lean
pass) and Day 35 `research_brief.md` §1/§4 (2026-12-12); **not re-searched,
no live fetch in this stage** — fetching is the coder's job.
**Roadmap entry (verbatim):** "DAY 36 | Hotel Competitor Rate Intelligence —
Problem/analysis: Compare legally accessible published rates and historical
snapshots by date, room type, and booking conditions. GitHub deliverable:
Market pricing comparison dashboard and caveats. Core skills: Power BI,
operational KPIs, SQL, forecasting. Suggested data: Public hotel booking
demand dataset; synthetic hotel operating data."
**No scraping:** no competitor website, OTA, or rate-shopping source is used
or recommended. The only rates analysed are the legally accessible,
CC BY 4.0 historical booking records below. Caveats are front and centre —
they are part of the deliverable, not a footnote.

## 1. Business question and scope

**Business question:** For the two anonymised Portuguese properties in the
public dataset, how did the per-night rate actually achieved on completed
stays position each property against the combined two-property market over
time, and how did that achieved rate vary by arrival date/season, reserved
room type, and booking conditions (channel, segment, lead time, deposit
terms, meal plan, customer type, weekend exposure, length of stay) — and
what would a cautious, backtested scenario for the next four months look
like if past seasonal/trend patterns repeated?

**Scope rules (binding on planner/coder wording):**

- **Descriptive / associational + a labelled forecast scenario.** No causal
  claims: a channel, segment, deposit type, or lead-time band associated
  with higher ADR is not thereby proven to *cause* higher rates, and
  shifting mix toward it is not thereby proven to raise ADR. Every
  comparison is composition-confounded (date, room type, party, stay length
  and guest mix differ across slices) unless a stated standardisation is
  applied (§4.3).
- **No individual-guest pricing.** Nothing here supports pricing a named
  guest, origin, or intermediary differently. `country`, `agent`, and
  `company` stay out of the analysis (Day 35 fairness precedent); rate
  cuts are aggregate operational slices only.
- **No "competitor set" overclaim** (§2.2): two properties in two different
  markets are a two-property comparison, not a comp set, and their gap mixes
  market, property, and mix effects.
- **No RevPAR, no occupancy.** There is no available-room denominator, no
  taxes/fees/F&B, and no currency (§2.2, §8). ADR and rate indices only.
- Deliverable: market pricing comparison dashboard (Streamlit, portfolio
  standard) + Power BI-ready pack (fact CSVs + DAX, no fabricated `.pbix`)
  + SQL queries with pandas parity + monthly ADR forecast scenario, with
  caveats visible in README, dashboard, and insights summary.

## 2. Data source — verified, reused (do not re-search)

### 2.1 Source facts carried from Day 34 §1 / Day 35 §1

- **Primary route:** TidyTuesday mirror (keyless, scriptable):
  `https://raw.githubusercontent.com/rfordatascience/tidytuesday/main/data/2020/2020-02-11/hotels.csv`
  — verified 2026-12-11: HTTP 200, 16,855,599 bytes, plain CSV, no auth.
  One download, retry with backoff, stop after 3 failed attempts; record
  SHA-256 + byte size + row count in `data_source.json`; flag, never
  silently accept, a changed hash on re-fetch.
- **Citation / licence:** Antonio, N., de Almeida, A. & Nunes, L. (2019).
  "Hotel booking demand datasets." *Data in Brief*, 22, 41–49.
  DOI 10.1016/j.dib.2018.11.126. Open access **CC BY 4.0** (PMC6297060);
  TidyTuesday repo is CC0 but the stricter upstream terms govern: attribute
  the authors + note CC BY 4.0 and the TidyTuesday mirror in README and
  `data/README.md`.
- **What it is:** real PMS bookings from two anonymised Portuguese hotels —
  H1 Resort Hotel, Algarve (**40,060** bookings) and H2 City Hotel, Lisbon
  (**79,330** bookings); **119,390 rows × 32 columns**, arrivals
  **2015-07-01–2017-08-31** (2015 = Jul–Dec only, 2017 = Jan–Aug only —
  never compare annual totals; §5.4). Hotel/customer identity deleted;
  room types are anonymised codes.
- **Extraction nuance (paper §1–2):** variable values were taken as of
  **the day prior to arrival** (from the booking change log where
  available). Cancelled bookings' attributes are "as last recorded before
  arrival", not what would have been consumed — one more reason booked-rate
  cuts are a sensitivity, not the headline (§3.2).
- **Columns used** (of the 32; full list Day 34 §1d): `hotel`,
  `is_canceled`, `reservation_status`, `lead_time`, arrival-date parts,
  `stays_in_weekend_nights`, `stays_in_week_nights`, `meal`,
  `market_segment`, `distribution_channel`, `reserved_room_type`,
  `deposit_type`, `customer_type`, `adr`. `assigned_room_type` is **not**
  used for rate-by-room-type: it is settled at/after check-in (Day 35
  leakage audit), so the guest-facing rate comparison uses
  `reserved_room_type`, the type chosen at booking. `country`/`agent`/
  `company` excluded per §1.

### 2.2 What "rate intelligence" can and cannot mean here (honesty core)

- **`adr` is the achieved/booked per-night rate as recorded in the PMS**
  (paper Table 1: sum of lodging transactions ÷ total staying nights for
  that booking). It is **NOT a published rack/BAR rate, NOT a scraped
  competitor rate, and NOT a rate quote for any future date.** The roadmap
  phrase "legally accessible published rates" is satisfied only in the
  weaker, honest sense: these are legally accessible *historical* rates
  from a published open dataset. The README/dashboard must say exactly
  that, in those terms, above the first chart — a reader must never leave
  believing live competitor shopping was done.
- **The two properties are the only "competitor set" available, and they
  are not competitors in any operational sense:** a resort in the Algarve
  and a city hotel in Lisbon serve different demand (leisure-seasonal vs
  city), different seasonality, different stay lengths. Any cross-property
  ADR gap therefore mixes **market + property + mix** effects and cannot be
  read as "Property X prices above/below its competitors". The honest
  framing is a **two-property rate-positioning comparison against their
  combined average** (§4.1), useful for demonstrating the method and for
  within-property questions (seasonality, room-type premiums, channel
  parity), which are the stronger findings.
- **Currency is not stated in the source** (Day 34 §1e.5). Report "currency
  units as recorded"; never label € or $.
- **No taxes, fees, commissions, F&B, refunds, or no-show charges** are in
  `adr` as documented, and channel economics (OTA commission etc.) are
  absent — so a channel ADR gap is a *gross achieved-rate* gap, never a
  net-revenue or profitability gap. State this wherever channel parity
  appears.
- **Vintage 2015–2017.** Rates, channel mix, and seasonality describe that
  window; nothing here is a current market rate for Portugal or anywhere
  else.

## 3. Rate metrics — precise definitions (planner fixes, coder implements)

### 3.1 Grain and weighting

- **Primary grain: arrival-cohort booking grain.** Each booking is
  attributed to its arrival month (2015-07 … 2017-08 = **26 complete
  arrival months**; July 2015 and August 2017 are complete *arrival*
  months). All of a booking's nights and rate stay with the arrival month.
  Rationale: booking conditions (lead time, channel, room type, deposit)
  are booking-level attributes; splitting them across stay nights would
  fabricate nightly variation the source does not contain (`adr` is one
  average per booking). Consequence, to be stated: monthly ADR here will
  differ slightly from Day 34's night-date-grain monthly ADR (which spreads
  stays across calendar nights and spills into Sep 2017); neither is
  "wrong", they answer different questions, and Day 36 numbers must never
  be presented as matching Day 34's.
- `nights = stays_in_weekend_nights + stays_in_week_nights`;
  booking rooms-revenue proxy = `adr × nights` (rooms only, §2.2).
- **Room-night-weighted ADR (headline):**
  `Σ(adr × nights) / Σ(nights)` over the slice. This is the industry ADR
  definition and the only mean ADR used for indices, premiums, and parity.
- **Booking-weighted mean ADR (secondary, always labelled):** plain
  `mean(adr)` over bookings. It over-weights 1-night stays; report it only
  alongside the headline to show the weighting effect, never alone.
- **Median booking ADR (robustness):** `median(adr)` over bookings in the
  slice, with booking n. Medians do not aggregate across slices — SQL and
  Power BI packs carry the sums/counts for weighted means and treat median
  as a precomputed reference column, never a DAX/SQL aggregation (§6, §7).

### 3.2 Realised vs booked population

- **Primary population = realised ADR:** `reservation_status = "Check-Out"`
  only (75,166 bookings before rate filters). Only these rates were
  actually achieved on a completed stay.
- **Sensitivity population = booked ADR:** all 119,390 bookings on the same
  filters. Cancelled/no-show bookings' `adr` was **never realised** (and
  deposit/refund terms vary), so booked ADR answers "what rate was on the
  books", not "what rate was achieved". Report booked alongside realised
  where the gap itself is informative (lead-time curve §4.4, deposit type
  §4.5, monthly trend), labelled every time; never average the two.
- **Cancellation selection effect (state wherever realised slices are
  compared):** realised ADR is a *survivor* rate. Slices with high
  cancellation (long lead time, Groups segment, TA/TO channel — Day 35
  rates) have their realised ADR computed over a selected minority of
  bookings. Always print slice booking n, realised n, and did-not-stay
  rate next to slice ADR so the selection is visible.

### 3.3 Outlier / eligibility policy (pre-registered; planner fixes exact rule)

Known quirks (Day 34 §1e.3, Day 35 §4): `adr` documented min **−6.38**
(Resort), max **5,400** (City); paper all-booking means/medians Resort
94.95/75, City 105.3/99.9. Day 34/35 audits measured: `adr ≤ 0` on 1,960
bookings overall, of which **1,067 are Check-Out** (771 City + 296 Resort;
2,781 room-nights); `adr > 1,000` on exactly **1 booking overall, 0
Check-Out**; zero-night bookings 715 overall, **680 Check-Out** (308 City
+ 372 Resort). Overlaps between these sets exist — coder audits the
cross-tab, never sums the counts.

**Recommended primary eligibility filter (both populations):**
`nights > 0 AND 0 < adr ≤ 1,000`, applied identically to numerator and
denominator, with an audit table (`cleaning_audit.csv`) reporting, per
hotel × population: bookings/room-nights excluded by each condition and
by the combined filter, and the excluded share. Notes:

- The upper bound excludes **zero** realised bookings on measured Day 34
  numbers, so it cannot move headline realised ADR; it exists to keep the
  single 5,400 booked value from distorting booked-ADR sensitivities. Say
  so — do not present the bound as if it trimmed the headline.
- `adr ≤ 0` realised bookings (1,067; includes complimentary-type stays —
  Complementary segment revenue proxy was near zero in Day 34) are real
  stays at no recorded rate. Excluding them from ADR is correct for a
  *rate* metric, but their count/share must be printed wherever ADR
  appears, and segment cuts must show the eligible share (a Complementary
  "ADR" over its few positive-rate bookings would be meaningless without
  it).
- No winsorising/capping in headline numbers (Day 34 precedent). A labelled
  sensitivity — ADR including `adr ≤ 0` stays — is optional if the planner
  wants it; the audit counts are not optional.
- Exact-duplicate rows are kept (Day 35: 35,129; can be legitimate separate
  bookings); count reported, never deduplicated.

## 4. Analysis design — roadmap dimensions

All cuts: per hotel first, combined second; room-night-weighted realised
ADR headline (§3), with booking n, realised room-nights, did-not-stay rate,
and median booking ADR. Small slices flagged, not hidden: recommend flag
`< 100` realised bookings (planner fixes threshold) and never rank flagged
slices.

### 4.1 By date — monthly ADR, index, seasonality, YoY

- Monthly realised ADR per hotel (26 arrival months) + combined-market ADR
  (room-night-weighted across both hotels that month).
- **Rate-positioning index:** `100 × hotel monthly ADR / combined monthly
  ADR`. Combined = 100 by construction; >100 means the property achieved
  above the two-property average that month. Because the combined average
  is room-night-weighted, it sits closer to whichever property sold more
  room-nights that month — state the weights or print monthly room-nights
  alongside. Also compute the whole-window index per hotel. This index is
  the honest replacement for a "competitor index / MPI-ARI-style" claim:
  same arithmetic, but the README must not call it ARI/MPI/RGI (those need
  a true comp set and occupancy) — call it "rate index vs combined
  two-property market (=100)".
- **Seasonality:** calendar-month profile per hotel (mean of the available
  years: Jul/Aug have 3 observations, other months 2 — print the count per
  month; seasonality claims rest on ≤3 points per month and must say so).
- **YoY matched months only:** Jul 2016–Aug 2017 vs same month prior year
  (14 matched months), % change with base ADR and room-nights printed.
  2015/2017 annual totals are partial and never compared (§2.1).
- Booked-ADR monthly line as sensitivity (dashed/labelled), to show whether
  the on-books rate led or lagged the realised rate.

### 4.2 By room type — reserved-room-type premiums

- Per hotel: realised ADR by `reserved_room_type` code, premium
  `100 × (ADR_code / ADR_base − 1)` where **base = the hotel's most
  frequent reserved code among eligible realised bookings** (planner
  confirms; expected to be the modal code, likely "A" — coder reports,
  never assumes). Print bookings, room-nights, share, median per code.
- **Codes are anonymised and property-specific:** code ordering is unknown
  (cannot call any code "deluxe"/"upgrade"), and the same letter at the two
  hotels is **not** the same room product — premiums are within-hotel only,
  never a cross-hotel same-letter comparison. Rare codes flagged per §4
  threshold.

### 4.3 Booking conditions I — channel parity and segment

- **Channel parity index:** per hotel, `100 × ADR_channel / ADR_Direct`
  (`distribution_channel`: TA/TO, Direct, Corporate, GDS, Undefined).
  Direct = 100. Known structure (Day 34): TA/TO dominates (City 68,945
  bookings, Resort 28,925); Direct 6,780/7,865; Corporate 3,408/3,269;
  **GDS exists only at City (193 bookings; absent at Resort — report as
  absent, never 0)**; **Undefined channel = 5 bookings total** (4 City +
  1 Resort) — keep in audit, exclude from parity ranking as flagged-small.
- **Segment ADR:** same table by `market_segment` (Online TA, Offline
  TA/TO, Direct, Groups, Corporate, Complementary, Aviation, Undefined).
  Channel and segment taxonomies overlap but are not identical (Day 34
  precedent) — show both, never merge. Known: Undefined segment = 2
  bookings (City); Complementary 743 and Aviation 237 overall (Day 35 Q4);
  Groups did-not-stay rate 61.1% — realised Groups ADR is a heavily
  selected survivor rate (§3.2). Complementary eligible-share warning (§3.3).
- **Composition caveat + one standardisation sensitivity (recommended):**
  crude parity gaps mix date/room-type/lead-time mix. Recommend one
  labelled sensitivity: arrival-month-standardised channel ADR (reweight
  each channel's monthly ADR to the pooled monthly room-night distribution,
  per hotel), reported next to crude parity. If planner cuts it for scope,
  the crude-only caveat sentence becomes mandatory in every parity display.
  Either way: gross rate gap only, no commission/net reading (§2.2), no
  causal "channel causes rate" wording.

### 4.4 Booking conditions II — lead-time pricing curve

- Lead-time bands (reuse Day 35 exactly): 0–7, 8–30, 31–90, 91–180,
  181–365, 366+ days. Per hotel × band: realised ADR, booked ADR,
  did-not-stay rate (Day 35 anchors overall: 9.6% at 0–7 rising to 67.7%
  at 366+), bookings, room-nights.
- Interpretation rule: the realised curve is a survivor curve and the
  booked curve is an on-books curve; the gap between them at long lead
  times is largely cancellation selection, not a pricing lever. No
  "book early/late to get rate X" advice to guests and no causal pricing
  recommendation — descriptive only. Note `lead_time` is days from booking
  entering the PMS to arrival (documented range 0–737).

### 4.5 Booking conditions III — deposit, meal, customer type, weekend, stay length

- **Deposit type** (No Deposit / Non Refund / Refundable): report booked
  ADR as the informative cut and realised ADR only with its tiny-n warning
  — Day 35 Q1: Non Refund 14,587 bookings, **99.36% did not stay**, so
  realised Non Refund ADR rests on ~1% of its bookings and must be flagged
  small/selected, never compared naively with No Deposit. Refundable is
  tiny overall (162 bookings). Deposit is a policy variable: association
  only, never "requiring deposits raises/lowers rate or cancellations".
- **Meal** (BB / HB / FB / SC / Undefined): realised ADR per hotel with n;
  Undefined kept as its own flagged category (count not yet measured —
  coder audits), never silently merged. Meal-plan ADR gaps partly reflect
  rate-plan bundling, not room-rate differences — say so.
- **Customer type** (Transient / Transient-Party / Contract / Group):
  realised ADR + did-not-stay rate (Day 35 overall n: Transient 89,613;
  Transient-Party 25,124; Contract 4,076; Group 577).
- **Weekend vs weekday:** booking-level exposure categories — all-weekend
  nights, mixed, all-weekday nights (from `stays_in_weekend_nights` vs
  total nights) — per hotel. Do **not** split a booking's single `adr`
  into invented weekend/weekday nightly prices. (Arrival-weekday cut may
  be a dashboard table if planner wants it, labelled as arrival day, not
  stay-night price.)
- **Length of stay:** bands 1, 2, 3, 4–5, 6–7, 8–14, 15+ nights (zero-night
  excluded by §3.3, audited), realised ADR per hotel — longer stays
  typically dilute per-night rate; descriptive only, composition (resort
  leisure vs city) stated.

## 5. Forecasting component (core skill) — monthly realised ADR scenario

- **Target:** monthly room-night-weighted realised ADR per hotel, 26
  arrival months (2015-07–2017-08). **Forecast horizon: Sep–Dec 2017**
  (h = 1–4), labelled **scenario, not promise** everywhere it appears.
  Sep–Dec each have 2 historical observations (2015, 2016); Jul/Aug have
  3, all other months 2 — the seasonal evidence base is thin and the
  interval must show it.
- **Candidate methods (recommend exactly these two, no new dependency):**
  1. **Seasonal-naive with drift:** forecast = same month last year ×
     (1 + mean YoY growth over the matched months available at the
     origin), with plain seasonal-naive (no drift) reported as the
     no-trend reference. Day 34 monthly ADR rose strongly YoY into 2017,
     so plain seasonal-naive is expected to under-forecast if trend
     persisted — the backtest, not intuition, decides.
  2. **Damped-trend exponential smoothing with additive seasonality**
     (Holt-Winters form, period 12, damped trend), implemented in original
     code with bounded grid search on one-step errors (numpy only;
     `statsmodels` is not in the pinned stack — do not add it without a
     plan change). Log-ADR variant acceptable if planner prefers
     multiplicative seasonality; state the choice.
- **Backtest (rolling origin, expanding window):** origins monthly from
  the first origin with ≥14 training months (forecast from 2016-09) through
  the last origin whose h=4 lands in-sample (2017-04 origin → Aug 2017);
  horizons h = 1–4 scored separately and pooled. Metrics: MAE, RMSE, MAPE
  (and/or sMAPE — planner fixes), per hotel per method, plus empirical
  interval coverage. **Headline method per hotel = backtest winner on the
  pre-registered primary metric** (recommend pooled-horizon MAPE); report
  the loser's numbers too — no cherry-picking, no refitting the choice
  after seeing Sep–Dec outputs.
- **Intervals:** empirical, from backtest residuals (e.g. 80% interval from
  h-specific residual quantiles, widened if coverage in backtest is poor —
  planner fixes exact construction). With ≤8 backtest origins, intervals
  are indicative; label them "backtest-residual interval (few origins)".
- **Honesty limits:** 26 points, 2 seasonal cycles, partial calendar years
  at both ends of the window, no drivers (events, supply, competitor
  pricing, macro) — the forecast extrapolates the property's own achieved
  rate pattern only. Never present as a pricing recommendation for
  Sep–Dec 2017 or any current date.

## 6. SQL component (core skill) — Q1–Q8 with pandas parity

Stdlib `sqlite3`, in-memory, over the slim booking extract (Day 34/35
`src/sql_queries.py` precedent). Every query filters the §3.3-eligible
realised population unless stated, returns booking n and room-nights with
every ADR, and has a pandas twin cross-checked by a parity test (exact
counts, ADR to stated tolerance). Median ADR is pandas-only (§3.1) — SQL
returns the sums/counts from which weighted means derive.

| ID | Query |
|---|---|
| Q1 | Monthly ADR + rate index per hotel (window: combined-month ADR via `SUM(...) OVER (PARTITION BY month)`) |
| Q2 | YoY matched-month ADR change (`LAG(adr, 12) OVER (PARTITION BY hotel ORDER BY month)`, matched months only) |
| Q3 | Reserved-room-type ADR + premium vs hotel base code (base identified in-query or passed as parameter — planner fixes) |
| Q4 | Channel parity index vs Direct, per hotel (Direct ADR via conditional aggregate / self-join) |
| Q5 | Market-segment ADR + eligible share + did-not-stay rate |
| Q6 | Lead-time band curve: booked ADR, realised ADR, did-not-stay rate (`CASE` bands, §4.4) |
| Q7 | Booking conditions long table: deposit type / meal / customer type ADR + n + did-not-stay rate |
| Q8 | Weekend-exposure × length-of-stay-band ADR (`CASE` categories, §4.5) |

## 7. Power BI pack (core skill) — fact design + DAX, no fabricated .pbix

Power BI cannot run in this repo/CI; deliverable is star-schema-ready CSVs
+ `docs/power_bi_measures.md` with paste-ready DAX (Day 34/35 precedent).
**No `.pbix` is built, tested, or claimed.**

- **Fact 1 — `powerbi_fact_rate_monthly.csv`:** grain arrival_month ×
  hotel × distribution_channel × market_segment × reserved_room_type
  (realised-eligible population; booked population as a `population`
  column value if planner wants both in one fact — recommend yes, with
  every measure filtering explicitly). Additive columns only:
  `bookings`, `room_nights`, `sum_adr_nights` (= Σ adr×nights),
  `sum_adr` (= Σ adr, for booking-weighted mean), `did_not_stay_bookings`
  (booked rows) / eligible-share inputs. **No precomputed ADR column as a
  measure source** — ADR must derive from sums so slicers stay correct;
  median ADR, if included, is a labelled non-additive reference table.
- **Fact 2 — `powerbi_fact_forecast_monthly.csv`:** month × hotel ×
  method: actual ADR (in-sample months), forecast ADR, interval low/high,
  `is_forecast` flag, backtest MAPE reference. Actual and forecast never
  in one unlabelled column.
- **Dimensions:** DimDate (month), DimHotel, DimChannel, DimSegment,
  DimRoomType (code only, "anonymised code" label) — small CSVs or
  documented as derivable from fact columns (planner fixes; no clutter).
- **DAX measures to define:** Realised ADR
  (`DIVIDE(SUM(sum_adr_nights), SUM(room_nights))` with population filter),
  Booking-Weighted Mean ADR, Rate Index vs Market
  (`REMOVEFILTERS`/ALL on hotel, same month), Channel Parity vs Direct
  (`CALCULATE` with channel = "Direct"), Room-Type Premium vs Base, YoY ADR
  % (`DATEADD` −12 months, matched-month note), Did-Not-Stay Rate,
  Eligible Share. Each measure doc entry carries its caveat line (currency
  units, gross rate, two-property market, realised vs booked).

## 8. Dashboard, charts, and caveats list

**Dashboard (Streamlit):** tabs — (1) Overview: KPI tiles (realised ADR per
hotel, whole-window rate index, eligible bookings/room-nights, did-not-stay
rate) + monthly ADR/index chart + caveat banner; (2) Date & forecast:
seasonality, YoY table, Sep–Dec 2017 scenario with intervals and backtest
scores; (3) Room type: premium table/chart per hotel; (4) Booking
conditions: channel parity, segment, lead-time curve, deposit/meal/
customer/weekend/LOS tables; (5) Methods & caveats: definitions (§3),
population/filter audit, full caveat list. Filters: hotel, population
(realised headline / booked sensitivity, with on-screen warning when
booked is selected), month range. Every ADR display shows n/room-nights
and "currency units as recorded".

**Charts (5 PNGs, legible, to scale, n printed):**

1. `01_monthly_adr_index.png` — monthly realised ADR per hotel + combined
   (top) and rate index vs combined = 100 (bottom panel).
2. `02_room_type_premium.png` — within-hotel room-type premium % vs base
   code, diverging bars, small-n codes flagged.
3. `03_channel_parity_segment.png` — channel parity index vs Direct = 100
   per hotel + segment ADR panel (gross-rate caveat in caption).
4. `04_lead_time_curve.png` — realised vs booked ADR by lead-time band with
   did-not-stay rate overlay (selection effect visible).
5. `05_adr_forecast.png` — monthly realised ADR history + Sep–Dec 2017
   scenario forecast with interval per hotel; backtest MAPE annotated.

**Caveats list (must appear in README + dashboard methods tab + insights
summary, in substance):**

1. Two properties only, in different markets (Algarve resort vs Lisbon
   city) — not a competitor set; cross-property gaps mix market, property,
   and mix effects.
2. `adr` is achieved/booked per-night rate from PMS records — not a
   published rack/BAR rate, not scraped/live competitor pricing, not a
   future quote. No scraping was done.
3. Cancelled/no-show rates were never realised; booked ADR is an on-books
   sensitivity. Realised ADR is a survivor rate — selection differs by
   slice (lead time, segment, channel, deposit).
4. No occupancy denominator → no occupancy %, no RevPAR, no MPI/ARI/RGI.
5. Currency unstated — currency units as recorded; no €/$.
6. No taxes/fees/commissions/F&B/refunds — channel gaps are gross, not net
   revenue or profit.
7. 2015-07–2017-08 vintage, partial years 2015/2017, ≤3 observations per
   calendar month; forecast is a backtested scenario on 26 points, not a
   promise or pricing recommendation.
8. Room-type codes anonymised/property-specific — within-hotel premiums
   only, no product ranking, no cross-hotel same-letter comparison.
9. Rate filters (§3.3) exclude `adr ≤ 0` / zero-night / `adr > 1,000`
   bookings from ADR with audited counts; complimentary-type stays sit in
   the excluded set.
10. Associations only — no causal claim that changing channel, segment,
    deposit, lead-time, or meal mix would change ADR; no individual-guest
    pricing use.

## 9. Anchors, sanity checks, and quirks for the coder

**Assert on first run (fail loudly, never adjust silently):**

- Shape 119,390 × 32; Resort 40,060 / City 79,330; arrivals within
  2015-07-01–2017-08-31; 26 arrival months.
- `is_canceled = 1` total 44,224 (37.0%) = Canceled 43,017 + No-Show 1,207;
  Check-Out 75,166; `is_canceled = 0` ⇔ Check-Out. Resort did-not-stay
  11,122 (27.8%), City 33,102 (41.7%).
- `adr` overall min −6.38, max 5,400; `adr ≤ 0` 1,960 bookings (1,067
  Check-Out); `adr > 1,000` 1 booking, 0 Check-Out; zero-night 715
  (680 Check-Out). (Day 34/35 measured audits; re-measure and report any
  drift rather than forcing agreement.)
- Magnitude check only (different grain, §3.1 — must **not** be forced to
  match): Day 34 night-grain realised ADR City 107.92, Resort 97.60,
  combined 103.05; occupied room-nights 255,040. Day 36 arrival-cohort
  ADR should be the same order of magnitude; a large divergence is a bug
  to investigate, a small one is expected and explained.
- Channel/segment structure: TA/TO 97,870 bookings overall; Direct channel
  14,645; GDS 193 (City only); Undefined channel 5; Undefined segment 2;
  Non Refund deposit 14,587 with 99.36% did-not-stay; Refundable 162.
- Index identity: combined-market index = 100 every month; room-night
  weighted average of hotel indices = 100 (within rounding) — unit-test
  this. Parity identity: Direct = 100. Premium identity: base code = 0%.

**Quirks (handle explicitly, report counts, never silently drop):**

1. `adr ≤ 0`, `adr > 1,000`, zero-night bookings — §3.3 filter + audit
   cross-tab per hotel × population.
2. `Undefined` values: channel (5), segment (2), meal (count unmeasured —
   audit it); kept as flagged categories, excluded from rankings.
3. `NULL` strings in `agent`/`company`/`country` mean not-applicable
   (paper, explicit) — columns unused here, but parser must not choke;
   `children` missing on 4 rows (Day 35) if party fields are parsed.
4. Exact duplicates kept and counted (Day 35: 35,129).
5. Partial years + hard edges (§2.1); YoY restricted to 14 matched months;
   seasonality ≤3 obs/month.
6. Day-prior attribute snapshot (§2.1): cancelled bookings' conditions are
   as-last-recorded, reinforcing booked-ADR-as-sensitivity.
7. Data-commit design follows Day 34 §3: raw 16.9 MB CSV git-ignored by
   exact path and deleted before validate; committed slim gzip extract
   split by arrival year (each <1 MB, day `data/` <5 MB), deterministic
   (`mtime=0`, stable sort); offline rebuild byte-identical. Slim columns:
   only those §2.1 uses (planner finalises). Attribution travels with the
   extract in `data/README.md`.
8. Fallback if fetch fails after 3 attempts: locally cached download if
   present, else clearly labelled synthetic (seed 42, `data_source.json`
   `synthetic: true`, never overwriting live outputs, never presented as
   findings) — Day 34 §4 / Day 35 §6 precedent. Not expected: route is
   verified live and keyless.

## 10. Deliverable shape (for the planner)

Mirror Days 34–35: `src/` (pipeline, rate-metrics module, forecast module,
SQL parity queries, charts, Streamlit app), `tests/`,
`notebooks/analysis.ipynb`, `outputs/charts/` (5 PNGs, §8),
`outputs/insights_summary.md`, `screenshots/dashboard.png`, `docs/`
(rate/KPI definitions + Power BI measures), committed slim gzip raw
extracts, processed CSVs (monthly ADR/index, room-type premiums, channel
parity, segment, lead-time curve, booking-conditions table, forecast +
backtest, cleaning audit, Power BI facts). Pinned stack precedent (Day 35
`requirements.txt`, coder verifies exact venv versions): pandas, numpy,
matplotlib, plotly, streamlit, requests, pytest, pytest-cov, jupyter,
nbformat — **no scikit-learn/scipy needed** unless planner justifies;
forecast is numpy-only (§5). Offline rebuild from committed slim extract
byte-identical.

## 11. Decisions left to the planner (fix before coding)

1. Exact eligibility rule confirmation (§3.3 recommendation) + whether the
   include-`adr ≤ 0` sensitivity line is published.
2. Small-slice flag threshold (§4) and base room-type code rule (§4.2).
3. Month-standardised channel parity: include (§4.3) or crude-only with
   mandatory caveat.
4. Forecast: log vs level Holt-Winters, grid bounds, primary backtest
   metric, interval construction (§5).
5. SQL Q3 base-code handling; Power BI fact population column and dimension
   CSVs vs documented derivation (§6–§7).
6. Slim-extract column list and split (§9.7); file tree and success
   checklist per AGENTS.md.
