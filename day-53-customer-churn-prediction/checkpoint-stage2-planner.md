# Checkpoint — Stage 2 Planner (Day 53, 2026-12-30)

Produced: `plan.md` (only file besides this checkpoint; no code built,
nothing pushed). Plan mirrors Day 52 structure/gates (file tree,
src/tests layout, 5 charts, docs/methods_and_caveats.md,
outputs/insights_summary.md, screenshots/dashboard.png, LICENSE,
.pre-commit-config.yaml, both requirements.txt copies); brief-vs-plan
differences are listed at the top of `plan.md` and plan wins.

Roadmap deviation locked and documented: suggested data was UCI
Online Retail / e-commerce reviews; plan uses **Iranian Churn (UCI
563, DOI 10.24432/C5JW3Z, CC BY 4.0 confirmed on the record)** because
Day 52 already used Online Retail II and retail has no churn label
(constructed inactivity label = right-censoring + arbitrary window),
whereas UCI 563 has a designed label: features months 1–9, 3-month
planning gap, churn state at end of month 12. Telecom, not e-commerce;
no transfer claim.

Verified numbers carried from the brief (planner did not re-fetch):
3,150 rows, 14 cols (13 features + `Churn`, double spaces in
`Call  Failure` / `Subscription  Length` / `Charge  Amount`), 0
missing, no customer-ID column, 495 positives = 15.71% prevalence
(dummy accuracy 84.29%, PR-AUC baseline 0.157); zip 41,943 B SHA-256
696c3a18…ead66, CSV 131,728 B SHA-256 90d5fb6b…dbe1, committed raw at
`data/raw/customer_churn.csv` (renamed, bytes unchanged, zip
gitignored); `Age` deterministic recode of `Age Group` (drop `Age`);
`Charge Amount` ordinal 0–10 (level 0 = 56.2%, 23.81% churn);
`Complains=1` 241 at 82.99% (recall 40.4%), `Status=2` 782 at 47.31%
(recall 74.7%), either flag 865 at 49.60% (recall 86.7%) = rule
baseline; contractual tariff 245 customers / 6 churners (2.45% vs
pay-as-you-go 16.83%, small-cell flag); subscription length median 35
both classes (no tenure story), call failure ~null; **314 duplicate
rows / 162 groups / 14 conflicting-label groups** — never deduped,
grouped in every split. Deps = Day 52 pins minus `openpyxl`
(`requests` kept for pin consistency, recorded); no new dependency.

Design locked in plan: primary 11 features (all except `age`,
`customer_value`, label) with deny-list (label, `age`, ID/reason/
offer fields asserted absent, post-month-9 aggregates;
`customer_value` ablation-only); transforms identical for both
learned models (binary recodes tariff/status, ordinal charge/age
group, log1p on 5 skewed counts, StandardScaler inside training
folds for LR only, HGB unscaled); no SMOTE/class_weight. Models in
order: dummy prevalence, complains/non-active tier rule (train tier
rates), logistic regression (C ∈ {0.01,0.1,1,10}), sklearn
HistGradientBoosting only — no RandomForest (plan difference 2;
HGB handles skew/zero-inflation, better calibration at n=3,150).
Split: StratifiedGroupKFold(5, shuffle, seed 42) on the 12-column
group key (= brief's 13-feature grouping since `Age` is deterministic),
fold 0 = locked test ≈20% (~630, ~99 expected positives, exact
measured), folds 1–4 = train; all tuning/calibration/threshold/
importance/ablation decisions by 5-fold grouped OOF inside train;
test touched once with locked configs refit on full train. Selection
by OOF PR-AUC, tie-breaks locked, headline = better family unless
gap < 0.005 → logistic regression. Metrics: PR-AUC primary (baseline
printed), ROC-AUC, Brier + 10-bin calibration/ECE, precision/recall/
F1 + confusion at pre-registered 0.25 (primary) and 0.50, precision@k/
recall@k/lift at top 5/10/20% alert budgets (absolute k printed),
segment churn rates with small-cell flags, bootstrap 1,000 seed 42
paired CIs for test PR-AUC/Brier differences. Calibration mandatory:
Platt (own code, logistic on clipped logit) fitted on train OOF only,
headline probabilities calibrated, uncalibrated beside them.
Ablations A–D (primary / −Status / +Customer Value / −Status
+Customer Value) × both families on OOF only with locked
interpretation; permutation importance on OOF (11 features + grouped
usage block, 10 repeats seeds 42–51) + LR per-SD coefficients, never
causal. Cost grid: offer {5,10,20} × save rate {10,20,30%} × margin
{100,200} = 18 cells, alert if p·save·margin > cost, central
10/(0.20·200) = p* 0.25, EV = TP·save·margin − alerts·cost, labelled
assumptions, no causal/uplift claim. Retention: 5-segment mutually
exclusive priority waterfall (complainers → non-active pay-as-you-go
→ non-active contractual → active pay-as-you-go charge-0 → active
other) summing to 3,150, each with action/owner/randomised-holdout
experiment. Deliverables exact: 16 processed CSVs with columns named
in plan §6 (incl. scored_test_customers.csv ~630 rows, positional
row_index not a customer ID; model_meta block in data_source.json,
no 17th table), 5 named charts each sourced from a named processed
CSV, ~14-cell notebook (reads committed tables, no refit), Streamlit
5 tabs with logistic risk scorer bounded to observed ranges from
feature_summary.csv (coefficients + Platt from committed files, no
pickle) and on-tab disclaimer. Determinism: seed 42, stable sort
score desc + row_index asc, never argpartition, floats 6 dp, offline
rebuild byte-identical, no *_version/runtime/timestamp rows in
byte-compared tables; data budget raw 0.13 MB / processed ≤0.5 MB /
total ≤1.0 MB; .gitignore must not exclude data/ or raw CSV, zip
excluded. Tests per file specified incl. leakage deny-list test and
duplicate-group disjointness test; gates: black/ruff/mypy clean from
inside day folder, pytest coverage ≥30 floor (one figure recorded,
app.py via smoke), pipeline+pytest <8 min, Streamlit smoke ≥8502 +
real screenshot, hand-validation = headline test PR-AUC +
precision@10% recomputed from scored_test_customers.csv,
orchestrator validate 11/11, root README/CHANGELOG spec. §8 success
checklist: 21 items.

Known gaps: exact test-fold n/positives/prevalence and all model
numbers unmeasured until the coder runs (plan asserts the brief's
full-data facts and stop-and-reports on mismatch); Status/Customer
Value timing inside months 1–9 unauditable without timestamps
(ablations + "per UCI's documented design" qualifier mitigate);
duplicates' identity unknowable without IDs (grouped split +
disclosure); licence confirmed on the record, publisher re-checks at
push as routine.

Next role first step: coder scaffolds the day folder per plan §3,
creates the venv with pinned deps (Day 52 minus openpyxl), fetches
and SHA-verifies the UCI 563 zip/CSV, commits the raw CSV, and asserts
the §2.1 schema/prevalence/duplicate facts before writing model code.
