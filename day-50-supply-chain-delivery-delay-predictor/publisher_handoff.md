# Publisher handoff — Day 50 (2026-12-27, STAGING ONLY)

Repo `vinodvicki/60-day-data-ai-portfolio`, branch `main`. NOT pushed
by Stage 6; parent uploads via browser route, one commit per numbered
group in order, binaries first, repo-relative paths preserved. Staged
at `~/workspace/day-50-push/` (13 group dirs + `PUSH_PLAN.md`,
`browser-upload-list.txt`, `push-state.json`, `manifest.json`,
root-new README+CHANGELOG copies, `upload/` copies); staging dir
itself is NOT uploaded. Groups 03–04 replace existing root files;
all others new. Expected live head (parent-verified Day 49 final):
`d431302881dcb22f5e9d69c60ce5c1cd3d3ec553`. Parent must re-confirm
live head and diff root README/CHANGELOG vs live before uploading,
then verify the live Day 50 page renders + CI. Do not claim live
until verified. **Total: 13 groups, 59 files (57 day files + root
README + CHANGELOG)**; exact bytes in `PUSH_PLAN.md`/`manifest.json`.
Every file <1 MB (largest: `screenshots/dashboard.png`, 251,789 B;
raw gzip 303,166 B). Dotfiles `.gitignore` +
`.pre-commit-config.yaml` are in group 08 — include them.

## Frozen-tree check (PASS)

All README/doc-referenced paths exist on disk (script-checked, 0
missing): screenshot, 5 charts, raw gzip, processed CSVs, docs,
insights, LICENSE, src files, requirements. No `.venv/`, caches,
`.coverage`, `__pycache__` in upload set; `.gitignore` does not
exclude `data/`; both `requirements.txt` copies identical, 12 deps
pinned `==`; committed `data/` <5 MB, largest data file 303,166 B.

## Gates

- Orchestrator `--day 50 validate`: **11/11** (28 passed inside).
- pytest 28 passed, coverage **86.87%** single figure (day README,
  methods, test_report, checkpoints, root README, CHANGELOG agree);
  black/ruff/mypy clean (15 files); notebook 11 cells 0 errors;
  offline rebuild byte-identical under PYTHONHASHSEED=12345 (14
  processed + provenance + raw gzip); Streamlit smoke port 8505,
  HTTP 200 `/` + `/_stcore/health`, screenshot 251,789 B
  (1400×2200) inspected, server killed, port verified free;
  hand-validated precision@10% 59/79 = 0.746835, precision@5%
  30/39 = 0.769231, test PR-AUC 0.563811 recomputed exact,
  prevalence 1,105/3,942 = 0.280315, confusion sums to 789.
- Leakage guard test passes: no `*_e`/`*_legid`/`*_place`/`nr` in
  either feature matrix.

## Final numbers

Cargo 2000 (UCI 382, Metzger 2015, CC BY 4.0, real anonymised
airfreight, downloaded 2026-12-27; DataCo CC BY 4.0 rejected on
403 access gate, Olist/LaDe on NC licences). 3,942 shipments,
late 1,105 (28.03%), median late overrun 2,766 min. Hops rule
PR-AUC 0.276 < prevalence 0.280. Primary random forest
(CV-selected, CV PR-AUC 0.585) test PR-AUC 0.564 [0.506, 0.628],
ROC-AUC 0.727, Brier 0.1685 (Platt 0.1684); threshold 0.210
(validation, 5:1 cost assumption) TP 166 FP 262 FN 55 TN 306,
precision 0.388, recall 0.751; precision@10% 0.747, @5% 0.769;
shortest-planned quartile late 41.4% vs longest 22.8%; DLV planned
share top feature. Caveats: one forwarder, five months,
airfreight only, anonymised; "late" = route-map overrun, not
customer lateness; no timestamps/drift check; masked place IDs
excluded; cost ratio assumed; mitigation ideas are hypotheses;
priority list is a demonstration artefact; not production.
