# Checkpoint — Stage 3 Coder (Day 35)
- Produced: src/{features,model,sql_queries,data_pipeline,make_charts,app}.py, tests/ (6 files), data slim parts + 10 processed CSVs, 5 charts, notebook (18 cells), README/insights/model_card/power_bi/data README, pinned requirements (sklearn 1.9.1/scipy 1.18.1 verified in venv).
- Verified: live fetch anchors asserted (119,390; 44,224; raw sha256 7c2ae42a… matches Day 34); train 78,703 / test 40,687; HGB ROC-AUC 0.846431 PR-AUC 0.805480 Brier 0.154549; LR 0.832232/0.795701/0.156255; baseline PR 0.386979 Brier 0.237857; booking-time HGB 0.792558; black/ruff/mypy clean after autofix.
- Defects found+fixed in-stage: duplicate audit counted booking_id (now 35,129 in slim); lead-time chart bands alphabetical (now ordered); data_source fallback_route restored to live after offline rebuild.
- Gaps: screenshot + pytest/coverage + notebook execution are tester gates. Next: tester independently re-verifies.
