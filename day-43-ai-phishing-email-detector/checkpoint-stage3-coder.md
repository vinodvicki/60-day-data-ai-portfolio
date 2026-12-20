# Checkpoint — Stage 3 Coder (Day 43, 2026-12-20)

## What was produced
Plan §5 tree: src/{features,model,data_pipeline,make_charts,app}.py,
tests (29 tests), data extracts + 13 processed CSVs, 5 charts,
notebook (10 cells, 0 errors), README/insights/data README/methods,
dashboard screenshot. Venv pinned Day 42 verbatim (playwright added
locally only for screenshot capture, not in requirements).

## Verified numbers
- Fetched live once: Nazario 419+403 parsed → 718 phishing kept;
  easy_ham 2,500→2,464, hard_ham 250→240 (2,704 legitimate);
  spam 500→470 transfer. Total modelled 3,422; split 2,052/685/685,
  2,947 groups, zero group overlap.
- Winner tfidf_logreg (validation PR-AUC 0.9896 vs engineered 0.9878).
  Threshold 0.470064 (validation FPR 0.92%). Test: TP141 FP6 TN535
  FN3, precision 0.959184, recall 0.979167, FPR 0.011091,
  PR-AUC 0.997672, ROC-AUC 0.999371, Brier 0.020838, ECE 0.100213.
- Hard-ham FPR 10.42% (5/48) vs easy 0.20% (1/493); spam transfer
  25.53% flagged; temporal PR-AUC 0.992832.
- Gates: black/ruff/mypy clean (13 files); pytest 29 passed,
  coverage 78.65%; notebook 0 errors; smoke port 8506 HTTP 200 +
  health ok, screenshot 188,086 B, port freed. Committed data
  ~3.9 MB, largest extract 900,237 B (<1 MB).

## Defects found and fixed during build
1. Corpus-identity tokens (mailbox owner/corpus hostnames) ranked as
   top coefficients → scrubbed in redact() + regression test.
   Replacement-token variant also leaked → tokens removed outright.
2. Tarball `cmds` files parsed as mail → excluded.
3. Ham extract 2.4 MB → split into 3 parts <1 MB each.
4. Blank Plotly gauge in screenshot → replaced with progress bar
   (tester to recapture).

## Next role's first step
Tester: independent gates, hand-validate one metric from committed
predictions, recapture screenshot, inspect all 5 charts.
