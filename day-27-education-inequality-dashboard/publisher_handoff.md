# Publisher handoff — Day 27 Education Inequality Dashboard

**Stage:** 6 — Publisher / reviewer (STAGING ONLY — no GitHub writes made)
**Date:** 2026-12-04 (America/Los_Angeles)
**Day folder:** `day-27-education-inequality-dashboard/`
**Repo:** `vinodvicki/60-day-data-ai-portfolio`, branch `main`

## Remote head verified (live, read-only, GitHub connector)

- `list_commits` (per_page 1) at staging time: head is
  **`8e74ec70fbebdd97805c2c0c201e9eebb416d329`** — unchanged from the
  expected value. Day 26 is FULLY LIVE and CI GREEN at this head
  (commit message: "Day 26: fix CI second-run flake — sqlite tolerate
  test stamps a different library version than the file's own, pytest
  55/55, coverage 80.27% (tests)", 2026-12-03T17:49:42Z).
- Day-27 folder confirmed ABSENT remotely: `get_file_contents` on
  `day-27-education-inequality-dashboard/README.md` at the head
  returns "file does not exist".
- Remote blobs downloaded via `get_file_contents` at the verified head:
  - `README.md` blob SHA **`be3953bf565af8fd3e828afeaa6b3dd8eba9a673`**
  - `CHANGELOG.md` blob SHA **`c00318d640e462cb9927b727277a0f68080a38fc`**
  - Both verified byte-identical to the local pre-edit copies with
    `git hash-object` before any edit was made.
- Local root README/CHANGELOG are stale (stop at Day 18) and were NOT
  used — the staged edits were built from the remote blobs above.

## Frozen-tree check (immediately before staging)

- Orchestrator `validate --day 27` run from INSIDE the day folder:
  **11/11 PASS** — pytest **50 passed, 1 warning** (the pre-existing
  `ConstantInputWarning` in `test_demeaned_r_removes_group_means`),
  coverage **71.51%** (threshold 30).
- Every file the READMEs reference exists on disk — including all
  binaries. README references verified: `data/README.md`,
  `data/data_source.json`, `data/processed/district_panel.sqlite`,
  `notebooks/analysis.ipynb`, `outputs/insights_summary.md`, all 4
  charts, `screenshots/dashboard.png`.
- `data/raw/` is EMPTY on disk — no raw files exist, as the plan
  requires (no raw committed on the live path; provenance is the
  per-state panel CSVs + `data_source.json` + `data/README.md`).
- On-disk deliverables: **57 files**, each covered exactly once across
  the manifests + browser list (verified by the staging script —
  no missing, no duplicates, no file covered twice):
  - Batch 1 (data): 14 files — `data/data_source.json` + 12 processed
    CSVs + `district_panel.sqlite`.
  - Batch 1 no-sqlite (the driver uses this one): 13 files.
  - Batch 2 (code/docs/tests/handoffs/checkpoints): 38 files.
  - Browser upload (binaries): 6 files (see below).
- Excluded, correctly: `.venv/`, `__pycache__/`, `.mypy_cache/`,
  `.pytest_cache/`, `.ruff_cache/`, `.coverage`.
- Day 26 and all other day folders untouched. Day 25 coverage mismatch
  (81.02% vs 81.11%) NOT bundled — still open, separate decision.

## Pinned figures (verbatim everywhere in staged files)

- pytest **50/50**, coverage **71.51%** (the tester-verified figure;
  the pre-optimizer 71.43% appears only in the historical
  coder/tester files, never in a staged file — verified: 0 occurrences
  of "71.43" in the staged root files).

## Staged files (~/workspace/day-27-push/)

| File | Size | Contents |
|---|---|---|
| `remote-README.md` | 43,157 chars | Live remote README blob at head 8e74ec70 |
| `remote-CHANGELOG.md` | 11,302 chars | Live remote CHANGELOG blob at head 8e74ec70 |
| `root-README-new.md` | — | Remote README + Day 27 table row (✅ Done (2026-12-04)), planned range 26–60 → 27–60, Day 27 headline paragraph after Day 26's |
| `root-readme-args.json` | — | path README.md, blob SHA be3953bf…, commit message |
| `CHANGELOG-new.md` | — | Remote CHANGELOG + `## 2026-12-04 — Day 27: Education Inequality Dashboard` section before Day 26's |
| `changelog-args.json` | — | path CHANGELOG.md, blob SHA c00318d6…, commit message |
| `manifest-batch1-data.txt` | 14 paths | NUL-delimited, ends in NUL |
| `manifest-batch1-data-no-sqlite.txt` | 13 paths | NUL-delimited, ends in NUL (driver uses this) |
| `manifest-batch2-code-docs.txt` | 38 paths | NUL-delimited, ends in NUL |
| `browser-upload-list.txt` | 6 binaries | Sizes + md5s (see below) |
| `push-state.json` | — | `{"expected_head": "8e74ec70fbebdd97805c2c0c201e9eebb416d329", "completed": []}` |
| `~/workspace/day-27-push-root.py` | — | Driver (NOT run): re-checks head before every step, refuses if head moved |

## Binaries for browser upload FIRST (before any text push)

| File | Bytes | md5 |
|---|---|---|
| `day-27-education-inequality-dashboard/outputs/charts/01_funding_vs_graduation.png` | 200,723 | 8253f9f8feeb6cbc36b3745c0fd533f8 |
| `day-27-education-inequality-dashboard/outputs/charts/02_quintile_gap.png` | 66,007 | 1081f3dee9fc8f9d24983b03d53391af |
| `day-27-education-inequality-dashboard/outputs/charts/03_poverty_trends.png` | 115,425 | 53f7dcd2a60123aaf22431428cd635e7 |
| `day-27-education-inequality-dashboard/outputs/charts/04_classifier.png` | 116,021 | fb02f8685bbcb230f3c3e129d43fa49b |
| `day-27-education-inequality-dashboard/screenshots/dashboard.png` | 744,870 | f34ecc92fffcdf37c4e659d8edcc744c |
| `day-27-education-inequality-dashboard/data/processed/district_panel.sqlite` | 712,704 | 7f591edbd059e9780f773181057191dc |

## Resume steps for the parent (coordinator)

1. **Browser upload FIRST** (GitHub website, signed in as vinodvicki):
   upload the 6 binaries above into the day folder on `main`
   (4 charts + screenshot + sqlite — sqlite via the website because
   push-files takes UTF-8 only, Day 21/22/25 precedent). Each upload
   creates its own commit and moves the head.
2. **Re-seed the head** (Day 22 lesson): after the browser upload,
   re-read the live head (`list_commits`, per_page 1) and write it into
   `~/workspace/day-27-push/push-state.json` as `expected_head`
   (completed stays `[]`). Do NOT edit `SEED_HEAD` in the driver to
   paper over a moved head.
3. **Run the driver in order** (do NOT run it — it was built, not run):
   `python3 ~/workspace/day-27-push-root.py README.md`,
   then `CHANGELOG.md`, then `batch-a`, then `batch-b`.
   The driver re-checks the head before every step and refuses if it
   moved; it uses `manifest-batch1-data-no-sqlite.txt` for batch-a.
4. **Verify live after every step**: read the remote tree back
   (README renders, CHANGELOG entry, all 57 day files present,
   sqlite + PNGs in place), then check CI goes green on the new head.
5. **Final gate (plan §8)**: all 12 checklist items pass — README +
   provenance, 4 labelled charts, 3 findings + 1 recommendation,
   setup/limitations in README, no credentials, no file > 1 MB
   (data/ 2,353 KB total), one metric hand-validated (TX cohort-weighted
   graduation rate 91.0382%, diff 0.00001 pp, in test_report.md),
   pipeline `--offline` rebuild verified, notebook 20 cells 0 errors,
   5 canonical SQL queries verified, D1–D5 rules enforced, limitations
   on every surface.

## Key findings (as staged)

- Panel 10,659 district-years, 2,364 districts, 28 state-years
  (TX 2019 and WY 2016 return 0 grad-rate rows — documented everywhere);
  WY 2015: 47 complete district-years.
- OLS funding coef −0.144 pp per $1,000 (95% CI −0.238 to −0.051,
  p = 0.0025, R² = 0.41); demeaned r = −0.109; Q5–Q1 gap −4.6 pp
  (cohort-weighted); Low 93.5% vs High 84.3%; mean econ gap +4.3 pp
  (n = 7,082); mean race gap +8.5 pp (n = 4,171).
- Classifier test 2019 n = 1,369: LR full AUC 0.706 vs funding-only
  0.529; tree full 0.726 vs funding-only 0.546; fairness parity
  0.9671 / EO 0.9617.

## Still pending

- The push itself (parent's browser route) + live verification + CI
  green check.
- Day 25 coverage mismatch (81.02% vs 81.11%) — still open, NOT
  bundled into Day 27.
- Nothing else: all gates green, frozen tree verified, staging complete.
