# Day 40 — Plan (Stage 2 Planner, 2026-12-17)

## 1. Problem and audience
How well can Germany's daily electricity consumption — and its daily
peak demand — be forecast 1–28 days ahead from calendar seasonality
alone, and does a seasonal model actually beat a naïve baseline?
Audience: energy/data practitioners who need an honest accuracy report,
not a black box. Deliverable per roadmap: peak-demand forecast +
accuracy report.

## 2. Questions
1. What are the hour-of-day, day-of-week, and annual seasonal shapes?
2. In a rolling-origin backtest (h=28), how do naïve, seasonal-naïve,
   Holt–Winters, and seasonal-ridge compare (MAE/RMSE/MAPE/WAPE)?
3. What is the 28-day forecast for daily total (GWh) and daily peak
   (MW), when is the forecast peak, and how wide are honest intervals?

## 3. Data
SMARD filter 410, DE, hourly MWh, 2024-01-01 → last complete Berlin
day (see research_brief.md for endpoints/licence). Raw slim CSV
committed (<1 MB); processed CSVs derived; `--offline` rebuilds
processed byte-identically from raw. No temperature series — calendar
seasonality only, stated everywhere.

## 4. Methods
- Daily aggregation in Europe/Berlin: total MWh, peak MW, peak hour,
  mean/min MW, hours (23/24/25).
- Models (all original code, numpy/pandas only): naïve, seasonal
  naïve (lag 7), additive Holt–Winters period 7 (grid search on
  one-step SSE), ridge on trend + day-of-week + annual Fourier K=3 +
  fixed-holiday + Christmas-period dummies.
- Rolling-origin backtest: 26 origins, step 7, horizon 28, both series
  (daily total, daily peak). No leakage: each origin trains only on
  data before its forecast window.
- Intervals: backtest residual quantiles by horizon band
  (1–7, 8–14, 15–28), 80% and 95%, with empirical coverage reported.
- Winner per series by pooled WAPE (pre-registered); 28-day forecast
  from winner refit on all data; expected peak hour = median historical
  peak hour for that day-of-week.

## 5. File tree (build only these)
```
README.md  research_brief.md  plan.md  test_report.md
checkpoint-stage1..5-*.md  publisher_handoff.md
pyproject.toml  requirements.txt  .gitignore  .pre-commit-config.yaml  LICENSE
data/README.md  data/data_source.json
data/raw/smard_de_load_hourly.csv
data/processed/{daily_load,hourly_profile,monthly_summary,
  seasonal_indices,backtest_metrics,backtest_predictions,
  forecast_28d,interval_coverage}.csv
src/{__init__.py,data_pipeline.py,forecast.py,make_charts.py,app.py,
  requirements.txt}
notebooks/analysis.ipynb
outputs/insights_summary.md
outputs/charts/01..05_*.png   (exactly 5)
screenshots/dashboard.png     (real capture)
docs/methods_and_caveats.md
tests/{conftest.py,test_forecast.py,test_pipeline.py,test_offline.py,
  test_make_charts.py,test_smoke.py}
```

## 6. Charts (exactly 5)
01 daily total history + 28-day forecast with 80/95% bands;
02 hour × day-of-week mean-load heatmap (MW);
03 backtest WAPE by model for total vs peak (grouped bars);
04 seasonal indices: day-of-week and month (two panels, 1.0 = average);
05 daily peak history (last 180 days) + 28-day peak forecast, peak
   day annotated.

## 7. Dependencies
Day 39 pins verbatim (pandas/numpy/matplotlib/plotly/streamlit/
requests/pytest/pytest-cov/jupyter/nbformat/scikit-learn/scipy).
No statsmodels, no new dependency; Holt–Winters and ridge are
implemented from scratch.

## 8. Success checklist
- [ ] Live SMARD fetch committed raw + provenance; offline rebuild
      byte-identical; data < 1 MB/file, < 5 MB/day; .gitignore does
      not exclude data/.
- [ ] Backtest table for 4 models × 2 series with MAE/RMSE/MAPE/WAPE;
      interval coverage reported; winner rule applied as registered.
- [ ] 28-day total + peak forecast with intervals and forecast peak
      date/hour; caveats front and centre (no weather, movable
      holidays, national aggregate, not for grid operation).
- [ ] 5 legible charts; notebook executed, 0 error cells; Streamlit
      smoke fresh port ≥8502, HTTP 200 + health, real screenshot,
      port free after kill.
- [ ] black + ruff + mypy clean; pytest pass from repo root and day
      folder, coverage ≥80% target, single final figure everywhere;
      one metric hand-validated from committed CSVs (diff ≈ 0).
- [ ] README renders, embeds 5 charts + screenshot, every number
      verified against committed CSVs; orchestrator validate 11/11.
