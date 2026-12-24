# Methods and caveats — Day 47

Inspections dated Jan 2025–Nov 2026, extract as of 2026-12-24,
active establishments only. Source: NYC Open Data, DOHMH New York
City Restaurant Inspection Results (43nn-pn8j), accessed 2026-12-24;
window/sampling/filtering described in `data/README.md`.

> This project describes inspection-system patterns in aggregate. It
> does not rank individual restaurants by safety, does not estimate
> foodborne-illness risk, and publishes no "worst restaurants" list.
> A score/grade is a point-in-time result for one visit.

## Design: two layers, one window

Window: `2025-01-01 <= inspection_date < 2026-12-01` (23 complete
months). Layer A is exact SoQL aggregates over the full window
(174,133 citation rows, 26,272 distinct CAMIS). Layer B is a
deterministic 10% CAMIS-cluster sample (`camis::number % 10 = 0`;
17,684 citation rows / 2,637 establishments / 5,463 inspections)
for inspection-grain analysis. Every figure is labelled exact or
sample, with its grain (citation vs inspection) and denominator.

Sample validation (citation-row shares, sample vs exact, for
borough, inspection type, critical flag, cuisine top-10; 51 diffs
in `sample_validation.csv`) gives a maximum absolute difference of
**1.785 pp** (Queens: sample 24.52% vs exact 26.30% of citation
rows, diff −1.785 pp), then Caribbean cuisine +1.081 pp and
Italian +0.839 pp. This exceeds the plan's original 1.0 pp
escalation gate, so it was escalated to the coordinator and is
published in `sample_validation.csv`, the README, insights and
dashboard banner rather than hidden.

**Cluster-robust uncertainty (tester computation, `test_report.md`
§"Escalation adjudication").** Borough and cuisine are constant
within a CAMIS cluster, so their sample shares inherit full
cluster-level variance; inspection type and critical flag vary
within establishments and their diffs are far smaller (max
0.448 pp and 0.077 pp). Only 2 of the 51 diffs exceed 1 pp.
Treating CAMIS as clusters (n=2,637), ratio-estimator delta-method
SEs and a CAMIS-level bootstrap (resample 2,637 CAMIS with
replacement, B=20,000) agree closely: Queens SE 1.175 pp (delta) /
1.173 pp (bootstrap), 95% bootstrap interval for the sample share
[22.22, 26.83], which contains the exact 26.30% (z=1.52);
Caribbean SE 0.719 pp, interval [3.47, 6.28] containing the exact
3.72%. The maximum standardized diff across all 51 diffs is
|z|=1.73 (Italian). A centered bootstrap puts
P(max borough diff >1 pp)=0.76 at this 10% CAMIS-cluster design —
a correctly executed sample breaches a fixed 1.0 pp max-diff gate
about three times in four. The naive row-level SE for Queens
(0.32 pp) understates the cluster SE by a design effect of ~13×
in variance, which is why the fixed-pp gate looked reasonable but
was mis-calibrated for a cluster design.

**Gate amendment and decision (2026-12-24).** Conditional pass:
sample findings ship with this published uncertainty; no redesign,
no re-fetch and no modulo-digit change (choosing a digit that
passes validation would select on the validation statistic itself).
The gate is amended from max diff ≤1.0 pp to **max standardized
diff |diff|/SE ≲2** (observed 1.73). Exact Layer A figures are
unaffected either way; pooled sample findings (grades, repeats,
re-inspection, closures) sit on the within-cluster dimensions
where diffs are ≤0.448 pp, while sample borough/cuisine
comparisons — Queens and Caribbean especially — carry composition
uncertainty of the size quantified above.

**Residual caveat.** The modulo sample is deterministic, not a
designed random sample. The delta/bootstrap calculations treat
CAMIS as exchangeable with respect to the modulo digit; they show
the diffs are *consistent with* ordinary cluster sampling
variation, but cannot prove zero modulo-correlated bias (e.g.
CAMIS assignment order correlating with borough). The mixed signs
across groups, matching Queens rows-per-CAMIS (sample 7.76 vs
exact 7.71) and tiny within-cluster diffs argue against a
systematic mechanism; the published caveat covers the residual
risk. These are descriptive uncertainty quantifications for the
validation comparison, not significance tests on a random sample.

## Grain and inspection derivation

One source row = one violation citation; score/grade/action repeat
on every citation row of an inspection. One inspection = distinct
(`camis`, `inspection_date`, `inspection_type`) — type is in the key
because the same CAMIS+date can carry multiple types (e.g. Cycle +
Smoke-Free Air Act). Type groups: Cycle Initial, Cycle
Re-inspection, Pre-permit Initial, Pre-permit Re-inspection (prefix
+ suffix match; live strings carry an " Inspection" suffix, e.g.
"Cycle Inspection / Initial Inspection"), everything else `other`
(including Administrative Miscellaneous, Reopening, Compliance,
Smoke-Free Air Act, null type).

Within an inspection, score/grade/action_category/boro/cuisine/
zipcode/grade_date should be constant. At fetch, **0 of 5,463**
sample inspections had any field conflict; the rule if one occurs is
most frequent value, ties broken by smallest value, with
`has_field_conflict` set — never a silent `first`. Duplicate
citation rows (same camis/date/type/code, count >1: 34 groups, 34
extra rows in the sample) are kept as published so the sample
reconciles with exact Layer A; repeat logic uses distinct
inspections so a within-inspection duplicate cannot create a
repeat.

Action text is mapped by prefix in memory before any file write:
violations cited / closed by DOHMH / no violations / re-opened /
re-closed / other (null included; 0 null-action window rows at
fetch). Only the category is committed in the sample;
`action_mapping.csv` publishes rule → category → exact citation
rows → sample inspections.

Category hygiene: `boro = '0'` (72 window rows) is its own category
"Unknown (coded 0)", never dropped or remapped. Null
boro/cuisine/ZIP become "Unknown (null)" (null ZIP 1,656 window
rows, excluded from ZIP ranking; null boro/cuisine 0 at fetch).
Cuisine display grouping is top 12 by exact citation rows + "Other
cuisines" (full 90-cuisine table in `cuisine_summary.csv`); cuisine
is owner-provided and noisy. Violation codes are shown individually
with lookup descriptions — no official code-category taxonomy is
claimed. One of 110 coded violation codes carries more than one
critical flag in the window and 12 carry more than one description;
modal values are shown, exceptions kept in raw. No unexpected grade
values (outside A/B/C/Z/P/N/null) occur in the sample.

## Metric definitions (denominators)

- **Volume trend (exact + sample):** monthly citation rows and
  distinct CAMIS (23 months zero-filled), citations per distinct
  CAMIS that month (within-month ratio; CAMIS repeat across
  months), 3-month trailing mean of rows (min 1 month at the left
  edge). Sample monthly inspections alongside, labelled sample.
  Inspection-type mix is exact rows by type with score/grade
  presence shares (denominator = rows of that type; score nulls are
  structural — 0% present for Administrative Miscellaneous vs 100%
  Cycle/Pre-permit — never missing-at-random).
- **Grade distribution (sample, inspection grain):** by type group
  and overall. A/B/C share denominator = inspections graded A/B/C in
  the slice; Z (Grade Pending), P (Grade Pending on re-opening), N
  (Not Yet Graded) and null counts and shares of **all** inspections
  always beside it. Pending states are not grades and are never
  merged into B/C or dropped. Pooled grade mix is a mix artefact
  (B/C only from re-inspections; A from either — two chances at an
  A) and is labelled as such. Monthly grade mix shows A/B/C shares
  (of graded that month) **and** pending+ungraded share (of all
  sample inspections that month); recent months are right-censored.
- **Score distribution (sample):** scored inspections only (excluded
  count disclosed); median/IQR (p25/p75, linear interpolation,
  pandas default) and bands 0–13 / 14–27 / 28+ (denominator =
  scored inspections with score ≥ 0; 0 negative scores at fetch).
  Bands are "score band", not grade, for ungraded inspections: a
  Cycle Initial ≥14 is scored but ungraded, awaiting re-inspection.
  No mean-score headline (right-skew; 220 sample citation rows score
  >100). Grade↔score-band mismatches (11 of 2,905 graded sample
  inspections; post-adjudication updates) are counted; grade is
  never "corrected" from score or vice versa.
- **Critical share, two grains, never conflated:** (a) citation
  grain, exact: Critical / (Critical + Not Critical), Not
  Applicable excluded from the denominator and counted beside it
  (monthly and borough versions use the same rule). (b) inspection
  grain, sample: inspections with ≥1 Critical coded row /
  inspections with ≥1 coded citation row. `critical_summary.csv`
  carries a `grain` column so the two cannot be silently averaged.
- **Repeats (sample):** same CAMIS + same code in ≥2 distinct
  inspections in window. Scopes: all types (primary) and cycle-only.
  Reported: share of establishments with ≥2 inspections (in scope)
  having ≥1 repeat code, stratified by inspection count 2 / 3 / 4+
  (more inspections = more chances to repeat; the pooled share is
  never quoted without strata); repeat-citation share (coded rows
  whose camis+code repeats / all coded rows in scope for the pooled
  row; stratum rows use coded rows of establishments in the
  stratum); per-code repeat rate (establishments with the code in
  ≥2 inspections / establishments with the code in ≥1), only where
  denominator ≥30 sampled establishments (below threshold: n shown,
  rate withheld, `n<30` flag), with exact citation count as context.
  Establishment shares carry a binomial SE `sqrt(p(1-p)/n)` labelled
  "SE floor (ignores cluster/modulo design)".
- **Time to re-inspection (sample):** index = Cycle Initial scoring
  ≥14; paired outcome = first Cycle Re-inspection for the same
  CAMIS strictly after the initial and before its next Cycle
  Initial (next-initial-first blocks pairing; same-day
  re-inspections are not paired — 0 at fetch). Whole-day
  differences. Within-60-day share on initials dated ≤2026-10-01,
  within-30-day share on initials dated ≤2026-11-01 (denominator =
  initials in the subset). Median/IQR on the ≤2026-10-01 subset's
  observed pairs (denominator stated); initials with no paired
  re-inspection by 2026-11-30 are censored/closed/left-window,
  never assumed compliant. An all-window observed-only row is
  labelled as such. Companion: A-earning initial (0–13) → next
  Cycle Initial, within-365-day share on initials ≤2025-11-30,
  median/IQR among observed pairs in that subset (early initials
  have longer follow-up, so the observed median is not a scheduling
  guarantee), censored count — outcome-dependent scheduling.
- **Borough/cuisine/ZIP (exact + sample):** exact citation rows,
  distinct CAMIS, citations per distinct CAMIS (group CAMIS overlap
  disclosed; at fetch the borough distinct sum excess over the
  window distinct total is 0), critical share (borough, exact).
  ZIP: exact counts + citations per CAMIS only. Sample per group:
  inspection n, median score for Cycle Initial and Cycle
  Re-inspection separately (each n<30-suppressed on its own scored
  denominator), A share of graded (denominator shown),
  pending+ungraded share of all. Sorted by volume by default, never
  best/worst. No per-capita rates (no population denominator
  verified; distinct CAMIS is "active and inspected in window", not
  "all NYC restaurants").
- **Closures (sample, inspection grain):** closed / re-closed /
  re-opened inspections by month and type group, denominator = all
  sample inspections in the slice (n<30 suppression on the share).
  Exact action row counts are reconciliation only — closure rows ≠
  closure events. A closure is an enforcement event at a visit, not
  a permanent shutdown.
- **Suppression:** any sample group statistic with denominator
  n < 30 is withheld/flagged `n<30` (n still shown).
- **Data-quality panel** (`data_quality.csv`): sentinel rows,
  score/grade-null shares by type (exact), Z/P/N shares (both
  grains labelled), grade↔band mismatches, duplicates, field
  conflicts, `boro='0'`, code-null (2,174 exact) vs Not Applicable
  (3,223 exact) cross-tab (sample: 207 code-null+NA rows, 115 coded
  NA rows, 0 inspections mixing code-null and coded rows),
  multi-borough CAMIS (0 sample), distinct-sum excess (0),
  code flag/description inconsistency, null action/cuisine/ZIP/boro,
  score >100 (sample), same-day pairs, negative scores, unexpected
  grades, validation max difference. Each row states value,
  denominator and grain/layer.

## Caveats (verbatim where quoted)

- **No ranking:** "This dashboard describes inspection-system
  patterns in aggregate. It does not rank individual restaurants by
  safety, does not estimate foodborne-illness risk, and publishes no
  'worst restaurants' list. A score/grade is a point-in-time result
  for one visit."
- **Selection:** "Inspection frequency is outcome-dependent: better
  scores return in ~11–13 months, worse scores sooner, plus
  compliance visits. Averages over inspections therefore over-weight
  poor performers and bad periods. B/C grades can only come from
  re-inspections (two chances at an A per cycle), so pooled grade
  mix is a mix artefact — read Initial and Re-inspection
  separately."
- **Pending/censoring:** "Z (Grade Pending), P (Grade Pending on
  re-opening) and N (Not Yet Graded) are pending states, not grades.
  Recent inspections are disproportionately pending/ungraded, so
  monthly A/B/C mix is shown with the pending share beside it.
  Initial inspections with no re-inspection found are censored/
  closed/left-window, never assumed compliant."
- **Coverage:** "The source is a rolling, active-establishments-only
  extract (citations up to three years prior to each active
  restaurant's most recent inspection). Closed/inactive restaurants
  drop out entirely, history included. Rising monthly counts partly
  reflect coverage, not necessarily more restaurants or worse
  conditions; long-run and COVID-era trends are not supported."
- **Grain:** "One source row is one violation citation; score and
  grade repeat on every citation row of an inspection. Citation-row
  counts and inspection counts are different quantities and are
  labelled as such on every figure."
- **Counts ≠ rates:** "No population denominator is used. Borough/
  ZIP/cuisine counts reflect how many establishments are active and
  inspected there and how often poor performers are re-inspected —
  a high count is not a high rate, and cuisine is owner-provided."
- **Repeats:** "A repeat citation means the same code was cited at
  ≥2 distinct inspections in Jan 2025–Nov 2026. It is window-
  truncated, more likely the more inspections an establishment had,
  and is not proof the condition persisted continuously."
- **Sample labelling:** "Inspection-grain figures (grades, scores,
  repeats, re-inspection timing, closures) come from a deterministic
  10% CAMIS-cluster sample (`camis::number % 10 = 0`, n=2,637
  establishments), validated against exact window shares (max
  difference 1.785 pp, Queens cluster-robust SE 1.175 pp, exact
  share inside the 95% interval; gate amended to max standardized
  diff ≲2, observed 1.73). Volume/mix/citation figures are exact
  full-window counts."
- **Drift/provenance:** "Scores are updated after adjudication and
  the extract updates daily; a re-fetch will not byte-match the
  committed cache. Provenance is the fetch timestamp, queries and
  row counts in `data/data_source.json`; `--offline` reproduces
  every processed figure from the cache."

## Privacy

Name/address/phone/lat-long are never fetched or committed (see
`data/README.md` for the allowlist). Borough/ZIP aggregation only;
no point mapping; no CAMIS-level display in the dashboard (sample
explorer is aggregates only, with filtered n always shown and n<30
suppression). `camis` is pseudonymous, not anonymous.
