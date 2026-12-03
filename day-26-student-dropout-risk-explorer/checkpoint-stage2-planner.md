# Checkpoint — Stage 2 Planner (Day 26)

**Stage:** 2 — Planner
**Date:** 2026-12-03
**Day folder:** `~/workspace/goals/60-day-data-ai-portfolio/day-26-student-dropout-risk-explorer/`

## Files changed

- `plan.md` — written (placeholder replaced with the frozen build plan, 1,090 lines, §§0–13).
- `checkpoint-stage2-planner.md` — this file.
- Scratch only (outside the day folder, not a deliverable): `/tmp/day26_planner_ref.py`, `/tmp/day26_planner_ref.json`, `/tmp/day26_ref2.json` — planner reference computations from the researcher's probe copy.

## Gate result: PASS

The plan is the source of truth for the coder. All three researcher
asks are fixed in the plan before the coder starts:

- (a) Direct-`data.csv` fetch + `utf-8-sig` encoding (§3, §3.1, §9) — the static zip is explicitly banned; md5 `9471116fe2990555ad12ecb543b3f792` must match or the mismatch is reported.
- (b) Thin-group pooling rule from brief §1.4 (§0, §3.2) — n < 30 pool-or-omit, checked against every grouping: safe for all 8 fairness groups + special needs; pools marital "other" (n=35) and non-Portuguese (n=110); omits exactly one course (code 33, n=12) with its n stated.
- (c) Two classifier variants (enrolment-only 21 features vs full 33 features) and fairness metrics from brief §2.3 (§3.1, §3.2) — per-group observed/predicted-positive rates, dropout recall, demographic-parity and equal-opportunity differences, in full scope (primary) + test scope (cross-check).

Other decisions fixed: risk bands low <20% / medium 20–50% / high >50% on the primary model (LR full, re-trained on all data); at-risk flag = high band, reference yield 1,221/4,424 = 27.60%; macro variables excluded from both model variants; ethics and limitations sheet as root-level `ETHICS_AND_LIMITATIONS.md` (first-class deliverable, 10 items); frozen processed set = 7 CSVs + SQLite + `data/data_source.json`; 4 named charts; success checklist as §8.

## Verified numbers (planner recomputation from the researcher's probe copy — sanity references, coder recomputes)

- Target: Graduate 2,209 / Dropout 1,421 (32.12%) / Enrolled 794; 4,424 rows, 37 columns; 0 missing, 0 duplicates — all match the brief.
- Classifier (test n=885, dropout in test 284): LR full acc 0.893, dropout-F1 0.821, AUC 0.929; DT full acc 0.860, F1 0.765, AUC 0.892; LR enrolment-only acc 0.801, F1 0.636, AUC 0.834; DT enrolment-only acc 0.772, F1 0.492, AUC 0.776.
- Chi-square: tuition χ²=814.76, V=0.429; age band χ²=404.91, V=0.303; scholarship χ²=266.32, V=0.245; debtor χ²=232.83, V=0.229; gender χ²=184.08, V=0.204; international p=0.49 and special needs p=0.85 — both not significant.
- Fairness (full scope, LR full): gender parity 0.199 / opportunity 0.071; age parity 0.388 / opportunity 0.271; scholarship parity 0.269 / opportunity 0.268; tuition parity 0.721 / opportunity 0.322.
- Risk bands (all-data LR full): low 2,579 (5.74% observed dropout), medium 624 (31.57%), high 1,221 (88.12%).

## Known gaps / defects

1. Course 33 (n=12) is the one grouping the thin-cell rule excludes — brief §1.4 said course rates were "reportable with n shown"; the plan corrects this (§12 item 2): 16 courses reportable, code 33 omitted with its n stated.
2. Marital-status coding trap: the file codes 3=widower, 4=divorced (not 3=divorced) — the plan fixes the mapping (§0, §12 item 3); a test pins the pooled counts (3,919 / 379 / 91 / 35).
3. Classifier/fairness reference values are planner-computed, not probe-measured — the coder trains and reports them; tolerance ±0.01, re-check once if beyond.
4. Test-scope fairness omits international-yes (≈22 in test) and special-needs-yes (≈10 in test) per the n < 30 rule — the coder confirms the exact test counts.

## Next role's first step

Coder: read `research_brief.md` + this `plan.md`, create the venv with the Day 25 pinned dependency set, then implement `src/data_pipeline.py` first — one `GET` of the direct `data.csv`, md5 verification, `utf-8-sig` read, byte-identical `data/raw/data.csv` — before any stats, classification, or fairness code.
