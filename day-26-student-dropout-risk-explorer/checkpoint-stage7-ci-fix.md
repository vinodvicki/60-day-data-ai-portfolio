# Checkpoint — Stage 7 CI fix (Day 26 Student Dropout Risk Explorer)

**Stage:** CI-fix coordinator — DIAGNOSIS + FIX COMPLETE, 2026-12-03.
**No GitHub write was attempted in this run** (staging only, per the
task; the parent uploads the fix via the browser, which raises no
approval cards). Day 26 itself is fully pushed (head
`f7fe5662f0f99e578d576615bc1a7c7edf7e7476`, 14 browser commits, all
54 day files + root README/CHANGELOG verified live, zero approval
cards). Only CI on the head commit failed.

## The CI failure

- CI run finished Dec 3 2026 08:01 PST, 1m 40s, workflow "CI", job
  "changed-days". Everything passed except the step "Lint, type-check,
  test and validate each changed day" (exit 1).
- pytest: 1 failed, 50 passed in 15.61s. Failing test:
  `tests/test_pipeline.py::test_offline_rebuild_is_byte_identical`
  — rebuilding from the committed raw did not reproduce
  `at_risk.csv` byte-identically: rebuilt md5 `b96870896974…1c5f5c1d7407b`
  vs committed `63550b445bc8…425120eb1c47e`. All other processed files
  matched (students.csv, summaries.csv, inference.csv,
  classifier_metrics.csv, fairness.csv, risk_bands.csv,
  students.sqlite). ruff/black passed, mypy passed ("no issues found
  in 16 source files"), coverage 80.27% (threshold 30). Only
  non-failing annotation: Node.js 20 deprecation warning.

## Diagnosis (with evidence)

Root cause: the test compared model probabilities byte-exactly, and
`at_risk.csv` is poised on rounding boundaries.

1. Local rebuild IS deterministic on this machine: the parent ran the
   offline pipeline 4× with identical md5 `63550b44…`; I re-ran it
   under `OPENBLAS_NUM_THREADS`/`OMP_NUM_THREADS` 1/2/4/8 and under
   forced `OPENBLAS_CORETYPE` NEHALEM/SANDYBRIDGE/HASWELL/SKYLAKEX/ZEN
   — all md5 `63550b44…`. The pipeline is not flaky locally.
2. `at_risk.csv` is the ONLY processed file carrying individual model
   probabilities (`predicted_probability`, logistic-regression
   `predict_proba` rounded to 6 decimals by `np.round`). Every other
   processed file holds raw-derived values or metrics rounded at write
   time (`float_format="%.6f"`), and metric aggregates wash out
   last-bit differences. That is why only this file flaked — the same
   pattern as the Day 9 flake (forecast CSVs differing by tiny rounding
   amounts), whose log already suggested tolerance-based comparison.
3. Quantified fragility (recomputed from the committed files): one
   flagged probability, 0.750687499557, sits 4.4e-10 from a 6-decimal
   rounding boundary; 19 values sit within 1e-8, 239 within 1e-7. A
   last-bit (~1e-9) solver difference flips at least one published
   digit. The closest unrounded probability to the 0.50 band boundary
   is 0.50035 (distance 3.5e-4), so no band flip is possible from a
   last-bit difference — row count and band counts are safe.
4. The row order is also fragile: only 4 tied probability pairs
   (max tie group 2, 8 rows in tied groups), and sorting the same
   frame with `kind="quicksort"` vs `"mergesort"`/`"stable"` gives
   different row orders (md5 `999d59c7…` vs `b7636a8a…`). Byte identity
   therefore depends on the sort's tie handling too. Plausible source
   of the last-bit difference on the CI runner: scipy-openblas
   `DYNAMIC_ARCH` kernel dispatch differs per CPU (local CPU is AMD
   EPYC 9D25; GitHub runners are different Azure hardware), with the
   same pinned wheels (numpy 2.5.5, scipy 1.18.1, scikit-learn 1.9.1)
   and same Python 3.12 major. Not reproduced locally — the CPU cannot
   be changed here — but the boundary-proximity numbers make a flip
   essentially certain given any last-bit difference.
5. Simulation: flipping the boundary-poised 0.750687 value by one
   quantum (→ 0.750688) changes the file md5 to `d966e7f6…` — the old
   byte-exact test would fail on exactly this, while the new
   comparison passes (see regression tests).

## Fix (tests + docs only — `src/` UNCHANGED)

- `tests/test_pipeline.py`: new helper `_assert_at_risk_equal`
  compares `at_risk.csv` up to float tolerance — non-float columns
  (band, factors, age band, gender, scholarship, debtor, tuition,
  sem1_approved, dropout) compared exactly as a row multiset grouped
  by those columns; probabilities within each group within one
  published rounding quantum (1e-6), checked in integer micro-units
  (`round(prob * 1e6)`, diff ≤ 1) because two 6-decimal strings one
  quantum apart can differ by slightly MORE than 1e-6 as float64s
  (0.999796 − 0.999795 == 1.0000000000287557e-06 — this exact trap
  made the first version of the fix fail its own regression test,
  caught by running the gates, fixed to micro-units); `sem2_grade`
  compared exactly (raw-derived, any real change ≥ 0.0013). The
  rebuild test is renamed `test_offline_rebuild_is_identical` and
  stays byte-exact for the other 7 files. Two regression tests:
  `test_at_risk_comparison_tolerates_last_decimal_flip` (one
  probability +1e-6 and fully shuffled row order still passes) and
  `test_at_risk_comparison_rejects_genuine_change` (probability
  +0.01, changed band, changed factor, dropped row — each raises
  `AssertionError`). Limitation, stated honestly: within a group of
  rows sharing all non-float columns, the check verifies the
  probability and grade multisets, not the prob↔grade pairing; a
  cross-group swap is caught, a within-group pairing swap is not —
  no realistic failure mode (wrong model, wrong data, wrong band,
  dropped row) escapes it.
- `README.md` (day): pytest count 51 → 53, plus a one-paragraph
  note on the tolerance-based rebuild check.
- `test_report.md`: pytest count 51 → 53, pipeline row now states
  the tolerance-based `at_risk.csv` check, Plan §8 line updated,
  and a "CI fix — 2026-12-03" section appended.
- Root `README.md` (Day 26 paragraph only): "Tests 51/51 pass" →
  "Tests 53/53 pass". Root `CHANGELOG.md` (Day 26 entry only):
  "pytest 51/51" → "pytest 53/53" + one clause noting the
  tolerance-based rebuild check. Day 25's "51/51" lines (which
  coincidentally share the count) are untouched — verified by diff.
- Historical stage records (`coder_handoff.md`,
  `optimizer_handoff.md`, `publisher_handoff.md`, checkpoints 1–6)
  keep their original "51" figures: they record what was true at
  that stage, not published claims.
- `src/` unchanged, so the published coverage figure stays 80.27%
  and every README/CHANGELOG/commit-message claim about the model
  numbers stays valid. No processed file changed: `at_risk.csv` on
  disk is still md5 `63550b44…` after all gate runs, and
  `data_source.json` still says source live, synthetic false.
- The Day 25 coverage mismatch (81.02% vs 81.11%) is NOT bundled
  in — it stays open for a publisher-side decision, per the task.

## Gate results (all re-run after the fix, from inside the day folder)

- `black --check src tests`: PASS — 16 files unchanged.
- `ruff check src tests`: PASS — all checks passed.
- `mypy src tests`: PASS — no issues found in 16 source files.
- `pytest tests/ -q --cov=src --cov-report=term-missing
  --cov-fail-under=30`: **53 passed** in 32.87s, coverage **80.27%**
  (TOTAL 750/148, unchanged from the pushed figure).
- `pytest` from the repo root: **53 passed**, coverage **80.27%**.
- Notebook `nbconvert --execute`: exit 0, 21 cells, 0 error cells.
- Orchestrator `validate` (from inside the day folder): **11/11**
  (pytest 53 passed in 18.77s inside validate).
- Streamlit smoke test: NOT re-run — no app code changed (`src/`
  untouched, tests + docs only), so the existing screenshot
  `screenshots/dashboard.png` (1280×6157, 841,204 bytes, md5
  `907f0dfbbe8b311160b201d0e01813f3`) stays valid.
- `.coverage` (local pytest artifact) deleted after the runs, per
  the publisher precedent.

## Staged (under `~/workspace/day-26-push-fix/`, 6 files)

See `MANIFEST.md` there for repo paths, byte sizes and md5s.
Fix commit message: "Day 26: fix CI rebuild flake — at_risk.csv
comparison now tolerance-based (1e-6), pytest 53/53, coverage 80.27%"

## Still pending (for the parent)

Upload the 6 staged files via the browser (one commit, message
above), then re-check CI on the new head — the `changed-days` job
should go green (the fixed test is the only failing step, and the
notebook/chart-smoke steps that never ran should pass as before).
