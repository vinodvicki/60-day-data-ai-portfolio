# Checkpoint — Stage 1 Researcher (Day 53, 2026-12-30)

Produced: `research_brief.md` (only file besides this checkpoint; no
project code built, nothing pushed; verification download went to
`/tmp/day53-research/` only).
Verified: Iranian Churn (UCI 563, donated 2020-04-08, DOI
10.24432/C5JW3Z) selected — licence **CC BY 4.0 read directly on the
UCI record** https://archive.ics.uci.edu/dataset/563/iranian+churn+dataset
("licensed under a Creative Commons Attribution 4.0 International
(CC BY 4.0) license… sharing and adaptation… for any purpose, provided
that the appropriate credit is given"); no licence-confirm debt.
Download https://archive.ics.uci.edu/static/public/563/iranian+churn+dataset.zip
verified live 2026-12-30 (HEAD + GET HTTP 200, 41,943 B zip, SHA-256
696c3a1812267980751f30d19193a1b430ac4ad76172bb089e664c96813ead66;
single member `Customer Churn.csv` 131,728 B, SHA-256
90d5fb6bd1630cd4de4b4d28fcf8b4cb92a8f6ab7484605b0799d47386f7dbe1;
near-miss `iranian+churn.zip` 404s). Design per UCI: features =
months 1–9 aggregates, 3-month planning gap, churn label = state at
end of month 12. File: 3,150 rows, 14 columns (13 features + `Churn`;
page says 13 columns — trust the file), 0 missing anywhere, no
customer-ID column despite the page listing one, double spaces in
`Call  Failure` / `Subscription  Length` / `Charge  Amount` headers.
Prevalence verified: 495/3,150 = 15.71% churn (dummy accuracy
84.29%). Traps verified in file: `Age` is a deterministic recode of
`Age Group` (15/25/30/45/55) — keep one; `Charge Amount` ordinal
0–10 (page says 0–9), level 0 = 56.2% of customers at 23.81% churn;
`Complains=1` 241 customers at 82.99% churn (recall 40.4%);
`Status=2` non-active 782 at 47.31% (recall 74.7%); either flag 865
at 49.60% (recall 86.7%) — rule baseline; contractual tariff only
245 customers / 6 churners (2.45% vs pay-as-you-go 16.83%);
subscription length near-identical by class (median 35 both) — no
Telco tenure story; call failure ~null (r ≈ −0.01); usage
zero-inflated (154 zero-seconds rows); **314 exact-duplicate feature
rows in 162 groups, 14 with conflicting labels** — split must group
by feature-vector hash, do not silently dedupe. Brief locks the churn
discipline: label = operator-recorded churn by month 12 (not
inactivity, no churn date/reason, right-censoring + left-truncation
stated); leakage deny-list + mandatory with/without-`Status` and
with/without-`Customer Value` (undisclosed derived formula) ablations,
primary model drops Customer Value + duplicate Age; no timestamps/ID
so stratified duplicate-grouped split seed 42 (locked 20% test,
tuning by CV inside train), limitation stated; PR-AUC primary
(baseline 0.157 printed), ROC-AUC, Brier + calibration curve,
precision/recall at validation-chosen threshold only, precision@k at
stated alert budget, bootstrap CIs; cost/threshold via labelled
assumption grid (offer cost vs save-rate × margin), no causal uplift
claim; permutation importance (grouped usage block) + logistic
coefficients, not causal; retention segments risk × value × signal
with randomised-holdout experiment proposed. Models: dummy + rule,
logistic regression, sklearn HistGradientBoosting (planner locks);
no XGBoost/SHAP/imblearn. Raw commit: whole CSV is 131,728 B —
commit raw + `data_source.json`, SHA-verified stdlib fetch, well
under 1 MB/file and 5 MB/day; deterministic sorts/tie-breaks, no
`*_version` rows in byte-compared tables. Deps: Day 52 pins verbatim
minus `openpyxl` (CSV source; `requests` keep/drop = planner call,
recorded).
Rejected: IBM Telco (licence murky — Kaggle mirrors "Unknown",
CC BY/Apache/public-domain claims with no primary grant, fictional
customers, no snapshot/horizon); Cell2Cell (licence Unknown, Kaggle
gate, balanced variant distorts prevalence); KKBox (competition
terms, gate, size); Churn Modelling bank `Exited` (licence Unknown,
provenance undocumented); UCI Bank Marketing 222 (CC BY 4.0 but
target is term-deposit subscription, not churn — mislabelling risk);
Online Retail II/352 (CC BY 4.0 but Days 10–12 + 52 reuse, and churn
label would need inactivity-window construction with right-censoring
at 2011-12-09 — documented fallback only).
Known gaps: page-vs-file schema discrepancies resolved for the file
(coder asserts schema); Status/Customer Value timing inside months
1–9 unauditable without timestamps (ablation + "per UCI's documented
design" qualifier is the mitigation); duplicates' identity unknowable
without IDs (grouped split + disclosure); roadmap suggested Online
Retail/e-commerce data — deviation to telecom churn is reasoned in
the brief, planner records it (Victor preference for e-commerce
continuity would flip to the documented fallback design).
Next role first step: planner locks in `plan.md` the roadmap-deviation
note, primary feature set + ablation list, split/CV shape, model set
+ tuning grids, threshold cost-assumption grid + alert budgets,
processed-table list with size budget, and file tree.
