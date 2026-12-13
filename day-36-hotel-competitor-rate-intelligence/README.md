# Day 36 — Hotel Competitor Rate Intelligence

Market pricing comparison dashboard and caveats: how the per-night rate
actually achieved on completed stays positioned two anonymised Portuguese
properties against their combined two-property average over time, and how it
varied by arrival date/season, reserved room type and booking conditions —
plus a backtested Sep–Dec 2017 ADR scenario. Core skills: Power BI-ready
facts + DAX, operational KPIs, SQL Q1–Q8 with pandas parity, forecasting.

## Read this first — what "rate intelligence" means here

1. **Two properties only, in different markets** (Algarve resort vs Lisbon
   city) — **not a competitor set**; cross-property gaps mix market, property
   and mix effects. The index is named exactly "rate index vs combined
   two-property market (=100)", never ARI/MPI/RGI.
2. **`adr` is the achieved/booked per-night rate from PMS records — not a
   published rack/BAR rate, not scraped/live competitor pricing, not a future
   quote. No scraping was done.** The only rates are legally accessible
   historical records from a published open dataset (CC BY 4.0).
3. Cancelled/no-show rates were never realised; booked ADR is an on-books
   sensitivity. Realised ADR is a survivor rate — selection differs by slice
   (lead time, segment, channel, deposit), so slice n, realised n and
   did-not-stay rate print next to every slice ADR.
4. No occupancy denominator → no occupancy %, no RevPAR, no MPI/ARI/RGI.
5. Currency unstated — **currency units as recorded** everywhere; no € or $.
6. No taxes/fees/commissions/F&B/refunds — channel gaps are gross
   achieved-rate gaps, never net revenue or profit.
7. 2015-07–2017-08 vintage, partial years 2015/2017, ≤3 observations per
   calendar month; the forecast is a backtested scenario on 26 points, not a
   promise or pricing recommendation.
8. Room-type codes anonymised/property-specific — within-hotel premiums only,
   no product ranking, no cross-hotel same-letter comparison.
9. Rate filters exclude `adr ≤ 0` / zero-night / `adr > 1,000` bookings from
   ADR with audited counts; complimentary-type stays sit in the excluded set;
   the `adr > 1,000` bound excludes zero realised bookings, so it cannot move
   headline realised ADR.
10. Associations only — no causal claim that changing channel, segment,
    deposit, lead-time or meal mix would change ADR; no individual-guest
    pricing use. Arrival-cohort grain: each booking's nights and single `adr`
    stay with its arrival month, so monthly ADR differs slightly from Day 34's
    night-date-grain ADR and is never presented as matching it.

## Headline results (realised, room-night-weighted, currency units as recorded)

- Whole window: Resort ADR **97.60** (28,270 eligible realised bookings,
  118,873 room-nights, whole-window rate index **94.7**); City ADR **107.92**
  (45,149 bookings, 133,386 room-nights, index **104.7**); combined **103.05**.
  Including `adr ≤ 0` stays (labelled sensitivity): Resort 96.77, City 106.50.
- Seasonality flips the ranking: Resort peaks in August (mean monthly ADR
  174.91, mean index 120.5, 3 observations) and troughs in January (49.43,
  index 72.4, 2 observations); City is strongest relative to the combined
  market in late autumn/winter (November index 123.4) and weakest in August
  (77.3) even though its own ADR is steadier.
- YoY on the 14 matched months only: mean YoY change Resort +13.1%, City
  +20.2% (e.g. Aug 2017 Resort 195.42, +10.5% YoY; City 135.18, +13.0%).
- Room-type premiums vs the modal base code **A** at both hotels (measured,
  no tie): Resort code H +145.1% (n=350), G +109.5% (n=937), C +107.0%
  (n=601); City code G +130.3% (n=313), F +91.8% (n=1,060), E +59.1%
  (n=1,011), B −8.0% (n=717). Small-n codes (n<100) are flagged, unranked.
- Channel parity vs Direct = 100 (gross rates only): TA/TO Resort 79.5 crude
  / 80.7 month-standardised, City 88.6 / 88.9; Corporate Resort 45.3 crude but
  67.2 standardised (arrival-month mix explains much of the crude gap), City
  74.0 / 73.4; GDS exists only at City (104.6 / 107.1, n=152) and is absent —
  not zero — at Resort. Standardisation removes arrival-month mix only.
- Lead-time survivor effect: City 366+ day bookings realised ADR 110.67 vs
  booked 82.88 with a 71.1% did-not-stay rate — the gap is largely
  cancellation selection, not a pricing lever. Resort 366+ realised 66.76
  (n=232 eligible realised of 444 bookings).
- Deposit: Non Refund realised ADR rests on 93 of 14,587 bookings (99.36%
  did not stay) and is flagged small-n at both hotels; booked ADR is the
  informative cut (Resort 66.96, City 96.37).
- Forecast scenario Sep–Dec 2017 (headline = seasonal-naive-with-drift at
  both hotels by the pre-registered pooled-MAPE rule; City was a tie,
  10.57% vs Holt-Winters 10.59%, gap < 0.1 pp so the simpler method wins;
  Resort 6.91% vs 8.64%): Resort 108.52 / 75.94 / 58.99 / 84.14; City 144.51 /
  134.90 / 117.28 / 117.31, each with an 80% backtest-residual interval
  (9 origins) in `data/processed/forecast_monthly.csv`. **Scenario, not
  promise** — never a pricing recommendation.

![Monthly ADR and rate index](outputs/charts/01_monthly_adr_index.png)
![Room-type premiums](outputs/charts/02_room_type_premium.png)
![Channel parity and segment ADR](outputs/charts/03_channel_parity_segment.png)
![Lead-time curve](outputs/charts/04_lead_time_curve.png)
![ADR forecast scenario](outputs/charts/05_adr_forecast.png)

![Dashboard](screenshots/dashboard.png)

## Data

Antonio, N., de Almeida, A. & Nunes, L. (2019). "Hotel booking demand
datasets." *Data in Brief*, 22, 41–49. DOI 10.1016/j.dib.2018.11.126,
**CC BY 4.0**, via the TidyTuesday mirror. 119,390 bookings (Resort 40,060;
City 79,330), arrivals 2015-07-01–2017-08-31. See `data/README.md` for the
14-column slim extract, dropped-column rationale and provenance
(`data/data_source.json`, SHA-256 recorded). One correction: the research
brief said 1,067 Check-Out bookings had `adr ≤ 0`; the live file measures
**1,747** (City 1,079 + Resort 668; 2,781 room-nights, which does match the
brief) — the measured value is asserted and audited, not forced.

## Run it

```bash
pip install -r requirements.txt
python src/data_pipeline.py            # live download -> slim -> 13 CSVs
python src/data_pipeline.py --offline  # rebuild from committed slim (byte-identical)
python src/make_charts.py              # 5 charts from processed CSVs
streamlit run src/app.py               # dashboard (5 tabs, caveat banner)
pytest tests/ -q --cov=src --cov-fail-under=30  # 32 passed, 80.47% coverage
```

SQL Q1–Q8 (`src/sql_queries.py`, sqlite3) are parity-checked against pandas
in `tests/test_sql.py` (counts exact, ADR/index tolerance 1e-4). Power BI:
additive fact CSVs + paste-ready DAX in `docs/power_bi_measures.md` — no
`.pbix` is built or claimed. Definitions: `docs/rate_definitions.md`.
Findings narrative: `outputs/insights_summary.md`. Notebook:
`notebooks/analysis.ipynb` (offline, executed, 0 error cells).
