# Day 35 — Hotel Reservation Cancellation Predictor: Research Brief

**Status:** VERIFIED — researcher stage complete, 2026-12-12. Source facts
reused from Day 34 `research_brief.md` §1 (verified 2026-12-11, one lean
pass; not re-searched). No live fetch in this stage — fetching is the coder's
job.
**Roadmap entry:** "Hotel Reservation Cancellation Predictor —
Problem/analysis: Find booking features associated with cancellations and
evaluate a leakage-free prediction model. GitHub deliverable: Cancellation
risk model and operational suggestions." Phase skills: Power BI, operational
KPIs, SQL, forecasting. Suggested data: public hotel booking demand dataset.
**Business question:** Which booking features, known *before* arrival, are
associated with a booking not resulting in a stay — and can a leakage-free
model rank upcoming arrivals by cancellation risk well enough to guide
operational actions (confirmation outreach, deposit policy review, overbooking
caution) without ever being used to deny a guest?
**Scope:** Associational + predictive only. **No causal claims** (a feature
associated with cancellations is not thereby proven to *cause* them, and
changing it is not thereby proven to change outcomes). No guest-level
decisioning recommendation.

## 1. Data source — verified (reused from Day 34 §1)

Same dataset as Day 34, deliberately: Day 34 described demand; Day 35 models
the cancellation outcome the dataset was originally built to study.

- **Primary route:** TidyTuesday mirror (keyless, scriptable):
  `https://raw.githubusercontent.com/rfordatascience/tidytuesday/main/data/2020/2020-02-11/hotels.csv`
  — verified 2026-12-11: HTTP 200, 16,855,599 bytes, plain CSV, no auth.
  One download, retry with backoff, stop after 3 failed attempts.
- **Citation / licence:** Antonio, N., de Almeida, A. & Nunes, L. (2019).
  "Hotel booking demand datasets." *Data in Brief*, 22, 41–49.
  DOI 10.1016/j.dib.2018.11.126. Open access **CC BY 4.0** (PMC6297060);
  TidyTuesday repo is CC0 but the stricter upstream terms govern: attribute
  the authors + note CC BY 4.0 and the TidyTuesday mirror in README and
  `data/README.md`.
- **What it is:** real PMS bookings from two anonymised Portuguese hotels —
  H1 Resort Hotel, Algarve (40,060 bookings) and H2 City Hotel, Lisbon
  (79,330 bookings); **119,390 rows × 32 columns**, arrivals
  **2015-07-01–2017-08-31** (2015 = Jul–Dec only, 2017 = Jan–Aug only —
  never compare annual totals).
- **Target anchors (sanity checks for the coder's first run):**
  `is_canceled = 1` total **44,224 (37.0%)** = Canceled 43,017 + No-Show
  1,207; Check-Out 75,166. Resort cancellation 11,122/40,060 = **27.8%**;
  City 33,102/79,330 = **41.7%**. `is_canceled = 0` ⇔ Check-Out exactly.
  So the target is precisely "**booking did not result in a stay**"
  (cancellation *or* no-show) — every doc must say so, never bare
  "cancelled" for the modelled outcome without that qualifier nearby.
- **Extraction nuance (paper §1–2, decisive for leakage):** variable values
  were taken as of **the day prior to arrival** (from the booking change log
  where available) to avoid leakage for the authors' cancellation-prediction
  purpose. The authors warn some variables (adults, children, nights, meal,
  country, assigned room type) are distributed differently for cancelled vs
  non-cancelled bookings, partly because attributes change at/after
  check-in. Consequence: the honest prediction point for the primary model
  is **shortly before arrival (the day-prior snapshot)**, not the moment of
  booking. A booking-time sensitivity model (§3) quantifies what is lost if
  scoring earlier.

## 2. Leakage audit — the honesty core of this day

Every one of the 32 columns is classified below. The planner fixes this
table; the coder implements it as an explicit allow-list in code (features
are named, never "all columns except target"), and a test asserts no
excluded column can enter the feature matrix.

| Column(s) | Verdict | Reason |
|---|---|---|
| `reservation_status`, `reservation_status_date` | **EXCLUDE — direct leakage** | They *are* the outcome (Check-Out / Canceled / No-Show and when it was set). `reservation_status` is kept in the slim extract only for the Canceled-vs-No-Show audit split, never as a feature. |
| `assigned_room_type` | **EXCLUDE — post-arrival** | Room actually assigned, settled at/after check-in (overbooking upgrades etc.); cancelled bookings never receive a real assignment, so it encodes the outcome. Dropped from the slim extract entirely. (`reserved_room_type`, chosen at booking, is kept.) |
| `country`, `agent`, `company` | **EXCLUDE — fairness / identity** | Guest origin and intermediary IDs: high-cardinality identifiers that invite profiling and memorisation, with no operational action a hotel may legitimately take on them. Dropped from the slim extract. Performance is still reported by hotel/channel/lead-time segments. |
| `booking_changes`, `days_in_waiting_list`, `deposit_type`, `total_of_special_requests`, `required_car_parking_spaces` | **INCLUDE in primary, EXCLUDE in booking-time sensitivity** | All are known by the day-prior snapshot (amendments made, waiting-list days elapsed, deposit terms in force, requests lodged). None is fully known at booking creation — hence the sensitivity model. `deposit_type` is derived from payments before arrival/cancellation (paper Table 1), so it is pre-outcome, but it is also a *policy* variable: association must never be read as "requiring deposits causes/prevents cancellations" (§4). |
| `previous_cancellations`, `previous_bookings_not_canceled`, `is_repeated_guest` | **INCLUDE** | Guest history strictly before this booking. Note the structural zero: no customer profile ⇒ all zero, so "no history" and "clean history" are partly conflated — stated as a limitation. |
| `lead_time`, arrival-date parts, nights, party size, `meal`, `market_segment`, `distribution_channel`, `reserved_room_type`, `customer_type`, `adr`, `hotel` | **INCLUDE** | Known at booking and still meaningful at day-prior. `adr` is the booked per-night rate (currency units as recorded; source states no currency — never label € or $). Arrival *year* is not a feature (the split is temporal; a year feature would memorise the window). |

## 3. Evaluation design (researcher recommendation, planner fixes)

- **Temporal split, not random:** train on arrivals **before 2017-01-01**,
  test on arrivals **2017-01-01–2017-08-31**. A random split would let the
  model learn from bookings arriving after the ones it is scored on —
  exactly the deployment direction a hotel cannot use. Report train/test
  sizes and prevalence in each period (prevalence drift is itself a
  finding).
- **Threshold honesty:** the operating threshold is chosen on a validation
  slice inside the training period (arrivals 2016-07-01–2016-12-31, models
  for threshold selection trained only on earlier arrivals), then frozen
  before the test set is touched. Report confusion counts at that threshold
  **and** at 0.50, so the choice is auditable.
- **Models:** logistic regression (interpretable odds ratios) and
  histogram gradient boosting (non-linear benchmark), scikit-learn.
  Day 8 precedent pins `scikit-learn==1.9.1`, `scipy==1.18.1` — coder
  verifies the exact installed versions in the Day 35 venv and pins those.
- **Metrics:** ROC-AUC, PR-AUC (average precision), Brier score, log loss,
  calibration by predicted-risk decile, confusion at the frozen threshold,
  and a **prevalence baseline** (predict the train prevalence for everyone:
  ROC-AUC 0.5 by construction, PR-AUC = prevalence, Brier = p(1−p)-form) so
  every gain is measured against doing nothing. Segment performance by
  hotel, distribution channel and lead-time band (with segment n; small
  segments flagged, AUC undefined for single-class segments is reported as
  such, never imputed).
- **Risk tiers:** predicted-probability bands with observed test
  cancellation rate and lift vs test prevalence — the operational surface.
  Tiers are for *aggregate* actions (outreach capacity, deposit-policy
  review, overbooking limits), never for refusing an individual guest.
- **Booking-time sensitivity:** refit both models without the five
  not-known-at-booking features (§2) on the same split; report the metric
  delta. This bounds how much of the headline performance depends on
  information that only exists shortly before arrival.

## 4. Known quirks — handle explicitly, report counts, never silently drop

(Reused from Day 34 §1e, restated for modelling.)

1. `is_canceled` includes no-shows (1,207 of 44,224 positives). The model
   predicts "did not stay"; Canceled vs No-Show is an audit split only.
2. `adr` outliers: documented min −6.38, max 5,400. For modelling, clip
   `adr` into [0, 1000] and add an `adr_nonpositive` flag; report counts.
   No silent winsorising of *reported* rates — clipping is a stated
   feature-engineering step, audited in `cleaning_audit.csv`.
3. Zero-night bookings exist (`nights = 0`); they can still cancel, so they
   stay in the modelling population with `nights = 0` (unlike Day 34's
   per-night denominators). Count reported.
4. Party-size outliers (adults max 55, children max 10, babies max 10):
   clip party counts at stated caps for modelling, flag, report counts.
   `children` has a small number of missing values (Day 34 found 4) —
   fill 0, count reported.
5. `NULL` strings in `agent`/`company` and `country` mean not-applicable —
   moot here since all three columns are excluded/dropped (§2), but the
   parser must still not choke on them.
6. Exact-duplicate rows are common (Day 34 counted 31,994) and can be
   legitimate separate bookings (same hotel/date/rate/party). **Keep them**;
   deduplication would distort prevalence. Report the count.
7. Partial years + hard edges (arrivals 2015-07-01–2017-08-31): the test
   period is Jan–Aug 2017, so test metrics describe that season mix, not a
   full year — stated wherever test numbers appear.
8. Cancelled-vs-stayed attribute shift (§1): day-prior attributes of
   cancelled bookings are "as last recorded before arrival", which is
   exactly what a pre-arrival score would see — consistent, but one more
   reason the booking-time sensitivity (§3) is reported.

## 5. Deliverable shape (for the planner)

Mirror Day 34: `src/` (pipeline, features/model module, SQL parity queries,
charts, Streamlit app), `tests/`, `notebooks/analysis.ipynb`,
`outputs/charts/` (5 PNGs), `outputs/insights_summary.md`,
`screenshots/dashboard.png`, `docs/` (model card + Power BI measures),
committed slim gzip raw extracts (<1 MB/file, <5 MB/day `data/`), full raw
CSV git-ignored by exact path and deleted before validate. SQL (stdlib
`sqlite3`) computes the associational cancellation-rate tables with a
pandas parity test; Power BI deliverable is a star-schema-ready fact CSV +
DAX definitions, no fabricated `.pbix`. Offline rebuild from the committed
slim extract must be byte-identical.

## 6. Fallback

If the live fetch fails after 3 attempts: reuse a locally cached download if
present; otherwise a clearly labelled synthetic fallback (seed 42,
`data_source.json` records `synthetic: true`) that refuses to clobber live
outputs. Synthetic results must never be presented as findings.
