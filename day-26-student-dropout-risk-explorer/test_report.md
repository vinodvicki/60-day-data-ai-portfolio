# Test Report — Day 26 Student Dropout Risk Explorer

**Stage:** tester — independent re-verification in the coder's venv
(`.venv`, Python 3.12.3), 2026-12-03. No code was edited; no defects
found. The coder's claims were treated as unverified and every gate
was re-run from scratch.

## Gates

| Gate | Result |
|---|---|
| `py_compile src/*.py tests/*.py` | PASS |
| `black --check src tests` | PASS — 16 files unchanged |
| `ruff check src tests` | PASS — all checks passed |
| `mypy src tests` (from inside the day folder) | PASS — no issues in 16 source files |
| `pytest --cov=src --cov-fail-under=30` | PASS — **55 passed**, coverage **80.27%** (threshold 30) |
| Pipeline `--offline` (`python -m src.data_pipeline --offline`) | PASS — exit 0: 6 processed CSVs + `students.sqlite` byte-identical (md5-checked before/after); `at_risk.csv` matches within a 1e-6 tolerance on predicted probabilities (CI fix 2026-12-03 — byte-exact comparison flaked on the CI runner, see `tests/test_pipeline.py`); `data_source.json` left untouched |
| Notebook `nbconvert --execute` | PASS — exit 0, 21 cells, 0 error cells, 473,040 bytes |
| Streamlit smoke, port **8503** | PASS — HTTP 200 on `/` and `/_stcore/health` (`ok`); own screenshot 1280×6157, 841,204 bytes, md5 `907f0dfbbe8b311160b201d0e01813f3` — **byte-identical to the committed `screenshots/dashboard.png`**; server killed, port verified free |
| Orchestrator validate (from repo root) | PASS — **11/11** |
| Chart legibility | PASS — all 4 charts viewed; every label/count legible (see below) |

**Coverage figure (pinned — optimizer/publisher must use verbatim
everywhere: README, CHANGELOG, commit messages, test report):
80.27%.** The pytest run prints `TOTAL 750 148 80%` / `Total
coverage: 80.27%`, matching the coder's claim exactly (no Day 25-style
mismatch). Uncovered lines are concentrated in `app.py` (0% —
exercised by the smoke test, not pytest, as expected) and
`data_pipeline.py` (synthetic-fallback live path + `main()` error
branches) — untested branches, not failures.

Note on invocation: `python src/data_pipeline.py --offline` (script
path) fails with `ModuleNotFoundError: No module named 'src'` — that
is not the documented form. The documented and correct invocation is
`python -m src.data_pipeline --offline` from inside the day folder
(README, `data/README.md`, module docstring), which passes. Not a
defect.

## Hand validation (independent recomputation from the committed CSVs)

Recomputed with plain pandas/numpy/scipy + a standalone sklearn
retrain (NOT the day's `src` modules, except the documented feature
lists re-typed from plan §3.1). **Every check passes with exact or
zero diff.**

- **Hand-validated metric — binary dropout rate: 32.12%
  (1,421/4,424).** Exact fraction 1,421/4,424 = 0.321203 → 32.12%.
  Target counts Graduate 2,209 / Dropout 1,421 / Enrolled 794 sum
  to 4,424. `students.csv` has 4,424 rows = 4,424 students, 41
  columns, 0 missing, 0 duplicates — single file, no merge (Day 25
  merge-key lesson does not apply here; row count = student count).
- Signal rates from `summaries.csv`: 1st-sem approved = 0 → 79.39%
  (570/718); 2nd-sem grade = 0 → 83.56% (727/870); tuition not up
  to date 86.55% (457/528); debtor 62.03% (312/503); scholarship
  yes 12.19% (134/1,099) vs no 38.71%; gender F 25.10% (720/2,868)
  vs M 45.05% (701/1,556); age 17–19 20.95%, 20–24 28.56%, 25–29
  57.61%, 30+ 54.15%. All match README/insights.
- Wilson CIs recomputed by hand: gender F [0.235516, 0.267242], M
  [0.425944, 0.475328] — exact match to `summaries.csv` to 6
  decimals.
- Chi-square recomputed (no Yates correction, as the pipeline
  uses): gender χ²=184.08, tuition χ²=814.76, scholarship
  χ²=266.32, debtor χ²=232.83 — diff 0.000 vs `inference.csv` on
  all four; all 9 rows of the insights inference table match
  `inference.csv` (including the two non-findings: international
  p=0.49, V=0.010; special needs p=0.85, V=0.003). Smallest
  expected cell 16.4 (special needs) confirmed.
- Classifier metrics, independent retrain: LR full acc 0.8927 /
  precision 0.8826 / recall 0.7676 / F1 0.8211 / AUC 0.9293 /
  tn 572, fp 29, fn 66, tp 218 — exact match to
  `classifier_metrics.csv`. Three-class confusion (LR full,
  target-stratified split) [[214, 31, 39], [43, 61, 55],
  [17, 20, 405]] — exact match. Test set 885 / 284 dropout /
  159 Enrolled / 442 Graduate confirmed.
- Risk bands, independent retrain of the primary model on all
  data: low 2,579 (observed dropout 148/2,579 = 5.74%), medium 624
  (197/624 = 31.57%), high 1,221 (1,076/1,221 = 88.12%); flagged
  share 1,221/4,424 = 27.60% (27.5995% → 27.60%). Band n sums to
  4,424. All match `risk_bands.csv` / `at_risk.csv` / README /
  insights.
- Risk-factor counts among the 1,221 flagged, recomputed from
  `at_risk.csv`: no scholarship 1,140; no 2nd-sem grade 737;
  age 25+ 594; no 1st-sem approved 571; tuition not up to date
  481; debtor 317; evening 188; `none_listed` 3 — all match.
- Fairness gaps (LR full, full scope) from `fairness.csv`: gender
  0.199 / 0.071, age 0.388 / 0.271, scholarship 0.269 / 0.268,
  debtor 0.400 / 0.163, tuition 0.721 / 0.322, displaced 0.123 /
  0.149, daytime/evening 0.127 / 0.115, international 0.022 /
  0.007, special needs 0.021 / 0.111 — all 9 match the insights
  table. Test-scope cross-check: gender 0.227 / 0.069, age 0.405 /
  0.266 — match. Minimum n in `fairness.csv` is 51 (no level
  below 30 anywhere).
- Test-scope omissions: international-yes and special-needs-yes
  are absent from test scope, as documented. The stated counts
  (n=26 and n=10) were checked against the split the fairness
  test scope actually uses (binary-dropout-stratified 80/20,
  `random_state=42`): international-yes = 26, special-needs-yes
  = 10 — correct. (A target-stratified split would give 24
  international-yes, but that split is used only for the
  three-class confusion, not for fairness test scope — verified
  in `src/data_pipeline.py:253` / `src/classify.py:198`.)
- Pooled counts: marital single 3,919 / married 379 / divorced 91
  / other 35; nationality Portuguese 4,314 / non-Portuguese 110 —
  match the plan. Course table has 16 courses; course 33 (n=12)
  is omitted, as documented.
- SQL spot check against the committed SQLite DB (4,424 rows, 41
  columns): all 4 canonical queries return the target counts
  (2,209 / 1,421 / 794) and the gender, scholarship, and age-band
  dropout rates exactly matching `summaries.csv`.
- Raw file: `data/raw/data.csv` 495,642 bytes, md5
  `9471116fe2990555ad12ecb543b3f792` — matches the brief/plan.
  `data_source.json` records `synthetic: false`, rows 4,424.
- Every published number in README.md and
  `outputs/insights_summary.md` was checked against the committed
  CSVs (target shares, all signal rates + CIs, the 9-row inference
  table, the 4-row classifier table, the 9-row fairness table +
  test-scope cross-check, risk bands, risk-factor counts, pooled
  counts, omission counts). **No mismatch found.**

## Defects

**None.** All gates pass; every published number verifies against
the committed CSVs.

## Cosmetic observations (no fix required for the push)

- **C-1 — Chart label crowding (minor):** in `02_signals.png`
  panel (b) the "57.6% (n=427)" and "54.1% (n=711)" labels sit
  close together at the top; in `03_fairness.png` panel (a) the
  "n=427" / "n=711" labels sit close to the top frame edge. All
  text remains readable. Leave as-is.
- **C-2 — Dashboard tables cut at the right edge in the static
  screenshot (cosmetic, already noted by the coder):** the
  classifier table's `roc_auc` column and the at-risk table's
  right-hand columns are cut at the viewport edge; horizontally
  scrollable in the live app (`st.dataframe`). Same note as
  Days 24/25. Leave as-is.
- **C-3 — Server log:** the only log entries are the known
  environment `inotify watch limit reached` watchdog tracebacks
  (same as Day 25 D-4) — not an app defect; the app served
  HTTP 200 throughout. No deprecation warning appeared in this
  run's log.

## Chart legibility (viewed independently)

- **01 target distribution** — legible; counts (2,209 / 1,421 /
  794) and shares (49.93% / 32.12% / 17.95%) all visible; binary
  base-rate annotation and censored-`Enrolled` note clear.
- **02 signals** — legible; all rates, n, and Wilson CIs visible
  in both panels (see C-1 for minor crowding).
- **03 fairness** — legible; observed vs predicted-positive rates
  and recall by group level all visible; gap metrics annotated
  in the caption (gender 0.199 / 0.071; age 0.388 / 0.271).
- **04 classifier** — legible; confusion counts visible (LR full
  572 / 29 / 66 / 218; DT full 559 / 42 / 82 / 202); ROC legend
  with all 4 AUCs readable.
- **Dashboard screenshot** — renders fully: KPIs (4,424 / 32.12% /
  17.95% / 49.93% / 1,221), all panels, fairness + classifier +
  three-class confusion tables, risk-band table, flagged-student
  table with support questions, all 10 ethics/limitations items,
  footer attribution.

## Plan §8 success checklist (spot-verified)

Problem + audience, provenance (`data/README.md`, direct-`data.csv`
URL, md5, `utf-8-sig` note, zip trap, 4,424 / 37 counts, pooled
levels, Scorecard/Census rejection), 4 labelled charts, 3 findings
+ 1 recommendation, README with setup/limitations + ethics link,
`ETHICS_AND_LIMITATIONS.md` as a first-class file (linked from
README, rendered on the dashboard, present in the notebook),
no credentials / no file over 1 MB (raw 495,642 B; `data/` 1,883 KB
total), hand-validated metric recorded above, pipeline `--offline`
reproduces the processed files (byte-identical except `at_risk.csv`,
1e-6 tolerance on probabilities — CI fix 2026-12-03), notebook 0 errors, SQL matches CSVs exactly,
risk-indicator rule exact (1,221 flagged), no group level with
n < 30 reported. All items pass.

## Next role's first step

Optimizer: no defects to fix — verify the pinned coverage figure
**80.27%** is used verbatim everywhere (README, CHANGELOG, commit
messages), confirm `screenshots/dashboard.png` (md5
`907f0dfbbe8b311160b201d0e01813f3`, 841,204 bytes) is the file the
publisher pushes, and run the release gates (`pytest --cov=src`,
`black --check`, `ruff check`, `mypy src tests`) after any change.
Cosmetic items C-1/C-2 may be left as-is.

## CI fix — 2026-12-03 (post-push)

CI on the pushed head failed on
`tests/test_pipeline.py::test_offline_rebuild_is_byte_identical`:
the rebuilt `at_risk.csv` md5 (`b9687089…`) differed from the
committed file (`63550b44…`) while the other 7 processed files
matched byte-identically. Root cause: the test compared model
probabilities byte-exactly, and one flagged probability
(0.750687499557) sits 4.4e-10 from a 6-decimal rounding boundary
(19 values within 1e-8), so a last-bit solver difference on the CI
runner flips a published digit; 4 probability ties also make the
row order depend on the sort's tie handling. Fix (tests only,
`src/` unchanged): the rebuild test is now
`test_offline_rebuild_is_identical` — byte-exact for 7 files,
tolerance-based for `at_risk.csv` (non-float columns exact per
group, probabilities within 1e-6, `sem2_grade` exact) — plus two
regression tests proving the comparison tolerates a 1e-6 flip and
a shuffled row order but rejects a 0.01 probability change, a
changed band, a changed factor, and a dropped row. pytest is now
**53 passed**, coverage unchanged at **80.27%**.

## CI fix stage 8 — 2026-12-03 (post-push)

CI on the stage-7 head (`cad8793`, run #273) failed again on the
same test, `tests/test_pipeline.py::test_offline_rebuild_is_identical`,
this time on `students.sqlite`: the rebuilt md5 (`790c2b14…`) differed
from the committed file (`1c79295f…`) while the other 6 CSVs matched
byte-identically — and the same committed file had PASSED the byte
check on run #272, so rebuilt bytes vary between CI runners. Root
cause: the test compared the SQLite file byte-exactly, but its bytes
vary with the SQLite library version stamped in the file header
(offset 96–99) on every write, and that library comes from the
runner's system libsqlite3, which `requirements.txt` cannot pin —
the committed file was written by SQLite 3.45.1 (this machine).
The table itself holds only raw-derived columns (37 source columns
+ dropout, age_band, marital_pooled, nationality_pooled; no model
probabilities), so its content is deterministic; local rebuilds
reproduce it byte-identically under `PYTHONHASHSEED` 1, 2, and
random. Proven locally, not just inferred: writing 3046001
(SQLite 3.46.1) into header bytes 96–99 of a copy of the committed
file — changing nothing else — reproduces run #273's exact rebuilt
md5 (`790c2b14…`); the change counter (2, on the committed file and
on a local rebuild) is not the differentiator. Fix (tests only,
`src/` unchanged): the rebuild test is now byte-exact for 6 CSVs,
content-based for `students.sqlite` (same tables, same schema, same
row count, same per-column value multiset — exact for INTEGER/TEXT
columns, within one micro-unit, 1e-6, for REAL columns, the same
rule as `at_risk.csv`), and tolerance-based for `at_risk.csv` —
plus two regression tests proving the sqlite comparison tolerates
a byte-only difference (the version-stamp patch above, pinned to
run #273's exact md5) and a 1e-6 move in a stored float, but
rejects a changed grade, a changed target label, and a dropped
row. pytest is now **55 passed**, coverage unchanged at **80.27%**.

## CI fix stage 9 — 2026-12-03 (post-push)

CI on the stage-8 head (`871a740`, run #279) failed again — but NOT
on the rebuild comparison: the first pytest run in the job passed
**55/55, coverage 80.27%** (the stage-7 at_risk tolerance check and
the stage-8 sqlite content comparison both proven on CI for the
first time), and the orchestrator `validate` re-run of pytest then
failed **1 failed, 54 passed** (10/11 checks; ruff/black/mypy all
passed). The failing test's name was NOT in the job log: `validate`
prints only the last line of pytest output, discarding the
traceback. The failing test was identified locally by reproducing
the CI run-2 state (see below): **`test_sqlite_comparison_tolerates_byte_only_difference`**.
Root cause: the test stamped a FIXED version (3046001, SQLite
3.46.1) into a copy of the committed `students.sqlite` and asserted
the md5 changed — but run 1's `test_offline_run_does_not_clobber_data_source`
had already rebuilt the committed sqlite in place with the runner's
libsqlite3, so by run 2 the committed file ALREADY carried the 3.46.1
stamp (md5 `790c2b14…`), stamping it again was a no-op, and the
md5-inequality assertion failed (`790c2b14…` != `790c2b14…`). The
failure is deterministic on any runner whose libsqlite3 differs from
the 3.45.1 that wrote the pristine file, and never reproduces
locally (local rebuilds are byte-identical). Fix (tests only, `src/`
unchanged): the test now stamps a version DIFFERENT from the one
that wrote the file (`3045001` unless the file already reads
`3045001`, then `3046001`) and asserts the md5 changed; the exact
run #273 md5 (`790c2b14…`) is still pinned, but only when the
committed file is the pristine 3.45.1 build. Proven by simulation:
with the committed sqlite pre-stamped to 3.46.1 (the exact CI run-2
state), the old test fails at the inequality assertion and the fixed
test passes — full suite **55 passed** in that state. pytest is
still **55 passed**, coverage unchanged at **80.27%**.
