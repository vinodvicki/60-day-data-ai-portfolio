# Checkpoint — Stage 7: CI fix (chart-count assertion)

## Diagnosis (proven, not inferred)

- CI run #332 on head 85e394d (complete Day 29 tree) FAILED with exit 1 in
  the "Lint, type-check, test and validate each changed day" step — but NO
  test failed. The job log shows ruff "All checks passed!", black
  "All done!", mypy "Success: no issues found in 14 source files",
  pytest "49 passed in 34.99s", coverage 56% (threshold 30), orchestrator
  validate 11/11 (including its pytest re-run, 49 passed in 32.89s).
- The failure came immediately after "Charts written to outputs/charts/":
  the workflow's chart smoke step asserted exactly 4 PNGs
  (`test "$(find ... -name '*.png' | wc -l)" -eq 4`, ci.yml line 114),
  but Day 29 ships 5 charts, so the count check exited 1.
- Root cause: the CI workflow hardcoded the Day 1–28 chart count (4).
  Day 29 is the first day with 5 charts (hotspot map, hourly profile,
  monthly trend, contributing factors, top streets). The day's tree is
  not defective; the workflow's assumption is.

## Fix (workflow only, no day code/data changed)

- `.github/workflows/ci.yml`: chart smoke assertion `-eq 4` → `-ge 2`,
  comment updated to cite the orchestrator's 2+ chart rule. Commit
  c1fa984815f37472d36a431754283bc3b49f4658 ("CI: chart smoke accepts 2+
  charts — Day 29 ships 5, workflow asserted exactly 4 (fixes run #332)").
- Local verification before upload: YAML valid; new assertion passes
  with the 5 committed PNGs (all non-empty); old assertion fails with 5
  PNGs, reproducing the #332 cause exactly.
- CI run #333 on c1fa984 was SUCCESS (23s) but VACUOUS for Day 29: the
  workflow detects changed days from `git diff <before>...HEAD -- 'day-*'`
  and the fix commit touched only `.github/workflows/ci.yml`, so the
  per-day step was skipped. #333 proves the fixed workflow parses and
  runs; it does not prove the Day 29 gates pass under it.

## This file

- Created to trigger a real full-tree run under the fixed workflow: this
  commit touches a `day-29-*` path, so the next CI run exercises Day 29
  (ruff, black, mypy, pytest 49/49, validate 11/11, chart smoke with 5
  PNGs, notebook smoke) with the `-ge 2` assertion. Check that run
  before calling Day 29 fully done.
- Docs-only addition: no src/, data/, or test file changed, so no gate
  result is invalidated by this commit.

## Open items carried forward (unchanged)

- Day 25 coverage mismatch (81.02% vs 81.11%) — publisher decision.
- Validator's last-line-only pytest output (Day 26 stage-9 follow-up).
