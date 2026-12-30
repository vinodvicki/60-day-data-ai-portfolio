# Checkpoint — Stage 5 Optimizer (Day 53, 2026-12-30)

Fix clear gaps only; no staging/push/browser, no day-log edit.
Root pre-check confirmed before editing: local root README had
Day 52 ✅ Done (2026-12-29) and `| 53–60 | … | Planned |`.

## Changes made, file by file

- `src/make_charts.py` — fixed the tester's two minor label
  overlaps, label placement only, no data/number change:
  chart 02 prevalence-baseline text now sits on a white bbox so it
  is readable over the HGB (cal.) bar; chart 03 bin-n labels are
  staggered for the crowded bottom-left (n = 422/499/520) and
  right-edge (n = 34/69/75) clusters, axes extended slightly
  (x −0.02–1.02, y −0.03–1.09) so labels are not clipped.
- `outputs/charts/02_model_comparison_pr_auc.png` regenerated
  (70,921 B, was 70,996 B) and
  `outputs/charts/03_calibration_curve.png` regenerated
  (132,139 B, was 132,251 B), by calling only those two chart
  functions. Both visually inspected: values unchanged
  (0.157/0.158, 0.598/0.693, 0.756/0.788 ×2, 0.945/0.971 ×2;
  calibration bin-n all readable and separated). md5 check:
  charts 01/04/05 and all 16 processed CSVs byte-identical to
  before; only 02/03 changed.
- `README.md` (day) — added the missing tests/coverage line
  (Day 52 style): "Tests: 30 passed, coverage 83.95% of `src/`
  (Streamlit `app.py` is exercised by the smoke test/screenshot,
  not pytest — expected)."
- Root `README.md` — Day 53 table row added in Day 52 row format
  (dataset/DOI/licence, telecom-not-e-commerce deviation with
  reason, 3,150/495, grouped holdout test 633/100, headline
  PR-AUC 0.971431 vs prevalence 0.157978 and vs rule 0.692733
  with CI, ROC-AUC/Brier/ECE, alert top-10%, ablation verdict,
  too-good-0.971 caveat, pytest 30/30, coverage 83.95%,
  sector Telecom, ✅ Done (2026-12-30)); planned row is now
  54–60. Day 53 headline-findings paragraph added after Day 52's,
  before "Roadmap phases", with exact numbers and caveats
  (too-good 0.971 as file property, not production/uplift/causal,
  Iranian telecom vintage/population, Online Retail deviation,
  empty retention segment, cost assumption labelled).
- Root `CHANGELOG.md` — new `## 2026-12-30 — Day 53: Customer
  Churn Prediction` entry at the top of the dated entries
  (above Day 52), Day 52 structure: source/hashes/raw size,
  deviation rationale, protocol/locked hyperparameters, headline
  metrics + CIs, ablations/importance/segments/waterfall,
  tests/coverage, caveats.
- No other files changed. In particular `test_report.md` and
  checkpoint-stage3/4 were NOT rewritten (historical record).

## Number verification

Every published number in day `README.md`,
`outputs/insights_summary.md`, `docs/methods_and_caveats.md` and
`data/README.md` checked against the committed CSVs
(model_metrics, bootstrap_ci, alert_budget_metrics,
ablation_metrics, threshold_metrics, cost_sensitivity,
retention_segments, segment_churn_rates, permutation_importance,
logistic_coefficients, calibration_bins, validation_tuning,
split_summary, data_quality, feature_summary): all match,
including model table, bootstrap CIs, alert budgets, ablations,
segment rates, importance order/values, central cost cell
(113 alerts, TP 97, EV 2,750) and waterfall 241/624/0/923/1,362.
No concrete numeric gap found besides the missing
tests/coverage line in the day README (added above).

## Coverage figure — read this

Tester/coder figure was 83.85% (910 stmts, 147 miss). The chart
label fix added 6 covered statements to `src/make_charts.py`
(916 stmts, still 147 miss), so the true single figure is now
**83.95%**. Day README, root README (table + headline paragraph)
and root CHANGELOG all publish 83.95% with pytest 30/30.
`test_report.md` / checkpoint-stage3 / checkpoint-stage4 still
say 83.85% — that was correct at their stage and was left as the
historical record; the delta is explained here, not hidden.

## Gates re-run after changes (inside day folder, .venv)

- `black --check src tests` — exit 0, 15 files unchanged.
- `ruff check src tests` — exit 0, all checks passed.
- `python -m mypy src tests` — exit 0, no issues in 15 files.
- `pytest --cov=src --cov-fail-under=30 -q` — exit 0,
  **30 passed in 157.36 s, coverage 83.95%** (app.py 32.31%).
- Streamlit re-smoke because charts changed: fresh port **8504**
  (free before), HTTP 200 on `/` (7,863 B) and HTTP 200 on
  `/_stcore/health` (body `ok`), clean log, server killed,
  **port 8504 verified free**, no streamlit process left.
- Screenshot NOT retaken: `src/app.py` did not change and the
  screenshot is of the app, not the charts. Verified present:
  `screenshots/dashboard.png` **110,152 B, 1400×1600 PNG**
  (tester capture, port 8503).

## Gaps for publisher

- Plan §8 item 20 remainder: UCI licence live re-check on the
  live record (publisher scope; not done here — no browser).
- Plan §8 item 21: frozen-tree check + staged-files md5 check
  immediately before push. Note charts 02/03 are new bytes
  (sizes above); screenshot is the 110,152 B tester capture.
- Coverage: publish **83.95%** (current tree), not the 83.85% in
  test_report/checkpoints (pre-chart-fix historical figure).
- Dependabot: verify day-53 `requirements.txt` is glob-covered
  (plan §7) if the config enumerates days explicitly.
- Keep prominent in any publish summary: telecom deviation from
  the Online Retail suggestion, empty retention segment 3
  (n = 0, blank rates), and the too-good-headline caveat
  (0.971 = file property, not production/uplift/causal).
