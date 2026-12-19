# Day 42 insights — EV charging gap, Washington (Nov 2026 EVs)

Coverage is not demand met: no utilisation, pricing, reliability,
home/workplace charging or corridor through-traffic data exists in
these sources. A low ratio flags where to look, not proof of unmet
demand. Ports are AFDC public ports (3,263 stations, 9,223 ports);
EVs are WA DOL registrations by garaging county (296,925 county sum;
305,661 state file, 2.86% higher — never mixed).

## Findings

1. **Median county coverage is 49.44 ports per 1,000 EVs, but the
   state aggregate is 30.17 — King County dominates absolutes.**
   King: 142,250 EVs (47.9% of the county fleet), 3,971 ports
   (43.1%), 27.92 ports per 1,000 EVs, yet 163.8 ports per 100k
   population. Always pair absolute shortfall with ratio metrics.
   Thinnest substantive coverage: Mason 11.59 (19 ports, zero DCFC,
   86.3 EVs/port), Snohomish 16.12, Island 17.99, Kitsap 19.85.
   Highest ratios are small/corridor counties (Adams 410.60 on 151
   EVs); among ≥1,000-EV counties, Kittitas 110.22 leads.
2. **Shortfall to the median benchmark is 6,231 ports; five
   counties hold 90.8% of it** (King 3,062, Snohomish 1,262, Pierce
   597, Clark 430, Kitsap 306). Against the aggregate-ratio
   benchmark the total is 1,235 — benchmark choice is a policy
   decision, and both numbers are published.
3. **Priority composite (equal-weight percentiles, components
   published): Garfield #1 on paper, Mason #1 in substance.**
   Garfield (score 88.16) has zero ports and 49.4%/yr EV CAGR from a
   base of 3 EVs — small-base volatility, flagged; its shortfall is
   1 port. Mason (#2, 84.54), Snohomish (#3, 73.68), Pierce (#4,
   73.03), Clark/Island (#5/#6, 69.08), Klickitat (#7, small base),
   Kitsap (#8), King (#9 — biggest shortfall, second-slowest CAGR 18.7%/yr),
   Cowlitz (#10). Drop-CAGR sensitivity: Spearman ρ 0.934, top-10
   overlap 8/10.
4. **Ridge-Fourier wins the 35-month holdout (WAPE 6.88% vs
   log-trend 7.12%, seasonal naïve 27.28%, naïve 32.24%) and
   forecasts 596,023 EVs by Nov 2028 (+95.0%).** That extrapolation
   is aggressive (first step +11.4%, lag-recursion kink Jan 2028);
   sensitivities give 576,396 (exclude last 2 months, Sep 2028) and
   584,242 (county-sum series). Treat ports-needed as a scenario.
5. **Holding today's state ratio at that forecast needs +8,762
   ports in 24 months (4,381/yr) vs a 2023–2025 survivor pace of
   1,351/yr and a faster 2026 pace of 1,971 ports by November
   (2,150 annualised).** Historically provision roughly kept pace:
   annual state ports per 1,000 EVs 24.37 (Dec 2017) → 25.49
   (Dec 2025) → 29.99 (Nov 2026, survivor ports, EV dip flatters).

## Implications

- Site-team shortlist from this evidence alone: Mason (no DCFC at
  all), Snohomish and Pierce (large fleets, thin ratios), Island
  and Kitsap — subject to utilisation, grid capacity, land and
  corridor checks this dataset cannot do.
- King County's gap is absolute, not ratio-extreme; per-population
  it is already the best served large county.
- Small counties need a different instrument (corridor DCFC,
  destination charging) than a ports-per-EV target; Garfield's #1
  rank is a composite artefact to explain, not a building programme.

## Limitations

No utilisation/reliability/pricing/home-charging/corridor data ·
AFDC operator-reporting completeness (3.62% of stations last
confirmed >1 year ago), public ≠ free ≠ 24/7 · garaging county ≠
charging location, PHEVs rarely DC-charge · April-1 population vs
month-end EVs · survivor-biased open dates · county-vs-state EV gap
2.86% · generalised boundaries (1 Bothell station unassigned) · 16
counties under 1,000 EVs · ridge forecast may overshoot if growth
stays near recent ~20%/yr.

## Next actions

- Validate Mason/Snohomish/Pierce candidates against utilisation
  and grid-capacity data before any site decision.
- Re-run monthly as DOL publishes; watch whether the Oct–Nov 2026
  EV dip reverses and whether 2026's faster port pace sustains.
- If a registered NREL key becomes available, set `NREL_API_KEY`
  and `--refresh` to confirm DEMO_KEY pagination completeness.
