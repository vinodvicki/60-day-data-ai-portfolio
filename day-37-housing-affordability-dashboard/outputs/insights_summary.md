# Day 37 — Insights summary

Caveats first: screening ratios only, not mortgage affordability (no
rate/down payment/tax/insurance modelled, no buy/rent advice). ZHVI is
a typical home value, not a median sale price. State rent is ACS
median gross rent (sitting tenants); metro rent is ZORI market rent
(asking/new lease) — different concepts/geographies, never blended.
Rent-to-income uses an all-household income denominator (a proxy
below true renter burden; the 30% threshold does not apply). State
ratios mix metros and rural areas; DC is a city-state. Nominal
dollars; ACS years are separate surveys (MOEs in the panel). Source:
Zillow Research (ZHVI/ZORI); U.S. Census Bureau ACS 1-year; FHFA.

## Finding 1 — The 2025 spread is wide, and rent pressure is not where price pressure is

Median state price-to-income in 2025 was 4.10 years of median
household income, from Hawaii among the highest at 7.89 and
California at 7.47 down to West Virginia at 2.80
(`state_affordability_annual.csv`). Median-state rent-to-income was
19.89%, but its ranking differs: Florida was highest at 27.70% while
its price-to-income (4.75) is mid-pack, and Montana pairs a high
price-to-income (5.91) with a below-median rent ratio (18.80%). A
single "affordability" ranking would hide which margin — owning or
renting — is actually tight in a state.

## Finding 2 — 2021–2025, rents outpaced income; home values did not (median state)

For the median state, annual-mean ZHVI grew 16.54% nominal from 2021
to 2025, median household income 22.84%, and median gross rent
34.65% (`national_trend_indexed.csv`). So the median rent-to-income
proxy rose from 18.73% to 19.89% even though price-to-income rose in
only 29 of 51 states and the median state ratio barely moved (4.06
to 4.10 years). The affordability deterioration in this window shows
up first in the rent ratio — with the caveat that ACS years are
separate surveys and rent here is sitting-tenant gross rent, not
asking rent.

## Finding 3 — Two price measures disagree on growth, systematically

FHFA purchase-only (repeat-sales, SA) growth 2021→2025 exceeded ZHVI
annual-mean growth in most states: median gap +6.47 pp, Vermont
+18.42 pp (FHFA +39.78% vs ZHVI +21.36%), California the smallest
gap at −2.46 pp (`fhfa_growth_crosscheck.csv`). That is a methods
difference — repeat sales of GSE-financed homes vs typical value of
all homes — reported, not averaged away. Any state growth claim
should name which measure it uses. At metro level, price-to-rent
(ZHVI ÷ 12×ZORI) in 2026-10 ranged from San Francisco 27.29 to
Chicago 13.96 among the top 25, U.S. 15.87, up from 13.88 in 2015-01
(`metro_price_to_rent_latest.csv`) — a relative own-vs-rent signal,
not a valuation verdict.

## Recommendation (analytical next step)

Prioritise deeper local study where the two state ratios disagree —
high rent-to-income with mid-pack price-to-income (e.g. Florida) vs
the reverse (e.g. Montana) — because the binding constraint differs
and a state median cannot say why. That follow-up needs metro/county
geography, renter-household income, and mortgage terms, none of
which are in this descriptive deliverable; do not convert these
screening ratios into buy/rent advice.
