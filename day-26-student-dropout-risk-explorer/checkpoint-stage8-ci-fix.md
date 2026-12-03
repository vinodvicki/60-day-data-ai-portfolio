# Checkpoint — Stage 8 CI fix (Day 26 Student Dropout Risk Explorer)

**Stage:** CI-fix coordinator — DIAGNOSIS + FIX COMPLETE, 2026-12-03.
**No GitHub write was attempted in this run** (staging only, per the
task; the parent uploads the fix via the browser, which raises no
approval cards). Day 26 itself is fully pushed; the stage-7 fix
landed as its own commit `cad8793ec6a85bb44919c16b2c57296195e909f5`
(tests only), and the stage-7 root README/CHANGELOG followed in
`01ff9bfd83a29c269b1e8272763f496c505aaeb7` (now the head, 53/53);
the stage-7 day README, test_report and checkpoint are still
unpushed and are carried in this staging updated to 55. Only CI
on the head commit still fails.

## The CI failure

- CI run #273 finished Dec 3 2026 08:31 PST, 1m 23s, workflow "CI",
  job "changed-days". Everything passed except the step "Lint,
  type-check, test and validate each changed day" (exit 1). Run page:
  https://github.com/vinodvicki/60-day-data-ai-portfolio/actions/runs/47151277126
  (job 144413116510, read twice with header confirmation).
- pytest: 1 failed, 52 passed in 12.70s. Failing test:
  `tests/test_pipeline.py::test_offline_rebuild_is_identical`
  — rebuilding from the committed raw did not reproduce
  `students.sqlite` byte-identically: rebuilt md5
  `790c2b14462a4bb26d29e16e084696e6` vs committed
  `1c79295f7690866d259a80052e14327a`. The other 6 CSVs matched
  byte-identically; ruff/black passed, mypy passed ("no issues
  found in 16 source files"), coverage 80.27% (threshold 30).
  Only non-failing annotation: Node.js 20 deprecation warning.
  The at_risk tolerance fix from stage 7 has NOT yet been proven
  on CI: the sqlite assertion runs before the at_risk comparison
  in the test, so CI has not reached it.

## Diagnosis (with evidence)

Root cause: the test compared the SQLite FILE byte-exactly, and
SQLite file bytes vary with the writing library's version.

1. The same committed file passed the byte check on run #272 and
   failed it on run #273, with `src/` unchanged between the two
   commits — so rebuilt bytes vary between CI runner instances.
   Nothing in the pipeline changed; the environment did.
2. The table holds only raw-derived columns: 37 source columns +
   `dropout`, `age_band`, `marital_pooled`, `nationality_pooled`
   (41 total, verified from `PRAGMA table_info`); there is no
   `predicted_probability` column and no model output anywhere in
   the database. Its content is therefore deterministic given the
   raw CSV (whose md5 the suite verifies).
3. Local rebuild IS byte-identical on this machine: the parent ran
   `build_processed` under `PYTHONHASHSEED` 1, 2, and random — all
   md5 `1c79295f…` for the sqlite and `63550b44…` for at_risk.csv.
   So the difference is cross-machine, not hash-seed.
4. The mechanism is in the file header: SQLite stamps the version
   number of the library that last wrote the file at offset 96–99
   on every write. The committed file's header reads 3045001
   (SQLite 3.45.1) — exactly this machine's `sqlite3.sqlite_version`
   (3.45.1). The SQLite library comes from the runner's system
   libsqlite3, which `requirements.txt` cannot pin (pandas, numpy,
   scipy, scikit-learn ARE pinned: 3.1.1 / 2.5.5 / 1.18.1 / 1.9.1).
   Proven, not just inferred: writing 3046001 (SQLite 3.46.1)
   into bytes 96–99 of a copy of the committed file — changing
   nothing else — reproduces run #273's exact rebuilt md5,
   `790c2b14462a4bb26d29e16e084696e6`. The change counter (2 on the
   committed file and on a local rebuild) is not the
   differentiator; the version stamp is. Note the task brief's
   "prime suspect" (full-precision model probabilities) does NOT
   apply here: the table holds no model output at all, and the
   stored REAL values are raw-derived doubles that round-trip
   exactly — the sqlite frame equals `students.csv` exactly, and
   `students.csv` passed byte-identically on run #273 — so the
   floats were never the byte difference. The REAL columns still
   get the same 1e-6 micro-unit tolerance as `at_risk.csv`, as
   defence in depth against a future writer rounding a stored
   double by a last bit.
5. An earlier draft of this fix demonstrated the byte/content split
   with `PRAGMA application_id` instead (md5 `1c79295f…` →
   `d73f2342…`); that demo was replaced by the version-stamp proof
   above, which reproduces the CI md5 exactly.
6. A discarded wrong read (a browser task that reported a
   `days/day-26-sql-joins-cte-views` failure with different md5s)
   was a misread of another project: that folder does not exist in
   this repo, its CSV list matches nothing here, and the verified
   re-read (header-confirmed run #273, single day
   `day-26-student-dropout-risk-explorer`, one pytest summary
   `1 failed, 52 passed in 12.70s`) is the record above.

## Fix (tests + docs only — `src/` UNCHANGED)

- `tests/test_pipeline.py`: new helper `_assert_sqlite_equal`
  compares `students.sqlite` by content — same tables, same schema
  (column names, declared types, not-null and primary-key flags, in
  order), same row count, same per-column value multiset: exact for
  INTEGER/TEXT columns, and within one micro-unit (1e-6, the same
  rule as `_assert_at_risk_equal`) for REAL columns. The rebuild
  test is byte-exact for 6 CSVs, content-based for
  `students.sqlite`, tolerance-based for `at_risk.csv`. Two
  regression tests:
  `test_sqlite_comparison_tolerates_byte_only_difference`
  (stamping 3046001 into header bytes 96–99 reproduces run #273's
  exact rebuilt md5 `790c2b14…` and the comparison passes; a
  1e-6 move in a stored float is likewise tolerated) and
  `test_sqlite_comparison_rejects_genuine_change` (changed grade
  +0.01, changed target label Graduate → Dropout, dropped row —
  each raises `AssertionError`). Limitation, stated honestly:
  the comparison verifies the table's value multisets per column,
  not the row-wise pairing of values across columns within a row;
  a swap of two values between two rows in the same column is
  caught (multiset changes unless the values are equal), but a
  coordinated cross-column row swap that preserves every column's
  multiset is not — no realistic failure mode (wrong data, wrong
  pipeline, dropped row, changed value) escapes it, and the
  byte-exact `students.csv` check in the same test covers the same
  rows in CSV form.
- Refinement in the finisher round (this run): the first stage-8
  draft compared REAL columns exactly and demonstrated the
  byte/content split with a `PRAGMA application_id` change. The
  finisher verified the draft's gates (55/55, 80.27%), then
  tightened it to the brief: REAL columns now use the 1e-6
  micro-unit rule, the tolerate-test pins the version stamp to run
  #273's exact md5 and adds a 1e-6 float move, and the diagnosis
  records the version-stamp proof instead of the weaker demo.
  Test count and coverage are unchanged by the refinement.
- `README.md` (day): pytest count 53 → 55, plus the validation
  paragraph now notes both the at_risk tolerance check and the
  sqlite content comparison.
- `test_report.md`: pytest count 53 → 55 (table row and stage-7
  paragraph kept at their historical 53), "CI fix stage 8 —
  2026-12-03" section appended.
- Root `README.md` (Day 26 paragraph only): "Tests 53/53 pass" →
  "Tests 55/55 pass". Root `CHANGELOG.md` (Day 26 entry only):
  "pytest 53/53" → "pytest 55/55" + one clause noting the sqlite
  content-based rebuild check. Day 25's "51/51" lines (table row,
  detail paragraph, CHANGELOG entry) are untouched — verified by
  diff.
- Historical stage records (`coder_handoff.md`,
  `optimizer_handoff.md`, `publisher_handoff.md`, checkpoints 1–7)
  keep their original figures: they record what was true at that
  stage, not published claims. `checkpoint-stage7-ci-fix.md` is
  carried into this commit unchanged (it was staged but never
  uploaded).
- `src/` unchanged, so the published coverage figure stays 80.27%
  and every README/CHANGELOG/commit-message claim about the model
  numbers stays valid. No processed file changed: `at_risk.csv` on
  disk is still md5 `63550b44…` and `students.sqlite` still md5
  `1c79295f…` after all gate runs, and `data_source.json` still
  says source live, synthetic false.
- The Day 25 coverage mismatch (81.02% vs 81.11%) is NOT bundled
  in — it stays open for a publisher-side decision, per the task.

## Gate results (all re-run after the fix, from inside the day folder)

- `black --check src tests`: PASS — 16 files unchanged.
- `ruff check src tests`: PASS — all checks passed.
- `mypy src tests`: PASS — no issues found in 16 source files.
- `pytest tests/ -q --cov=src --cov-report=term-missing
  --cov-fail-under=30`: **55 passed** in 31.60s, coverage **80.27%**
  (TOTAL 750/148, unchanged from the pushed figure).
- `pytest` from the repo root: **55 passed**, coverage **80.27%**.
- Notebook `nbconvert --execute`: exit 0, 21 cells, 0 error cells.
- Orchestrator `validate` (from the repo root): **11/11**
  (pytest 55 passed in 23.84s inside validate).
- Streamlit smoke test: NOT re-run — no app code changed (`src/`
  untouched, tests + docs only), so the existing screenshot
  `screenshots/dashboard.png` (1280×6157, 841,204 bytes, md5
  `907f0dfbbe8b311160b201d0e01813f3`) stays valid.
- `.coverage` (local pytest artifact) deleted after the runs, per
  the publisher precedent.

## Staged (under `~/workspace/day-26-push-fix2/`, 7 files)

See `MANIFEST.md` there for repo paths, byte sizes and md5s.
This staging SUPERSEDES `~/workspace/day-26-push-fix/` (whose
test file already landed as `cad8793` and whose 5 docs files were
never uploaded): it carries the same 5 docs files updated to the
final 55 count, the stage-7 checkpoint unchanged, the stage-8
test fix, and this checkpoint.
Fix commit message: "Day 26: fix CI rebuild flake — students.sqlite
compared by content, not bytes, pytest 55/55, coverage 80.27%"

## Still pending (for the parent)

Upload the 7 staged files via the browser (one commit, message
above), then re-check CI on the new head — the `changed-days` job
should go green (the sqlite content comparison is the only failing
step, and the at_risk tolerance check will be exercised on CI for
the first time once the sqlite assertion passes).
