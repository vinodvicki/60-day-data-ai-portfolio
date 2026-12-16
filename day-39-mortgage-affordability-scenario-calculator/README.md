# Day 39 — Mortgage Affordability Scenario Calculator

**How much home does the classic 28% front-DTI guidepost actually allow
at today's rate — and which assumption moves the payment most?**
An interactive sensitivity calculator anchored on real public data:
Freddie Mac PMMS mortgage rates via FRED (30-yr **7.23%**, 15-yr
**6.51%**, week of 2026-12-10), Zillow ZHVI Dec-2025 typical home
values and Census ACS 2025 median household incomes for all 51 states
(Day 37 verified inputs, reused). Tax (1.10% of price/yr), insurance
(0.35%/yr) and PMI (0.50% of loan/yr below 20% down) are **labelled
assumptions**, not state rates or quotes. **Scenario arithmetic only —
not lending advice, a quote, or an eligibility judgement.**

## Headline findings

- At 7.23%, 20% down and the labelled tax/insurance, the typical home
  clears the 28% front-DTI guidepost in only **17 of 51 states**; the
  median state sits at **32.73%**. West Virginia is lowest (22.41%,
  PITI $1,145.32/mo on a $172,102 typical home vs $61,340 median
  income); Hawaii (62.76%, $5,492.57/mo) and California (59.38%,
  $5,055.52/mo, income needed $216,665 vs $102,159 actual — a
  **$114,506 gap**) are highest.
- Reference home (median state: $340,810.73 price, $81,760 income):
  PITI **$2,268.06/mo**, front DTI **33.29%**, lifetime interest
  **$395,600.26** on a $272,648.58 loan. The 28% ceiling price at that
  income is about **3.51× income** ($350,618.87 at $100,000 income,
  $70,123.77 cash down).
- Sensitivity is brutal and asymmetric: rate −1pp lifts clearing
  states 17 → 19, but +1pp cuts them to **7**, +2pp to **1**, and a
  combined stress (rate +2pp, tax/insurance +20%, income −10%) to
  **0 of 51** (median DTI 43.82%).
- Tornado (reference home): term choice swings PITI most ($629.59/mo,
  15-yr vs 30-yr at the same rate), then down payment 10% vs 30%
  ($591.87, PMI included), price ±10% ($453.61), rate ±1pp ($369.29),
  HOA $0 vs $300 ($300.00), tax ±0.5pp ($284.01), insurance ±50%
  ($99.40). The two "small print" lines — HOA and tax — each rival a
  full point of rate.
- 15-yr PMMS (6.51%, 20% down) costs $520.31/mo more than 30-yr
  ($2,788.37 vs $2,268.06) but cuts lifetime interest from $395,600.26
  to **$155,132.40**. Dropping to 3% down raises PITI to $2,800.26/mo
  (PMI $137.74/mo) and lifetime interest to $479,665.32.
- Extra principal: +$200/mo on the reference loan ends it in 268
  instead of 360 months and saves **$119,218.11** interest. Refinance
  break-even arithmetic: 7.23% → 6.23% with $6,000 closing costs pays
  back in **33.14 months** of P&I saving (ignores term reset/taxes).
- Regression (mechanical elasticity, not causal): log PITI vs log
  price across states has coefficient **1.000** (exact proportionality
  sanity check, R² = 1.000, n = 51); log P&I vs log rate elasticity is
  **0.705** (SE 0.012, R² = 0.998, n = 9 grid points) — a 10% higher
  rate means ~7% higher P&I at fixed loan size.
- Rates are still rising into the anchor week: PMMS 30-yr is +1.02pp
  vs 52 weeks earlier (52-wk mean 6.58%, range 5.98–7.40%).

![State front DTI](outputs/charts/01_state_front_dti.png)
![Rate x down-payment heatmap](outputs/charts/02_rate_down_heatmap.png)
![Tornado sensitivity](outputs/charts/03_tornado_sensitivity.png)
![Amortisation paths](outputs/charts/04_amortisation_paths.png)
![PMMS rate history](outputs/charts/05_pmms_rate_history.png)
![Dashboard](screenshots/dashboard.png)

## Run it

```bash
pip install -r requirements.txt
python src/data_pipeline.py --offline   # rebuild CSVs from committed raw
python src/data_pipeline.py             # live: re-fetch FRED PMMS
python src/make_charts.py
streamlit run src/app.py                # interactive calculator
pytest --cov=src                        # 41 tests, coverage 81.99%
```

The Streamlit app lets you start from any state's typical home, move
price/down/rate/term/tax/insurance/HOA/PMI/income/debts/extra-principal
sliders, see the PITI breakdown, DTI gauge vs the 28% guidepost,
amortisation path, rate×down sensitivity table, max-price solver, and
save/compare up to 3 scenarios in-session. `src/app.py` is exercised
by the smoke test, not pytest (the main uncovered share).

## Layout

- `src/mortgage.py` — original engine: P&I formula, PITI+PMI+HOA,
  amortisation schedule, DTI, income-needed, bisection max-price
  solver, refinance break-even, OLS.
- `src/scenarios.py` — state table, grid, tornado, stress, elasticity.
- `src/data_pipeline.py` — FRED fetch + Day 37 inputs → 10 processed
  CSVs; offline rebuild is byte-identical and never touches provenance.
- `data/` — committed slim raw extracts + processed CSVs (see
  `data/README.md`); `docs/methods_and_caveats.md` for full caveats;
  `notebooks/analysis.ipynb` executed end-to-end (18 cells, 0 errors);
  `outputs/insights_summary.md` for the short version.

## Caveats (read before quoting any number)

PMMS is a weekly survey average for prime, conforming borrowers — not
an individual quote, and it excludes points/fees. ZHVI is a
typical-value index, not a listing or transaction price. ACS incomes
are survey medians (MOEs in the raw extract). Single national
tax/insurance/PMI assumptions hide wide real state variation — that is
why every headline ships with tornado/stress views. 28%/36% DTI are
classic guideposts; lenders vary and compensating factors exist.
Nothing here is lending advice.
