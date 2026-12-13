# Checkpoint — Stage 1 Researcher (Day 36)

## 1. What was produced
- `day-36-hotel-competitor-rate-intelligence/research_brief.md` — full brief:
  business question/scope, reused verified source, rate-metric definitions,
  analysis design (date / room type / booking conditions), rate-index and
  channel-parity concepts, monthly ADR forecast design, SQL Q1–Q8, Power BI
  fact/DAX pack, dashboard + 5 charts, 10-point caveats list, anchors/quirks,
  planner decisions.
- `day-36-hotel-competitor-rate-intelligence/checkpoint-stage1-researcher.md`
  (this file). No code built, no data fetched, no other files touched.

## 2. Verified numbers reused (not re-searched)
- Source: Antonio, de Almeida & Nunes (2019), *Data in Brief* 22:41–49,
  DOI 10.1016/j.dib.2018.11.126, CC BY 4.0, via TidyTuesday mirror
  `https://raw.githubusercontent.com/rfordatascience/tidytuesday/main/data/2020/2020-02-11/hotels.csv`
  (verified 2026-12-11 Day 34 §1: HTTP 200, 16,855,599 bytes, keyless).
- 119,390 × 32; Resort (Algarve) 40,060 / City (Lisbon) 79,330; arrivals
  2015-07-01–2017-08-31 (26 arrival months; 2015/2017 partial years).
- Check-Out 75,166; Canceled 43,017 + No-Show 1,207 = did-not-stay 44,224
  (37.0%); Resort 27.8%, City 41.7%. Day-prior attribute snapshot.
- `adr`: min −6.38, max 5,400; `adr ≤ 0` 1,960 bookings (1,067 Check-Out);
  `adr > 1,000` 1 booking, 0 Check-Out; zero-night 715 (680 Check-Out) —
  Day 34/35 measured audits, coder re-measures and reports drift.
- Structure anchors: TA/TO 97,870; Direct channel 14,645; GDS 193 (City
  only); Undefined channel 5, segment 2; Non Refund deposit 14,587 at
  99.36% did-not-stay; Day 34 night-grain ADR (City 107.92 / Resort 97.60)
  is a magnitude check only — Day 36 is arrival-cohort grain and must not
  be forced to match.

## 3. Key design decisions in the brief
- Honesty core: `adr` = achieved/booked PMS per-night rate, NOT published
  rack/BAR or scraped competitor rates; no scraping. Two properties in
  different markets = two-property comparison, not a comp set; index is
  "rate index vs combined two-property market (=100)", never ARI/MPI/RGI.
  No RevPAR/occupancy, currency units as recorded, gross (not net) channel
  gaps, associational only, no individual-guest pricing.
- Primary population = realised (Check-Out) ADR; booked ADR = labelled
  sensitivity (cancelled rates never realised; survivor-selection stated).
  Headline metric = room-night-weighted ADR `Σ(adr×nights)/Σ(nights)`;
  booking-weighted mean and median secondary/labelled.
- Recommended eligibility: `nights > 0 AND 0 < adr ≤ 1,000`, audit counts
  per hotel × population, never silently drop (upper bound excludes 0
  realised bookings on measured numbers).
- Cuts: monthly ADR/index/seasonality/YoY (14 matched months); reserved
  room-type premiums vs modal base code, within-hotel only; channel parity
  vs Direct = 100 (+ recommended month-standardised sensitivity); segment;
  lead-time bands (Day 35 bands) realised-vs-booked curve; deposit/meal/
  customer/weekend-exposure/LOS tables with small-n flags.
- Forecast: monthly realised ADR per hotel, Sep–Dec 2017 scenario;
  seasonal-naive(+drift) vs damped Holt-Winters (numpy, no new dependency),
  rolling-origin backtest (≥14-month train, h=1–4), winner on pre-registered
  MAPE, empirical backtest-residual intervals.
- SQL Q1–Q8 (sqlite3) with pandas parity; Power BI monthly fact (additive
  sums only) + forecast fact + DAX doc, no fabricated `.pbix`; Streamlit
  dashboard, 5 charts specified.

## 4. Known gaps
- Meal `Undefined` count and modal reserved-room-type code per hotel not yet
  measured — coder audits on first run (brief §4.2/§4.5); no other gaps.
- Planner must fix the six decisions in brief §11 (eligibility confirmation,
  small-n threshold, standardised parity in/out, forecast details, SQL/Power
  BI details, slim-extract columns/file tree).

## 5. Next role's first step
Planner: read `research_brief.md`, fix §11 decisions and the exact file
tree/success checklist in `plan.md` (plan wins on any disagreement, noted).
