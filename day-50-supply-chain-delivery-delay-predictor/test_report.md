# Test report — Day 50 (Stage 4: Tester, 2026-12-27)

Independent re-run in the coder's `.venv` (Python 3.12.3) from inside
the day folder; nothing installed by the tester. One defect was found
and fixed during the coder stage (bootstrap CI upper bound
1.0000000002 > 1; clipped in `src/metrics.py`, regression covered by
`test_bootstrap_ci_deterministic_and_ordered`). No further defects
requiring send-back.

## Gates

| Gate | Result |
|---|---|
| `py_compile src/*.py tests/*.py` | PASS |
| black `--check` + ruff (15 files) | PASS |
| `mypy src tests` (inside day folder) | PASS — no issues, 15 files |
| `pytest --cov=src --cov-fail-under=70` | **PASS — 28 passed, coverage 86.87%** (`app.py` 21.74%, smoke-gated; features/model 100%) |
| Leakage guard | PASS — no `*_e`/`*_legid`/`*_place`/`nr` in raw or engineered matrix |
| Offline rebuild | PASS — SHA-256 of all 14 processed CSVs + `data_source.json` + raw gzip identical before/after `--offline` under `PYTHONHASHSEED=12345`; provenance untouched |
| Notebook | PASS — 11 cells executed, 0 error cells |
| Streamlit smoke | PASS — fresh port 8505 (free before): HTTP 200 `/`, HTTP 200 `ok` `/_stcore/health`, log clean; real screenshot `screenshots/dashboard.png` 251,789 B, 1400×2200, visually checked (KPIs 3,942 / 28.0% / PR-AUC 0.564 / precision@10% 0.75, caveat banner, charts render); server killed, port 8505 verified free |
| Charts | PASS — 5 PNGs legible, to scale; 3-hop tiny-n cells labelled with counts |
| Data sizes | PASS — largest data file raw gzip <1 MB; `data/` total <5 MB; `.gitignore` does not exclude `data/` |

## Hand validation (from committed CSVs)

- Precision@10%: top 79 test scores contain 59 late → 59/79 =
  0.746835, matches `alert_budget.csv`. Precision@5% 30/39 = 0.769231.
- Test PR-AUC recomputed from `test_predictions.csv`: 0.563811 vs
  `model_metrics.csv` 0.563811.
- Prevalence 1,105/3,942 = 0.280315; threshold confusion
  TP 166 + FP 262 + FN 55 + TN 306 = 789, precision 166/428 =
  0.387850, recall 166/221 = 0.751131 — all exact.
- Raw gzip decompresses to 1,145,229 B, SHA-256
  da40666b…984, matching `data_source.json`.

## Notes

384 sklearn imputer warnings in synthetic-frame tests (all-NaN
segment-3 columns in the fixture) — test-fixture artefact, not
present on real data. Coverage 86.87% is the single figure used in
README, methods doc, checkpoints, root README and CHANGELOG.
