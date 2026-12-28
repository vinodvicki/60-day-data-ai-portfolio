# Day 51 — Research brief (Stage 1: Researcher)

Roadmap entry (exact): "DAY 51 | Manufacturing Defect Analysis —
Summarize defect categories and process variables linked with quality
problems. Deliverable: Quality control Pareto chart and defect insights.
Skills: Time-series sensors, classification, anomaly detection.
Suggested: UCI predictive maintenance; public logistics datasets"
Day 49 already used the synthetic UCI AI4I predictive-maintenance set, so
Day 51 must not reuse it. One lean verification pass, 2026-12-28; no data
downloaded here — the live fetch is the coder's job.

## Candidate evaluation (licence first, verified 2026-12-28)

| Candidate | Licence (primary record) | Access / fit | Verdict |
|---|---|---|---|
| **Steel Plates Faults (UCI 198, Buscema, Terzi & Tastle 2010, DOI 10.24432/C5J88N)** | **CC BY 4.0** on the UCI record (`https://archive.ics.uci.edu/dataset/198/steel+plates+faults`; licence also shown in UCI beta metadata for id 198). Attribution: creators + DOI. | Public zip, no key/account expected: `https://archive.ics.uci.edu/static/public/198/steel+plates+faults.zip` (98.5 KB per UCI page; contains `Faults.NNA` 292.5 KB + `Faults27x7_var` 497 B). Real inspection measurements, 7 named fault types — directly supports the Pareto deliverable. | **Selected.** |
| SECOM (UCI 179, McCann & Johnston 2008, DOI 10.24432/C54305) | CC BY 4.0, stated on UCI page `https://archive.ics.uci.edu/dataset/179/secom`. | Public zip `https://archive.ics.uci.edu/static/public/179/secom.zip` (1.9 MB; `secom.data` 5.1 MB raw, `secom_labels.data` 39.7 KB). Real semiconductor process data **with timestamps**, but binary pass/fail only (104 fails / 1,567 = 6.64%), 591 anonymised sensor features, many missing values. No defect categories → no Pareto. | **Fallback only** (see below), not primary. |
| APS Failure at Scania Trucks (UCI 421, DOI 10.24432/C51S51) | UCI page footer says CC BY 4.0, **but** the embedded source text carries © 2016 Scania CV AB under GPL v3 — licence ambiguity. | 60,000 train + 16,000 test, 171 anonymised attributes, files 42.6 MB + 11.4 MB (over commit limits; gzip still awkward). Truck-in-service component failure, not manufacturing defect categories. | Rejected: licence conflict + size + off-brief. |
| AI4I 2020 Predictive Maintenance (UCI 601, DOI 10.24432/C5HS5C) | CC BY 4.0. | Explicitly **synthetic**; already Day 49's source. | Rejected: synthetic + reuse. |
| MVTec AD (Bergmann et al.) | CC BY-**NC**-SA 4.0, commercial use not allowed; download via form. | 5,354 images, hand-made defects. | Rejected: NC-SA licence + form gate + image scope. |
| Bosch Production Line Performance (Kaggle competition) | Competition terms; no clear CC BY redistribution licence found. | Account-gated, ~14.3 GB, anonymised binary failure label. | Rejected: licence unclear + gate + size. |
| Synthetic generator (seed 42) | n/a | n/a | Not needed — real CC BY 4.0 data passed both gates. |

## Selected dataset facts (verified from UCI page; counts to re-verify on fetch)

- 1,941 instances, 27 features, classification task, integer/real types,
  **no missing values** (UCI page). Donated 2010-10-25; goal was automatic
  pattern recognition of steel-plate faults. Source context in secondary
  literature: Semeion research centre (Rome); plant, line, dates and
  sampling frame are **not** documented on the UCI page — treat as one
  undocumented source, ~16-year-old snapshot.
- Files: headerless whitespace-delimited matrix `Faults.NNA`
  (expected 1,941 × 34) + `Faults27x7_var` listing the 34 column names in
  order. All files <1 MB, day total ≪5 MB → commit raw as-is, no gzip
  needed. Coder records SHA-256 of zip + both members. Cross-check only
  (secondary source, not authoritative): a course page using the same UCI
  zip lists `Faults.NNA` SHA-256
  `08994f5b0185a8e6cc22afe9910fd36834990fb1ca30852ed79012a832fbff55`;
  a mismatch means investigate and report, not silently proceed.
- **Every row is already a fault.** There are no defect-free plates, no
  production denominator, no timestamps, no plate/shift/machine IDs, no
  specification limits, severity or cost fields. Consequences, to be
  stated in every doc: (1) Pareto shares are shares **among recorded
  faults**, never defect rates; (2) no time-series / control-chart-over-
  time analysis is possible — roadmap "time-series sensors" is **not**
  satisfiable from this source and row order must not be treated as time;
  (3) classification is fault-type recognition/triage at inspection, not
  prediction before a defect occurs.

## Schema (34 columns, order per UCI "Additional Variable Information")

Features (27): `X_Minimum`, `X_Maximum`, `Y_Minimum`, `Y_Maximum`,
`Pixels_Areas`, `X_Perimeter`, `Y_Perimeter`, `Sum_of_Luminosity`,
`Minimum_of_Luminosity`, `Maximum_of_Luminosity`, `Length_of_Conveyer`
[sic — preserve raw spelling], `TypeOfSteel_A300`, `TypeOfSteel_A400`,
`Steel_Plate_Thickness`, `Edges_Index`, `Empty_Index`, `Square_Index`,
`Outside_X_Index`, `Edges_X_Index`, `Edges_Y_Index`,
`Outside_Global_Index`, `LogOfAreas`, `Log_X_Index`, `Log_Y_Index`,
`Orientation_Index`, `Luminosity_Index`, `SigmoidOfAreas`.

Targets (7 binary indicators, in file order): `Pastry`, `Z_Scratch`,
`K_Scatch` [sic — not "K_Scratch"], `Stains`, `Dirtiness`, `Bumps`,
`Other_Faults`.

Feature groups for interpretation: fault geometry/position (X/Y min/max,
area, perimeters), luminosity (sum/min/max), product/process context
(conveyor length, steel type A300/A400, plate thickness), and 13 derived
shape/luminosity indexes + log/sigmoid transforms (Edges through
SigmoidOfAreas). Only the product/process-context group is upstream of
the defect; geometry/luminosity/indexes describe the defect itself as
measured at inspection.

Expected class counts (secondary literature, sums to 1,941; **coder
verifies from the file and the file wins**): Other_Faults 673 (34.67%),
Bumps 402 (20.71%), K_Scatch 391 (20.14%), Z_Scratch 190 (9.79%),
Pastry 158 (8.14%), Stains 72 (3.71%), Dirtiness 55 (2.83%).
Imbalance ratio max/min ≈ 12.2:1. Expected Pareto: top 2 = 55.38%,
top 3 = 75.53% of recorded faults — with the caveat that the largest
class, Other_Faults, is a heterogeneous catch-all, so "focus on the top
3" must be reframed (split/characterise Other_Faults; Bumps + K_Scatch
are the largest *named* types).

## Label construction

Single multiclass label = the one target indicator equal to 1
(argmax over the 7 columns) **only after asserting** every row's target
values ∈ {0,1} and row sum = 1. If any row violates this, stop and
report; do not silently argmax. Keep raw indicator columns in the
processed file for audit; the label column is derived, documented as such.

## Leakage and redundancy audit (headline risks)

- **Direct leakage**: the 7 fault-indicator columns must never enter the
  feature matrix (they *are* the label). Tester includes a leakage-guard
  test asserting none of the 7 target names (and no label column) reaches
  the features, mirroring Day 50's guard.
- **Derived/redundant features (not label leakage, but handle openly)**:
  the 13 index/log/sigmoid columns are deterministic transforms of the
  geometry/luminosity measurements (exact formulas are not documented on
  the UCI page — do not invent them; coder checks empirical redundancy,
  e.g. correlations / exact transforms, and reports it).
  `TypeOfSteel_A300` + `TypeOfSteel_A400` are expected complementary
  one-hots (verify sum = 1; drop one for linear models).
  `Sum_of_Luminosity` scales with fault area; X/Y min/max are absolute
  positions on very different scales from the 0–1 indexes.
  Recommended ablation, planner to confirm: all-27 vs raw-measurements-
  only (first 14) vs all-27 minus absolute X/Y coordinates (position may
  encode where on the plate/line, not fault morphology).
- **Framing leakage**: because features measure the fault itself, high
  accuracy means "inspection signature identifies fault type", not
  "process variables predict quality problems". Process-variable claims
  may use only steel type / thickness / conveyor length, as associations
  (e.g. fault-mix by steel type, chi-square / Cramér's V, standardised
  residuals), with confounding between steel type and thickness checked
  via crosstab before any interpretation. No causal language.

## Modelling parameters (planner to confirm)

- No timestamps/groups → stratified 60/20/20 train/validation/test,
  seed 42, with justification; 5-fold stratified CV for model comparison.
  Smallest classes give only ~11 Dirtiness / ~14 Stains test rows, so
  per-class metrics carry wide uncertainty — report counts beside every
  per-class figure, bootstrap CI for macro-F1.
- Baselines first: majority class (expected 34.67% accuracy),
  stratified dummy, scaled multinomial logistic regression. Candidates:
  random forest / extra trees / histogram gradient boosting; class-weight
  balancing variant. No SMOTE/resampling before splitting; any resampling
  inside training folds only (prefer class weights).
- Primary metric macro-F1 (imbalance); secondary balanced accuracy,
  per-class precision/recall/F1, confusion matrix, multiclass log loss.
  Threshold/abstention analysis optional: low-confidence → manual review
  queue, reported as coverage vs accuracy on validation only.
- Anomaly detection (descriptive, no ground truth): isolation forest (or
  robust distance) fitted on train only, flag top ~5% atypical faults
  overall and/or within predicted class for manual review; overlap with
  misclassified/low-confidence cases is exploratory context, never
  presented as validated anomaly precision/recall.
- Determinism: seed 42, `n_jobs=1`; sort/stable row order documented;
  processed floats 6 dp (score files 10 dp, Day 49 lesson).
- Deliverable charts at minimum: QC Pareto (counts descending + cumulative
  % line, Other_Faults catch-all annotated), fault mix by steel type
  and/or thickness, confusion matrix. No control chart (no time axis).

## Fallback

If the Steel Plates zip is unreachable or fails the shape/label asserts:
SECOM (UCI 179, CC BY 4.0, DOI 10.24432/C54305,
`https://archive.ics.uci.edu/static/public/179/secom.zip`) with an
explicitly reframed brief — binary yield pass/fail (104/1,567 fails),
591 anonymised sensors, timestamps enabling a time-based split, raw
`secom.data` 5.1 MB committed as deterministic gzip (mtime=0) to respect
the <1 MB/file rule, and the Pareto deliverable replaced by a
fail-share/signal-ranking summary. Do not mix the two datasets in one
model. Synthetic data only if both fail, labelled `synthetic: true`,
seed 42, per portfolio rule.

## Caveats for every doc

One undocumented source, donated 2010, faults only (no good plates, no
denominator, no defect rate), no timestamps/shift/machine/spec/cost data,
Other_Faults is a catch-all, derived-index formulas undocumented,
features describe the defect at inspection rather than upstream process
causes; associations only, not a production QC system. Attribution:
Buscema, Terzi & Tastle (2010), Steel Plates Faults, UCI Machine Learning
Repository, DOI 10.24432/C5J88N, CC BY 4.0.
