# Checkpoint — Stage 9 CI fix (Day 26 Student Dropout Risk Explorer)

**Stage:** CI-fix coordinator — DIAGNOSIS + FIX COMPLETE, 2026-12-03.
**No GitHub write was attempted in this run** (staging only, per the
task; the parent uploads the fix via the browser, which raises no
approval cards). Day 26 itself is fully pushed; the stage-8 test fix
landed as `871a7401e75269aa58ff2def844472ebb09af333` (tests only), the
stage-8 root README/CHANGELOG followed in
`dd1965b75d30f8278b3fbe1d8afd7affde11b2aa` (now the head, 55/55), and
the stage-8 day README, test_report and checkpoint-stage8 are live
on main too (verified from the day-26 tree page and the checkpoint-8
blob page, 2026-12-03 09:30 PST). Only CI on the head commit still
fails.

## The CI failure

- CI run #279 finished Dec 3 2026 09:03 PST, 1m 47s, workflow "CI",
  job "changed-days". Everything passed except the step "Lint,
  type-check, test and validate each changed day" (exit 1). Run page:
  https://github.com/vinodvicki/60-day-data-ai-portfolio/actions/runs/47158027557
  (job 144437362281, read with header confirmation — the
  `===day-26-student-dropout-risk-explorer===` marker was present).
- First pytest run in the step: **55 passed in 12.62s, coverage
  80.27%** — the rebuild test (byte-exact 6 CSVs, content-based
  sqlite, tolerance-based at_risk) PASSED. The stage-7 and stage-8
  fixes are PROVEN working on CI; the original sqlite md5 flake is
  NOT this failure. Ruff, black and mypy all passed in the same step.
- The orchestrator `validate` then re-ran pytest ("pytest passes
  (system python)") and got **1 failed, 54 passed in 8.07s** — 10/11
  checks. That single FAIL failed the run. The job annotation says
  only "Process completed with exit code 1."
- The failing test's name is NOT in the job log: the 505-line log
  contains zero matches for "AssertionError", "md5", "sqlite" or
  "at_risk". `validate` runs pytest with `capture_output=True` and
  prints only the last line of output as the check detail, so the
  failing test's name and traceback are discarded by the validator,
  not by GitHub.

## Diagnosis (with evidence)

Failing test: **`test_sqlite_comparison_tolerates_byte_only_difference`**.
Root cause: the test assumed the committed `students.sqlite` is the
pristine file written by SQLite 3.45.1, and stamped a FIXED version
(3046001, SQLite 3.46.1) into a copy, asserting the md5 changed.

1. The CI step runs pytest TWICE: the direct run, then the
   `validate` re-run. Between them, run 1's
   `test_offline_run_does_not_clobber_data_source` calls
   `data_pipeline.main()` with `--offline`, which REBUILDS
   `data/processed/students.sqlite` IN PLACE with the runner's
   system libsqlite3 (3.46.1). The on-disk committed file then
   carries header 3046001 and md5 `790c2b14…` — exactly the #273
   rebuilt md5, since (stage-8 proof) the version stamp is the only
   byte difference from the pristine file.
2. In run 2, the tolerate test copies that file and stamps 3046001
   into bytes 96–99 — a NO-OP, the bytes already read 3046001 — and
   then asserts the md5 differs from the committed file's md5. Both
   are `790c2b14…`, so the assertion fails:
   `AssertionError: assert '790c2b14…' != '790c2b14…'`.
3. Proven locally, not just inferred: a copy of the day folder with
   the committed sqlite pre-stamped to 3046001 (the exact CI run-2
   state, md5 `790c2b14…`) fails the old test at exactly that
   assertion, and the full suite in that state fails exactly 1 test
   (the other 4 failures in that run were `test_smoke.py`
   FileNotFoundErrors from the partial copy missing the day-root
   docs, not real failures — a full copy passes everything else).
   A second full-suite run in the same copy then passes the test,
   because the first run's in-place rebuild rewrote the sqlite with
   the local 3.45.1, restoring the pristine header — the test's
   outcome depends on which library last wrote the file.
4. The failure never reproduces locally: 3 rounds of the exact CI
   sequence (pytest → validate → pytest -v) all pass 55/55 with
   validate 11/11, and the on-disk `at_risk.csv` stays
   `63550b44…` / `students.sqlite` stays `1c79295f…` through all
   9 pytest runs — local rebuilds are byte-identical because the
   local libsqlite3 IS 3.45.1. The failure is deterministic on any
   runner whose libsqlite3 differs from 3.45.1.
5. The rebuild test itself is NOT affected: in run 2 it compares a
   fresh runner rebuild against the run-1 runner rebuild (same
   solver, same library, deterministic on one machine), and the
   simB check (committed `at_risk.csv` with one probability flipped
   by a quantum) passes — the 1-quantum tolerance holds.
6. No other test reads state the first run mutates in a way that
   breaks the second run: the 6 CSVs rebuild byte-identically, the
   sqlite comparison is content-based, `risk_factors` appends in
   fixed list order (no set/hash-order hazard), and all groupbys
   sort their keys.

## Fix (tests + docs only — `src/` UNCHANGED)

- `tests/test_pipeline.py`: `test_sqlite_comparison_tolerates_byte_only_difference`
  now stamps a version DIFFERENT from the one that wrote the file
  (`3045001` unless the file already reads `3045001`, then
  `3046001`) and asserts the md5 changed — so the byte-only
  difference is real on the first run (fresh checkout, 3.45.1) and
  on every later run (already rebuilt, 3.46.1). The exact run #273
  md5 (`790c2b14…`) is still pinned, but only when the committed
  file is the pristine 3.45.1 build. The stage-7 at_risk tolerance
  and stage-8 sqlite content comparison are untouched. Test count
  stays 55; coverage stays 80.27%.
- `test_report.md`: "CI fix stage 9 — 2026-12-03" section appended.
- Day `README.md`, root `README.md` / `CHANGELOG.md`: unchanged —
  the test count (55/55) and coverage (80.27%) are unchanged, and
  the stage-8 docs are already live on main. They are NOT part of
  this staging.
- `agents/orchestrator.py`: NOT touched. The validator's
  last-line-only pytest output hid the failing test's name and cost
  a diagnosis cycle, but the Day 26 test fix alone resolves CI, and
  shared repo-root code is not changed casually. Recommended
  follow-up (separate decision, not this fix): on pytest failure,
  `validate` should print the failing test names (e.g. re-run with
  `-v`, or keep the last 40 lines instead of 1).
- The Day 25 coverage mismatch (81.02% vs 81.11%) is NOT bundled
  in — it stays open for a publisher-side decision, per the task.

## Gate results (all re-run after the fix, from inside the day folder)

- `black --check src tests`: PASS — 16 files unchanged.
- `ruff check src tests`: PASS — all checks passed.
- `mypy src tests`: PASS — no issues found in 16 source files.
- `pytest tests/ -q --cov=src --cov-report=term-missing
  --cov-fail-under=30`: **55 passed** in 32.63s, coverage **80.27%**
  (TOTAL 750/148, unchanged).
- `pytest` from the repo root: **55 passed**, coverage **80.27%**.
- Notebook `nbconvert --execute`: exit 0, 21 cells, 0 error cells.
- Orchestrator `validate` (from the repo root): **11/11**
  (pytest 55 passed in 27.26s inside validate).
- CI sequence (pytest, then validate, then pytest -v), 3 rounds
  after the fix: run1 55/55, validate 11/11, run3 55/55 in EVERY
  round — 9 pytest runs, 0 failures.
- Simulated CI run-2 state (full day-folder copy with the committed
  sqlite pre-stamped to 3.46.1, md5 `790c2b14…`): full suite **55
  passed** with the fixed test (the old test fails exactly 1 test
  in that state, at the md5-inequality assertion).
- Streamlit smoke test: NOT re-run — no app code changed (`src/`
  untouched, tests + docs only), so the existing screenshot
  `screenshots/dashboard.png` (1280×6157, 841,204 bytes, md5
  `907f0dfbbe8b311160b201d0e01813f3`) stays valid.
- `.coverage` (local pytest artifact) deleted after the runs, per
  the publisher precedent. No processed file changed: `at_risk.csv`
  on disk is still md5 `63550b44…` and `students.sqlite` still md5
  `1c79295f…` after all gate runs, and `data_source.json` still
  says source live, synthetic false.

## Staged (under `~/workspace/day-26-push-fix3/`, 3 files)

See `MANIFEST.md` there for repo paths, byte sizes and md5s.
Base head `dd1965b75d30f8278b3fbe1d8afd7affde11b2aa` (stage-8 root
files, 55/55). This staging carries ONLY what still needs to land:
the fixed test file, the updated test report, and this checkpoint.
The stage-8 day README, checkpoint-stage7, checkpoint-stage8, root
README and root CHANGELOG are already live on main and unchanged,
so they are not re-staged. Do NOT merge branch
`day-26-stage8-ci-fix` (it holds the same stage-8 files; merging it
would duplicate them).
Fix commit message: "Day 26: fix CI second-run flake — sqlite
tolerate test stamps a different library version than the file's
own, pytest 55/55, coverage 80.27%"

## Still pending (for the parent)

Upload the 3 staged files via the browser (one commit, message
above), then re-check CI on the new head — the `changed-days` job
should go green: the first pytest run already passed 55/55 on run
#279, and the only failing check (validate's pytest re-run) was
this test.
