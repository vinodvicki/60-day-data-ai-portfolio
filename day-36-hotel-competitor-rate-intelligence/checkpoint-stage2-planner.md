# Checkpoint — Stage 2 Planner (Day 36)

## 1. What was produced
- `day-36-hotel-competitor-rate-intelligence/plan.md` — full build plan
  following the Day 35 plan structure: problem + 6 questions, audience,
  scope guardrails, fixed definitions (§2.2), month-standardised parity
  (§2.3), forecast spec (§2.4), data plan + slim extract (§3), 13 exact
  processed CSVs (§4), exact file tree + per-file responsibilities (§5),
  SQL Q1–Q8 + Power BI pack (§5.1), 5 charts + dashboard + screenshot gate
  (§6), quality gates + pins (§7), numbered success checklist (§8) with
  caveats wording requirements (§8.1), root-docs staging (§9), risks (§10),
  planner decisions (§11).
- `day-36-hotel-competitor-rate-intelligence/checkpoint-stage2-planner.md`
  (this file). No code built, no data fetched, no other files touched.

## 2. Key decisions (brief §11 resolved in plan §11)
1. Eligibility confirmed: `nights > 0 AND 0 < adr ≤ 1,000`, both
   populations, full audit + cross-tab; include-`adr ≤ 0` sensitivity
   published as one labelled whole-window line per hotel, not charted.
2. Small-slice flag `< 100` eligible realised bookings (booked: `< 100`
   eligible booked), never ranked; room-type base = modal reserved code
   among eligible realised bookings per hotel (tie → alphabetically
   smallest, reported, never assumed "A").
3. Month-standardised channel parity INCLUDED: direct standardisation to
   pooled monthly room-night weights per hotel, renormalised over months
   the channel is present (dropped months + covered weight printed).
4. Forecast: damped Holt-Winters on log ADR (error-correction form,
   initialisation + exhaustive grid bounds fixed in plan §2.4) vs
   seasonal-naive-with-drift; plain seasonal-naive = reference only.
   Primary metric pooled-horizon MAPE; winner tie < 0.1 pp → simpler
   seasonal-naive-with-drift; loser published. 80% interval from
   h-specific backtest percentage-residual quantiles (q10/q90).
5. SQL Q3 base code = bound parameter (pandas computes once);
   standardised parity pandas-only, documented. Power BI: one rate fact
   with `population` column (realised/booked), additive sums only, no
   precomputed ADR, median absent (non-additive); dimensions documented
   as derivable, no dimension CSVs.
6. Slim extract: 14 exact columns (plan §3); `country`/`agent`/`company`
   dropped for fairness, `assigned_room_type` dropped (check-in-settled),
   unused party/history fields dropped (no clutter); split by arrival
   year, gzip mtime=0, raw `hotels.csv` git-ignored by exact path and
   deleted before validate; offline rebuild byte-identical; synthetic
   fallback seed 42 refuses to clobber live outputs.
- Definitions fixed: arrival-cohort grain (≠ Day 34 night grain, magnitude
  check only); realised (Check-Out) headline vs booked sensitivity;
  room-night-weighted ADR headline, booking-weighted mean/median labelled
  secondary; index vs combined = 100; parity vs Direct = 100; lead-time
  bands 0–7/8–30/31–90/91–180/181–365/366+; identity unit tests for
  index/parity/premium.
- Coverage gate `--cov-fail-under=30` (current CI floor, Day 35 plan §7;
  Day 35 measured 72.87%, Day 34 79.67% — explain any material drop, no
  fixed pytest count). Pins reuse Day 35 versions minus scikit-learn/scipy
  (numpy-only forecast): pandas 3.1.1, numpy 2.5.5, matplotlib 3.11.2,
  plotly 7.1.0, streamlit 1.67.0, requests 2.34.2, pytest 9.2.0,
  pytest-cov 7.1.0, jupyter 1.1.1, nbformat 5.11.1 — coder verifies venv.
- Differences from brief (plan wins, plan §11.7): backtest = 9 origins
  (Aug 2016–Apr 2017), not brief's "≤8"; processed set fixed at 13 named
  files; sklearn/scipy dropped from pins.

## 3. Known gaps
- Meal `Undefined` count and modal reserved-room-type code per hotel still
  unmeasured — coder audits on first run and reports (plan §3).
- No other gaps; plan is source of truth over brief where they differ.

## 4. Next role's first step
Coder: read `plan.md` + `research_brief.md`, scaffold the §5 tree in a
pinned venv, then implement `src/rate_metrics.py` + `src/forecast.py`
against plan §2.2/§2.4 before the pipeline fetch; assert §3 anchors on
first live fetch and report any drift rather than forcing agreement.
