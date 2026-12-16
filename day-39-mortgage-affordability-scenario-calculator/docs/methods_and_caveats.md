# Day 39 — Methods and caveats

## Formulas (original implementation, `src/mortgage.py`)
- Monthly P&I = `P·r/(1−(1+r)^−n)`, r = annual rate/12; r = 0 → P/n.
- PITI = P&I + price·tax_rate/12 + price·insurance_rate/12 + HOA + PMI,
  PMI = loan·pmi_rate/12 only when LTV > 80%.
- Schedule iterated monthly; extra principal applied after interest;
  final payment clears the balance exactly.
- Front DTI = PITI·12/income; back DTI adds other debts.
  Income needed = PITI·12/target. Max price by bisection on price
  (PITI strictly increasing in price at fixed down %), $1 tolerance.
- Refinance break-even = closing costs ÷ monthly P&I saving.
- OLS via numpy `lstsq`, classical SEs; log-log = elasticity.

## Assumptions register
See `data/processed/assumptions.csv`. Headlines: 20% down, 30-yr,
tax 1.10%/yr, insurance 0.35%/yr, HOA $0, PMI 0.50%/yr flat below
20% down, 28%/36% DTI guideposts. None of tax/insurance/PMI is a
verified state value — no primary state source was verified in the
research pass, so single labelled values + sensitivity are used
instead of invented state precision.

## Caveats
1. **Not lending advice.** No quote, eligibility, or recommendation.
2. PMMS = survey average, prime conforming borrowers, weekly lag,
   excludes points/fees; individual rates vary with credit/LTV/etc.
3. ZHVI typical value ≠ price of any specific home; ACS median income
   is a household survey median with sampling error (MOE carried in
   raw, not propagated into DTI).
4. PMI in reality varies with LTV/credit and cancels at 80% LTV; the
   model charges the flat rate for the full term in lifetime totals,
   overstating PMI cost for low-down scenarios — direction known,
   labelled.
5. Tax/insurance held fixed as % of purchase price; real bills are
   reassessed and insurance reprices — stress rows (+20%) bound this.
6. Elasticity regression is mechanical (formula identity), not causal;
   the price coefficient of exactly 1.000 is a sanity check.
7. Reference home = unweighted median across 51 states, not a
   population-weighted US typical home.
8. Extra-principal/refinance arithmetic ignores taxes, investment
   opportunity cost, and (refinance) term reset/equity path.
9. FRED repeat-fetch stalls on 2026-12-16: committed extract built
   from the verified HTTP-200 researcher payloads (hashes in
   `data/data_source.json`); pipeline live mode re-fetches normally.
