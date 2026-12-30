# Day 53 — Test report (Stage 4: Tester, 2026-12-30)

Verify only: no code/docs edited, nothing installed/provisioned
(coder's existing `.venv`, Python 3.12.3), no staging/push/browser.
All commands run inside the day folder unless stated. The only file
overwritten besides this report and the Stage 4 checkpoint is
`screenshots/dashboard.png`, replaced with my own real smoke capture.

## Verdict

**PASS.** No blocking or correctness defect found. Every coder claim
reproduced exactly. Two minor chart-label overlaps (non-blocking,
below). Plan §8 items 20–21 (root README/CHANGELOG, publisher
frozen-tree/staging) are optimizer/publisher scope and still pending,
not coder defects.

## Gates (exit codes, exact)

- `.venv/bin/python -m py_compile src/*.py tests/*.py` — OK (exit 0).
- `.venv/bin/black --check src tests` — exit 0, 15 files unchanged.
- `.venv/bin/ruff check src tests` — exit 0, all checks passed.
- `.venv/bin/python -m mypy src tests` (inside day folder) — exit 0,
  "Success: no issues found in 15 source files" (~3.0 s wall).
- `.venv/bin/python -m pytest --cov=src --cov-fail-under=30 -q` —
  exit 0, **30 passed in 166.57 s** (wall 171.3 s).
  **Coverage (one figure): 83.85%** (910 stmts, 147 miss; app.py
  32.31%, exercised by the smoke gate below, not pytest — expected).
  Matches the coder claim exactly; no discrepancy.
- Orchestrator validate (portfolio root,
  `python3 agents/orchestrator.py --day 53 validate`) — exit 0,
  **11/11 checks passed** (its internal pytest re-run: 30 passed in
  111.56 s).

## Offline reproducibility

md5 of all 16 processed CSVs recorded, then
`PYTHONHASHSEED=12345 .venv/bin/python src/data_pipeline.py --offline`
(exit 0, 105.0 s wall): **all 16 files byte-identical** (`md5sum -c`
16/16 OK) under a different hash seed; `data/data_source.json` md5
also unchanged (`94b28502029cb40920038b9175bea26d`). No drift left —
re-checked 16/16 OK after all later steps. This workspace is not a
git checkout (`git status` fatal: not a git repository), so the md5
before/after comparison is the drift check. Pipeline (105.0 s) +
pytest wall (171.3 s) = 276 s ≈ 4.6 min, inside the <8 min budget.
No `*_version`/runtime/timestamp strings in any processed CSV;
`argpartition` appears only in a docstring saying it is never used.

## Hand validation (plan §7, independent — no `src/` imports)

From `data/processed/scored_test_customers.csv` only, rows in
`rank_headline` order (ranks contiguous 1–633, scores monotone
non-increasing by rank, 633 unique `row_index`):

- N = 633, positives P = 100, prevalence 100/633 = 0.157978.
- Average precision: sum of precision-at-rank over the 100 positive
  ranks = 97.1430814171; AP = 97.1430814171 / 100 = 0.9714308142 →
  **0.971431**, matching `model_metrics.csv` test
  `hgb_calibrated` pr_auc exactly (6 dp).
- Precision@10%: k = ceil(0.10 × 633) = 64, TP in top 64 = 63 →
  63/64 = **0.984375**, recall 63/100 = 0.630000, lift 6.231094 —
  matching `alert_budget_metrics.csv` exactly. (Also checked:
  top 5% k = 32, TP 32, precision 1.000000; top 20% k = 127, TP 98,
  precision 0.771654, recall 0.980000.)
- Threshold 0.25 from the same file: 113 alerts, TP 97, FP 16,
  precision 0.858407, recall 0.970000 — matches
  `threshold_metrics.csv` and the README.

## Leakage audit (headline 0.971 investigated, not assumed)

The headline test PR-AUC 0.971431 is very high, so the code paths
were read end to end (`src/features.py`, `src/model.py`,
`src/data_pipeline.py`). **No leakage path found:**

- Primary features are exactly the 11 locked columns
  (`features.py` PRIMARY_FEATURES); `age` dropped (deterministic
  recode of `age_group`, mapping asserted and independently verified
  on all 3,150 raw rows); `customer_value` excluded from primary and
  present only in the two labelled ablation variants;
  `assert_no_denied_features` runs for every variant in the pipeline.
  Deny-list also covers `churn`, `row_index`, and the absent
  ID/reason/save-offer fields. No target encoding anywhere; transforms
  are per-row (binary recodes, log1p) with no fitted statistics.
- Split: `StratifiedGroupKFold(5, shuffle=True, random_state=42)` on
  the 12-column duplicate-group key, fold 0 = test (633/100), train
  2,517/395. Independently recomputed from the raw CSV + scored-test
  `row_index` set: **0 group keys overlap train/test**; duplicates
  314 rows beyond first / 162 groups / 14 conflicting under both the
  12- and 13-column definitions; scored-test churn/complains/status/
  tariff/customer_value match the raw rows with 0 mismatches.
- Tuning: all 12 configs scored on train OOF only
  (`validation_tuning.csv`); selection by OOF PR-AUC, headline rule
  gap 0.188763 ≥ 0.005 → HGB. Test rows are touched only after
  locking, for the refit-on-full-train evaluation; no test input to
  tuning, thresholds (pre-registered 0.25/0.50), importance, or
  ablations (all OOF-in-train).
- Scaler: `StandardScaler` fitted inside `fit_model` on the training
  fold rows only (logistic only; HGB unscaled), applied to validation/
  test. Rule tier rates fitted on training folds only. Platt
  parameters fitted on train OOF predictions only
  (`platt_fit(y_train, oof)`), then applied to test; calibration is
  monotone, so it cannot inflate PR-AUC (calibrated = uncalibrated
  0.971431 in the CSV, as expected).
- HGB `early_stopping=False`, fixed `max_iter=200`, seed 42; no
  SMOTE/class_weight; stable ranking (score desc, `row_index` asc).

Honest read: the separability is a property of this file's
aggregates, as the README states. Usage differs starkly by class
(independently checked: median Seconds of Use 3,530 non-churn vs
1,182 churn; Frequency of use 63 vs 25; 81 of 154 zero-seconds
customers churned), the grouped usage block alone drops OOF PR-AUC
by 0.513865 when permuted, and performance survives removing
`status` (HGB OOF 0.945180 → 0.930363, Δ −0.014817) and barely moves
adding `customer_value` (+0.002382) — so it is not Status/Customer-
Value leakage. The residual, unauditable risk is the one already
disclosed prominently: feature timing inside months 1–9 cannot be
verified from a file with no timestamps; that rests on UCI's
documented design. Nothing in the code manufactures the score.

## Verified numbers (README spot-check vs committed CSVs)

All match: model table (dummy/rule/logistic-cal/HGB-cal OOF + test
PR-AUC, ROC-AUC, Brier, ECE); bootstrap CIs (+0.813453
[0.784229, 0.843089] vs dummy; +0.278698 vs rule; +0.183797 vs
logistic; Brier −0.001146 [−0.003449, 0.000925]); alert budgets
above; ablations (without Status HGB −0.014817 / logistic −0.003509;
with Customer Value HGB +0.002382 / logistic −0.001651); segment
rates (complains 241/200 = 82.99%, non-active 782/370 = 47.31%,
contractual 245/6 = 2.45% small-cell flagged, charge 0 1,768/421 =
23.81%); permutation importance order/values; cost central cell
(10, 20%, 200 → p* = 0.25; test 113 alerts, TP 97, EV 2,750
illustrative units; rule at threshold 0.25 needs 183 alerts for
TP 90); retention waterfall 241 + 624 + 0 + 923 + 1,362 = 3,150
(empty non-active-contractual segment recorded blank, not 0%).
Raw CSV: 131,728 B, SHA-256
`90d5fb6bd1630cd4de4b4d28fcf8b4cb92a8f6ab7484605b0799d47386f7dbe1`
(matches plan §2.1); 3,150 rows, 14 cols, double-space headers as
specified, 0 missing cells, 495 positives (15.71%). Exactly 16
processed CSVs and 5 charts; `requirements.txt` and
`src/requirements.txt` identical pinned files. `data/` total
207,496 B, largest file 131,728 B — every file <1 MB, total <5 MB.
`.gitignore` does not exclude `data/` or the raw CSV; it excludes
`data/raw/*.zip` and `data/raw/*_synthetic.json`; no zip on disk.

## Notebook and charts

- `notebooks/analysis.ipynb`: 14 cells (10 code, execution counts
  1–10), **0 error outputs**.
- All 5 charts viewed at full size: legible, bars from zero, values
  match their source CSVs, caveat subtitles present (01 descriptive/
  not causal + contractual n=245; 02 grouped holdout/test once +
  prevalence baseline; 03 Platt on train OOF; 04 alert-budget
  framing; 05 predictive/not causal, usage block highlighted).
  Minor non-blocking label overlaps: chart 02 "prevalence baseline
  0.157" text sits over the HGB (cal.) bar; chart 03 bin-n labels
  overlap at the bottom-left cluster and at the right edge (69/75).
  Values remain readable; optimizer may nudge, not a correctness
  defect.

## Mandatory Streamlit smoke

Fresh port **8503** (checked free beforehand; never 8501, coder's
8502 not reused): `.venv/bin/streamlit run src/app.py --server.port
8503 --server.headless true`. HTTP **200** on `/` (7,863 B) and HTTP
**200** on `/_stcore/health` (body `ok`); server log clean (startup
lines only, no errors/tracebacks). Real full-page screenshot via
Playwright (cached chromium headless shell, viewport 1400×1600)
saved over `screenshots/dashboard.png`: **110,152 B, 1400×1600 PNG**
(replaces coder's 144,864 B capture). Visually verified: title,
months 1–9/month-12 + UCI 563/DOI/CC BY 4.0 + telecom-not-e-commerce
header, KPIs 3,150 / 15.71% / 633/100 / headline PR-AUC 0.971 / 113
of 633 alerts, 5 tabs, bounded logistic scorer at median defaults
(complains 0, pay-as-you-go, active, age group 3, charge 0,
subscription 35) scoring 4.6% with on-tab disclaimer and no-alert
message — no error rendering. Server killed (wrapper PID 12331 and
child 12333); **port 8503 verified free** (no listener, curl fails
with exit 7, no streamlit process).

## Plan §8 checklist (21 items)

1. Roadmap deviation recorded, no e-commerce transfer claim — PASS
2. Zip/CSV SHA-256, raw committed byte-identical, sizes — PASS
   (raw hash/size re-verified; zip absent + gitignored)
3. Schema asserted (3,150/14/0 missing/no ID/495/Age mapping) — PASS
4. Deny-list honoured + tested; primary = 11 locked features — PASS
5. Duplicates disclosed, never deduped, grouped disjointness — PASS
6. Locked grouped split, exact test 633/100/15.80%, OOF-only
   tuning/calibration/threshold/importance/ablations, test once — PASS
7. Baselines first, 12 configs recorded, headline rule applied — PASS
8. PR-AUC + baseline, ROC-AUC, Brier, bins/ECE, thresholds 0.25/0.50,
   budgets 5/10/20% OOF + test — PASS
9. Platt on train OOF only; calibrated headline, uncalibrated beside — PASS
10. Ablations A–D × both families OOF; permutation importance +
    coefficients; never causal — PASS
11. Cost grid 18 cells, central p* = 0.25, assumption labels, no
    uplift/"save X" claim — PASS
12. Retention waterfall 5 segments summing to 3,150 with
    action/owner/experiment (segment 3 empty, blank rates) — PASS
13. Segment rates with n/positives/small-cell flags; honest nulls;
    accuracy only as dummy footnote — PASS
14. Exactly 16 CSVs + 5 charts, legible, caveat subtitles; notebook
    14 cells, 0 errors — PASS
15. Determinism seed 42, stable sorts, no argpartition, offline
    byte-identical, no version/runtime/timestamp rows — PASS
16. black/ruff/mypy clean; pytest pass, coverage 83.85% (≥30);
    pipeline + pytest ≈4.6 min <8 min — PASS
17. Streamlit smoke 8503, HTTP 200 + health, real screenshot, killed,
    port free; scorer bounded + disclaimer — PASS
18. Hand-validated PR-AUC 0.971431 + precision@10% 0.984375 exact;
    orchestrator 11/11; .gitignore/data-size rules — PASS
19. Caveats prominent; attribution Iranian Churn (2020), DOI
    10.24432/C5JW3Z, CC BY 4.0; numbers verified vs CSVs — PASS
20. Root README row/findings + CHANGELOG; UCI licence live re-check —
    PENDING (optimizer/publisher scope)
21. Frozen-tree check; staged files md5-identical — PENDING
    (publisher scope)

## Defects / notes for optimizer

1. No correctness defects. Coverage is **83.85%** (single figure,
   matches coder; publish this).
2. Minor chart label overlaps (02 prevalence label over bar; 03
   bin-n clusters) — optional nudge; if charts are regenerated,
   re-verify values against CSVs.
3. Screenshot is now the tester capture: 110,152 B, 1400×1600,
   port 8503. Verify this exact file exists at handoff.
4. Empty retention segment 3 (n = 0) and the too-good-headline
   caveat are correctly documented — keep both prominent in root
   README/CHANGELOG wording.
