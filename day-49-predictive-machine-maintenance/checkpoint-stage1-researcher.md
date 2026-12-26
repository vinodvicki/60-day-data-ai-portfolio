# Checkpoint — Stage 1 Researcher (Day 49, 2026-12-26)

## What was produced
- `research_brief.md` in this folder (full verified brief per AGENTS.md
  researcher gate) and this checkpoint. No code, no plan.md, no data
  downloaded, nothing pushed to GitHub. Verification was: UCI dataset
  page opened (documentation read verbatim), download endpoint
  HEAD-checked, brief secondary checks for CSV counts/alternatives.

## Verified numbers / facts
- **Source**: AI4I 2020 Predictive Maintenance Dataset, UCI ML
  Repository dataset 601, S. Matzka (2020). Page
  https://archive.ics.uci.edu/dataset/601/ai4i+2020+predictive+maintenance+dataset
  DOI 10.24432/C5HS5C, **licence CC BY 4.0** (on UCI page), paper
  Matzka 2020 AI4I conf. pp.69–74, DOI 10.1109/AI4I49448.2020.00023.
- **Download**: https://archive.ics.uci.edu/static/public/601/ai4i+2020+predictive+maintenance+dataset.zip
  — HEAD 2026-12-26 returned **HTTP 200**, no key/account. Zip
  ≈509.9 KB (UCI page), contains `ai4i2020.csv` ≈522 KB (secondary;
  coder confirms bytes + SHA-256). 10,000 rows × 14 columns, no
  missing values. CSV (~522 KB) fits portfolio commit limits
  (<1 MB/file, <5 MB/day) — commit raw CSV with CC BY attribution,
  do not git-ignore `data/`.
- **Synthetic**: UCI states it is a synthetic dataset reflecting real
  predictive-maintenance data because real data are hard to obtain/
  publish. Not real machines. No timestamp/machine ID — contemporaneous
  classification only, not forecasting/RUL/lead time.
- **Columns**: `UDI, Product ID, Type, Air temperature [K], Process
  temperature [K], Rotational speed [rpm], Torque [Nm], Tool wear
  [min], Machine failure, TWF, HDF, PWF, OSF, RNF`. Usable inputs =
  `Type` (L/M/H quality variant) + 5 process variables only.
  `UDI`/`Product ID` and all five mode columns are leakage — excluded
  from features, modes used only for post-hoc per-mode recall.
  (CSV header `UDI` vs UCI feature-table `UID` — noted.)
- **Generating rules (UCI documentation, verbatim-verified)**:
  HDF: process−air temp < 8.6 K AND speed < 1,380 rpm (115).
  PWF: power = torque × speed(rad/s) < 3,500 W or > 9,000 W (95).
  OSF: tool wear × torque > 11,000 (L) / 12,000 (M) / 13,000 (H)
  min·Nm (98) — L lowest, H highest; some secondary sources reverse
  this, UCI wins. TWF: replace-or-fail at random wear 200–240 min,
  outcome random (partly unpredictable). RNF: 0.1% random regardless
  of parameters (unpredictable, error floor). Three modes are exact
  deterministic rules on input features → high ML scores = rule
  recovery; brief mandates a documented-rule baseline, raw-only vs
  engineered-feature comparison, and disclosure wherever scores appear.
- **Prevalence** ≈ 339/10,000 = **3.39%** failures (28.5:1 imbalance;
  never-alert accuracy 96.61% — accuracy banned as headline).
  Mode positives in CSV (secondary-corroborated, coder asserts):
  TWF 46, HDF 115, PWF 95, OSF 98, RNF 19.
- **Documentation-vs-CSV discrepancies** (coder verifies + discloses,
  data not silently repaired): UCI text says TWF 51 fails (of 120
  events, 69 replaced) and RNF "only 5", vs CSV 46 and 19;
  `Machine failure` ≠ exact OR of modes (~9 failures with no mode,
  ~18 RNF-flagged non-failures, modes overlap); `Type` mix reportedly
  ≈ L 6,000/M 2,997/H 1,003 vs documented 50/30/20.
- **Evaluation design** (brief §5): stratified split, inside-fold
  preprocessing only; precision/recall/F1 + TP/FP/FN counts, PR-AUC
  headline (random baseline 0.034), ROC-AUC secondary; alert-budget
  table (precision/recall at top 1/2/5/10% alert rates), threshold
  chosen on validation not test; calibration check before calling
  scores probabilities; class weights/threshold moving preferred over
  SMOTE (inside-fold only if used, test prevalence untouched);
  per-mode recall; priority list labelled demonstration over
  simulated records.
- **Alternatives checked**: NASA C-MAPSS — also simulated, licence
  "not specified" on NASA portal, ~12 MB, RUL task mismatch → rejected.
  UCI SECOM (179, CC BY 4.0, DOI 10.24432/C54305) — real data but
  1,567×591, many missing, 104 fails, no failure modes → fallback only.
  Recommendation: AI4I 2020.

## Known gaps / decisions for planner
- Exact CSV byte size, SHA-256, and all count assertions (339, mode
  counts, Type mix, label-vs-OR mismatch) are coder checks at fetch —
  secondary figures above must not be published unverified.
- Planner freezes: model set (logistic raw/engineered + tree ensemble
  suggested), split ratio/seed or CV scheme, alert-budget grid,
  operating-point cost assumption wording, chart/dashboard layout,
  caveat placement (brief §8).
- Fallback order: retry UCI zip → dataset-page download / `ucimlrepo`
  id=601 → report blocker (SECOM switch needs sign-off, changes story)
  → labelled synthetic last resort only. No Kaggle mirrors.

## Next role's first step
Planner: freeze input/leakage rules, rule baseline, split/metrics/
alert-budget design and caveat placement from `research_brief.md`
into `plan.md` with exact file tree, dashboard layout and success
checklist — do not re-search endpoints or generating rules.
