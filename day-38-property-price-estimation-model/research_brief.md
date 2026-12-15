# Day 38 — Property Price Estimation Model: Research Brief

**Status:** VERIFIED — researcher stage complete, 2026-12-15. One lean live
probe pass (curl, downloads to `/tmp` only, nothing committed by this stage).
Endpoints/numbers below are verified once and reused verbatim by later roles;
do not re-search. No example solutions/notebooks were fetched or copied —
source, documentation and licence pages only.
**Roadmap entry (verbatim):** "Property Price Estimation Model —
Problem/analysis: Train a regression model using property features and report
error by property-price bands. GitHub deliverable: Price prediction notebook
with error diagnostics." Phase Real Estate & Housing Days 37–39; suggested
data Census ACS; FHFA; public housing price datasets. Skills: Regression,
interactive calculators, economic analysis.
**Why not ACS/FHFA here:** Day 37 already used ACS/FHFA/Zillow aggregates.
Aggregates (state/metro medians, repeat-sales indexes) have no property-level
features or sale price, so they cannot train the roadmap's property-level
regression. Day 38 therefore uses a public property-level housing dataset
(below); ACS/FHFA context belongs to Days 37/39, not as model features.

## 1. Business question and scope

**Business question:** For a residential property with known physical,
quality and neighbourhood features, how accurately can a regression model
estimate its sale price — and does the error (size, percentage, direction)
differ systematically between low-, mid- and high-price properties?

**Scope rules (binding on planner/coder wording):**

- **Caveat first, above the first chart/result:** historical, single-city
  sample (Ames, Iowa, sales 2006–2010, incl. the housing-crisis period).
  This is a retrospective modelling exercise, **not a valuation, appraisal,
  listing-price recommendation, or lending/tax assessment** for any current
  property. Prices are nominal dollars of 2006–2010; never present a
  prediction as a 2026 price, and never inflation-adjust without a verified
  deflator and a stated method (recommended: do not adjust at all).
- **Error by price band is the headline deliverable**, not a single R².
  A model can look accurate overall while systematically over-predicting
  cheap homes and under-predicting expensive ones; the band table (§5) is
  where that is shown.
- Deliverable: price-prediction notebook with error diagnostics
  (roadmap) + portfolio-standard Streamlit interactive calculator
  (roadmap skill) + static charts + processed CSVs + insights summary.
  Calculator inputs must stay inside observed Ames feature ranges and show
  the relevant band's historical error next to any estimate.

## 2. Verified primary source — Ames Housing (De Cock 2011, JSE)

### 2.1 Exact URLs and live evidence (probe 2026-12-15, no key/account)

- **Data (primary):** `https://jse.amstat.org/v19n3/decock/AmesHousing.txt`
  **HTTP 200, 960,807 bytes, `text/plain`, tab-delimited**, SHA-256
  `6cfe6cb525ba437de428653a1040e2aed7d696640bf75203786a6d7a0e67cfcc`.
  (The older `https://ww2.amstat.org/publications/jse/v19n3/decock/AmesHousing.txt`
  301/redirects to the same file, identical 960,807 bytes — use the
  `jse.amstat.org` URL.)
- **Documentation / data dictionary:**
  `https://jse.amstat.org/v19n3/decock/DataDocumentation.txt`
  **HTTP 200, 19,653 bytes**, SHA-256
  `93d741d17422cca39584c6f03fd3f45194501101790bd8241e33d21c991e3eed`.
- **Article:** `https://jse.amstat.org/v19n3/decock.pdf` — HTTP 200,
  377,943 bytes. De Cock, D. (2011). "Ames, Iowa: Alternative to the Boston
  Housing Data as an End of Semester Regression Project." *Journal of
  Statistics Education* 19(3). DOI 10.1080/10691898.2011.11889627.
- **Rejected format:** `.../decock/AmesHousing.xls` — HTTP 200 but
  3,001,856 bytes (over the 1 MB/file commit cap) and needs an Excel
  parser; the `.txt` is the same data. Do not use.
- Origin (documentation file): "Data set contains information from the
  Ames Assessor's Office used in computing assessed values for individual
  residential properties sold in Ames, IA from 2006 to 2010." Source:
  Ames, Iowa Assessor's Office; compiled by Dean De Cock for teaching.

### 2.2 Shape, target, feature types (measured on the probe download)

- **2,930 rows × 82 columns** (matches documentation: "2930 observations,
  82 variables"). Documentation type counts: **23 nominal, 23 ordinal,
  14 discrete, 20 continuous, + 2 observation identifiers** (`Order`,
  `PID`).
- **Target: `SalePrice`** (continuous, nominal USD). Measured: n=2,930,
  no missing/≤0, min **$12,789**, p10 $105,500, **median $160,000**,
  mean $180,796, p90 $281,500, max **$755,000**. Right-skewed → log-target
  consideration (§6).
- Sale years (`Yr Sold`): 2006: 625, 2007: 694, 2008: 622, 2009: 648,
  2010: 341 (2010 is a partial year in the extract — state it; do not
  chart it as a full-year volume drop without that note).
- `Neighborhood`: 28 distinct values. `Order` and `PID` each 2,930 unique
  (no duplicate parcel rows in-file; see leakage §4).
- "Missing" is mostly **structural absence**, not unknown: literal `NA`
  means e.g. no pool (`Pool QC` NA 2,917), no alley (2,732), no fence
  (2,358), no fireplace (1,422), no garage (157–159), no basement
  (~80). True missingness is concentrated in `Lot Frontage` (490 NA).
  Coder must encode structural NA as its own "None" category, never
  median-impute it away, and document per-column handling.
- Column names contain spaces/slashes (`Gr Liv Area`, `1st Flr SF`,
  `Year Remod/Add`, `3Ssn Porch`). Normalise names deterministically in
  code (one mapping, tested); keep a raw→clean name table in
  `data/README.md`. Values have quirks to audit, e.g. `Sale Type` value
  `WD ` with trailing space — strip strings before encoding.

### 2.3 Licence / terms — read carefully, do not overclaim

- **No explicit Creative Commons / public-domain licence is stated** in
  `DataDocumentation.txt` or on the file itself (verified by reading the
  documentation file). Do **not** label the data CC0/CC-BY/public domain.
- What the publisher does state: the *Journal of Statistics Education*
  data-archive guidelines (`https://jse.amstat.org/v1n1/datasets.html`,
  HTTP 200, verified) require that "it is the responsibility of the
  contributor to secure any permissions needed to **make the data freely
  available to all**" before a dataset enters the archive; the Ames files
  are published in that archive for teaching/reuse, and the underlying
  records are public assessor records. This is a "freely available with
  attribution" basis, comparable to Day 37's Zillow Research terms
  (not CC, attribution required, small extract committed) — not an
  open licence grant.
- **Binding handling:** full citation in README, `data/README.md`,
  notebook and dashboard — "Source: Ames Housing data, Ames (Iowa)
  Assessor's Office, compiled by Dean De Cock (2011), *Journal of
  Statistics Education* 19(3), via jse.amstat.org"; no implied endorsement
  by JSE/ASA/De Cock/the Assessor; do not sublicense or re-license the
  raw file; commit only the one small raw `.txt` as provenance (§8) or,
  if planner/publisher prefer the stricter route, git-ignore it by exact
  path and fetch on run (pipeline must support both; offline mode then
  needs the committed processed extract). Drop `PID` from every committed
  processed/prediction file (parcel re-identification, §4) even though it
  is in the public raw file.

## 3. Rejected / fallback sources (with evidence)

| Candidate | Evidence 2026-12-15 | Verdict |
|---|---|---|
| OpenML 42165 `house_prices` (`https://www.openml.org/api/v1/json/data/42165`, HTTP 200) | API metadata: name `house_prices`, target `SalePrice`, **`licence: "NA"`**, description is the Kaggle "playground competition" text; this is the 1,460-row Kaggle train split, not the full 2,930 | **Rejected as primary.** Kaggle-derived subset, licence explicitly not stated (NA) — exactly the unclear-licence mirror to avoid. The JSE original is fuller and better documented |
| Kaggle House Prices competition / Kaggle Ames mirrors | Competition split (test prices withheld), competition rules govern reuse; mirrors carry inconsistent labels (e.g. GPL-2 copied from the CRAN package) | **Rejected.** Do not download, do not cite as source |
| OpenIntro `https://www.openintro.org/data/csv/ames.csv` | HTTP 200, 957,590 bytes, same 2,930 rows but renamed/derived columns (`price`, `area`, dotted names); its data page returned HTTP 406 to the probe, so licence text was **not verified** this pass | **Not primary.** Derived copy of the same De Cock data; original JSE file preferred. Usable only as an emergency mirror with the same attribution, after re-verifying its terms |
| **FALLBACK 1 — UCI Real Estate Valuation** (Yeh 2018) | `https://archive.ics.uci.edu/api/dataset?id=477` HTTP 200; data `https://archive.ics.uci.edu/static/public/477/data.csv` HTTP 200, 21,553 bytes; **414 rows, 6 features** (transaction date, house age, distance to MRT, convenience stores, lat, long), target = house price of unit area (10,000 TWD/ping, Sindian Dist., New Taipei City, 2012–2013). **Licence: CC BY 4.0** (UCI dataset page; DOI 10.24432/C5J30W) | **Documented fallback** if JSE access/terms ever block use. Cleanest licence of all candidates, but only 414 rows / 6 features and a per-unit-area target in TWD — price bands and calculator would need full redesign; not a drop-in swap |
| **FALLBACK 2 — sklearn California Housing** (Pace & Barry 1997) | `fetch_california_housing`: 20,640 rows = 1990 Census **block groups** (not properties), 8 numeric features, target = **median** house value in $100k, **capped at $500,001** (top band is a censoring artefact) | **Last-resort fallback only.** Block-group medians ≠ property prices; capped target corrupts exactly the high-price band this day must diagnose. If ever used, bands must exclude/flag the cap and wording must say "block-group median", never "property price" |

Fallback trigger: only if the JSE file becomes unreachable after the
standard retry protocol (§7) **and** no cached copy exists. Synthetic
data is not justified as primary for a modelling day — a synthetic target
would make the error-by-band diagnostics meaningless; if all real sources
failed, stop and report rather than fabricate (per task instruction).

## 4. Leakage exclusions (binding feature list)

Exclude from **all** model features (keep only where stated for
diagnostics); coder asserts this list in code/tests:

| Column(s) | Why excluded |
|---|---|
| `Order` | Row identifier, no property meaning |
| `PID` | Parcel identifier (2,930 unique); memorisation/re-identification risk, no generalisable signal. Also drop from committed outputs (§2.3) |
| `SalePrice` | The target |
| `Sale Type`, `Sale Condition` | **Known only at/after the transaction** (Warranty Deed vs court-officer deed; Normal vs Partial/Family/Abnorml/Alloca/AdjLand). A pre-sale estimate cannot know them, and they encode how the price was formed (e.g. Partial = home not completed when last assessed; Family = non-market sale). Use for subgroup error diagnostics + sensitivity (§5), never as features |
| `Mo Sold`, `Yr Sold` | Transaction timing. Including year lets the model memorise the 2006–2010 market path (incl. crisis) and cannot extrapolate to a future sale; a calculator user has no "year sold". Use `Yr Sold` for a temporal-split sensitivity (§6) and diagnostics only. (Derived age features like `Yr Sold − Year Built` inherit the same problem — if age is wanted, define it against a fixed stated reference or use `Year Built`/`Year Remod/Add` raw; planner fixes one rule) |
| `Misc Val` | Dollar value assigned to the miscellaneous feature — an assessor **value component**, i.e. target-adjacent valuation output rather than a physical attribute. Exclude from primary model; optional sensitivity with/without, reported as such |

Further leakage rules:

- **All preprocessing is fit on training folds only** (imputation values,
  scalers, one-hot categories, any target/mean encoding of
  `Neighborhood` — recommend one-hot instead; if target encoding is used
  it must be out-of-fold). Use sklearn `Pipeline`/`ColumnTransformer` so
  CV cannot leak.
- **Price bands are evaluation strata, not features.** Banding by actual
  `SalePrice` for diagnostics is correct; feeding band (or any
  price-derived quantity) into the model is leakage.
- No duplicate-parcel leakage in-file (PID unique), but **spatial
  leakage** remains: random splits put same-neighbourhood homes in train
  and test, flattering error vs pricing a home in a new neighbourhood.
  State this; optional `GroupKFold` by `Neighborhood` sensitivity.
- Assessor quality ratings (`Overall Qual`, `Exter Qual`, `Kitchen Qual`,
  …) are legitimate pre-sale features but subjective assessor judgements
  from the same office that produced assessed values — keep, and say so
  in methods; do not describe the model as using "only physical facts".
- Collinear part-whole columns (`Gr Liv Area` = 1st + 2nd + Low Qual Fin
  SF; `Total Bsmt SF` = its components; `Garage Cars`/`Garage Area`):
  not leakage, but planner/coder either keep with regularisation/tree
  models or drop components for the linear model — one stated rule.
- Audit impossible values before modelling (e.g. `Garage Yr Blt` or
  `Year Remod/Add` after `Yr Sold`, zero areas with quality ratings) and
  report counts; fix by rule (clip/flag/set missing), never silently.

## 5. Outlier policy, price bands, metrics

### 5.1 Outliers (De Cock-documented)

Documentation "SPECIAL NOTES" (verbatim substance): 5 observations an
instructor may wish to remove; three are true outliers (Partial sales
likely not representing market values), two are unusual very large houses;
*"I would recommend removing any houses with more than 4000 square feet
from the data set (which eliminates these 5 unusual observations)."*
Verified in probe: exactly **5 rows with `Gr Liv Area` > 4,000**
(4,316–5,642 sq ft; prices $160,000 / $183,850 / $184,750 Partial,
$745,000 Abnorml, $755,000 Normal).

- **Primary modelling set: exclude those 5** (`Gr Liv Area > 4000`),
  n = **2,925**. Report the 5 separately (table in notebook/insights);
  sensitivity run including them, headline metrics shown both ways if
  they move materially.
- **Never trim by `SalePrice` itself** (that would amputate the top price
  band the day exists to diagnose) and never remove rows because their
  residual is large (that is fitting the evaluation).
- Keep all `Sale Condition` values in the primary set (Normal 2,413;
  Partial 245; Abnorml 190; Family 46; Alloca 24; AdjLand 12) so the
  sample stays the documented population; add a **Normal-only sensitivity**
  and per-condition error diagnostics. Planner may promote Normal-only to
  headline only with the population change stated everywhere.

### 5.2 Price bands — recommendation: fixed dollar bands

Options considered: (a) quantile/quintile bands — equal n (~585/band)
but data-derived edges (probe quintiles ≈ $124k / $146.5k / $178.7k /
$230k), uninterpretable to a reader, and edges would shift with any
sample change (and must be train-derived to avoid test leakage);
(b) **fixed round-dollar bands** — interpretable, pre-registered,
comparable across models/sensitivities.

**Recommended primary bands (by actual `SalePrice`):**
`< $100k`, `$100k–<$150k`, `$150k–<$200k`, `$200k–<$300k`, `≥ $300k`.
Measured full-sample counts: **237 / 1,016 / 801 / 638 / 238**
(n=2,930; ≈same after removing the 5 outliers — coder re-asserts).
Every band has n ≥ 237, adequate for stable MAE/bias estimates **if
diagnostics use out-of-fold predictions for all 2,925 rows** (5-fold CV
OOF). A single 80/20 holdout would leave only ~47 rows in the bottom/top
bands — too noisy for the headline table; holdout may be reported as a
secondary check, OOF is the primary diagnostic basis. Quantile bands may
appear as a sensitivity appendix, edges computed on training data only.

Interpretation warning (must appear with the band table): banding by
actual price mechanically produces over-prediction in the bottom band
and under-prediction in the top band (regression to the mean /
selection on the outcome). Report it as a diagnostic pattern, compare
models on the same bands, and do not claim the model is "biased against"
a price tier from band bias alone. A predicted-price banding may be
shown alongside for the calculator ("homes the model prices at X
typically sold for …").

### 5.3 Metrics (overall + per band, same definitions everywhere)

Per band and overall, for each model: **n, share of sample, median actual
price, MAE ($), RMSE ($), MAPE (%), median APE (%), bias = mean(pred −
actual) ($), bias % = mean((pred − actual)/actual), % within ±10% and
±20% of actual.** Overall also: R², RMSLE (or RMSE on log price).
Definitions/caveats: RMSE ≥ MAE and is dominated by large (usually
high-price) errors — that contrast is itself a finding; MAPE is
asymmetric (over-prediction unbounded, under-prediction capped at 100%)
and inflates at low prices — always pair with median APE and MAE;
dollar MAE will naturally rise with price band even at constant %
error — judge fairness across bands on % metrics, judge money impact on
$ metrics. Report metrics in nominal 2006–2010 dollars, rounded
sensibly ($100 / 0.1%), with n next to every band figure.

## 6. Baselines, models, validation, log target

- **Baselines (mandatory, same OOF protocol):** (1) training-fold median
  price for every home; (2) price-per-sq-ft baseline: training-fold
  median `SalePrice / Gr Liv Area` × home's `Gr Liv Area`. A model that
  cannot beat both, overall and in most bands, is not a finding.
- **Models (all sklearn, no new dependency):** Ridge (regularised linear,
  one-hot + scaled numerics; ordinal quality scales may be mapped to
  ordered scores with the mapping documented, or one-hot — planner
  fixes), RandomForestRegressor, HistGradientBoostingRegressor
  (native missing handling is an option, but structural-NA encoding
  §2.2 still applies to categoricals). No XGBoost/LightGBM — not in the
  pinned stack; adding one needs a plan change.
- **Log target:** price is right-skewed and documentation notes
  heteroscedasticity (error variance grows with price) that a log
  transform alleviates. Recommend primary models trained on
  `log1p(SalePrice)` via `TransformedTargetRegressor`, evaluated after
  back-transform in dollars (all §5.3 metrics in $/% space, never log
  space alone). State the back-transform caveat: `expm1` of a log-space
  mean estimates a median-like quantity and can understate the mean;
  optional smearing/bias correction as a stated sensitivity, not silent.
  Compare at least one raw-target model to show the log choice's effect
  by band (expect: better % error low/mid bands, possibly worse $ RMSE
  top band).
- **Validation:** primary = 5-fold CV (shuffled, seed 42) OOF predictions
  for band diagnostics; hyperparameter tuning, if any, nested or on
  training folds only with a small stated grid — no tuning on OOF/test
  metrics. Sensitivities: temporal split (train 2006–2009, test 2010,
  n=341 partial year — expect worse error, crisis drift) and/or
  neighbourhood-grouped folds (§4). Fix `random_state=42` everywhere.
- **Calculator (Streamlit):** a small set of interpretable inputs
  (living area, overall quality, neighbourhood, year built, garage,
  bathrooms, lot area…) with defaults = sample medians/modes and ranges
  clipped to observed values; other features held at stated defaults —
  the app must say which features are fixed, show the estimate with the
  matching band's OOF MAE/±% context, and carry the §1 caveat banner.
  No address/PID input, no map pin implying a real-property valuation.

## 7. Fetch protocol and fallback

Retry with backoff, stop after 3 attempts per file; use locally cached
download if present; record URL, download date, bytes, SHA-256, row/col
counts in `data_source.json` and fail loudly on drift from §2 anchors
(2,930 × 82; median $160,000) rather than silently accepting a changed
file. Only if JSE is genuinely unavailable and no cache exists: switch to
UCI fallback (§3) as a **planner-approved scope change** (different
geography/units/features), never a silent substitution, and never
labelled synthetic. `--offline`/`--use-cache` rebuilds from committed
data with no network (portfolio precedent).

## 8. Data-size plan (committed <1 MB/file, <5 MB/day)

- Raw `AmesHousing.txt` = **960,807 bytes < 1 MB** — committable as-is
  under the portfolio rule (planner/publisher may instead git-ignore by
  exact path per §2.3 stricter route; never ignore `data/` generally).
  Documentation txt 19,653 bytes — commit or link; either is fine.
- Do **not** commit: the `.xls` (3,001,856 bytes), any Kaggle/OpenML
  copy, or a second full processed copy of all 82 columns if it pushes
  `data/` toward 5 MB. Processed/OOF prediction CSVs (2,925 rows, slim
  columns, no PID) are tens-to-hundreds of KB — commit those.
- Estimate: raw 0.96 MB + docs 0.02 MB + processed/predictions ≲0.5 MB
  ⇒ `data/` ≈ **1.5 MB**, comfortably inside the rule.

## 9. Dependency pins to reuse (exact, no new dependency)

Day 37 stack verbatim **plus** scikit-learn/scipy from the ML days
(Day 35 most recent; `scikit-learn==1.9.1` is the pin in all 16 prior
days that use it, incl. Day 08 and Day 35; Python 3.12.3):

```
pandas==3.1.1
numpy==2.5.5
matplotlib==3.11.2
plotly==7.1.0
streamlit==1.67.0
requests==2.34.2
pytest==9.2.0
pytest-cov==7.1.0
jupyter==1.1.1
nbformat==5.11.1
scikit-learn==1.9.1
scipy==1.18.1
```

`pyproject.toml`: mirror Day 37/Day 35 (ruff + black line-length 88,
target py312; pytest testpaths `tests`; coverage source `src`; mypy
strict-by-default `disallow_untyped_defs = true`). Dev tools stay in
portfolio-root `requirements-dev.txt` (ruff 0.17.4, black 26.10.1,
pytest-cov 7.1.0, mypy 2.4.1, pre-commit 4.7.0). No openpyxl (no Excel
input), no xgboost/lightgbm/geopandas.

## 10. Anchors for the coder (assert, fail loudly, report drift)

- Raw file: 960,807 bytes, SHA-256 §2.1, tab-delimited, 2,930 rows ×
  82 cols, target `SalePrice` median $160,000, min $12,789, max $755,000.
- `Gr Liv Area > 4000`: exactly 5 rows → primary n=2,925.
- Fixed-band counts (full sample): 237 / 1,016 / 801 / 638 / 238.
- `Sale Condition`: Normal 2,413 / Partial 245 / Abnorml 190 / Family 46
  / Alloca 24 / AdjLand 12. `Yr Sold`: 2006–2009 ≈622–694/yr, 2010: 341.
- Leakage columns (§4) absent from feature matrix; PID absent from all
  committed outputs; structural-NA columns encoded as category, with
  `Lot Frontage` the main true-missing numeric (490 NA).

## 11. Decisions left to the planner

1. Raw-file commit vs git-ignore-by-exact-path (§2.3/§8) — recommend
   commit (provenance, <1 MB, Day 37 precedent) with full attribution.
2. Headline population: all sale conditions minus 5 outliers
   (recommended) vs Normal-only headline (§5.1).
3. Ordinal quality encoding (ordered scores vs one-hot) and part-whole
   column rule (§4); age-feature reference rule (§4).
4. Model set/tuning budget within §6; log-target for all models vs
   comparison design; smearing correction in/out.
5. Sensitivity set: temporal split, neighbourhood-grouped folds,
   quantile bands, `Misc Val` in/out — recommend temporal + Normal-only
   minimum, others if space allows.
6. Calculator input list/defaults and exact chart list, file tree,
   success checklist per AGENTS.md (notebook with error diagnostics is
   the roadmap deliverable; dashboard/calculator is the portfolio form).
