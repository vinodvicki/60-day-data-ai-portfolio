# Checkpoint — Stage 2 (Planner fix-up): ≥50 rule → ≥25 rule + `Suggestion` → feature

**Stage:** 2 — planner (fix-up, called back after the coder's stage-3
blocker). **Date:** 2026-11-30. **Result:** plan amended; coder may
resume. No `src/`, `tests/`, or coder-owned file was touched; no
re-fetch was run.

## 1. The defect as received (coder handoff, 2026-11-30 ~07:45 PST)

- Live fetch SUCCEEDED: 45 core calls, 9/9 repos, 680 labeled issues,
  no repo dropped (next.js 47, rust 124, kubernetes 101, pandas 57,
  react 45, TypeScript 137, vscode 66, tensorflow 46, nodejs 57).
  Raw total 1,542,711 bytes, largest file 319,860 (all <1 MB).
- Pooled category counts under the plan §3.1 mapping: bug 323, feature
  36, performance 13, documentation 13, question 6; 289 labeled
  issues carry no category label and are excluded. Categorized total
  391 (57.5%); bug is 82.6% of categorized.
- The plan §3.1 ≥50-example rule therefore leaves a **1-class model**
  (bug only). `process()` fails in `train_classifier` with
  `ValueError: This solver needs samples of at least 2 classes in the
  data, but the data contains only one class: 'bug'` (reproduced 3×;
  traceback at the head of `~/workspace/runs/day23-live-fetch.log`).
- The planner's expected 3-class outcome does not hold on real data.
  Even counting TypeScript `Suggestion` as feature gives 47 — still
  under 50. Paging deeper and inventing labels are both forbidden by
  the plan, so the coder stopped rather than hacking around it.
- Gates so far: black clean, ruff clean, mypy clean (10 files);
  `pytest tests/test_classifier.py` 11/11 passed. Not yet built: the 6
  processed files, 4 charts, `notebooks/analysis.ipynb`, draft README,
  `data/README.md`, `outputs/insights_summary.md`,
  `screenshots/dashboard.png`, full pytest, Streamlit smoke,
  orchestrator validate.

## 2. Verification done by the planner (grounding, not guesses)

The planner re-inventoried the committed raws
(`data/raw/*_issues.json`) with the plan's mapping, independently of
the coder's counts — every number matches the handoff exactly:

| Repo | Kept | bug | feature | performance | documentation | question | no category |
|---|---|---|---|---|---|---|---|
| vercel/next.js | 47 | 0 | 0 | 3 | 0 | 0 | 44 |
| rust-lang/rust | 124 | 76 | 5 | 0 | 3 | 0 | 40 |
| kubernetes/kubernetes | 101 | 51 | 13 | 0 | 0 | 0 | 37 |
| pandas-dev/pandas | 57 | 32 | 5 | 0 | 4 | 3 | 13 |
| react/react | 45 | 14 | 0 | 0 | 0 | 0 | 31 |
| microsoft/TypeScript | 137 | 85 | 2 | 0 | 0 | 2 | 48 |
| microsoft/vscode | 66 | 24 | 2 | 10 | 0 | 0 | 30 |
| tensorflow/tensorflow | 46 | 41 | 0 | 0 | 0 | 0 | 5 |
| nodejs/node | 57 | 0 | 9 | 0 | 6 | 1 | 41 |
| **Pooled** | **680** | **323** | **36** | **13** | **13** | **6** | **289** |

Feature sources (pre-amendment): kubernetes `kind/feature` 13,
nodejs `feature request` 9, pandas `Enhancement` 5, rust
`C-enhancement` 5, TypeScript `Possible Improvement` 2, vscode
`feature-request` 2.

## 3. The amendment decided

**Two changes, both in `plan.md` §3.1 (recorded in §12 item 6):**

1. **Minimum-support threshold 50 → 25.** Feature at 46 clears 25
   with margin; performance (13), documentation (13), question (6)
   do not. The ≥50 rule is not weakened silently — it is replaced
   explicitly, with the reason recorded: at ≥50 the model cannot
   train at all (1 class), and no plan-compliant route reaches a
   second class at ≥50.
2. **Mapping extended by one documented rule: TypeScript `Suggestion`
   (exact match only, case-insensitive) → feature.** `Suggestion` is
   TypeScript's genuine feature-request label. Verified: 11 issues
   carry it, 10 net new (1 already feature via `Possible
   Improvement`), so feature is **46** and the training set is **369
   rows (bug 323 + feature 46)**; 279 labeled issues are excluded
   (no category label). Exact-match `suggestion` appears in no other
   repo's fetched data, so the rule cannot misfire on rust's
   `a-suggestion-diagnostics` / `d-invalid-suggestion` labels.

**Considered and rejected:**
- `type:docs-bug` → documentation: all 11 tensorflow issues carrying
  it also carry `type:bug`, so the priority rule already trains them
  as bug; re-mapping would move nothing and muddy the taxonomy.
- Paging deeper than 5 pages/repo: forbidden by the plan (fetch
  budget), not done.
- Inventing labels to save a class: forbidden, not done.
- A 5-class model: not promised and not delivered; the three dropped
  classes are reported with their counts, never invented.

**Delivered model: 2-class — bug (323) vs feature (46).** A 2-class
model is a legitimate simple classifier per the roadmap ("simple
ticket classifier with confidence scores"); a 1-class model is not.
The team-suggestion rule is unchanged (transparent label rule, not a
model output). The synthetic fallback is unaffected (its ~900
tickets clear ≥25 in all 5 categories).

## 4. Files changed (planner only)

- `plan.md` — status line; §3.1 mapping table (feature row) +
  final-class-set paragraph (rewritten with the verified outcome);
  §5 (`data_pipeline.py` + `test_pipeline.py` responsibilities:
  ≥50 → ≥25); §6 chart 01 caption (dropped classes named with
  counts); §7 (verified counts); §8 item 11 (≥25 rule, 2-class
  outcome); §9 (thin-class risk rewritten as the resolved outcome);
  §12 item 5 (class-count range now "2, 3, 4, or 5") + new item 6
  (full amendment record, dated 2026-11-30). Everything else in the
  plan is unchanged.
- `checkpoint-stage2-planner-fix.md` (this file).

No `src/`, `tests/`, raw-data, or coder-owned file was edited. No
live fetch was run. `~/workspace/day-23-push/` was not touched.

## 5. Coder's resume step

From the day folder, apply the amendment to `src/data_pipeline.py` /
`src/classifier.py` only as the amendment directs (≥25 threshold;
`Suggestion` exact-match → feature), update the ≥50 references in
`tests/test_pipeline.py` to ≥25, then run **one fast offline run from
the cached raws**:

```
cd ~/workspace/goals/60-day-data-ai-portfolio/day-23-ai-powered-bug-report-classifier
.venv/bin/python -m src.data_pipeline --offline
```

Verify the 6 processed files + final class set (bug 323 / feature 46,
369 rows; dropped performance 13, documentation 13, question 6),
then continue in plan order: charts → notebook (via
`/tmp/day23_notebook.py`) → README / `data/README.md` / insights →
full pytest → Streamlit smoke (fresh port 8502+) → orchestrator
`validate` 11/11. Also close the provenance gap noted in
`coder_handoff.md` §3: record the per-repo fetch log in
`data_source.json` with null (not zero) fetch counts for the
resumed-from-cache repos.
