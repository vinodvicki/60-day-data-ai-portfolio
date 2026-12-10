# Day 33 — Weather Impact On Business Sales: Insights

## Headline

**No weather signal strong enough to plan on — in either pair.** Nationally,
the same-month correlation between the tmax anomaly and RSXFS month-on-month
% change is r = 0.08, 95% CI [−0.01, 0.18], n = 393 (ex-pandemic window);
for the precipitation anomaly it is r = −0.04 [−0.14, 0.06]. In California,
the same-month correlation between the YoY change in tmax and MSRS YoY % is
r = 0.01 [−0.23, 0.25], n = 68 (ex-pandemic); for YoY precipitation change
it is r = −0.07 [−0.30, 0.17]. The signal bar (|r| ≥ 0.3 AND the 95% CI
excludes 0, ex-pandemic) is not cleared by either pair, so the decision
chart's verdict for both is the plain null result. A null result is a valid
finding: monthly weather anomalies do not track monthly retail sales
closely enough to plan stock, staffing or promotions on.

All numbers below are from the committed CSVs (`data/processed/`); every
headline figure is shown full-window and ex-pandemic (2020-01 – 2021-12
excluded). Association, not causation: this does not show that weather caused sales to move.

## Finding 1 — National pair: essentially no same-month association

- **tmax anomaly vs RSXFS MoM %:** r = 0.08 [−0.02, 0.17], n = 417 full
  window; r = 0.08 [−0.01, 0.18], n = 393 ex-pandemic. Spearman ρ = 0.08
  ex-pandemic — the rank check agrees there is no meaningful monotone
  association either.
- **pcpn anomaly vs RSXFS MoM %:** r = −0.04 [−0.13, 0.06] full; r = −0.04
  [−0.14, 0.06] ex-pandemic.
- **Robustness (YoY changes, like-for-like with California):** tmax YoY
  change r = 0.08 [−0.02, 0.17] ex-pandemic; pcpn YoY change r = −0.03
  [−0.13, 0.07]. Same story on the other seasonality handling.
- **Lags:** no weather-first lead. The largest lagged value is tmax
  anomaly at lag −1 (weather one month before sales), r = −0.14
  [−0.23, −0.04] ex-pandemic — small, negative, and not replicated at lag
  0 or −2. The placebo direction is nonzero: pcpn anomaly at lag +2
  (sales leading weather) is r = 0.11 [0.01, 0.21] ex-pandemic, which
  flags a seasonal artefact rather than a weather-first association.
- **Flags (ex-pandemic):** hot months (+2 °F or more) ran +0.12 pp higher
  MoM % than other months, 95% CI [−0.13, +0.36], n = 71; cold months
  −0.06 pp [−0.32, +0.19], n = 63; wet months +0.23 pp [−0.15, +0.61],
  n = 10; dry months +0.50 pp [+0.40, +0.60], n = 2 — a two-month sample,
  not evidence. Every CI except the two-month dry flag includes 0.
- **Extreme months:** the hottest national month in the window, March 2026
  (+9.1 °F anomaly), ran RSXFS MoM % +1.86%; the second hottest, March 2012
  (+7.6 °F), ran +0.40%. Hot months do not reliably sell more.

## Finding 2 — California pair: no signal on the primary measure, two weak secondary hints

- **Primary (YoY change vs YoY %):** tmax YoY change vs MSRS YoY %
  r = 0.06 [−0.15, 0.26] full (n = 92); r = 0.01 [−0.23, 0.25]
  ex-pandemic (n = 68). pcpn YoY change r = −0.08 [−0.28, 0.13] full;
  r = −0.07 [−0.30, 0.17] ex-pandemic.
- **Robustness (anomaly vs 1991–2020 normal):** tmax anomaly
  r = 0.24 [0.00, 0.45] ex-pandemic (n = 68) — the CI barely excludes 0
  and |r| is below the 0.3 bar; Spearman ρ = 0.21, weaker than Pearson.
  pcpn anomaly r = −0.36 [−0.55, −0.13] ex-pandemic — it does clear the
  bar on the robustness measure, but it does NOT replicate on the primary
  YoY-change measure (r = −0.07), and its Spearman ρ is only −0.17, so the
  Pearson value is carried by a few wet months. Treat it as a prompt for a
  longer window, not a planning signal.
- **Lags:** tmax anomaly at lag −1 (weather one month before sales) is
  r = 0.27 [0.04, 0.48] ex-pandemic — again below the bar and absent on
  the primary YoY-change measure (r = 0.10 [−0.15, 0.33]).
- **Flags (ex-pandemic):** hot months ran +1.95 pp higher YoY % than other
  months, 95% CI [−0.05, +3.95], n = 27 — the CI just includes 0. Cold
  months ran −1.65 pp lower, 95% CI [−3.29, −0.02], n = 14 — the one flag
  difference whose CI excludes 0, on 14 months. Wet months −1.09 pp
  [−2.64, +0.46], n = 11; dry months +4.42 pp [−0.83, +9.67], n = 7 —
  wide CI, includes 0.
- **Subsector contrast (ex-pandemic, tmax YoY change):** total retail
  r = 0.01 [−0.23, 0.25]; food & beverage stores (445) r = 0.19 [−0.05,
  0.41]; clothing (448) r = 0.27 [0.04, 0.48]. Clothing tracked tmax
  change most, but still below the bar; against YoY pcpn change, clothing
  is r = −0.24 [−0.46, −0.01]. The category cut is the most promising
  direction for a follow-up, not a decision input today.
- **Extreme months:** the hottest California month, March 2026 (+12.9 °F
  anomaly), ran MSRS YoY % +3.6%; the wettest, February 2019 (+4.69 in
  anomaly, −8.1 °F), ran +0.5%.

## Finding 3 — Flag comparisons: flagged months did not reliably sell differently

Across both pairs and all four flags on the ex-pandemic window, only one
flag difference has a 95% CI that excludes 0: California cold months
(−1.65 pp YoY %, CI [−3.29, −0.02], n = 14). Nationally, no flag
difference clears 0, and the only nominally positive one (dry months,
+0.50 pp) rests on 2 months. The decision chart shows all eight flag
differences with their CIs: the picture is CIs straddling 0, not a set of
usable rules. The pandemic window is what makes the full-window flag
numbers look dramatic (e.g. California dry months +10.62 pp full-window
vs +4.42 pp ex-pandemic, on 15 vs 7 flagged months) — the 2020–21 level
shift, not weather.

## Finding 4 — The seasonal-naive baseline loses to doing nothing

- **National (RSXFS MoM %, ex-pandemic, n = 381):** seasonal-naive MAE
  1.13 pp, RMSE 1.60 pp. The no-change reference (forecast 0% MoM change)
  is better: MAE 0.81 pp, RMSE 1.11 pp. Last year's same-month MoM % is a
  worse predictor of this month's MoM % than assuming no change at all.
- **California (MSRS YoY %, ex-pandemic, n = 68):** seasonal-naive MAE
  2.99 pp, RMSE 4.07 pp — identical to the no-change reference by
  construction (for YoY %, the naive forecast is 0% change).
- A weather-informed rule would have to beat both the naive benchmark and
  the no-change reference to be worth planning on. Nothing in this
  analysis suggests it would: the associations are too weak, and the
  benchmark itself is weak.

## Recommendation

**Do not plan stock, staffing or promotions on monthly weather anomalies
at either grain.** Plan on calendar/season instead. The one concrete
follow-up worth doing is a finer-grained check before spending more on
this question: weekly (not monthly) California clothing sales against
weekly temperature, and the precipitation-anomaly hint (r = −0.36
ex-pandemic on the robustness measure) re-tested once the MSRS window
grows past 92 months. Neither follow-up changes today's decision: there
is no weather signal strong enough to plan on.

## Limitations

- Association, not causation: this does not show that weather caused sales to move. Income, prices, holidays, e-commerce shifts and the
  pandemic-era level shift all move sales.
- MSRS is an experimental blended Census product (YoY % only, not
  seasonally adjusted, ~3-month lag); California findings carry the
  weakest evidence, which is why the national RSXFS pair is the headline.
- RSXFS advance estimates get revised in following months.
- Short California window: 92 months, 68 ex-pandemic — CIs are wide, and
  a single unusual year can move the numbers.
- Two pairs, two questions: national = sales level vs weather anomaly;
  California = sales growth vs weather change. They are not pooled, and
  neither stands in for the other.
- The pandemic window (2020-01 – 2021-12) dominates the full-window
  numbers; the ex-pandemic window is the basis for every recommendation.

## Methods note

Anomalies are monthly values minus the 1991–2020 normal for that calendar
month (NOAA nClimDiv normals, period code 0010), area-matched (CONUS code
110, California code 004). National sales are RSXFS month-on-month %
change (seasonally adjusted levels); California sales are MSRS YoY %
against the YoY change in the same weather variable, with the anomaly as
robustness. Pearson r CIs use the Fisher-z transform; differences of means
use Welch 95% CIs; Spearman ρ is the Pearson r of the ranks. Two-decimal
renderings in this summary use Python float formatting (`f"{x:.2f}"`), so
−0.015 renders as −0.01 and −0.018 as −0.02 — the same rule the charts and
dashboard use, so every surface agrees. Lag −1 =
weather one month before sales (weather leading); lag +1/+2 = the placebo
direction (sales leading weather). The signal bar is |r| ≥ 0.3 AND the
95% CI excludes 0, on the ex-pandemic window.
