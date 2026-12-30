# Day 53 — Research brief (Stage 1: Researcher)

Roadmap entry (exact, as handed to this stage): "Customer Churn
Prediction. Problem/analysis: Explore churn factors, model
customer-level risk, and propose retention actions. GitHub deliverable:
Churn model, feature importance, and retention plan. Core skills
(Days 52–54 block): Recommenders, clustering, NLP, churn modeling.
Suggested data: UCI Online Retail; public reviews and e-commerce
datasets." One lean verification pass, 2026-12-30. The selected file is
tiny (128.6 KB CSV), so — as on Day 52 — the download itself was
verified to `/tmp` only to confirm schema/prevalence; no project code
was built and nothing was pushed.

Headline finding: a clearly CC BY 4.0 churn dataset exists whose design
already encodes the discipline this day must demonstrate — features
aggregated over months 1–9, a 3-month planning gap, churn label at
month 12. That is a stronger churn story than re-deriving an inactivity
label from retail transactions, and it avoids a third reuse of Online
Retail. The roadmap's suggested data is a suggestion for the 52–54
block jointly (Day 52 already used UCI Online Retail II); the planner
records this deviation and its reason in `plan.md`.

## Candidate evaluation (licence first, verified 2026-12-30)

| Candidate | Licence (primary record / best available) | Access / fit | Verdict |
|---|---|---|---|
| **Iranian Churn (UCI 563, donated 2020-04-08, DOI 10.24432/C5JW3Z)** | **CC BY 4.0 — read directly on the UCI record** `https://archive.ics.uci.edu/dataset/563/iranian+churn+dataset`, licence section: "This dataset is licensed under a Creative Commons Attribution 4.0 International (CC BY 4.0) license. This allows for the sharing and adaptation of the datasets for any purpose, provided that the appropriate credit is given." Attribution: Iranian Churn [Dataset]. (2020). UCI Machine Learning Repository. https://doi.org/10.24432/C5JW3Z | Public zip, no key/account (verified below). 3,150 telecom customers, 13 features + label, explicit observation/planning-gap/label windows. | **Selected.** |
| IBM Telco Customer Churn (Kaggle `blastchar/telco-customer-churn`, file `WA_Fn-UseC_-Telco-Customer-Churn.csv`, 7,043 rows) | **Murky — no clean grant found.** Kaggle mirrors variously state Licence "Unknown"; secondary sources claim CC BY 4.0, Apache 2.0 (the IBM GitHub code-patterns repo licence, not clearly the data), or "public domain" with no primary citation; one audit states plainly "The page carries no licence… check with IBM before commercial use." Fictional/sample customers per IBM. | Kaggle-gated on Kaggle; also no snapshot date, no prediction horizon, no guarantee features predate churn — the exact traps in the brief below (`TotalCharges` blanks, tenure×monthly ≈ total). | Rejected: licence not verifiable from a primary record + fictional data + undefined label timing, despite being the most familiar churn table. |
| Cell2Cell (Teradata Center, Duke 2003 tournament; Kaggle `jpacse/datasets-for-churn-telecom`) | **Unknown** on the Kaggle record; no CC/public-domain grant found from Duke/Teradata. | Kaggle-gated; 71,047 rows / 58 attributes in the common mirror (a "balanced"/preprocessed variant, so prevalence is distorted by construction). | Rejected: unknown licence + gate + balanced-sample prevalence trap. |
| KKBox WSDM 2018 Churn (Kaggle competition) | Competition rules govern use; data under Kaggle/WSDM Cup terms, account + rules acceptance required, redistribution not granted. No CC licence. | Gated; multi-GB behavioural logs; excellent label definition (no renewal within 30 days of expiry) but disproportionate for one day. | Rejected: restrictive competition terms + gate + size. Its 30-day renewal definition is still a useful framing reference. |
| Churn Modelling / bank `Exited` (Kaggle `shrutimechlearn/churn-modelling`, `Churn_Modelling.csv`, 10,000 rows) | **Unknown** on the canonical Kaggle record (some re-uploads claim MIT, which cannot re-license someone else's data). Origin/provenance undocumented; surnames + IDs included. | Kaggle-gated. | Rejected: unknown licence + unknown provenance. |
| Bank Marketing (UCI 222, Moro/Rita/Cortez 2014, DOI 10.24432/C5K306) | CC BY 4.0 (UCI record, corroborated in search extracts of the record). | Public, clean — but the target is term-deposit subscription after a campaign call, **not churn**. Calling it churn (as some Kaggle re-uploads do) would be mislabelling. | Rejected: wrong target, despite clean licence. |
| Online Retail II (UCI 502, CC BY 4.0) / Online Retail (UCI 352) | CC BY 4.0 (Day 52 brief; 502 licence corroborated, footer visual confirm still owed there). | Already used Days 10–12 and 52. No churn label exists: one would have to be constructed as "no purchase in a future inactivity window", which imports right-censoring at 2011-12-09 (customers still active but not yet re-ordered look like churners), wholesale reorder cycles that make any fixed window arbitrary, and label/feature windows that must be hand-built and defended. Doable, but it re-teaches Day 52's data and buries the churn lesson under label-construction caveats. | Rejected for Day 53: reuse + constructed-label censoring traps when a purpose-built, CC BY churn set with a designed planning gap exists. Documented as fallback only if the planner/Victor prefer e-commerce continuity over telecom churn. |
| Synthetic generator (seed 42) | n/a | n/a | Not needed — real CC BY 4.0 data passed both gates. Fallback only, labelled `synthetic: true`, if UCI becomes unreachable. |

## Selected dataset facts (verified from UCI page + actual download)

Download verification (2026-12-30, `/tmp/day53-research/` only):
`https://archive.ics.uci.edu/static/public/563/iranian+churn+dataset.zip`
returned **HTTP 200** on HEAD probe and on download — **41,943 bytes**,
SHA-256
`696c3a1812267980751f30d19193a1b430ac4ad76172bb089e664c96813ead66`.
Zip contains exactly one member, `Customer Churn.csv` (**131,728
bytes**; UCI page lists 128.6 KB, i.e. KiB), SHA-256
`90d5fb6bd1630cd4de4b4d28fcf8b4cb92a8f6ab7484605b0799d47386f7dbe1`
(this CSV hash also appears in an independent published audit of this
record, corroborating that the file is the canonical one). The
near-miss URL `.../563/iranian+churn.zip` returns 404 — the URL above
is the only correct one. Coder re-downloads, re-verifies both hashes,
records them in `data/data_source.json`; a mismatch means investigate
and report, never proceed silently.

- **Design (UCI page, verbatim substance):** randomly collected from an
  Iranian telecom company's database over 12 months; 3,150 rows, each
  one customer. "All of the attributes except for attribute churn is
  the aggregated data of the first 9 months. The churn labels are the
  state of the customers at the end of 12 months. The three months is
  the designated planning gap." No missing values (page and file agree:
  0 missing in every column).
- **Actual header names in the file** (code must use these, including
  the double spaces — normalise on load and assert the normalised set):
  `Call  Failure`, `Complains`, `Subscription  Length`,
  `Charge  Amount`, `Seconds of Use`, `Frequency of use`,
  `Frequency of SMS`, `Distinct Called Numbers`, `Age Group`,
  `Tariff Plan`, `Status`, `Age`, `Customer Value`, `Churn`.
  That is **14 columns = 13 features + label**, although the UCI text
  says "13 columns" and its variables table paginates 10 of 14 — trust
  the file. There is **no customer-ID column in the file**, despite
  "Anonymous Customer ID" appearing in the page's additional-variable
  list; row identity is positional only.
- **Label/prevalence (verified in file):** `Churn` 1 = churned by end
  of month 12, 0 = not. **495 positives / 3,150 = 15.71% prevalence**
  (2,655 negatives). Moderate imbalance: a dummy "nobody churns"
  scores 84.29% accuracy and 0 recall — accuracy must never headline.
- **Schema traps, all verified in the file:**
  - `Age` and `Age Group` are the **same variable twice**: Age Group
    1–5 maps deterministically to Age 15/25/30/45/55 (representative
    ages, not exact ages). Keep at most one (recommend Age Group,
    ordinal) — keeping both is pure collinearity and double-counts in
    importance rankings.
  - `Charge Amount` is ordinal 0–10 in the file (page says 0: lowest
    to 9: highest — the file has a value 10, 7 rows, 0 churners).
    56.2% of customers sit at level 0, and level 0 churns at 23.81%
    vs 6.97% at level 1 and ≤5.8% at levels 2–4. It is a binned
    charge, not currency — never present it as money.
  - `Tariff Plan`: 1 = pay-as-you-go (2,905 customers, 16.83% churn),
    2 = contractual (245 customers, 2.45% churn, only 6 positives —
    small-cell caution in every segment table).
  - `Status`: 1 = active (2,368, 5.28% churn), 2 = non-active (782,
    47.31% churn). Strongest single split after `Complains`
    (241 complainers, 82.99% churn, vs 10.14% for non-complainers).
  - Usage is zero-inflated and right-skewed: `Seconds of Use` median
    2,990, max 17,090, 154 exact zeros (81 of them churned);
    `Frequency of SMS` median 21, max 522, 603 zeros. Churners use far
    less in months 1–9 (median seconds 1,182 vs 3,530; median distinct
    numbers 10 vs 23; median Customer Value 96.84 vs 268.07).
  - `Subscription Length` (tenure, months): min 3, median 35, max 47,
    and **nearly identical by class** (median 35 both; means 31.89
    churn vs 32.66 non-churn; point-biserial r ≈ −0.03). Do not import
    the Telco "low tenure = high churn" story — it is not in this
    data. Note also left-truncation/survivor bias: everyone here
    already survived to be sampled with ≥3 months' subscription, so
    early-life churn is structurally under-represented.
  - `Call Failure` is essentially unrelated to churn marginally
    (r ≈ −0.01; medians 5 vs 6) — a useful honest null to report
    rather than a feature to force into the story.
  - **Exact-duplicate feature vectors: 314 duplicate rows beyond the
    first occurrence, in 162 duplicate groups, 14 of which carry
    conflicting labels.** With no customer ID, these may be distinct
    customers with identical aggregates (plausible given coarse
    ordinal/binary fields) rather than data errors — so do not
    silently dedupe (that would change prevalence and discard real
    customers), but a naive random split puts identical vectors on
    both sides and leaks. Split must group by exact feature-vector
    hash (below), and the duplicate count must be disclosed.
  - `Customer Value` ("the calculated value of customer", formula not
    disclosed by UCI) is a derived quantity almost certainly computed
    from usage/charge. It is legitimate only if computed from the
    months 1–9 window as the page states; because the formula is
    undisclosed, treat it as a leakage-suspect derived feature (see
    deny-list/ablations), not as ground-truth revenue.

## Churn discipline (the point of the day — planner locks, coder obeys)

- **Label definition:** contract/subscription churn as recorded by the
  operator — customer state at end of month 12 — *not* inactivity
  inferred from usage. State exactly this in every doc; do not claim
  a churn date, a reason, or voluntary-vs-involuntary split: none is
  in the data. The estimand is "probability this customer, as observed
  over months 1–9, is recorded as churned by month 12, given a
  3-month intervention gap" — a risk score for prioritising retention
  effort during the gap, not a real-time alarm.
- **Observation / prediction windows:** features = months 1–9
  aggregates only; months 10–12 are the planning gap + label
  realisation. Any feature that could only be known after month 9 is
  leakage by definition. The dataset's design guarantees this *if*
  UCI's description is accurate — say "per UCI's documented design",
  because the file itself carries no timestamps to audit it with.
- **Leakage deny-list (never features):** `Churn` itself; any
  churn-reason / save-offer / retention-contact outcome field (none
  present — assert absence in code); customer ID (absent in file —
  assert); post-window aggregates of any kind. **Suspect-derived,
  ablate:** `Customer Value` (undisclosed formula) and `Status`
  (non-active in months 1–9 is a legitimate early-warning signal per
  the documented window, but semantically adjacent to the label —
  "already going quiet"). Primary model recommendation: exclude
  `Customer Value` and duplicate `Age`; keep `Status` in the primary
  model but report a **with/without-Status (and with/without-
  Customer-Value) ablation** on validation, so readers see how much
  headline performance is "detecting customers already disengaging"
  vs predicting from usage/complaints/tariff. If performance collapses
  without Status, say so plainly — that is a finding, not a failure.
  The Telco analogue to name in docs: `TotalCharges ≈ tenure ×
  MonthlyCharges` and its blank-string missingness — not present here,
  but the same derived-feature suspicion applies to Customer Value.
- **Tenure/contract traps:** subscription length is weak here (above);
  contractual customers barely churn (6/245) partly because a contract
  mechanically prevents leaving during its term — that is a
  structural constraint, not satisfaction, and the model must not be
  read as "contracts cause loyalty". Pay-as-you-go customers can leave
  any time, so their label mixes dissatisfaction with low commitment.
- **Right-censoring:** customers labelled 0 are "not churned by month
  12", not "never churn" — some churn in month 13+. The binary label
  also hides *when* in months 10–12 churn happened, so no survival/
  hazard claims, no "days-to-churn" output. Conversely, anyone who
  churned before sampling is absent entirely (left truncation, above).
- **Class imbalance:** 15.71% prevalence. No SMOTE/oversampling of the
  test set ever; if `class_weight` or resampling is used in training,
  it must be inside the training fold only and its effect on
  calibration measured — ranking gains bought by destroying
  probability meaning must be reported, not hidden. Prefer
  unweighted probabilistic models + threshold choice (below).
- **Calibration is a deliverable, not a nicety:** a retention team
  spends money per alert, so predicted probabilities must mean
  something. Report Brier score and a calibration curve (binned
  predicted vs observed, test set, with bin counts) for the headline
  model; if recalibration (Platt/isotonic) is applied, fit it on
  validation/CV out-of-fold predictions only, never on test.
- **Cost/threshold framing (labelled assumptions, no causal claim):**
  threshold is chosen on validation by an explicit expected-value
  rule, e.g. alert if `p(churn) × save_rate × margin_saved >
  offer_cost`, with every input labelled an assumption (illustrative
  grid, e.g. offer cost 5/10/20 units, save rate 10/20/30%, margin
  100/200 units — planner locks the grid; currency is illustrative
  because Charge Amount is ordinal, not money). Report the chosen
  threshold, the alert volume it implies, and sensitivity across the
  grid. Never claim the offer *causes* saves at the assumed rate —
  there is no experiment in this data; uplift would need an A/B test,
  which the retention plan should propose.
- **Split strategy:** no timestamps and no customer ID, so temporal
  and customer-grouped splits are impossible — state this limitation
  rather than simulating it. Use a **stratified, duplicate-grouped**
  split: group = hash of the exact feature vector (162 duplicate
  groups stay intact on one side), stratified on `Churn`, seed 42.
  Recommended shape (planner locks): locked 20% test holdout
  (≈630 customers, ≈99 expected positives — small, so report
  bootstrap CIs), all tuning/threshold/calibration decisions by
  stratified-group cross-validation inside the 80% train only; test
  touched once. A repeated-CV estimate may accompany the holdout as a
  stability check, clearly labelled, never cherry-picked against it.
- **Metrics:** primary **PR-AUC / average precision** (baseline =
  prevalence 0.157 — always print the baseline next to it);
  ROC-AUC secondary; Brier + calibration curve; precision/recall/F1
  **at the validation-chosen threshold only** (no threshold shopping
  on test); **precision@k / recall@k at a stated alert budget**
  (e.g. top 50/100 scored customers — the operationally real
  question "if the team can call N people, how many churners do we
  reach?"); lift over prevalence at that budget. Accuracy only as a
  cautionary footnote beside the 84.29% dummy. Bootstrap 95% CIs
  (1,000 resamples, seed 42) for headline PR-AUC differences vs
  baselines. Segment metrics by tariff plan and status, with cell
  counts (contractual positives = 6 overall — wide uncertainty,
  say so).
- **Baselines (always reported first):** (1) prevalence/dummy
  (constant p = train prevalence); (2) a transparent rule a manager
  could run without ML — verified full-data rates to sanity-check
  against: `Complains = 1` flags 241 customers at 82.99% churn
  (recall 40.4% of all churners); `Status = 2` flags 782 at 47.31%
  (recall 74.7%); either flag: 865 customers, 49.60% churn, recall
  86.7%. The rule baseline's alert volume is part of the comparison —
  a model that only matches the rule at the same volume has added
  ranking/calibration, not magic, and the docs must say which.
- **Feature importance:** permutation importance on validation (or
  out-of-fold) with PR-AUC drop, repeated with seed variation, plus
  logistic-regression coefficients (standardised) for direction.
  Importance = predictive contribution in this sample, **not causal
  effect**: "complains predicts churn" does not mean suppressing
  complaints retains anyone; correlated usage features
  (seconds/frequency/distinct-numbers/SMS) will share/split credit —
  consider grouped permutation for the usage block and report both.
  No SHAP dependency (not in pinned set); permutation + coefficients
  suffice and are own-code/sklearn.
- **Retention plan framing:** segments defined by risk × value ×
  actionable signal, e.g. complainers (service recovery first),
  non-active pay-as-you-go (win-back/reactivation offer), low-usage
  but active (engagement/plan-fit check), high Customer Value at
  high risk (priority human outreach — Customer Value may be used
  for *prioritisation* even if excluded from model features),
  contractual (renewal-window timing, not discounting). Each action
  states owner, alert budget, assumed cost, and the experiment that
  would prove it works (randomised holdout). No causal uplift claim,
  no "save X customers" promise — expected-value arithmetic under
  labelled assumptions only.

## Models (own code, sklearn only — no new dependency)

1. **Dummy/prevalence + rule baseline** (above).
2. **Logistic regression** (standardised numeric, ordinal treated as
   numeric with the assumption stated, or one-hot for tariff/status/
   complains; regularisation tuned on validation CV). Interpretable
   coefficients serve the "explore churn factors" deliverable.
3. **Gradient-boosted trees via sklearn `HistGradientBoostingClassifier`**
   and/or `RandomForestClassifier` (planner locks one tree model to
   keep the comparison lean; HGB preferred — handles skew/zero-
   inflation without transforms). Hyperparameters tuned on validation
   CV only, small grid, seed 42.
No XGBoost/LightGBM/CatBoost/SHAP/imblearn — none is in the pinned
set and none is needed at n = 3,150. Class-weight variants only as a
labelled sensitivity with calibration impact shown.

## Data size and raw-commit strategy (exact recommendation)

The whole dataset is 41,943 bytes zipped / 131,728 bytes CSV — far
under the portfolio rule (<1 MB/file, <5 MB/day). **Commit the raw
CSV as-is** (`data/raw/Customer Churn.csv`, or a normalised filename
with the original recorded in `data/README.md` — planner locks; if
renamed, bytes unchanged and hash still verifiable), plus
`data/data_source.json` (URL, DOI, licence, both SHA-256 hashes, row
count, prevalence, `synthetic: false`). Pipeline fetch (stdlib
`urllib`/`zipfile`) from the verified URL with SHA-256 verification
regenerates it byte-identically; `--offline` runs from the committed
copy. No gitignore of `data/`; processed tables (metrics, calibration
bins, segment tables, scored test customers if committed — 630 rows
is small) budgeted well under 5 MB total. Deterministic output rules
from Days 50–52 apply: stable sorts with explicit tie-breaks (score
ties broken by a fixed secondary key, never `argpartition` order),
fixed seeds everywhere, and **no environment `*_version` rows in
byte-compared processed tables**.

## Dependencies (pinned; match Day 52, minus what Day 53 does not need)

Day 52 `requirements.txt` verbatim (Python 3.12.3): `pandas==3.1.1`,
`numpy==2.5.5`, `matplotlib==3.11.2`, `plotly==7.1.0`,
`streamlit==1.67.0`, `requests==2.34.2`, `pytest==9.2.0`,
`pytest-cov==7.1.0`, `jupyter==1.1.1`, `nbformat==5.11.1`,
`scikit-learn==1.9.1`, `scipy==1.18.1`, `openpyxl==3.1.5`.
Recommendation: Day 53 = Day 52 pins **without `openpyxl`** (CSV
source, no xlsx reader needed — dropping it is a documented,
justified deviation, not drift); `requests` likewise unused (stdlib
fetch) but Day 52 kept it for pin consistency — planner decides and
records either way. No new runtime dependency.

## Caveats for every doc

One Iranian telecom operator, one 12-month window (calendar dates not
published; donated 2020), 3,150 randomly sampled customers — not a
market, not current, not transferable to e-commerce/SaaS churn
without revalidation. Features are 9-month aggregates: no recency,
trend, or event sequence can be recovered, so "declining usage"
stories cannot be told from this file. Age is a 5-level representative
band; charge is an 11-level ordinal; Customer Value's formula is
undisclosed. Contractual churn is structurally suppressed. Offline
PR-AUC on a random holdout estimates ranking quality on similar
customers from the same operator/period — it is not retention uplift,
revenue saved, or production readiness. Attribution: Iranian Churn
[Dataset]. (2020). UCI Machine Learning Repository.
https://doi.org/10.24432/C5JW3Z — CC BY 4.0.

## Known gaps

- Licence: **confirmed directly on the UCI record** (quoted above) —
  unlike Day 52, no footer-confirm debt is carried into planning;
  publisher still re-checks the live page at push as routine.
- UCI page vs file discrepancies (13 vs 14 columns, Charge Amount
  0–9 vs 0–10, "Anonymous Customer ID" listed but absent, Age not in
  the page's feature list but present in the file): resolved in
  favour of the file above; coder asserts the file schema and fails
  loudly on drift.
- Whether `Status`/`Customer Value` were truly measured inside
  months 1–9 cannot be audited from the file (no timestamps); the
  ablation requirement above is the mitigation, and docs must carry
  the "per UCI's documented design" qualifier.
- Duplicate feature vectors (314 extra rows, 14 conflicting-label
  groups): grouped split mitigates leakage; whether they are distinct
  customers is unknowable without IDs — disclose, do not dedupe by
  default. Planner may add a deduped sensitivity, labelled as such.
- Roadmap deviation: suggested data was UCI Online Retail / e-commerce
  reviews; selected data is telecom churn for the licence + label-
  design reasons above. Planner records the deviation; if Victor
  prefers e-commerce continuity, the fallback is the constructed-
  inactivity-label design on Online Retail II with its censoring
  caveats — that is a plan-level decision, not a researcher one.
