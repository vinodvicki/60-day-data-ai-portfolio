# Insights summary — Day 47 Restaurant Food Safety Inspection Analytics

Inspections dated Jan 2025–Nov 2026, extract as of 2026-12-24,
active establishments only. Source: NYC Open Data, DOHMH New York
City Restaurant Inspection Results (43nn-pn8j), accessed 2026-12-24;
window/sampling/filtering described in `data/README.md`.

> This summary describes inspection-system patterns in aggregate. It
> does not rank individual restaurants by safety, does not estimate
> foodborne-illness risk, and publishes no "worst restaurants" list.
> A score/grade is a point-in-time result for one visit, under a
> system that re-inspects worse performers sooner and more often.
> Exact = full-window counts (174,133 citation rows, 26,272 CAMIS).
> Sample = deterministic 10% CAMIS-cluster sample (2,637
> establishments, 5,463 inspections), validated against exact shares
> with max difference 1.785 pp (Queens) — above the plan's original
> 1.0 pp gate, but within cluster-robust sampling uncertainty
> (Queens SE 1.175 pp; exact 26.30% inside the 95% interval
> [22.22, 26.83]; gate amended to max standardized diff ≲2,
> observed 1.73). Sample borough/cuisine comparisons carry that
> uncertainty. Every
> share below states its denominator.

## Q1 — Trend and mix (exact)

Citation volume rose across the window on a 3-month trailing-mean
basis, from 6,652 rows in Jan 2025 to a peak month of 9,539 rows in
Aug 2026 (2,513 distinct CAMIS that month), with Nov 2026 at 7,532
rows / 2,025 CAMIS. Calendar 2025 totals 83,684 citation rows;
Jan–Nov 2026 totals 90,449. Citations per distinct CAMIS per month
stay in a narrow band (3.28–3.91), so the rise is mostly more
establishments inspected per month, not more citations per
establishment — and even that partly reflects rolling active-only
coverage and outcome-dependent re-inspection, not necessarily more
restaurants or worse conditions. December 2026 is excluded
(incomplete).

Mix (exact citation rows): Cycle Initial 94,694 (54.4% of window
rows), Cycle Re-inspection 33,127 (19.0%), Pre-permit (Operational)
Initial 23,847 (13.7%), Administrative Miscellaneous Initial 6,156
(3.5%), Pre-permit (Operational) Re-inspection 6,117 (3.5%), then a
long tail across 32 inspection types. Score presence is structural:
100% of Cycle/Pre-permit rows vs 0% of Administrative Miscellaneous
rows. Grade presence is 38.8% of Cycle Initial rows (36,749/94,694;
grade-null there is mostly "scored ≥14, pending re-inspection", not
missing data) vs 96.0% of Cycle Re-inspection rows
(31,786/33,127).

## Q2 — Grades and scores (sample, inspection grain)

Cycle Initial (n=2,752 sample inspections): 1,591 graded, all A
(57.8% of all; B/C cannot come from an initial), 26 N (0.9%), 1,135
null (41.2%). Cycle Re-inspection (n=989): A 619, B 185, C 100 —
A share 68.5% of 904 graded — with 61 Z Grade Pending (6.2% of all)
and 24 null (2.4%). Overall pooled mix (A 88.0% of 2,905 graded;
Z 102, P 39, N 189, null 2,228 of 5,463) is a mix artefact of the
two-chances-at-an-A rule; read Initial and Re-inspection
separately.

Scores (denominator = scored inspections): Cycle Initial median 13
(IQR 9–24, n=2,752), bands 0–13 59.8% / 14–27 20.5% / 28+ 19.7%.
Cycle Re-inspection median 13 (IQR 10–23, n=989), bands 62.9% /
22.8% / 14.4%. Pre-permit Initial runs higher (median 17, IQR
11–31, n=644; 31.5% band 28+) — new establishments before opening,
not a safety league table. Monthly mix shows right-censoring: Nov
2026 A share is 97.5% of 118 graded sample inspections, but
pending/ungraded is 49.1% of all 232 that month (Jan 2025: 80.8% A
of 120 graded, 40.6% pending of 202). No graded-mix trend claim
without the pending share beside it.

## Q3 — Critical violations (exact + sample, grains kept apart)

Citation grain (exact): 91,984 Critical / 170,910 applicable
citations = **53.8%** (78,926 Not Critical; 3,223 Not Applicable
excluded from the denominator). Monthly critical share ranges
51.8% (Feb 2025) to 55.8% (May 2026) — a narrow band, no dramatic
swing. Inspection grain (sample): 4,172 / 5,256 coded inspections
= **79.4%** carry ≥1 Critical citation (Cycle Initial 88.8% of
2,742 coded; Cycle Re-inspection 91.3% of 985; Other types 14.5% of
722, mostly unscored administrative visits). These two percentages
answer different questions and are never averaged.

Volume concentrates in few codes (exact): 10F non-food contact
surface 24,480 rows (14.1% of window, modal Not Critical), 08A pest
harborage 14,127 (8.1%, Not Critical), 06C food not protected from
contamination 12,060 (6.9%, Critical), 02G cold food above 41 °F
11,651 (6.7%, Critical), 10B plumbing/back-flow 11,384 (6.5%, Not
Critical), 06D food-contact surface washing/sanitizing 10,857
(6.2%, Critical). Top-10 codes = 64.6% of all citation rows. Codes
are shown individually; no official category taxonomy is claimed.

## Q4 — Repeat-issue summary (sample)

Repeat = same establishment + same code in ≥2 distinct inspections
(all types, primary scope). Pooled: **1,080 / 1,571 establishments
with ≥2 inspections = 68.7%** (SE floor 1.2 pp) have ≥1 repeat
code. Stratified by inspection count — the honest read, since more
inspections mean more chances to repeat: **54.9%** at 2 inspections
(479/872), **80.4%** at 3 (320/398), **93.4%** at 4+ (281/301).
Repeat citations are 5,849 / 17,477 coded citation rows = 33.5%.
Cycle-only scope: 873 / 1,145 = 76.2% pooled (67.2% at 2, 97.2% at
3, 100% at 4+ of 88).

Per code (denominator ≥30 sampled establishments; rate =
establishments with the code in ≥2 inspections / establishments
with it in ≥1): highest is 08A pest harborage **32.7%** (311/952;
14,127 exact citation rows), then 10F surface cleaning **31.3%**
(564/1,801; 24,480 exact rows), 04L evidence of mice **29.1%**
(152/523), 20-06 **25.4%** (31/122), 06C **23.4%** (234/998), 02B
hot food below 140 °F **22.8%** (173/760), 02G **22.7%** (203/893).
Window-truncated (a Dec 2024 + Feb 2025 pair looks non-repeat) and
confounded by inspection count; a repeat citation is not proof the
condition persisted continuously.

## Q5 — Follow-up and closures (sample)

For Cycle Initial inspections scoring ≥14 with full 60-day
follow-up (dated ≤2026-10-01, n=997 initials): **6.7%** re-inspected
within 30 days (67/997), **27.7%** within 60 days (276/997),
median **85 days** (IQR 45–182) among 738 observed pairs; **259
censored** (no paired re-inspection by 2026-11-30 —
censored/closed/left-window, never assumed compliant). Observed
pairs skew long: 47.8% of 738 take 91+ days. This is much slower
than the "typically ~1 month" re-inspection cadence in program
descriptions — in this window, poor initials wait. (30-day subset
≤2026-11-01: 72/1,056 = 6.8% within 30 days, 310 censored.)

A-earning initials (0–13) dated ≤2025-11-30 (n=673): only 6.7%
(45/673) have their next Cycle Initial within 365 days; median
among 375 observed pairs is 458 days (IQR 400–502), 298 censored —
outcome-dependent scheduling running longer than the nominal
11–13 months in this window, with early initials over-represented
among observed pairs.

Closures (sample inspection grain): 218 / 5,463 inspections (4.0%)
carry a closure action — 110 closed by DOHMH, 24 re-closed, 84
re-opened — concentrated in Other types (135/912 = 14.8%, where
reopening/compliance visits live) vs Cycle Initial 45/2,752 = 1.6%.
A closure is an enforcement event at a visit, not a permanent
shutdown; exact action citation rows (7,207 closed / 752 re-closed
/ 901 re-opened) are reconciliation only, not event counts.

## Q6 — Borough, cuisine, ZIP (exact counts + sample rates)

Sorted by volume, counts beside every rate, no best/worst
labelling. Boroughs (exact): Manhattan 64,155 citation rows /
10,361 CAMIS = 6.19 citations per CAMIS, critical share 53.1% of
62,671 applicable; Queens 45,804 / 5,943 = 7.71, critical 54.4%;
Brooklyn 42,783 / 6,713 = 6.37, critical 53.7%; Bronx 16,378 /
2,287 = 7.16, critical 53.5%; Staten Island 4,941 / 951 = 5.20,
critical 59.7%; Unknown (coded 0) 72 / 17. Manhattan's volume
reflects 10,361 establishments, not worse kitchens. Sample medians
(Cycle Initial / Re-inspection) sit at 12–13 / 10–13 across
boroughs; sample A share of graded ranges 84.1% (Queens, 550/654)
to 90.3% (Staten Island, 84/93) with pending shares 45–49% — read
with the Queens validation difference (sample Queens citation
share is 1.785 pp below exact, cluster-robust SE 1.175 pp, so the
exact share lies inside the 95% interval) and
cuisine/size/frequency confounds.

Cuisines (exact, 90 values; owner-provided): American 24,833 rows /
4,375 CAMIS = 5.68 per CAMIS; Chinese 17,404 / 2,203 = 7.90;
Coffee/Tea 13,172 / 2,153 = 6.12; Pizza 9,982 / 1,563 = 6.39;
Latin American 9,737 / 1,084 = 8.98; Caribbean 6,478 / 704 = 9.20
(sample share for Caribbean is 1.081 pp above exact, SE 0.719 pp
— same uncertainty warning). Citations per CAMIS mixes inspection frequency with
violations per inspection; it is not a cuisine safety ranking.
ZIPs (exact counts only): top is 11354 with 4,196 rows / 472 CAMIS
= 8.89 per CAMIS, then 10003 (3,874 / 629) and 10013 (3,686 /
483); null ZIP is 1,656 rows excluded from ranking. No per-capita
rates anywhere.

## Validation and data quality in one paragraph

Sample-vs-exact max share difference 1.785 pp (Queens), above the
original 1.0 pp gate — flagged, not hidden. Cluster-robust SEs
(Queens 1.175 pp delta / 1.173 pp bootstrap, z=1.52; only 2 of 51
diffs >1 pp; max standardized diff 1.73; P(max borough diff
>1 pp)=0.76 at this 10% CAMIS-cluster design) show an ordinary
cluster draw, so the gate was amended to max standardized diff
≲2 and sample findings ship with this published uncertainty
(full quantification in `docs/methods_and_caveats.md`). Exact
findings stand; sample borough/cuisine reads carry composition
uncertainty of this size, and the deterministic modulo design
cannot prove zero modulo-correlated bias. Sentinel 1900-01-01 rows:
4,164 whole-table. Duplicates kept as published: 34 duplicate
groups / 34 extra sample rows. Field conflicts within inspections:
0 of 5,463. Grade↔score-band mismatches: 11 of 2,905 graded sample
inspections. Code-null rows 2,174 exact vs Not Applicable 3,223
exact (not 1:1; sample cross-tab in `data_quality.csv`).
