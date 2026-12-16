# Day 39 — publisher handoff (pre-push; parent pushes via browser)

Built/verified 2026-12-16, **not pushed, not live**. Parent: confirm
live head is Day 38 final `e313e5d` before uploading; if it moved,
re-diff root README/CHANGELOG first. Local portfolio-root
README/CHANGELOG are stale (no Day 37/38 rows — verified by grep)
and were left untouched; apply the exact text below to the remote
blobs (Day 38 precedent). Browser route, saved login vinodvicki,
binaries first, one commit per group.

## Frozen-tree check: PASS
53 day-folder files (plan §5 exactly; 51 before this handoff +
checkpoint-stage6 + this file), 0 duplicates/strays/caches, every
file referenced by README/data README/insights/methods/notebook
exists (5 charts, screenshot, 10 processed CSVs, 2 raw extracts).
data/ = 24 KB total (<5 MB), every file <1 MB, largest
screenshots/dashboard.png 191,853 B. Final: pytest 41/41, coverage
**81.99%** (single figure everywhere), black/ruff/mypy clean,
validate **11/11**, notebook 18 cells 0 errors, smoke port 8531
HTTP 200 + health ok, offline rebuild byte-identical, hand-check
CA PITI diff -$0.0027 / schedule-vs-closed-form diff -0.0.
Headlines: PMMS 30-yr 7.23%/15-yr 6.51% (2026-12-10); 17/51 states
clear 28% front DTI, median 32.73%, WV 22.41% → HI 62.76%/CA 59.38%;
reference PITI $2,268.06/mo DTI 33.29%; stress +1pp→7, +2pp→1,
combined→0 clearing; rate elasticity 0.705. Caveats: labelled
tax/insurance/PMI assumptions, PMMS not a quote, ZHVI typical value,
no lending advice. Sector **Housing**, Phase 3 (Days 31–45).

## Push groups (13 groups, 55 files incl. 2 root docs)
1. 01-charts (5) — Day 39: mortgage scenario charts (5 PNGs)
   outputs/charts/01_state_front_dti.png 92183
   outputs/charts/02_rate_down_heatmap.png 151273
   outputs/charts/03_tornado_sensitivity.png 88433
   outputs/charts/04_amortisation_paths.png 136656
   outputs/charts/05_pmms_rate_history.png 160657
2. 02-screenshot (1) — Day 39: dashboard screenshot
   screenshots/dashboard.png 191853
3. 03-root-readme (1) — Day 39: root README (Day 39 done, 40-60 planned)
4. 04-root-changelog (1) — Day 39: CHANGELOG entry
5. 05-data (2) — Day 39: data provenance
   data/README.md 1372; data/data_source.json 2341
6. 06-data-raw (2) — Day 39: slim raw extracts (FRED PMMS + state inputs)
   data/raw/fred_mortgage_rates_weekly.csv 3238
   data/raw/state_inputs_2025.csv 1993
7. 07-data-processed (10) — Day 39: processed scenario outputs
   amortisation_reference 1310; assumptions 653;
   elasticity_regression 565; max_price_by_income 428;
   rate_history_summary 288; scenario_comparison 549;
   sensitivity_grid 3514; state_scenarios 7024;
   stress_scenarios 482; tornado_sensitivity 462 (all .csv)
8. 08-day-root (15) — Day 39: brief, plan, README, checkpoints, config
   .gitignore 170; .pre-commit-config.yaml 1280; LICENSE 1063;
   README.md 5428; checkpoint-stage1-researcher.md 640;
   checkpoint-stage2-planner.md 596; checkpoint-stage3-coder.md 1048;
   checkpoint-stage4-tester.md 468; checkpoint-stage5-optimizer.md 568;
   checkpoint-stage6-publisher.md 683; plan.md 5227;
   publisher_handoff.md (this file); pyproject.toml 706;
   requirements.txt 440; research_brief.md 4947; test_report.md 2112
   (16 files incl. test_report — group count 16, total 56 with root)
9. 09-docs (1) — Day 39: methods and caveats
   docs/methods_and_caveats.md 2416
10. 10-notebook (1) — Day 39: analysis notebook
    notebooks/analysis.ipynb 44793
11. 11-insights (1) — Day 39: insights summary
    outputs/insights_summary.md 1289
12. 12-src (7) — Day 39: source code
    src/__init__.py 61; src/app.py 8643; src/data_pipeline.py 10745;
    src/make_charts.py 7126; src/mortgage.py 8145;
    src/requirements.txt 440; src/scenarios.py 17362
13. 13-tests (7) — Day 39: tests
    tests/conftest.py 855; tests/test_make_charts.py 751;
    tests/test_mortgage.py 3607; tests/test_offline.py 694;
    tests/test_pipeline.py 5060; tests/test_scenarios.py 4919;
    tests/test_smoke.py 1684
Day-folder total: 5+1+2+2+10+16+1+1+1+7+7 = 53 files. With 2 root
docs = 55 files in 13 groups. No orchestrator exemption needed.

## Exact root README changes (apply to remote blob)
- Day 39 row (after Day 38 row), planned range becomes 40–60:
| [39](day-39-mortgage-affordability-scenario-calculator/) | Mortgage Affordability Scenario Calculator — Freddie Mac PMMS via FRED (30-yr 7.23%, 15-yr 6.51%, 2026-12-10) x Zillow ZHVI Dec-2025 typical prices + Census ACS 2025 median incomes, 51 states, 20% down, labelled tax 1.10%/insurance 0.35% assumptions: only 17/51 states clear the 28% front-DTI guidepost, median state 32.73%, WV 22.41% to HI 62.76%/CA 59.38% (income needed $216,665 vs $102,159); reference home PITI $2,268.06/mo, DTI 33.29%, 28% ceiling ~3.51x income; stress rate +1pp 7 states clearing, +2pp 1, combined 0; tornado term/down/price/rate/HOA/tax/insurance; rate elasticity 0.705; scenario arithmetic, not lending advice; pytest 41/41 | Housing | ✅ Done (2026-12-16) |
- Headline paragraph (after Day 38 headline):
Day 39 headline findings (Freddie Mac PMMS via FRED, 154 weekly obs 2024-01-04–2026-12-10, latest 30-yr 7.23%/15-yr 6.51%; Zillow ZHVI Dec-2025 + Census ACS 2025 via Day 37 verified inputs, 51 states; 20% down, labelled tax 1.10%/insurance 0.35% of price/yr, PMI 0.50% flat below 20% down): at the current PMMS rate the typical home clears the classic 28% front-DTI guidepost in only 17 of 51 states (median state 32.73%; WV 22.41% PITI $1,145.32/mo, HI 62.76% $5,492.57/mo, CA 59.38% $5,055.52/mo with a $114,506 income gap). Reference home (median state $340,810.73/$81,760): PITI $2,268.06/mo, DTI 33.29%, lifetime interest $395,600.26; 28% max price ~3.51x income. Rate −1pp lifts clearing states to 19, +1pp cuts to 7, +2pp to 1, combined stress to 0. Tornado swings: term $629.59, down payment $591.87, price ±10% $453.61, rate ±1pp $369.29, HOA $300.00, tax ±0.5pp $284.01, insurance ±50% $99.40. 15-yr costs +$520.31/mo, interest $155,132.40; +$200/mo extra principal saves $119,218.11 and 92 months. Log-log elasticity: price 1.000 (identity check), rate 0.705 (mechanical, not causal). PMMS is a survey average, not a quote; tax/insurance/PMI are labelled assumptions; not lending advice. Tests 41/41 pass, coverage 81.99%. Full detail in [day-39-mortgage-affordability-scenario-calculator/](day-39-mortgage-affordability-scenario-calculator/).

## Exact CHANGELOG section (above Day 38 entry, keep Unreleased)
## 2026-12-16 — Day 39: Mortgage Affordability Scenario Calculator
- Interactive mortgage sensitivity calculator: original amortisation engine (P&I, PITI+PMI+HOA, schedule, DTI, bisection max-price solver, refinance break-even, OLS elasticity) + Streamlit app (state presets, sliders, DTI gauge, sensitivity table, save/compare 3 scenarios).
- Data: Freddie Mac PMMS via FRED (30-yr 7.23%, 15-yr 6.51%, 2026-12-10; 154 weekly obs) + Zillow ZHVI Dec-2025 / Census ACS 2025 state inputs reused from Day 37. Tax/insurance/PMI labelled assumptions; not lending advice.
- Findings: 17/51 states clear 28% front DTI (median 32.73%); reference PITI $2,268.06/mo; stress +2pp leaves 1 state clearing, combined 0; rate elasticity 0.705.
- Quality: pytest 41/41, coverage 81.99%, black/ruff/mypy clean, orchestrator validate 11/11, notebook 18 cells 0 errors, Streamlit smoke HTTP 200 + health, offline rebuild byte-identical.

## Post-push verification (parent)
Day README renders with 5 charts + screenshot; root README Day 39
Done (2026-12-16), Housing, 40–60 Planned, headline present;
CHANGELOG Day 39 above Day 38; CI green on final head; append
day-log LIVE with head SHA + CI. Until then: BUILT, VERIFIED,
STAGED FOR PUSH — not live.
