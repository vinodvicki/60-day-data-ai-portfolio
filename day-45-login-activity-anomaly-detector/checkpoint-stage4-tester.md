# Checkpoint — Stage 4 Tester (Day 45, 2026-12-22)

## What was produced
- `test_report.md`: PASS/FAIL per gate, hand validation, defects
  D1–D3. No code/README/data edited by the tester.
- `screenshots/dashboard.png`: real Streamlit capture, 355,935 B,
  1400×2400, inspected (synthetic banner + headline metrics
  legible). Stage only, no push.

## Verified numbers
- pytest **33 passed**, coverage **77.03%** (exact, single final
  figure); black clean (14 files); mypy clean (14 files);
  notebook 19 cells, 0 errors (temp-copy execute); offline rebuild
  under `PYTHONHASHSEED=12345` byte-identical across all 32
  `data/` files; smoke port 8503 HTTP 200 `/` + `ok`/200
  `/_stcore/health`, screenshot above, server killed, port free;
  orchestrator validate **11/11**.
- Headline numbers confirmed verbatim: 84,605 events, scored
  prevalence 2.416%, test 17,099/374; val PR-AUC HistGB 0.962342,
  logistic 0.822837, IF 0.673976, rules 0.271700; threshold
  0.040582 (val-B FPR 81/8,137); test TP349 FP174 TN16551 FN25,
  precision 0.667304, recall 0.933155, FPR 0.010404, PR-AUC
  0.944028, ROC 0.996989, Brier 0.003634, ECE 0.001092, 305.87
  alerts/10k; T1 90/90 T2 69/69 T3 61/84 T4 61/61 T5 68/70,
  episodes 208/231; S1 491/507, S2 0.626/0.858, S3 0.707/0.921.
- Hand validation from `test_predictions.csv.gz`: confusion exact;
  precision 349/523, recall 349/374, FPR 174/16,725 exact;
  PR-AUC/ROC/Brier within 5×10⁻⁷ of CSV (6-dp rounding).
- Data: max file 657,836 B, `data/` 2,638,640 B, `.gitignore` has
  no `data/` pattern; 85,112 raw+S1 IPs all TEST-NET, none
  `.0`/`.255`; all 5 charts inspected legible; README references
  all exist.

## Known gaps / defects for optimizer
- **D1 blocking:** ruff FAIL — F841 unused `row`,
  `tests/test_pipeline.py:112` (`ruff check src tests` exit 1;
  coder "ruff clean" claim does not reproduce). Fix + re-run ruff
  before release; keep coverage at the single 77.03%.
- D2 disclosure: logistic val PR-AUC 0.822837 is on calibrated
  (logit-clipped) scores vs raw grid 0.824251; winner/threshold
  unaffected — disclose or align, never silently renumber.
- D3 polish: embed `screenshots/dashboard.png` in README; chart 03
  2.0%/1.0% labels cramped; no screenshot-size smoke assertion.

## Next role's first step
Optimizer: fix D1, verify ruff clean, embed screenshot, resolve
D2 wording, confirm single-figure discipline; then publisher
staging with frozen-tree check on the screenshot.
