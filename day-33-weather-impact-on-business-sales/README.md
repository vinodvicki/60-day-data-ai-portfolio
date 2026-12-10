# Day 33 — Weather Impact On Business Sales

> **60-Day Data Analytics + AI Portfolio, Day 33. Sector: Climate & Environment.**
> A retailer can see next month's weather coming — but does the weather
> actually track with its sales? This project matches monthly NOAA
> temperature and rainfall with real public retail-sales series at two
> geography-matched grains (national CONUS and California) and measures,
> transparently, how monthly sales track weather anomalies, which
> categories move most, and whether the signal is strong enough to plan on.

## Problem

A retailer plans stock, staffing and promotions a month ahead, but
usually on gut feel about the weather. This project asks: how strongly do
monthly sales track temperature and rainfall, do hot/cold/wet/dry months
actually sell differently, does the weather lead sales, which categories
move most, and would a weather-informed rule have beaten doing nothing?
The deliverable is a **decision chart**: what a retailer does differently
given the findings — including a plain "no weather signal strong enough
to plan on" if that is what the numbers say. A null result is a valid
finding.

## Headline finding (null result)

**Neither pair clears the signal bar.** Nationally, the same-month
correlation between the tmax anomaly and RSXFS month-on-month % change is
r = 0.08, 95% CI [−0.01, 0.18], n = 393 (ex-pandemic); for the
precipitation anomaly it is r = −0.04 [−0.14, 0.06]. In California, the
same-month correlation between the YoY change in tmax and MSRS YoY % is
r = 0.01 [−0.23, 0.25], n = 68 (ex-pandemic); for YoY precipitation
change it is r = −0.07 [−0.30, 0.17]. The signal bar (|r| ≥ 0.3 and 95%
CI excludes 0, ex-pandemic window) is not cleared by either pair, so the
decision chart's verdict for both is: **no weather signal strong enough
to plan on — plan on calendar/season, not on weather anomalies.**

Two secondary observations are worth a closer look but do not change the
verdict: on the robustness measure (anomaly vs the 1991–2020 normal, not
the primary YoY-change measure), California precipitation shows
r = −0.36 [−0.55, −0.13] ex-pandemic, and California clothing sales
(MSRSCA448) show r = 0.27 [0.04, 0.48] against YoY tmax change — both
below the bar, both on the short 68-month ex-pandemic window.

## Dataset

- **Weather:** NOAA NCEI nClimDiv v1.0.0, state monthly files, vintage
  `20261207` (from `procdate.txt`, read live at build time). Areas 110
  (CONUS national) and 004 (California); tmax + precipitation, monthly,
  1895–2026. Anomalies vs the 1991–2020 normals (period code 0010 in the
  `climdiv-norm-*st` files). Public domain (CC0-1.0).
- **National sales:** RSXFS — U.S. Census Bureau, Advance Monthly Retail
  Trade Survey, via FRED (Federal Reserve Bank of St. Louis), $ millions,
  seasonally adjusted, 1992-01 – 2026-10 (418 observations). Primary
  measure: month-on-month % change.
- **California sales:** MSRSCATOTAL / MSRSCA445 / MSRSCA448 — U.S. Census
  Bureau, Monthly State Retail Sales (experimental product), via FRED,
  YoY % change, 2019-01 – 2026-08 (92 observations). MSRS is an
  experimental blended Census product: YoY % only, not seasonally
  adjusted, published ~3 months after month's end.
- **Access date:** 2026-12-10. No keys, no accounts, no credentials.
- **Joined pairs:** national 417 months (1992-02 – 2026-10; 1992-01
  dropped — no MoM % for the first RSXFS month), California 92 months
  (2019-01 – 2026-08; nothing dropped). The brief's "406 months" for the
  national pair is the YoY window (1993-01 – 2026-10); the primary MoM
  analysis uses 417 months. The raw nClimDiv state files (~1.25 MB each)
  are a git-ignored local build cache; the extracted weather subset
  (`data/processed/weather_monthly.csv`, 3,168 rows) and the four small
  FRED CSVs are committed. Total committed data: ~230 KB, under the 1 MB
  budget. Full provenance in [data/README.md](data/README.md) and
  [data/data_source.json](data/data_source.json).

## Tools

Python 3.12.3; pandas 3.1.1, numpy 2.5.5, matplotlib 3.11.2,
streamlit 1.67.0, requests 2.34.2 (pinned in `requirements.txt`).
Dev tools (ruff 0.17.4, black 26.10.1, mypy 2.4.1) are pinned in the
portfolio-root `requirements-dev.txt`. No scipy, no scikit-learn, no
GeoPandas — all statistics are numpy/pandas only.

## Method

1. **Fetch + parse:** read `procdate.txt`, download the five nClimDiv
   state files (tmax, pcpn, tmpc context check, two normals files) and
   the four FRED CSVs; parse the state fixed-width layout (element
   chars 5–6, year chars 7–10 — not the Day 32 county layout).
2. **Anomalies:** monthly value minus the 1991–2020 normal for that
   calendar month; YoY change = value minus the same month a year
   earlier.
3. **Seasonality:** national sales are seasonally adjusted, so the
   primary measure is RSXFS MoM % against the weather anomaly.
   California sales are YoY % and not seasonally adjusted, so the
   matching weather variable is the YoY change in the same weather
   variable (anomaly as robustness). Correlations are also computed on
   YoY changes for both pairs as a like-for-like check.
4. **Associations:** Pearson r with Fisher-z 95% CIs, Spearman ρ via
   ranks, lags −2…+2 (lag +1/+2 is the placebo direction — sales
   leading weather), hot/cold/wet/dry flag comparisons with Welch 95%
   CIs, California subsector contrast (445 food & beverage, 448
   clothing), extreme-month case tables, and a seasonal-naive baseline
   benchmark (labelled "naive benchmark, not a model").
5. **Pandemic:** 2020-01 – 2021-12 is flagged in both pairs; every
   headline figure is reported full-window and ex-pandemic, and the
   decision chart uses the ex-pandemic numbers.
6. **No pooling:** the national and California pairs are never combined
   into one number — separate panels, separate rows, separate verdicts.

## Key insights

See [outputs/insights_summary.md](outputs/insights_summary.md) for the
full findings. In short:

1. **National: essentially no same-month association.** tmax anomaly vs
   RSXFS MoM % r = 0.08 [−0.01, 0.18] ex-pandemic (n = 393); pcpn
   anomaly r = −0.04 [−0.14, 0.06]. Hot months ran only +0.12 pp higher
   MoM % than other months (95% CI [−0.13, +0.36]).
2. **California: no signal on the primary measure, two weak secondary
   hints.** tmax YoY change vs MSRS YoY % r = 0.01 [−0.23, 0.25]
   ex-pandemic (n = 68). Cold months ran −1.65 pp lower YoY % than other
   months (95% CI [−3.29, −0.02], n = 14). Clothing tracked tmax change
   most among subsectors (r = 0.27 [0.04, 0.48]).
3. **The placebo direction is nonzero.** National pcpn anomaly at lag +2
   (sales leading weather) is r = 0.11 [0.01, 0.21] ex-pandemic — a
   seasonal artefact flag, consistent with no real weather-first signal.
4. **The naive benchmark loses to doing nothing.** National seasonal-naive
   MAE 1.13 pp vs no-change MAE 0.81 pp (ex-pandemic); California naive
   MAE 2.99 pp, identical to no-change by construction.

**Recommendation:** do not plan stock, staffing or promotions on monthly
weather anomalies at either grain. Plan on calendar/season. Revisit only
if a longer California window or a finer grain (weekly, category-level)
shows an association that clears the bar.

## Visuals

![Decision chart](outputs/charts/01_decision_chart.png)

*The decision chart (roadmap deliverable): per-flag mean sales difference
with 95% CI, same-month r with CI, and the verdict per pair. Both panels
conclude: no weather signal strong enough to plan on.*

![Anomaly vs sales](outputs/charts/02_anomaly_vs_sales.png)

*Monthly sales against weather anomalies; pandemic months in red — the
2020-04 collapse and 2021 rebound dominate the full window.*

![Lag correlations](outputs/charts/03_lag_correlations.png)

*Lagged correlations, ex-pandemic window. Lags +1/+2 are the placebo
direction (sales leading weather).*

![Time series](outputs/charts/04_time_series.png)

*Monthly sales and weather, with the pandemic window (2020-01 – 2021-12)
shaded.*

![Subsector contrast](outputs/charts/05_subsector_contrast.png)

*California subsector contrast, ex-pandemic window. MSRS is an
experimental blended Census product (YoY % only, ~3-month lag).*

![Dashboard](screenshots/dashboard.png)

*Streamlit dashboard.*

## How to run

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python src/data_pipeline.py            # live fetch (NOAA + FRED)
python src/data_pipeline.py --offline  # rebuild from committed data, no network
python src/data_pipeline.py --synthetic  # labelled synthetic fallback (California only)
python src/make_charts.py              # rebuild the 5 charts
streamlit run src/app.py               # dashboard
pytest --cov=src --cov-fail-under=30   # tests (coverage 30)
```

## Limitations

- **Association, not causation.** This does not show that weather caused sales to move. Retail sales move with income, prices, holidays,
  e-commerce shifts and the pandemic-era level shift.
- **MSRS is experimental and blended**, not a direct survey estimate;
  California findings carry the weakest evidence, which is why the
  national RSXFS pair is the headline.
- **RSXFS advance estimates get revised** in following months.
- **Short California window:** 92 months, 68 ex-pandemic — CIs are wide.
- **Two pairs, two questions:** national = sales level vs weather anomaly; California = sales growth vs weather change. They are not pooled, and neither stands in for the other.
- **MSRSCA448 (clothing) has 7 missing months** in the FRED series
  (2020-05, 2020-08, 2021-04, 2021-05, 2021-07, 2021-08, 2021-09);
  its full-window n is 85, not 92.

## Attribution

- Weather: NOAA National Centers for Environmental Information (NCEI), nClimDiv v1.0.0 (vintage 20261207).
- National sales: U.S. Census Bureau, Advance Monthly Retail Trade Survey, via FRED (Federal Reserve Bank of St. Louis), series RSXFS.
- California sales: U.S. Census Bureau, Monthly State Retail Sales (experimental product), via FRED, series MSRSCATOTAL / MSRSCA445 / MSRSCA448.

## License

MIT — see [LICENSE](LICENSE). Copyright (c) 2026 Victor.
