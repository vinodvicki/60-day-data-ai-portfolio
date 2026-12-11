# Day 34 — Hotel Revenue Performance Dashboard: Research Brief

**Status:** VERIFIED — researcher stage complete, 2026-12-11 (probes ~13:56–13:59 UTC; HEAD / small-range requests only, full dataset NOT downloaded — fetching is the coder's job).
**Roadmap entry:** "Hotel Revenue Performance Dashboard — Calculate occupancy, ADR, RevPAR, cancellations, channel mix, and changes by day/week. GitHub deliverable: Hotel executive dashboard with KPI definitions." Block skills: Power BI, operational KPIs, SQL, forecasting. Suggested data: public hotel booking demand dataset; synthetic hotel operating data.
**Business question:** For two real hotels, how do occupied room-nights, ADR, rooms-revenue proxy, cancellations and channel/market mix move by day and week — and where is demand leaking (cancellations, channel dependence, weak weekdays) so a revenue manager can act?
**Scope:** Descriptive operational KPIs ONLY. No causal claims (a channel/segment/deposit type associated with cancellations is not thereby proven to *cause* them), no cancellation-prediction ML model (that is a different project; the dataset was built for it, but Day 34 is a KPI dashboard). One labelled seasonal-naive benchmark is allowed (§2.6). **The occupancy/RevPAR honesty rule in §2.1 governs every chart, table and sentence.**

## 1. Data source — verified (one lean pass)

**Decision: use the real Hotel Booking Demand data. No synthetic primary data, no Kaggle account, no API key.** A legally clean, keyless, scriptable route exists (TidyTuesday mirror of the CC BY paper's data, §1a); the original supplementary files are also reachable keyless via Europe PMC (§1b) as provenance fallback.

### 1a. PRIMARY fetch route — TidyTuesday combined CSV (GitHub raw, no account/key)

- **URL (canonical, from the TidyTuesday readme itself):**
  `https://raw.githubusercontent.com/rfordatascience/tidytuesday/main/data/2020/2020-02-11/hotels.csv`
  The older `master` branch path returns the identical file; use `main`.
- **Verified 2026-12-11:** `curl -I` → **HTTP 200, `Content-Length: 16,855,599` bytes** (both `main` and `master`). Range request `bytes 0-2047` → header row + first data rows, plain CSV, no auth, no redirect to a login.
- **Readme / data dictionary:** `https://raw.githubusercontent.com/rfordatascience/tidytuesday/main/data/2020/2020-02-11/readme.md` — HTTP 200, 7,549 bytes. It states: "The data this week comes from an open hotel booking demand dataset from Antonio, Almeida and Nunes, 2019", links the ScienceDirect paper, gives the full 32-variable dictionary, and shows its cleaning script: read `H1.csv` + `H2.csv`, snake-case the column names, add a `hotel` label ("Resort Hotel" / "City Hotel"), row-bind. That is the entire transformation vs the original — no rows added or dropped. (Provenance fact only; write all Day 34 code from scratch, do not copy that script.)
- **Shape (documented, to be asserted by the coder after fetch): 119,390 rows × 32 columns** = H1 Resort Hotel 40,060 + H2 City Hotel 79,330 (paper abstract, §1c). Original files have 31 variables each; the 32nd is the added `hotel` label.
- **Rate limits:** none published for raw.githubusercontent.com; one download, retry with backoff, stop after 3 failed attempts (then §4 fallback). Record SHA-256 + byte size + row count in `data_source.json` at fetch time; if a future re-fetch hash differs, flag it, never silently accept changed upstream data.

### 1b. Original-source route (provenance / fallback) — Europe PMC supplementary files

- `https://www.ebi.ac.uk/europepmc/webservices/rest/PMC6297060/supplementaryFiles` — verified 2026-12-11: range request → **HTTP 200, `Content-Type: application/zip`, `Content-Disposition: attachment; filename="PMC6297060_SupplementaryFiles.zip"`, zip magic bytes present**, no account/key. No `Content-Length` was returned (chunked), so total size is unverified — the coder measures it if this route is ever used.
- The paper's supplementary material (PMC listing): `mmc1.pdf` (71.1 KB, transparency document), `mmc2.zip` (1.3 MB), `mmc3.zip` (1 MB), `mmc4.zip` (944 B) — "Data is supplied with the paper"; type of data "Text files and R objects". Which zip holds H1 vs H2 was **not** verified (that needs the download — coder's job, only if §1a fails).
- **Do NOT script the PMC direct links** `https://pmc.ncbi.nlm.nih.gov/articles/instance/6297060/bin/mmc2.zip` (etc.): verified 2026-12-11, they return **HTTP 200 with a 1,817-byte HTML "Preparing to download …" proof-of-work interstitial, not the zip**, for both HEAD and range GET. A pipeline that "succeeds" there would save HTML as data. Europe PMC (§1b) or TidyTuesday (§1a) are the scriptable routes.
- Paper DOI `https://doi.org/10.1016/j.dib.2018.11.126` → HTTP 302 to Elsevier's linking hub (ScienceDirect) — fine for humans citing the paper, not a data endpoint.

### 1c. The dataset itself (Antonio, de Almeida & Nunes 2019)

- **Citation:** Antonio, N., de Almeida, A. & Nunes, L. (2019). "Hotel booking demand datasets." *Data in Brief*, 22, 41–49. DOI 10.1016/j.dib.2018.11.126. Open-access copy: PMC6297060 (`https://pmc.ncbi.nlm.nih.gov/articles/PMC6297060/`).
- **What it is:** real bookings extracted from the Property Management System (PMS) SQL databases of **two anonymised hotels in Portugal: H1, a resort hotel in the Algarve (40,060 bookings), and H2, a city hotel in Lisbon (79,330 bookings)**. Hotel/customer identification was deleted; room types, agents and companies are codes/IDs only.
- **Coverage: bookings due to arrive 2015-07-01 to 2017-08-31** (793 arrival dates), including bookings that arrived and bookings that were cancelled. Note the partial years: 2015 is Jul–Dec only, 2017 is Jan–Aug only — **never compare annual totals across 2015/2016/2017** (§2.5).
- **Extraction nuance (paper §1–2):** variable values were taken as of **the day prior to arrival** (from the booking change log where available) to avoid leakage for the authors' cancellation-prediction purpose. The authors warn that some variables (adults, children, nights, meal, country, assigned room type) are distributed differently for cancelled vs non-cancelled bookings, partly because attributes change at/after check-in. For KPI work this means: cancelled-booking attributes are "as last recorded before arrival", not necessarily what would have been consumed.
- **Licence:** the paper is **open access under CC BY 4.0** ("© 2018 The Authors … CC BY license (http://creativecommons.org/licenses/by/4.0/)", PMC6297060) and the data is supplied with the paper. The TidyTuesday repository's own `LICENSE` file is **CC0 1.0 Universal** (verified 2026-12-11: HTTP 200, 7,048 bytes, "CC0 1.0 Universal"). A mirror's repo licence does not erase the upstream terms, so **comply with the stricter one: attribute Antonio, de Almeida & Nunes (2019), *Data in Brief* 22:41–49, DOI above, and note the CC BY 4.0 licence + TidyTuesday mirror** in README and `data/README.md`. No other restriction found; commercial/portfolio use with attribution is permitted under CC BY 4.0.

### 1d. Columns (32, combined file — header verified by range request)

`hotel, is_canceled, lead_time, arrival_date_year, arrival_date_month, arrival_date_week_number, arrival_date_day_of_month, stays_in_weekend_nights, stays_in_week_nights, adults, children, babies, meal, country, market_segment, distribution_channel, is_repeated_guest, previous_cancellations, previous_bookings_not_canceled, reserved_room_type, assigned_room_type, booking_changes, deposit_type, agent, company, days_in_waiting_list, customer_type, adr, required_car_parking_spaces, total_of_special_requests, reservation_status, reservation_status_date`

Definitions that matter for KPIs (paper Table 1 + TidyTuesday dictionary, agreeing):

| Column | Meaning / KPI relevance |
|---|---|
| `hotel` | "Resort Hotel" (H1, Algarve) or "City Hotel" (H2, Lisbon) — added by TidyTuesday |
| `is_canceled` | 1 = booking was cancelled, 0 = not. **Includes no-shows** (see §1e) |
| `lead_time` | Days between booking entering the PMS and arrival (0–737 H1, 0–629 H2) |
| `arrival_date_year/month/week_number/day_of_month` | Arrival date in pieces; month is the English month **name** — construct a real date and validate (e.g. against week number), never sort by month name |
| `stays_in_weekend_nights` / `stays_in_week_nights` | Weekend (Sat/Sun) nights and week (Mon–Fri) nights stayed **or booked to stay**; sum = length of stay in nights. Maxima: weekend 19 (H1) / 16 (H2), week 50 / 41 |
| `adults`, `children`, `babies` | Party composition (children = payable + non-payable). Outliers exist: adults max 55 (H1), children max 10 (H1), babies max 10 (H2) |
| `meal` | BB / HB / FB / SC / Undefined |
| `country` | Guest country of origin, ISO 3166-3 alpha-3 (PRT largest in both hotels) |
| `market_segment` | e.g. Online TA, Offline TA/TO, Direct, Groups, Corporate, Complementary, Aviation, Undefined (TA = travel agent, TO = tour operator) |
| `distribution_channel` | TA/TO, Direct, Corporate, GDS, Undefined |
| `is_repeated_guest`, `previous_cancellations`, `previous_bookings_not_canceled` | Guest history flags/counts (0 when no customer profile) |
| `reserved_room_type`, `assigned_room_type` | Anonymised room-type codes (A, B, C, …); assigned can differ from reserved (overbooking / guest request) |
| `booking_changes` | Number of amendments before check-in/cancellation (max 21) |
| `deposit_type` | No Deposit / Non Refund / Refundable, derived from payments before arrival/cancellation |
| `agent`, `company` | Anonymised IDs; the string **`NULL` means "not applicable", not missing** (paper, explicit) |
| `days_in_waiting_list` | Days on waiting list before confirmation (max 391) |
| `customer_type` | Transient / Transient-Party / Contract / Group |
| `adr` | **Average Daily Rate for the booking = sum of lodging transactions ÷ total staying nights** — i.e. a **per-night** rate for that booking, not a stay total. See quirks §1e |
| `required_car_parking_spaces`, `total_of_special_requests` | Counts (parking max 8; special requests max 5) |
| `reservation_status` | Check-Out / Canceled / No-Show (last status) |
| `reservation_status_date` | Date the last status was set (cancellation date or check-out date). Documented range: H1 2014-11-18–2017-09-14, H2 2014-10-17–2017-09-07 |

**There is no room-inventory / capacity column, no total-rooms figure for either hotel, no taxes/fees/F&B revenue, and no currency column.** Those absences drive §2.1 and the currency rule in §1e.

### 1e. Known quirks — handle explicitly, report counts, never silently drop

1. **`is_canceled` includes no-shows.** Paper Tables 3/6: Check-Out 28,938 (H1) + 46,228 (H2) = **75,166**; Canceled 10,831 + 32,186 = **43,017**; No-Show 291 + 916 = **1,207**; and 43,017 + 1,207 = **44,224** = `is_canceled = 1` total (11,122 H1 + 33,102 H2). So `is_canceled = 0` ⇔ Check-Out exactly. Occupied room-nights must be built from Check-Out bookings only; cancellation reporting should split Canceled vs No-Show.
2. **Documented cancellation rates:** H1 11,122/40,060 = **27.8%**, H2 33,102/79,330 = **41.7%**, combined 44,224/119,390 = **37.0%** (by arrival cohort). These are sanity anchors for the coder's first run.
3. **`adr` outliers and invalid values.** Paper Tables 4/7: H1 adr mean 94.95, median 75, min **−6.38**, max 508; H2 mean 105.3, median 99.9, min **0**, max **5,400**. Negative and zero ADRs exist (the first rows of the CSV already show `adr = 0`); a single 5,400 value will visibly distort a daily ADR. Rule in §2.3.
4. **Zero-night bookings exist** (`stays_in_weekend_nights + stays_in_week_nights = 0`, visible in the first CSV rows, with `adr = 0`). They contribute no room-nights and must be excluded from every per-night denominator, with their count reported.
5. **Currency is not stated in the paper** (no euro/dollar mention in the PMC full text). Portugal implies euros, some secondary write-ups say dollars — neither is documented. **Report ADR/revenue in "currency units as recorded" (or just the number with the ADR definition); do not label € or $.** State this limitation in the README.
6. **`NULL` strings** in `agent`/`company` (and check `country`) mean not-applicable (paper, explicit) — parse as a category / NaN deliberately, and never let a CSV reader turn the whole column into floats-with-NaN unnoticed. `Undefined` categories also occur (meal, market segment, channel).
7. **Cancelled vs non-cancelled attribute shift** (§1c): do not interpret cancelled bookings' party/meal/room attributes as consumed demand.
8. **Partial years + hard edges:** arrivals start 2015-07-01 and end 2017-08-31. Stays arriving in late Aug 2017 extend into Sep 2017 (status dates run to 2017-09-14); stays that began before 2015-07-01 are absent. Daily series at both edges are therefore truncated — flag the first/last partial weeks in weekly charts.
9. **Duplicates:** identical-looking rows can be legitimate separate bookings (same hotel/date/rate/party). Do not deduplicate on all columns without evidence; if exact duplicates are counted, report the count and keep them unless the planner decides otherwise with a stated reason.

## 2. KPI definitions — the honesty core of this day

### 2.1 Occupancy and RevPAR: NOT directly observable — three labelled options

Booking data records rooms **sold**, never rooms **available**. Neither hotel's room count is in the dataset or the paper. Therefore **true occupancy % and true RevPAR cannot be computed from this data, and no chart, table, README sentence or dashboard tile may present an occupancy % or RevPAR as observed.** The roadmap asks for occupancy/RevPAR; the honest deliverable is:

| Option | Definition | Labelling rule |
|---|---|---|
| **(a) Occupied room-nights (observed — headline)** | Per hotel per night-date: count of Check-Out bookings covering that night (§2.2) | Call it "occupied room-nights". This is the real, observed demand volume |
| **(b) Occupancy index (proxy)** | Daily occupied room-nights ÷ a stated reference (e.g. the hotel's 95th-percentile daily room-nights over the full window, or its peak 28-day average), × 100 | Call it "occupancy index (peak-period = 100)", print the reference value and window on the chart. Never "% occupancy" |
| **(c) Scenario occupancy / scenario RevPAR (assumption-driven)** | Occupied room-nights ÷ (assumed rooms × days); scenario RevPAR = revenue proxy ÷ (assumed rooms × days) = ADR × scenario occupancy. Assumed rooms is an explicit input (dashboard slider / stated scenario table, e.g. three capacities per hotel) | Every instance labelled "scenario — assumes N rooms (not in source data)". If assumed rooms < max daily occupied room-nights, occupancy exceeds 100% — the dashboard must flag that assumption as impossible for that hotel |

The KPI-definitions deliverable (roadmap: "hotel executive dashboard with KPI definitions") must contain this table in substance, so an executive reader cannot mistake (b)/(c) for measured occupancy/RevPAR. A short "what we would need for true occupancy/RevPAR: daily available-room inventory per hotel (rooms in service, out-of-order rooms)" note belongs in the README limitations.

### 2.2 Time grains — two, kept separate

- **Night-date grain (for occupied room-nights, ADR, revenue proxy):** expand each Check-Out booking over the nights `[arrival_date, arrival_date + nights)`; each covered date gets 1 occupied room-night and `adr` currency units of revenue proxy. This attributes month-boundary stays correctly. (Attributing all nights/revenue to the arrival date is simpler but distorts daily/weekly/monthly edges — if the planner chooses it for any cut, label that cut "by arrival date".)
- **Arrival-cohort grain (for bookings, cancellations, lead time, channel/segment mix of demand):** group by arrival date/week/month. Cancellation rate by arrival cohort answers "of bookings due to arrive that week, how many never stayed?" A secondary cut by `reservation_status_date` (when cancellations actually happened) is allowed if labelled as such — the two answer different questions and must not be mixed in one series.
- **Weeks:** ISO weeks (Monday start) or 7-day rolling windows — pick one, state it, flag partial first/last weeks (window starts Wed 2015-07-01, ends Thu 2017-08-31).

### 2.3 ADR and revenue proxy

- `nights = stays_in_weekend_nights + stays_in_week_nights`; `adr` is already per-night for the booking (paper Table 1).
- **Booking revenue proxy = `adr × nights`** (rooms revenue only — no F&B, taxes, fees, refunds or no-show charges are in the data; never call it "total revenue").
- **ADR (any slice) = Σ(adr × nights) ÷ Σ(nights)** over Check-Out bookings in the slice — night-weighted, never the plain mean of booking `adr` values (that over-weights 1-night stays). Report the plain median booking ADR alongside as a robustness figure.
- **Invalid-rate rule (planner to confirm, researcher recommendation):** headline ADR/revenue excludes Check-Out bookings with `nights = 0` or `adr ≤ 0` from **both** numerator and denominator, with the excluded count and share printed wherever ADR appears; a sensitivity line shows ADR including them. Extreme high values (documented max 5,400) stay in the headline but a labelled sensitivity excluding `adr > 1,000` (threshold stated in advance, count reported) shows their influence. No silent winsorising/capping in headline numbers.
- Cancelled/no-show bookings contribute **zero** occupied room-nights and zero revenue proxy. Their `adr × nights` may be reported separately as "cancelled room-night value at booked rate (proxy)" — labelled as booked value not realised revenue, since deposit/refund terms vary (`deposit_type`).

### 2.4 Cancellation, channel mix and supporting KPIs

| KPI | Definition |
|---|---|
| Cancellation rate | `mean(is_canceled)` by arrival cohort (day/week/month), per hotel; split Canceled vs No-Show via `reservation_status` |
| Cancelled room-nights | Σ nights over `is_canceled = 1` bookings in cohort — demand that was on the books and vanished |
| Channel mix | Shares of (i) bookings, (ii) occupied room-nights, (iii) revenue proxy, by `distribution_channel` **and** by `market_segment` (the two taxonomies overlap but are not identical — e.g. Online TA segment vs TA/TO channel; show both, don't merge them) |
| Cancellation rate by channel/segment/deposit/lead-time bucket | Same rate within slice, with slice n printed; small slices flagged. Association only — no causal wording |
| Lead time | Median + IQR by hotel/cohort/channel (mean is skewed: documented overall mean ≈ 104 days vs median 69) |
| Length of stay | Nights per Check-Out booking, median + distribution; weekend-night share |
| Guests per occupied room | Σ(adults+children+babies) ÷ occupied room-nights (Check-Out only; note party-size outliers §1d) |
| Repeat-guest share, special requests per booking, parking spaces per booking | Simple shares/means by hotel/cohort — supporting operational colour |
| Room-type mix / upgrade proxy | Reserved vs assigned room-type shares; share where assigned ≠ reserved (labelled "room-type change", not "upgrade" — code ordering is anonymised, so direction is unknowable) |
| Top origin countries | Booking/room-night share by `country` (top 10 + Other), per hotel |

### 2.5 Changes by day/week (roadmap requirement)

- Daily series per hotel: occupied room-nights, ADR, revenue proxy, arrivals, cancellation rate (arrival cohort). Daily cancellation rate is noisy — show 7-day rolling mean alongside.
- Weekly series: same KPIs aggregated by ISO week; **week-over-week % change** and **4-week rolling average**; weekday-vs-weekend split (weekend nights are identifiable per booking; at night-date grain, Sat/Sun dates).
- **Year-over-year:** only Jul 2016–Aug 2017 has a prior-year counterpart. YoY weekly/monthly comparisons must be restricted to that overlap and labelled; 2015 (Jul–Dec) and 2017 (Jan–Aug) annual totals are partial and must never be compared as full years. Seasonality claims rest on at most two observations of each calendar month — say so.
- Every % change prints its base (n room-nights / bookings) so small-base swings are visible.

### 2.6 Forecasting (block skill — benchmark only)

Descriptive KPIs are the core. If the planner includes the forecasting element, the justified maximum is a **labelled seasonal-naive benchmark** on weekly occupied room-nights per hotel: forecast(week t) = actual(week t − 52), backtested over the final 52 weeks (the window gives ≈113 weeks, so a t−52 backtest is feasible), reporting MAE and MAPE against a naive t−1 benchmark. Label it "seasonal-naive benchmark, not a forecasting model"; no ML model, no causal drivers, no forecast beyond illustrating the benchmark's error. If it crowds the KPI core, drop it — the roadmap deliverable is the dashboard + KPI definitions.

### 2.7 SQL and Power BI (block skills — honest mapping)

- **SQL:** use Python stdlib `sqlite3` (no new dependency). Load the slim booking extract (§3) into SQLite; express the headline KPIs (daily/weekly room-nights, ADR, cancellation rate, channel mix, WoW change via `LAG()` window functions, rolling averages via `AVG() OVER (...)`) as versioned `.sql` queries the pipeline executes and exports to the processed CSVs. Tests should check SQL output against an independent pandas computation on a small fixture (parity test), so the SQL is verified, not decorative.
- **Power BI:** Power BI cannot run in this repo/CI (proprietary desktop/service tool) — do not claim a `.pbix` was built or tested. The honest deliverable: (i) the runnable Streamlit executive dashboard (portfolio standard), plus (ii) a **Power BI-ready pack**: tidy star-schema-style CSVs (fact table at day×hotel grain + dimension tables for channel/segment/room type) and a `docs/power_bi_measures.md` (or README section) giving the DAX measure definitions for each KPI — including the scenario-occupancy/RevPAR measures with the assumed-rooms parameter made explicit, mirroring §2.1. That demonstrates the Power BI skill (data modelling + DAX) without fabricating a tool run.

## 3. Data-commit design (raw is 16.9 MB — plan this before coding)

Portfolio rule (AGENTS.md): committed data files < 1 MB each, < 5 MB per day folder; `.gitignore` must not exclude `data/` generally; larger files are git-ignored and regenerated. Orchestrator `validate` (`agents/orchestrator.py`, data-size check) enforces **> 1,000,000 bytes per file / > 5,000,000 bytes total under `data/`**, walks `data/` **without honouring `.gitignore`**, and exemptions are named per-day entries in the orchestrator (currently days 4, 6, 28, 31, 32 — **none for Day 34**). Day 33 avoided an exemption by not leaving its large raw cache in `data/` at validate time. Recommended design, no exemption needed:

1. **Raw download** → `data/raw/hotels.csv` (16,855,599 bytes). `.gitignore` lists that exact path (plus `data/raw/*_synthetic.json` per convention) — a specific-file pattern, not a broad `data/`/`data/raw/*` exclude (the validator's broad-exclude set would fail those). Record URL, byte size, SHA-256, row/column counts and fetch date in `data/processed/data_source.json` (or `data/data_source.json` per recent days' layout — planner picks, consistently).
2. **Committed slim extract (the offline source of truth):** the pipeline's first step writes a column-slimmed, row-complete extract and commits it **gzip-compressed, split by arrival year** (2015 / 2016 / 2017), e.g. `data/raw/bookings_slim_2015.csv.gz` etc. Suggested columns (drop `agent`, `company`, `previous_bookings_not_canceled`, `arrival_date_week_number` — derivable or unused; planner finalises): `hotel, is_canceled, lead_time, arrival_date` (constructed ISO date, replacing the 3–4 arrival pieces — keep the pieces instead if the planner prefers raw fidelity), `stays_in_weekend_nights, stays_in_week_nights, adults, children, babies, meal, country, market_segment, distribution_channel, is_repeated_guest, previous_cancellations, reserved_room_type, assigned_room_type, booking_changes, deposit_type, days_in_waiting_list, customer_type, adr, required_car_parking_spaces, total_of_special_requests, reservation_status, reservation_status_date`.
   - **Size estimate (coder must measure, not trust):** ~28 mostly short/categorical columns over 119,390 rows ≈ 6–9 MB plain CSV; gzip on highly repetitive categorical text typically compresses 6–10×, so ≈ 0.8–1.4 MB total, and split three ways each part should sit well under 1,000,000 bytes. If any part still exceeds the cap, split finer (hotel × year = 6 parts) — do not request an orchestrator exemption for a file that splitting fixes.
   - **Determinism:** stable row sort (e.g. hotel, arrival_date, then original order), fixed float formatting for `adr`, `\n` line endings, gzip with `mtime=0`. Then `--offline` rebuilds from the committed slim parts are byte-identical, and processed aggregates (daily/weekly KPI CSVs, channel mix, etc., all small) regenerate exactly.
3. **Aggregates alone are not enough** as the committed input: they would lose row-level SQL (§2.7), lead-time/segment cross-cuts and auditability. Commit slim rows **and** processed aggregates; aggregates are outputs, slim parts are the provenance input.
4. **Before tester/validate:** delete `data/raw/hotels.csv` from the working tree (it is re-fetchable by the documented one-command download; the hash in `data_source.json` proves what was used). Because `validate` ignores `.gitignore`, leaving the 16.9 MB raw file in `data/` fails validation even though git would never commit it — exactly the Day 31/32 cache trap that needed exemptions there. Document the delete/re-fetch step in `data/README.md` so a clean checkout + offline run works with no network and no raw file.
5. Licence/attribution (§1c) travels with the slim extract: it is a redistributed subset of CC BY data, so `data/README.md` carries the citation and licence note.

## 4. Synthetic fallback (only if the live fetch fails after 3 retries)

Labelled synthetic data, **seed 42**, generated to the same 32-column schema so the identical pipeline runs: two hotels, arrivals 2015-07-01–2017-08-31, ~40k/80k bookings, seasonal arrival intensity (resort summer peak, city flatter), lead time log-normal-ish (median ≈ 60–75 days, clipped 0–737), nights 0–14 (weekend/week split by arrival weekday), channel/segment mix roughly matching §1e shares, cancellation probability varying by hotel/channel/lead time to land near 28%/42%, `adr` log-normal around 75/100 median by hotel with seasonal lift, a handful of injected `adr ≤ 0` and one extreme value so the cleaning rules are exercised. Record `synthetic: true` + `seed: 42` in `data_source.json`; synthetic output goes to `data/raw/*_synthetic.json` (git-ignored), never overwrites a live raw file, and every chart/README must then say "synthetic — illustrative only". **Not expected to be used:** §1a is verified live and keyless.

## 5. Verification status

- [x] Endpoints confirmed live 2026-12-11 (HTTP statuses/sizes above); full dataset deliberately not downloaded (researcher rule — coder fetches)
- [x] Licence checked at source (paper CC BY 4.0; mirror repo CC0 — comply with CC BY attribution)
- [x] Conflicts/uncertainties recorded below with the resolution order

### Rejected / superseded candidates (with evidence)

| Candidate | Verdict | Evidence (2026-12-11 unless noted) |
|---|---|---|
| Kaggle "Hotel Booking Demand" | **Not needed / not pursued** | Kaggle dataset downloads require an account/API token; a keyless route to the same data exists (§1a), so no account-gated source is justified. No Kaggle slug was verified — do not cite one |
| Mendeley Data DOI `10.17632/8z9k5s4x3y` (guessed in the task) | **Does not exist** | `curl -I https://doi.org/10.17632/8z9k5s4x3y` → **HTTP 404**. No Mendeley deposit for this dataset was found; the data was supplied with the paper (§1b), not deposited under a Mendeley DOI |
| PMC direct supplementary links (`…/bin/mmc2.zip` etc.) | **Not scriptable** | HTTP 200 but 1,817-byte HTML proof-of-work interstitial ("Preparing to download …"), HEAD and range GET alike. Use Europe PMC (§1b) instead |
| ScienceDirect / paper DOI as data endpoint | **Rejected — not a data route** | DOI → 302 to Elsevier linking hub; article page is for reading/citing, supplementary download there is a browser flow |
| UCI Machine Learning Repository | **No such dataset found** | No UCI copy of Antonio et al. hotel booking demand surfaced in search; not pursued further given §1a |
| Random GitHub mirrors of `hotel_bookings.csv` | **Rejected — provenance** | Many exist with unclear licence/provenance; TidyTuesday (§1a) is the documented mirror with a stated source, dictionary and cleaning script, and the paper (§1c) is the licence authority. Prefer documented provenance over an anonymous copy |
| Synthetic hotel operating data as primary | **Rejected — real data available** | Roadmap allows it, but §1a is real, legal and keyless; synthetic is fallback-only (§4). Note synthetic data *could* include room inventory — that does not justify inventing occupancy for the real hotels (§2.1) |

### Conflicts / uncertainties for the planner

1. **Occupancy/RevPAR cannot be observed** (§2.1) — the single biggest design decision. Headline = occupied room-nights + occupancy index; scenario occupancy/RevPAR only with an explicit assumed-rooms input, labelled everywhere. The KPI-definitions page must say this plainly.
2. **Currency unstated** (§1e.5) — report currency units as recorded; no €/$ label.
3. **ADR cleaning rule** (§2.3) — recommendation given (exclude `adr ≤ 0` / zero-night from headline, report counts, sensitivity lines); planner confirms before coding so the rule is pre-registered, not chosen after seeing results.
4. **Slim-extract size is an estimate** (§3.2) — coder measures actual gzip part sizes; split by hotel×year if any part > 1,000,000 bytes. No orchestrator exemption is pre-approved for Day 34.
5. **Raw file must not remain in `data/` at validate time** (§3.4) — validator ignores `.gitignore`; delete-after-build (Day 33 pattern) or the day fails validation locally despite a clean git tree.
6. **Europe PMC zip contents unverified** (§1b) — only relevant if §1a fails; coder would unzip, identify H1/H2 files, and reconcile row counts (40,060 / 79,330) before use.
7. **Partial years** (§1e.8, §2.5) — YoY restricted to Jul 2016–Aug 2017 overlap; no annual-total comparisons; flag partial edge weeks.
8. **Power BI cannot be run here** (§2.7) — deliverable is Streamlit dashboard + Power BI-ready CSVs/DAX definitions, stated honestly; no `.pbix` claim.
