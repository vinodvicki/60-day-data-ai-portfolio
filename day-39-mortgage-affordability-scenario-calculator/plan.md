# Day 39 — Plan: Mortgage Affordability Scenario Calculator

## 1. Problem & audience
How does the monthly cost of a typical home move when the rate, down
payment, tax and insurance assumptions move — and what income does the
classic 28% front-DTI guidepost imply, state by state? Audience: Victor's
LinkedIn/GitHub readers; a transparent scenario calculator, explicitly
NOT lending advice, quotes, or eligibility judgement.

## 2. Questions
Q1 At the current PMMS 30-yr rate (7.23%, 2026-12-10), 20% down and
labelled tax/insurance, what PITI / front-DTI / income-needed does the
typical (ZHVI Dec-2025) home imply vs ACS 2025 median income in each of
51 states? Which states clear 28%?
Q2 How sensitive is PITI to rate (±2pp) × down payment (0–30%) for a
reference home (median state price/income, unweighted, labelled)?
Q3 One-at-a-time (tornado): which assumption moves PITI most?
Q4 Stress: rate +1/+2pp, tax +20%, insurance +20%, income −10%, combined
— PITI, DTI and count of states clearing 28% under each.
Q5 Amortisation: balance/cumulative-interest path; effect of +$200/mo
extra principal; refinance break-even arithmetic.
Q6 Regression: log-log elasticity of PITI vs price (51 states) and P&I
vs rate (grid) — mechanical elasticity, not causal.
Q7 Max-price solver: price ceiling by income ($50k–$200k) at 28% front
DTI, 20% down, current rate; down-payment cash implied.

## 3. Data
- `data/raw/fred_mortgage_rates_weekly.csv` — merged FRED PMMS slim
  (brief §1.1), fetched live by pipeline, committed (<10 KB).
- `data/raw/state_inputs_2025.csv` — 51-state extract of Day 37's
  committed processed file (ZHVI Dec-2025, ACS 2025 income + MOE),
  provenance in `data/data_source.json` (original URLs copied from
  Day 37). Pipeline live mode re-reads the sibling Day 37 file if
  present and asserts equality with the committed extract; offline mode
  uses committed raw only, byte-identical rebuild, data_source untouched.
- Assumptions register is code constants + `assumptions.csv` output.

## 4. Engine (original code, `src/mortgage.py`)
monthly_pi, piti_breakdown, amortisation_schedule (extra principal),
total_interest, dti ratios, income_needed, max_affordable_price
(bisection), refinance_breakeven_months, sensitivity_grid, tornado,
stress_scenarios, elasticity_ols (numpy lstsq + SEs). Pure functions,
typed, validated inputs (ValueError on nonsense).

## 5. Exact file tree (build only these)
```
day-39-mortgage-affordability-scenario-calculator/
  .gitignore .pre-commit-config.yaml LICENSE pyproject.toml
  requirements.txt README.md research_brief.md plan.md
  checkpoint-stage{1..6}-*.md test_report.md publisher_handoff.md
  data/README.md data/data_source.json
  data/raw/fred_mortgage_rates_weekly.csv data/raw/state_inputs_2025.csv
  data/processed/{state_scenarios,sensitivity_grid,tornado_sensitivity,
    stress_scenarios,amortisation_reference,elasticity_regression,
    rate_history_summary,scenario_comparison,max_price_by_income,
    assumptions}.csv
  docs/methods_and_caveats.md
  notebooks/analysis.ipynb
  outputs/insights_summary.md
  outputs/charts/01_state_front_dti.png 02_rate_down_heatmap.png
    03_tornado_sensitivity.png 04_amortisation_paths.png
    05_pmms_rate_history.png
  screenshots/dashboard.png
  src/__init__.py src/mortgage.py src/scenarios.py
    src/data_pipeline.py src/make_charts.py src/app.py
    src/requirements.txt
  tests/conftest.py tests/test_mortgage.py tests/test_scenarios.py
    tests/test_pipeline.py tests/test_offline.py tests/test_smoke.py
```
Root README/CHANGELOG: local copies are stale (no Day 37/38) — do NOT
edit; publisher_handoff carries exact row/headline/CHANGELOG text for
the parent to apply to remote blobs (Day 38 precedent).

## 6. Charts (matplotlib, legible, to scale, labelled assumptions)
01 ranked state front-DTI bars (28% line) · 02 rate×down PITI heatmap ·
03 tornado · 04 balance + cumulative interest, base vs +$200 extra ·
05 PMMS 30/15-yr weekly 2024→2026 with latest annotated.

## 7. Dependencies
Day 38 pins verbatim (pandas/numpy/matplotlib/plotly/streamlit/requests/
pytest/pytest-cov/jupyter/nbformat/scikit-learn/scipy) — no new deps;
engine needs only numpy/pandas, sklearn unused but pin kept for parity.
Dev: root requirements-dev (ruff/black/mypy/pytest-cov).

## 8. Success checklist
1. Pipeline live + `--offline` byte-identical; data_source not clobbered.
2. Hand-validate one payment closed-form vs schedule (diff ~0).
3. black+ruff clean; mypy src tests clean (inside day folder).
4. pytest pass, coverage ≥80% recorded, one final figure everywhere.
5. Notebook executed, 0 errors, root resolved from notebook location.
6. Streamlit smoke fresh port ≥8502: HTTP 200 + health, real screenshot
   <1 MB legible, server killed, port free.
7. Orchestrator validate 11/11 from portfolio root (`--day 39`).
8. Charts legible/scaled; every README-referenced file exists (frozen).
9. Data <1 MB/file, <5 MB total; .gitignore does not exclude data/.
10. No secrets; original code only; assumptions labelled; no lending advice.
11. Publisher handoff: manifest groups+sizes+commit messages, root-doc
    text for parent, frozen-tree result. Parent pushes (browser first).
